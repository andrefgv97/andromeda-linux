"""Instalar un paquete dudoso, dentro de la máquina de cuarentena.

Un .rpm o un .deb se instala con permisos de administrador, como en la vida real, pero en una
jaula y sobre capas aparte: así se puede comparar después qué le hizo al sistema, y lo que
corra no alcanza a quien lo vigila. Un Flatpak se abre en su propia caja, con los permisos que
pide, y un programa de Windows, con Wine.

Todo esto corre en la máquina desechable (andromeda-cuarentena-dentro), nunca en el equipo.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import configparser
import ctypes
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import time
from pathlib import Path

from . import paquetes

LIBC = ctypes.CDLL(None, use_errno=True)
SOLO_LEER, SIN_SUID, SIN_NODOS, REMONTAR, ENLAZAR, HONDO, PRIVADO = 1, 2, 4, 32, 4096, 16384, 1 << 18
NUEVO_MONTAJE = 0x20000                      # CLONE_NEWNS
INSTALA = Path("/run/instala")
CAPAS = ("usr", "etc", "opt", "var")
# Lo que un instalador necesita para trabajar, y nada de lo que serviría para salirse de la jaula.
PODERES = ("chown", "dac_override", "fowner", "fsetid", "kill", "setgid", "setuid", "setpcap", "setfcap", "net_bind_service", "sys_chroot")
# Listas y resúmenes que cualquier instalación rehace: no dicen nada del paquete.
RUIDO = re.compile(r"^/(etc/(ld\.so\.cache|(passwd|shadow|group|gshadow|subuid|subgid)-|\.pwd\.lock|\.updated)$|var/(cache|log|lib/(rpm|dpkg|alternatives|systemd/deb-systemd))(/|$)|var/\.updated$"
                   r"|usr/share/(mime/|icons/[^/]+/(icon-theme\.cache|\.icon-theme\.cache)|applications/mimeinfo\.cache$|glib-2\.0/schemas/gschemas\.compiled$|debconf/confmodule$|info/dir$)"
                   r"|usr/lib/(\.build-id|sysimage)(/|$)|usr/lib/fontconfig/cache/)")
DELICADOS = re.compile(r"^/usr/(s?bin/(sudo|su|ssh|sshd|login|passwd|pkexec|bash|sh|systemctl|polkitd|agetty|run0)|lib64/(ld-linux|libc\.so|libpam|security/)|lib/systemd/systemd|libexec/openssh/)")

ESPERA = """
echo "$codigo" > /run/estado/codigo
while :; do                                  # lo que haya dejado corriendo, que siga
    read -rt 1 _ <>/run/estado/espera
    set -- /proc/[0-9]*
    (($# > 2)) || break
done
"""
DE_RPM = "rpm -i --nodeps --nosignature --noplugins --ignoresize --ignoreos --replacefiles --dbpath /run/estado/db /run/estado/paquete\ncodigo=$?" + ESPERA
DE_DEB = """
d=/run/estado/deb codigo=0
if [[ -x $d/preinst ]]; then DPKG_MAINTSCRIPT_NAME=preinst "$d/preinst" install; codigo=$?; fi
if ((codigo == 0)); then
    tail -c +@DESDE@ /run/estado/paquete | head -c @LARGO@ |
        tar -x @COMO@ -p --keep-directory-symlink --no-overwrite-dir -C / -v --index-file=/run/estado/lista -f - || codigo=$?
    if [[ -x $d/postinst ]]; then DPKG_MAINTSCRIPT_NAME=postinst "$d/postinst" configure; codigo=$?; fi
fi
""" + ESPERA
# Lo que el guion de un paquete de Debian espera encontrar, para que siga de largo.
DE_DEBIAN = r"""#!/bin/bash
yo="${0##*/}"
case "$yo $1" in
"dpkg --print-architecture" | "dpkg --print-foreign-architectures") [[ $1 == *foreign* ]] || echo @ARQ@ ;;
"dpkg --compare-versions")
    [[ $2 == "$4" ]] && igual=1 || igual=0
    primero="$(printf '%s\n%s\n' "$2" "$4" | sort -V | head -n 1)"
    case "$3" in
    lt | lt-nl | "<<") ((!igual)) && [[ $primero == "$2" ]] ;;
    le | le-nl | "<=") [[ $primero == "$2" ]] ;;
    gt | gt-nl | ">>") ((!igual)) && [[ $primero == "$4" ]] ;;
    ge | ge-nl | ">=") [[ $primero == "$4" ]] ;;
    eq | "=") ((igual)) ;;
    ne) ((!igual)) ;;
    esac
    exit ;;
