"""Encargos: lo que le pides a tus agentes, en tiras de vuelo.

Una tira se escribe en la torre (la cara Cabinas del Cubo) o con «andromeda cabina encargo»:

    espera      en la bahía, sin cabina todavía
    vuela       en una cabina, una a la vez: el agente la lee, cuenta en qué va y la entrega (cabina_mcp.py)
    llego       aterrizó. Falta que la revises: te la quedas, que la repita, o no te sirve

Quien la atiende es el agente que tú conectes a esa cabina. Andromeda no trae ninguno: si tienes uno
instalado que sepamos llamar (hoy, Claude Code), la cabina puede despertarlo sola con cada encargo;
de fábrica, no lo hace.

    ~/.local/share/andromeda/encargos.json          las tiras
    $XDG_RUNTIME_DIR/andromeda/agentes/NOMBRE.json  quién está conectado a esa cabina

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from . import cabinas, comun, tomas
from .cabinas import Fallo
from .comun import t

LARGO = 4000                              # letras en un encargo
FRASE = 200                               # y en lo que cuenta el agente mientras trabaja
ESTADOS = ("espera", "vuela", "llego")
DE_FABRICA = {"numero": 0, "texto": "", "nota": "", "cabina": "", "estado": "espera", "creado": 0.0, "salio": 0.0, "leido": 0.0,
              "avance": "", "llego": 0.0, "entrega": "", "fallo": "", "vueltas": 0}


def ruta():
    return comun.carpeta_datos() / "encargos.json"


# ── Las tiras ────────────────────────────────────────────────────────────────
def _leer():
    datos = comun.leer_json(ruta())
    datos = datos if isinstance(datos, dict) else {}
    guardadas = datos.get("tiras")
    tiras = [{**DE_FABRICA, **{k: v for k, v in e.items() if k in DE_FABRICA and isinstance(v, str) == isinstance(DE_FABRICA[k], str)}}
             for e in (guardadas if isinstance(guardadas, list) else []) if isinstance(e, dict) and isinstance(e.get("numero"), int) and e.get("estado") in ESTADOS]
    siguiente = datos.get("siguiente")
    return {"siguiente": max([siguiente if isinstance(siguiente, int) else 1, *(e["numero"] + 1 for e in tiras)]), "tiras": tiras}


def _abiertas():
    """Las tiras, sin que nadie más las cambie mientras tanto. Al salir se guardan, si cambiaron."""
    return comun.json_a_solas(ruta(), _leer)


def lista():
    return _leer()["tiras"]


def _cual(datos, numero):
    tira = next((e for e in datos["tiras"] if e["numero"] == int(numero)), None)
    if not tira:
        raise Fallo(f"No hay un encargo {int(numero):02d}.", f"There is no request {int(numero):02d}.", "no-existe")
    return tira


def _volando(datos, cabina):
    return next((e for e in datos["tiras"] if e["estado"] == "vuela" and e["cabina"] == cabina), None)


def en(cabina):
    """La tira que está en esa cabina, o None."""
    return _volando(_leer(), cabina)


def nuevo(texto):
    """Una tira más en la bahía."""
    limpio = re.sub(r"[^\S\n]+", " ", re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", str(texto))).strip()[:LARGO]
    if not limpio:
        raise Fallo("Escribe qué quieres que haga.", "Write what you want done.", "vacio")
    with _abiertas() as datos:
        tira = {**DE_FABRICA, "numero": datos["siguiente"], "texto": limpio, "creado": time.time()}
        datos["siguiente"] += 1
        datos["tiras"].append(tira)
    return tira


def mandar(numero, cabina, nota=None):
    """La asigna a una cabina, la abre y, si tiene piloto, lo despierta."""
    conf = cabinas.existe(cabina)
    with _abiertas() as datos:
        tira = _cual(datos, numero)
        otra = _volando(datos, cabina)
        if otra and otra is not tira:
            raise Fallo(f"«{conf['titulo']}» todavía está con el encargo {otra['numero']:02d}.", f"“{conf['titulo']}” is still on request {otra['numero']:02d}.", "ocupada")
        if tira["estado"] == "vuela" and tira["cabina"] != cabina:
            _aterrizar_piloto(tira["cabina"])
        tira.update(cabina=cabina, estado="vuela", salio=time.time(), leido=0.0, avance="", llego=0.0, entrega="", fallo="", vueltas=tira["vueltas"] + 1)
        if nota is not None:
            tira["nota"] = str(nota).strip()[:LARGO]
    if piloto_de(conf):
        despegar(cabina)
    else:
        cabinas.sistema("start", "--no-block", cabinas.unidad(cabina))
    return tira


def regresar(numero):
    """De vuelta a la bahía, venga de donde venga."""
    with _abiertas() as datos:
        tira = _cual(datos, numero)
        if tira["estado"] == "vuela":
            _aterrizar_piloto(tira["cabina"])
        tira.update(cabina="", estado="espera", salio=0.0, leido=0.0, avance="", llego=0.0, entrega="", fallo="")
    return tira


def tirar(numero):
    with _abiertas() as datos:
        tira = _cual(datos, numero)
        if tira["estado"] == "vuela":
            _aterrizar_piloto(tira["cabina"])
        datos["tiras"].remove(tira)
    return tira


# ── Lo que hace el agente, por MCP ───────────────────────────────────────────
def leer(cabina):
    """La tira de esta cabina, y apunta que ya la leyó. None si no hay."""
    with _abiertas() as datos:
        tira = _volando(datos, cabina)
        if tira and not tira["leido"]:
            tira["leido"] = time.time()
    return tira


def avance(cabina, frase):
    """En qué va, en una frase. None si esta cabina no tiene encargo."""
    with _abiertas() as datos:
        tira = _volando(datos, cabina)
        if tira:
            tira["leido"] = tira["leido"] or time.time()
            tira["avance"] = comun.en_un_renglon(frase, FRASE)
    return tira


def entregar(cabina, resumen, fallo="", numero=None):
    """Aterriza la tira de esta cabina (solo si es ese número, cuando se dice)."""
    with _abiertas() as datos:
        tira = _volando(datos, cabina)
        if not tira or numero not in (None, tira["numero"]):
            return None
        tira.update(estado="llego", llego=time.time(), entrega=str(resumen).strip()[:LARGO], fallo=str(fallo)[:FRASE])
    conf = cabinas.leer(cabina) or {"titulo": cabina}
    if not en_la_torre():
        comun.avisar(t(f"{conf['titulo']} aterrizó", f"{conf['titulo']} landed") if not fallo else t(f"{conf['titulo']} no llegó", f"{conf['titulo']} did not make it"),
                     f"{tira['numero']:02d} · {titulo(tira)}", "andromeda-torre", t("Cabinas", "Booths"))
    return tira


def titulo(tira, largo=80):
    """El primer renglón, para las tiras y los avisos."""
    uno = tira["texto"].split("\n")[0]
    return uno if len(uno) <= largo else uno[:largo - 1].rstrip() + "…"


def en_la_torre():
    """¿La persona está ahí? Entonces lo ve sin que haga falta un aviso."""
    from . import cubo
    return cubo.estado()["cara"] == "torre"


# ── La entrega: lo que queda en tus carpetas ─────────────────────────────────
def entrega(numero):
    """La tira y lo que cambió en las carpetas que compartiste con esa cabina, para revisarlo."""
    tira = _cual(_leer(), numero)
    conf = cabinas.leer(tira["cabina"])
    cambios, toma = [], 0
    if conf:
        cambios = [{"que": c["que"], "carpeta": c["carpeta"], "ruta": c["ruta"], "donde": c["completa"]} for c in cabinas.cambios(conf["nombre"])]
        toma = _toma(conf)
        if toma:
            cambios += [{"que": c["que"], "carpeta": c["carpeta"], "ruta": c["ruta"], "donde": c["aqui"]} for c in tomas.cambios(conf["nombre"], toma, faltan=True)]
    return {**tira, "titulo": conf["titulo"] if conf else tira["cabina"], "toma": toma, "cambios": cambios[:200], "cuantos": len(cambios)}


def _toma(conf):
    """La toma con lo que se acaba de entregar; 0 si no trabaja en tomas."""
    return tomas.puesta(conf) if tomas.de_tomas(conf) and tomas.numeros(conf["nombre"]) else 0


def quedarme(numero):
    """Te quedas con lo que hizo: pasa a tu carpeta (si trabajó en una copia) y ya no se cuenta como cambio."""
    tira = _cual(_leer(), numero)
    conf = cabinas.leer(tira["cabina"])
    if conf:
        toma = _toma(conf)
        if toma and tomas.cambios(conf["nombre"], toma, faltan=True):
            tomas.elegir(conf["nombre"], toma)
        cabinas.aceptar(conf["nombre"])
    return tirar(numero)


def repetir(numero, nota=""):
    """Que lo haga otra vez, con lo que le digas. Si trabaja en tomas, en una nueva: la de antes se queda."""
    tira = _cual(_leer(), numero)
    conf = cabinas.existe(tira["cabina"])
    if _toma(conf) and tomas.cambios(conf["nombre"], _toma(conf), faltan=True):
        if cabinas.estado(conf["nombre"]):
            cabinas.hablar(conf["nombre"], {"hacer": "toma", "persona": True}, espera=120)
        else:
            tomas.empezar(conf)
    return mandar(numero, tira["cabina"], nota)


def no_sirve(numero):
    """Deja tus carpetas como estaban. Lo que se haya hecho en una toma se queda en su estante, sin pasar a tu carpeta."""
    tira = _cual(_leer(), numero)
    if cabinas.leer(tira["cabina"]):
        cabinas.deshacer(tira["cabina"], "rw")
    return tirar(numero)


# ── Quién la atiende ─────────────────────────────────────────────────────────
def carpeta_agentes():
    return comun.carpeta_sesion() / "agentes"


def llego_agente(cabina, cliente):
    """Apunta qué agente se conectó. Al irse él, el apunte deja de contar solo."""
    comun.escribir_json(carpeta_agentes() / f"{cabina}.json", {"pid": os.getpid(), "cliente": str(cliente)[:60], "desde": time.time()})


def agente(cabina):
    """El que está conectado ahora a esa cabina: su nombre, o ""."""
    datos = comun.leer_json(carpeta_agentes() / f"{cabina}.json")
    try:
        os.kill(int(datos["pid"]), 0)
        return str(datos["cliente"]) or "MCP"
    except (TypeError, KeyError, ValueError, OSError):
        return ""


def _buscar(programa):
    """También donde lo ponen los instaladores para una sola cuenta, que una sesión gráfica no siempre mira."""
    otras = [comun.casa() / ".local/bin", comun.casa() / ".npm-global/bin", Path("/home/linuxbrew/.linuxbrew/bin")]
    return shutil.which(programa) or shutil.which(programa, path=os.pathsep.join(map(str, otras))) or ""


# Cuando levanta la mano se queda esperándote en esa misma llamada, sin gastar nada mientras: que Claude Code no la dé
# por perdida a la media hora ni la mande al fondo a los dos minutos. https://code.claude.com/docs/en/env-vars
SIN_PRISA = {"CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT": "0", "CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS": "0"}


def _claude(programa, cabina):
    """Claude Code sin ventana, y nada más con lo de su cabina: sin sus herramientas de archivos ni de terminal,
    y sin poder pedir otras. https://code.claude.com/docs/en/cli-reference"""
    servidores = {"mcpServers": {"cabina": {"command": "andromeda", "args": ["cabina", "mcp", cabina]}}}
    return [programa, "--print", "--output-format", "text", "--no-session-persistence", "--permission-mode", "dontAsk", "--tools", "",
            "--allowedTools", "mcp__cabina", "--strict-mcp-config", "--mcp-config", json.dumps(servidores), "--",
            t("Atiendes una cabina de la torre de control de Andromeda Linux. Lee tu encargo con la herramienta «encargo», hazlo dentro de la cabina, cuenta en qué vas con «avance» y, al terminar, usa «entregar». Si no puedes seguir sin la persona, llámala con «levantar_mano».",
              "You are in charge of a booth in the Andromeda Linux control tower. Read your request with the “encargo” tool, do it inside the booth, say how it is going with “avance” and, when you finish, use “entregar”. If you cannot go on without the person, call them with “levantar_mano”.")]


