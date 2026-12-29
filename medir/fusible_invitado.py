#!/usr/bin/python3
"""Lo que corre dentro de la máquina de fusible.py: quién cae cuando se acaba la memoria, y cuánto se atora todo antes.

Es una medición de una sola vez: no forma parte de Andromeda.
"""
import glob
import os
import pwd
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, "/var/lib/medir")
import invitado as i  # noqa: E402

di, corre, como, caso, espera, pid_de = i.di, i.corre, i.como, i.caso, i.espera, i.pid_de
ACTORES = "/var/lib/medir/actores"
UID = 0
SESION = ""

PING = r'''
import sys, time
from gi.repository import Gio, GLib
bus = Gio.bus_get_sync(Gio.BusType.SESSION)
f = open(sys.argv[1], "w", buffering=1)
while True:
    dato = []
    for nombre in ("org.kde.KWin", "org.kde.plasmashell"):
        t = time.monotonic()
        try:
            bus.call_sync(nombre, "/", "org.freedesktop.DBus.Peer", "Ping", None, None, Gio.DBusCallFlags.NO_AUTO_START, 25000, None)
            dato.append(round(time.monotonic() - t, 3))
        except GLib.Error as e:
            dato.append(-1)
    print(round(time.monotonic(), 2), *dato, file=f)
    time.sleep(0.25)
'''
FUSIBLE = r'''
import sys, time
sys.path.insert(0, "/var/lib/medir/python")
from gi.repository import GLib
from andromeda import fusible, ia
f = open(sys.argv[1], "w", buffering=1)
def fundido(fuera):
    print("fundido", round(time.monotonic(), 2), fuera, ia.memoria(), file=f)
x = fusible.Fusible(fundido)
aviso = x.avisaron
def avisaron(*a):
    print("aviso", round(time.monotonic(), 2), ia.memoria()["libre"] >> 20, fusible.piso(ia.memoria()["total"]) >> 20, file=f)
    return aviso(*a)
x.avisaron = avisaron
print("puesto", x.poner(), fusible.motores(), file=f)
GLib.MainLoop().run()
'''


def unidad(nombre, *orden, propiedades=()):
    """Cada cosa en su propia unidad de la sesión, como abre Plasma las apps."""
    como("systemd-run", "--user", "--quiet", "--slice=app.slice", f"--unit={nombre}", *[x for p in propiedades for x in ("-p", p)], *orden)


def estado(nombre):
    dicho = como("systemctl", "--user", "show", nombre, "-p", "ActiveState,Result,ExecMainStatus,ActiveExitTimestampMonotonic,OOMScoreAdjust,MainPID").stdout
    return dict(x.split("=", 1) for x in dicho.splitlines() if "=" in x)


def puntajes():
    """Cómo ve hoy el núcleo a cada programa: su puntaje para cerrarlo si se acaba la memoria."""
    lista = []
    for f in glob.glob("/proc/[0-9]*/oom_score_adj"):
        c = Path(f).parent
        try:
            grupo = (c / "cgroup").read_text().strip().split("::")[-1]
            lista.append([(c / "comm").read_text().strip(), int(Path(f).read_text()), int((c / "oom_score").read_text()), os.stat(f).st_uid, grupo[-70:]])
        except (OSError, ValueError):
            pass
    return [x for x in lista if x[4] != "/"]


def inventario():
    i.hasta(60)
    di("inventario", dma=sorted(glob.glob("/dev/dma_heap/*")), ajustes={x: Path("/proc/sys/vm", x).read_text().strip() for x in ("swappiness", "page-cluster", "watermark_scale_factor", "min_free_kbytes", "overcommit_memory")},
       swaps=Path("/proc/swaps").read_text(), zram=corre("zramctl").stdout, meminfo=i.meminfo(), gpu=[x for x in Path("/proc/meminfo").read_text().splitlines() if "GPU" in x],
       oomctl=corre("oomctl").stdout[:6000], puntajes=puntajes(), config=corre("bash", "-c", "grep -h 'DMABUF_HEAPS\\|CONFIG_PSI\\|LRU_GEN' /usr/lib/modules/$(uname -r)/config").stdout)


ENTORNO = ("env", "ANDROMEDA_PYTHON=/var/lib/medir/python", "ANDROMEDA_DRM=/var/lib/medir/drm")


