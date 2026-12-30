"""Modo Escenario: lo que guarda y cómo va.

El modo lo sostiene andromeda-escenario.service (escenario_servicio.py), las letras y el
repertorio son de letras.py y los visuales oyen por pulso.py.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import hashlib
import json
import re
import time
from pathlib import Path

from . import comun, letras, ocupado

UNIDAD = "andromeda-escenario.service"
NOMBRE_BUS = "org.andromedalinux.Escenario"
OBJETO = "/org/andromedalinux/Escenario"
CARPETA = "andromeda-escenario"          # en la sesión, mientras está encendido

DE_FABRICA = {
    "nombre": "",                        # el del artista, para el público
    "escena": "galaxia",
    "fuente": "salida",
    "tinta": "blanca",                   # la letra del atril: blanca, ambar o cian
    "tamano": 1.0,
    "letra_publico": False,
    "pantallas": {},                     # {nombre de la pantalla: "atril" | "telon" | "nada"}
}
OPCIONES = {"escena": ("galaxia", "luces", "surcos"), "tinta": ("blanca", "ambar", "cian")}


def ruta_config():
    return comun.carpeta_config() / "escenario.json"


def ajustes():
    guardado = comun.leer_json(ruta_config())
    datos = {**DE_FABRICA, **{k: v for k, v in (guardado if isinstance(guardado, dict) else {}).items() if k in DE_FABRICA and isinstance(v, type(DE_FABRICA[k]))}}
    for clave, valores in OPCIONES.items():
        if datos[clave] not in valores:
            datos[clave] = DE_FABRICA[clave]
    datos["tamano"] = min(2.2, max(0.5, float(datos["tamano"])))
    datos["pantallas"] = {k: v for k, v in datos["pantallas"].items() if v in ("atril", "telon", "nada")}
    return datos


def guardar(cambios):
    with comun.json_a_solas(ruta_config(), ajustes) as datos:
        for clave, valor in cambios.items():
            if clave == "tamano" and isinstance(valor, int | float):
                valor = float(valor)
            if clave in DE_FABRICA and isinstance(valor, type(DE_FABRICA[clave])):
                datos[clave] = valor
    return ajustes()


def ruta_estado():
    """Lo que publica el servicio; si no existe, el modo está apagado."""
    return comun.carpeta_sesion() / "escenario.json"


def estado():
    datos = comun.leer_json(ruta_estado())
    return datos if isinstance(datos, dict) and datos.get("activo") else {"activo": False}


# Las letras del concierto viajan a la ventana una vez. Así un pedal no depende
# de arrancar un proceso, y quitar la unidad del repertorio no corta la función.
MAX_LETRA = 128 * 1024
MAX_REPERTORIO = 4 * 1024 * 1024


def preparar(canciones):
    """Precarga acotada y sin duplicados. Las letras que no caben se leen al tocarlas."""
    hojas, revisadas, avisos = {}, {}, []
    libres = MAX_REPERTORIO
    for i, c in enumerate(canciones):
        ruta = c["archivo"]
        if ruta and ruta not in revisadas:
            motivo = ""
            try:
                if Path(ruta).stat().st_size > MAX_LETRA or libres <= 0:
                    motivo = "al_tocar"
                else:
                    hoja = letras.leer(ruta)
                    if not any(not v.get("s") and (v["x"] or v.get("a")) for v in hoja["lineas"]):
                        motivo = "vacia"
                    else:
                        tamano = len(json.dumps(hoja, ensure_ascii=False, allow_nan=False).encode())
                        if tamano > libres:
                            motivo = "al_tocar"
                        else:
                            hojas[ruta] = hoja
                            libres -= tamano
            except (OSError, ValueError, OverflowError):
                motivo = "ilegible"
            revisadas[ruta] = motivo
        motivo = revisadas.get(ruta, "falta")
        if motivo:
            avisos.append({"numero": i, "motivo": motivo})
    # La posición solo sirve si el orden y las letras siguen siendo los mismos.
    huella = hashlib.sha256(json.dumps([canciones, hojas], ensure_ascii=False).encode()).hexdigest()
    return {"hojas": hojas, "avisos": avisos, "huella": huella, "retomar": recuperar(huella, canciones, hojas)}


def ruta_espera():
    """Un inicio solicitado por la ventana, distinto de --sin-ventana."""
    return comun.carpeta_sesion() / "escenario-espera.json"


def espera_ventana():
    cuando = comun.leer_json(ruta_espera())
    return isinstance(cuando, float) and 0 <= time.monotonic() - cuando <= 60


def ruta_pausa():
    return comun.carpeta_estado() / "escenario-pausa.json"


def marcar(huella, numero, renglon):
    """Apunte privado y atómico. No contiene nombres, letras, rutas ni sonido."""
    if not re.fullmatch("[0-9a-f]{64}", huella) or numero < 0 or renglon < -1:
        return False
    try:
        comun.escribir_json(ruta_pausa(), {"huella": huella, "numero": numero, "renglon": renglon, "fecha": time.time()})
    except OSError:
        return False
    return True


def recuperar(huella, canciones, hojas):
    dato = comun.leer_json(ruta_pausa())
    if not isinstance(dato, dict) or dato.get("huella") != huella:
        return None
    fecha, n, r = (dato.get(k) for k in ("fecha", "numero", "renglon"))
    if not isinstance(fecha, float) or not 0 <= time.time() - fecha <= 12 * 3600:
        return None
    if type(n) is not int or not 0 <= n < len(canciones) or type(r) is not int:
        return None
    lineas = hojas.get(canciones[n]["archivo"], {}).get("lineas", [])
    return {"numero": n, "renglon": r if 0 <= r < len(lineas) else -1}


def audio(nodos, fuente):
    """Consultar el grafo no abre dispositivos. Pulso es un medidor, no una toma."""
    entradas = set()
    salida = False
    ajenos = []
    for n in nodos:
        p = (n.get("info") or {}).get("props") or {}
        if p.get("media.class") in ("Audio/Source", "Audio/Source/Virtual"):
            entradas.add(p.get("node.name"))
        if p.get("media.class") in ("Audio/Sink", "Audio/Sink/Virtual"):
            salida = True
        if p.get("node.name") != "andromeda-pulso":
            ajenos.append(n)
    return {"disponible": bool(nodos), "salida": salida, "fuente": salida if fuente == "salida" else fuente in entradas,
            "grabando": ocupado.grabando(ajenos)}