PILOTOS = {"claude": ("Claude Code", _claude, SIN_PRISA)}


def pilotos():
    """Los que sabemos llamar, y si están instalados."""
    return [{"id": cual, "nombre": nombre, "hay": bool(_buscar(cual))} for cual, (nombre, *_) in PILOTOS.items()]


def piloto_de(conf):
    """El que despierta sola la cabina; "" si lo conectas tú."""
    return conf.get("piloto") if conf.get("piloto") in PILOTOS else ""


def poner_piloto(cabina, cual):
    conf = cabinas.existe(cabina)
    if cual and cual not in PILOTOS:
        raise Fallo(f"No sé llamar a «{cual}». Conéctalo tú: andromeda cabina conectar {cabina}", f"I do not know how to call “{cual}”. Connect it yourself: andromeda cabina connect {cabina}", "piloto")
    if cual and not _buscar(cual):
        raise Fallo(f"{PILOTOS[cual][0]} no está instalado en este equipo.", f"{PILOTOS[cual][0]} is not installed on this computer.", "piloto")
    conf["piloto"] = cual
    cabinas.guardar(conf)
    if cual and (en(cabina) or {"leido": 1})["leido"] == 0:
        despegar(cabina)                  # ya había una tira esperándolo
    return cual


def unidad_piloto(cabina):
    return f"andromeda-piloto@{cabina}.service"


