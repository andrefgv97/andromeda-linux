"""Encargos: lo que le pides a tus agentes, en tiras de vuelo.

Una tira se escribe en la torre (la cara Cabinas del Cubo) o con «andromeda cabina encargo»:

    espera      en la bahía, sin cabina todavía
    vuela       en una cabina, una a la vez: el agente la lee, cuenta en qué va y la entrega (cabina_mcp.py)
    llego       aterrizó. Falta que la revises: te la quedas, que la repita, o no te sirve

Quien la atiende es el agente que tú conectes a esa cabina. Andromeda no trae ninguno: si tienes uno
instalado que sepamos llamar (pilotos.py), la cabina puede despertarlo sola con cada encargo; de fábrica,
no lo hace. De cada vuelta se cuenta cuántas veces usó una herramienta, cuántas salieron mal y, si lo
dice él, cuánto gastó.

    ~/.local/share/andromeda/encargos.json          las tiras
    $XDG_RUNTIME_DIR/andromeda/agentes/NOMBRE.json  quién está conectado a esa cabina

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import collections
import copy
import os
import re
import subprocess
import sys
import tempfile
import threading
import time

from . import cabinas, comun, pilotos, tomas
from .cabinas import Fallo
from .comun import t
from .pilotos import PILOTOS

LARGO = 4000                              # letras en un encargo
FRASE = 200                               # en lo que cuenta el agente mientras trabaja
QUEJA = 400                               # y en por qué no llegó
ESTADOS = ("espera", "vuela", "llego")
CUENTA = {"pasos": 0, "tropezones": 0, "usadas": {}, "quien": {}, "gasto": {}}        # lo de esta vuelta: empieza de cero en cada una
DE_FABRICA = {"numero": 0, "texto": "", "nota": "", "cabina": "", "estado": "espera", "creado": 0.0, "salio": 0.0, "leido": 0.0,
              "avance": "", "llego": 0.0, "entrega": "", "fallo": "", "vueltas": 0, **CUENTA}


def ruta():
    return comun.carpeta_datos() / "encargos.json"


# ── Las tiras ────────────────────────────────────────────────────────────────
def _de_su_clase(clave, valor):
    """Letras donde van letras, y así: el archivo lo pudo tocar cualquiera."""
    suyo = DE_FABRICA.get(clave)
    return suyo is not None and any(isinstance(valor, c) and isinstance(suyo, c) for c in (str, dict, (int, float)))


def _leer():
    datos = comun.leer_json(ruta())
    datos = datos if isinstance(datos, dict) else {}
    guardadas = datos.get("tiras")
    tiras = [copy.deepcopy(DE_FABRICA) | {k: v for k, v in e.items() if _de_su_clase(k, v)}
             for e in (guardadas if isinstance(guardadas, list) else []) if isinstance(e, dict) and isinstance(e.get("numero"), int) and e.get("estado") in ESTADOS]
    siguiente = datos.get("siguiente")
    return {"siguiente": max([siguiente if isinstance(siguiente, int) else 1, *(e["numero"] + 1 for e in tiras)]), "tiras": tiras}


def _abiertas():
    """Las tiras, sin que nadie más las cambie mientras tanto. Al salir se guardan, si cambiaron."""
    return comun.json_a_solas(ruta(), _leer)


def lista():
    return _leer()["tiras"]


def siguiente():
    """El número que llevará la próxima. No es la última más uno: las que ya se fueron también contaron."""
    return _leer()["siguiente"]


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
        tira = copy.deepcopy(DE_FABRICA) | {"numero": datos["siguiente"], "texto": limpio, "creado": time.time()}
        datos["siguiente"] += 1
        datos["tiras"].append(tira)
    return tira


def mandar(numero, cabina, nota=None, examen=False):
    """La asigna a una cabina, la abre y, si tiene piloto, lo despierta."""
    conf = cabinas.existe(cabina)
    if conf.get("examen") and not examen:
        raise Fallo("Esa cabina es de un examen y se borra al terminar. Escoge otra.", "That booth belongs to an exam and is deleted afterwards. Choose another one.", "examen")
    with _abiertas() as datos:
        tira = _cual(datos, numero)
        otra = _volando(datos, cabina)
        if otra and otra is not tira:
            raise Fallo(f"«{conf['titulo']}» todavía está con el encargo {otra['numero']:02d}.", f"“{conf['titulo']}” is still on request {otra['numero']:02d}.", "ocupada")
        if tira["estado"] == "vuela" and tira["cabina"] != cabina:
            _aterrizar_piloto(tira["cabina"])
        tira.update(cabina=cabina, estado="vuela", salio=time.time(), leido=0.0, avance="", llego=0.0, entrega="", fallo="", vueltas=tira["vueltas"] + 1, **copy.deepcopy(CUENTA))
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
        tira.update(cabina="", estado="espera", salio=0.0, leido=0.0, avance="", llego=0.0, entrega="", fallo="", **copy.deepcopy(CUENTA))
    return tira


def tirar(numero, prestado=False):
    """Con «prestado» su número se puede volver a usar, si todavía no salió otra: los exámenes no gastan los tuyos."""
    with _abiertas() as datos:
        tira = _cual(datos, numero)
        if tira["estado"] == "vuela":
            _aterrizar_piloto(tira["cabina"])
        datos["tiras"].remove(tira)
        if prestado and datos["siguiente"] == tira["numero"] + 1:
            datos["siguiente"] = tira["numero"]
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


def paso(cabina, herramienta, quien=None):
    """Usó una herramienta: se cuenta en su tira. Contesta el número de la tira, o 0 si esta cabina no tiene encargo."""
    with _abiertas() as datos:
        tira = _volando(datos, cabina)
        if not tira:
            return 0
        tira["pasos"] += 1
        tira["usadas"][herramienta] = tira["usadas"].get(herramienta, 0) + 1
        tira["quien"].update({k: comun.en_un_renglon(v, 60) for k, v in (quien or {}).items() if v})
        return tira["numero"]


def tropezon(numero):
    """Lo último que usó salió mal. Va por número: entregar también puede salir mal, y para entonces ya no vuela."""
    _apuntar(numero, lambda tira: tira.update(tropezones=tira["tropezones"] + 1))


def gasto(numero, cuanto):
    """Lo que dijo que gastó, al irse."""
    _apuntar(numero, lambda tira: tira.update(gasto=cuanto))


def _apuntar(numero, que):
    with _abiertas() as datos:
        tira = next((e for e in datos["tiras"] if e["numero"] == numero), None)
        if tira:                             # si no, ya la quitaste
            que(tira)


def entregar(cabina, resumen, fallo="", numero=None):
    """Aterriza la tira de esta cabina (solo si es ese número, cuando se dice)."""
    with _abiertas() as datos:
        tira = _volando(datos, cabina)
        if not tira or numero not in (None, tira["numero"]):
            return None
        # También cuentan sus órdenes que terminaron con error, aunque la terminal haya servido.
        con_error = sum(1 for c in cabinas.comandos(cabina) if c["cuando"] >= tira["salio"] and c.get("codigo") and not c.get("persona"))
        tira.update(estado="llego", llego=time.time(), entrega=str(resumen).strip()[:LARGO], fallo=str(fallo)[:QUEJA], tropezones=tira["tropezones"] + con_error)
    conf = cabinas.leer(cabina) or {"titulo": cabina}
    if not conf.get("examen") and not en_la_torre():             # diez avisos seguidos no le sirven a nadie: examen.py da uno al final
        comun.avisar(t(f"{conf['titulo']} aterrizó", f"{conf['titulo']} landed") if not fallo else t(f"{conf['titulo']} no llegó", f"{conf['titulo']} did not make it"),
                     f"{tira['numero']:02d} · {titulo(tira)}", "andromeda-torre", t("Cabinas", "Booths"))
    return tira


def titulo(tira, largo=80):
    """El primer renglón, para las tiras y los avisos."""
    uno = tira["texto"].split("\n")[0]
    return uno if len(uno) <= largo else uno[:largo - 1].rstrip() + "…"


def cifras(pasos, tropezones, segundos, tokens=0):
    """«14 pasos · 2 salieron mal · 3:20 · 45 mil tokens»: lo que le tomó."""
    if tokens >= 1_000_000:
        dichos = t(f"{tokens / 1e6:.1f} millones de tokens", f"{tokens / 1e6:.1f}M tokens")
    else:
        dichos = t(f"{round(tokens / 1000)} mil tokens", f"{round(tokens / 1000)}k tokens") if tokens >= 1000 else f"{tokens} tokens" if tokens else ""
    mal = comun.cuantos(tropezones, t("salió mal", "went wrong"), t("salieron mal", "went wrong")) if tropezones else ""
    return " · ".join(filter(None, (comun.cuantos(pasos, t("paso", "step"), t("pasos", "steps")), mal, comun.minutos(segundos), dichos)))


def cuenta(tira):
    """Lo mismo, de una tira que ya aterrizó; "" si la atendió alguien que no usó ninguna herramienta."""
    if tira["estado"] != "llego" or not tira["pasos"]:
        return ""
    return cifras(tira["pasos"], tira["tropezones"], tira["llego"] - (tira["leido"] or tira["salio"]), sum(tira["gasto"].get(k) or 0 for k in ("entrada", "salida")))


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
    return {**tira, "titulo": conf["titulo"] if conf else tira["cabina"], "toma": toma, "cambios": cambios[:200], "cuantos": len(cambios), "cuenta": cuenta(tira)}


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


def piloto_de(conf):
    """El que despierta sola la cabina; "" si lo conectas tú."""
    return conf.get("piloto") if conf.get("piloto") in PILOTOS else ""


def poner_piloto(cabina, cual):
    conf = cabinas.existe(cabina)
    if cual and cual not in PILOTOS:
        raise Fallo(f"No sé llamar a «{cual}». Conéctalo tú: andromeda cabina conectar {cabina}", f"I do not know how to call “{cual}”. Connect it yourself: andromeda cabina connect {cabina}", "piloto")
    if cual and not pilotos.buscar(cual):
        raise Fallo(f"{PILOTOS[cual].nombre} no está instalado en este equipo.", f"{PILOTOS[cual].nombre} is not installed on this computer.", "piloto")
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


def _correr(orden, carpeta, entorno):
    """Corre el programa y espera a que termine. Lo que se queja se ve de una vez en el diario, y el final se guarda:
    si se detiene, ahí suele estar el porqué."""
    with subprocess.Popen(orden, cwd=carpeta, env=entorno, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace") as programa:
        quejas = collections.deque(maxlen=8)

        def oir():
            for renglon in programa.stderr:
                print(renglon, end="", file=sys.stderr, flush=True)
                quejas.append(renglon.strip())
        oido = threading.Thread(target=oir, daemon=True)
        oido.start()
        salida = programa.stdout.read()
        oido.join(5)
    return programa.returncode, salida, "\n".join(filter(None, quejas))


def volar(cabina):
    """Lo corre andromeda-piloto@.service: despierta al agente con su encargo y espera a que termine."""
    conf = cabinas.existe(cabina)
    tira, cual = en(cabina), piloto_de(conf)
    if not tira or not cual:
        return 0
    numero, suyo, programa = tira["numero"], PILOTOS[cual], pilotos.buscar(cual)
    try:
        if not programa:
            raise Fallo(f"{suyo.nombre} ya no está instalado.", f"{suyo.nombre} is no longer installed.", "piloto")
        while cabinas.encender(cabina).get("pausa"):
            time.sleep(1)                 # todavía no despierta a nadie: no gasta mientras no pueda trabajar
        # En una carpeta vacía: así no recoge instrucciones ni permisos de ninguna otra.
        with tempfile.TemporaryDirectory(prefix="andromeda-piloto-") as vacia:
            codigo, salida, quejas = _correr(suyo.arma(programa, cabina), vacia, pilotos.entorno(programa, **suyo.entorno))
    except (Fallo, OSError, subprocess.SubprocessError) as error:
        entregar(cabina, "", str(error), numero)
        return 1
    dicho, cuanto = suyo.lee(salida)
    dicho = dicho or (quejas if codigo else "")
    print(dicho[-LARGO:], file=sys.stderr, flush=True)
    gasto(numero, cuanto)
    if not codigo:
        entregar(cabina, dicho, "", numero)          # si ya la entregó él mismo, esto no hace nada
    elif re.search("not logged in", dicho, re.IGNORECASE):
        entregar(cabina, "", t(f"Todavía no entras a tu cuenta de {suyo.nombre}: {suyo.entrar}.", f"You have not signed in to {suyo.nombre} yet: {suyo.entrar}."), numero)
    else:
        entregar(cabina, dicho, t(f"{suyo.nombre} se detuvo antes de terminar (código {codigo}).", f"{suyo.nombre} stopped before finishing (code {codigo})."), numero)
    return codigo


def se_cayo(cabina):
    """Lo corre systemd al terminar el piloto, también si fue de golpe."""
    tira = en(cabina)
    if tira and os.environ.get("SERVICE_RESULT", "success") != "success":
        entregar(cabina, "", t("El piloto se cayó antes de terminar.", "The pilot crashed before finishing."), tira["numero"])
