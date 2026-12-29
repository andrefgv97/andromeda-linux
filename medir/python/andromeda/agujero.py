"""Agujero Negro: qué nombres de internet se traga, y por qué.

Las listas viajan en la imagen, compactadas por build_files/listas.py: cada nombre es una huella
de cinco bytes, en orden, así que buscar uno son unos veinte saltos en un archivo. Con un millón
de nombres, la probabilidad de confundir uno bueno con uno malo es de una en un millón.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import hashlib
import json
import mmap
import os
import re
import struct
from pathlib import Path

LISTAS = Path(os.environ.get("ANDROMEDA_AGUJERO_LISTAS", "/usr/share/andromeda/agujero"))
AJUSTES = Path(os.environ.get("ANDROMEDA_AGUJERO_AJUSTES", "/etc/andromeda/agujero.json"))
CORRE = Path(os.environ.get("ANDROMEDA_AGUJERO_CORRE", "/run/andromeda-agujero"))
VENTANILLA = CORRE / "ventanilla"
MARCA, ANCHO = b"AGUJERO1", 5

NIVELES = ("suave", "normal", "estricta")
# Cada categoría, con las listas que usa. «anuncios» depende de la intensidad.
CATEGORIAS = ("anuncios", "malware", "adultos", "apuestas", "social")
DE_FABRICA = {"nivel": "normal", "categorias": {"anuncios": True, "malware": True, "adultos": False, "apuestas": False, "social": False},
              "permitidos": [], "pausa_hasta": 0}
# Con esta respuesta Firefox entiende que hay un filtro en el equipo y deja de saltárselo con su
# propio servidor de nombres (solo si no lo elegiste tú): https://support.mozilla.org/kb/canary-domain-use-application-dnsnet
CANARIO = "use-application-dns.net"


def huella(nombre):
    return hashlib.blake2b(nombre.encode(), digest_size=ANCHO).digest()


def limpiar(nombre):
    """El nombre como va en las listas (minúsculas, sin punto final, en ASCII), o "" si no es uno."""
    nombre = str(nombre).strip().rstrip(".").lower()
    if not nombre.isascii():
        try:
            nombre = nombre.encode("idna").decode()
        except UnicodeError:
            return ""
    return nombre if len(nombre) < 254 and re.fullmatch(r"[a-z0-9_-]{1,63}(\.[a-z0-9_-]{1,63})+", nombre) else ""


def de_una_direccion(texto):
    """«https://www.ejemplo.com/pagina» → «www.ejemplo.com»: lo que la gente copia del navegador."""
    return limpiar(re.sub(r"^[a-z][a-z0-9+.-]*://", "", str(texto).strip(), flags=re.I).split("/")[0].split("?")[0].split("@")[-1].split(":")[0])


def familia(nombre):
    """El nombre y todo lo que lo contiene: a.b.ejemplo.com, b.ejemplo.com, ejemplo.com, com."""
    while nombre:
        yield nombre
        nombre = nombre.partition(".")[2]


def armar(nombres):
    """Una lista compacta con esos nombres."""
    huellas = sorted({huella(n) for n in nombres})
    return MARCA + struct.pack(">IB3x", len(huellas), ANCHO) + b"".join(huellas)


class Lista:
    def __init__(self, ruta):
        with open(ruta, "rb") as f:
            self.datos = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        if self.datos[:8] != MARCA:
            raise ValueError(f"{ruta} no es una lista de Agujero Negro")
        self.cuantas, ancho = struct.unpack(">IB", self.datos[8:13])
        if ancho != ANCHO or len(self.datos) != 16 + self.cuantas * ANCHO:
            raise ValueError(f"{ruta} está incompleta")

    def __contains__(self, clave):
        datos, abajo, arriba = self.datos, 0, self.cuantas
        while abajo < arriba:
            medio = (abajo + arriba) // 2
            esta = datos[16 + medio * ANCHO:16 + (medio + 1) * ANCHO]
            if esta < clave:
                abajo = medio + 1
            elif esta == clave:
                return True
            else:
                arriba = medio
        return False


def ajustes():
    """Lo elegido, sobre lo de fábrica; lo que no se entienda, como de fábrica."""
    try:
        datos = json.loads(AJUSTES.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        datos = {}
    if not isinstance(datos, dict):
        datos = {}
    salida = json.loads(json.dumps(DE_FABRICA))
    if datos.get("nivel") in NIVELES:
        salida["nivel"] = datos["nivel"]
    puestas = datos.get("categorias") if isinstance(datos.get("categorias"), dict) else {}
    salida["categorias"].update({c: puestas[c] for c in CATEGORIAS if isinstance(puestas.get(c), bool)})
    salida["permitidos"] = sorted({limpiar(p) for p in datos.get("permitidos") or [] if isinstance(p, str)} - {""})
    if isinstance(datos.get("pausa_hasta"), (int, float)):
        salida["pausa_hasta"] = datos["pausa_hasta"]
    return salida


class Filtro:
    """Decide sobre un nombre: la categoría que se lo traga, o ""."""

    def __init__(self, puestos=None, carpeta=None):
        carpeta = Path(carpeta or LISTAS)
        self.listas = {}
        for nombre in (*NIVELES, *CATEGORIAS[1:]):
            try:
                self.listas[nombre] = Lista(carpeta / f"{nombre}.bin")
            except (OSError, ValueError):
                continue
        self.poner(puestos or ajustes())

    def poner(self, puestos):
        self.puestos = puestos
        self.permitidos = set(puestos["permitidos"])
        en_uso = []
        if puestos["categorias"]["anuncios"]:
            # Cada nivel trae solo lo que le añade al anterior.
            en_uso += [("anuncios", n) for n in NIVELES[:NIVELES.index(puestos["nivel"]) + 1]]
        en_uso += [(c, c) for c in CATEGORIAS[1:] if puestos["categorias"][c]]
        self.en_uso = [(categoria, self.listas[lista]) for categoria, lista in en_uso if lista in self.listas]
        self.vistos = {}                     # lo ya resuelto: los programas preguntan lo mismo una y otra vez

    def decide(self, nombre):
        nombre = limpiar(nombre)
        if not nombre:
            return ""
        if nombre in self.vistos:
            return self.vistos[nombre]
        cual = self._decide(nombre)
        if len(self.vistos) > 8000:
            self.vistos.clear()
        self.vistos[nombre] = cual
        return cual

    def _decide(self, nombre):
        todos = list(familia(nombre))
        if any(n in self.permitidos for n in todos):
            return ""
        if nombre == CANARIO:
            return "canario"
        claves = [huella(n) for n in todos[:-1] or todos]        # nunca un «.com» entero
        for categoria, lista in self.en_uso:
            if any(c in lista for c in claves):
                return categoria
        return ""
