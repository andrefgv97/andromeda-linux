"""El servicio de una cabina abierta («andromeda-cabina servir NOMBRE»).

Arma y cuida, en este orden: un bus de D-Bus privado, un KWin sin pantalla, la puerta
restringida para las apps, la imagen en vivo por PipeWire, el ratón y el teclado (libei)
y el interior: un espacio aislado con bubblewrap donde corren las apps.

Atiende dos vías: un enchufe de Unix con órdenes en JSON (el comando y los agentes, por
MCP) y un objeto de D-Bus en la sesión de la persona (la ventana de Cabinas, cuando ella
toma el control). Mientras la persona tiene el control o hay pausa, el agente espera.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import glob
import json
import math
import os
import queue
import shutil
import signal
import socket
import subprocess
import threading
import time
from pathlib import Path

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

from . import cabinas, comun, cursores, ei, encargos, ocupado, tomas, wayland
from .comun import t

BUS_PRIVADO = """<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-Bus Bus Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig><type>session</type><listen>unix:path={ruta}</listen><auth>EXTERNAL</auth>
<policy context="default"><allow send_destination="*" eavesdrop="true"/><allow eavesdrop="true"/><allow own="*"/></policy>
</busconfig>
"""
INTERIOR = os.environ.get("ANDROMEDA_CABINA_INTERIOR", "/usr/libexec/andromeda-cabina-interior")
DNS = "169.254.1.1"              # el servidor de nombres que pasta ofrece dentro
BOTONES = {"izquierdo": ei.IZQUIERDO, "derecho": ei.DERECHO, "medio": ei.MEDIO,
           "left": ei.IZQUIERDO, "right": ei.DERECHO, "middle": ei.MEDIO}


class Interrumpida(Exception):
    """La orden no puede seguir: la persona tomó el control, hay pausa o la cabina se cierra."""


class Servicio(dbus.service.Object):
    INTERFAZ = "org.andromedalinux.Cabina"

    def __init__(self, nombre):
        self.nombre = nombre
        self.conf = cabinas.existe(nombre)
        self.dir = cabinas.sesion(nombre)
        self.ancho, self.alto = self.conf["ancho"], self.conf["alto"]
        self.x, self.y = self.ancho / 2, self.alto / 2
        self.control = "agente"
        self.pausa = ""                      # "", "persona" o "grabando"
        self.piloto_quieto = False
        self.lista = False
        self.nodo = self.serie = 0
        self.actividad = 0.0
        self.haciendo = ""
        self.sin_antes = []
        self.procesos = {}
        self.manos = self.puerta = self.bus_kwin = None
        self.interior = self.flecha = None
        self.apps = 0                        # cuántas apps tiene abiertas
        self.asomando = False
        self.esperas = {}                    # número de petición al interior → cola de respuesta
        self.numero = 0
        self.turno = threading.Lock()
        self.pulsado = set()                 # botones y teclas que la persona tiene apretados
        self.ordenes = queue.Queue()
        self.cerrando = threading.Event()
        self.tropiezo = ""                   # si algo suyo se cierra solo, por qué
        self.fuerza = cabinas.fuerza_de(self.conf)
        self.cuadros = 60                    # por segundo, en su pantalla
        self.fader = threading.Event()       # se movió: hay que repartir otra vez
        self.ambiente = {}                   # el de su KWin
        self.gastado = self.uso = 0
        self.medido = 0.0
        self.toma = 0                        # en cuál se trabaja; 0 si no comparte carpetas en tomas
        self.cambiando = False               # entre una toma y otra, sin apps
        self.bucle = GLib.MainLoop()

    # ── Armar ────────────────────────────────────────────────────────────────
    def proceso(self, clave, orden, **opciones):
        registro = open(self.dir / f"{clave}.log", "ab")
        self.procesos[clave] = subprocess.Popen(orden, stdin=opciones.pop("stdin", subprocess.DEVNULL),
                                                stdout=opciones.pop("stdout", registro), stderr=registro, **opciones)
        registro.close()
        return self.procesos[clave]

    def esperar(self, condicion, segundos, que):
        limite = time.monotonic() + segundos
        while not condicion():
            if time.monotonic() > limite:
                raise RuntimeError(que)
            for clave in ("bus", "kwin"):
                p = self.procesos.get(clave)
                if p and p.poll() is not None:
                    raise RuntimeError(t(f"{clave} se cerró solo", f"{clave} quit by itself"))
            time.sleep(0.05)

    def armar(self):
        shutil.rmtree(self.dir, ignore_errors=True)
        for sub in ("", "config", "datos", "puerta", "etc"):
            (self.dir / sub).mkdir(parents=True, mode=0o700, exist_ok=True)
        self.publicar()
        self.sin_antes = cabinas.guardar_antes(self.conf)
        if tomas.de_tomas(self.conf):
            self.toma = tomas.puesta(self.conf)

        # Sin tarjeta, KWin dibuja con el procesador, pero necesita /dev/udmabuf. Si falta todo,
        # arranca y se cierra a los pocos segundos: mejor decirlo antes.
        extra = os.environ.get("ANDROMEDA_CABINA_PRELOAD")           # solo el laboratorio de pruebas
        if not extra and not any(os.access(r, os.R_OK | os.W_OK) for r in [*glob.glob("/dev/dri/renderD*"), "/dev/udmabuf"]):
            raise RuntimeError(t("Falta con qué dibujar su pantalla: ni tarjeta gráfica (/dev/dri) ni /dev/udmabuf.",
                                 "There is nothing to draw its screen with: no graphics card (/dev/dri) and no /dev/udmabuf."))

        # Un bus solo para KWin: nada de la sesión de la persona se asoma ahí.
        bus = self.dir / "bus-kwin"
        (self.dir / "bus.conf").write_text(BUS_PRIVADO.format(ruta=bus), encoding="utf-8")
        self.proceso("bus", ["dbus-daemon", f"--config-file={self.dir / 'bus.conf'}", "--nofork", "--nopidfile"])
        self.esperar(bus.exists, 8, t("el bus privado no arrancó", "the private bus did not start"))

        config = self.dir / "config"
        (config / "kwinrc").write_text(
            "[Windows]\nPlacement=Maximizing\nFocusPolicy=ClickToFocus\n[Plugins]\nblurEnabled=false\noverviewEnabled=false\n"
            "windowviewEnabled=false\nscreenedgeEnabled=false\nzoomEnabled=false\nshakecursorEnabled=false\n"
            "[ElectricBorders]\nTop=None\nTopLeft=None\n[Effect-overview]\nBorderActivate=9\n[Wayland]\nInputMethod=\n", encoding="utf-8")
        (config / "kxkbrc").write_text("[Layout]\nLayoutList=us\nUse=true\n", encoding="utf-8")
        (config / "kdeglobals").write_text("[KDE]\nAnimationDurationFactor=0\nLookAndFeelPackage=org.andromeda.cosmico.desktop\n", encoding="utf-8")
        ambiente = {k: v for k, v in os.environ.items()
                    if k not in ("WAYLAND_DISPLAY", "WAYLAND_SOCKET", "DISPLAY", "XAUTHORITY", "NOTIFY_SOCKET", "QT_QPA_PLATFORM")}
        sesion = os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
        ambiente.update(
            XDG_RUNTIME_DIR=str(self.dir), XDG_CONFIG_HOME=str(config), XDG_DATA_HOME=str(self.dir / "datos"),
            XDG_CACHE_HOME=str(cabinas.carpeta(self.nombre) / "cache"), DBUS_SESSION_BUS_ADDRESS=f"unix:path={bus}",
            PIPEWIRE_REMOTE=f"{sesion}/pipewire-0", PIPEWIRE_RUNTIME_DIR=sesion,
            XCURSOR_THEME="breeze_cursors", XCURSOR_SIZE="24",
            # Este KWin es privado y por la puerta de las apps no se llega a estos permisos.
            KWIN_WAYLAND_NO_PERMISSION_CHECKS="1", KWIN_SCREENSHOT_NO_PERMISSION_CHECKS="1")
        if extra:
            ambiente["LD_PRELOAD"] = extra
        self.ambiente = ambiente
        self.proceso("kwin", ["kwin_wayland", "--virtual", "--width", str(self.ancho), "--height", str(self.alto), "--no-lockscreen",
                              "--no-global-shortcuts", "--socket", "wayland"], env=ambiente)
        self.esperar((self.dir / "wayland").exists, 20, t("KWin no arrancó", "KWin did not start"))
        self.bus_kwin = dbus.bus.BusConnection(f"unix:path={bus}")
        self.esperar(lambda: self.bus_kwin.name_has_owner("org.kde.KWin"), 15, t("KWin no respondió", "KWin did not answer"))

        self.puerta = wayland.Cliente(self.dir / "wayland")
        self.puerta.abrir_puerta(self.dir / "puerta" / "wayland-0", "cabina", self.nombre)
        try:
            # Sin puntero: la ventana de Cabinas dibuja el suyo, con el nombre de la cabina.
            self.nodo, self.serie = self.puerta.transmitir(con_puntero=False)
        except wayland.ErrorWayland as e:    # sin PipeWire no hay vista en vivo, pero la cabina sirve
            print("sin imagen en vivo:", e, flush=True)
        self.conectar_manos()
        self.manos.mover(self.x, self.y)
        self.armar_interior()
        for texto in self.conf.get("al_abrir") or []:
            self.abrir(texto)

    def conectar_manos(self):
        objeto = self.bus_kwin.get_object("org.kde.KWin", "/org/kde/KWin/EIS/RemoteDesktop")
        fd, _ = dbus.Interface(objeto, "org.kde.KWin.EIS.RemoteDesktop").connectToEIS(dbus.Int32(7), timeout=15)
        self.manos = ei.Manos(fd.take(), f"{t('Cabina', 'Booth')} {self.conf['titulo']}")

    def armar_interior(self):
        """Donde viven las apps: otro espacio de procesos, de red y de archivos."""
        uid, gid = os.getuid(), os.getgid()
        etc = self.dir / "etc"
        (etc / "passwd").write_text(f"root:x:0:0:root:/root:/usr/sbin/nologin\ncabina:x:{uid}:{gid}:{self.conf['titulo']}:{cabinas.CASA_DENTRO}:/bin/bash\n")
        (etc / "group").write_text(f"root:x:0:\ncabina:x:{gid}:\n")
        (etc / "machine-id").write_text(os.urandom(16).hex() + "\n")
        (etc / "resolv.conf").write_text(f"nameserver {DNS}\n")
        casa = cabinas.carpeta(self.nombre) / "casa"
        corre = f"/run/user/{uid}"
        orden = ["--unshare-user", "--uid", str(uid), "--gid", str(gid), "--unshare-pid", "--unshare-ipc", "--unshare-uts",
                 "--unshare-cgroup-try", "--hostname", f"cabina-{self.nombre}", "--new-session", "--die-with-parent",
                 "--ro-bind", "/usr", "/usr"]
        for raiz in ("bin", "sbin", "lib", "lib64"):
            if os.path.islink(f"/{raiz}"):
                orden += ["--symlink", os.readlink(f"/{raiz}"), f"/{raiz}"]
        orden += ["--ro-bind", "/etc", "/etc", "--proc", "/proc", "--dev", "/dev", "--ro-bind", "/sys", "/sys", "--tmpfs", "/tmp",
                  "--tmpfs", "/var", "--tmpfs", "/run", "--dir", "/var/tmp", "--symlink", "../run", "/var/run", "--perms", "0700", "--dir", corre,
                  "--bind", str(self.dir / "puerta" / "wayland-0"), f"{corre}/wayland-0", "--bind", str(casa), cabinas.CASA_DENTRO,
                  # Las apps de Flatpak. Sus datos quedan en la carpeta de la cabina: el navegador
                  # del agente no tiene tus sesiones ni tu historial.
                  "--ro-bind-try", "/var/lib/flatpak", "/var/lib/flatpak",
                  "--ro-bind-try", os.path.expanduser("~/.local/share/flatpak"), f"{cabinas.CASA_DENTRO}/.local/share/flatpak"]
        for archivo in ("passwd", "group", "machine-id"):
            orden += ["--ro-bind", str(etc / archivo), f"/etc/{archivo}"]
        # /etc/resolv.conf suele ser un enlace a /run: se deja listo lo que haya del otro lado.
        resolv = os.path.realpath("/etc/resolv.conf")
        orden += ["--ro-bind", str(etc / "resolv.conf"), resolv if resolv.startswith("/run/") else "/etc/resolv.conf"]
        for nodo in ("/dev/dri", "/dev/nvidia0", "/dev/nvidiactl", "/dev/nvidia-modeset", "/dev/nvidia-uvm", "/dev/nvidia-uvm-tools"):
            orden += ["--dev-bind-try", nodo, nodo]
        for c in self.conf["carpetas"]:
            origen = str(tomas.copia(self.nombre, self.toma, c["dentro"])) if c["modo"] == "tomas" else c["ruta"]
            if os.path.isdir(origen):
                orden += ["--ro-bind" if c["modo"] == "ro" else "--bind", origen, f"{cabinas.CASA_DENTRO}/{c['dentro']}"]
        otras = [n for n in tomas.numeros(self.nombre) if n != self.toma][-8:] if self.toma else []
        if otras:                            # las otras tomas se pueden consultar, no cambiar
            estante = f"{cabinas.CASA_DENTRO}/{tomas.ESTANTE}"
            orden += ["--tmpfs", estante]
            for n in otras:
                for c in tomas.de_tomas(self.conf):
                    orden += ["--ro-bind-try", str(tomas.copia(self.nombre, n, c["dentro"])), f"{estante}/{n}/{c['dentro']}"]
        orden += ["--clearenv"]
        propio = {"HOME": cabinas.CASA_DENTRO, "USER": "cabina", "LOGNAME": "cabina", "SHELL": "/bin/bash", "PATH": "/usr/local/bin:/usr/bin:/usr/sbin",
                  "XDG_RUNTIME_DIR": corre, "WAYLAND_DISPLAY": "wayland-0", "XDG_SESSION_TYPE": "wayland", "XDG_CURRENT_DESKTOP": "KDE",
                  "XDG_SESSION_DESKTOP": "KDE", "KDE_FULL_SESSION": "true", "KDE_SESSION_VERSION": "6", "QT_QPA_PLATFORM": "wayland", "GDK_BACKEND": "wayland",
                  "SDL_VIDEODRIVER": "wayland", "MOZ_ENABLE_WAYLAND": "1", "ELECTRON_OZONE_PLATFORM_HINT": "wayland", "QT_QUICK_CONTROLS_STYLE": "org.kde.desktop",
                  "XDG_DATA_DIRS": f"{cabinas.CASA_DENTRO}/.local/share/flatpak/exports/share:/var/lib/flatpak/exports/share:/usr/local/share:/usr/share", "XDG_CONFIG_DIRS": "/etc/xdg", "TERM": "xterm-256color", "KIO_DISABLE_CACHE_CLEANER": "1"}
        propio.update({k: v for k, v in os.environ.items() if k == "LANG" or k.startswith("LC_") or k in ("TZ", "LIBGL_ALWAYS_SOFTWARE")})
        for clave, valor in propio.items():
            orden += ["--setenv", clave, valor]
        if not self.conf["internet"]:
            orden += ["--unshare-net"]
        orden += ["--chdir", cabinas.CASA_DENTRO]
        # Las opciones van en un archivo: en la lista de procesos, las apps verían tus rutas.
        opciones = self.dir / "interior.args"
        opciones.write_bytes(b"\0".join(os.fsencode(str(o)) for o in orden) + b"\0")
        orden = ["/bin/sh", "-c", 'exec bwrap --args 9 -- /usr/bin/python3 -B "$1" 9<"$0"', str(opciones), INTERIOR]
        if self.conf["internet"]:
            # pasta le da internet sin dejarle ver lo que escucha en este equipo (localhost).
            orden = ["pasta", "--config-net", "--quiet", "--no-map-gw", "-t", "none", "-u", "none", "-T", "none", "-U", "none",
                     "--dns-forward", DNS, "--search", "none", "--", *orden]
        envoltura = ["systemd-run", "--user", "--scope", "--quiet", "--collect", f"--unit={cabinas.ambito(self.nombre)}",
                     "--slice=andromeda-cabinas.slice", f"--description={t('Apps de la cabina', 'Apps of the booth')} {self.conf['titulo']}", "--"]
        self.interior = self.proceso("interior", [*envoltura, *orden], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        threading.Thread(target=self.escuchar_interior, daemon=True).start()
        if not self.al_interior({"hacer": "hola"}, 25).get("listo"):
            raise RuntimeError(t("el espacio de las apps no arrancó", "the app space did not start"))

    def escuchar_interior(self):
        for linea in self.interior.stdout:
            try:
                dato = json.loads(linea)
            except ValueError:
                continue
            if isinstance(dato.get("vivas"), int) and dato["vivas"] != self.apps:
                self.apps = dato["vivas"]
                if self.lista:
                    self.publicar()
            cola = self.esperas.pop(dato.get("n"), None)
            if cola:
                cola.put(dato)

    def al_interior(self, pedido, espera=20):
        cola = queue.Queue()
        try:
            with self.turno:                 # lo llaman el obrero y el vigilante a la vez
                self.numero += 1
                numero = self.numero
                self.esperas[numero] = cola
                self.interior.stdin.write((json.dumps(dict(pedido, n=numero)) + "\n").encode())
                self.interior.stdin.flush()
            return cola.get(timeout=espera)
        except (OSError, ValueError, queue.Empty):
            self.esperas.pop(numero, None)
            return {"error": "interior"}

    # ── Contar cómo va ───────────────────────────────────────────────────────
    def estado(self):
        return {"pid": os.getpid(), "nombre": self.nombre, "titulo": self.conf["titulo"], "color": self.conf["color"], "lista": self.lista,
                "ancho": self.ancho, "alto": self.alto, "nodo": self.nodo, "serie": self.serie, "control": self.control, "pausa": self.pausa,
                "x": round(self.x), "y": round(self.y), "actividad": self.actividad, "haciendo": self.haciendo, "apps": self.apps,
                "internet": self.conf["internet"], "fuerza": self.fuerza, "toma": self.toma,
                "carpetas": [c["dentro"] for c in self.conf["carpetas"]], "sin_deshacer": self.sin_antes}

    def publicar(self):
        estado = self.estado()
        comun.escribir_json(self.dir / "estado.json", estado)
        if self.lista:
            GLib.idle_add(lambda: self.Cambio(json.dumps(estado, ensure_ascii=False)) and False)

    def asomar(self):
        """Le avisa a la ventana dónde va el cursor, a lo más unas 60 veces por segundo."""
        if self.lista and not self.asomando:
            self.asomando = True
            GLib.timeout_add(16, self._asomar)

    def _asomar(self):
        self.asomando = False
        self.Puntero(float(self.x), float(self.y))
        return False

    def avisar_clic(self, boton):
        if self.lista:
            x, y = float(self.x), float(self.y)
            GLib.idle_add(lambda: self.Pulso(x, y, boton) and False)

    # ── Lo que hace el agente ────────────────────────────────────────────────
    def permiso(self, persona=False):
        """¿Puede seguir la orden? «persona»: la pidió la persona desde su ventana, no el agente."""
        if self.cerrando.is_set():
            raise Interrumpida(t("La cabina se está cerrando.", "The booth is closing."))
        if self.control == "persona" and not persona:
            raise Interrumpida(t("La persona tomó el control de la cabina. Espera a que te la devuelva.",
                                 "The person took control of the booth. Wait until they give it back."))
        if self.pausa:
            raise Interrumpida(t("La cabina está en pausa.", "The booth is paused.") if self.pausa == "persona" else
                               t("La cabina está en pausa mientras la persona graba.", "The booth is paused while the person records."))

    def dentro_de_pantalla(self, x, y):
        x, y = float(x), float(y)
        if not (math.isfinite(x) and math.isfinite(y) and 0 <= x < self.ancho and 0 <= y < self.alto):
            raise ValueError(t(f"Ese punto está fuera de la pantalla ({self.ancho}×{self.alto}).", f"That point is off the screen ({self.ancho}×{self.alto})."))
        return x, y

    def llevar(self, x, y, lento=1.0):
        """Mueve el ratón en línea recta, acelerando y frenando, para que se pueda seguir con la vista."""
        x, y = self.dentro_de_pantalla(x, y)
        x0, y0 = self.x, self.y
        lejos = math.hypot(x - x0, y - y0)
        pasos = max(1, min(40, int(lento * (4 + lejos / 45))))
        for i in range(1, pasos + 1):
            self.permiso()
            k = (1 - math.cos(math.pi * i / pasos)) / 2
            self.x, self.y = x0 + (x - x0) * k, y0 + (y - y0) * k
            self.manos.mover(self.x, self.y)
            self.asomar()
            time.sleep(0.011)

    def con_teclas(self, texto, accion):
        codigos = ei.combinacion(texto) if texto else []
        for c in codigos:
            self.manos.tecla(c, True)
        try:
            accion()
        finally:
            for c in reversed(codigos):
                self.manos.tecla(c, False)

    def ejecutar(self, p):
        que = p.get("hacer")
        if que == "ver":
            return self.ver(p)
        if que == "apps":
            return self.al_interior({"hacer": "apps"})
        self.permiso(persona=que in ("abrir", "toma") and p.get("persona") is True)
        if que == "mover":
            self.llevar(p["x"], p["y"])
        elif que == "clic":
            boton = BOTONES[p.get("boton") or "izquierdo"]
            if p.get("x") is not None:
                self.llevar(p["x"], p["y"])

            def clics():
                for _ in range(max(1, min(3, int(p.get("veces") or 1)))):
                    self.avisar_clic(boton)
                    self.manos.boton(boton, True)
                    time.sleep(0.03)
                    self.manos.boton(boton, False)
                    time.sleep(0.05)
            self.con_teclas(p.get("teclas"), clics)
        elif que == "arrastrar":
            self.llevar(p["desde_x"], p["desde_y"])
            self.avisar_clic(ei.IZQUIERDO)
            self.manos.boton(ei.IZQUIERDO, True)
            try:
                time.sleep(0.08)
                self.llevar(p["hasta_x"], p["hasta_y"], lento=2)
                time.sleep(0.08)
            finally:
                self.manos.boton(ei.IZQUIERDO, False)
        elif que == "rueda":
            if p.get("x") is not None:
                self.llevar(p["x"], p["y"])
            pasos = max(-50, min(50, int(p.get("pasos") or 3)))
            for _ in range(abs(pasos)):
                self.permiso()
                uno = 1 if pasos > 0 else -1
                self.manos.rueda(uno if p.get("horizontal") else 0, 0 if p.get("horizontal") else uno)
                time.sleep(0.02)
        elif que == "escribir":
            self.escribir(str(p.get("texto", "")))
        elif que == "tecla":
            codigos = ei.combinacion(str(p.get("tecla", "")))
            for _ in range(max(1, min(50, int(p.get("veces") or 1)))):
                self.permiso()
                for c in codigos:
                    self.manos.tecla(c, True)
                    time.sleep(0.008)
                for c in reversed(codigos):
                    self.manos.tecla(c, False)
                time.sleep(0.02)
        elif que == "abrir":
            return self.abrir(p.get("programa", ""), p.get("argumentos") or [])
        elif que == "toma":
            return self.otra_toma(str(p.get("nota") or ""), int(p.get("de") or 0))
        elif que == "nota":
            if not self.toma:
                return self.sin_tomas()
            tomas.anotar(self.nombre, self.toma, p.get("nota", ""))
            self.retratar()                  # es lo último que hace el agente en una toma: así ya tiene su foto
            return {"listo": True, "toma": self.toma}
        elif que == "esperar":
            limite = time.monotonic() + max(0.0, min(30.0, float(p.get("segundos") or 1)))
            while time.monotonic() < limite:
                self.permiso()
                time.sleep(0.05)
        else:
            return {"error": "orden", "mensaje": t(f"No conozco la orden «{que}».", f"Unknown order “{que}”.")}
        return {"listo": True, "x": round(self.x), "y": round(self.y)}

    def escribir(self, texto):
        trozo = ""

        def soltar():
            nonlocal trozo
            if trozo:
                self.manos.texto(trozo)
                trozo = ""
                time.sleep(0.012)
        largo = 1 if len(texto) < 160 else 12        # lo corto, letra por letra; lo largo, a trozos
        for letra in texto:
            self.permiso()
            if letra in "\n\t":
                soltar()
                codigo = ei.TECLAS["return" if letra == "\n" else "tab"]
                self.manos.tecla(codigo, True)
                self.manos.tecla(codigo, False)
                time.sleep(0.012)
            elif letra >= " ":
                trozo += letra
                if len(trozo) >= largo:
                    soltar()
        soltar()

    def abrir(self, programa, argumentos=()):
        # Una ruta de una carpeta compartida se traduce a como se ve desde dentro.
        dentro = []
        for a in argumentos:
            a = str(a)
            for c in self.conf["carpetas"]:
                if a == c["ruta"] or a.startswith(c["ruta"] + "/"):
                    a = f"{cabinas.CASA_DENTRO}/{c['dentro']}{a[len(c['ruta']):]}"
                    break
            dentro.append(a)
        return self.al_interior({"hacer": "abrir", "programa": str(programa), "argumentos": dentro})

    # ── Las tomas ────────────────────────────────────────────────────────────
    @staticmethod
    def sin_tomas():
        return {"error": "sin-tomas", "mensaje": t("Esta cabina no trabaja en tomas.", "This booth does not work in takes.")}

    def otra_toma(self, nota="", de=0):
        """Termina la toma en la que se trabaja y empieza otra: apps cerradas y la carpeta como al principio."""
        if not self.toma:
            return self.sin_tomas()
        if nota:
            tomas.anotar(self.nombre, self.toma, nota)
        self.retratar()
        self.cambiando, error = True, None
        try:
            self.cerrar_interior()
            tomas.terminar(self.nombre, self.toma)
            self.conf = cabinas.existe(self.nombre)
            try:
                self.toma = tomas.empezar(self.conf, de)
            except cabinas.Fallo as f:       # sin espacio, por ejemplo: se sigue en la misma
                error = {"error": f.clave, "mensaje": str(f)}
            self.apps = 0
            self.armar_interior()
            if self.fuerza < 100:            # el grupo de las apps es nuevo: hay que repartirle otra vez
                cabinas.repartir(self.nombre, self.fuerza)
        finally:
            self.cambiando = False
        for texto in self.conf.get("al_abrir") or []:
            self.abrir(texto)
        self.publicar()
        return error or {"listo": True, "toma": self.toma}

    def cerrar_interior(self):
        """El interior se despide de sus apps y termina. Espera a que su grupo se desocupe, para poder armar otro."""
        cabinas.sistema("thaw", cabinas.ambito(self.nombre))
        try:
            self.interior.stdin.close()
            self.interior.wait(6)
        except (OSError, subprocess.TimeoutExpired):
            cabinas.sistema("stop", cabinas.ambito(self.nombre))
        limite = time.monotonic() + 8
        while cabinas.sistema("is-active", cabinas.ambito(self.nombre)).stdout.strip() in ("active", "deactivating") and time.monotonic() < limite:
            time.sleep(0.05)

    def retratar(self):
        """La pantalla de la cabina al terminar la toma, en chico, para reconocerla después."""
        from PIL import Image
        try:
            foto = self.ver({"sin_cursor": True})
            with Image.open(foto["archivo"]) as imagen:
                imagen.thumbnail((640, 640), Image.Resampling.LANCZOS)
                imagen.save(tomas.carpeta(self.nombre, self.toma) / "foto.png", "PNG")
        except Exception as e:               # noqa: BLE001 — sin foto la toma vale lo mismo
            print("sin foto de la toma:", repr(e), flush=True)

    def ver(self, p=None):
        """Una captura de la cabina, en PNG, con el cursor dibujado del color de la cabina."""
        from PIL import Image
        bus = dbus.bus.BusConnection(f"unix:path={self.dir / 'bus-kwin'}", mainloop=dbus.mainloop.NULL_MAIN_LOOP)
        try:
            pantalla = dbus.Interface(bus.get_object("org.kde.KWin", "/org/kde/KWin/ScreenShot2", introspect=False), "org.kde.KWin.ScreenShot2")
            lectura, escritura = os.pipe()
            datos = bytearray()

            def leer():
                while trozo := os.read(lectura, 1 << 20):
                    datos.extend(trozo)
            hilo = threading.Thread(target=leer, daemon=True)
            hilo.start()
            try:
                r = pantalla.CaptureWorkspace(dbus.Dictionary({"include-cursor": False, "native-resolution": True}, signature="sv"),
                                              dbus.types.UnixFd(escritura), timeout=15, signature="a{sv}h")
            finally:
                os.close(escritura)
            hilo.join(15)
            os.close(lectura)
        finally:
            bus.close()
        ancho, alto, paso, formato = (int(r[k]) for k in ("width", "height", "stride", "format"))
        imagen = Image.frombytes("RGB", (ancho, alto), bytes(datos[:paso * alto]), "raw", "RGBX" if formato >= 16 else "BGRX", paso, 1)
        if not (p or {}).get("sin_cursor"):
            if not self.flecha:
                self.flecha = cursores.flecha(cursores.COLORES[self.conf["color"]])
            dibujo, px, py = self.flecha
            imagen.paste(dibujo, (round(self.x) - px, round(self.y) - py), dibujo)
        destino = Path((p or {}).get("archivo") or self.dir / "captura.png")
        temporal = destino.with_name(f".{destino.name}.{threading.get_ident()}")
        imagen.save(temporal, "PNG", compress_level=3)
        os.replace(temporal, destino)
        return {"listo": True, "archivo": str(destino), "ancho": ancho, "alto": alto, "x": round(self.x), "y": round(self.y)}

    def obrero(self):
        """Hace las órdenes una por una, en su propio hilo."""
        while not self.cerrando.is_set():
            try:
                pedido, respuesta = self.ordenes.get(timeout=0.5)
            except queue.Empty:
                continue
            que = pedido.get("hacer", "")
            if que not in ("ver", "apps"):
                self.haciendo, self.actividad = que, time.time()
                self.publicar()
            try:
                resultado = self.ejecutar(pedido)
            except Interrumpida as e:
                resultado = {"error": "espera", "mensaje": str(e)}
            except (KeyError, TypeError, ValueError) as e:
                resultado = {"error": "orden", "mensaje": t(f"A la orden le falta algo o no se entiende: {e}", f"The order is missing something or makes no sense: {e}")}
            except ei.SinManos:
                try:                          # KWin cortó la conexión: se pide otra
                    self.conectar_manos()
                    resultado = {"error": "manos", "mensaje": t("La cabina perdió el ratón un momento. Inténtalo otra vez.", "The booth lost its mouse for a moment. Try again.")}
                except Exception as otro:     # noqa: BLE001
                    resultado = {"error": "manos", "mensaje": str(otro)}
            except Exception as e:            # noqa: BLE001 — un error no debe dejar muda a la cabina
                print("orden", que, "→", repr(e), flush=True)
                resultado = {"error": "otro", "mensaje": str(e)}
            if self.haciendo:
                self.haciendo = ""
                self.publicar()
            respuesta.put(resultado)

    def pedir(self, pedido, espera=90):
        que = pedido.get("hacer")
        if que == "estado":
            return self.estado()
        if que == "pausa":
            return self.poner_pausa("persona" if pedido.get("valor", True) else "")
        if que == "control":
            return self.poner_control("persona" if pedido.get("persona") else "agente")
        if que == "fuerza":
            return self.poner_fuerza(pedido.get("valor", 100))
        respuesta = queue.Queue()
        self.ordenes.put((pedido, respuesta))
        try:
            return respuesta.get(timeout=espera)
        except queue.Empty:
            return {"error": "tarde", "mensaje": t("La cabina tardó demasiado.", "The booth took too long.")}

    # ── Pausa y control ──────────────────────────────────────────────────────
    def poner_pausa(self, motivo):
        if motivo != self.pausa:
            self.pausa = motivo
            cabinas.sistema("freeze" if motivo else "thaw", cabinas.ambito(self.nombre))
            self.cuidar_piloto()
            self.publicar()
        return {"listo": True, "pausa": self.pausa}

    def cuidar_piloto(self):
        """El agente que despertó un encargo se congela con la cabina, y también mientras la persona tiene
        el control: así no gasta preguntando si ya puede seguir."""
        quieto = bool(self.pausa) or self.control == "persona"
        if quieto != self.piloto_quieto:
            self.piloto_quieto = quieto
            cabinas.sistema("freeze" if quieto else "thaw", encargos.unidad_piloto(self.nombre))

    def poner_control(self, quien):
        if quien != self.control:
            self.soltar_todo()
            self.control = quien
            if quien == "persona" and self.pausa:
                self.poner_pausa("")         # congelada no respondería
            self.cuidar_piloto()
            self.publicar()
        return {"listo": True, "control": self.control}

    # ── El fader: cuánto del equipo le toca ──────────────────────────────────
    def poner_fuerza(self, valor):
        nueva = cabinas.fuerza_de({"fuerza": valor})
        if nueva != self.fuerza:
            self.fuerza = nueva
            self.fader.set()
            self.publicar()
        return {"listo": True, "fuerza": self.fuerza}

    def repartidor(self):
        """Aplica el fader en su propio hilo; si se mueve seguido, solo cuenta el último lugar."""
        aplicada = 100
        while not self.cerrando.is_set():
            if self.fader.wait(0.5) and self.fuerza != aplicada:
                self.fader.clear()
                aplicada = self.fuerza
                cabinas.repartir(self.nombre, aplicada)
                self.poner_cuadros(cabinas.cuadros_de(aplicada))
                time.sleep(0.25)
            else:
                self.fader.clear()

    def poner_cuadros(self, cuantos):
        """Menos cuadros por segundo en su pantalla, menos trabajo para la tarjeta gráfica. La
        pantalla es inventada, así que acepta cualquier frecuencia."""
        if cuantos == self.cuadros:
            return
        def pantalla(*orden):
            return subprocess.run(["kscreen-doctor", *orden], env={**self.ambiente, "WAYLAND_DISPLAY": "wayland", "QT_QPA_PLATFORM": "wayland"},
                                  stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=15)
        try:
            tamano = f"{self.ancho}x{self.alto}"
            if cuantos < 60:
                pantalla(f"output.1.addCustomMode.{self.ancho}.{self.alto}.{cuantos * 1000}.full")
            pantalla(f"output.1.mode.{tamano}@{cuantos}")
            if self.cuadros < 60:
                pantalla("output.1.removeCustomMode.0")              # el de antes
            self.cuadros = cuantos
        except (OSError, subprocess.TimeoutExpired) as e:
            print("sin cambiar los cuadros por segundo:", e, flush=True)

    def medir(self):
        """Cada segundo: cuánto del procesador usan su escritorio y sus apps."""
        try:
            mio = "/sys/fs/cgroup" + Path("/proc/self/cgroup").read_text().strip().split("::", 1)[1]
            total = 0
            for grupo in (mio, os.path.join(os.path.dirname(mio), cabinas.ambito(self.nombre))):
                total += int(Path(grupo, "cpu.stat").read_text().split()[1])             # usage_usec, el primero
        except (OSError, ValueError, IndexError):
            return True
        ahora = time.monotonic()
        if self.medido:
            uso = 100 * (total - self.gastado) / 1e6 / (ahora - self.medido) / (os.cpu_count() or 1)
            uso = round(max(0.0, min(100.0, uso)), 1)
            if abs(uso - self.uso) >= 0.5:
                self.uso = uso
                self.Uso(uso)
        self.gastado, self.medido = total, ahora
        return True

    def soltar_todo(self):
        for clase, codigo in list(self.pulsado):
            try:
                (self.manos.boton if clase == "boton" else self.manos.tecla)(codigo, False)
            except ei.SinManos:
                pass
        self.pulsado.clear()

    def vigilar(self):
        """Cada tanto: si KWin o el interior se cerraron, termina; si la persona graba, congela."""
        for clave in ("kwin", "interior"):
            if self.procesos[clave].poll() is not None and not (clave == "interior" and self.cambiando):
                print(clave, "terminó", flush=True)
                self.tropiezo = t("Su escritorio (KWin) se cerró solo.", "Its desktop (KWin) quit by itself.") if clave == "kwin" else \
                    t("El espacio de sus apps se cerró solo.", "Its app space quit by itself.")
                self.bucle.quit()
                return False
        if self.conf.get("pausar_al_grabar") and self.control == "agente" and self.pausa != "persona":
            def mirar():
                motivo = "grabando" if ocupado.grabando() else ""
                if self.pausa != "persona" and motivo != self.pausa and not self.cerrando.is_set():
                    self.poner_pausa(motivo)
            threading.Thread(target=mirar, daemon=True).start()
        if not self.pausa and not self.cambiando:                    # congelado no contesta
            threading.Thread(target=self.al_interior, args=({"hacer": "hola"}, 4), daemon=True).start()
        return True

    def latido(self):
        try:
            self.manos.atender()
            self.puerta.atender()
        except (ei.SinManos, wayland.ErrorWayland, OSError):
            pass
        return True

    # ── D-Bus: la ventana de Cabinas, con la persona al mando ────────────────
    @dbus.service.signal(INTERFAZ, signature="s")
    def Cambio(self, estado):
        return True

    @dbus.service.signal(INTERFAZ, signature="dd")
    def Puntero(self, x, y):
        return True

    @dbus.service.signal(INTERFAZ, signature="ddi")
    def Pulso(self, x, y, boton):
        return True

    @dbus.service.signal(INTERFAZ, signature="d")
    def Uso(self, cuanto):
        return True

    @dbus.service.method(INTERFAZ, in_signature="i", out_signature="")
    def Fuerza(self, valor):
        """Mientras se arrastra el fader; al soltarlo, la ventana lo guarda con «andromeda cabina fuerza»."""
        self.poner_fuerza(int(valor))

    @dbus.service.method(INTERFAZ, in_signature="", out_signature="s")
    def Estado(self):
        return json.dumps(self.estado(), ensure_ascii=False)

    @dbus.service.method(INTERFAZ, in_signature="b", out_signature="s")
    def TomarControl(self, persona):
        return json.dumps(self.poner_control("persona" if persona else "agente"))

    @dbus.service.method(INTERFAZ, in_signature="b", out_signature="s")
    def Pausar(self, valor):
        return json.dumps(self.poner_pausa("persona" if valor else ""))

    @dbus.service.method(INTERFAZ, in_signature="dd", out_signature="")
    def Raton(self, x, y):
        if self.control == "persona":
            self.x, self.y = max(0, min(self.ancho - 1, x)), max(0, min(self.alto - 1, y))
            self.manos.mover(self.x, self.y)

    @dbus.service.method(INTERFAZ, in_signature="ib", out_signature="")
    def Boton(self, numero, abajo):
        codigo = {1: ei.IZQUIERDO, 2: ei.DERECHO, 4: ei.MEDIO}.get(int(numero))    # números de Qt
        if self.control == "persona" and codigo:
            self.manos.boton(codigo, bool(abajo))
            (self.pulsado.add if abajo else self.pulsado.discard)(("boton", codigo))

    @dbus.service.method(INTERFAZ, in_signature="dd", out_signature="")
    def Rueda(self, horizontal, vertical):
        if self.control == "persona":
            self.manos.rueda_fina(max(-500, min(500, horizontal)), max(-500, min(500, vertical)))

    @dbus.service.method(INTERFAZ, in_signature="ib", out_signature="")
    def Tecla(self, codigo, abajo):
        if self.control == "persona" and 0 < codigo < 256:
            self.manos.tecla(int(codigo), bool(abajo))
            (self.pulsado.add if abajo else self.pulsado.discard)(("tecla", int(codigo)))

    @dbus.service.method(INTERFAZ, in_signature="s", out_signature="")
    def Texto(self, texto):
        if self.control == "persona" and texto:
            self.manos.texto(str(texto)[:4000])

    # ── El enchufe de las órdenes ────────────────────────────────────────────
    def atender(self, conexion):
        with conexion:
            try:
                conexion.settimeout(10)
                pedido = json.loads(conexion.makefile("r", encoding="utf-8").readline(1 << 20) or "{}")
                respuesta = self.pedir(pedido) if isinstance(pedido, dict) else {"error": "orden"}
                conexion.sendall((json.dumps(respuesta, ensure_ascii=False) + "\n").encode())
            except (OSError, ValueError):
                pass

    def puerta_de_ordenes(self):
        ruta = self.dir / "control.sock"
        escucha = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        escucha.bind(str(ruta))
        os.chmod(ruta, 0o600)
        escucha.listen(16)
        while not self.cerrando.is_set():
            try:
                conexion, _ = escucha.accept()
            except OSError:
                return
            threading.Thread(target=self.atender, args=(conexion,), daemon=True).start()

    # ── Vida ─────────────────────────────────────────────────────────────────
    def servir(self):
        DBusGMainLoop(set_as_default=True)
        for senal in (signal.SIGTERM, signal.SIGINT):
            GLib.unix_signal_add(GLib.PRIORITY_HIGH, senal, self.bucle.quit)
        try:
            self.armar()
            bus = dbus.SessionBus()
            self._nombre_bus = dbus.service.BusName(f"{self.INTERFAZ}.c_{self.nombre.replace('-', '_')}", bus)
            dbus.service.Object.__init__(self, bus, "/org/andromedalinux/Cabina")
            threading.Thread(target=self.obrero, daemon=True).start()
            threading.Thread(target=self.puerta_de_ordenes, daemon=True).start()
            threading.Thread(target=self.repartidor, daemon=True).start()
            self.fader.set()                 # con el fader donde se quedó la vez pasada
            self.lista = True
            self.publicar()
            GLib.timeout_add_seconds(5, self.vigilar)
            GLib.timeout_add(300, self.latido)
            GLib.timeout_add_seconds(1, self.medir)
            self.bucle.run()
        except Exception as e:                # noqa: BLE001 — se le cuenta a quien la abrió
            comun.escribir_json(self.dir / "fallo.json", {"mensaje": str(e)})
            print("no se pudo abrir:", repr(e), flush=True)
            self.desarmar()
            (self.dir / "estado.json").unlink(missing_ok=True)
            return 1
        self.desarmar()
        shutil.rmtree(self.dir, ignore_errors=True)
        if self.tropiezo:
            comun.escribir_json(self.dir / "fallo.json", {"mensaje": self.tropiezo})
            return 1
        return 0

    def desarmar(self):
        if self.lista and self.toma and not self.tropiezo:
            self.retratar()
        self.cerrando.set()
        self.lista = False
        if self.interior:
            self.cerrar_interior()
            try:
                cabinas.guardar_cierre(self.conf)
            except OSError as e:
                print("sin apuntar el cierre:", e, flush=True)
        if self.puerta:
            self.puerta.cerrar()
        for clave in ("interior", "kwin", "bus"):
            p = self.procesos.get(clave)
            if p and p.poll() is None:
                p.terminate()
                try:
                    p.wait(4)
                except subprocess.TimeoutExpired:
                    p.kill()
