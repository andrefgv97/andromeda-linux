"""Los modos del equipo y los perfiles de Creación 3D.

La perilla está siempre en una sola posición y solo la mueve la persona. Normal es el equipo como viene: no hay nada
encendido. Estudio tiene su propio servicio. Los demás los sostiene andromeda-modo.service (modo_servicio.py).
Al entrar en uno, el otro devuelve antes todo lo que tenía prestado.

Al iniciar sesión siempre se empieza en Normal.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import subprocess
import time

from . import comun, escenario, estudio, ocupado
from .comun import t

UNIDAD = "andromeda-modo.service"
NOMBRE_BUS = "org.andromedalinux.Modo"               # mientras tenga dueño hay un modo puesto, y su apellido dice cuál
APELLIDO = {"eco": "Eco", "ia": "IA", "juegos": "Juegos", "creacion": "Creacion", "render": "Render", "equilibrio": "Equilibrio"}
OBJETO = "/org/andromedalinux/Modo"
CARPETA = "andromeda-modo"                           # en la sesión, mientras está puesto

CREACION = ("creacion", "render")
VUELTA = ("normal", "eco", "ia", "juegos", "estudio", "creacion", "equilibrio")
MODOS = (*VUELTA, "render")                         # Render se elige dentro de Creación 3D.
DEL_SERVICIO = tuple(APELLIDO)
NOMBRES = {
    "normal": ("Normal", "Normal"), "eco": ("Eco", "Eco"), "ia": ("IA", "AI"), "juegos": ("Juegos", "Games"),
    "estudio": ("Estudio", "Studio"), "creacion": ("Edición 3D", "3D Editing"), "render": ("Render", "Render"),
    "equilibrio": ("Equilibrio", "Balance"),
}
OTROS_NOMBRES = {
    "ai": "ia", "games": "juegos", "game": "juegos", "juego": "juegos", "studio": "estudio",
    "off": "normal", "apagar": "normal", "ahorro": "eco", "balance": "equilibrio", "balanced": "equilibrio",
    "3d": "creacion", "creación": "creacion", "creation": "creacion", "edición": "creacion", "edicion": "creacion",
    "edit": "creacion", "editing": "creacion", "renderizado": "render", "rendering": "render",
}
PARA = {
    "normal": ("El equipo, como siempre", "The computer, as always"),
    "eco": ("Gasta lo menos posible", "Uses as little power as it can"),
    "ia": ("Toda la memoria para tus modelos", "All the memory for your models"),
    "juegos": ("Todo para el juego, sin interrupciones", "Everything for the game, no interruptions"),
    "estudio": ("El equipo se dedica a grabar", "The computer is all about recording"),
    "creacion": ("Rendimiento para editar en 3D cuando conectas el equipo", "Performance for 3D editing on AC power"),
    "render": ("El equipo sigue despierto hasta que salgas del modo", "The computer stays awake until you leave this mode"),
    "equilibrio": ("Reparte los recursos entre tus tareas", "Shares resources across your tasks"),
}
# Lo que se lee en el ícono de la batería y en la configuración de energía mientras dura.
RAZON = {
    "eco": ("Modo Eco", "Eco mode"),
    "ia": ("Modo IA: para que un trabajo largo no se quede a medias", "AI mode: so a long job is not cut short"),
    "juegos": ("Modo Juegos: para que nada te saque de la partida", "Games mode: so nothing takes you out of the game"),
    "creacion": ("Edición 3D", "3D editing"),
    "render": ("Render 3D en curso", "3D render in progress"),
    "equilibrio": ("Modo Equilibrio", "Balance mode"),
}

# Lo que cada modo le pide prestado al equipo. En el tablero, cada cosa es una luz.
LUCES = ("energia", "imagen", "pantalla", "dormir", "avisos", "fondo", "ambiente", "actualizar", "servicios", "fusible")
PIDE = {
    "normal": (),
    "eco": ("energia", "imagen", "fondo", "servicios"),
    "ia": ("energia", "dormir", "fondo", "ambiente", "actualizar", "servicios", "fusible"),
    "juegos": ("energia", "imagen", "pantalla", "dormir", "avisos", "fondo", "ambiente", "actualizar", "servicios"),
    "estudio": ("energia", "pantalla", "dormir", "avisos", "fondo", "ambiente", "actualizar", "fusible"),
    "creacion": ("energia", "fondo", "servicios"),
    "render": ("energia", "dormir", "fondo", "actualizar", "servicios"),
    "equilibrio": ("dormir", "fondo", "ambiente", "actualizar", "servicios"),
}
# Cómo le dice prestado.py a cada una.
PRESTAMO = {"energia": "energia", "avisos": "avisos", "pantalla": "bloqueo", "dormir": "suspension", "fusible": "fusible"}
PERFIL = {"eco": "power-saver", "ia": "performance", "juegos": "performance", "creacion": "performance", "render": "performance"}
SOLO_CON_CORRIENTE = ("ia", *CREACION)

# Lo que se puede apagar un rato sin que se note, y vuelve al salir. Solo servicios de la sesión.
SERVICIOS = {
    "app-org.kde.kdeconnect.daemon@autostart.service": ("KDE Connect", "KDE Connect"),
    "kde-baloo.service": ("el índice de archivos", "the file index"),
    "kunifiedpush-distributor.service": ("los avisos por internet", "push notifications"),
}
INDICE = ("kde-baloo.service",)                      # lo único que trabaja por su cuenta y se nota a media partida
PAUSA = {"eco": INDICE, "ia": tuple(SERVICIOS), "juegos": INDICE, "creacion": INDICE, "render": INDICE, "equilibrio": INDICE}
AMBIENTE = ("andromeda-ambiente.path", "andromeda-ambiente.service")


def buscar(texto):
    """La clave de un modo como lo escriba la persona: «IA», «AI», «studio»…"""
    corto = str(texto).strip().lower()
    return corto if corto in MODOS else OTROS_NOMBRES.get(corto)


# ── En cuál está ─────────────────────────────────────────────────────────────
def ruta_estado():
    """Lo que publica el servicio; si no existe, no hay ninguno de los suyos."""
    return comun.carpeta_sesion() / "modo.json"


def ruta_pedido():
    """Cuál se le pidió al servicio: lo lee al arrancar."""
    return comun.carpeta_sesion() / "modo-pedido"


def ruta_solto():
    """Lo que pasó con los modelos la última vez que se salió del modo IA."""
    return comun.carpeta_sesion() / "modo-solto.json"


def _del_servicio():
    dato = comun.leer_json(ruta_estado())
    return dato if isinstance(dato, dict) and dato.get("modo") in DEL_SERVICIO else None


def actual():
    dato = _del_servicio()
    return dato["modo"] if dato else "estudio" if estudio.ruta_estado().exists() else "normal"


# ── Las luces del tablero ────────────────────────────────────────────────────
def _imagen(cual, como, dato):
    if como == "no":
        return t("La pantalla, como la dejaste", "The screen, as you left it")
    if como == "falla":
        return t("La pantalla no se dejó cambiar", "The screen would not change")
    if cual == "juegos":
        return t("La pantalla sigue el ritmo del juego", "The screen follows the game's pace") if como == "puesto" else t("Esta pantalla no puede seguir el ritmo del juego (VRR)", "This screen cannot follow the game's pace (VRR)")
    if como == "nada":
        return t("En esta pantalla no hay nada que bajar", "There is nothing to turn down on this screen")
    partes = [*([t("a 60 Hz", "at 60 Hz")] if dato.get("hercios") else ()), *([t("con menos brillo", "dimmer")] if dato.get("brillo") else ())]
    return t("La pantalla, ", "The screen, ") + t(" y ", " and ").join(partes)


def _fusible(como, fundido):
    if como == "fundido":
        hora = time.strftime("%H:%M", time.localtime(fundido.get("cuando", 0)))
        lista = fundido.get("modelos") or []
        que = lista[0]["nombre"] if len(lista) == 1 else t(f"{len(lista)} modelos", f"{len(lista)} models")
        return t(f"{hora} · Se acabó la memoria: solté {que}, y lo tuyo siguió", f"{hora} · Memory ran out: I let go of {que}, and your work went on")
    if como == "falla":
        return t("El fusible no se pudo poner: el núcleo no avisa cuando falta memoria", "The fuse could not be set: the kernel does not tell when memory runs short")
    return t("El fusible: si se acaba la memoria, cae el modelo y no lo tuyo", "The fuse: if memory runs out, the model goes and your work stays") if como == "puesto" else t("El fusible va con el modo IA y el Estudio", "The fuse goes with AI and Studio modes")


def dice(luz, cual, como="puesto", pausados=(), imagen=None, fundido=None):
    """Qué significa una luz, encendida o apagada, en una frase."""
    if luz == "imagen":
        return _imagen(cual, como, imagen or {})
    if luz == "fusible":
        return _fusible(como, fundido or {})
    if luz == "energia":
        if cual == "equilibrio":
            return t("El rendimiento se adapta al trabajo", "Performance adapts to the workload")
        if como == "bateria":
            return t("Con batería, el procesador se queda como estaba", "On battery, the processor stays as it was")
        if como == "no":
            return t("El procesador, como siempre", "The processor, as always")
        return t("El procesador, en ahorro", "The processor, saving power") if cual == "eco" else t("El procesador, al máximo", "The processor, at full speed")
    if luz == "servicios" and como != "no":
        nombres = [t(*SERVICIOS[s]) for s in pausados if s in SERVICIOS]
        if not nombres:
            return t("No había nada trabajando atrás", "Nothing was working in the background")
        lista = nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + t(" y ", " and ") + nombres[-1]
        return t(f"En pausa: {lista}", f"Paused: {lista}")
    encendida, apagada = {
        "avisos": (("Los avisos, callados", "Notifications, silenced"), ("Los avisos suenan", "Notifications are on")),
        "pantalla": (("La pantalla no se apaga ni se bloquea", "The screen stays on and unlocked"), ("La pantalla se apaga cuando le toca", "The screen turns off when it should")),
        "dormir": (("El equipo no se suspende solo", "The computer does not sleep by itself"), ("El equipo se suspende cuando le toca", "The computer sleeps when it should")),
        "fondo": (("El fondo y los widgets, quietos", "Wallpaper and widgets, still"), ("El fondo se mueve", "The wallpaper moves")),
        "ambiente": (("El ambiente y la música del tema, en pausa", "The theme's ambience and music, paused"), ("El ambiente y la música, como los dejaste", "Ambience and music, as you left them")),
        "actualizar": (("Las actualizaciones esperan a que termines", "Updates wait until you finish"), ("Las actualizaciones llegan cuando les toca", "Updates come when they should")),
        "servicios": (("", ""), ("Todos los servicios, andando", "Every service, running")),
    }[luz]
    if luz == "fondo" and cual == "estudio":                 # ahí los widgets siguen: el metrónomo y el afinador hacen falta
        encendida = ("El fondo, quieto", "The wallpaper, still")
    if como == "falla":
        return t("No se pudo: ", "Could not do it: ") + t(*encendida)[:1].lower() + t(*encendida)[1:]
    return t(*(apagada if como == "no" else encendida))


def luces(cual, puesto=None, esperando=(), bateria=False, pausados=(), imagen=None, fundido=None):
    """Las luces de un modo: [{"clave", "como", "dice"}]. Cómo está cada una: puesto; espera (todavía no contestan); falla;
    bateria (se suelta sin corriente); nada (el modo lo pide, pero aquí no hay qué cambiar); fundido (el fusible ya hizo lo
    suyo), o no (el modo no la toca)."""
    salida = []
    for luz in LUCES:
        como = "no"
        if luz in PIDE[cual]:
            clave = PRESTAMO.get(luz)
            if luz == "imagen" and imagen is not None:
                como = "falla" if imagen.get("falla") else "puesto" if any(imagen.get(k) for k in ("hercios", "brillo", "ritmo")) else "nada"
            elif luz == "servicios" and not pausados:
                como = "nada"
            elif luz == "fusible" and fundido:
                como = "fundido"
            elif clave is None or puesto is None or puesto.get(clave):
                como = "puesto"
            elif clave in esperando:
                como = "espera"
            else:
                como = "bateria" if luz == "energia" and bateria else "falla"
        salida.append({"clave": luz, "como": como, "dice": dice(luz, cual, como, pausados, imagen, fundido)})
    return salida


def estado():
    """Todo lo que enseña el tablero, menos los números que cambian a cada momento."""
    cual = actual()
    dato = _del_servicio() or {}
    base = {"modo": cual, "nombre": t(*NOMBRES[cual]), "para": t(*PARA[cual]), "desde": dato.get("desde", 0)}
    if cual == "estudio":
        suyo = estudio.estado()
        base.update(desde=suyo.get("desde", 0), luces=luces(cual, suyo.get("puesto") or {}, suyo.get("esperando") or (), fundido=suyo.get("fundido")))
    elif cual == "normal":
        base["luces"] = luces(cual)
    else:
        base["luces"] = luces(cual, dato.get("puesto") or {}, dato.get("esperando") or (), dato.get("bateria", False), dato.get("pausados") or (), dato.get("imagen"), dato.get("fundido"))
    return base


# ── Girar la perilla ─────────────────────────────────────────────────────────
def sistema(*orden):
    try:
        return subprocess.run(["systemctl", "--user", *orden], capture_output=True, text=True, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(orden, 1, "", str(error))


def impedimento(cual, aunque_grabe=False):
    """Por qué no conviene girar la perilla ahora: {"error", "texto"}, o None."""
    if escenario.ruta_estado().exists():
        return {"error": "escenario", "texto": t("Estás en el Modo Escenario. Sal de ahí primero: en vivo no se mueve nada.", "You are in Stage Mode. Leave it first: nothing changes while you are live.")}
    # El audio va primero: cambiar de modo mueve el buffer, el procesador y la memoria, y la toma lo resiente.
    if not aunque_grabe and ocupado.grabando():
        return {"error": "grabando", "texto": t("Algo está grabando en este momento. Si cambias de modo, la toma puede cortarse.", "Something is recording right now. If you change modes, the take may drop out.")}
    return None


def cambiar(cual, aunque_grabe=False):
    """Pone la perilla en esa posición. Contesta el estado, con «error» y «texto» si no se pudo."""
    cual = buscar(cual)
    if not cual:
        return {**estado(), "error": "modo", "texto": t("No conozco ese modo.", "Unknown mode.")}
    de = actual()
    if cual == de:
        return estado()
    if no := impedimento(cual, aunque_grabe):
        return {**estado(), **no}
    antes = time.time()
    if cual == "normal":
        hecho = sistema("stop", UNIDAD, estudio.UNIDAD)
    elif cual == "estudio":
        sistema("reset-failed", estudio.UNIDAD)
        hecho = sistema("start", estudio.UNIDAD)
    else:
        ruta_pedido().write_text(cual)
        sistema("reset-failed", UNIDAD)
        # De un modo del servicio a otro se reinicia: así el de antes devuelve lo suyo por el mismo camino de siempre.
        hecho = sistema("restart" if de in DEL_SERVICIO else "start", UNIDAD)
    if cual in DEL_SERVICIO or cual == "estudio":
        # Un momento para que contesten la energía, los avisos y la pantalla.
        for _ in range(30):
            dato = estudio.estado() if cual == "estudio" else _del_servicio() or {}
            if not dato.get("esperando"):
                break
            time.sleep(0.1)
    salida = estado()
    if hecho.returncode != 0 or salida["modo"] != cual:
        salida.update(error="arranque", texto=t(f"No se pudo poner el modo {t(*NOMBRES[cual])}.", f"Could not switch to {t(*NOMBRES[cual])} mode."), detalle=hecho.stderr.strip()[-200:])
    if de == "ia" and cual != "equilibrio":
        solto = comun.leer_json(ruta_solto())
        if isinstance(solto, dict) and solto.get("cuando", 0) >= antes - 1:
            salida.update(solto=solto.get("solto") or [], quedan=solto.get("quedan") or [])
    return salida


def siguiente(de=None):
    """La posición que sigue, como el botón de modos de un coche: después de la última, la primera."""
    de = de or actual()
    if de == "render":
        de = "creacion"
    return VUELTA[(VUELTA.index(de) + 1) % len(VUELTA)]
