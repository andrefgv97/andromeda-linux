"""Actualizar ahora: qué versión tienes, si hay una más nueva, qué trae y cuánto pesa.

El equipo sigue a una imagen publicada. Actualizar es bajar las capas que cambiaron y dejar la
versión nueva junto a la de hoy: entra al reiniciar, y la de hoy queda guardada por si hay que
volver. Eso lo hace andromeda-actualizar.service (/usr/libexec/andromeda-actualizar), que
publica su avance en /run/andromeda/actualizar.json; aquí está lo que no necesita permisos.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import os
import platform
import re
import subprocess
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from . import comun
from .comun import t

UNIDAD = "andromeda-actualizar.service"
AVANCE = Path(os.environ.get("ANDROMEDA_ACTUALIZAR_AVANCE", "/run/andromeda/actualizar.json"))
NOVEDADES = Path(os.environ.get("ANDROMEDA_NOVEDADES", "/usr/share/andromeda/novedades.json"))
REGISTROS = Path("/etc/containers")
ETIQUETA_NOVEDADES = "org.andromedalinux.novedades"
EN_MARCHA = ("empezando", "buscando", "bajando", "preparando", "esperando")
MANIFIESTOS = "application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json, " \
              "application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json"


class Fallo(Exception):
    def __init__(self, clave):
        super().__init__(clave)
        self.clave = clave


# ── Lo que hay en este equipo ────────────────────────────────────────────────
def referencia(texto):
    """«ostree-image-signed:docker://ghcr.io/a/b:testing» → «ghcr.io/a/b:testing»."""
    return re.sub(r"^(ostree-[a-z-]+:|containers-storage:|registry:)*(docker://)?", "", str(texto or ""))


def _despliegue(d):
    """De un renglón de «rpm-ostree status» a lo que interesa."""
    datos = d.get("base-commit-meta") or {}
    def leer(clave):
        try:
            return json.loads(datos.get(clave) or "{}")
        except (ValueError, TypeError):
            return {}
    capas = [c["digest"] for c in leer("ostree.manifest").get("layers") or [] if isinstance(c, dict) and c.get("digest")]
    etiquetas = (leer("ostree.container.image-config").get("config") or {}).get("Labels") or {}
    return {"version": d.get("version") or "", "huella": d.get("container-image-reference-digest") or "", "cuando": d.get("timestamp") or 0,
            "imagen": referencia(d.get("container-image-reference")), "capas": capas, "etiquetas": etiquetas}


