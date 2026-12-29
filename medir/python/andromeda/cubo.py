"""El Cubo: seis escritorios muy distintos en uno. Aquí, las caras y lo que cambia cada una.

Van numeradas como en un dado, y las opuestas suman siete porque son contrarias: el trabajo y el
juego, el sonido y el silencio, los que te ayudan y donde nadie te ve.

    1 Escritorio    el de siempre               6 Juegos
    2 Estudio       la consola                  5 Papel
    3 Cabinas       la torre de control         4 Phantom

Al entrar a una cara, andromeda-cubo.service le pide prestado al sistema lo que esa cara necesita
(silencio, internet, energía) y lo devuelve al salir. Lo que se pide se puede cambiar por cara.

Por dentro, la cara del Estudio se llama «consola», porque «estudio» ya es el Modo Estudio, que ella
enciende. Por lo mismo, Phantom se llama «fantasma» y Cabinas, «torre».

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

from . import comun, propias
from .comun import t

UNIDAD = "andromeda-cubo.service"
NOMBRE_BUS = "org.andromedalinux.Cubo"
OBJETO = "/org/andromedalinux/Cubo"
CARPETA = "andromeda-cubo"

# Las del primer cubo. En los otros, cada cara es un escritorio de la persona (ver propias.py).
CARAS = {
    "escritorio": ("Escritorio", "Desktop"),
    "consola": ("Estudio", "Studio"),
    "torre": ("Cabinas", "Booths"),
    "fantasma": ("Phantom", "Phantom"),
    "papel": ("Papel", "Paper"),
    "juegos": ("Juegos", "Games"),
}
VENTANAS = ("consola", "torre", "fantasma", "papel", "juegos")          # las que son una ventana propia
CERROJOS = ("microfono", "camara", "usb", "portapapeles")      # los de Phantom; el último lo cuida su ventana

# Lo que cada cara le pide al sistema.
CONDICIONES = {
    "avisos": (True, False),
    "internet": ("normal", "no"),
    "energia": ("ahorro", "equilibrada", "toda"),
    "estudio": (False, True),            # el Modo Estudio
}
DE_FABRICA = {
    "consola": {
        "avisos": False, "internet": "normal", "energia": "toda", "estudio": True,
        "panel": "aluminio", "costados": "nogal",
        "sigue": True,                   # que el ritmo te acompañe a las otras caras
    },
    "torre": {
        "avisos": False, "internet": "normal", "energia": "toda",
        "pintura": "verde",
        "grande": "",                    # la cabina que está en el monitor grande
    },
    "fantasma": {
        "avisos": False, "internet": "normal", "energia": "equilibrada",
        "abiertos": [],                  # los cerrojos que dejaste abiertos; los demás se cierran al entrar
        "farol": "medio", "tinte": "luna",
    },
    "papel": {
        "avisos": False, "internet": "no", "energia": "ahorro",
        "hoja": "blanca", "letra": "maquina", "contar": True, "teclas": False,
        "abierta": "",                   # la última hoja
        "cafe": 0.0,                     # cuándo se sirvió
        "aros": [],                      # los cafés de hoy, uno por aro en la mesa: [día, cuántos]
    },
    "juegos": {
        "avisos": False, "internet": "normal", "energia": "toda",
        "tapiz": "petroleo", "tubo": True,
        "canales": True,                 # los jueguitos que ya vienen en la pared
        "grande": "",                    # el que elegiste para la tele grande; si no, el último que jugaste
        "quitados": [],
        "jugados": {},                   # {juego: cuándo se abrió desde aquí}
        "records": {},                   # {jueguito: cuánto}
    },
}
OPCIONES = {
    "consola": {"panel": ("aluminio", "negro", "crema"), "costados": ("nogal", "maple", "ebano")},
    "torre": {"pintura": ("verde", "azul", "arena")},
    "fantasma": {"farol": ("chico", "medio", "grande"), "tinte": ("luna", "vela", "neon")},
    "papel": {"hoja": ("blanca", "crema", "noche"), "letra": ("maquina", "libro", "mano")},
    "juegos": {"tapiz": ("petroleo", "vino", "noche")},
}


def existe(cara):
    return cara in CARAS or propias.leer(cara) is not None


def nombre(cara):
    if cara in CARAS:
        return t(*CARAS[cara])
    suya = propias.leer(cara)
    return suya["nombre"] if suya else ""


def ruta_config():
    return comun.carpeta_config() / "cubo.json"


def ajustes(cara):
    """Lo guardado de una cara, sobre lo de fábrica. Lo que no se entienda, se ignora."""
    if propias.es(cara):
        suya = propias.leer(cara) or {}
        return {c: suya[c] for c in propias.CONDICIONES if c in suya}
    fabrica = DE_FABRICA.get(cara, {})
    todo = comun.leer_json(ruta_config())
    guardado = todo.get(cara) if isinstance(todo, dict) else None
    datos = dict(fabrica)
    for clave, valor in (guardado if isinstance(guardado, dict) else {}).items():
        if vale(cara, clave, valor):
            datos[clave] = valor
    return datos


def vale(cara, clave, valor):
    if propias.es(cara):
        return clave in propias.CONDICIONES and propias.vale(clave, valor)
    fabrica = DE_FABRICA.get(cara, {})
    if clave not in fabrica:
        return False
    permitidos = CONDICIONES.get(clave) or OPCIONES.get(cara, {}).get(clave)
    if permitidos:
        return valor in permitidos and isinstance(valor, type(permitidos[0]))
    if isinstance(fabrica[clave], float):
        return isinstance(valor, int | float) and not isinstance(valor, bool)
    return isinstance(valor, type(fabrica[clave]))


def guardar(cara, cambios):
    """Guarda solo lo que cambió, para que una mejora de lo de fábrica sí llegue a quien no lo tocó."""
    if propias.es(cara):
        propias.cambiar(cara, {k: v for k, v in cambios.items() if k in propias.CONDICIONES})
        return ajustes(cara)
    if cara not in DE_FABRICA:
        return {}
    todo = comun.leer_json(ruta_config())
    todo = todo if isinstance(todo, dict) else {}
    propio = todo.get(cara) if isinstance(todo.get(cara), dict) else {}
    propio |= {k: v for k, v in cambios.items() if vale(cara, k, v)}
    todo[cara] = {k: v for k, v in propio.items() if k in DE_FABRICA[cara] and v != DE_FABRICA[cara][k]}
    comun.escribir_json(ruta_config(), {k: v for k, v in todo.items() if v})
    return ajustes(cara)


def ruta_estado():
    """Lo que publica el servicio; si no existe, estás en el escritorio."""
    return comun.carpeta_sesion() / "cubo.json"


def estado():
    datos = comun.leer_json(ruta_estado())
    return datos if isinstance(datos, dict) and existe(datos.get("cara")) else {"cara": "escritorio", "puesto": {}}
