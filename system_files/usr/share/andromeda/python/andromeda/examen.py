"""El examen: diez encargos iguales para todos, que se califican solos (examen_tareas.py).

Sirve para comparar a tus agentes, o al mismo antes y después de una actualización, y para saber qué les cuesta de una
cabina. De cada encargo quedan cuatro cosas: si quedó bien, cuántas veces usó una herramienta, cuántas le salieron mal y
cuánto tardó. Una corrida es una muestra chica: el mismo agente no contesta igual dos veces.

Cada uno se hace en una cabina nueva, con una carpeta de práctica, y las dos se borran al terminar: tus archivos y tus
cabinas no entran. Lo hace el piloto que escojas, con tu cuenta, así que nunca empieza solo.

    ~/.local/share/andromeda/examenes.json      los que has hecho. No salen de tu equipo
    $XDG_RUNTIME_DIR/andromeda/examen/va.json   el que se está haciendo, para la torre

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import contextlib
import fcntl
import os
import signal
import tempfile
import time
from pathlib import Path

from . import cabinas, comun, encargos, pilotos, tomas
from .cabinas import Fallo
from .comun import t
from .examen_tareas import TAREAS, Practica

LIMITE = 600                              # segundos para cada encargo
PASO = 0.5                                # cada cuánto se mira cómo va
CABEN = 60                                # exámenes guardados: el más viejo se va
ARRANCA = 30                              # segundos que se le dan para arrancar al que se pide desde la torre
INFO = os.environ.get("ANDROMEDA_INFO_FILE", "/usr/share/andromeda/image-info.json")


# ── Los que has hecho ────────────────────────────────────────────────────────
def ruta():
    return comun.carpeta_datos() / "examenes.json"


def _leer():
    datos = comun.leer_json(ruta())
    datos = datos if isinstance(datos, dict) else {}
    guardados = datos.get("examenes")
    hechos = [e for e in (guardados if isinstance(guardados, list) else []) if isinstance(e, dict) and isinstance(e.get("numero"), int) and isinstance(e.get("tareas"), list)]
    siguiente = datos.get("siguiente")
    return {"siguiente": max([siguiente if isinstance(siguiente, int) else 1, *(e["numero"] + 1 for e in hechos)]), "examenes": hechos}


def lista():
    """Del más viejo al más nuevo."""
    return _leer()["examenes"]


def _guardar(examen):
    with comun.json_a_solas(ruta(), _leer) as datos:
        examen["numero"] = datos["siguiente"]
        datos["siguiente"] += 1
        datos["examenes"].append(examen)
        del datos["examenes"][:-CABEN]


def borrar(numero=None):
    """Uno, o todos. Contesta cuántos se fueron."""
    with comun.json_a_solas(ruta(), _leer) as datos:
        antes = len(datos["examenes"])
        datos["examenes"] = [e for e in datos["examenes"] if numero is not None and e["numero"] != int(numero)]
        cuantos = antes - len(datos["examenes"])
    if numero is not None and not cuantos:
        raise Fallo(f"No hay un examen {int(numero)}.", f"There is no exam {int(numero)}.", "no-existe")
    return cuantos


def suma(examen):
    """Lo que dice la última fila: cuántas bien, y los totales."""
    de = lambda clave: sum(x.get(clave) or 0 for x in examen["tareas"])  # noqa: E731
    return {"bien": sum(1 for x in examen["tareas"] if x.get("bien")), "de": len(examen["tareas"]), "pasos": de("pasos"), "tropezones": de("tropezones"), "segundos": de("segundos"),
            "tokens": de("entrada") + de("salida"), "dolares": de("dolares") if any("dolares" in x for x in examen["tareas"]) else None}


def ultimos():
    """El examen más nuevo de cada agente, para ponerlos lado a lado."""
    return list({e["piloto"]: e for e in lista()}.values())


# ── El que se está haciendo ──────────────────────────────────────────────────
def carpeta_va():
    return comun.carpeta_sesion() / "examen"


@contextlib.contextmanager
def _uno_a_la_vez():
    with open(comun.carpeta_sesion() / "examen.lock", "a") as candado:
        for intento in range(5):
            try:
                fcntl.flock(candado, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if intento == 4:
                    raise Fallo("Ya hay un examen en curso.", "There is already an exam in progress.", "ocupado") from None
                time.sleep(0.1)              # a lo mejor nada más están viendo si hay uno
        yield


def _en_curso():
    """Lo dice el candado, no el número del proceso: con el tiempo, ese le toca a otro."""
    with open(comun.carpeta_sesion() / "examen.lock", "a") as candado:
        try:
            fcntl.flock(candado, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except OSError:
            return True
    return False


def va():
    """{"piloto", "n", "de", "clave", "hechas"}; con «n» en cero, apenas va a empezar. {"piloto", "fallo"} si el último no
    pudo ni empezar, y None si no hay."""
    datos = comun.leer_json(carpeta_va() / "va.json")
    if not isinstance(datos, dict) or not datos.get("piloto"):
        return None
    if datos.get("fallo"):
        return datos
    if datos.get("n"):
        return datos if _en_curso() else None                                # si no, se interrumpió de golpe
    return datos if time.time() - datos.get("desde", 0) < ARRANCA else None  # se pidió desde la torre


def _apuntar(**como):
    comun.escribir_json(carpeta_va() / "va.json", como)


def _olvidar():
    (carpeta_va() / "va.json").unlink(missing_ok=True)


def boleta():
    """Todo lo que se enseña en la torre: las tareas, el último examen de cada quien y el que va."""
    columnas = [{**{k: e.get(k, "") for k in ("numero", "piloto", "version", "modelo")}, "cuando": comun.fecha(e["cuando"], False), "tareas": {x["clave"]: _celda(x) for x in e["tareas"]},
                 "cifras": _cifras(e)} for e in ultimos()[-3:]]
    este = va()
    if este:
        este = {**{k: este.get(k) for k in ("piloto", "n", "de", "clave", "fallo")}, "tareas": {x["clave"]: _celda(x) for x in este.get("hechas", [])}}
    return {"tareas": [{"clave": x.clave, "titulo": x.titulo, "mide": x.mide} for x in TAREAS], "columnas": columnas, "va": este}


def _celda(x):
    return {"bien": bool(x.get("bien")), "tiempo": comun.minutos(x.get("segundos") or 0), "motivo": str(x.get("motivo") or "")}


def _cifras(examen):
    s = suma(examen)
    return {"bien": t(f"{s['bien']} de {s['de']}", f"{s['bien']} of {s['de']}"), "tiempo": comun.minutos(s["segundos"]), "pasos": str(s["pasos"]), "mal": s["tropezones"]}


def unidad(cual):
    return f"andromeda-examen@{cual}.service"


def _puede(cual):
    if cual not in pilotos.PILOTOS:
        raise Fallo(f"El examen lo hacen los pilotos: {', '.join(pilotos.PILOTOS)}.", f"Pilots take the exam: {', '.join(pilotos.PILOTOS)}.", "piloto")
    if not pilotos.buscar(cual):
        raise Fallo(f"{pilotos.PILOTOS[cual].nombre} no está instalado en este equipo.", f"{pilotos.PILOTOS[cual].nombre} is not installed on this computer.", "piloto")


def desde_la_torre(cual):
    """Lo empieza aparte: sigue aunque salgas de la torre."""
    _puede(cual)
    if _en_curso():
        raise Fallo("Ya hay un examen en curso.", "There is already an exam in progress.", "ocupado")
    _apuntar(piloto=cual, desde=time.time(), n=0, de=len(TAREAS), clave="", hechas=[])         # mientras arranca
    hecho = cabinas.sistema("start", "--no-block", unidad(cual))
    if hecho.returncode:
        _olvidar()
        raise Fallo(f"No se pudo empezar el examen. {hecho.stderr.strip()[-200:]}", f"The exam could not start. {hecho.stderr.strip()[-200:]}", "arranque")


def parar():
    """Lo haya empezado la torre o la terminal. Alcanza a recoger lo suyo antes de irse."""
    este = va()
    if este and este.get("n"):
        os.kill(int(este["pid"]), signal.SIGTERM)
    elif este and not este.get("fallo"):
        cabinas.sistema("stop", "--no-block", unidad(este["piloto"]))
        _olvidar()


# ── Hacerlo ──────────────────────────────────────────────────────────────────
def escoger(claves=(), internet=True):
    """Las tareas que se van a hacer: todas, o las que digas."""
    todas = {x.clave: x for x in TAREAS}
    raras = [c for c in claves if c not in todas]
    if raras:
        raise Fallo(f"No hay una tarea «{raras[0]}». Son: {', '.join(todas)}.", f"There is no task “{raras[0]}”. They are: {', '.join(todas)}.", "no-existe")
    suyas = [x for x in TAREAS if (x.clave in claves or not claves) and (internet or not x.internet)]
    if not suyas:
        raise Fallo("Así no queda ninguna tarea.", "That leaves no tasks.", "vacio")
    return suyas



def _titulo_libre():
    """«Examen», o «Examen 2» si así se llama una cabina tuya. La que haya dejado un examen interrumpido se borra."""
    for n in range(1, 100):
        titulo = t("Examen", "Exam") + (f" {n}" if n > 1 else "")
        otra = cabinas.leer(cabinas.nombre_seguro(titulo))
        if otra and otra.get("examen"):
            cabinas.borrar(otra["nombre"])
        elif otra:
            continue
        return titulo
    raise Fallo("Tienes demasiadas cabinas que se llaman «Examen».", "You have too many booths called “Exam”.", "ya-existe")


def una(tarea, cual, limite=LIMITE, al_avanzar=lambda tira: None):
    """Un encargo de principio a fin: lo prepara, lo manda, espera y lo revisa. Pase lo que pase, no deja nada."""
    base, nombre, numero = tempfile.mkdtemp(prefix="andromeda-examen-", dir="/var/tmp"), "", 0

    def corre(orden):
        while (cabinas.estado(nombre) or {}).get("pausa"):
            time.sleep(PASO)
        r = cabinas.hablar(nombre, {"hacer": "terminal", "orden": orden, "segundos": 30, "persona": True}, espera=60)
        return (1, r.get("mensaje", "")) if r.get("error") or r.get("sigue") else (r["codigo"], r["texto"])

    def copias():
        conf = cabinas.leer(nombre)
        return [(tomas.copia(nombre, n, c["dentro"]), str(tomas.leer(nombre, n).get("nota") or "")) for n in tomas.numeros(nombre) for c in tomas.de_tomas(conf)]
    try:
        practica = Practica(tarea, base, corre, copias)
        conf = cabinas.nueva(_titulo_libre(), [(str(practica.carpeta), tarea.modo)], internet=tarea.internet)
        nombre = conf["nombre"]
        cabinas.guardar({**conf, "examen": True, "piloto": cual})
        numero = encargos.nuevo(tarea.pide)["numero"]
        encargos.mandar(numero, nombre, examen=True)
        tira, quieta, preguntas = _esperar(numero, nombre, tarea, limite, al_avanzar)
        motivo = t(f"no terminó en {round(limite / 60)} minutos", f"did not finish in {round(limite / 60)} minutes") if tira["estado"] == "vuela" else ""
        practica.usadas = tira["usadas"]
        motivo = motivo or tira["fallo"] or tarea.revisa(practica)
        return {"clave": tarea.clave, "bien": not motivo, "motivo": motivo, "segundos": round(max(0.0, (tira["llego"] or time.time()) - (tira["leido"] or tira["salio"]) - quieta), 1),
                "pasos": tira["pasos"], "tropezones": tira["tropezones"], "usadas": tira["usadas"], "preguntas": preguntas, **tira["quien"], **tira["gasto"]}
    finally:
        if nombre:
            cabinas.sistema("stop", encargos.unidad_piloto(nombre))
        if numero:
            with contextlib.suppress(Fallo):                  # a lo mejor ya la quitaste tú
                encargos.tirar(numero, prestado=True)
        if nombre and cabinas.leer(nombre):
            cabinas.borrar(nombre)
        cabinas.quitar(Path(base))


def _esperar(numero, nombre, tarea, limite, al_avanzar):
    """Hasta que la entregue y se vaya, o se le acabe el tiempo. Lo que la cabina esté en pausa no cuenta."""
    empezo, quieta, preguntas = time.monotonic(), 0.0, 0
    while True:
        tira = next((e for e in encargos.lista() if e["numero"] == numero), None)
        if not tira or tira["estado"] == "espera":
            raise Fallo("Se cerró la cabina del examen, así que hasta aquí llegó.", "The exam booth was closed, so this is as far as it goes.", "cerrada")
        va = cabinas.estado(nombre) or {}
        if tira["estado"] == "llego":
            # Todavía le falta despedirse, y ahí dice cuánto gastó: se lee otra vez, ya que se fue.
            if cabinas.sistema("is-active", encargos.unidad_piloto(nombre)).stdout.strip() not in ("active", "activating", "deactivating") or time.time() - tira["llego"] > 60:
                return next((e for e in encargos.lista() if e["numero"] == numero), tira), quieta, preguntas
        elif va.get("pausa") or va.get("control") == "persona":
            quieta += PASO
        elif time.monotonic() - empezo - quieta > limite:
            return tira, quieta, preguntas
        if va.get("mano"):
            si = bool(tarea.contesta) and not va["mano"]["pantalla"]
            preguntas += 1
            with contextlib.suppress(Fallo):
                cabinas.hablar(nombre, {"hacer": "contestar", "numero": va["mano"]["numero"], "texto": tarea.contesta, "no": not si}, espera=10)
        al_avanzar(tira)
        time.sleep(PASO)


def hacer(cual, tareas=TAREAS, limite=LIMITE, avisa=lambda que, *datos: None):
    """El examen de un piloto. «avisa» recibe ("empieza", n, tarea), ("va", tira) y ("quedo", tarea, resultado)."""
    _puede(cual)
    hechas, fallo = [], ""
    with _uno_a_la_vez():
        try:
            for n, tarea in enumerate(tareas, 1):
                _apuntar(piloto=cual, pid=os.getpid(), n=n, de=len(tareas), clave=tarea.clave, hechas=hechas)
                avisa("empieza", n, tarea)
                resultado = una(tarea, cual, limite, lambda tira: avisa("va", tira))
                if not resultado["pasos"] and resultado["motivo"] and not hechas:
                    raise Fallo(f"No pudo ni empezar. {resultado['motivo']}", f"It could not even start. {resultado['motivo']}", "piloto")
                hechas.append(resultado)
                avisa("quedo", tarea, resultado)
        except (Fallo, OSError) as error:
            fallo = str(error)
            raise
        finally:
            if fallo:
                _apuntar(piloto=cual, fallo=fallo)
            else:
                _olvidar()
    de_todas = lambda clave: next((x[clave] for x in hechas if x.get(clave)), "")  # noqa: E731
    info = comun.leer_json(INFO)
    examen = {"cuando": time.time(), "piloto": cual, "version": de_todas("version"), "modelo": de_todas("modelo"), "sistema": str(info.get("version", "")) if isinstance(info, dict) else "",
              "tareas": [{k: v for k, v in x.items() if k not in ("cliente", "version", "modelo")} for x in hechas]}
    _guardar(examen)
    return examen