def despliegues():
    """{"actual", "espera", "anterior"}: la versión encendida, la que entra al reiniciar y la guardada."""
    try:
        datos = json.loads(subprocess.run(["rpm-ostree", "status", "--json"], capture_output=True, text=True, timeout=30).stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        datos = {}
    salida = {"actual": None, "espera": None, "anterior": None}
    encendida = False
    for d in datos.get("deployments") or []:
        if d.get("booted"):
            salida["actual"] = _despliegue(d)
            encendida = True
        elif d.get("staged") or not encendida:           # antes de la encendida: es la que sigue
            salida["espera"] = salida["espera"] or _despliegue(d)
        else:
            salida["anterior"] = salida["anterior"] or _despliegue(d)
    return salida


def avance():
    """Lo que publica el servicio, o {} si no se ha usado desde que se encendió el equipo."""
    datos = comun.leer_json(AVANCE)
    if not isinstance(datos, dict) or not datos.get("fase"):
        return {}
    if datos["fase"] in EN_MARCHA and not vivo(datos.get("pid")):
        return {**datos, "fase": "fallo", "motivo": "cortado"}       # se cerró de golpe
    return datos


def vivo(pid):
    return isinstance(pid, int) and Path(f"/proc/{pid}").exists()


# ── Lo publicado ─────────────────────────────────────────────────────────────
def donde(imagen):
    """De dónde la baja este equipo: si /etc/containers manda a otro servidor, ahí se pregunta también."""
    mejor = {}
    for archivo in (REGISTROS / "registries.conf", *sorted(REGISTROS.glob("registries.conf.d/*.conf"))):
        try:
            datos = tomllib.loads(archivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for r in datos.get("registry") or []:
            prefijo = r.get("prefix") or r.get("location") or ""
            if prefijo and re.match(re.escape(prefijo) + r"(?=[/:@]|$)", imagen) and len(prefijo) >= len(mejor.get("prefijo", "")):
                mejor = {"prefijo": prefijo, "lugar": r.get("location") or prefijo, "esquema": "http" if r.get("insecure") else "https"}
    return (mejor["lugar"] + imagen[len(mejor["prefijo"]):], mejor["esquema"]) if mejor else (imagen, "https")


class Registro:
    """Lo mínimo para preguntarle a un registro de imágenes, con la entrada anónima de siempre."""

    def __init__(self, imagen, esquema="https"):
        lugar, _, resto = imagen.partition("/")
        self.repo, _, self.etiqueta = resto.partition("@") if "@" in resto else resto.rpartition(":")
        self.base = f"{esquema}://{lugar}/v2/{self.repo}"
        self.pase = ""

    def pedir(self, ruta, acepta="*/*"):
        for intento in (1, 2):
            cabezas = {"Accept": acepta, "User-Agent": "andromeda-actualizar"}
            if self.pase:
                cabezas["Authorization"] = f"Bearer {self.pase}"
            try:
                with urllib.request.urlopen(urllib.request.Request(f"{self.base}/{ruta}", headers=cabezas), timeout=20) as r:
                    return r.read(), r.headers
            except urllib.error.HTTPError as e:
                if e.code == 401 and intento == 1:
                    self.pase = self.entrar(e.headers.get("WWW-Authenticate", ""))
                    continue
                raise Fallo("no-esta" if e.code in (401, 403, 404) else "servidor") from e
            except (urllib.error.URLError, OSError, TimeoutError) as e:
                raise Fallo("sin-internet") from e
        raise Fallo("no-esta")

    @staticmethod
    def entrar(pide):
        """Un pase de lectura: no lleva cuenta ni contraseña."""
        campos = dict(re.findall(r'(\w+)="([^"]*)"', pide))
        if not campos.get("realm", "").startswith("https://"):
            raise Fallo("servidor")
        consulta = urllib.parse.urlencode({k: campos[k] for k in ("service", "scope") if k in campos})
        try:
            with urllib.request.urlopen(f"{campos['realm']}?{consulta}", timeout=20) as r:
                datos = json.load(r)
        except (urllib.error.URLError, OSError, ValueError, TimeoutError) as e:
            raise Fallo("sin-internet") from e
        return datos.get("token") or datos.get("access_token") or ""

    def manifiesto(self, cual=""):
        crudo, cabezas = self.pedir(f"manifests/{cual or self.etiqueta}", MANIFIESTOS)
        datos = json.loads(crudo)
        if "manifests" in datos:                         # una imagen para varios procesadores
            mio = {"x86_64": "amd64", "aarch64": "arm64"}.get(platform.machine(), platform.machine())
            for m in datos["manifests"]:
                if (m.get("platform") or {}).get("architecture") == mio:
                    return self.manifiesto(m["digest"])
            raise Fallo("no-esta")
        return datos, cabezas.get("Docker-Content-Digest") or cual

    def etiquetas(self, manifiesto):
        crudo, _ = self.pedir(f"blobs/{manifiesto['config']['digest']}")
        return (json.loads(crudo).get("config") or {}).get("Labels") or {}


def lista_novedades(texto):
    """[{"id", "es", "en"}] de la etiqueta de la imagen o del archivo; lo que no se entienda, fuera."""
    try:
        datos = json.loads(texto)
    except (TypeError, ValueError):
        return []
    return [n for n in datos if isinstance(n, dict) and all(isinstance(n.get(k), str) for k in ("id", "es", "en"))] if isinstance(datos, list) else []


def novedades_locales():
    try:
        return lista_novedades(NOVEDADES.read_text(encoding="utf-8"))
    except OSError:
        return []


def lo_que_trae(etiquetas, locales=None):
    """Las novedades que esta versión todavía no tiene, en el idioma del sistema."""
    ya = {n["id"] for n in (novedades_locales() if locales is None else locales)}
    return [t(n["es"], n["en"]) for n in lista_novedades(etiquetas.get(ETIQUETA_NOVEDADES)) if n["id"] not in ya]


def segundos(texto):
    try:
        return datetime.fromisoformat(re.sub(r"(\.\d{6})\d+", r"\1", str(texto)).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0


def buscar():
    """¿Hay una versión más nueva? {"hay", "version", "cuando", "huella", "baja", "novedades", "base"}"""
    aqui = despliegues()
    actual = aqui["actual"]
    if not actual or not actual["imagen"]:
        raise Fallo("sin-imagen")
    registro = Registro(*donde(actual["imagen"]))
    manifiesto, huella = registro.manifiesto()
    ya_esta = [d for d in aqui.values() if d]
    salida = {"hay": huella != actual["huella"], "lista": bool(aqui["espera"]) and huella == aqui["espera"]["huella"], "huella": huella,
              "version": "", "cuando": 0, "baja": 0, "novedades": [], "base": "", "actual": actual["version"]}
    if not salida["hay"]:
        return salida
    etiquetas = registro.etiquetas(manifiesto)
    salida.update(version=etiquetas.get("org.opencontainers.image.version") or "", cuando=segundos(etiquetas.get("org.opencontainers.image.created")),
                  base=etiquetas.get("org.opencontainers.image.base.digest") or "", novedades=lo_que_trae(etiquetas))
    tengo = {c for d in ya_esta for c in d["capas"]}
    if not tengo:
        # El equipo no dice de qué capas está hecho: se le pregunta al registro por la versión de hoy.
        try:
            tengo = {c["digest"] for c in registro.manifiesto(actual["huella"])[0]["layers"]} if actual["huella"] else set()
        except (Fallo, KeyError, ValueError):
            tengo = set()
    salida["baja"] = sum(c["size"] for c in manifiesto["layers"] if c["digest"] not in tengo) if tengo else None
    return salida


# ── Lo que conviene saber antes ──────────────────────────────────────────────
def advertencia():
    """Una razón para dejarlo para después, o "". Nunca lo impide: la persona decide."""
    from . import ocupado
    sesiones = Path("/run/user")
    try:
        if any(sesiones.glob("*/andromeda-estudio/activo")) or any(sesiones.glob("*/andromeda-escenario/activo")):
            return "tocando"
        if any(sesiones.glob("*/andromeda-modo/activo")):
            return "modo"
    except OSError:
        pass
    if ocupado.con_poca_bateria(20):
        return "bateria"
    if Path("/run/andromeda-phantom/activo").exists():
        return "phantom"
    return ""


ADVERTENCIAS = {
    "tocando": ("Estás en Modo Estudio o en escena: bajar una versión puede cortar el audio.", "You are in Studio Mode or on stage: downloading may cause audio dropouts."),
    "modo": ("En los modos IA y Juegos las actualizaciones esperan: bajar una ahora le quita disco y memoria a lo que haces.", "In AI and Games modes updates wait: downloading one now takes disk and memory from what you are doing."),
    "bateria": ("Queda poca batería: conéctalo a la corriente.", "The battery is low: plug it in."),
    "phantom": ("Con el Modo Phantom todo baja por Tor: tardará más.", "With Phantom Mode everything goes through Tor: it will take longer."),
}
MOTIVOS = {
    "sin-internet": ("No hay internet, o no contesta el servidor de las versiones. Revisa tu conexión e inténtalo otra vez.",
                     "There is no internet, or the version server is not answering. Check your connection and try again."),
    "servidor": ("El servidor de las versiones no contesta bien. Inténtalo en un rato.", "The version server is not answering properly. Try again in a while."),
    "no-esta": ("No encontré la versión publicada de este equipo.", "I could not find the published version for this computer."),
    "sin-imagen": ("Este equipo no sigue una versión publicada de Andromeda.", "This computer does not follow a published Andromeda version."),
    "lleno": ("No cabe: libera espacio en el disco e inténtalo otra vez.", "It does not fit: free some disk space and try again."),
    "firma": ("La versión nueva no trae la firma de Andromeda, así que no se instaló.", "The new version is not signed by Andromeda, so it was not installed."),
    "cortado": ("La actualización se detuvo antes de terminar. Lo que ya bajó no se vuelve a bajar.", "The update stopped before finishing. What was already downloaded is kept."),
    "permiso": ("Hace falta estar frente al equipo, con la sesión iniciada.", "You need to be at the computer, logged in."),
    "otro": ("La actualización no terminó.", "The update did not finish."),
}


def explicar(motivo):
    return t(*MOTIVOS.get(motivo, MOTIVOS["otro"]))


def advertir(cual):
    return t(*ADVERTENCIAS[cual]) if cual in ADVERTENCIAS else ""