"deb-systemd-helper enable" | "deb-systemd-invoke start") systemctl enable "${@:2}" ;;
"update-rc.d "*) systemctl enable "$1" ;;
"adduser "* | "addgroup "*)
    grupo=0; [[ $yo == addgroup ]] && grupo=1
    nombres=()
    while (($#)); do
        case "$1" in
        --group) [[ $yo == addgroup ]] || true ;;
        --home | --shell | --uid | --gid | --ingroup | --gecos | --comment) shift ;;
        --*) ;;
        *) nombres+=("$1") ;;
        esac
        shift
    done
    if ((${#nombres[@]} == 2)); then usermod -aG "${nombres[1]}" "${nombres[0]}"
    elif ((grupo)); then groupadd -r "${nombres[0]}"
    else useradd -r "${nombres[0]}"; fi ;;
"lsb_release "*) echo "Debian" ;;
esac
exit 0
"""
QUE_ESPERA_DEBIAN = ("dpkg", "dpkg-query", "dpkg-divert", "dpkg-trigger", "dpkg-statoverride", "dpkg-maintscript-helper", "deb-systemd-helper", "deb-systemd-invoke", "update-rc.d", "invoke-rc.d",
                     "service", "adduser", "addgroup", "deluser", "apt-key", "apt-get", "apt", "update-initramfs", "update-menus", "update-grub", "lsb_release", "ucf", "ucfr", "py3compile", "py3clean")
CONFMODULE = "\n".join(f"{x}() {{ RET=; return 0; }}" for x in ("db_version", "db_get", "db_set", "db_input", "db_go", "db_stop", "db_purge", "db_unregister", "db_register", "db_fset",
                                                              "db_fget", "db_subst", "db_title", "db_capb", "db_beginblock", "db_endblock", "db_reset", "db_metaget")) + "\n"


def montar(tipo, donde, opciones="", de=None, banderas=0):
    Path(donde).mkdir(parents=True, exist_ok=True)
    if LIBC.mount((de or tipo).encode(), str(donde).encode(), tipo.encode(), banderas, opciones.encode()):
        raise OSError(ctypes.get_errno(), f"no se pudo montar {donde}: {os.strerror(ctypes.get_errno())}")


def compartido(etiqueta, donde):
    """Una carpeta del equipo que llega en solo lectura."""
    montar("9p", donde, "trans=virtio,version=9p2000.L,msize=512000,cache=loose,ro", de=etiqueta, banderas=SOLO_LEER | SIN_SUID | SIN_NODOS)


# ── .rpm y .deb ──────────────────────────────────────────────────────────────
class Sistema:
    """El sistema de esta máquina, con las capas donde cae lo que instale el paquete."""

    def __init__(self, tapados=(), idioma="C.UTF-8", procesador="x86_64"):
        self.tapados, self.idioma, self.procesador = list(tapados), idioma, procesador
        self.ficha, self.propios, self.ambiente = {}, set(), {}
        for capa in CAPAS:
            for sub in ("arriba", "trabajo", "junto"):
                (INSTALA / sub / capa).mkdir(parents=True, exist_ok=True)
                os.chmod(INSTALA / sub / capa, 0o755)
            montar("overlay", INSTALA / "junto" / capa, f"lowerdir=/{capa},upperdir={INSTALA}/arriba/{capa},workdir={INSTALA}/trabajo/{capa}")
        for sub in ("estado", "root"):
            (INSTALA / sub).mkdir(mode=0o755, exist_ok=True)
        os.chmod(INSTALA, 0o700)
        os.mkfifo(INSTALA / "estado" / "espera")

    def jaula(self, *orden):
        """El sistema entero y con permisos de administrador, menos los que sirven para salirse."""
        args = ["bwrap", "--unshare-pid", "--unshare-ipc", "--unshare-uts", "--hostname", "casa", "--new-session", "--die-with-parent", "--clearenv"]
        for capa in CAPAS:
            args += ["--bind", f"{INSTALA}/junto/{capa}", f"/{capa}"]
        for raiz in ("bin", "sbin", "lib", "lib64"):
            args += ["--symlink", f"usr/{raiz}", f"/{raiz}"]
        for copia, original in self.tapados:
            args += ["--ro-bind", copia, original]
        args += ["--proc", "/proc", "--dev", "/dev", "--bind", "/dev/shm", "/dev/shm", "--tmpfs", "/run", "--bind", f"{INSTALA}/estado", "/run/estado", "--bind", "/run/user", "/run/user",
                 "--bind", "/home", "/home", "--bind", "/tmp", "/tmp", "--bind", "/var/tmp", "/var/tmp", "--bind", f"{INSTALA}/root", "/root", "--tmpfs", "/boot", "--dir", "/mnt", "--dir", "/media", "--dir", "/srv"]
        for poder in PODERES:
            args += ["--cap-add", f"cap_{poder}"]
        ambiente = {"PATH": "/run/estado/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin", "HOME": "/root", "USER": "root", "LOGNAME": "root", "SHELL": "/bin/bash", "TERM": "dumb", "LANG": self.idioma,
                    "SYSTEMD_OFFLINE": "1", **self.ambiente}
        for clave, valor in ambiente.items():
            args += ["--setenv", clave, valor]
        return [*args, "--chdir", "/", "--", *orden]

    def ver_encima(self):
        """Para el programa: el sistema con el paquete puesto, sin poder cambiarlo ni ganar permisos. Corre en su proceso, antes de soltar los poderes."""
        LIBC.unshare(NUEVO_MONTAJE)
        LIBC.mount(None, b"/", None, HONDO | PRIVADO, None)
        for capa in CAPAS:
            LIBC.mount(f"{INSTALA}/junto/{capa}".encode(), f"/{capa}".encode(), None, ENLAZAR, None)
            LIBC.mount(None, f"/{capa}".encode(), None, ENLAZAR | REMONTAR | SOLO_LEER | SIN_SUID | SIN_NODOS, None)
        for copia, original in self.tapados:
            LIBC.mount(copia.encode(), original.encode(), None, ENLAZAR, None)

    def preparar(self, archivo, clase):
        """Lee el paquete y deja listo cómo instalarlo. Devuelve la orden, para correrla en la jaula."""
        estado = INSTALA / "estado"
        with open(archivo, "rb") as f:
            datos = f.read(96 << 20)
        (estado / "paquete").touch()
        LIBC.mount(str(archivo).encode(), str(estado / "paquete").encode(), None, ENLAZAR, None)      # sin otra copia en la memoria
        if clase == "rpm":
            self.ficha = paquetes.leer_rpm(datos, completo=True)
            self.propios = {r for r, _ in self.ficha.pop("archivos")}
            guion = DE_RPM
        else:
            self.ficha = paquetes.leer_deb(datos)
            piezas = {n: (d, largo) for n, d, largo in paquetes._miembros_ar(datos)}
            nombre = next((n for n in piezas if n.startswith("data.tar")), None)
            if not nombre:
                raise paquetes.Ilegible("sin datos")
            como = {".gz": "-z", ".xz": "-J", ".zst": "--zstd", ".bz2": "-j", ".lzma": "--lzma"}.get(os.path.splitext(nombre)[1], "")
            guion = DE_DEB.replace("@DESDE@", str(piezas[nombre][0] + 1)).replace("@LARGO@", str(piezas[nombre][1])).replace("@COMO@", como)
            (estado / "deb").mkdir()
            for g, cuando in ((g, g["cuando"]) for g in self.ficha["guiones"]):
                pieza = {"antes": "preinst", "despues": "postinst"}.get(cuando)
                if pieza:
                    (estado / "deb" / pieza).write_text(g["texto"])
                    os.chmod(estado / "deb" / pieza, 0o755)
            (estado / "bin").mkdir()
            arq = {"x86_64": "amd64", "aarch64": "arm64"}.get(self.procesador, self.procesador)
            for falso in QUE_ESPERA_DEBIAN:
                (estado / "bin" / falso).write_text(DE_DEBIAN.replace("@ARQ@", arq))
                os.chmod(estado / "bin" / falso, 0o755)
            modulo = INSTALA / "junto" / "usr/share/debconf/confmodule"
            modulo.parent.mkdir(parents=True, exist_ok=True)
            modulo.write_text(CONFMODULE)
            self.ambiente = {"DEBIAN_FRONTEND": "noninteractive", "DPKG_MAINTSCRIPT_PACKAGE": self.ficha["nombre"], "DPKG_MAINTSCRIPT_ARCH": arq, "DPKG_RUNNING_VERSION": "1.22.0", "DPKG_ROOT": ""}
        (estado / "instala.sh").write_text(guion)
        return self.jaula("/bin/bash", "/run/estado/instala.sh")

    def codigo(self):
        """Con qué número terminó de instalarse, o None si no ha terminado."""
        try:
            return int((INSTALA / "estado" / "codigo").read_text().strip() or 1)
        except (OSError, ValueError):
            return None

    # ── Qué dejó ─────────────────────────────────────────────────────────────
    def _arriba(self):
        """(ruta en el sistema, dónde quedó, lstat) de cada archivo que cambió la instalación."""
        for capa, raiz in [(c, INSTALA / "arriba" / c) for c in CAPAS] + [("root", INSTALA / "root")]:
            for base, _, archivos in os.walk(raiz):
                for nombre in archivos:
                    aqui = os.path.join(base, nombre)
                    ruta = f"/{capa}/" + os.path.relpath(aqui, raiz)
                    if not RUIDO.match(ruta):
                        yield ruta, aqui, os.lstat(aqui)

    def dejo(self):
        """Lo que hay que saber de la instalación: {"codigo", "archivos", "ocupa", "cosas": [[clase, ruta, detalle]…]}."""
        if self.ficha.get("tipo") == "deb":
            try:
                self.propios = {"/" + x.removeprefix("./").rstrip("/") for x in (INSTALA / "estado" / "lista").read_text(errors="replace").splitlines()}
            except OSError:
                pass
        # /lib y compañía son enlaces a /usr: el paquete dice «/lib/x» y cae en «/usr/lib/x».
        self.propios = {re.sub(r"^/(bin|sbin|lib|lib64)/", r"/usr/\1/", r) for r in self.propios}
        cosas, cuantos, ocupa = [], 0, 0

        def cosa(clase, ruta, detalle=""):
            if len(cosas) < 400:
                cosas.append([clase, ruta, str(detalle)[:300]])
        for ruta, aqui, st in sorted(self._arriba()):
            antes = ruta if os.path.lexists(ruta) else ""
            if stat.S_ISCHR(st.st_mode) and st.st_rdev == 0:
                cosa("borra", ruta)
                continue
            cuantos, ocupa = cuantos + 1, ocupa + st.st_size
            texto = ""
            if stat.S_ISREG(st.st_mode) and st.st_size < 1 << 20:
                try:
                    texto = Path(aqui).read_text(errors="replace")
                except OSError:
                    pass
            if stat.S_ISREG(st.st_mode) and st.st_mode & 0o4000 and st.st_uid == 0:
                cosa("suid", ruta)
            if stat.S_ISREG(st.st_mode) and _capacidades(aqui):
                cosa("capacidades", ruta)
            self._mirar(cosa, ruta, aqui, st, texto, antes)
            if antes and stat.S_ISREG(st.st_mode) and not ruta.startswith("/etc/") and not _iguales(aqui, antes):
                cosa("pisa-delicado" if DELICADOS.match(ruta) else "pisa", ruta)
            elif ruta not in self.propios and not antes and not os.path.islink(aqui) and ruta.startswith(("/usr/", "/opt/")):
                cosa("extra", ruta)
        cosas.sort(key=lambda c: c[0] == "extra")
        return {"codigo": self.codigo(), "archivos": cuantos, "ocupa": ocupa, "cosas": cosas[:200]}

    def _mirar(self, cosa, ruta, aqui, st, texto, antes):
        """Los lugares donde un archivo vale más de lo que pesa."""
        nombre = os.path.basename(ruta)
        if re.match(r"/etc/systemd/(system|user)/[^/]+\.(wants|requires)/", ruta):
            unidad = self._unidad(nombre)
            cosa("temporizador" if nombre.endswith(".timer") else "servicio", nombre, unidad.get("ExecStart", ""))
        elif re.match(r"/etc/cron\.(d|hourly|daily|weekly|monthly)/|/var/spool/(cron|at)/|/etc/crontab$", ruta) and nombre not in ("0hourly", ".placeholder"):
            cosa("temporizador", ruta, _primero(texto))
        elif ruta.startswith(("/etc/xdg/autostart/", "/usr/share/autostart/")):
            cosa("inicio", ruta, next((x[5:] for x in texto.splitlines() if x.startswith("Exec=")), ""))
        elif re.match(r"/etc/(profile\.d/|profile$|bashrc$|bash\.bashrc$|environment$|zshrc$|zsh/|X11/xinit/)", ruta):
            cosa("terminal", ruta, _primero(texto))
        elif ruta.startswith("/etc/sudoers"):
            cosa("sudo-libre" if "NOPASSWD" in texto else "sudo", ruta, _primero(texto))
        elif re.match(r"/(etc|usr/share)/polkit-1/rules\.d/", ruta):
            cosa("permisos", ruta)
        elif ruta == "/etc/ld.so.preload":
            cosa("precarga", ruta, _primero(texto))
        elif ruta.endswith("/.ssh/authorized_keys"):
            cosa("llave-ssh", ruta, _primero(texto))
        elif re.match(r"/etc/(pam\.d/|ssh/sshd_config)|/usr/lib64/security/", ruta) and ruta not in self.propios:
            cosa("entrada", ruta, _primero(texto))
        elif re.match(r"/etc/(yum\.repos\.d|apt/sources\.list\.d|flatpak/remotes\.d|zypp/repos\.d)/|/etc/apt/sources\.list$", ruta):
            cosa("tienda", ruta, next((x.strip() for x in texto.splitlines() if re.match(r"\s*(baseurl|URIs:|deb |Url=|metalink)", x)), ""))
        elif re.match(r"/etc/pki/ca-trust/source/|/usr/share/pki/ca-trust-source/|/usr/(local/)?share/ca-certificates/", ruta):
            cosa("certificado", ruta)
        elif re.match(r"/usr/lib/modules/.*\.ko|/etc/(modprobe|modules-load)\.d/|/usr/lib/(modprobe|modules-load)\.d/|/usr/src/[^/]+/dkms\.conf$", ruta):
            cosa("nucleo", ruta)
        elif re.match(r"/(etc|usr/lib)/udev/rules\.d/", ruta):
            cosa("aparatos", ruta)
        elif ruta == "/etc/passwd":
            try:
                viejas = {x.split(":")[0] for x in Path("/etc/passwd").read_text().splitlines()}
            except OSError:
                viejas = set()
            for linea in texto.splitlines():
                campos = linea.split(":")
                if len(campos) > 6 and (campos[0] not in viejas or campos[2] == "0" and campos[0] != "root"):
                    cosa("cuenta-raiz" if campos[2] == "0" else "cuenta", campos[0], campos[6])
        del st, aqui, antes

    def _unidad(self, nombre):
        """Los renglones de una unidad de systemd: {clave: último valor}."""
        plantilla = re.sub(r"@[^.]*\.", "@.", nombre)
        for carpeta in ("etc/systemd/system", "usr/lib/systemd/system", "etc/systemd/user", "usr/lib/systemd/user"):
            for uno in (nombre, plantilla):
                archivo = INSTALA / "junto" / carpeta / uno
                if archivo.is_file() and not archivo.is_symlink():
                    return dict(x.strip().split("=", 1) for x in archivo.read_text(errors="replace").splitlines() if re.match(r"\s*[A-Z]\w+=", x))
        return {}

    def servicios(self, cosas):
        """Las órdenes de los servicios que dejó encendidos: en un equipo de verdad ya estarían corriendo."""
        for clase, nombre, _ in cosas:
            unidad = self._unidad(nombre) if clase == "servicio" else {}
            orden = re.sub(r"^[@\-:+!|]+", "", unidad.get("ExecStart", ""))
            if not orden or "%" in orden.replace("%%", ""):
                continue
            try:
                partes = shlex.split(orden)
            except ValueError:
                continue
            quien = unidad.get("User", "")
            if re.fullmatch(r"[a-z_][\w-]*", quien) and quien != "root":
                partes = ["setpriv", f"--reuid={quien}", "--clear-groups", *partes]
            yield nombre, self.jaula(*partes)

    # ── Qué abrir ────────────────────────────────────────────────────────────
    def programa(self):
        """(orden, ruta) de lo que se abriría con un clic, o (None, "") si no trae nada que abrir."""
        candidatos, junto = [], INSTALA / "junto"
        for ruta in sorted(self.propios | {r for r, _, _ in self._arriba()}):
            aqui, nombre = str(junto) + ruta, os.path.basename(ruta).lower()
            if not ruta.startswith(tuple(f"/{c}/" for c in CAPAS)) or not os.path.isfile(aqui) and not os.path.islink(aqui):
                continue
            parecido = 3 * (self.ficha.get("nombre", "").lower() in nombre or nombre.split(".")[0] in self.ficha.get("nombre", "").lower())
            if nombre.endswith(".desktop") and "/applications/" in ruta:
                ini = configparser.RawConfigParser(strict=False, interpolation=None)
                ini.optionxform = str
                try:
                    ini.read_string(Path(aqui).read_text(errors="replace"))
                    orden, oculto = ini.get("Desktop Entry", "Exec", fallback=""), ini.get("Desktop Entry", "NoDisplay", fallback="") == "true"
                except (OSError, configparser.Error):
                    continue
                if orden and not oculto:
                    candidatos.append((10 + parecido, ["/bin/sh", "-c", "exec " + re.sub(r"%[a-zA-Z]", "", orden).replace("%%", "%")], self._cual(orden)))
            elif re.match(r"/usr/(local/)?(bin|games)/[^/]+$|/opt/[^/]+/(bin/)?[^/]+$", ruta) and os.access(aqui, os.X_OK) and (os.path.islink(aqui) or _se_ejecuta(aqui)):
                candidatos.append((4 + parecido + 2 * ("/bin/" in ruta or "/games/" in ruta) - ruta.count("/"), [ruta], ruta))
        if not candidatos:
            return None, ""
        _, orden, ruta = max(candidatos, key=lambda c: c[0])
        return orden, ruta

    def _cual(self, orden):
        """El archivo detrás de un renglón «Exec=»."""
        try:
            partes = [x for x in shlex.split(orden) if "=" not in x and x != "env"]
        except ValueError:
            partes = orden.split()
        primero = partes[0] if partes else ""
        if primero.startswith("/"):
            return primero
        for carpeta in ("/usr/local/bin", "/usr/bin", "/usr/games"):
            if os.path.lexists(f"{INSTALA}/junto{carpeta}/{primero}"):
                return f"{carpeta}/{primero}"
        return primero


def _primero(texto):
    """El primer renglón que dice algo (ni vacío ni comentario)."""
    return next((x.strip() for x in texto.splitlines() if x.strip() and not x.lstrip().startswith(("#", ";", "//"))), "")


def _capacidades(ruta):
    try:
        return bool(os.getxattr(ruta, "security.capability", follow_symlinks=False))
    except OSError:
        return False


def _se_ejecuta(ruta):
    try:
        with open(ruta, "rb") as f:
            return f.read(4)[:4] == b"\x7fELF" or f.seek(0) == 0 and f.read(2) == b"#!"
    except OSError:
        return False


def _iguales(a, b):
    try:
        if os.path.getsize(a) != os.path.getsize(b):
            return False
        with open(a, "rb") as fa, open(b, "rb") as fb:
            return hashlib.file_digest(fa, "sha256").digest() == hashlib.file_digest(fb, "sha256").digest()
    except OSError:
        return False


# ── Flatpak ──────────────────────────────────────────────────────────────────
class Flatpak:
    """Un .flatpak: se instala para ana y se abre con «flatpak run», en su caja y con los permisos que pide."""
    AMBIENTE = {"FLATPAK_SYSTEM_DIR": "/run/flatpak", "FLATPAK_USER_DIR": "/var/lib/flatpak-ana", "FLATPAK_CONFIG_DIR": "/run/nada", "FLATPAK_DATA_DIR": "/run/nada"}

    def __init__(self, ficha, uid):
        self.ficha = ficha
        compartido("flatpak", "/run/flatpak/runtime")
        for carpeta in ("objects", "refs/heads", "refs/remotes", "refs/mirrors", "tmp/cache", "state", "extensions"):
            Path("/run/flatpak/repo", carpeta).mkdir(parents=True, exist_ok=True)
        Path("/run/flatpak/repo/config").write_text("[core]\nrepo_version=1\nmode=bare-user-only\nmin-free-space-size=1MB\n")
        Path("/run/flatpak/.changed").touch()
        for carpeta in ("/run/nada", "/var/lib/flatpak-ana"):
            Path(carpeta).mkdir(parents=True, exist_ok=True)
        os.chown("/var/lib/flatpak-ana", uid, uid)

    def orden_de_instalar(self, archivo):
        return ["flatpak", "install", "--user", "--noninteractive", "-y", "--no-related", "--bundle", archivo]

    def orden(self, extra=()):
        return ["flatpak", "run", "--user", self.ficha["nombre"], *extra]


# ── Windows ──────────────────────────────────────────────────────────────────
class Wine:
    """Wine de Flathub, en una caja que comparte la casa y la pantalla de ana."""
    APP, MOTORES = "/run/wine", "/run/flatpak/runtime"
    # Lo que Wine pone a trabajar por su cuenta: no lo pidió el programa.
    SUYOS = {"services.exe", "winedevice.exe", "plugplay.exe", "svchost.exe", "rpcss.exe", "explorer.exe", "conhost.exe", "wineboot.exe", "winemenubuilder.exe", "tabtip.exe", "rundll32.exe",
             "start.exe", "dllhost.exe", "iexplore.exe", "winedbg.exe", "wineconsole.exe", "mscorsvw.exe"}

    def __init__(self, conf, casa):
        """conf: {"motor": "org.freedesktop.Platform/x86_64/25.08", "rama": "wow64-25.08"}."""
        self.casa, self.prefijo = casa, f"{casa}/.wine"
        compartido("wine", self.APP)
        compartido("flatpak", self.MOTORES)
        self.motor = f"{self.MOTORES}/{conf['motor']}/active/files"
        Path("/run/letras.xml").write_text('<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">\n<fontconfig></fontconfig>\n')
        self.extras = [(real, f"/app/share/wine/{corto}") for corto in ("mono", "gecko") for real in glob.glob(f"{self.MOTORES}/org.winehq.Wine.{corto}*/x86_64/{conf['rama']}/active/files")
                       if os.path.isdir(f"{self.APP}/share/wine/{corto}")]

    def caja(self, *orden):
        args = ["bwrap", "--ro-bind", self.motor, "/usr", "--tmpfs", "/etc"]
        for raiz in ("bin", "sbin", "lib", "lib64"):
            args += ["--symlink", f"usr/{raiz}", f"/{raiz}"]
        for nombre in ("fonts", "alsa", "pulse", "ld.so.conf", "protocols", "services"):
            args += ["--ro-bind-try", f"{self.motor}/etc/{nombre}", f"/etc/{nombre}"]
        for nombre in ("passwd", "group", "hosts", "resolv.conf", "nsswitch.conf", "machine-id", "localtime", "hostname", "pki", "ssl", "crypto-policies"):
            args += ["--ro-bind-try", f"/etc/{nombre}", f"/etc/{nombre}"]
        args += ["--ro-bind", self.APP, "/app"]
        for real, aqui in self.extras:
            args += ["--ro-bind", real, aqui]
        return [*args, "--bind", "/proc", "/proc", "--dev", "/dev", "--bind", "/dev/shm", "/dev/shm", "--bind", "/tmp", "/tmp", "--bind", "/home", "/home", "--bind", "/run/user", "/run/user",
                "--ro-bind-try", "/run/pantalla", "/run/pantalla", "--ro-bind", "/run/letras.xml", "/run/host/font-dirs.xml", "--die-with-parent", "--", *orden]

    def ambiente(self, base):
        return {**base, "PATH": "/app/bin:/usr/bin", "LD_LIBRARY_PATH": "/app/lib:/app/lib64", "WINEPREFIX": self.prefijo, "WINEDEBUG": "-all", "WINEDLLOVERRIDES": "winemenubuilder.exe=d", "WINEESYNC": "0",
                "FONTCONFIG_FILE": "/etc/fonts/fonts.conf"}

    def de_windows(self, texto):
        """«C:\\users\\ana\\x.exe» → dónde está de verdad, con las mayúsculas del disco."""
        m = re.match(r"(?:\\\\\?\\)?([a-zA-Z]):[\\/](.*)", texto)
        if not m:
            return texto if texto.startswith("/") else ""
        ruta = {"c": f"{self.prefijo}/drive_c", "z": ""}.get(m[1].lower())
        if ruta is None:
            return ""
        for parte in re.split(r"[\\/]+", m[2]):
            siguiente = f"{ruta}/{parte}"
            if not os.path.lexists(siguiente):
                try:
                    siguiente = next((f"{ruta}/{x}" for x in os.listdir(ruta or "/") if x.lower() == parte.lower()), siguiente)
                except OSError:
                    pass
            ruta = siguiente
        return ruta

    # Lo que Wine escribe para sí mismo: su registro, sus cuentas y sus letras.
    SUYO = re.compile(r"/\.wine/(\w+\.reg|reg\w*\.tmp|\.update-timestamp)$|/\.wine/dosdevices/?[^/]*$|/\.cache/(wine|fontconfig|mesa)|^/tmp/\.wine-|/drive_c/windows/(temp/?$|installer/?$)")

    def _de_verdad(self, ruta):
        """Wine abre todo por «dosdevices/c:», y «Documents» es un enlace a la casa: aquí se dice dónde está de veras."""
        ruta = re.sub(rf"^{re.escape(self.prefijo)}/dosdevices/([a-z]):/", lambda m: {"c": f"{self.prefijo}/drive_c/", "z": "/"}.get(m[1], m[0]), ruta)
        return os.path.join(os.path.realpath(os.path.dirname(ruta)), os.path.basename(ruta)) if ruta.startswith(self.prefijo) else ruta

    def traducir(self, e):
        """Lo que hizo un programa de Windows, contado con sus nombres; None si es cosa de Wine."""
        if e["que"] != "ejecuta":
            e = {**e, **{c: self._de_verdad(e[c]) for c in ("ruta", "destino") if e.get(c, "").startswith("/")}}
            return None if self.SUYO.search(e.get("ruta", "")) else e
        args, ruta = e.get("args") or [], e.get("ruta", "")
        if not re.search(r"/wine(64)?(-preloader)?$", ruta) or len(args) < 2:
            return None if ruta.startswith("/app/") or os.path.basename(ruta) == "bwrap" else e
        while len(args) > 1 and re.search(r"/wine(64)?$", args[1]):
            args = args[1:]
        if f"{args[1]}.exe" in self.SUYOS or args[1] in ("msiexec", "wineserver"):
            return None                           # así las llamamos nosotros, sin carpeta ni apellido
        ruta = self._de_verdad(self.de_windows(args[1]))
        nombre = (os.path.basename(ruta) or args[1]).lower()
        if nombre in self.SUYOS and "/drive_c/windows/" in ruta.lower() or not nombre.endswith((".exe", ".com", ".scr", ".tmp", ".bat", ".cmd", ".pif", ".msi")) and "." in nombre and "\\" not in args[1]:
            return None
        return {**e, "ruta": ruta or args[1], "args": [ruta or args[1], *args[2:]]}

    def orden_para(self, archivo, clase, ficha, extra=(), solo=False):
        """Cómo se abre un .exe o un .msi. «solo»: nadie va a dar clic, así que los instaladores van sin preguntar."""
        if clase == "msi":
            return ["wine", "msiexec", "/i", "Z:" + archivo.replace("/", "\\"), *(["/qn"] if solo else []), *extra]
        callado = {"inno": ["/SP-", "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], "nsis": ["/S"], "wix": ["/quiet", "/norestart"]}.get(ficha.get("instalador"), []) if solo and not extra else []
        return ["wine", archivo, *callado, *extra]

    def accesos(self):
        """Los accesos directos que dejó un instalador (.lnk), del menú Inicio y del escritorio."""
        carpetas = [f"{self.prefijo}/drive_c/ProgramData/Microsoft/Windows/Start Menu/Programs", f"{self.prefijo}/drive_c/users/ana/AppData/Roaming/Microsoft/Windows/Start Menu/Programs",
                    f"{self.prefijo}/drive_c/users/Public/Desktop", f"{self.prefijo}/drive_c/users/ana/Desktop"]
        hallados = [r for c in carpetas for r in glob.glob(glob.escape(c) + "/**/*.lnk", recursive=True)]
        return [r for r in hallados if not re.search(r"(?i)uninst|desinst|readme|l[eé]eme|licen[cs]|help|ayuda|manual|web", os.path.basename(r)) and "/startup/" not in r.lower()]

    # ── El registro ──────────────────────────────────────────────────────────
    VUELVE = re.compile(r"(?i)^software\\\\(wow6432node\\\\)?microsoft\\\\windows\\\\currentversion\\\\(policies\\\\explorer\\\\)?run(once|services|servicesonce)?$")
    GANCHOS = re.compile(r"(?i)^software\\\\(wow6432node\\\\)?microsoft\\\\windows nt\\\\currentversion\\\\(winlogon$|windows$|image file execution options\\\\)")

    def registro(self):
        """Lo del registro de Windows que hace que algo arranque solo: {"HKCU\\…\\Run\\Nombre": valor}."""
        salida = {}
        for archivo, raiz in (("user.reg", "HKCU"), ("system.reg", "HKLM")):
            clave = ""
            try:
                renglones = Path(self.prefijo, archivo).read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            for renglon in renglones:
                if renglon.startswith("["):
                    clave = renglon[1:renglon.rfind("]")]
                    continue
                m = re.match(r'"((?:[^"\\]|\\.)*)"=(?:str\(\d\):)?"(.*)"$', renglon)
                if not m:
                    continue
                nombre, valor = m[1], m[2].replace("\\\\", "\\").replace('\\"', '"')
                servicio = re.match(r"(?i)^system\\\\currentcontrolset\\\\services\\\\([^\\]+)$", clave)
                if self.VUELVE.match(clave) or self.GANCHOS.match(clave) and nombre.lower() in ("shell", "userinit", "debugger", "appinit_dlls", "load", "run") or servicio and nombre.lower() == "imagepath":
                    salida[f"{raiz}\\{clave}\\{nombre}".replace("\\\\", "\\")] = valor
        return salida

    def al_inicio(self):
        """Los archivos de la carpeta «Inicio» de Windows y las tareas programadas."""
        carpetas = [f"{self.prefijo}/drive_c/{x}" for x in ("ProgramData/Microsoft/Windows/Start Menu/Programs/Startup", "users/ana/AppData/Roaming/Microsoft/Windows/Start Menu/Programs/Startup", "windows/tasks",
                                                             "windows/system32/tasks")]
        return {r for c in carpetas for r in glob.glob(glob.escape(c) + "/**/*", recursive=True) if os.path.isfile(r)}


def esperar(condicion, segundos, cada=0.1):
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        if condicion():
            return True
        time.sleep(cada)
    return False


def cerrar_wine(wine, como, ambiente):
    """Cierra Wine con calma, para que escriba su registro en el disco."""
    try:
        subprocess.run(wine.caja("wineserver", "-k"), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15, check=False, **como(ambiente))
    except (OSError, subprocess.TimeoutExpired):
        pass


def resumen(ficha):
    """La ficha como se cuenta hacia afuera: sin listas largas y con los guiones recortados."""
    corta = {k: v for k, v in ficha.items() if k not in ("archivos", "necesita")}
    corta["guiones"] = [{**g, "texto": g["texto"][:4000], "renglones": sum(bool(x.strip()) and not x.lstrip().startswith("#") for x in g["texto"].splitlines())} for g in ficha.get("guiones", [])]
    return json.loads(json.dumps(corta))


def limpiar_estado():
    shutil.rmtree(INSTALA / "estado" / "db", ignore_errors=True)
