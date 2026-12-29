"""Modo Escenario: lo que guarda y cómo va.

El modo lo sostiene andromeda-escenario.service (escenario_servicio.py), las letras y el
repertorio son de letras.py y los visuales oyen por pulso.py.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

from . import comun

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
    return datos


def guardar(cambios):
    datos = ajustes()
    for clave, valor in cambios.items():
        if clave == "tamano" and isinstance(valor, int | float):
            valor = float(valor)
        if clave in DE_FABRICA and isinstance(valor, type(DE_FABRICA[clave])):
            datos[clave] = valor
    comun.escribir_json(ruta_config(), datos)
    return ajustes()


def ruta_estado():
    """Lo que publica el servicio; si no existe, el modo está apagado."""
    return comun.carpeta_sesion() / "escenario.json"


def estado():
    datos = comun.leer_json(ruta_estado())
    return datos if isinstance(datos, dict) and datos.get("activo") else {"activo": False}