def escenario(con_fusible=False, hasta=6500, activo=45, ritmo=70, dura=100, modelo=4300, crece="navegador"):
    """Una toma grabándose, un estudio que usa 900 MB, dos ventanas abiertas, un modelo en la gráfica y algo que no deja de
    crecer: el navegador, o el propio estudio cargando sus muestras."""
    datos = Path(SESION, "medir")
    datos.mkdir(exist_ok=True)
    os.chown(datos, UID, UID)
    for h in glob.glob("/dev/dma_heap/*"):
        os.chmod(h, 0o666)
    if modo := caso().get("modo"):                           # primero el modo y luego la toma, como lo haría una persona
        dicho = como(*ENTORNO, "/var/lib/medir/bin/andromeda-modo", modo)
        di("girar", salida=dicho.stdout[-3000:], quejas=dicho.stderr[-1500:])
        time.sleep(6)
    for vuelta in range(20):                                 # recién iniciada la sesión puede no haber todavía por dónde sonar
        como("systemctl", "--user", "reset-failed", "toma.service")
        unidad("toma", "/usr/bin/pw-record", "-P", "{ stream.capture.sink = true }", f"{datos}/toma.wav")
        time.sleep(3)
        if estado("toma.service").get("ActiveState") == "active":
            break
    di("toma", vueltas=vuelta + 1, estado=estado("toma.service"))
    unidad("estudio", ACTORES, "estudio", "900", f"{datos}/estudio.txt")
    unidad("archivos", "/usr/bin/dolphin")
    unidad("terminal", "/usr/bin/konsole")
    unidad("ping", "/usr/bin/python3", "-c", PING, f"{datos}/ping.txt")
    time.sleep(8)
    unidad(caso().get("servicio") or "modelo", "/usr/bin/bash", "-c", f"exec -a llama-server {ACTORES} modelo {modelo} 8080 --port 8080 --alias prueba-30b")
    espera(40, lambda: pid_de("llama-server"))
    time.sleep(6)
    if con_fusible:
        unidad("fusible", "/usr/bin/python3", "-c", FUSIBLE, f"{datos}/fusible.txt", propiedades=("MemorySwapMax=0",))
        time.sleep(3)
    time.sleep(12)                                           # los modos marcan al modelo cada 10 segundos y cuidan la toma cada 5
    corre("systemd-run", "--quiet", "--unit=vigia", "-p", "OOMScoreAdjust=-1000", "-p", "LimitMEMLOCK=infinity", ACTORES, "vigia", "/run/medir-vigia.txt")
    p = pid_de("llama-server")
    di("puesta", meminfo=i.meminfo(), modelo={"pid": p, "puntaje": Path(f"/proc/{p}/oom_score_adj").read_text().strip() if p else None, "rss": re.findall(r"VmRSS.*", Path(f"/proc/{p}/status").read_text()) if p else None},
       diario=como("journalctl", "--user", "-b", "-q", "--no-pager", "-o", "cat", "-u", "modelo", "-u", "fusible", "-u", "toma").stdout[-1500:])
    di("puntajes", lista=[x for x in puntajes() if x[3] == UID and re.search("llama|kwin|plasmashell|pipewire|wireplumber|ardour|pw-record|andromeda|python", x[0])])
    i.pide_foto(f"antes-{caso()['nombre']}")                 # la foto detiene un instante a la máquina: antes, no durante
    time.sleep(8)
    t0 = time.monotonic()
    unidad(crece, ACTORES, "crece", str(ritmo), str(hasta), str(activo))
    return t0, dura, datos


def recoge(etiqueta, t0, datos):
    lee = lambda f: Path(f).read_text(errors="replace") if Path(f).exists() else ""  # noqa: E731
    di("escenario", etiqueta=etiqueta, t0=t0, fin=time.monotonic(), vigia=lee("/run/medir-vigia.txt"), estudio=lee(datos / "estudio.txt"), ping=lee(datos / "ping.txt"), fusible=lee(datos / "fusible.txt"),
       modo=como(*ENTORNO, "/var/lib/medir/bin/andromeda-modo", "estado", "--json").stdout[-3000:],
       diario=como("journalctl", "--user", "-b", "-q", "--no-pager", "-o", "short-monotonic", "-u", "andromeda-modo", "-u", "andromeda-estudio", "-u", "modelo", "-u", "ollama").stdout[-3000:],
       avisos=como("journalctl", "--user", "-b", "-q", "--no-pager", "-o", "short-monotonic", "-g", "Se acab|solt").stdout[-1500:],
       guardado={f: lee(Path(SESION, "andromeda", f"{f}.json")) for f in ("modo", "estudio")},
       toma=(datos / "toma.wav").stat().st_size if (datos / "toma.wav").exists() else 0,
       unidades={u: estado(u + ".service") for u in ("toma", "estudio", "archivos", "terminal", "ping", "modelo", "ollama", "navegador", "muestras", "fusible", "andromeda-modo", "andromeda-estudio", "plasma-plasmashell", "plasma-kwin_wayland", "pipewire")},
       caidos=corre("journalctl", "-b", "-q", "--no-pager", "-o", "short-monotonic", "-g", "Out of memory|Killed process|oom-kill|oomd|systemd-oomd|oom_reaper|killed by").stdout[-9000:],
       meminfo=i.meminfo())


def lleno():
    t0, dura, datos = escenario(con_fusible=caso().get("fusible", False), crece=caso().get("crece", "navegador"))
    time.sleep(max(0, dura - (time.monotonic() - t0)))
    recoge("lleno", t0, datos)
    i.pide_foto(f"despues-{caso()['nombre']}")


def apretado():
    """Cabe, pero apretado: lo que no se usa tiene que irse al zram. ¿Cuánto se atora todo mientras?"""
    for clave, valor in (caso().get("sysctl") or {}).items():
        Path("/proc/sys/vm", clave).write_text(str(valor))
    t0, dura, datos = escenario(hasta=2600, activo=30, ritmo=60, dura=75)
    time.sleep(max(0, dura - (time.monotonic() - t0)))
    abiertas = []
    for orden, clase in (("systemsettings", "systemsettings"), ("kwrite", "kwrite")):
        t = time.monotonic()
        unidad(f"abre-{clase}", f"/usr/bin/{orden}")
        listo = espera(60, lambda c=clase: c in como("busctl", "--user", "--no-pager", "list", "--no-legend").stdout.lower() or pid_de(c))
        abiertas.append([clase, bool(listo), round(time.monotonic() - t, 2)])
        time.sleep(4)
    di("abiertas", lista=abiertas)
    recoge("apretado", t0, datos)


i.PASOS.update({"inventario": inventario, "lleno": lleno, "apretado": apretado})
if __name__ == "__main__":
    if sys.argv[1:] == ["antes"]:
        i.antes()
    else:
        UID = pwd.getpwnam(i.QUIEN).pw_uid if any(x.pw_name == i.QUIEN for x in pwd.getpwall()) else 1000
        SESION = f"/run/user/{UID}"
        i.principal()
