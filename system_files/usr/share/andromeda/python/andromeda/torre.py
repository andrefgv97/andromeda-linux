"""La sala de control: lo que se ve desde la cara Cabinas del Cubo, y lo que se puede hacer desde ahí.

Se llama «torre» porque empezó como la torre de un aeropuerto; hoy es una estación espacial.

Lo usa andromeda-cubo.service (cubo_servicio.py). La imagen en vivo, el cursor y «Tomar el control»
van directo de cada cabina a la ventana, sin pasar por aquí.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import subprocess

import dbus
from gi.repository import Gio, GLib

from . import cabinas, comun, encargos, examen, libreta, pilotos
from .cabinas import Fallo
from .comun import t

CALMA = 120                               # milisegundos: varios cambios seguidos se cuentan una vez


def mirar():
    """Las cabinas, las tiras y quién las puede atender."""
    salida = []
    for conf in cabinas.todas():
        nombre = conf["nombre"]
        e = cabinas.estado(nombre)
        salida.append({**{k: conf[k] for k in ("nombre", "titulo", "color", "ancho", "alto", "internet")},
                       "carpetas": [{"dentro": c["dentro"], "modo": c["modo"]} for c in conf["carpetas"]],
                       "piloto": encargos.piloto_de(conf), "agente": encargos.agente(nombre), "examen": bool(conf.get("examen")),
                       "estado": {k: e[k] for k in ("lista", "nodo", "serie", "control", "pausa", "haciendo", "ventanas", "terminal", "toma", "mano", "x", "y") if k in e} if e else None,
                       "fallo": "" if e else cabinas.tropiezo(nombre)})
    return {"cabinas": salida, "tiras": encargos.lista(), "siguiente": encargos.siguiente(), "pilotos": pilotos.lista(), "libreta": libreta.cuenta(), "examen": tablita()}


def tablita():
    """Lo que se alcanza a ver de la tabla de exámenes sin abrirla: palomas y taches del que va o, si no, del último."""
    este, hechos = examen.va(), examen.lista()
    tareas = este["hechas"] if este and este.get("n") else hechos[-1]["tareas"] if hechos else []
    return {"va": bool(este and not este.get("fallo")), "marcas": [bool(x.get("bien")) for x in tareas[:10]], "ultimo": hechos[-1]["numero"] if hechos else 0, "fallo": este and este.get("fallo") or ""}


# ── Lo que se puede hacer ────────────────────────────────────────────────────
def alto(valor):
    """El botón rojo: todas quietas, o que sigan las que se pararon así."""
    for conf in cabinas.todas():
        e = cabinas.estado(conf["nombre"])
        if e and e["control"] != "persona" and (not e["pausa"] if valor else e["pausa"] == "persona"):
            cabinas.hablar(conf["nombre"], {"hacer": "pausa", "valor": bool(valor)})


def nueva(titulo, carpeta="", modo="tomas", internet=True, piloto=""):
    """Una cabina más, ya abierta."""
    conf = cabinas.nueva(str(titulo), [(str(carpeta), modo if modo in ("rw", "ro", "tomas") else "tomas")] if carpeta else [], internet=bool(internet))
    if piloto:
        encargos.poner_piloto(conf["nombre"], str(piloto))
    cabinas.encender(conf["nombre"])
    return {"nombre": conf["nombre"]}


def conectar(cabina):
    """Lo que hay que escribirle a tu agente para que atienda esta cabina."""
    cabinas.existe(cabina)
    return {"claude": f"claude mcp add cabina-{cabina} -- andromeda cabina mcp {cabina}", "codex": f"codex mcp add cabina-{cabina} -- andromeda cabina mcp {cabina}",
            "otros": json.dumps({"mcpServers": {f"cabina-{cabina}": {"command": "andromeda", "args": ["cabina", "mcp", cabina]}}}, indent=2),
            "pide": t("Atiende los encargos de tu cabina: léelos con «encargo» y entrégalos con «entregar». Cuando no haya, espera a que llegue otro.",
                      "Handle your booth's requests: read them with “encargo” and deliver them with “entregar”. When there are none, wait for another one.")}


def ventana(cabina):
    """La ventana de Cabinas, con todo lo demás: apps, tomas, cambios y su fader."""
    subprocess.Popen(["andromeda-cabina", "ver", cabina], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def foto(cabina):
    """Lo que se ve en una cabina, si no hay con qué pintarla en vivo. Sin cursor (ese lo pone la ventana), y aparte de la que ve su agente."""
    return cabinas.hablar(cabina, {"hacer": "ver", "persona": True, "sin_cursor": True, "archivo": str(cabinas.sesion(cabinas.existe(cabina)["nombre"]) / "monitor.png")}, espera=15).get("archivo", "")


def tropiezos():
    """La libreta abierta: sus notas, y lo mismo para llevárselo."""
    notas = libreta.leer()
    return {"notas": [{**n, "cuando": comun.fecha(n["cuando"])} for n in reversed(notas)], "texto": libreta.en_texto(notas)}


ORDENES = {
    "encargar": lambda d: encargos.mandar(encargos.nuevo(d["texto"])["numero"], d["cabina"]) if d.get("cabina") else encargos.nuevo(d["texto"]),
    "mandar": lambda d: encargos.mandar(d["numero"], d["cabina"]),
    "regresar": lambda d: encargos.regresar(d["numero"]),
    "tirar": lambda d: encargos.tirar(d["numero"]),
    "entrega": lambda d: encargos.entrega(d["numero"]),
    "quedarme": lambda d: encargos.quedarme(d["numero"]),
    "repetir": lambda d: encargos.repetir(d["numero"], d.get("nota", "")),
    "no-sirve": lambda d: encargos.no_sirve(d["numero"]),
    "alto": lambda d: alto(d["valor"]),
    "nueva": lambda d: nueva(d["titulo"], d.get("carpeta", ""), d.get("modo", "tomas"), d.get("internet", True), d.get("piloto", "")),
    "abrir": lambda d: cabinas.encender(d["cabina"]) and None,
    "cerrar": lambda d: cabinas.cerrar(cabinas.existe(d["cabina"])["nombre"]),
    "piloto": lambda d: encargos.poner_piloto(d["cabina"], d["cual"]),
    "conectar": lambda d: conectar(d["cabina"]),
    "foto": lambda d: foto(d["cabina"]),
    "ventana": lambda d: ventana(cabinas.existe(d["cabina"])["nombre"]),
    "libreta": lambda d: tropiezos(),
    "tachar": lambda d: libreta.borrar(d["numero"]) and tropiezos(),
    "vaciar": lambda d: libreta.borrar() and None,
    "boleta": lambda d: examen.boleta(),
    "examinar": lambda d: examen.desde_la_torre(d["cual"]) or examen.boleta(),
    "parar-examen": lambda d: examen.parar() or examen.boleta(),
}


def hacer(orden, datos):
    """Una orden de la ventana y su respuesta: {"listo": …} o {"error", "mensaje"}."""
    try:
        return {"listo": ORDENES[orden](datos)}
    except Fallo as f:
        return {"error": f.clave, "mensaje": str(f)}
    except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError) as error:
        return {"error": "otro", "mensaje": f"{type(error).__name__}: {error}"}


class Vigia:
    """Avisa cuando algo cambia allá afuera: una tira, una cabina o quien la atiende."""

    def __init__(self, bus, al_cambiar):
        self.al_cambiar, self.pendiente, self.monitores = al_cambiar, 0, []
        for carpeta in (comun.carpeta_datos(), cabinas.carpeta(), encargos.carpeta_agentes(), examen.carpeta_va()):
            carpeta.mkdir(parents=True, exist_ok=True)
            monitor = Gio.File.new_for_path(str(carpeta)).monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES, None)
            monitor.connect("changed", lambda *_: self.algo())
            self.monitores.append(monitor)
        self.senales = [bus.add_signal_receiver(lambda *_: self.algo(), "Cambio", "org.andromedalinux.Cabina", path="/org/andromedalinux/Cabina"),
                        bus.add_signal_receiver(lambda nombre, *_: str(nombre).startswith("org.andromedalinux.Cabina.") and self.algo(), "NameOwnerChanged", dbus.BUS_DAEMON_IFACE, dbus.BUS_DAEMON_NAME)]

    def algo(self):
        if not self.pendiente:
            self.pendiente = GLib.timeout_add(CALMA, self.contar)

    def contar(self):
        self.pendiente = 0
        self.al_cambiar()
        return False

    def terminar(self):
        if self.pendiente:
            GLib.source_remove(self.pendiente)
        for monitor in self.monitores:
            monitor.cancel()
        for senal in self.senales:
            senal.remove()
