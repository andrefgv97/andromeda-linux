#!/usr/bin/python3
"""Lo que corre dentro de la máquina de tiempos.py: en qué se va el tiempo al arrancar y al abrir cada ventana.

    tiempos_invitado.py muestra    desde lo más temprano: el uso del procesador y cada programa que empieza y termina
    tiempos_invitado.py antes      la cuenta y los cambios del caso (los de invitado.py)
    tiempos_invitado.py            con la sesión abierta

Es una medición de una sola vez: no forma parte de Andromeda.
"""
import sys


def muestra():
    """Le pregunta al núcleo, por netlink, por cada programa que empieza (con su orden) y que termina."""
    import ctypes
    import os
    import select
    import socket
    import struct
    import time

    carpeta = "/run/medir/"
    open(carpeta + "acct", "wb").close()
    ctypes.CDLL(None).acct((carpeta + "acct").encode())
    enchufe = socket.socket(16, socket.SOCK_DGRAM, 11)
    enchufe.setsockopt(socket.SOL_SOCKET, 33, 8 << 20)
    enchufe.bind((os.getpid(), 1))
    enchufe.send(struct.pack("<IHHIIIIIIHHI", 40, 3, 0, 0, os.getpid(), 1, 1, 0, 0, 4, 0, 1))
    padres, anota, sistema = {}, open(carpeta + "programas.txt", "w", buffering=1 << 16), open(carpeta + "sistema.txt", "w", buffering=1)
    siguiente = 0.0
    while True:
        ahora = time.monotonic()
        if ahora >= siguiente:
            with open("/proc/stat") as f:
                cpu = f.readline().split()[1:9]
            with open("/proc/diskstats") as f:
                disco = next(((x[5], x[12]) for x in map(str.split, f) if x[2] == "vda"), ("0", "0"))
            sistema.write(f"{ahora:.3f} {' '.join(cpu)} {disco[0]} {disco[1]}\n")
            anota.flush()
            siguiente = ahora + 0.1
        if not select.select([enchufe], [], [], max(0.0, siguiente - time.monotonic()))[0]:
            continue
        try:
            crudo = enchufe.recv(1 << 16)
        except OSError:
            continue
        if len(crudo) < 60:
            continue
        que, _, cuando, a, b, c, d = struct.unpack_from("<IIQIIII", crudo.ljust(80, b"\0"), 36)
        if que == 1:                                                   # se duplica: a, b el padre; c, d el hijo
            if c == d:
                padres[c] = b
        elif que == 2 and a == b:                                      # cambia de programa
            try:
                with open(f"/proc/{a}/cmdline", "rb") as f:
                    orden = f.read(400).replace(b"\0", b" ").decode(errors="replace").strip()
            except OSError:
                orden = "?"
            anota.write(f"+ {cuando / 1e9:.3f} {a} {padres.get(a, 0)} {orden[:220]}\n".replace("\n", " ").rstrip() + "\n")
        elif que == 0x80000000 and a == b:
            anota.write(f"- {cuando / 1e9:.3f} {a}\n")


if sys.argv[1:] == ["muestra"]:
    muestra()

import glob                       # noqa: E402
import os                         # noqa: E402
import pwd                        # noqa: E402
import re                         # noqa: E402
import struct                     # noqa: E402
import time                       # noqa: E402
from pathlib import Path          # noqa: E402

sys.path.insert(0, "/var/lib/medir")
import invitado as i              # noqa: E402

AQUI = Path("/run/medir")
di, corre, como, caso, espera, pid_de = i.di, i.corre, i.como, i.caso, i.espera, i.pid_de


def reloj():
    for _ in range(10):
        di("reloj", encendido=time.monotonic())
        time.sleep(0.12)


