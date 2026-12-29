#!/usr/bin/python3
"""Lo que corre dentro de la máquina virtual: cuánta memoria usa el escritorio y quién la usa.

    invitado.py antes      antes de la pantalla de inicio: la cuenta y los cambios del caso
    invitado.py            con la sesión abierta: mide y hace los experimentos del caso

El caso llega por SMBIOS como una credencial de systemd (medir.caso, en JSON). Todo se dice por el
puerto serie, un renglón a la vez; lo largo va comprimido.

Es una medición de una sola vez: no forma parte de Andromeda.
"""
import base64
import contextlib
import glob
import gzip
import json
import os
import pwd
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

QUIEN = "prueba"
AQUI = Path("/var/lib/medir")
KB = 1024


def caso():
    try:
        return json.loads(Path("/run/credentials/@system/medir.caso").read_text())
    except (OSError, ValueError):
        return {"nombre": "?", "antes": [], "durante": []}


def di(que, **datos):
    texto = json.dumps({"que": que, **datos}, ensure_ascii=False)
    if len(texto) < 1500:
        print("MEDIDA " + texto, flush=True)
        return
    letras = base64.b64encode(gzip.compress(texto.encode(), 6)).decode()
    trozos = [letras[i:i + 2000] for i in range(0, len(letras), 2000)]
    for i, trozo in enumerate(trozos):
        print(f"MEDIDA-Z {i + 1}/{len(trozos)} {trozo}", flush=True)


def corre(*orden, espera=60, **extra):
    try:
        return subprocess.run([str(x) for x in orden], capture_output=True, text=True, timeout=espera, check=False, **extra)
    except subprocess.TimeoutExpired as e:
        return subprocess.CompletedProcess(orden, 124, str(e.stdout or ""), "se acabó el tiempo")


def como(*orden, espera=60):
    """Como la persona, dentro de su sesión."""
    quien = pwd.getpwnam(QUIEN)
    return corre("runuser", "-u", QUIEN, "--", "env", f"HOME={quien.pw_dir}", f"XDG_RUNTIME_DIR=/run/user/{quien.pw_uid}", "WAYLAND_DISPLAY=wayland-0",
                 f"DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/{quien.pw_uid}/bus", "XDG_CURRENT_DESKTOP=KDE", "XDG_SESSION_TYPE=wayland",
                 "LANG=es_MX.UTF-8", "PATH=/usr/bin:/usr/sbin", *orden, espera=espera)


# ── La memoria ───────────────────────────────────────────────────────────────
def meminfo():
    return {k: int(v.split()[0]) for k, v in (x.split(":") for x in Path("/proc/meminfo").read_text().splitlines())}


def campos(texto):
    salida = {}
    for renglon in texto.splitlines():
        m = re.match(r"(\w+):\s+(\d+) kB", renglon)
        if m:
            salida[m[1]] = int(m[2])
    return salida


def procesos():
    """Cada programa, con lo que ocupa de verdad (PSS): lo compartido se reparte entre quienes lo comparten."""
    lista = []
    for carpeta in glob.glob("/proc/[0-9]*"):
        try:
            suma = campos(Path(carpeta, "smaps_rollup").read_text())
            if not suma.get("Pss"):
                continue
            estado = dict(x.split(":\t", 1) for x in Path(carpeta, "status").read_text().splitlines() if ":\t" in x)
            orden = Path(carpeta, "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace").strip()
            grupo = Path(carpeta, "cgroup").read_text().strip().split("::")[-1]
        except (OSError, ValueError):
            continue
        lista.append({"pid": int(carpeta[6:]), "ppid": int(estado.get("PPid", 0)), "uid": int(estado["Uid"].split()[0]), "nombre": estado["Name"], "orden": orden[:220],
                      "grupo": grupo, "hilos": int(estado.get("Threads", 0)), "pss": suma["Pss"], "anon": suma.get("Pss_Anon", 0), "archivo": suma.get("Pss_File", 0),
                      "compartida": suma.get("Pss_Shmem", 0), "propia": suma.get("Private_Clean", 0) + suma.get("Private_Dirty", 0), "sucia": suma.get("Private_Dirty", 0),
                      "rss": suma["Rss"], "cambio": suma.get("SwapPss", 0)})
    return sorted(lista, key=lambda p: -p["pss"])