def despegar(cabina):
    cabinas.sistema("restart", "--no-block", unidad_piloto(cabina))


def _aterrizar_piloto(cabina):
    cabinas.sistema("thaw", unidad_piloto(cabina))        # congelado no recibe la señal
    cabinas.sistema("stop", "--no-block", unidad_piloto(cabina))


def se_cierra(cabina):
    """Cerraste la cabina a medio encargo: la tira vuelve a la bahía, y su piloto no la abre otra vez."""
    tira = en(cabina)
    if tira:
        regresar(tira["numero"])


def volar(cabina):
    """Lo corre andromeda-piloto@.service: despierta al agente con su encargo y espera a que termine."""
    conf = cabinas.existe(cabina)
    tira, cual = en(cabina), piloto_de(conf)
    if not tira or not cual:
        return 0
    numero, nombre, programa = tira["numero"], PILOTOS[cual][0], _buscar(cual)
    try:
        if not programa:
            raise Fallo(f"{nombre} ya no está instalado.", f"{nombre} is no longer installed.", "piloto")
        while cabinas.encender(cabina).get("pausa"):
            time.sleep(1)                 # todavía no despierta a nadie: no gasta mientras no pueda trabajar
        # En una carpeta vacía: así no recoge instrucciones ni permisos de ninguna otra.
        with tempfile.TemporaryDirectory(prefix="andromeda-piloto-") as vacia:
            hecho = subprocess.run(PILOTOS[cual][1](programa, cabina), cwd=vacia, env={**os.environ, **PILOTOS[cual][2]}, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True, errors="replace")
    except (Fallo, OSError) as error:
        entregar(cabina, "", str(error), numero)
        return 1
    dicho = hecho.stdout.strip()
    print(dicho[-LARGO:], file=sys.stderr, flush=True)
    if hecho.returncode:
        entregar(cabina, dicho, t(f"{nombre} se detuvo antes de terminar (código {hecho.returncode}).", f"{nombre} stopped before finishing (code {hecho.returncode})."), numero)
    else:
        entregar(cabina, dicho, "", numero)          # si ya la entregó él mismo, esto no hace nada
    return hecho.returncode


def se_cayo(cabina):
    """Lo corre systemd al terminar el piloto, también si fue de golpe."""
    tira = en(cabina)
    if tira and os.environ.get("SERVICE_RESULT", "success") != "success":
        entregar(cabina, "", t("El piloto se cayó antes de terminar.", "The pilot crashed before finishing."), tira["numero"])
