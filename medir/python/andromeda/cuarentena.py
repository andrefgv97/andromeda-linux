"""Cuarentena: abre un programa dudoso en una máquina desechable y cuenta lo que hizo.

La máquina es virtual y no tiene disco ni tarjeta de red: usa el sistema del equipo en
solo lectura y todo lo demás vive en memoria. No hay por dónde salir; lo único que la une
con el equipo es un puerto serie por el que llegan los renglones del reporte, y lo que
llega por ahí se trata como lo que es: palabra de alguien en quien no se confía.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import base64
import gzip
import hashlib
import json
import lzma
import os
import platform
import re
import secrets
import shlex
import shutil
import signal
import socket
import struct
import subprocess
import threading
import time
import zipfile
import zlib
from pathlib import Path

from . import comun, paquetes
from . import cuarentena_reglas as reglas
from .comun import cuantos, t, tamano

PUERTO = "org.andromedalinux.cuarentena"
DENTRO = os.environ.get("ANDROMEDA_CUARENTENA_DENTRO", "/usr/libexec/andromeda-cuarentena-dentro")
ANCHO, ALTO = 1024, 640
TOPE_LINEA, TOPE_TOTAL, TOPE_FOTOS = 12 << 20, 1 << 30, 40
PAQUETES = (".zip", ".tar", ".tar.gz", ".tgz", ".tar.xz", ".txz", ".tar.bz2", ".tbz2", ".tar.zst", ".tzst")
PROCESADORES = {3: "x86", 62: "x86_64", 183: "aarch64", 40: "arm"}
WINE = "org.winehq.Wine"
# Cuánta memoria pide cada cosa, en veces lo que pesa: hay que guardarla, desempacarla y abrirla.
CRECE = {"rpm": 7, "deb": 7, "flatpak": 5, "windows": 4, "msi": 6, "paquete": 5}
# Y cuántos segundos más se le esperan mientras se prepara, antes de abrirse.
PACIENCIA = {"rpm": 130, "deb": 130, "flatpak": 150, "windows": 170, "msi": 230, "paquete": 60}


class Fallo(Exception):
    """Algo que se le cuenta a la persona tal cual. «falta» es lo que se puede instalar para que sí se pueda."""

    def __init__(self, es, en, falta=""):
        super().__init__(t(es, en))
        self.falta = falta


# ── Dónde se guarda ──────────────────────────────────────────────────────────
def carpeta(nombre=""):
    """Los reportes. Del programa solo queda su huella, nunca una copia."""
    return comun.carpeta_datos() / "cuarentena" / nombre if nombre else comun.carpeta_datos() / "cuarentena"


def sesion(nombre=""):
    return comun.carpeta_sesion() / "cuarentena" / nombre if nombre else comun.carpeta_sesion() / "cuarentena"


def _existe(nombre):
    if not re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{4}", nombre):
        raise Fallo("Ese reporte no existe.", "That report does not exist.")
    return nombre


def informes():
    """Los reportes guardados, del más nuevo al más viejo (sin los eventos)."""
    lista = []
    for ruta in sorted(carpeta().glob("*/informe.json"), reverse=True):
        dato = comun.leer_json(ruta)
        if isinstance(dato, dict) and dato.get("id") == ruta.parent.name:
            lista.append(dato)
    return lista


def informe(nombre):
    dato = comun.leer_json(carpeta(_existe(nombre)) / "informe.json")
    if not dato:
        raise Fallo("Ese reporte no existe.", "That report does not exist.")
    return dato


def barrer():
    """Quita lo que haya dejado una prueba interrumpida de golpe, con la copia del programa adentro."""
    for vieja in sesion().glob("*"):
        pid = (comun.leer_json(vieja / "estado.json") or {}).get("pid")
        if not pid or not os.path.isdir(f"/proc/{pid}"):
            shutil.rmtree(vieja, ignore_errors=True)


def borrar(nombre):
    shutil.rmtree(carpeta(_existe(nombre)), ignore_errors=True)


# ── Qué es lo que nos dieron ─────────────────────────────────────────────────
def _sirve_aqui(procesador):
    return procesador in ("", platform.machine()) or procesador == "x86" and platform.machine() == "x86_64"


def _de_otro(procesador):
    return t(f"Es para otro procesador ({procesador}).", f"It is for another processor ({procesador}).")


def _de_flatpak():
    """Las carpetas donde Flatpak guarda lo instalado: la del sistema y la de la persona."""
    return [r for r in (Path(os.environ.get("FLATPAK_SYSTEM_DIR", "/var/lib/flatpak")), Path(os.environ.get("FLATPAK_USER_DIR", Path.home() / ".local/share/flatpak"))) if r.is_dir()]


def _con_motor(motor):
    """La carpeta de Flatpak que tiene ese motor («org.gnome.Platform/x86_64/49»), o None."""
    if not re.fullmatch(r"[\w.-]+/[\w-]+/[\w.+-]+", motor):
        return None
    return next((r / "runtime" for r in _de_flatpak() if (r / "runtime" / motor / "active" / "files").is_dir()), None)


def wine():
    """El Wine de Flathub, si está instalado: {"app", "motores", "motor", "rama"}. Con él se prueban los programas de Windows."""
    if platform.machine() != "x86_64":
        return None
    hallados = []
    for rama in (x for r in _de_flatpak() for x in (r / "app" / WINE / "x86_64").glob("*")):
        archivos = rama / "active" / "files"
        try:
            dice = (rama / "active" / "metadata").read_text(encoding="utf-8")
            motor = re.search(r"^runtime=(\S+)$", dice, re.M)[1]
        except (OSError, TypeError):
            continue
        # Los de 2025 y antes abren los programas de 32 bits con unas bibliotecas aparte, que aquí no van.
        motores = _con_motor(motor) if "Compat.i386" not in dice and (archivos / "lib/wine/i386-windows").is_dir() else None
        if motores:
            hallados.append((motor.rpartition("/")[2], rama.name, {"app": str(archivos), "motores": str(motores), "motor": motor, "rama": rama.name}))
    return max(hallados, key=lambda x: x[:2])[2] if hallados else None


def _examinar_paquete(cabeza, datos, menor):
    """(clase, motivo, ficha, falta) de un instalador, o None si no es ninguno."""
    ficha = {}
    try:
        if cabeza[:4] == paquetes.RPM:
            ficha = paquetes.leer_rpm(datos)
            if ficha["fuente"]:
                return "ajeno", t("Es un paquete de código fuente: no trae un programa que probar.", "It is a source package: it has no program to test."), ficha, ""
            return ("rpm", "", ficha, "") if _sirve_aqui(ficha["procesador"]) else ("ajeno", _de_otro(ficha["procesador"]), ficha, "")
        if cabeza.startswith(paquetes.DEB):
            return "deb", "", {"tipo": "deb"}, ""                # su ficha va comprimida: se lee adentro
        if cabeza[:7] == b"flatpak":
            ficha = paquetes.leer_flatpak(datos)
            if not _sirve_aqui(ficha["procesador"]):
                return "ajeno", _de_otro(ficha["procesador"]), ficha, ""
            if ficha["es_programa"] and not _con_motor(ficha["motor"]):
                nombre, _, rama = (ficha["motor"].split("/") + ["", "", ""])[:3]
                return "ajeno", t(f"Para abrirlo hace falta {nombre} {rama}, que no tienes. Instálalo con: flatpak install flathub {nombre}//{rama}",
                                  f"It needs {nombre} {rama}, which you do not have. Install it with: flatpak install flathub {nombre}//{rama}"), ficha, ""
            return "flatpak", "", ficha, ""
        if menor.endswith(".flatpakref"):
            de = paquetes.leer_flatpakref(datos[:1 << 20].decode("utf-8", "replace"))
            return "ajeno", t(f"No trae el programa: solo dice de dónde bajarlo ({de['de']}).", f"It does not carry the program: it only says where to download it ({de['de']})."), {}, ""
        es_msi = cabeza[:8] == paquetes.OLE and (menor.endswith(".msi") or paquetes.es_msi(datos))
        if cabeza[:2] == b"MZ" or es_msi:
            ficha = {"tipo": "msi", "nombre": "", "version": "", "procesador": "", "resumen": "", "de": ""} if es_msi else paquetes.leer_pe(datos)
            if ficha["tipo"] == "dos":
                return "ajeno", t("Es un programa de MS-DOS. La cuarentena no los prueba.", "It is an MS-DOS program. Quarantine does not test those."), ficha, ""
            if not es_msi and not ficha["es_programa"]:
                return "ajeno", t("Es una pieza de un programa de Windows, no un programa.", "It is a piece of a Windows program, not a program."), ficha, ""
            if platform.machine() != "x86_64" or not _sirve_aqui(ficha["procesador"]):
                return "ajeno", t("Es un programa de Windows para otro procesador.", "It is a Windows program for another processor."), ficha, ""
            if not wine():
                return "ajeno", t("Es un programa de Windows. Para probarlo hace falta Wine, que es gratis: andromeda cuarentena wine",
                                  "It is a Windows program. Testing it takes Wine, which is free: andromeda quarantine wine"), ficha, "wine"
            return "msi" if es_msi else "windows", "", ficha, ""
    except (paquetes.Ilegible, UnicodeError, IndexError, struct.error):
        return "ajeno", t("Ese instalador viene dañado o cortado.", "That installer is damaged or incomplete."), ficha, ""
    return None


def _trae_windows(ruta):
    """¿Ese .zip trae un programa de Windows? Solo se leen los nombres."""
    try:
        with zipfile.ZipFile(ruta) as z:
            return any(n.lower().endswith((".exe", ".msi")) for n in z.namelist()[:5000])
    except (zipfile.BadZipFile, OSError, ValueError, NotImplementedError):
        return False


def examinar(ruta):
    """{"clase", "archivo", "sha256", "tamano", "ficha", …} sin ejecutar ni abrir nada, solo leyéndolo."""
    ruta = Path(ruta)
    if not ruta.is_file():
        raise Fallo(f"No encuentro «{ruta}».", f"I cannot find “{ruta}”.")
    resumen, texto, octetos = hashlib.sha256(), b"", ruta.stat().st_size
    if not octetos:
        raise Fallo("Ese archivo está vacío.", "That file is empty.")
    if octetos > 3 << 30:
        raise Fallo("Es muy grande para la cuarentena (tope: 3 GB).", "It is too big for quarantine (limit: 3 GB).")
    with open(ruta, "rb") as f:
        cabeza = f.read(64)
        f.seek(0)
        while trozo := f.read(1 << 20):
            resumen.update(trozo)
            if len(texto) < 24 << 20:
                texto += trozo
    nombre = re.sub(r"[^\w.()+ -]", "_", ruta.name)[:120].strip() or "programa"
    menor, clase, otro, ficha, falta, con_wine = nombre.lower(), "", "", {}, "", None
    instalador = _examinar_paquete(cabeza, texto, menor)
    if cabeza[:4] == b"\x7fELF":
        clase = "appimage" if cabeza[8:10] == b"AI" else "elf"
        procesador = PROCESADORES.get(int.from_bytes(cabeza[18:20], "little"), "?")
        if not _sirve_aqui(procesador):
            clase, otro = "ajeno", _de_otro(procesador)
    elif cabeza[:2] == b"#!":
        clase = "guion"
    elif instalador:
        clase, otro, ficha, falta = instalador
        con_wine = wine() if clase in ("windows", "msi") else None
    elif menor.endswith(PAQUETES):
        clase, con_wine = "paquete", wine() if _trae_windows(ruta) else None
    elif menor.endswith((".rpm", ".deb", ".flatpak", ".exe", ".msi")):
        clase, otro = "ajeno", t("Dice ser un instalador, pero adentro es otra cosa.", "It says it is an installer, but inside it is something else.")
    elif menor.endswith((".dmg", ".pkg", ".apk")):
        clase, otro = "ajeno", t("Es para otro sistema (macOS o Android).", "It is for another system (macOS or Android).")
    else:
        clase = {".sh": "bash", ".run": "bash", ".py": "python", ".jar": "java", ".desktop": "acceso"}.get(ruta.suffix.lower(), "")
        if not clase:
            clase, otro = "ajeno", t("No parece un programa.", "It does not look like a program.")
        elif clase == "java" and not shutil.which("java", path="/usr/bin"):    # adentro solo se ve /usr
            clase, otro = "ajeno", t("Es un programa de Java, y el sistema no trae Java para abrirlo.", "It is a Java program, and the system has no Java to open it.")
    llano = texto.decode("latin-1") if b"\0" in texto[:4096] else texto.decode("utf-8", "replace")
    es_texto = clase in ("guion", "bash", "python", "acceso")
    return {"clase": clase, "archivo": nombre, "sha256": resumen.hexdigest(), "tamano": octetos, "motivo": otro, "ficha": ficha, "falta": falta, "wine": con_wine,
            "texto_para_ia": bool(reglas.PARA_LA_IA.search(llano)), "baja_y_ejecuta": es_texto and bool(reglas.BAJA_Y_EJECUTA.search(llano))}


# ── La máquina ───────────────────────────────────────────────────────────────
def _arreglo():
    """Lo que cambia de un procesador a otro."""
    if platform.machine() == "aarch64":
        return {"qemu": "qemu-system-aarch64", "maquina": "virt,gic-version=max", "consola": "ttyAMA0", "extra": []}
    return {"qemu": "qemu-system-x86_64", "maquina": "q35,sata=off,usb=off,smbus=off,vmport=off,hpet=off", "consola": "ttyS0", "extra": []}


def _nucleo():
    """La carpeta de módulos del núcleo que se va a arrancar: el que está corriendo, si está completo."""
    raiz = Path("/usr/lib/modules")
    for candidata in [raiz / os.uname().release, *sorted(raiz.glob("*"), reverse=True)]:
        if (candidata / "vmlinuz").is_file():
            return candidata
    raise Fallo("No encuentro el núcleo del sistema para arrancar la máquina.", "I cannot find the system kernel to start the machine.")


def faltantes():
    """Qué programas faltan para poder usarla; vacío si está todo."""
    necesarios = [_arreglo()["qemu"], "bwrap", "nft", "ip", "auditctl", "dbus-daemon"]
    ruta = os.environ.get("PATH", "") + ":/usr/sbin"
    return [p for p in necesarios if not shutil.which(p, path=ruta)]


def acelerada():
    """¿Este equipo puede dar una máquina a toda velocidad (KVM)?"""
    return os.access("/dev/kvm", os.R_OK | os.W_OK) and os.environ.get("ANDROMEDA_CUARENTENA_KVM", "si") != "no"


def _cpio(entradas):
    """Un archivo cpio («newc») con [(ruta, modo, contenido)]: el disco de arranque, hecho en memoria."""
    salida = bytearray()

    def poner(nombre, modo, datos, numero):
        crudo = nombre.encode() + b"\0"
        campos = (numero, modo, 0, 0, 1, 0, len(datos), 0, 0, 0, 0, len(crudo), 0)
        salida.extend(b"070701" + b"".join(b"%08X" % c for c in campos) + crudo)
        salida.extend(b"\0" * (-len(salida) % 4))
        salida.extend(datos)
        salida.extend(b"\0" * (-len(salida) % 4))
    for numero, (nombre, modo, datos) in enumerate(entradas, 1):
        poner(nombre, modo, datos, numero)
    poner("TRAILER!!!", 0, b"", 0)
    return bytes(salida)


def _bibliotecas(programa):
    """Las bibliotecas que necesita un programa del sistema, con sus rutas."""
    salida = subprocess.run(["ldd", programa], capture_output=True, text=True, check=False).stdout
    return re.findall(r"(?:=> )?(/\S+) \(0x", salida)


ARRANQUE = """#!/usr/bin/bash
mount -t proc proc /proc; mount -t sysfs sys /sys; mount -t devtmpfs dev /dev
for m in /m/*.ko; do insmod "$m"; done
mount -t tmpfs -o size=70%,mode=755 raiz /r
mkdir -p /r/usr /r/caso /r/proc /r/sys /r/dev /r/run /r/tmp /r/var /r/etc /r/home
de=trans=virtio,version=9p2000.L,msize=512000,cache=loose,ro
mount -t 9p -o $de sistema /r/usr && mount -t 9p -o $de caso /r/caso || { echo 'no hay sistema compartido'; sleep 1; echo o > /proc/sysrq-trigger; }
for e in bin sbin lib lib64; do ln -s usr/$e /r/$e; done
mount --move /proc /r/proc; mount --move /sys /r/sys; mount --move /dev /r/dev
exec switch_root /r /usr/bin/python3 -B /caso/dentro.py
"""


def _modulos(nucleo, nombres):
    """[(ruta, contenido)] de unos módulos y de los que necesitan, en el orden en que se cargan."""
    de_quien = {}
    for linea in (nucleo / "modules.dep").read_text().splitlines():
        archivo, _, necesita = linea.partition(":")
        de_quien[archivo] = necesita.split()
    orden = []
    for nombre in nombres:                       # si alguno viene dentro del núcleo, no está en la lista y no hace falta
        for archivo in (a for a in de_quien if os.path.basename(a).split(".")[0].replace("-", "_") == nombre):
            orden += [d for d in [*reversed(de_quien[archivo]), archivo] if d not in orden]
    salida = []
    for archivo in orden:
        datos = (nucleo / archivo).read_bytes()
        if archivo.endswith(".xz"):
            datos = lzma.decompress(datos)
        elif archivo.endswith(".gz"):
            datos = gzip.decompress(datos)
        elif archivo.endswith(".zst"):
            from compression import zstd
            datos = zstd.decompress(datos)
        salida.append((os.path.basename(archivo).split(".")[0], datos))
    return salida


def _disco_de_arranque(nucleo):
    """Lo mínimo para montar el sistema del equipo en solo lectura y pasarle el mando."""
    entradas = [(d, 0o040755, b"") for d in ("m", "r", "proc", "sys", "dev", "run", "usr", "usr/bin", "usr/lib64")]
    entradas += [(e, 0o120777, d) for e, d in (("bin", b"usr/bin"), ("sbin", b"usr/bin"), ("lib64", b"usr/lib64"), ("lib", b"usr/lib64"))]
    puestas = set()
    for programa in ("bash", "mount", "insmod", "mkdir", "ln", "switch_root", "sleep"):
        ruta = shutil.which(programa, path="/usr/bin:/usr/sbin")
        entradas.append((f"usr/bin/{programa}", 0o100755, Path(ruta).read_bytes()))
        for biblioteca in _bibliotecas(ruta):
            nombre = os.path.basename(biblioteca)
            if nombre not in puestas:
                puestas.add(nombre)
                entradas.append((f"usr/lib64/{nombre}", 0o100755, Path(biblioteca).read_bytes()))
    entradas += [(f"m/{n:02d}-{nombre}.ko", 0o100644, datos) for n, (nombre, datos) in enumerate(_modulos(nucleo, ("9pnet_virtio", "9p", "fuse")))]
    return _cpio([*entradas, ("init", 0o100755, ARRANQUE.encode())])


# Lo de /etc que un programa normal espera encontrar. Nada que diga quién eres.
DE_ETC = ("ld.so.cache", "ld.so.conf", "ld.so.conf.d", "fonts", "alternatives", "localtime", "mime.types", "pki/ca-trust", "pki/tls", "ssl", "crypto-policies",
          "protocols", "services", "xdg/kdeglobals", "xdg/kcm-about-distrorc", "xdg/menus", "gtk-3.0", "gtk-4.0", "java", "glvnd", "os-release", "fuse.conf", "shells")


def _copiar_etc(destino):
    for nombre in DE_ETC:
        origen, aqui = Path("/etc") / nombre, destino / nombre
        aqui.parent.mkdir(parents=True, exist_ok=True)
        try:
            if nombre == "localtime":
                shutil.copyfile(origen, aqui)
            elif origen.is_dir() and not origen.is_symlink():
                shutil.copytree(origen, aqui, symlinks=True, ignore_dangling_symlinks=True, copy_function=_copia_tranquila, dirs_exist_ok=True)
            elif os.path.lexists(origen):
                shutil.copy2(origen, aqui, follow_symlinks=False)
        except (OSError, shutil.Error):
            continue
    for base, carpetas, archivos in os.walk(destino):            # para poder borrarlo al terminar
        for n in carpetas:
            if not os.path.islink(os.path.join(base, n)):
                os.chmod(os.path.join(base, n), 0o755)
        del archivos


def _copia_tranquila(origen, destino, **opciones):
    try:
        return shutil.copy2(origen, destino, **opciones)
    except OSError:
        return destino


class Cuarentena:
    """Una prueba completa: prepara, arranca, escucha, juzga y deja el reporte."""

    def __init__(self, archivo, argumentos=(), segundos=45, contar=None, nombre="", solo=False):
        self.origen, self.argumentos = Path(archivo), [str(a) for a in argumentos]
        self.solo = solo                         # nadie va a dar clic: los instaladores de Windows van sin preguntar
        self.segundos = max(5, min(600, int(segundos)))
        self.contar = contar or (lambda clase, dato: None)
        self.id = _existe(nombre) if nombre else time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2)
        self.dir = sesion(self.id)
        self.kvm = acelerada()
        self.lento = 1 if self.kvm else 4
        self.eventos, self.fotos, self.fallas, self.linea = [], [], [], []
        self.trampas, self.casa, self.final, self.dijo = [], "/home/ana", None, ""
        self.paso, self.van, self.vivos, self.pantalla, self.perdidos = "preparando", 0.0, 0, False, 0
        self.consola, self.procesos, self.conexion = bytearray(), [], None
        self.candado, self.cancelada, self.adios = threading.Lock(), threading.Event(), threading.Event()
        self.programa_dentro, self.ficha, self.instalado = "", {}, {}
        self.ultima_senal = 0.0

    # ── Preparar ─────────────────────────────────────────────────────────────
    def preparar(self):
        for sub in ("", "caso", "caso/etc", "s", "fotos"):
            (self.dir / sub).mkdir(parents=True, mode=0o700, exist_ok=True)
        self.nucleo = _nucleo()
        caso = self.dir / "caso"
        subprocess.run(["cp", "--reflink=auto", "--", str(self.origen), str(caso / "programa")], check=True)
        shutil.copyfile(DENTRO, caso / "dentro.py")
        _copiar_etc(caso / "etc")
        idioma = os.environ.get("LC_ALL") or os.environ.get("LANG") or "C.UTF-8"
        con_wine = self.datos.get("wine")
        self.compartidos = [("wine", con_wine["app"]), ("flatpak", con_wine["motores"])] if con_wine else []
        if self.datos["clase"] == "flatpak":
            motores = _con_motor(self.datos["ficha"]["motor"]) or next((r / "runtime" for r in _de_flatpak() if (r / "runtime").is_dir()), None)
            self.compartidos = [("flatpak", str(motores))] if motores else []
        comun.escribir_json(caso / "caso.json", {"archivo": self.datos["archivo"], "clase": self.datos["clase"], "argumentos": self.argumentos, "segundos": self.segundos,
                                                 "lento": self.lento, "ancho": ANCHO, "alto": ALTO, "idioma": idioma, "solo": self.solo,
                                                 "wine": {"motor": con_wine["motor"], "rama": con_wine["rama"]} if con_wine else None})
        (self.dir / "s" / "arranque.img").write_bytes(_disco_de_arranque(self.nucleo))

    def _jaula(self, *extra):
        """bubblewrap para la máquina: si algo lograra salirse de ella, caería en un lugar sin red, sin tu casa y sin tus procesos."""
        orden = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv", "--setenv", "PATH", "/usr/bin", "--ro-bind", "/usr", "/usr"]
        for raiz in ("bin", "sbin", "lib", "lib64"):
            if os.path.islink(f"/{raiz}"):
                orden += ["--symlink", os.readlink(f"/{raiz}"), f"/{raiz}"]
        return [*orden, "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--bind", str(self.dir / "s"), "/s", *extra, "--"]

    def _ambito(self, orden, memoria):
        """Un ámbito de systemd con topes de memoria y de procesos, si hay sesión."""
        if subprocess.run(["systemctl", "--user", "show-environment"], capture_output=True, check=False).returncode:
            return orden
        return ["systemd-run", "--user", "--scope", "--quiet", "--collect", "--slice=andromeda-cuarentena.slice",
                f"--property=MemoryMax={memoria}", "--property=CPUWeight=60", "--property=TasksMax=200", "--", *orden]

    def _memoria(self):
        """Cuánta memoria darle (MB): todo lo de adentro vive ahí. Nunca más de la mitad larga de la que tiene el equipo."""
        pide = 2048 + CRECE.get(self.datos["clase"], 2) * (self.datos["tamano"] >> 20) + (768 if self.datos.get("wine") else 0)
        hay = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") >> 20
        return max(2048, min(pide, int(hay * 0.6))) // 64 * 64

    def encender(self):
        s, arreglo = self.dir / "s", _arreglo()
        escucha = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        escucha.bind(str(s / "canal"))
        escucha.listen(1)
        memoria = self._memoria()
        nucleos = max(2, min(4, (os.cpu_count() or 2) // 2))
        compartir, enlaces = [], []
        for etiqueta, ruta in self.compartidos:  # todo de solo lectura, y nada que diga quién eres
            enlaces += ["--ro-bind", ruta, f"/compartido/{etiqueta}"]
        for etiqueta, ruta in (("sistema", "/usr"), ("caso", "/caso"), *((e, f"/compartido/{e}") for e, _ in self.compartidos)):
            compartir += ["-fsdev", f"local,id={etiqueta},path={ruta},security_model=none,readonly=on", "-device", f"virtio-9p-pci,fsdev={etiqueta},mount_tag={etiqueta}"]
        orden = [*self._jaula("--ro-bind", str(self.nucleo / "vmlinuz"), "/nucleo", "--ro-bind", str(self.dir / "caso"), "/caso", *enlaces, *(["--dev-bind", "/dev/kvm", "/dev/kvm"] if self.kvm else [])), arreglo["qemu"],
                 "-nodefaults", "-no-user-config", "-display", "none", "-monitor", "none", "-no-reboot", "-name", "cuarentena",
                 "-M", f"{arreglo['maquina']},accel={'kvm' if self.kvm else 'tcg'}", "-cpu", "host" if self.kvm else "max", "-m", f"{memoria}M", "-smp", str(nucleos),
                 "-kernel", "/nucleo", "-initrd", "/s/arranque.img", "-append", f"console={arreglo['consola']} quiet panic=-1 audit=1 selinux=0 enforcing=0 init_on_alloc=0",
                 *compartir,
                 "-device", "virtio-serial-pci", "-chardev", "socket,id=canal,path=/s/canal", "-device", f"virtserialport,chardev=canal,name={PUERTO}",
                 "-device", "virtio-rng-pci", "-serial", "stdio", "-sandbox", "on,obsolete=deny,elevateprivileges=deny,spawn=deny,resourcecontrol=deny", *arreglo["extra"]]
        maquina = subprocess.Popen(self._ambito(orden, f"{memoria + 1024}M"), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.procesos.append(maquina)
        threading.Thread(target=self._oir_consola, args=(maquina,), daemon=True).start()
        escucha.settimeout(20)
        try:
            self.conexion, _ = escucha.accept()
        except TimeoutError:
            raise Fallo(f"La máquina no arrancó: {self._ultimo_de_consola()}", f"The machine did not start: {self._ultimo_de_consola()}") from None
        finally:
            escucha.close()

    def _oir_consola(self, maquina):
        ver = os.environ.get("ANDROMEDA_CUARENTENA_CONSOLA")       # para depurar: un archivo donde verla en vivo
        while trozo := os.read(maquina.stdout.fileno(), 4096):
            self.consola += trozo
            del self.consola[:-65536]
            if ver:
                with open(ver, "ab") as f:
                    f.write(trozo)

    def _ultimo_de_consola(self):
        lineas = [x for x in self.consola.decode("utf-8", "replace").splitlines() if x.strip()]
        return re.sub(r"[^\x20-\x7e\xa0-￿]", "", lineas[-1])[:200] if lineas else "?"

    # ── Escuchar ─────────────────────────────────────────────────────────────
    def escuchar(self):
        """Lee el puerto hasta que la máquina se despida, se cierre o se acabe la paciencia."""
        instaladores = self.segundos if self.datos.get("wine") else 0             # después del instalador se abre lo que instaló
        limite = time.monotonic() + (self.segundos + instaladores + PACIENCIA.get(self.datos["clase"], 0)) * self.lento + (60 if self.kvm else 420)
        resto, total = b"", 0
        self.conexion.settimeout(1)
        self.ultima_senal = time.monotonic()
        while time.monotonic() < limite and not self.cancelada.is_set():
            try:
                trozo = self.conexion.recv(1 << 18)
            except TimeoutError:
                if self.procesos[-1].poll() is not None:
                    break
                continue
            except OSError:
                break
            if not trozo:
                break
            total += len(trozo)
            *lineas, resto = (resto + trozo).split(b"\n")
            if len(resto) > TOPE_LINEA or total > TOPE_TOTAL:
                self.fallas.append({"donde": "puerto", "mensaje": "demasiado"})
                break
            for linea in lineas:
                try:
                    mensaje = json.loads(linea)
                    if isinstance(mensaje, dict):
                        self._recibir(mensaje)
                except (ValueError, KeyError, TypeError, zlib.error) as e:
                    if len(self.fallas) < 50:
                        self.fallas.append({"donde": "mensaje", "mensaje": str(e)[:200]})
            if self.adios.is_set():
                break

    def _recibir(self, m):
        tipo = m.get("tipo")
        self.ultima_senal = time.monotonic()
        if tipo == "evento" and isinstance(m.get("evento"), dict):
            e = _limpiar_evento(m["evento"])
            if e and len(self.eventos) < 25000:
                self.eventos.append(e)
                frase = frase_de_evento(e, self)
                if frase and (not self.linea or self.linea[-1]["texto"] != frase) and len(self.linea) < 600 and not any(x["texto"] == frase for x in self.linea[-40:]):
                    self.linea.append({"hora": e["hora"], "texto": frase, "que": e["que"]})
                    self.contar("evento", self.linea[-1])
        elif tipo == "foto":
            self._guardar_foto(m)
        elif tipo == "latido":
            self.van, self.vivos = float(m["van"]), int(m["vivos"])
            self.contar("latido", self.van)
        elif tipo == "dice":
            self.dijo = (self.dijo + _sin_controles(str(m["texto"]), saltos=True))[:65536]
        elif tipo == "paso":
            self.paso = str(m["paso"])[:40]
            self.pantalla = bool(m.get("pantalla", self.pantalla))
            self.programa_dentro = str(m.get("programa", self.programa_dentro))[:1000]
            self.contar("paso", self.paso)
        elif tipo == "trampas":
            self.casa = str(m["casa"])[:200]
            self.trampas = [{"ruta": str(x["ruta"])[:500], "clase": str(x["clase"])[:40]} for x in m["trampas"][:100]]
        elif tipo == "paquete" and isinstance(m.get("ficha"), dict):
            self.ficha = _limpiar_ficha(m["ficha"])
        elif tipo == "instalado":
            numero = m.get("codigo")
            self.instalado = {"codigo": numero if isinstance(numero, int) else None, "archivos": int(m.get("archivos") or 0), "ocupa": int(m.get("ocupa") or 0),
                              "cosas": [[_sin_controles(str(x))[:500] for x in cosa[:3]] for cosa in m["cosas"][:200] if isinstance(cosa, list) and len(cosa) == 3]}
        elif tipo == "final":
            self.final = {"trampas": [{"ruta": str(x["ruta"])[:500], "estado": str(x["estado"])[:12], "entropia": float(x.get("entropia") or 0),
                                       **({"ahora": str(x["ahora"])[:500]} if x.get("ahora") else {})} for x in m["final"]["trampas"][:100]],
                          "nuevos": [str(x)[:500] for x in m["final"]["nuevos"][:300]], "codigo": m.get("codigo") if isinstance(m.get("codigo"), int) else None,
                          "windows": [_sin_controles(str(x))[:500] for x in (m.get("windows") or [])[:60]], "instalado": bool(m.get("instalado")), "sin_programa": bool(m.get("sin_programa")),
                          "arranco": bool(m.get("arranco")), "seguia": int(m.get("seguia") or 0), "duro": float(m.get("duro") or 0), "eventos": int(m.get("eventos") or 0)}
        elif tipo == "falla":
            self.fallas.append({"donde": str(m.get("donde"))[:40], "mensaje": _sin_controles(str(m.get("mensaje")))[:600]})
        elif tipo == "perdidos":
            self.perdidos += 1
        elif tipo == "adios":
            self.adios.set()
        self._publicar()

    def _guardar_foto(self, m):
        """Los puntos crudos de la pantalla: aquí se comprueba el tamaño y aquí se hace el PNG."""
        from PIL import Image
        ancho, alto, paso, formato = (int(m[k]) for k in ("ancho", "alto", "paso", "formato"))
        if not (0 < ancho <= 4096 and 0 < alto <= 4096 and ancho * 4 <= paso <= ancho * 4 + 4096):
            raise ValueError("foto")
        crudos = zlib.decompressobj().decompress(base64.b64decode(m["datos"]), paso * alto + 1)
        if len(crudos) != paso * alto:
            raise ValueError("foto")
        imagen = Image.frombytes("RGB", (ancho, alto), crudos, "raw", "RGBX" if formato >= 16 else "BGRX", paso, 1)
        ultima = self.dir / "pantalla.png"
        imagen.save(self.dir / ".pantalla.png", "PNG", compress_level=1)
        os.replace(self.dir / ".pantalla.png", ultima)
        if len(self.fotos) < TOPE_FOTOS:
            nombre = f"{len(self.fotos):02d}.png"
            shutil.copyfile(ultima, self.dir / "fotos" / nombre)
            self.fotos.append({"archivo": nombre, "hora": float(m.get("hora") or 0), "ancho": ancho, "alto": alto,
                               "lleno": sum(x > 14 for x in imagen.resize((64, 40)).convert("L").tobytes()) / 2560})
        self.contar("foto", str(ultima))

    def _publicar(self, fin=None):
        with self.candado:
            comun.escribir_json(self.dir / "estado.json", {
                "id": self.id, "pid": os.getpid(), "archivo": self.datos["archivo"], "paso": self.paso, "van": self.van, "segundos": self.segundos * self.lento, "vivos": self.vivos,
                "pantalla": str(self.dir / "pantalla.png") if self.fotos else "", "ancho": ANCHO, "alto": ALTO, "fotos": len(self.fotos), "kvm": self.kvm,
                "ultimos": self.linea[-12:], "eventos": len(self.eventos), "fin": fin})

    # ── Órdenes desde la ventana ─────────────────────────────────────────────
    def ordenar(self, orden):
        """Un clic, una tecla, un texto o «terminar», hacia adentro."""
        que = orden.get("que")
        if que == "cancelar":
            self.cancelada.set()
            return
        limpia = {"que": que}
        if que == "clic":
            limpia.update(x=max(0, min(ANCHO - 1, float(orden["x"]))), y=max(0, min(ALTO - 1, float(orden["y"]))), boton=2 if orden.get("boton") == 2 else 1)
        elif que == "texto":
            limpia["texto"] = str(orden["texto"])[:200]
        elif que == "tecla":
            limpia["tecla"] = str(orden["tecla"])[:40]
        elif que != "terminar":
            return
        if self.conexion:
            self.conexion.sendall((json.dumps(limpia) + "\n").encode())

    def _puerta(self):
        escucha = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        escucha.bind(str(self.dir / "ordenes"))
        os.chmod(self.dir / "ordenes", 0o600)
        escucha.listen(4)

        def atender():
            while True:
                try:
                    conexion, _ = escucha.accept()
                    with conexion:
                        conexion.settimeout(3)
                        self.ordenar(json.loads(conexion.makefile().readline(8192)))
                except (OSError, ValueError, KeyError, TypeError):
                    if escucha.fileno() < 0:
                        return
        threading.Thread(target=atender, daemon=True).start()
        return escucha

    # ── Todo junto ───────────────────────────────────────────────────────────
    def correr(self):
        """Hace la prueba y devuelve el reporte, ya guardado."""
        self.datos = examinar(self.origen)
        self.cuando = time.time()
        if self.datos["clase"] == "ajeno":
            raise Fallo(self.datos["motivo"], self.datos["motivo"], self.datos.get("falta", ""))
        faltan = faltantes()
        if faltan:
            raise Fallo(f"A este sistema le falta: {', '.join(faltan)}.", f"This system is missing: {', '.join(faltan)}.")
        puerta, sigue = None, False
        try:
            barrer()
            self.dir.mkdir(parents=True, mode=0o700)
            puerta = self._puerta()
            self._publicar()
            self.contar("paso", "preparando")
            self.preparar()
            self.encender()
            self.escuchar()
            if self.cancelada.is_set():
                raise Fallo("La cuarentena se detuvo.", "Quarantine was stopped.")
            if not self.trampas:
                raise Fallo(f"La máquina no llegó a arrancar: {self._ultimo_de_consola()}", f"The machine did not get to start: {self._ultimo_de_consola()}")
            resultado = self._informe()
            sigue = True
            return resultado
        finally:
            if puerta:
                puerta.close()
            self.apagar()
            if sigue:
                self._publicar(fin=self.id)
            self._limpiar(todo=not sigue)

    def apagar(self):
        if self.conexion:
            self.conexion.close()
        for proceso in reversed(self.procesos):
            if proceso.poll() is None:
                proceso.send_signal(signal.SIGTERM)
                try:
                    proceso.wait(3)
                except subprocess.TimeoutExpired:
                    proceso.kill()
                    proceso.wait()

    def _limpiar(self, todo):
        """La copia del programa y lo demás se borran; solo queda el último estado, para la ventana."""
        for sub in ("caso", "s", "fotos"):
            shutil.rmtree(self.dir / sub, ignore_errors=True)
        for archivo in ("ordenes", "pantalla.png"):
            (self.dir / archivo).unlink(missing_ok=True)
        if todo:
            shutil.rmtree(self.dir, ignore_errors=True)

    def _informe(self):
        final = self.final or {}
        programa = self.programa_dentro or f"{self.casa}/?/{self.datos['archivo']}"
        texto_para_ia = self.datos["texto_para_ia"] or bool(reglas.PARA_LA_IA.search(self.dijo))
        ficha = {**(self.datos.get("ficha") or {}), **self.ficha}
        abrio = bool(final.get("arranco")) and not self._no_abrio(final)
        ultimo = next((x.strip() for x in reversed(self.dijo.splitlines()) if x.strip()), "")[:300]
        fallas = {f["donde"]: f["mensaje"] for f in self.fallas}
        juicio = reglas.juzgar({"programa": programa, "casa": self.casa, "trampas": self.trampas, "eventos": self.eventos, "final": final, "ficha": ficha, "instalado": self.instalado,
                                "arranco": abrio or bool(final.get("sin_programa")), "sin_programa": bool(final.get("sin_programa")), "no_abrio": "" if abrio else ultimo,
                                "se_instalo": bool(final.get("instalado")), "otro_procesador": fallas.get("procesador", ""), "windows": final.get("windows") or [],
                                "texto_para_ia": texto_para_ia, "baja_y_ejecuta": self.datos["baja_y_ejecuta"] or any(reglas.BAJA_Y_EJECUTA.search(g["texto"]) for g in ficha.get("guiones", []))})
        if not self.final:                       # la máquina se calló antes de despedirse
            juicio["hallazgos"].insert(0, {"regla": "silencio", "nivel": reglas.SOSPECHOSO, "pruebas": [],
                                           "texto": t("La máquina dejó de contestar antes de terminar. Puede ser una falla, o que el programa la tiró.",
                                                      "The machine stopped answering before the end. It may be a fault, or the program brought it down.")})
            if juicio["veredicto"] in (reglas.NADA_RARO, reglas.SIN_PROBAR):
                juicio["veredicto"] = reglas.SOSPECHOSO
        destino = carpeta(self.id)
        (destino / "fotos").mkdir(parents=True, mode=0o700, exist_ok=True)
        interesantes = [f for f in self.fotos if f["lleno"] > 0.004] or self.fotos[-1:]           # sin las que solo traen el fondo negro
        elegidas = interesantes if len(interesantes) <= 6 else [interesantes[round(i * (len(interesantes) - 1) / 5)] for i in range(6)]
        for f in elegidas:
            shutil.copyfile(self.dir / "fotos" / f["archivo"], destino / "fotos" / f["archivo"])
        resultado = {"id": self.id, "cuando": self.cuando, "archivo": self.datos["archivo"], "clase": self.datos["clase"], "sha256": self.datos["sha256"], "tamano": self.datos["tamano"],
                     "segundos": self.segundos, "duro": final.get("duro", self.van), "codigo": final.get("codigo"), "seguia": bool(final.get("seguia")), "kvm": self.kvm, "pantalla": self.pantalla,
                     **juicio, "frase": reglas.frase_de(juicio["veredicto"]), "consejo": reglas.consejo_de(juicio["veredicto"]), "linea": self.linea,
                     "paquete": ficha, "instalado": self.instalado, "si_lo_usas": si_lo_usas(self.datos["clase"], self.origen, juicio["veredicto"]),
                     "fotos": [{"archivo": str(destino / "fotos" / f["archivo"]), "hora": f["hora"]} for f in elegidas],
                     "dijo": self.dijo[:8000], "nuevos": [_corta(x, self.casa) for x in final.get("nuevos", [])][:100], "fallas": self.fallas[:20], "perdidos": self.perdidos}
        comun.escribir_json(destino / "informe.json", resultado)
        return resultado

    @staticmethod
    def _no_abrio(final):
        """Terminó al instante y con error: no llegó a hacer nada."""
        return final.get("codigo") in (126, 127) and final.get("duro", 99) < 8


# ── De eventos a frases ──────────────────────────────────────────────────────
def _sin_controles(texto, saltos=False):
    """Fuera los códigos de terminal: lo que diga un programa dudoso no debe mover tu pantalla."""
    texto = re.sub(r"\x1b(\[[0-9;?]*[A-Za-z]|\][^\x07]*\x07|.)", "", texto)
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f​-‏‪-‮⁦-⁩]" if saltos else r"[\x00-\x1f\x7f-\x9f​-‏‪-‮⁦-⁩]", "", texto)


def _limpiar_ficha(ficha):
    """La ficha que un paquete da de sí mismo: solo lo conocido, y sin signos raros."""
    limpia = {c: _sin_controles(str(ficha.get(c) or ""))[:300] for c in ("tipo", "nombre", "version", "procesador", "resumen", "de", "instalador")}
    limpia["ocupa"] = int(ficha.get("ocupa") or 0)
    limpia["guiones"] = [{"cuando": _sin_controles(str(g.get("cuando")))[:40], "con": _sin_controles(str(g.get("con")))[:80], "renglones": int(g.get("renglones") or 0),
                          "texto": _sin_controles(str(g.get("texto") or ""), saltos=True)[:4000]} for g in (ficha.get("guiones") or [])[:8] if isinstance(g, dict)]
    return limpia


def si_lo_usas(clase, ruta, veredicto):
    """Cómo se instala de verdad en Andromeda, si la persona decide que sí: {"texto", "orden"}. Con algo peligroso, nada."""
    if veredicto == reglas.PELIGROSO or clase not in ("rpm", "deb", "flatpak", "windows", "msi"):
        return {}
    donde = shlex.quote(str(Path(ruta).absolute()))
    caja = t("Si decides usarlo, instálalo en una caja de Distrobox: no toca tu sistema, aunque sí ve tu carpeta personal.",
             "If you decide to use it, install it in a Distrobox: it does not touch your system, although it does see your home folder.")
    if clase == "rpm":
        return {"texto": caja, "orden": f"distrobox create -Y -n fedora -i registry.fedoraproject.org/fedora-toolbox:latest && distrobox enter fedora -- sudo dnf install -y {donde}"}
    if clase == "deb":
        return {"texto": caja, "orden": f"distrobox create -Y -n debian -i docker.io/library/debian:stable && distrobox enter debian -- sudo apt install -y {donde}"}
    if clase == "flatpak":
        return {"texto": t("Si decides usarlo, instálalo así:", "If you decide to use it, install it like this:"), "orden": f"flatpak install --user {donde}"}
    return {"texto": t("Si decides usarlo, ábrelo con Bottles: le da su propia computadora de Windows.", "If you decide to use it, open it with Bottles: it gives it a Windows computer of its own."),
            "orden": "flatpak install flathub com.usebottles.bottles"}


CAMPOS = {"hora": float, "pid": int, "ppid": int, "puerto": int, "octetos": int, "programa": str, "exe": str, "ruta": str, "destino": str, "nombre": str, "a": str, "tipo": str,
          "pedido": str, "bien": bool, "cifrado": bool, "ilegible": bool, "raiz": bool, "etapa": str}
QUE = {"lee", "escribe", "crea", "renombra", "borra", "lista", "ejecuta", "conecta", "busca", "manda", "camara", "guion", "instalado", "servicio", "abre"}


def _limpiar_evento(e):
    """Solo los campos conocidos, del tipo que deben ser y sin signos raros."""
    if e.get("que") not in QUE:
        return None
    limpio = {"que": e["que"], "hora": 0.0}
    for clave, tipo in CAMPOS.items():
        if clave in e:
            limpio[clave] = _sin_controles(str(e[clave]))[:1000] if tipo is str else tipo(e[clave] or 0)
    if isinstance(e.get("args"), list):
        limpio["args"] = [_sin_controles(str(a))[:400] for a in e["args"][:40]]
    if isinstance(e.get("trampas"), list):
        limpio["trampas"] = [n for n in e["trampas"][:100] if isinstance(n, int)]
    if limpio["que"] == "busca" and not limpio.get("nombre") or limpio["que"] == "manda" and not limpio.get("a"):
        return None
    return limpio


def _corta(ruta, casa):
    """La ruta como se lee: «~» en la casa y «C:\\…» si es de la computadora de Windows."""
    windows = f"{casa}/.wine/drive_c/"
    if ruta.startswith(windows):
        return "C:\\" + ruta[len(windows):].replace("/", "\\")
    return "~" + ruta[len(casa):] if ruta.startswith(casa + "/") else ruta


def frase_de_evento(e, caso):
    """Un renglón para la línea de tiempo, o vacío si no vale la pena contarlo."""
    casa, ruta = caso.casa, _corta(e.get("ruta", ""), caso.casa)
    trampas = {x["ruta"] for x in caso.trampas}
    if e["que"] == "guion":
        return t("Corrió un guion de instalación, como administrador", "Ran an installation script, as administrator")
    if e["que"] == "instalado":
        return t("Quedó instalado", "It got installed")
    if e["que"] == "servicio":
        return t(f"Dejó encendido el servicio {e.get('nombre', '')}, como administrador", f"Left the service {e.get('nombre', '')} running, as administrator")
    if e["que"] == "abre":
        return t(f"Abrimos {ruta}", f"We opened {ruta}")
    if e["que"] == "lee":
        return t(f"Abrió {ruta}", f"Opened {ruta}") if e.get("ruta") in trampas and e.get("bien", True) else ""
    if e["que"] in ("escribe", "crea"):
        return (t(f"Cambió {ruta}", f"Changed {ruta}") if e["que"] == "escribe" and e.get("ruta") in trampas else t(f"Creó {ruta}", f"Created {ruta}") if e["que"] == "crea" else "") if e.get("bien", True) else ""
    if e["que"] == "renombra":
        return t(f"Renombró {ruta} a {_corta(e.get('destino', ''), casa)}", f"Renamed {ruta} to {_corta(e.get('destino', ''), casa)}")
    if e["que"] == "borra":
        return t(f"Borró {ruta}", f"Deleted {ruta}") if e.get("bien", True) else ""
    if e["que"] == "ejecuta":
        return t("Ejecutó ", "Ran ") + _corta(" ".join(e.get("args") or [e.get("ruta", "")]), casa)[:160]
    if e["que"] == "busca":
        return t(f"Buscó {e['nombre']}", f"Looked up {e['nombre']}")
    if e["que"] == "manda":
        if e.get("ilegible"):
            return t(f"Mandó algo cifrado a {e['a']}", f"Sent something encrypted to {e['a']}")
        if not e.get("octetos"):
            pedido = e.get("pedido", "").partition(" ")[2][:80]
            return t(f"Le pidió {pedido} a {e['a']}", f"Asked {e['a']} for {pedido}") if pedido else ""
        return t(f"Mandó {tamano(e.get('octetos', 0))} a {e['a']}", f"Sent {tamano(e.get('octetos', 0))} to {e['a']}")
    if e["que"] == "camara":
        return t("Buscó la cámara", "Looked for the camera")
    if e["que"] == "conecta" and e.get("tipo") == "inet":
        return t(f"Se conectó a {e.get('destino')}:{e.get('puerto')}", f"Connected to {e.get('destino')}:{e.get('puerto')}") if not e.get("destino", "").startswith("198.18.") else ""
    return ""


def resumen_corto(r):
    """Una línea: «Peligroso · 3 hallazgos · 12 dic 2026, 18:30»."""
    n = sum(h["nivel"] != "dato" for h in r["hallazgos"])
    return f"{r['frase']} · {cuantos(n, t('alerta', 'alert'), t('alertas', 'alerts'))} · {comun.fecha(r['cuando'])}"
