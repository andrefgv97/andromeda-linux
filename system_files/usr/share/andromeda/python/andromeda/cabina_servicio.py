"""El servicio de una cabina abierta («andromeda-cabina servir NOMBRE»).

Arma y cuida, en este orden: un bus de D-Bus privado, un KWin sin pantalla, la puerta
restringida para las apps, la imagen en vivo por PipeWire, el ratón y el teclado (libei)
y el interior: un espacio aislado con bubblewrap donde corren las apps y la terminal.

Atiende dos vías: un enchufe de Unix con órdenes en JSON (el comando y los agentes, por
MCP) y un objeto de D-Bus en la sesión de la persona (la ventana de Cabinas, cuando ella
toma el control). Mientras la persona tiene el control o hay pausa, el agente espera; y con
ella al mando tampoco ve la pantalla. Lo que el agente le pide a la persona va en manos.py,
y con qué teclado escribe cada quien, en teclado.py.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import contextlib
import glob
import json
import math
import os
import queue
import re
import select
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

from . import cabinas, comun, cursores, desvelo, ei, encargos, manos, ocupado, teclado, tomas, trabajos, wayland
from .comun import t

BUS_PRIVADO = """<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-Bus Bus Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig><type>session</type><listen>unix:path={ruta}</listen><auth>EXTERNAL</auth>
<policy context="default"><allow send_destination="*" eavesdrop="true"/><allow eavesdrop="true"/><allow own="*"/></policy>
</busconfig>
"""
INTERIOR = os.environ.get("ANDROMEDA_CABINA_INTERIOR", "/usr/libexec/andromeda-cabina-interior")
ATAJO = os.environ.get("ANDROMEDA_CABINA_ATAJO", "/usr/libexec/andromeda-cabina-atajo")
# Lo que ese programa atiende adentro: lo que un agente escribe de costumbre para instalar algo.
ATAJOS = ("brew", "sudo", "su", "doas", "pkexec", "dnf", "dnf5", "yum", "rpm-ostree", "bootc", "apt", "apt-get", "pacman", "zypper", "snap")
DNS = "169.254.1.1"              # el servidor de nombres que pasta ofrece dentro
ATENTO = 45                      # segundos que se espera una orden de la terminal antes de contestar que sigue
CALMA = 300                      # segundos sin moverse para decir que un agente ya no está trabajando
SE_ASIENTA = 0.6                 # lo más que se espera, en segundos, a que una app atienda una tecla antes de escribirle más
RARAS = 200                      # cada cuántas letras que no son de un teclado de EE. UU. se le da un respiro. Por cada una que no esté en el de la
                                 # cabina, KWin le manda a una app de GTK 4 el mapa de teclas dos veces; con muchas en fila, pierde el final
BOTONES = {"izquierdo": ei.IZQUIERDO, "derecho": ei.DERECHO, "medio": ei.MEDIO,
           "left": ei.IZQUIERDO, "right": ei.DERECHO, "middle": ei.MEDIO}

# Lo que contesta el interior cuando una orden de la terminal no se puede correr.
QUEJAS = {
    "vacia": ("Falta la orden.", "The command is missing."),
    "larga": ("La orden es demasiado larga. Escribe el archivo por partes.", "The command is too long. Write the file in parts."),
    "muchas": (f"Ya hay {trabajos.A_LA_VEZ} órdenes corriendo. Detén una con «trabajo» antes de empezar otra.", f"There are already {trabajos.A_LA_VEZ} commands running. Stop one with “trabajo” before starting another."),
    "carpeta": ("Esa carpeta no existe en la cabina.", "That folder does not exist in the booth."),
    "no-existe": ("No hay un trabajo con ese número. Se cierran todos con la cabina, y al empezar otra toma.", "There is no job with that number. They all close with the booth, and when another take starts."),
    "interior": ("La cabina no contestó a tiempo. Inténtalo otra vez.", "The booth did not answer in time. Try again."),
}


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
        self.apps = 0                        # cuántas apps de las que se le pidieron siguen abiertas…
        self.ventanas = None                 # …y cuántas ventanas hay, que pueden ser de algo que abrió desde la terminal
        self.asomando = False
        self.esperas = {}                    # número de petición al interior → cola de respuesta
        self.numero = 0
        self.turno = threading.Lock()
        self.mando = threading.Lock()        # el control lo piden la ventana y la terminal: uno a la vez
        self.tecleo = threading.RLock()      # quien lo tiene aprieta teclas, o cambia de teclado
        self.teclado = teclado.Teclado(f"unix:path={self.dir / 'bus-kwin'}", self.dir / "config")
        self.pulsado = set()                 # botones y teclas que la persona tiene apretados
        self.fila = False                    # el agente mandó teclas o clics que la app quizá no ha atendido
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
        self.siguiente = 1                   # el número de la próxima orden de la terminal; no se repite aunque cambie la toma
        self.corriendo = {}                  # las que no han terminado: número → cuándo empezó y cuántos ahogos iban
        self.corren = 0                      # cuántas siguen, con lo que hayan dejado en el fondo
        self.ahogadas = set()                # mientras corrían, a la cabina se le acabó la memoria
        self.sin_leer = {}                   # lo que dijeron cuando ya nadie esperaba la respuesta
        self.tele = None                     # la última, para la pantalla
        self.contando = False
        self.tope = cabinas.memoria_de(self.conf)
        self.memoria = self.ahogos = 0       # la que usan sus apps, y cuántas veces no les alcanzó
        self.aviso_ahogo = 0.0
        self.movido = 0.0                    # la última vez que algo trabajó aquí
        self.mano = manos.Mano()             # lo que el agente te está pidiendo
        self.aviso = None                    # …y su aviso, cuando ya hay con qué ponerlo
        self.avisada = 0                     # el número de la última de la que ya se avisó
        self.desvelo = desvelo.Desvelo(f"Un agente trabaja en «{self.conf['titulo']}»", f"An agent is working in “{self.conf['titulo']}”")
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
        cabinas.recortar_comandos(self.nombre)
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
        self.teclado.estrenar()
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
        try:
            self.puerta.mirar_ventanas()
            self.ventanas = self.puerta.cuantas_ventanas() or 0
        except wayland.ErrorWayland as e:
            print("sin contar las ventanas:", e, flush=True)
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
        casa, taller = cabinas.carpeta(self.nombre) / "casa", cabinas.taller(self.nombre)
        self.tirar_temporales()
        for sub in ("herramientas", "tmp"):
            (taller / sub).mkdir(mode=0o700, parents=True, exist_ok=True)
        corre = f"/run/user/{uid}"
        orden = ["--unshare-user", "--uid", str(uid), "--gid", str(gid), "--unshare-pid", "--unshare-ipc", "--unshare-uts",
                 "--unshare-cgroup-try", "--hostname", f"cabina-{self.nombre}", "--new-session", "--die-with-parent",
                 "--ro-bind", "/usr", "/usr"]
        for raiz in ("bin", "sbin", "lib", "lib64"):
            if os.path.islink(f"/{raiz}"):
                orden += ["--symlink", os.readlink(f"/{raiz}"), f"/{raiz}"]
        orden += ["--ro-bind", "/etc", "/etc", "--proc", "/proc", "--dev", "/dev", "--ro-bind", "/sys", "/sys",
                  # En el disco: en memoria contaría para su tope, y ahí es donde compilan y descomprimen.
                  "--bind", str(taller / "tmp"), "/tmp",
                  "--tmpfs", "/var", "--tmpfs", "/run", "--symlink", "../tmp", "/var/tmp", "--symlink", "../run", "/var/run", "--perms", "0700", "--dir", corre,
                  "--bind", str(self.dir / "puerta" / "wayland-0"), f"{corre}/wayland-0", "--bind", str(casa), cabinas.CASA_DENTRO,
                  # Las apps de Flatpak. Sus datos quedan en la carpeta de la cabina: el navegador
                  # del agente no tiene tus sesiones ni tu historial.
                  "--ro-bind-try", "/var/lib/flatpak", "/var/lib/flatpak",
                  "--ro-bind-try", os.path.expanduser("~/.local/share/flatpak"), f"{cabinas.CASA_DENTRO}/.local/share/flatpak",
                  # Y su propio Homebrew: lo que se instale el agente queda ahí, no en el tuyo ni en el sistema.
                  "--bind", str(taller / "herramientas"), os.path.dirname(trabajos.HERRAMIENTAS)]
        for atajo in ATAJOS:
            orden += ["--symlink", ATAJO, f"/run/atajos/{atajo}"]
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
        propio = {"HOME": cabinas.CASA_DENTRO, "USER": "cabina", "LOGNAME": "cabina", "SHELL": "/bin/bash",
                  "PATH": f"/run/atajos:/usr/local/bin:/usr/bin:/usr/sbin:{cabinas.CASA_DENTRO}/.local/bin:{trabajos.HERRAMIENTAS}/bin", "HOMEBREW_NO_ENV_HINTS": "1", "HOMEBREW_NO_ANALYTICS": "1",
                  "XDG_RUNTIME_DIR": corre, "WAYLAND_DISPLAY": "wayland-0", "XDG_SESSION_TYPE": "wayland", "XDG_CURRENT_DESKTOP": "KDE",
                  "XDG_SESSION_DESKTOP": "KDE", "KDE_FULL_SESSION": "true", "KDE_SESSION_VERSION": "6", "QT_QPA_PLATFORM": "wayland", "GDK_BACKEND": "wayland",
                  "SDL_VIDEODRIVER": "wayland", "MOZ_ENABLE_WAYLAND": "1", "ELECTRON_OZONE_PLATFORM_HINT": "wayland", "QT_QUICK_CONTROLS_STYLE": "org.kde.desktop",
                  # GTK 4 deja los acentos en manos del método de entrada, y aquí no hay: con «´» y «a» salía «a». Con el suyo,
                  # además, lo que escribe un agente llega como teclas, y no se adelanta a las que hacen fila.
                  "GTK_IM_MODULE": "simple",
                  "XDG_DATA_DIRS": f"{cabinas.CASA_DENTRO}/.local/share/flatpak/exports/share:/var/lib/flatpak/exports/share:/usr/local/share:/usr/share", "XDG_CONFIG_DIRS": "/etc/xdg", "TERM": "xterm-256color", "KIO_DISABLE_CACHE_CLEANER": "1"}
        propio.update({k: v for k, v in os.environ.items() if k == "LANG" or k.startswith("LC_") or k in ("TZ", "LIBGL_ALWAYS_SOFTWARE")})
        for clave, valor in propio.items():
            orden += ["--setenv", clave, valor]
        if not self.conf["internet"]:
            orden += ["--unshare-net", "--setenv", "ANDROMEDA_CABINA_INTERNET", "no"]
        orden += ["--chdir", cabinas.CASA_DENTRO]
        # Las opciones van en un archivo: en la lista de procesos, las apps verían tus rutas. Y si a todo el equipo
        # le faltara memoria, lo de aquí adentro se cierra antes que lo de la persona.
        opciones = self.dir / "interior.args"
        opciones.write_bytes(b"\0".join(os.fsencode(str(o)) for o in orden) + b"\0")
        orden = ["/bin/sh", "-c", 'echo 500 2>/dev/null >/proc/self/oom_score_adj; exec bwrap --args 9 -- /usr/bin/python3 -B "$1" 9<"$0"', str(opciones), INTERIOR]
        if self.conf["internet"]:
            # pasta le da internet sin dejarle ver lo que escucha en este equipo (localhost).
            orden = ["pasta", "--config-net", "--quiet", "--no-map-gw", "-t", "none", "-u", "none", "-T", "none", "-U", "none",
                     "--dns-forward", DNS, "--search", "none", "--", *orden]
        envoltura = ["systemd-run", "--user", "--scope", "--quiet", "--collect", f"--unit={cabinas.ambito(self.nombre)}",
                     "--slice=andromeda-cabinas.slice", f"--description={t('Apps de la cabina', 'Apps of the booth')} {self.conf['titulo']}",
                     # Si llega a su tope, el núcleo cierra lo que más gasta y lo demás sigue.
                     "--property=OOMPolicy=continue", *(f"--property={x}" for x in cabinas.tope_de_memoria(self.tope)), "--"]
        self.interior = self.proceso("interior", [*envoltura, *orden], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        threading.Thread(target=self.escuchar_interior, daemon=True).start()
        if not self.al_interior({"hacer": "hola"}, 25).get("listo"):
            raise RuntimeError(t("el espacio de las apps no arrancó", "the app space did not start"))

    def tirar_temporales(self):
        cabinas.quitar(cabinas.taller(self.nombre) / "tmp")

    def escuchar_interior(self):
        for linea in self.interior.stdout:
            try:
                dato = json.loads(linea)
            except ValueError:
                continue
            if isinstance(dato.get("vivas"), int) and (dato["vivas"], dato["corren"]) != (self.apps, self.corren):
                self.apps, self.corren = dato["vivas"], dato["corren"]
                if self.lista:
                    self.publicar()
            for cuenta in dato.get("trabajos") or ([dato] if "sigue" in dato else []):
                self.enterarse(cuenta)
            cola = self.esperas.pop(dato.get("n"), None)
            if cola:
                cola.put(dato)
            elif dato.get("texto"):          # quien preguntó se cansó de esperar (una pausa, por ejemplo): se le guarda
                self.sin_leer[dato["trabajo"]] = self.sin_leer.get(dato["trabajo"], "") + dato["texto"]

    def al_interior(self, pedido, espera=20):
        """Una orden para el interior y su respuesta. Con «espera» en 0 no la aguarda: ya la leerá escuchar_interior."""
        cola = queue.Queue()
        try:
            with self.turno:                 # lo llaman el obrero, la terminal y el vigilante a la vez
                self.numero += 1
                numero = self.numero
                if espera:
                    self.esperas[numero] = cola
                self.interior.stdin.write((json.dumps(dict(pedido, n=numero)) + "\n").encode())
                self.interior.stdin.flush()
            return cola.get(timeout=espera) if espera else {}
        except (OSError, ValueError, queue.Empty):
            if self.esperas.pop(numero, None) is None and espera:
                return cola.get()            # llegó justo ahora
            return {"error": "interior"}

    # ── Contar cómo va ───────────────────────────────────────────────────────
    def estado(self):
        return {"pid": os.getpid(), "nombre": self.nombre, "titulo": self.conf["titulo"], "color": self.conf["color"], "lista": self.lista,
                "ancho": self.ancho, "alto": self.alto, "nodo": self.nodo, "serie": self.serie, "control": self.control, "pausa": self.pausa,
                "x": round(self.x), "y": round(self.y), "actividad": self.actividad, "haciendo": self.haciendo, "apps": self.apps, "ventanas": self.apps if self.ventanas is None else self.ventanas,
                "internet": self.conf["internet"], "fuerza": self.fuerza, "toma": self.toma, "terminal": self.tele, "corren": self.corren,
                "memoria": self.memoria, "tope": self.tope, "despierto": self.desvelo.despierto, "mano": self.mano.pide, "contesto": self.mano.sin_leer(),
                "carpetas": [c["dentro"] for c in self.conf["carpetas"]], "sin_deshacer": self.sin_antes}

    def publicar(self):
        if self.cerrando.is_set():           # su carpeta ya se está yendo
            return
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
        if self.cambiando:
            raise Interrumpida(t("La cabina está empezando otra toma.", "The booth is starting another take."))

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

    @contextlib.contextmanager
    def tecleando(self):
        """El turno del agente en el teclado. Con la distribución de la persona, su «ctrl+a» podría ser otra cosa: hasta que no
        esté puesta la de la cabina, no toca una tecla."""
        with self.tecleo:
            self.permiso()
            if self.teclado.prestado and not self.devolver_teclado():
                raise Interrumpida(t("El teclado de la cabina no contesta. Inténtalo otra vez.", "The booth's keyboard is not answering. Try again."))
            yield

    def con_teclas(self, texto, accion):
        codigos = ei.combinacion(texto) if texto else []
        with self.tecleando():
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
            if self.control == "persona" and p.get("persona") is not True:
                self.permiso()               # contigo al mando no ve la pantalla: puedes estar escribiendo una contraseña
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
                with self.tecleando():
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
        self.fila = self.fila or que in ("clic", "arrastrar", "tecla")
        return {"listo": True, "x": round(self.x), "y": round(self.y)}

    def escribir(self, texto):
        trozo, raras = "", 0

        def soltar():
            nonlocal trozo, raras
            if trozo:
                raras += sum(letra > "~" for letra in trozo)
                if raras > RARAS:
                    self.fila, raras = True, 0
                self.asentar()
                with self.tecleando():
                    self.manos.texto(trozo)
                trozo = ""
                time.sleep(0.012)
        largo = 1 if len(texto) < 160 else 12        # lo corto, letra por letra; lo largo, a trozos
        for letra in texto:
            self.permiso()
            if letra in "\n\t":
                soltar()
                codigo = ei.TECLAS["return" if letra == "\n" else "tab"]
                with self.tecleando():
                    self.manos.tecla(codigo, True)
                    self.manos.tecla(codigo, False)
                self.fila = True
                time.sleep(0.012)
            elif letra >= " ":
                trozo += letra
                if len(trozo) >= largo:
                    soltar()
        soltar()

    def asentar(self):
        """Antes de las letras que siguen a una tecla o a un clic. En las apps de Qt y de GTK 3, como Firefox, las letras entran
        en cuanto llegan, pero las teclas y los clics hacen fila: con la ventana ocupada, lo que iba después de un Intro quedaba
        antes del salto de línea. Se espera a que nadie tenga nada que hacer: entonces ya los atendieron."""
        if not self.fila:
            return
        self.fila, limite, antes = False, time.monotonic() + SE_ASIENTA, None
        time.sleep(0.03)
        while time.monotonic() < limite:
            try:
                ahora = self.quehacer()
            except (OSError, ValueError, LookupError):
                time.sleep(0.05)                         # sin cómo medirlo, un rato fijo
                return
            if None not in (antes, ahora) and ahora - antes < 2000:
                return
            antes = ahora
            time.sleep(0.01)

    def quehacer(self):
        """Los microsegundos que sus apps llevan trabajando o en espera de turno: con el procesador lleno, la que no avanza
        tampoco ha terminado. None si su KWin, que es quien les pasa las teclas, está en algo."""
        for hilo in Path(f"/proc/{self.procesos['kwin'].pid}/task").iterdir():
            if (hilo / "stat").read_text().rpartition(")")[2].split()[0] == "R":
                return None
        apps = self.grupo(cabinas.ambito(self.nombre))
        espera, = re.findall(r"^some .*total=(\d+)", (apps / "cpu.pressure").read_text(), re.MULTILINE)
        return int((apps / "cpu.stat").read_text().split()[1]) + int(espera)

    def abrir(self, programa, argumentos=()):
        # Una ruta de una carpeta compartida se traduce a como se ve desde dentro.
        dentro = [cabinas.por_dentro(self.conf, str(a)) or str(a) for a in argumentos]
        return self.al_interior({"hacer": "abrir", "programa": str(programa), "argumentos": dentro})

    # ── La terminal ──────────────────────────────────────────────────────────
    # No pasa por el obrero: mientras algo se compila, el ratón y el teclado siguen sirviendo.
    def terminal(self, p):
        """Corre una orden y espera a que termine, sin pasarse de «segundos». La que tarda más se queda corriendo, con su número."""
        persona = p.get("persona") is True
        self.permiso(persona)
        orden = str(p.get("orden") or "").encode("utf-8", "replace").decode().strip()
        ahogos = self.contar_ahogos()
        r = self.al_interior({"hacer": "terminal", "orden": orden, "carpeta": str(p.get("carpeta") or ""), "numero": self.siguiente})
        if r.get("error"):
            return self.queja(r)
        cuando, numero = time.time(), r["trabajo"]
        self.siguiente = max(self.siguiente, numero + 1)
        self.corriendo[numero] = {"cuando": cuando, "ahogos": ahogos}
        cabinas.apuntar_comando(self.nombre, cuando=cuando, orden=orden[:2000], persona=persona)
        self.tele = {"numero": numero, "orden": orden[:400], "sigue": True, "codigo": None, "texto": ""}
        self.contar_pronto()
        return self.trabajo({"numero": numero, "segundos": p.get("segundos", 20), "persona": persona})

    def trabajo(self, p):
        """Lo que ha dicho una orden desde la última vez, y si ya terminó. Sin número, la lista de todas."""
        self.permiso(p.get("persona") is True)
        if not p.get("numero"):
            r = self.al_interior({"hacer": "trabajos"})
            return self.queja(r) if r.get("error") else {"listo": True, "trabajos": r["trabajos"]}
        numero = int(p["numero"])
        pedido = {"hacer": "trabajo", "numero": numero}
        limite, paso = time.monotonic() + max(0.0, min(ATENTO, float(p.get("segundos") or 0))), 0.02
        r = self.al_interior({**pedido, "parar": p.get("parar") is True})
        while r.get("sigue") and time.monotonic() < limite:
            self.actividad = time.time()
            time.sleep(paso)
            paso = min(0.4, paso * 1.5)
            try:
                self.permiso(p.get("persona") is True)
            except Interrumpida as e:
                return {"error": "espera", "trabajo": numero, "mensaje": t(f"{e} La orden es el trabajo {numero}: pregunta por ella después.", f"{e} The command is job {numero}: ask about it later.")}
            r = self.al_interior(pedido)
        if not r.get("error"):
            r = self.al_interior({**pedido, "leer": True})
        if r.get("error"):
            return self.queja(r)
        self.actividad = time.time()
        suya = self.corriendo.get(numero)
        sin_memoria = numero in self.ahogadas or suya is not None and self.contar_ahogos() > suya["ahogos"]
        return {**r, "texto": self.sin_leer.pop(numero, "") + r["texto"], "sin_memoria": sin_memoria, "tope": self.tope}

    @staticmethod
    def queja(r):
        return {"error": r["error"], "mensaje": t(*QUEJAS[r["error"]]) if r["error"] in QUEJAS else r.get("mensaje", "")}

    def enterarse(self, cuenta):
        """Lo que se acaba de saber de una orden, venga de quien la pidió o del vigilante."""
        numero = cuenta["trabajo"]
        if not cuenta["sigue"] and (suya := self.corriendo.pop(numero, None)):
            if self.contar_ahogos() > suya["ahogos"]:          # con que se haya cerrado uno de sus procesos, lo que dice puede no tener sentido
                self.ahogadas.add(numero)
            cabinas.apuntar_comando(self.nombre, de=suya["cuando"], codigo=cuenta["codigo"], tardo=cuenta["tardo"])
        if self.tele and self.tele["numero"] == numero:
            nueva = {**self.tele, "sigue": cuenta["sigue"], "codigo": cuenta["codigo"], "texto": cuenta.get("ultimo", self.tele["texto"])}
            if nueva != self.tele:
                self.tele = nueva
                if nueva["sigue"]:
                    self.contar_pronto()
                else:
                    self.publicar()          # el final no espera: quien la pidió ya va a mirar cómo quedó

    def contar_pronto(self):
        """Una orden puede decir mil renglones en un segundo: la pantalla se entera, a lo más, cuatro veces."""
        if self.lista and not self.contando:
            self.contando = True
            GLib.timeout_add(250, self._contar_pronto)

    def _contar_pronto(self):
        self.contando = False
        self.publicar()
        return False

    # ── La mano levantada ────────────────────────────────────────────────────
    def levantar_mano(self, p, conexion=None):
        """Lo que pide el agente: que lo atiendas, seguir esperando, saber qué contestaste o bajarla. Va en el hilo de su
        conexión, así que puede esperar sin estorbarle a nadie."""
        if p.get("leer"):
            dicho = self.mano.leer()
            self.publicar()
            return {"listo": True, "dicho": dicho}
        if p.get("bajar"):
            if self.mano.bajar():
                self.cambio_la_mano()
            return {"listo": True}
        if p.get("pregunta"):
            antes = self.mano.numero
            numero = self.mano.levantar(p["pregunta"], p.get("opciones") or (), p.get("en_pantalla") is True, int(p.get("de") or 0))
            self.actividad = time.time()
            if numero != antes:
                self.cambio_la_mano()
        else:
            numero = int(p.get("numero") or (self.mano.dicho or self.mano.pide or {}).get("numero") or 0)
            if not numero:
                return {"error": "sin-mano", "mensaje": t("No has preguntado nada.", "You have not asked anything.")}

        def se_fue():
            if self.cerrando.is_set():
                return True
            try:                             # del otro lado ya colgaron
                return conexion is not None and bool(select.select([conexion], [], [], 0)[0]) and not conexion.recv(1, socket.MSG_PEEK)
            except OSError:
                return True
        dicho = self.mano.esperar(numero, max(0.0, float(p.get("esperar") or 0)), se_fue)
        if dicho:
            self.publicar()
        elif se_fue() and self.mano.pide and self.mano.pide["numero"] == numero:
            self.mano.bajar()                # nadie va a leer tu respuesta
            self.cambio_la_mano()
        return {"listo": True, "numero": numero, "dicho": dicho}

    def contestar_mano(self, numero, como, texto=""):
        """Lo que decides tú, venga de donde venga: el vidrio, la torre, el aviso o la terminal."""
        if como == "texto" and not texto.strip():
            return {"error": "vacia", "mensaje": t("Escribe tu respuesta.", "Write your answer.")}
        if not self.mano.contestar(numero, como, texto):
            return {"error": "sin-mano", "mensaje": t("Esa pregunta ya no está puesta.", "That question is no longer up.")}
        self.cambio_la_mano()
        return {"listo": True}

    def cambio_la_mano(self):
        self.publicar()
        if self.aviso:
            GLib.idle_add(self.poner_aviso)

    def poner_aviso(self):
        """El aviso, si hace falta: no en la torre, donde ya se ve, ni mientras grabas. Si no era el momento, se intenta otra vez al rato."""
        pide = self.mano.pide
        if not pide or self.control == "persona" or self.conf.get("examen"):         # en un examen contesta examen.py
            self.aviso.quitar()
        elif self.avisada != pide["numero"]:
            def mirar():
                if not encargos.en_la_torre() and not ocupado.grabando():
                    GLib.idle_add(avisar)

            def avisar():
                if self.mano.pide is pide and self.avisada != pide["numero"] and self.control != "persona":
                    self.avisada = pide["numero"]
                    if self.mano.insiste():
                        self.aviso.quitar()
                    else:
                        self.aviso.poner(pide)
                return False
            threading.Thread(target=mirar, daemon=True).start()
        return False

    def toco_el_aviso(self, que, numero, texto, permiso):
        if que in ("texto", "no"):
            self.contestar_mano(numero, que, texto)
        else:                                # aparte de este servicio: si no, cerrar la cabina cerraría también su ventana
            subprocess.Popen(["systemd-run", "--user", "--quiet", "--collect", f"--setenv=XDG_ACTIVATION_TOKEN={permiso}", "/usr/libexec/andromeda-ventana", "cabinas",
                              self.nombre + (":control" if que == "control" else "")], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def cuidar_la_mano(self):
        """Cada tanto: si quien la levantó ya no está, se baja; si no era momento de avisarte, a lo mejor ya lo es."""
        if self.mano.pide:
            try:
                os.kill(self.mano.de or os.getpid(), 0)
            except OSError:
                self.mano.bajar()
                self.publicar()
            if self.aviso:
                self.poner_aviso()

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
            self.corriendo.clear()
            self.sin_leer.clear()
            self.tele, self.corren = None, 0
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
                resultado = self.no_se_entiende(e)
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

    @staticmethod
    def no_se_entiende(e):
        return {"error": "orden", "mensaje": t(f"A la orden le falta algo o no se entiende: {e}", f"The order is missing something or makes no sense: {e}")}

    def pedir(self, pedido, espera=90, conexion=None):
        que = pedido.get("hacer")
        if que == "estado":
            return self.estado()
        if que == "pausa":
            return self.poner_pausa("persona" if pedido.get("valor", True) else "")
        if que == "control":
            return self.poner_control("persona" if pedido.get("persona") else "agente")
        if que == "fuerza":
            return self.poner_fuerza(pedido.get("valor", 100))
        if que == "memoria":
            return self.poner_memoria()
        if que in ("terminal", "trabajo", "mano", "contestar"):
            try:
                if que == "mano":
                    return self.levantar_mano(pedido, conexion)
                if que == "contestar":
                    return self.contestar_mano(int(pedido.get("numero") or 0), "no" if pedido.get("no") else "texto", str(pedido.get("texto") or ""))
                return self.terminal(pedido) if que == "terminal" else self.trabajo(pedido)
            except Interrumpida as e:
                return {"error": "espera", "mensaje": str(e)}
            except (TypeError, ValueError) as e:
                return self.no_se_entiende(e)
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
        with self.mando:
            if quien != self.control:
                if quien == "persona":
                    self.control = quien     # desde aquí el agente ya no empieza nada
                    self.prestar_teclado()
                    if self.pausa:
                        self.poner_pausa("")             # congelada no respondería
                    self.mano.toman_el_control()
                else:
                    with self.tecleo:        # una tecla tuya a media mudanza se quedaría apretada
                        self.soltar_todo()
                        self.devolver_teclado()
                        self.control = quien
                    self.mano.devuelven_el_control()
                self.cuidar_piloto()
                self.cambio_la_mano()
            return {"listo": True, "control": self.control}

    def prestar_teclado(self, de_nuevo=False):
        """Contigo al mando, la cabina escribe como tu escritorio. «de_nuevo»: a media sesión cambiaste de distribución."""
        try:
            suyo = teclado.de_la_persona()
            with self.tecleo:                # si el agente tenía algo apretado, que lo suelte antes
                self.teclado.poner(self.manos, suyo, teclado.puesta(), teclado.pegajosas())
                if not de_nuevo:
                    teclado.trabar(self.manos, teclado.luces(suyo))
        except Exception as e:               # noqa: BLE001 — con otras letras, pero el control es tuyo
            print("sin prestar el teclado:", repr(e), flush=True)

    def devolver_teclado(self):
        """El de la cabina, y sin Bloq Mayús ni Bloq Num. Dice si quedó."""
        try:
            with self.tecleo:
                teclado.trabar(self.manos, {teclado.MAYUS: False, teclado.NUM: False})
                self.teclado.poner(self.manos)
        except Exception as e:               # noqa: BLE001 — se intenta otra vez antes de que el agente escriba (ver tecleando)
            print("sin devolver el teclado:", repr(e), flush=True)
        return not self.teclado.prestado

    def cambio_tu_teclado(self, *_):
        if self.control == "persona":
            self.prestar_teclado(de_nuevo=True)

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

    def grupo(self, suyo=""):
        """La carpeta del núcleo con lo que gasta este servicio, o la de sus apps."""
        mio = Path("/sys/fs/cgroup" + Path("/proc/self/cgroup").read_text().strip().split("::", 1)[1])
        return mio.parent / suyo if suyo else mio

    def medir(self):
        """Cada segundo: cuánto del procesador y de la memoria usan su escritorio y sus apps."""
        try:
            total = sum(int((grupo / "cpu.stat").read_text().split()[1]) for grupo in (self.grupo(), self.grupo(cabinas.ambito(self.nombre))))      # usage_usec, el primero
        except (OSError, ValueError, IndexError):
            return True
        ahora = time.monotonic()
        if self.medido:
            nucleos = max(0.0, (total - self.gastado) / 1e6 / (ahora - self.medido))
            uso = round(min(100.0, 100 * nucleos / (os.cpu_count() or 1)), 1)
            if abs(uso - self.uso) >= 0.5:
                self.uso = uso
                self.Uso(uso)
            if self.corren and nucleos >= 0.25:
                self.movido = time.time()    # algo se compila o se convierte, aunque el agente no pregunte
        self.gastado, self.medido = total, ahora
        self.medir_memoria()
        if self.tele and self.tele["sigue"] and not self.pausa and not self.cambiando:
            self.al_interior({"hacer": "trabajo", "numero": self.tele["numero"]}, espera=0)        # para que la pantalla no se quede atrás
        return True

    # ── La memoria: lo que usan sus apps y su tope ───────────────────────────
    def poner_memoria(self):
        """Cambió su tope: se aplica sin cerrar nada, mientras quepa."""
        self.tope = cabinas.memoria_de(cabinas.existe(self.nombre))
        cabinas.sistema("set-property", "--runtime", cabinas.ambito(self.nombre), *cabinas.tope_de_memoria(self.tope))
        self.publicar()
        return {"listo": True, "tope": self.tope}

    def contar_ahogos(self):
        """Cuántas veces el núcleo tuvo que cerrar algo porque a sus apps no les alcanzó la memoria."""
        try:
            return int(dict(x.split() for x in (self.grupo(cabinas.ambito(self.nombre)) / "memory.events").read_text().splitlines())["oom_kill"])
        except (OSError, ValueError, KeyError):
            return 0

    def medir_memoria(self):
        try:
            grupo = self.grupo(cabinas.ambito(self.nombre))
            detalle = dict(x.split() for x in (grupo / "memory.stat").read_text().splitlines())
            # Sin contar los archivos que el núcleo guarda por si acaso: esos los suelta cuando hagan falta.
            usada = max(0, int((grupo / "memory.current").read_text()) - int(detalle["inactive_file"]))
        except (OSError, ValueError, KeyError):
            return
        if abs(usada - self.memoria) >= self.tope / 100:
            self.memoria = usada
            self.Memoria(float(usada), float(self.tope))
        ahogos = self.contar_ahogos()
        if ahogos > self.ahogos and time.time() - self.aviso_ahogo > 600:
            self.aviso_ahogo = time.time()
            threading.Thread(target=comun.avisar, daemon=True, args=(
                t(f"A «{self.conf['titulo']}» no le alcanzó la memoria", f"“{self.conf['titulo']}” ran out of memory"),
                t(f"Llegó a su tope ({cabinas.en_gb(self.tope)}) y se cerró lo que más gastaba ahí adentro. Lo tuyo sigue igual.",
                  f"It reached its limit ({cabinas.en_gb(self.tope)}) and whatever used the most in there was closed. Your things are untouched."), "andromeda-cabinas", t("Cabinas", "Booths"))).start()
        self.ahogos = ahogos                 # al empezar otra toma vuelve a cero

    # ── Que el equipo no se duerma a medio trabajo ───────────────────────────
    def trabajando(self):
        """¿Hay un agente en lo suyo? Cinco minutos sin moverse y ya no cuenta; media hora, si tiene un encargo y sigue
        conectado: algunos piensan largo. En pausa, contigo al mando, con poca batería o si solo espera a que le contestes,
        el equipo se duerme como siempre."""
        if self.pausa or self.control == "persona" or ocupado.con_poca_bateria():
            return False
        quieto = time.time() - max(self.actividad, self.movido)
        return quieto < CALMA or quieto < 6 * CALMA and not self.mano.pide and bool(encargos.en(self.nombre) and encargos.agente(self.nombre))

    def soltar_todo(self):
        if ("tecla", ei.TECLAS["alt"]) in self.pulsado:              # en muchas apps, un Alt que se aprieta y se suelta solo se va al menú
            for abajo in (True, False):
                with contextlib.suppress(ei.SinManos):
                    self.manos.tecla(ei.TECLAS["ctrl"], abajo)
        for clase, codigo in list(self.pulsado):
            try:
                (self.manos.boton if clase == "boton" else self.manos.tecla)(codigo, False)
            except ei.SinManos:
                pass
        self.pulsado.clear()

    def vigilar(self):
        """Cada tanto: si KWin o el interior se cerraron, termina; si la persona graba, congela; si alguien trabaja, el equipo no se duerme."""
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
            self.al_interior({"hacer": "trabajos" if self.corriendo else "hola"}, espera=0)
        if self.desvelo.poner(self.trabajando()):
            self.publicar()
        self.cuidar_la_mano()
        return True

    def latido(self):
        try:
            self.manos.atender()
            self.puerta.atender()
            if self.ventanas is not None and (cuantas := self.puerta.cuantas_ventanas()) not in (None, self.ventanas):
                self.ventanas = cuantas
                self.publicar()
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

    @dbus.service.signal(INTERFAZ, signature="dd")
    def Memoria(self, usada, tope):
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
        with self.tecleo:
            if self.control == "persona" and codigo:
                self.manos.boton(codigo, bool(abajo))
                (self.pulsado.add if abajo else self.pulsado.discard)(("boton", codigo))

    @dbus.service.method(INTERFAZ, in_signature="dd", out_signature="")
    def Rueda(self, horizontal, vertical):
        if self.control == "persona":
            self.manos.rueda_fina(max(-500, min(500, horizontal)), max(-500, min(500, vertical)))

    @dbus.service.method(INTERFAZ, in_signature="ib", out_signature="")
    def Tecla(self, codigo, abajo):
        with self.tecleo:
            if self.control == "persona" and 0 < codigo < 256:
                self.manos.tecla(int(codigo), bool(abajo))
                (self.pulsado.add if abajo else self.pulsado.discard)(("tecla", int(codigo)))

    @dbus.service.method(INTERFAZ, in_signature="b", out_signature="")
    def Atento(self, aqui):
        """Con el control en la mano, te fuiste a otra ventana (Alt + Tab) o regresaste. Al irte, lo que tuvieras apretado se
        suelta: tu ventana ya no se entera de cuándo lo sueltas tú. Al volver, el teclado se pone como lo traigas."""
        with self.tecleo:
            if self.control == "persona" and aqui:
                self.prestar_teclado()
            elif self.control == "persona":
                self.soltar_todo()

    @dbus.service.method(INTERFAZ, in_signature="s", out_signature="")
    def Texto(self, texto):
        if self.control == "persona" and texto:
            self.manos.texto(str(texto)[:4000])

    @dbus.service.method(INTERFAZ, in_signature="is", out_signature="")
    def Contestar(self, numero, texto):
        """Lo que escribiste en el vidrio, o la opción que arrancaste."""
        self.contestar_mano(int(numero), "texto", str(texto))

    @dbus.service.method(INTERFAZ, in_signature="i", out_signature="")
    def AhoraNo(self, numero):
        self.contestar_mano(int(numero), "no")

    # ── El enchufe de las órdenes ────────────────────────────────────────────
    def atender(self, conexion):
        with conexion:
            try:
                conexion.settimeout(10)
                pedido = json.loads(conexion.makefile("r", encoding="utf-8").readline(1 << 20) or "{}")
                respuesta = self.pedir(pedido, conexion=conexion) if isinstance(pedido, dict) else {"error": "orden"}
                conexion.sendall((json.dumps(respuesta, ensure_ascii=False) + "\n").encode())
            except (OSError, ValueError):
                pass

    def abrir_enchufe(self):
        """Antes de decir que está lista: así nadie toca una puerta que todavía no existe."""
        ruta = self.dir / "control.sock"
        escucha = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        escucha.bind(str(ruta))
        os.chmod(ruta, 0o600)
        escucha.listen(16)
        return escucha

    def puerta_de_ordenes(self, escucha):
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
            self.aviso = manos.Aviso(bus, self.conf["titulo"], self.toco_el_aviso)
            for senal in ("layoutChanged", "layoutListChanged"):     # si cambias de distribución con el control en la mano, la cabina te sigue
                bus.add_signal_receiver(self.cambio_tu_teclado, senal, "org.kde.KeyboardLayouts", path="/Layouts")
            threading.Thread(target=self.obrero, daemon=True).start()
            threading.Thread(target=self.puerta_de_ordenes, args=(self.abrir_enchufe(),), daemon=True).start()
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
        self.desvelo.poner(False)
        self.mano.bajar()
        if self.aviso:
            self.aviso.quitar()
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
        self.tirar_temporales()              # al final: si son muchos y systemd se cansa de esperar, no se pierde nada más