def acct():
    """Cuánto procesador gastó cada programa que ya terminó."""
    def num(c):
        return ((c & 0x1FFF) << (3 * (c >> 13))) / 100
    crudo = (AQUI / "acct").read_bytes()
    gasto = {}
    for x in struct.iter_unpack("<bbHIIIIIIfHHHHHHHH16s", crudo[:len(crudo) // 64 * 64]):
        gasto.setdefault(x[6], []).append((x[8], round(num(x[10]) + num(x[11]), 2)))
    return gasto


def programas(desde=0.0, hasta=1e9):
    """[empieza, dura, procesador, pid, padre, orden] de cada programa que corrió en ese rato."""
    vivos, lista = {}, []
    for renglon in (AQUI / "programas.txt").read_text(errors="replace").splitlines():
        p = renglon.split(" ", 4)
        t, pid = float(p[1]), int(p[2])
        if p[0] == "+":
            if pid in vivos:                     # cambió de programa sin cambiar de número (exec)
                vivos[pid][1] = round(t - vivos[pid][0], 3)
            vivos[pid] = [t, None, None, pid, int(p[3]), p[4] if len(p) > 4 else "?"]
            lista.append(vivos[pid])
        elif pid in vivos:
            vivos[pid][1] = round(t - vivos[pid][0], 3)
            del vivos[pid]
    gasto = acct()
    for x in lista:
        if x[1] is not None and gasto.get(x[3]):
            x[2] = gasto[x[3]][-1][1]
        elif x[1] is None:
            x[2] = procesador(x[3])
    return [x for x in lista if desde <= x[0] <= hasta]


def procesador(pid):
    try:
        campos = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        return round((int(campos[11]) + int(campos[12])) / os.sysconf("SC_CLK_TCK"), 2)
    except (OSError, IndexError):
        return None


def hilos(pid):
    """El procesador que lleva gastado un programa, por hilo: los de llvmpipe hacen lo que haría la tarjeta gráfica."""
    suma = {}
    for t in glob.glob(f"/proc/{pid}/task/*"):
        try:
            nombre = re.sub(r"[-:]?\d+$", "", Path(t, "comm").read_text().strip())
            campos = Path(t, "stat").read_text().rsplit(")", 1)[1].split()
            suma[nombre] = suma.get(nombre, 0) + (int(campos[11]) + int(campos[12])) / os.sysconf("SC_CLK_TCK")
        except (OSError, IndexError):
            pass
    return {k: round(v, 2) for k, v in sorted(suma.items(), key=lambda x: -x[1]) if v > 0.005}


def unidades(persona):
    orden = ("systemctl", *(("--user",) if persona else ()), "show", "*", "--no-pager", "-p",
             "Id,Type,ActiveState,Result,ConditionResult,InactiveExitTimestampMonotonic,ActiveEnterTimestampMonotonic,ActiveExitTimestampMonotonic,InactiveEnterTimestampMonotonic,After,CPUUsageNSec")
    lista = []
    for trozo in (como if persona else corre)(*orden, espera=60).stdout.split("\n\n"):
        u = dict(x.split("=", 1) for x in trozo.splitlines() if "=" in x)
        if int(u.get("InactiveExitTimestampMonotonic") or 0) or int(u.get("ActiveEnterTimestampMonotonic") or 0):
            lista.append([u.get("Id"), u.get("Type", ""), u.get("ActiveState"), *(int(u.get(k) or 0) // 1000 for k in ("InactiveExitTimestampMonotonic", "ActiveEnterTimestampMonotonic", "ActiveExitTimestampMonotonic", "InactiveEnterTimestampMonotonic")),
                          (int(u["CPUUsageNSec"]) // 1000000 if u.get("CPUUsageNSec", "").isdigit() and int(u["CPUUsageNSec"]) < 1 << 60 else None), u.get("After", "")])
    return lista


def arranque():
    i.hasta(50)
    reloj()
    uid = pwd.getpwnam(i.QUIEN).pw_uid
    dice = {}
    for persona in (False, True):
        quien = ("--user",) if persona else ()
        f = como if persona else corre
        dice["persona" if persona else "sistema"] = {k: f("systemd-analyze", *quien, *o, "--no-pager").stdout[:9000] for k, o in
                                                    (("total", ("time",)), ("culpables", ("blame",)), ("cadena", ("critical-chain",)))}
    dice["cadena_entrada"] = corre("systemd-analyze", "critical-chain", "--no-pager", "display-manager.service", "plasmalogin.service").stdout[:5000]
    di("analiza", **dice)
    di("unidades", sistema=unidades(False), persona=unidades(True))
    di("programas", lista=programas())
    di("procesador", lista=(AQUI / "sistema.txt").read_text())
    di("hilos", **{n: hilos(p) for n in ("kwin_wayland", "plasmashell", "ksplashqml", "plasma-login-greeter", "kded6", "Xwayland") if (p := pid_de(n))})
    di("diario", texto=corre("journalctl", "-b", "-q", "--no-pager", "-o", "short-monotonic", "--no-hostname", "-n", "4500").stdout[:900000])
    di("pantalla-de-carga", dice=corre("stat", "-c", "%y %n", f"/run/user/{uid}/andromeda", "/var/home/prueba/.config/ksplashrc").stdout + como("kreadconfig6", "--file", "ksplashrc", "--group", "KSplash", "--key", "Theme").stdout)
    di("arranque-listo")
    time.sleep(3)


# ── Las ventanas ─────────────────────────────────────────────────────────────
NUESTRAS = ("modos", "estudio", "actualizar", "suena", "escenario", "agujero", "constelaciones", "ecos", "cabinas", "cuarentena", "despegue")
OTRAS = (("archivos", ("dolphin",), "dolphin"), ("terminal", ("konsole",), "konsole"), ("preferencias", ("systemsettings",), "systemsettings"), ("calculadora", ("kcalc",), "kcalc"))


def calma():
    """Hasta que el procesador lleve un rato tranquilo."""
    def lee():
        with open("/proc/stat") as f:
            x = [int(n) for n in f.readline().split()[1:9]]
        return sum(x), x[3] + x[4]
    tranquilo, hasta = 0, time.monotonic() + 60
    a = lee()
    while tranquilo < 4 and time.monotonic() < hasta:
        time.sleep(0.5)
        b = lee()
        tranquilo = tranquilo + 1 if (b[1] - a[1]) / max(1, b[0] - a[0]) > 0.72 else 0
        a = b
    return tranquilo >= 4


def abre(nombre, orden, busca, dura=11.0, veces=(1, 2, 3)):
    for vez in veces:
        tranquila = calma()
        reloj()
        t0 = time.monotonic()
        como("systemd-run", "--user", "--quiet", "--collect", "--slice=app.slice", *orden)
        time.sleep(dura)
        fin = time.monotonic()
        quien = corre("pgrep", "-u", i.QUIEN, "-f", busca).stdout.split()
        di("ventana", nombre=nombre, vez=vez, t=t0, fin=fin, tranquila=tranquila, programas=[[round(x[0] - t0, 3), *x[1:]] for x in programas(t0 - 0.05, fin)],
           hilos={p: hilos(p) for p in quien[:3]}, kwin=hilos(pid_de("kwin_wayland")))
        for p in quien:
            corre("kill", p)
        time.sleep(3)


def ventanas():
    i.hasta(75)
    cuales = caso().get("ventanas") or NUESTRAS
    for v in cuales:
        abre(v, ("/usr/libexec/andromeda-ventana", v), f"^/usr/libexec/andromeda-ventanas/andromeda-{v}")
    for nombre, orden, programa in OTRAS:
        if Path("/usr/bin", programa).exists():
            abre(nombre, orden, f"^(/usr/bin/)?{programa}( |$)")
    di("diario", texto=corre("journalctl", "-b", "-q", "--no-pager", "-o", "short-monotonic", "--no-hostname", "-n", "2500", f"_UID={pwd.getpwnam(i.QUIEN).pw_uid}").stdout[:500000])


def ventanas_ab():
    """Cuatro ventanas, como hoy y con lo que se propone, una y una: el lanzador sin otros programas y, en Ecos y
    Despegue, la biblioteca del sonido hasta que algo suene."""
    veloz, hoy = Path("/var/lib/medir/veloz"), AQUI / "hoy"
    dicho = corre("bootc", "usr-overlay")
    di("capa", salida=dicho.stdout[-300:], quejas=dicho.stderr[-300:])
    archivos = [f.relative_to(veloz) for f in sorted((veloz / "usr").rglob("*")) if f.is_file()]
    for f in archivos:
        if Path("/", f).exists():
            (hoy / f).parent.mkdir(parents=True, exist_ok=True)
            (hoy / f).write_bytes(Path("/", f).read_bytes())

    def pon(cual):
        for f in archivos:
            nuevo = (veloz if cual == "b" else hoy) / f
            if nuevo.exists():
                Path("/", f).write_bytes(nuevo.read_bytes())
            else:
                Path("/", f).unlink(missing_ok=True)

    i.hasta(75)
    for v in ("ecos", "despegue", "estudio", "suena"):
        for vuelta in range(5):
            for cual in ("a", "b") if vuelta % 2 == 0 else ("b", "a"):
                pon(cual)
                abre(f"{v}-{cual}", ("/usr/libexec/andromeda-ventana", v), f"^/usr/libexec/andromeda-ventanas/andromeda-{v}", 8.0, (vuelta + 1,))
    pon("a")
    di("diario", texto=corre("journalctl", "-b", "-q", "--no-pager", "-o", "short-monotonic", "--no-hostname", "-n", "2500", f"_UID={pwd.getpwnam(i.QUIEN).pw_uid}").stdout[:300000])


def asentar():
    """La primera sesión de una cuenta: lo que se guarda una vez queda guardado."""
    i.hasta(90)


i.asentar = asentar
i.PASOS.update({"arranque": arranque, "ventanas": ventanas, "ventanas-ab": ventanas_ab})
if __name__ == "__main__":
    if sys.argv[1:] == ["antes"]:
        i.antes()
    else:
        i.principal()