def grupos():
    """Lo que systemd le cuenta a cada servicio, con la parte del núcleo que gasta por él."""
    lista = []
    raiz = Path("/sys/fs/cgroup")
    for carpeta, dentro, _ in os.walk(raiz):
        if dentro and not carpeta.endswith((".service", ".scope")):
            continue
        try:
            todo = int(Path(carpeta, "memory.current").read_text())
            partes = dict(x.split() for x in Path(carpeta, "memory.stat").read_text().splitlines())
        except (OSError, ValueError):
            continue
        lista.append({"grupo": carpeta[len(str(raiz)):], "todo": todo // KB,
                      **{k: int(partes.get(k, 0)) // KB for k in ("anon", "file", "shmem", "kernel", "slab_reclaimable", "slab_unreclaimable", "pagetables", "kernel_stack", "sock")}})
    return sorted(lista, key=lambda g: -g["todo"])


def nucleo():
    """Lo que no es de ningún programa."""
    datos = {}
    with contextlib.suppress(OSError):
        datos["modulos"] = sum(int(x.split()[1]) for x in Path("/proc/modules").read_text().splitlines()) // KB
    zonas = Path("/proc/zoneinfo").read_text()
    reserva = 0
    for zona in re.split(r"(?m)^Node ", zonas)[1:]:
        alta = re.search(r"^\s+high\s+(\d+)", zona, re.M)
        proteccion = re.search(r"protection: \(([\d, ]+)\)", zona)
        if alta:
            reserva += int(alta[1]) + (max(map(int, proteccion[1].split(","))) if proteccion else 0)
    datos["reserva_aprox"] = reserva * 4
    try:
        filas = [x.split() for x in Path("/proc/slabinfo").read_text().splitlines()[2:]]
        losas = sorted(((x[0], int(x[14]) * int(x[5]) * 4) for x in filas if len(x) > 14), key=lambda y: -y[1])
        datos["losas"] = losas[:25]
    except (OSError, ValueError, IndexError):
        pass
    datos["temporales"] = [x.split() for x in corre("df", "-k", "-t", "tmpfs", "--output=target,used").stdout.splitlines()[1:]]
    for nombre, ruta in (("zram", "/sys/block/zram0/mm_stat"), ("zram_mide", "/sys/block/zram0/disksize"), ("grandes", "/sys/kernel/mm/transparent_hugepage/enabled"), ("arranque", "/proc/cmdline"),
                         ("nucleo", "/proc/version"), ("carga", "/proc/loadavg"), ("encendido", "/proc/uptime")):
        try:
            datos[nombre] = Path(ruta).read_text().strip()
        except OSError:
            pass
    objetos = []
    for f in glob.glob("/sys/kernel/debug/dri/*/clients") + glob.glob("/sys/kernel/debug/dri/*/virtio-gpu-host-visible-mm"):
        try:
            objetos.append(f + "\n" + Path(f).read_text()[:3000])
        except OSError:
            pass
    datos["dri"] = objetos
    return datos


def mapas(pid, cuantos=45):
    """De qué está hecha la memoria de un programa: montón, bibliotecas, imágenes compartidas…"""
    suma = {}
    nombre = "?"
    try:
        for renglon in Path(f"/proc/{pid}/smaps").read_text().splitlines():
            m = re.match(r"[0-9a-f]+-[0-9a-f]+ (\S+) \S+ \S+ \S+\s*(.*)", renglon)
            if m:
                nombre = re.sub(r"memfd:([\w.-]+).*", r"memfd:\1", m[2]) or "[anónima]"
                nombre = re.sub(r"\d{4,}", "N", nombre) if nombre.startswith("/dev/shm") else nombre
                continue
            m = re.match(r"(Pss|Anonymous|Private_Dirty|Private_Clean|AnonHugePages):\s+(\d+) kB", renglon)
            if m and int(m[2]):
                suma.setdefault(nombre, {}).setdefault(m[1], 0)
                suma[nombre][m[1]] += int(m[2])
    except OSError:
        return []
    return sorted(([n, v] for n, v in suma.items()), key=lambda x: -x[1].get("Pss", 0))[:cuantos]


def uso(limpia=True, veces=3):
    """Memoria ocupada (total menos disponible), en KB, sin lo que el núcleo guarda por si acaso."""
    if limpia:
        os.sync()
        Path("/proc/sys/vm/drop_caches").write_text("3")
        time.sleep(1.5)
    tomas = []
    for _ in range(veces):
        m = meminfo()
        tomas.append(m["MemTotal"] - m["MemAvailable"])
        time.sleep(0.7)
    return sorted(tomas)[len(tomas) // 2]


def foto(etiqueta, a_fondo=True):
    antes = meminfo()
    lista = procesos()
    di("medida", etiqueta=etiqueta, desde=segundos_de_sesion(), meminfo=antes, procesos=lista, grupos=grupos(), nucleo=nucleo(),
       mapas={f"{p['nombre']} {p['pid']}": mapas(p["pid"]) for p in lista[:9]} if a_fondo else {}, limpio=uso(), meminfo_limpio=meminfo())


# ── La sesión ────────────────────────────────────────────────────────────────
def pid_de(nombre, uid=None):
    for f in glob.glob("/proc/[0-9]*/comm"):
        try:
            if Path(f).read_text().strip() == nombre and (uid is None or os.stat(f).st_uid == uid):
                return int(f.split("/")[2])
        except OSError:
            pass
    return None


def espera(limite, que):
    hasta = time.monotonic() + limite
    while time.monotonic() < hasta:
        r = que()
        if r:
            return r
        time.sleep(1)
    return None


INICIO = [0.0]


def segundos_de_sesion():
    return round(time.monotonic() - INICIO[0])


def sesion():
    """Espera al escritorio; None si no cargó. Bazzite se reinicia solo la primera vez."""
    listo = corre("systemctl", "is-system-running", "--wait", espera=420).stdout.strip()
    if listo == "stopping" or re.search(r"(reboot|poweroff|halt|shutdown)\.target", corre("systemctl", "list-jobs", "--no-legend").stdout):
        di("reinicio")
        sys.exit(0)
    uid = pwd.getpwnam(QUIEN).pw_uid
    if "contrasena" in caso().get("antes", []):
        espera(120, lambda: any(p["nombre"].startswith("plasma-login-gr") or "greeter" in p["orden"] for p in procesos()))
        time.sleep(25)
        di("saludador", procesos=[[p["nombre"], p["uid"], p["pss"]] for p in procesos() if p["uid"] not in (0, uid) and p["pss"] > 1000])
        pide_foto("saludador")
        di("pulsa", teclas=[*QUIEN, "ret"])
    pid = espera(300, lambda: pid_de("plasmashell", uid))
    if pid:
        ticks = int(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]) / os.sysconf("SC_CLK_TCK")
        INICIO[0] = time.monotonic() - (float(Path("/proc/uptime").read_text().split()[0]) - ticks)
    di("sesion", estado=listo, plasmashell=pid, desde=segundos_de_sesion() if pid else None)
    # Nadie toca el ratón: que la pantalla no se bloquee ni se apague a media medida.
    como("kwriteconfig6", "--file", "kscreenlockerrc", "--group", "Daemon", "--key", "Autolock", "false")
    for corriente in ("AC", "Battery", "LowBattery"):
        for clave in ("TurnOffDisplayWhenIdle", "DimDisplayWhenIdle"):
            como("kwriteconfig6", "--file", "powerdevilrc", "--group", corriente, "--group", "Display", "--key", clave, "false")
        como("kwriteconfig6", "--file", "powerdevilrc", "--group", corriente, "--group", "SuspendAndShutdown", "--key", "AutoSuspendAction", "0")
    como("busctl", "--user", "call", "org.freedesktop.ScreenSaver", "/ScreenSaver", "org.kde.screensaver", "configure")
    como("busctl", "--user", "call", "org.kde.Solid.PowerManagement", "/org/kde/Solid/PowerManagement", "org.kde.Solid.PowerManagement", "refreshStatus")
    return pid


def hasta(segundos):
    time.sleep(max(0, segundos - segundos_de_sesion()))


def pide_foto(nombre):
    di("foto", nombre=nombre)
    time.sleep(3)


# ── Antes de entrar ──────────────────────────────────────────────────────────
def antes():
    casa = Path(f"/var/home/{QUIEN}")
    if not (AQUI / "lista").exists():
        corre("useradd", "-m", "-G", "wheel", QUIEN)
        subprocess.run(["chpasswd"], input=f"{QUIEN}:{QUIEN}", text=True, check=False)
        Path("/etc/plasmalogin.conf.d").mkdir(exist_ok=True)
        Path("/etc/plasmalogin.conf.d/zz-medir.conf").write_text(f"[Autologin]\nUser={QUIEN}\nSession=plasma\n")
        Path("/etc/sddm.conf.d").mkdir(exist_ok=True)
        Path("/etc/sddm.conf.d/zz-medir.conf").write_text(f"[Autologin]\nUser={QUIEN}\nSession=plasma\n")
        Path("/etc/plasma-setup-done").touch()
        # Como en la segunda sesión de cualquiera: las bienvenidas ya se vieron.
        (casa / ".local/state/andromeda").mkdir(parents=True, exist_ok=True)
        (casa / ".local/state/andromeda/despegue").write_text("99\n")
        (casa / ".config/autostart").mkdir(parents=True, exist_ok=True)
        (casa / ".config/autostart/bazzite-portal.desktop").write_text("[Desktop Entry]\nType=Application\nName=nada\nHidden=true\n")
        (AQUI / "lista").touch()
    cambios = caso().get("antes", [])
    entorno = casa / ".config/environment.d"
    if "contrasena" in cambios:
        for f in ("/etc/plasmalogin.conf.d/zz-medir.conf", "/etc/sddm.conf.d/zz-medir.conf"):
            Path(f).unlink(missing_ok=True)
    if "sin-steam" in cambios:
        (casa / ".config/autostart/steam.desktop").unlink(missing_ok=True)
    if "malloc" in cambios:
        entorno.mkdir(parents=True, exist_ok=True)
        (entorno / "50-malloc.conf").write_text("MALLOC_ARENA_MAX=2\nMALLOC_TRIM_THRESHOLD_=262144\nMALLOC_MMAP_THRESHOLD_=262144\n")
    if "transitorias" in cambios:
        entorno.mkdir(parents=True, exist_ok=True)
        (entorno / "50-imagenes.conf").write_text("QSG_TRANSIENT_IMAGES=1\n")
    if "sin-cubo" in cambios:
        archivo = casa / ".config/kwinrc"
        corre("kwriteconfig6", "--file", archivo, "--group", "Plugins", "--key", "andromeda_cuboEnabled", "false", env={"HOME": "/root", "PATH": "/usr/bin"})
    if "teclado" in cambios:
        corre("kwriteconfig6", "--file", casa / ".config/kwinrc", "--group", "Wayland", "--key", "InputMethod", "", env={"HOME": "/root", "PATH": "/usr/bin"})
    if "recortes" in cambios:
        prepara_prototipos()
        montados((*HOJAS, "org.andromeda.cosmos"), True)
    for unidad in caso().get("sin", []):
        destino = Path("/etc/systemd/system", unidad)
        if not destino.is_symlink():
            destino.symlink_to("/dev/null")
    if caso().get("sin"):
        corre("systemctl", "daemon-reload")
    corre("chown", "-R", f"{QUIEN}:{QUIEN}", casa)
    corre("restorecon", "-RF", casa, "/etc/plasmalogin.conf.d", "/etc/sddm.conf.d")


# ── plasmashell por partes ───────────────────────────────────────────────────
AJUSTES = Path(f"/var/home/{QUIEN}/.config/plasma-org.kde.plasma.desktop-appletsrc")


def secciones(texto):
    lista = [["", []]]
    for renglon in texto.splitlines():
        if renglon.startswith("["):
            lista.append([renglon, []])
        else:
            lista[-1][1].append(renglon)
    return lista


def armar(lista):
    return "\n".join("\n".join(([c] if c else []) + r) for c, r in lista) + "\n"


def sin_widgets(texto, cuales):
    """El mismo escritorio, sin esos widgets."""
    lista = secciones(texto)
    fuera = [c for c, r in lista if re.fullmatch(r"\[Containments\]\[\d+\]\[Applets\]\[\d+\]", c) and any(f"plugin={x}" in r for x in cuales)]
    return armar([[c, r] for c, r in lista if not any(c == f or c.startswith(f + "[") for f in fuera)])


def con_fondo(texto, cual):
    return re.sub(r"(?m)^wallpaperplugin=org\.andromeda\.vivos$", f"wallpaperplugin={cual}", texto)


def solo_lo_minimo(texto):
    """Una barra con menú, bandeja y reloj, y un color liso: lo que gasta plasmashell por existir."""
    lista = secciones(texto)
    widgets = {}
    for c, r in lista:
        m = re.fullmatch(r"\[Containments\]\[\d+\]\[Applets\]\[\d+\]", c)
        p = next((x[7:] for x in r if x.startswith("plugin=")), None)
        if m and p:
            widgets[c] = p
    quedan = ("org.kde.plasma.kickoff", "org.kde.plasma.systemtray", "org.kde.plasma.digitalclock", "org.kde.plasma.icontasks", "org.kde.plasma.panelspacer")
    return con_fondo(sin_widgets(texto, {p for p in widgets.values() if p.startswith("org.andromeda.") or p not in quedan and not p.startswith("org.kde.plasma.")}), "org.kde.color")


def con_plasmashell(etiqueta, texto, descansa=65, a_fondo=False):
    uid = pwd.getpwnam(QUIEN).pw_uid
    como("systemctl", "--user", "stop", "plasma-plasmashell.service")
    espera(20, lambda: not pid_de("plasmashell", uid))
    vacio = uso()
    if texto is not None:
        AJUSTES.write_text(texto)
        shutil.chown(AJUSTES, QUIEN, QUIEN)
    como("systemctl", "--user", "start", "plasma-plasmashell.service")
    pid = espera(40, lambda: pid_de("plasmashell", uid))
    time.sleep(descansa)
    lleno = uso()
    try:
        suma = campos(Path(f"/proc/{pid}/smaps_rollup").read_text())
    except OSError:
        suma = {}
    di("plasmashell", etiqueta=etiqueta, sin=vacio, con=lleno, cuesta=lleno - vacio, pss=suma.get("Pss"), anon=suma.get("Pss_Anon"), archivo=suma.get("Pss_File"), compartida=suma.get("Pss_Shmem"))
    if a_fondo:
        di("mapas", de=etiqueta, mapas=mapas(pid, 70))


ESCRITORIO = ("org.andromeda.sonando", "org.andromeda.afinador", "org.andromeda.ideas", "org.andromeda.metronomo", "org.andromeda.sistema", "org.andromeda.cielo")
BARRA = ("org.andromeda.cubo", "org.andromeda.ambiente", "org.andromeda.estudio", "org.andromeda.actualizar")


def experimento_plasma():
    original = AJUSTES.read_text()
    di("ajustes", texto=original)
    con_plasmashell("igual", original, a_fondo=True)
    con_plasmashell("fondo: color liso", con_fondo(original, "org.kde.color"), a_fondo=True)
    con_plasmashell("sin los seis del escritorio", sin_widgets(original, ESCRITORIO))
    con_plasmashell("sin los cuatro de la barra", sin_widgets(original, BARRA))
    con_plasmashell("sin nada nuestro", con_fondo(sin_widgets(original, ESCRITORIO + BARRA), "org.kde.color"), a_fondo=True)
    con_plasmashell("lo mínimo", solo_lo_minimo(original))
    con_plasmashell("igual", original)
    for uno in ESCRITORIO + BARRA:
        con_plasmashell(f"sin {uno}", sin_widgets(original, (uno,)))
    con_plasmashell("igual", original)
    pide_foto("plasma-final")


# ── Quitar los servicios uno por uno ─────────────────────────────────────────
INTOCABLES = re.compile(r"^(dbus|systemd-|user@|user-runtime|polkit\.|plasmalogin|sddm|display-manager|medir|getty|serial-getty|NetworkManager\.|rtkit|init|session|plasma-kwin|plasma-ksmserver|"
                        r"plasma-core|plasma-workspace|plasma-plasmashell|pipewire|wireplumber|xdg-document|xdg-permission)")


def corriendo(de_la_persona):
    orden = ("systemctl", *(("--user",) if de_la_persona else ()), "list-units", "--type=service,scope", "--state=running", "--no-legend", "--plain", "--no-pager")
    return [x.split()[0] for x in (como if de_la_persona else corre)(*orden).stdout.splitlines() if x.strip()]


def servicios():
    di("corriendo", sistema=corriendo(False), persona=corriendo(True))
    anterior = uso(veces=5)
    di("suelta", unidad="(antes)", queda=anterior)
    # El teclado en pantalla lo abre KWin, no systemd.
    como("kwriteconfig6", "--notify", "--file", "kwinrc", "--group", "Wayland", "--key", "InputMethod", "")
    time.sleep(6)
    ahora = uso(veces=5)
    di("suelta", unidad="teclado en pantalla", queda=ahora, suelta=anterior - ahora, sigue=bool(pid_de("plasma-keyboard")))
    anterior = ahora
    for persona in (True, False):
        for unidad in corriendo(persona):
            if INTOCABLES.match(unidad):
                continue
            r = (como if persona else corre)("systemctl", *(("--user",) if persona else ()), "stop", unidad, espera=40)
            time.sleep(4)
            ahora = uso(veces=5)
            di("suelta", unidad=unidad, persona=persona, queda=ahora, suelta=anterior - ahora, codigo=r.returncode)
            anterior = ahora
    foto("sin-servicios")
    pide_foto("sin-servicios")


# ── Abrir y cerrar lo nuestro: qué se queda ──────────────────────────────────
def suya(nombre="plasmashell"):
    pid = pid_de(nombre, None if nombre == "kwin_wayland" else pwd.getpwnam(QUIEN).pw_uid)
    try:
        s = campos(Path(f"/proc/{pid}/smaps_rollup").read_text())
        return s.get("Pss_Anon", 0) + s.get("Pss_Shmem", 0)
    except OSError:
        return 0


def abre_y_cierra(etiqueta, abrir, cerrar, abierto=12, cerrados=(15, 75)):
    antes, plasma, kwin = uso(), suya(), suya("kwin_wayland")
    abrir()
    time.sleep(abierto)
    con = uso()
    con_plasma, con_kwin = suya(), suya("kwin_wayland")
    pide_foto("abre-" + re.sub(r"\W+", "-", etiqueta))
    cerrar()
    despues, t0 = [], time.monotonic()
    for s in cerrados:
        time.sleep(max(0, s - (time.monotonic() - t0)))
        despues.append([s, uso(), suya(), suya("kwin_wayland")])
    di("abre", etiqueta=etiqueta, antes=antes, abierto=con, despues=despues, plasma=[plasma, con_plasma, despues[-1][2]], kwin=[kwin, con_kwin, despues[-1][3]],
       cuesta=con - antes, se_queda=despues[-1][1] - antes, servicios=[u for u in corriendo(True) if "andromeda" in u])


def tecla(*teclas):
    di("pulsa", teclas=list(teclas))
    time.sleep(1)


def clic(x, y):
    di("clic", x=x, y=y)
    time.sleep(1.5)


def en_sesion(*orden):
    como("systemd-run", "--user", "--quiet", "--collect", "--slice=app.slice", "--setenv=LANG=es_MX.UTF-8", *orden)


def abrir():
    # Un par de vueltas sin hacer nada: cuánto se mueve la cuenta sola.
    for _ in range(2):
        abre_y_cierra("nada", lambda: None, lambda: None, 5, (10,))
    barra = {"menú de inicio": (14, 15), "cubo": (41, 15), "volumen": (1563, 15), "ambiente": (1620, 15), "estudio": (1671, 15), "actualizar": (1698, 15), "calendario": (1807, 15)}
    for nombre, (x, y) in barra.items():
        abre_y_cierra(f"barra: {nombre}", lambda x=x, y=y: clic(x, y), lambda: tecla("esc"), 8, (10, 40))
    cubo = ("busctl", "--user", "call", "org.kde.kglobalaccel", "/component/kwin", "org.kde.kglobalaccel.Component", "invokeShortcut", "s", "AndromedaCubo")
    abre_y_cierra("el Cubo", lambda: como(*cubo), lambda: tecla("esc"), 15, (15, 100))
    abre_y_cierra("el Cubo, otra vez", lambda: como(*cubo), lambda: tecla("esc"), 15, (15, 100))
    for v in ("estudio", "suena", "ecos", "cabinas", "cuarentena", "escenario", "agujero", "constelaciones", "despegue"):
        abre_y_cierra(f"ventana: {v}", lambda v=v: en_sesion("/usr/libexec/andromeda-ventana", v), lambda v=v: corre("pkill", "-f", f"^/usr/libexec/andromeda-ventanas/andromeda-{v} "), 14, (12, 45))
    abre_y_cierra("Modo Estudio", lambda: en_sesion("andromeda", "estudio", "on"), lambda: en_sesion("andromeda", "estudio", "off"), 25, (20, 45))
    abre_y_cierra("ambiente encendido", lambda: en_sesion("andromeda", "ambiente", "on"), lambda: en_sesion("andromeda", "ambiente", "off"), 20, (20, 60))
    abre_y_cierra("música encendida", lambda: en_sesion("andromeda", "musica", "on"), lambda: en_sesion("andromeda", "musica", "off"), 20, (20, 60))
    di("corriendo", sistema=corriendo(False), persona=corriendo(True))
    time.sleep(90)
    foto("al final")


# ── Cada tema ────────────────────────────────────────────────────────────────
def pon_tema(cual):
    return como("systemd-run", "--user", "--quiet", "--collect", "--wait", "--pipe", "--slice=app.slice", "--setenv=LANG=es_MX.UTF-8", "andromeda", "tema", cual, espera=120)


def temas():
    if caso().get("mueve"):
        en_sesion("andromeda", "tema", "animacion", "on")
        time.sleep(30)
    antes = uso()
    di("tema", cual="cosmico", cuando="de inicio", queda=antes, plasma=suya(), kwin=suya("kwin_wayland"))
    for cual in ("mercury", "mercuryclaro", "lino", "consola", "cristal", "metal", "papel", "cosmico"):
        pon_tema(cual)
        time.sleep(40)
        di("tema", cual=cual, cuando="recién cambiado", queda=uso(), plasma=suya(), kwin=suya("kwin_wayland"))
        pide_foto(f"tema-{cual}")
    for cual in ("cosmico", "mercury", "mercuryclaro", "lino", "consola", "cristal", "metal", "papel"):
        pon_tema(cual)
        time.sleep(10)
        con_plasmashell(f"tema {cual}, de cero", None)


# ── Las ideas para que pese menos, probadas ──────────────────────────────────
SHARE = Path("/usr/share/plasma")
PROTO = AQUI / "proto"
HOJAS = {
    "org.andromeda.cubo": ("raiz.expanded", """        Layout.preferredWidth: 420
        Layout.preferredHeight: 330
        Layout.minimumWidth: 380
        Layout.minimumHeight: 300
"""),
    "org.andromeda.ambiente": ("raiz.expanded || !raiz.enBarra", """        readonly property int orilla: raiz.enBarra ? 6 : 28
        Layout.preferredWidth: 520 + orilla * 2
        Layout.preferredHeight: 400 + orilla * 2 + (raiz.enBarra ? 0 : 6)
        Layout.minimumWidth: Layout.preferredWidth
        Layout.minimumHeight: Layout.preferredHeight
        Layout.maximumWidth: raiz.enBarra ? Layout.preferredWidth : Infinity
        Layout.maximumHeight: raiz.enBarra ? Layout.preferredHeight : Infinity
"""),
    "org.andromeda.estudio": ("raiz.expanded || !raiz.enBarra", """        Layout.preferredWidth: raiz.enVentana ? 888 : 840
        Layout.preferredHeight: raiz.enVentana ? 594 : 546
        Layout.minimumWidth: raiz.enVentana ? 760 : Math.min(840, Math.round(Screen.width * 0.9))
        Layout.minimumHeight: raiz.enVentana ? 500 : Math.min(546, Math.round(Screen.height * 0.8))
"""),
    "org.andromeda.actualizar": ("raiz.expanded || !raiz.enBarra", """        Layout.preferredWidth: raiz.enVentana ? 960 : 864
        Layout.preferredHeight: raiz.enVentana ? 620 : 540
        Layout.minimumWidth: raiz.enVentana ? 940 : Math.min(864, Math.round(Screen.width * 0.9))
        Layout.minimumHeight: raiz.enVentana ? 620 : Math.min(540, Math.round(Screen.height * 0.8))
"""),
}


def al_abrirse(texto, cuando, medidas):
    """La ventanita de la barra se arma cuando se abre, no antes."""
    marca = "    fullRepresentation: Item {\n"
    assert texto.count(marca) == 1
    texto = texto.rstrip()
    assert texto.endswith("\n    }\n}")
    texto = texto.replace(marca, marca + medidas + f"        Loader {{ anchors.fill: parent; active: {cuando}; sourceComponent: Item {{\n")
    return texto[:-2] + "\n    } }\n}\n"


def a_la_medida(texto):
    """El cielo y el disco se abren del tamaño en que se ven."""
    cielo = """        source: Qt.resolvedUrl("../images/cielo.jpg")\n"""
    disco = """            source: Qt.resolvedUrl("../images/disco.png")\n"""
    assert cielo in texto and disco in texto
    texto = texto.replace(cielo, """        source: width > 0 && height > 0 ? Qt.resolvedUrl("../images/cielo.jpg") : ""
        sourceSize: Qt.size(Math.round(width * Screen.devicePixelRatio), Math.round(height * Screen.devicePixelRatio))\n""")
    return texto.replace(disco, """            source: width > 0 ? Qt.resolvedUrl("../images/disco.png") : ""
            sourceSize: Qt.size(Math.round(width * Screen.devicePixelRatio), Math.round(width * Screen.devicePixelRatio))\n""")


def prepara_prototipos():
    for nombre, (cuando, medidas) in HOJAS.items():
        carpeta = PROTO / nombre
        shutil.copytree(SHARE / "plasmoids" / nombre, carpeta, dirs_exist_ok=True)
        archivo = carpeta / "contents/ui/main.qml"
        archivo.chmod(0o644)
        archivo.write_text(al_abrirse(archivo.read_text(), cuando, medidas))
    carpeta = PROTO / "org.andromeda.cosmos"
    shutil.copytree(SHARE / "wallpapers/org.andromeda.cosmos", carpeta, dirs_exist_ok=True)
    archivo = carpeta / "contents/ui/Galaxia.qml"
    archivo.chmod(0o644)
    archivo.write_text(a_la_medida(archivo.read_text()))
    corre("chcon", "-R", "--reference", SHARE / "wallpapers", PROTO)


def montados(cuales, poner):
    for nombre in cuales:
        destino = next(d for d in (SHARE / "plasmoids" / nombre, SHARE / "wallpapers" / nombre) if d.is_dir())
        r = corre("mount", "--bind", PROTO / nombre, destino) if poner else corre("umount", destino)
        if r.returncode:
            di("tropiezo", paso=f"montar {nombre}", dice=r.stderr[-200:])


def con(etiqueta, texto, montar=(), entorno=(), **extra):
    montados(montar, True)
    if entorno:
        como("systemctl", "--user", "set-environment", *entorno)
    # Plasma guarda compilado lo que ya leyó, y a los archivos de la imagen no les mira la fecha:
    # se empieza sin nada guardado y se calienta una vez, igual para todos.
    como("systemctl", "--user", "stop", "plasma-plasmashell.service")
    shutil.rmtree(Path(f"/var/home/{QUIEN}/.cache/plasmashell/qmlcache"), ignore_errors=True)
    AJUSTES.write_text(texto)
    shutil.chown(AJUSTES, QUIEN, QUIEN)
    como("systemctl", "--user", "start", "plasma-plasmashell.service")
    time.sleep(28)
    desde = time.time()
    con_plasmashell(etiqueta, texto, **extra)
    quejas = corre("journalctl", "-b", "--no-pager", "-o", "cat", f"--since=@{int(desde)}", "--grep=andromeda.*(Error|error|not defined|Cannot|Unable|failed)").stdout
    di("quejas", etiqueta=etiqueta, dice=quejas[-900:])
    pide_foto("proto-" + re.sub(r"\W+", "-", etiqueta))
    if entorno:
        como("systemctl", "--user", "unset-environment", *(x.split("=")[0] for x in entorno))
    como("systemctl", "--user", "stop", "plasma-plasmashell.service")
    montados(montar, False)


def prototipos():
    prepara_prototipos()
    original = AJUSTES.read_text()
    barra, galaxia = tuple(HOJAS), ("org.andromeda.cosmos",)
    sin_adelanto, transitorias = ("PLASMA_PRELOAD_POLICY=none",), ("QSG_TRANSIENT_IMAGES=1",)
    con("igual", original, a_fondo=True)
    con("Plasma no adelanta nada", original, entorno=sin_adelanto)
    con("los cuatro de la barra, al abrirse", original, montar=barra)
    con("galaxia a la medida", original, montar=galaxia)
    con("sin copia de las imágenes", original, entorno=transitorias)
    con("los tres juntos", original, montar=barra + galaxia, entorno=transitorias, a_fondo=True)
    con("los tres y Plasma no adelanta nada", original, montar=barra + galaxia, entorno=transitorias + sin_adelanto, a_fondo=True)
    con("fondo: color liso", con_fondo(original, "org.kde.color"))
    con("sin los seis del escritorio", sin_widgets(original, ESCRITORIO))
    con("sin los cuatro de la barra", sin_widgets(original, BARRA))
    con("sin nada nuestro", con_fondo(sin_widgets(original, ESCRITORIO + BARRA), "org.kde.color"))
    con("sin nada nuestro y Plasma no adelanta nada", con_fondo(sin_widgets(original, ESCRITORIO + BARRA), "org.kde.color"), entorno=sin_adelanto, a_fondo=True)
    con("igual", original)


# ── El estilo de los botones (Kvantum), que carga cada programa ──────────────
def kvantum():
    casa = Path(f"/var/home/{QUIEN}/.config/Kvantum")
    kv = casa / "kvantum.kvconfig"
    antes = kv.read_text() if kv.exists() else None
    tema = Path("/usr/share/Kvantum/AndromedaCosmico")
    svg, conf = (tema / "AndromedaCosmico.svg").read_text(), (tema / "AndromedaCosmico.kvconfig").read_text()
    variantes = {"Prueba1": svg, "Prueba2": re.sub(r"<image[^>]*?/>", "", svg), "Prueba3": '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect id="nada" width="5" height="5"/></svg>'}
    for nombre, texto in variantes.items():
        (casa / nombre).mkdir(parents=True, exist_ok=True)
        (casa / nombre / f"{nombre}.svg").write_text(texto)
        (casa / nombre / f"{nombre}.kvconfig").write_text(conf)

    def prueba(etiqueta, estilo, cual=None):
        if cual:
            kv.write_text(f"[General]\ntheme={cual}\n")
        corre("chown", "-R", f"{QUIEN}:{QUIEN}", casa)
        r = como("systemd-run", "--user", "--quiet", "--collect", "--unit=prueba-estilo", "/usr/bin/kdialog", "-style", estilo, "--msgbox", "hola")
        time.sleep(6)
        pid = pid_de("kdialog", pwd.getpwnam(QUIEN).pw_uid)
        if not pid:
            di("tropiezo", paso=f"kvantum {etiqueta}", dice=(r.stdout + r.stderr)[-300:] + " | " + corre("journalctl", "-b", "--no-pager", "-o", "cat", "-n", "15", "_SYSTEMD_USER_UNIT=prueba-estilo.service").stdout[-700:])
        try:
            s = campos(Path(f"/proc/{pid}/smaps_rollup").read_text())
        except OSError:
            s = {}
        di("kvantum", etiqueta=etiqueta, anon=s.get("Pss_Anon"), pss=s.get("Pss"), mapas=mapas(pid, 6) if pid else [])
        como("systemctl", "--user", "stop", "prueba-estilo")
        time.sleep(2)

    for _ in range(2):
        prueba("breeze", "breeze")
        prueba("como está", "kvantum", "AndromedaCosmico")
        prueba("una copia igual", "kvantum", "Prueba1")
        prueba("sin las imágenes", "kvantum", "Prueba2")
        prueba("vacío", "kvantum", "Prueba3")
    if antes is not None:
        kv.write_text(antes)


# ── La primera vez: dejar el equipo asentado ─────────────────────────────────
def steam_abierto():
    return [p for p in procesos() if "steam" in p["nombre"].lower()]


def asentar():
    if Path("/usr/bin/bazzite-steam").exists() and not caso().get("sin_internet"):
        # Sin el aviso de la primera vez, que espera un clic: baja su programa y se queda en la pantalla de entrar.
        como("systemd-run", "--user", "--collect", "--quiet", "--unit=steam-primera", "/usr/bin/bazzite-steam", "--disable-firstrun", "-silent")
        abierto = espera(900, lambda: sum(p["nombre"].startswith("steamwebhelper") for p in procesos()) >= 3)
        time.sleep(60)
        di("steam", bajo=bool(abierto), carpeta=corre("du", "-sm", f"/var/home/{QUIEN}/.local/share/Steam").stdout.split("\t")[0], procesos=[p["nombre"] for p in steam_abierto()])
        pide_foto("steam-primera-vez")
        como("/usr/bin/steam", "-shutdown", espera=40)
        espera(60, lambda: not steam_abierto())
        como("systemctl", "--user", "stop", "steam-primera")
    time.sleep(20)


def beelink():
    """El medidor que se le da a la persona, corrido aquí para ver que sirve."""
    r = corre("/usr/bin/python3", "-I", AQUI / "memoria-beelink.py", cwd=AQUI, espera=120)
    di("beelink", codigo=r.returncode, dice=r.stdout, queja=r.stderr[-1500:])


def quejas():
    di("quejas", etiqueta=caso()["nombre"], dice=corre("journalctl", "-b", "--no-pager", "-o", "cat", "_COMM=plasmashell", "--grep=andromeda|Loader|Cannot|TypeError|ReferenceError").stdout[-6000:])


# ── Los fondos, moviéndose de verdad, y lo que suena ─────────────────────────
def con_escena(texto, cual):
    """El fondo que se pide, y que se mueva aunque no haya tarjeta gráfica."""
    grupo = "[Containments][1][Wallpaper][org.andromeda.vivos][General]"
    lista = [[c, r] for c, r in secciones(texto) if c != grupo]
    return armar(lista) + f"\n{grupo}\nAnimacion=true\nPausarSinAceleracion=false\nEscena={cual}\n"


def fondos():
    original = AJUSTES.read_text()
    con_plasmashell("fondo: color liso", con_fondo(original, "org.kde.color"))
    con_plasmashell("como sale en la máquina virtual (quieto)", original)
    catalogo = json.loads("[" + re.search(r"var todos = \[(.*?)\n\];", Path("/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/ui/fondos.js").read_text(), re.S)[1].rstrip().rstrip(",") + "]")
    for uno in catalogo:
        con_plasmashell(f"fondo {uno['id']} ({uno['tema']})", con_escena(original, uno["id"]), descansa=45)
        pide_foto(f"fondo-{uno['id']}")
    con_plasmashell("fondo: color liso", con_fondo(original, "org.kde.color"))
    con_plasmashell("como sale en la máquina virtual (quieto)", original)


def encendido():
    """Lo que suma cada cosa mientras está encendida, y quién lo gasta."""
    foto("todo apagado", a_fondo=False)
    for nombre, prende, apaga in (("ambiente", ("ambiente", "on"), ("ambiente", "off")), ("musica", ("musica", "on"), ("musica", "off")), ("estudio", ("estudio", "on"), ("estudio", "off"))):
        en_sesion("andromeda", *prende)
        time.sleep(30)
        foto(f"{nombre} encendido", a_fondo=False)
        en_sesion("andromeda", *apaga)
        time.sleep(100)
        foto(f"{nombre} apagado", a_fondo=False)


PASOS = {"fondos": fondos, "encendido": encendido, "beelink": beelink, "quejas": quejas, "plasma": experimento_plasma, "servicios": servicios, "abrir": abrir, "temas": temas, "prototipos": prototipos, "kvantum": kvantum}


def principal():
    que = caso()
    di("caso", **que)
    if not sesion():
        di("sin-escritorio", diario=corre("journalctl", "-b", "-n", "60", "--no-pager", "-o", "cat").stdout[-3000:])
        pide_foto("sin-escritorio")
        di("fin")
        corre("systemctl", "poweroff")
        return
    for paso in que["durante"]:
        try:
            if paso == "asentar":
                asentar()
            elif paso.startswith("mide@"):
                hasta(int(paso[5:]))
                foto(paso)
                pide_foto(f"{que['nombre']}-{paso[5:]}")
            elif paso in PASOS:
                PASOS[paso]()
        except Exception as e:  # noqa: BLE001 — un tropiezo no tira la medición
            di("tropiezo", paso=paso, dice=repr(e))
    di("fin")
    time.sleep(2)
    corre("sync")
    corre("systemctl", "poweroff")


if __name__ == "__main__":
    if sys.argv[1:] == ["antes"]:
        antes()
    else:
        principal()
