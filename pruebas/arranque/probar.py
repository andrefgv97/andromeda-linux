#!/usr/bin/env python3
"""Enciende una imagen de Andromeda en una máquina virtual y la revisa por dentro.

    pruebas/arranque/arrancar.sh IMAGEN CARPETA [PUBLICADA]      (prepara todo y llama a este)

Lo que no se puede probar al compilar porque hace falta un equipo encendido. Le pasa lo mismo que
a un equipo de verdad: se instala la versión PUBLICADA, la persona se actualiza con «andromeda
actualizar», se reinicia en la nueva y al final vuelve atrás. En la nueva se revisa que el arranque
traiga la baja latencia, que el audio vaya en tiempo real, que la perilla de la barra
encienda el modo, que Plasma calle los avisos y no suspenda, que todo vuelva si el servicio se
muere de golpe, que Guitarix y Ardour abran, que «¿Por qué no suena?» encuentre y arregle lo que
se corta, que el Modo Escenario ponga la letra y los visuales y calle todo lo demás, que el dock
reconozca las ventanas propias, que la terminal salude y que el botón «Actualizar ahora» traiga una
versión inventada, con los permisos de una cuenta normal. La máquina tiene UEFI y una tarjeta de
audio con entrada y salida (muda); de la red solo ve el registro con las dos versiones, y con
--cosign solo acepta las que van firmadas: una que nadie firmó tiene que rechazarla.

Las imágenes no se tocan: lo que la prueba necesita por dentro (pruebas/arranque/equipo) se escribe
en el disco ya instalado, donde van las cosas de cada equipo.

Deja en CARPETA los retratos (PNG), el puerto serie y resultado.json; con
RETRATOS_EN_EL_REGISTRO=1 también los escribe en base64 en la salida. Necesita root, KVM,
qemu-system-x86, ovmf, python3-numpy y python3-pil.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import argparse
import base64
import contextlib
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parent.parent
# La lista de los fondos se lee con lo mismo que usa el sistema, pero de aquí.
os.environ.setdefault("ANDROMEDA_FONDOS", str(REPO / "system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents"))
sys.path.insert(0, str(REPO / "system_files/usr/share/andromeda/python"))
from andromeda import fondos  # noqa: E402

IMAGENES = REPO / "system_files/usr/share/plasma/plasmoids/org.andromeda.estudio/contents/images"
MODOS = REPO / "system_files/usr/share/plasma/plasmoids/org.andromeda.modos/contents/images"
# Dónde queda cada nombre desde el centro de la perilla, en su tablero de 960 × 524 (ver Perilla.qml).
NOMBRES_MODOS = {"normal": (-131, -12), "eco": (-80, -73), "ia": (0, -100), "juegos": (85, -73), "estudio": (131, -12)}
CARACOL = REPO / "system_files/usr/share/plasma/plasmoids/org.andromeda.ambiente/contents/images/barra-caracol-no.webp"
ARRANQUE = REPO / "system_files/usr/share/plymouth/themes/andromeda"
BIENVENIDA = REPO / "system_files/usr/share/plasma/look-and-feel/org.andromeda.cosmico.desktop/contents"
JOYA = (748, 78)                                 # la joya, dentro del rack (840 × 546; ver Rack.qml)
TECLAS = {"ardour": (147, 515), "guitarix": (329, 515), "conexiones": (511, 515), "suena": (693, 515)}
ANCHO, ALTO = 1920, 1080
# Las tarjetas del escritorio que siempre se ven igual: sin agujas que se muevan ni ideas que vayan llegando.
TARJETAS = {"Sonando ahora": (30, 55, 440, 250), "Afinador": (30, 260, 440, 560), "Metrónomo": (1475, 55, 1890, 330), "Cielo de esta noche": (1475, 565, 1890, 850)}
LIMITE = 68 * 60
REPOSO = 1750                                    # MB ocupados sin hacer nada, en esta máquina de 8 GB y sin gráfica
# Trae el mismo bootc que la imagen; la que se instala viene del registro.
INSTALADOR = "quay.io/fedora/fedora-bootc:45"
REGISTRO = "127.0.0.1:5000"                      # el que levanta arrancar.sh
POR_DENTRO = "10.0.2.100:5000"                   # el mismo, visto desde la máquina
MANIFIESTO = "application/vnd.oci.image.manifest.v1+json"
SIN_ESPERAR = """
int fsync(int a) { return 0; }
int fdatasync(int a) { return 0; }
int syncfs(int a) { return 0; }
void sync(void) {}
"""


def corre(*orden, **extra):
    print("$", " ".join(map(str, orden)), flush=True)
    return subprocess.run([str(x) for x in orden], check=True, **extra)


# ── El registro ──────────────────────────────────────────────────────────────
class Version:
    """Una imagen del registro local, por su etiqueta."""

    def __init__(self, repo, etiqueta):
        self.repo = repo
        self.crudo, cabeza = self._pide("manifests", etiqueta, Accept=MANIFIESTO)
        self.huella = cabeza["Docker-Content-Digest"]
        self.capas = {c["digest"]: c["size"] for c in json.loads(self.crudo)["layers"]}
        self.ajustes = json.loads(self._pide("blobs", json.loads(self.crudo)["config"]["digest"])[0])
        self.letreros = self.ajustes.get("config", {}).get("Labels") or {}

    def _pide(self, que, cual, datos=None, metodo="GET", **cabezas):
        pedido = urllib.request.Request(f"http://{REGISTRO}/v2/{self.repo}/{que}/{cual}", datos, cabezas, method=metodo)
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(pedido) as respuesta:
            return respuesta.read(), respuesta.headers

    def etiquetar(self, etiqueta):
        self._pide("manifests", etiqueta, self.crudo, "PUT", **{"Content-Type": MANIFIESTO})

    def _sube(self, crudo):
        """Una pieza al registro: se pide lugar y se deja completa. Devuelve su huella."""
        huella = "sha256:" + hashlib.sha256(crudo).hexdigest()
        _, cabezas = self._pide("blobs", "uploads/", b"", "POST")
        lugar = urllib.parse.urljoin(f"http://{REGISTRO}/", cabezas["Location"])
        pedido = urllib.request.Request(f"{lugar}{'&' if '?' in lugar else '?'}digest={huella}", crudo, {"Content-Type": "application/octet-stream"}, method="PUT")
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(pedido):
            return huella

    def inventar(self, etiqueta, version, megas, novedad):
        """Una versión más nueva que nadie compiló: esta misma, con una capa de relleno que haya que bajar."""
        tira = io.BytesIO()
        with tarfile.open(fileobj=tira, mode="w") as t:
            relleno = tarfile.TarInfo("usr/share/andromeda/relleno-de-prueba")
            relleno.size, relleno.mode, relleno.mtime = megas * 1_000_000, 0o644, 1
            t.addfile(relleno, io.BytesIO(os.urandom(relleno.size)))
        capa = gzip.compress(tira.getvalue(), 1, mtime=0)
        ajustes, manifiesto = json.loads(json.dumps(self.ajustes)), json.loads(self.crudo)
        ajustes["rootfs"]["diff_ids"].append("sha256:" + hashlib.sha256(tira.getvalue()).hexdigest())
        ajustes.setdefault("history", []).append({"created": "2026-12-24T00:00:00Z", "created_by": "relleno de prueba"})
        letreros = ajustes["config"].setdefault("Labels", {})
        letreros["org.opencontainers.image.version"] = version
        letreros["org.andromedalinux.novedades"] = json.dumps([{"id": "inventada", "es": novedad, "en": novedad}, *json.loads(letreros.get("org.andromedalinux.novedades", "[]"))])
        cuerpo = json.dumps(ajustes).encode()
        manifiesto["config"].update(digest=self._sube(cuerpo), size=len(cuerpo))
        manifiesto["layers"].append({"mediaType": "application/vnd.oci.image.layer.v1.tar+gzip", "digest": self._sube(capa), "size": len(capa)})
        self._pide("manifests", etiqueta, json.dumps(manifiesto).encode(), "PUT", **{"Content-Type": MANIFIESTO})
        return Version(self.repo, etiqueta)

    def baja_sobre(self, otra):
        """Los bytes que descarga quien ya tiene la otra: las capas que no comparten."""
        return sum(self.cambian(otra))

    def cambian(self, otra):
        return [peso for capa, peso in self.capas.items() if capa not in otra.capas]

    def misma_base(self, otra):
        base = "org.opencontainers.image.base.digest"
        return self.letreros.get(base) is not None and self.letreros.get(base) == otra.letreros.get(base)


# ── La firma ─────────────────────────────────────────────────────────────────
class Firma:
    """Una llave de mentira, solo para esta prueba. Con ella se firma como al publicar (build.yml)."""

    def __init__(self, cosign, carpeta, destino):
        self.cosign, self.nombre = cosign.resolve(), destino.rsplit(":", 1)[0]
        self.carpeta = Path(tempfile.mkdtemp(prefix="firma-", dir=carpeta))
        corre(self.cosign, "generate-key-pair", cwd=self.carpeta, env={**os.environ, "COSIGN_PASSWORD": ""})

    def firmar(self, version):
        # Aquí la imagen está en el registro de al lado, pero se firma con el nombre que la máquina conoce. Y no
        # se apunta en el registro público de Sigstore: es de mentira.
        corre(self.cosign, "sign", "-y", "--new-bundle-format=false", "--use-signing-config=false", "--tlog-upload=false", "--allow-insecure-registry",
              "--sign-container-identity", self.nombre, "--key", self.carpeta / "cosign.key", f"{REGISTRO}/{version.repo}@{version.huella}",
              env={**os.environ, "COSIGN_PASSWORD": ""})

    def exigir(self, etc):
        """El paso 30 de la compilación, con esta llave, sobre el equipo ya instalado: desde ahora solo acepta lo firmado con ella."""
        contexto = self.carpeta / "contexto"
        (contexto / "keys").mkdir(parents=True)
        shutil.copy(self.carpeta / "cosign.pub", contexto / "keys")
        shutil.copy(REPO / "build_files/lib.sh", contexto)
        corre("bash", REPO / "build_files/30-signing.sh", env={**os.environ, "CTX": str(contexto), "ROOT": str(etc.parent), "IMAGE_REGISTRY": self.nombre.rsplit("/", 1)[0]})
        etiquetar(etc / "pki/containers/andromeda.pub", "cert_t")
        etiquetar(etc / "containers/registries.d/andromeda.yaml", "etc_t")
        # Las firmas viven junto a la imagen, y la imagen, en el registro de al lado.
        escribir(etc / "containers/registries.d/99-prueba.yaml", f"docker:\n  {POR_DENTRO}:\n    use-sigstore-attachments: true\n", "etc_t")


# ── El disco ─────────────────────────────────────────────────────────────────
def instalar(repo, etiqueta, destino, carpeta, firma=None):
    """Lo mismo que hace un equipo de verdad: bootc instala la imagen en un disco vacío."""
    disco = carpeta / "disco.raw"
    disco.unlink(missing_ok=True)
    corre("truncate", "-s", "64G", disco)
    # Cada una de las 260 capas pide esperar a que el disco termine de escribir. Es un archivo que se
    # tira al final: si se va la luz a media prueba, no se pierde nada.
    sin_esperar = carpeta / "sin-esperar.so"
    corre("gcc", "-shared", "-fPIC", "-nostdlib", "-x", "c", "-o", sin_esperar, "-", input=SIN_ESPERAR.encode())
    registros = carpeta / "registro-de-aqui.conf"
    registros.write_text(f'[[registry]]\nlocation = "{REGISTRO}"\ninsecure = true\n')
    for intento in range(1, 5):
        if subprocess.run(["podman", "pull", "-q", INSTALADOR], check=False).returncode == 0:
            break
        time.sleep(intento * 15)
    corre("podman", "run", "--rm", "--privileged", "--pid=host", "--network=host", "--security-opt", "label=disable",
          "-v", "/dev:/dev", "-v", f"{carpeta}:/salida", "-v", f"{registros}:/etc/containers/registries.conf.d/99-prueba.conf:ro",
          "-e", "LD_PRELOAD=/salida/sin-esperar.so", INSTALADOR, "bootc", "install", "to-disk", "--generic-image", "--via-loopback", "--filesystem", "btrfs", "--skip-fetch-check",
          "--source-imgref", f"docker://{REGISTRO}/{repo}:{etiqueta}", "--target-imgref", destino,
          *(["--enforce-container-sigpolicy"] if firma else []),
          "--karg", "console=tty0", "--karg", "console=ttyS0,115200",
          # Con una consola por el puerto serie, Plymouth se queda en puro texto; en un equipo no hay.
          "--karg", "plymouth.ignore-serial-consoles", "/salida/disco.raw")
    return disco


@contextlib.contextmanager
def abierto(disco):
    """La raíz del disco instalado, montada."""
    bucle = subprocess.run(["losetup", "--find", "--show", "--partscan", disco], check=True, capture_output=True, text=True).stdout.strip()
    punto = disco.with_name("raiz")
    punto.mkdir(exist_ok=True)
    try:
        subprocess.run(["udevadm", "settle"], check=False)
        partes = json.loads(subprocess.run(["lsblk", "-J", "-b", "-o", "PATH,SIZE,TYPE", bucle], check=True, capture_output=True, text=True).stdout)
        raiz = max((p for p in partes["blockdevices"] if p["type"] == "part"), key=lambda p: int(p["size"]))
        corre("mount", raiz["path"], punto)
        try:
            yield punto
        finally:
            corre("umount", punto)
    finally:
        corre("losetup", "--detach", bucle)


def escribir(archivo, texto, etiqueta, modo=0o644):
    """Un archivo del equipo, con su etiqueta de SELinux: quien lo escribe aquí no la sabe poner."""
    archivo.parent.mkdir(parents=True, exist_ok=True)
    archivo.write_text(texto)
    archivo.chmod(modo)
    etiquetar(archivo, etiqueta)


def etiquetar(ruta, etiqueta):
    os.setxattr(ruta, "security.selinux", f"system_u:object_r:{etiqueta}:s0\0".encode(), follow_symlinks=False)


def preparar_equipo(disco, destino, fase, firma=None):
    """Lo que la prueba necesita por dentro, donde van las cosas de cada equipo: /etc y /var."""
    with abierto(disco) as raiz:
        etc = next((raiz / "ostree/deploy/default/deploy").glob("*.0/etc"))
        var = raiz / "ostree/deploy/default/var"
        # Las carpetas personales, en su propio espacio de btrfs, como las deja el instalador de la ISO:
        # sin eso no hay copias de cada hora.
        casas = var / "home"
        if casas.is_dir():
            casas.rmdir()
        corre("btrfs", "subvolume", "create", casas)
        casas.chmod(0o755)
        etiquetar(casas, "home_root_t")
        escribir(etc / "locale.conf", "LANG=es_MX.UTF-8\n", "locale_t")
        # Un puente, solo para lo publicado antes del 23 dic 2026: en un disco como este, sin /boot en
        # fstab, esas versiones lo desmontaban antes de guardar la actualización y se perdía. Ya va
        # arreglado en la imagen (build_files/50-updates.sh), pero quien guarda la nueva al apagar es la
        # vieja. El invitado lo quita en cuanto arranca la nueva, que se tiene que valer sola.
        if not (etc.parent / "usr/lib/systemd/system/boot.automount").is_symlink():
            print("   lo publicado todavía pierde las actualizaciones en un disco así: va con puente", flush=True)
            puente = etc / "systemd/system/boot.automount"
            puente.symlink_to("/dev/null")
            etiquetar(puente, "systemd_unit_file_t")
        # La actualización se busca donde siempre, pero ese lugar es el registro de aquí al lado.
        servidor = destino.rsplit("/", 1)[0]
        escribir(etc / "containers/registries.conf.d/99-prueba.conf",
                 f'[[registry]]\nprefix = "{servidor}"\nlocation = "{POR_DENTRO}/{servidor.split("/", 1)[1]}"\ninsecure = true\n', "etc_t")
        if firma:
            firma.exigir(etc)
        # Sin internet, la pregunta «¿hay internet?» diría que no y la actualización ni empezaría.
        escribir(etc / "NetworkManager/conf.d/99-prueba.conf", "[connectivity]\nenabled=false\n", "NetworkManager_etc_t")
        casa = var / "lib/andromeda-prueba"
        for archivo in sorted((AQUI / "equipo").iterdir()):
            if archivo.suffix == ".service":
                unidades = etc / "systemd/system"
                escribir(unidades / archivo.name, archivo.read_text(), "systemd_unit_file_t")
                enlace = unidades / "multi-user.target.wants" / archivo.name
                enlace.parent.mkdir(exist_ok=True)
                enlace.symlink_to(f"/etc/systemd/system/{archivo.name}")
                etiquetar(enlace, "systemd_unit_file_t")
            else:
                escribir(casa / archivo.name, archivo.read_text(), "bin_t", 0o755)
        consola = etc / "systemd/system/serial-getty@ttyS0.service"
        consola.symlink_to("/dev/null")
        etiquetar(consola, "systemd_unit_file_t")
        shutil.copytree(AQUI / "org.prueba.tareas", casa / "share/plasma/plasmoids/org.prueba.tareas")
        (casa / "fase").write_text(f"{fase}\n")
        if firma:
            (casa / "con-firma").touch()
        for ruta in (casa, *casa.rglob("*")):
            if ruta.suffix != ".sh":
                etiquetar(ruta, "var_lib_t")


# ── La máquina ───────────────────────────────────────────────────────────────
class Maquina:
    def __init__(self, disco, carpeta):
        self.carpeta = carpeta
        firmware = next(p for p in (Path("/usr/share/OVMF"), Path("/usr/share/edk2/ovmf")) if p.is_dir())
        codigo = next(f for f in (firmware / "OVMF_CODE_4M.fd", firmware / "OVMF_CODE.fd") if f.is_file())
        variables = carpeta / "uefi.fd"
        shutil.copy(str(codigo).replace("CODE", "VARS"), variables)
        self.serie = carpeta / "serie.log"
        self.serie.unlink(missing_ok=True)
        enchufe = carpeta / "qmp.sock"
        enchufe.unlink(missing_ok=True)
        self.proceso = subprocess.Popen([
            "qemu-system-x86_64", "-machine", "q35,accel=kvm", "-cpu", "host", "-smp", "4", "-m", "8192",
            "-drive", f"if=pflash,format=raw,readonly=on,file={codigo}", "-drive", f"if=pflash,format=raw,file={variables}",
            "-drive", f"if=virtio,format=raw,cache=unsafe,file={disco}", "-display", "none",
            "-vga", "none", "-device", f"virtio-vga,xres={ANCHO},yres={ALTO}",
            "-audiodev", "none,id=mudo", "-device", "ich9-intel-hda", "-device", "hda-duplex,audiodev=mudo",
            "-device", "qemu-xhci", "-device", "usb-kbd", "-device", "usb-tablet", "-device", "virtio-rng-pci",
            # Sin red, salvo un cable directo al registro.
            "-netdev", f"user,id=red,restrict=on,guestfwd=tcp:{POR_DENTRO}-cmd:nc {REGISTRO.replace(':', ' ')}",
            "-device", "virtio-net-pci,netdev=red", "-rtc", "base=utc", "-serial", f"file:{self.serie}", "-qmp", f"unix:{enchufe},server=on,wait=off"])
        for _ in range(100):
            if enchufe.exists() or self.proceso.poll() is not None:
                break
            time.sleep(0.1)
        self.qmp = socket.socket(socket.AF_UNIX)
        self.qmp.connect(str(enchufe))
        self.lector = self.qmp.makefile("r")
        self.lector.readline()
        self.orden("qmp_capabilities")

    def orden(self, nombre, **argumentos):
        self.qmp.sendall(json.dumps({"execute": nombre, "arguments": argumentos}).encode() + b"\n")
        while True:
            respuesta = json.loads(self.lector.readline())
            if "return" in respuesta or "error" in respuesta:
                return respuesta

    def foto(self, nombre, callada=False):
        archivo = self.carpeta / f"{nombre}.png"
        respuesta = self.orden("screendump", filename=str(archivo), format="png")
        if not callada:
            print(f"   retrato: {nombre} {respuesta.get('error', '')}", flush=True)
        return archivo

    def clic(self, x, y):
        def raton(*eventos):
            self.orden("input-send-event", events=list(eventos))
        lugar = [{"type": "abs", "data": {"axis": eje, "value": int(v * 32767 / (total - 1))}} for eje, v, total in (("x", x, ANCHO), ("y", y, ALTO))]
        raton(*lugar)
        time.sleep(0.6)
        for abajo in (True, False):
            raton({"type": "btn", "data": {"button": "left", "down": abajo}})
            time.sleep(0.1)

    def memoria(self, que):
        """Conecta o quita una memoria USB (en blanco)."""
        if que == "mete":
            archivo = self.carpeta / "memoria.img"
            with archivo.open("wb") as f:
                f.truncate(64 << 20)
            print("   memoria:", self.orden("blockdev-add", **{"driver": "raw", "node-name": "memoria", "file": {"driver": "file", "filename": str(archivo)}}),
                  self.orden("device_add", driver="usb-storage", drive="memoria", id="memoria"), flush=True)
        else:
            print("   memoria:", self.orden("device_del", id="memoria"), flush=True)

    def pulsa(self, *teclas):
        for tecla in teclas:                 # «ctrl+alt+esc»: todas a la vez
            self.orden("send-key", keys=[{"type": "qcode", "data": t} for t in tecla.split("+")])
            time.sleep(0.3)

    def apagar(self):
        if self.proceso.poll() is None:
            self.proceso.kill()
        self.proceso.wait()


def buscar(foto, imagen, lados, arriba, abajo):
    """El centro de un dibujo en la mitad derecha de la pantalla, entre dos alturas: por su forma, no por su lugar."""
    franja = np.asarray(Image.open(foto).convert("RGB"), np.float64)[arriba:abajo] / 255
    izquierda = franja.shape[1] // 2
    franja = franja[:, izquierda:]
    alto, ancho = medida = franja.shape[:2]

    def cruza(zona, pieza):
        """Lo que da poner la pieza en cada lugar de la zona. Con Fourier, todos los lugares salen de una sola cuenta."""
        return np.fft.irfft2(np.fft.rfft2(zona, medida) * np.conj(np.fft.rfft2(pieza, medida)), medida)[:alto - lado + 1, :ancho - lado + 1]

    mejor = (-1.0, 0, 0, 0)
    for lado in (n for n in lados if n <= alto):
        dibujo = np.asarray(Image.open(IMAGENES / imagen).convert("RGBA").resize((lado, lado), Image.LANCZOS), np.float64) / 255
        dentro = (dibujo[..., 3] > 0.95).astype(float)
        cuantos = dentro.sum() * 3
        modelo = dibujo[..., :3] * dentro[..., None]
        modelo -= modelo.sum() / cuantos * dentro[..., None]
        modelo /= np.sqrt((modelo ** 2).sum() / cuantos)
        media = cruza(franja.sum(-1), dentro) / cuantos
        desvio = np.sqrt(np.maximum(cruza((franja ** 2).sum(-1), dentro) / cuantos - media ** 2, 0))
        junto = sum(cruza(franja[..., c], modelo[..., c]) for c in range(3)) / cuantos
        parecido = np.where(desvio > 0.05, junto / np.maximum(desvio, 0.05), -1)
        y, x = np.unravel_index(int(parecido.argmax()), parecido.shape)
        if parecido[y, x] > mejor[0]:
            mejor = (round(float(parecido[y, x]), 4), izquierda + int(x) + lado // 2, arriba + int(y) + lado // 2, lado)
    print(f"   {Path(imagen).name}: {mejor}", flush=True)
    return mejor if mejor[0] > 0.6 else None


GIRA = 400          # puntos distintos entre dos retratos del arranque: el disco se movió


class PantallaDeArranque:
    """Busca el nombre de Andromeda en la pantalla mientras el equipo enciende, antes de que cargue nada más."""

    def __init__(self):
        tema = dict(re.findall(r"^(\w+)=(\S+)$", (ARRANQUE / "andromeda.plymouth").read_text(), re.M))
        rotulo = Image.open(ARRANQUE / "watermark.png").convert("RGBA")
        self.x = int((ANCHO - rotulo.width) * float(tema["WatermarkHorizontalAlignment"]))
        self.y = int((ALTO - rotulo.height) * float(tema["WatermarkVerticalAlignment"]))
        datos = np.asarray(rotulo, np.float32) / 255
        self.modelo = datos[..., :3].mean(-1) * datos[..., 3]
        self.hasta = 0.0

    def empezar(self):
        self.hasta = time.monotonic() + 150

    def mirar(self, maquina):
        """Un vistazo; si la reconoce, espera a ver girar el disco, deja dos retratos y deja de buscar."""
        if time.monotonic() > self.hasta:
            return None
        parecido = self.parecido(maquina.foto("arranque", callada=True))
        if parecido < 0.8:
            return None
        # Recién puesta, y otra vez justo antes de irse, el disco está quieto: se le dan unos
        # segundos. Si se va sin haberlo visto girar, se sigue buscando por si vuelve a salir.
        uno, giro = self.leer(maquina.foto("arranque-1")), 0
        for _ in range(15):
            time.sleep(0.4)
            foto = maquina.foto("arranque-2", callada=True)
            if self.parecido(foto) < 0.8:
                break
            giro = int((np.abs(uno - self.leer(foto)).max(-1) > 24).sum())
            if giro > GIRA:
                self.hasta = 0.0
                break
        return f"parecido={parecido:.2f} giro={giro}"

    @staticmethod
    def leer(foto):
        return np.asarray(Image.open(foto).convert("RGB"), np.int16)

    def parecido(self, foto):
        pantalla = np.asarray(Image.open(foto).convert("RGB"), np.float32).mean(-1) / 255
        if pantalla.shape != (ALTO, ANCHO):
            return 0.0
        zona = pantalla[self.y:self.y + self.modelo.shape[0], self.x:self.x + self.modelo.shape[1]]
        if zona.std() < 0.05:
            return 0.0
        return float(np.corrcoef(zona.ravel(), self.modelo.ravel())[0, 1])


class Bienvenida:
    """Al entrar a la sesión: el mismo tocadiscos en su cielo. La cámara se acerca y el brazo baja la aguja."""

    CIELO = np.s_[:240, :480]                        # una esquina donde solo hay cielo
    CABEZA = np.s_[480:600, 1020:1170]               # donde queda la cabeza del brazo cuando la aguja ya bajó
    TECLAS = np.s_[360:720, 1150:1420]               # y donde quedan el fader y las teclas

    def __init__(self):
        self.hasta, self.vista = 0.0, False
        self.cielo = self.gris(BIENVENIDA / "splash/images/cielo.jpg")
        self.final = self.gris(BIENVENIDA / "previews/splash.png")

    def empezar(self):
        self.hasta = time.monotonic() + 150

    @staticmethod
    def gris(foto):
        imagen = Image.open(foto).convert("L")
        return np.asarray(imagen if imagen.size == (ANCHO, ALTO) else imagen.resize((ANCHO, ALTO), Image.LANCZOS), np.float32)

    def mirar(self, maquina):
        """Un vistazo; termina cuando la aguja ya está en el disco, o cuando la pantalla se va sin que bajara."""
        if time.monotonic() > self.hasta:
            return None
        gris = self.gris(maquina.foto("arranque", callada=True))

        def igual(que, zona):
            return float(np.corrcoef(gris[zona].ravel(), que[zona].ravel())[0, 1])

        esta = igual(self.cielo, self.CIELO) > 0.9
        cabeza, teclas = igual(self.final, self.CABEZA), igual(self.final, self.TECLAS)
        if esta and min(cabeza, teclas) < 0.85:
            self.vista = True
            return None
        if not esta and not self.vista:
            return None
        self.hasta = 0.0
        if esta:
            maquina.foto("bienvenida")
        return f"aguja={'si' if esta else 'no'} cabeza={cabeza:.2f} teclas={teclas:.2f}"


# ── Lo que tiene que cumplirse ───────────────────────────────────────────────
def juzgar_cambio(datos, vieja, nueva):
    """La actualización y el regreso, por huellas: qué versión quedó encendida en cada arranque."""
    fallos, avisos, notas = [], [], []

    def uno(clave):
        return datos.get(clave, [""])[-1]

    def versiones(clave):
        try:
            return dict(zip(("encendida", "espera", "anterior"), json.loads(uno(clave)), strict=True))
        except ValueError:
            return {}

    def pide(condicion, texto):
        if not condicion:
            fallos.append(texto)

    quedo = versiones("nueva_versiones")
    pide(quedo.get("encendida") == nueva.huella, f"la versión encendida no es la nueva: {uno('nueva_versiones')} · al apagar: {uno('cierre')} · /boot: {uno('montado')}")
    pide(uno("automontaje") == "masked /usr/lib/systemd/system/boot.automount", f"la versión nueva no protege /boot al apagar: {uno('automontaje')}")
    conservado = dict(re.findall(r"(\w+)=(\S*)", uno("conservado")))
    pide({"prueba", "wheel"} <= set(conservado.get("cuenta", "").split(",")) and conservado.get("ajuste") == "si" and conservado.get("idioma") == "es_MX.UTF-8",
         f"no se conservó lo de la persona: {uno('conservado')}")
    if not vieja:
        return fallos, avisos, notas

    pide(uno("vieja_escritorio") == "si", "la versión publicada no cargó el escritorio")
    pide(versiones("vieja_versiones").get("encendida") == vieja.huella, f"no se instaló la versión publicada: {uno('vieja_versiones')}")
    medida = dict(re.findall(r"(\w+)=(\d+)", uno("actualizar")))
    pide(versiones("vieja_despues").get("espera") == nueva.huella and "Lista." in uno("actualizar_dice"),
         f"«andromeda actualizar» no dejó lista la versión nueva: {uno('actualizar')} · {uno('actualizar_dice')} · {datos.get('actualizar_registro')}")
    pide(quedo.get("anterior") == vieja.huella, f"no quedó guardada la versión anterior: {uno('nueva_versiones')}")
    pide(uno("regreso_escritorio") == "si" and versiones("regreso_versiones").get("encendida") == vieja.huella,
         f"no se pudo volver a la versión anterior: {uno('volver')} · {uno('regreso_versiones')}")
    capas = nueva.baja_sobre(vieja) / 1e6
    base = "misma base" if nueva.misma_base(vieja) else "la base también cambió"
    notas.append(f"actualizar bajó {int(medida.get('bytes', 0)) / 1e6:.0f} MB en {medida.get('segundos')} s; las capas que cambian suman {capas:.0f} MB ({base})")
    if nueva.misma_base(vieja) and capas > 120:
        avisos.append(f"con la misma base, actualizar debería bajar menos de {capas:.0f} MB: ¿cambió algún paquete, o una capa dejó de salir idéntica? Cambian: {', '.join(f'{p / 1e6:.1f}' for p in nueva.cambian(vieja))} MB")
    return fallos, avisos, notas


def juzgar_firma(datos, firma):
    """Una versión que nadie firmó no entra, y se dice por qué. Que las firmadas sí entran lo prueba todo lo demás."""
    debe = 'sigstoreSigned ["fallo","firma"]'
    if not firma:
        return [], ["sin --cosign: el camino de la firma no se probó"], []
    if datos.get("firma", [""])[-1] != debe:
        return [f"una versión sin firma: «{datos.get('firma')}» y debía ser «{debe}» · {datos.get('firma_registro')}"], [], []
    return [], [], ["las versiones firmadas entran; la que nadie firmó, no"]


def juzgar_boton(datos, inventada, nueva):
    """«Actualizar ahora»: la encontró, la bajó y la dejó lista, apretando el botón desde una cuenta normal."""
    fallos, notas = [], []

    def como_json(clave):
        try:
            return json.loads(datos.get(clave, [""])[-1])
        except ValueError:
            return {}

    def pide(condicion, texto):
        if not condicion:
            fallos.append(texto)

    version = inventada.letreros["org.opencontainers.image.version"]
    vio, fases, quedo, estado = (como_json(f"boton_{c}") for c in ("busca", "fases", "versiones", "estado"))
    pesa = inventada.baja_sobre(nueva)
    pide(vio.get("hay") is True and vio.get("lista") is False and vio.get("version") == version and vio.get("baja") == pesa and vio.get("novedades") == ["Una cosa inventada"],
         f"«Actualizar ahora» no vio la versión nueva como es ({version}, {pesa} bytes): {datos.get('boton_busca')}")
    pide("yes" not in datos.get("bloqueada", [""])[-1], "la pantalla se bloqueó a media prueba: lo que sigue no le llegó a la ventana")
    pide({"buscando", "bajando", "preparando", "lista"} <= set(fases or []), f"el botón no trajo la versión: {datos.get('boton_fases')} · {datos.get('boton_registro')}")
    pide((quedo or ["", ""])[1] == inventada.huella, f"el botón no dejó lista la versión: {datos.get('boton_versiones')}")
    pide(estado.get("espera") == version and estado.get("novedades") == ["Una cosa inventada"], f"el equipo no sabe qué trae la que espera: {datos.get('boton_estado')}")
    pide(datos.get("boton_ajeno", [""])[-1] == "permiso", f"el permiso del botón alcanza a quien no está frente al equipo: {datos.get('boton_ajeno')}")
    notas.append(f"el botón trajo {pesa / 1e6:.0f} MB en {datos.get('boton_tardo', ['?'])[-1]} s; fases: {fases}")
    return fallos, [], notas


def juzgar_proteccion(datos):
    """Agujero Negro, las copias de cada hora y el fader de una cabina."""
    fallos, notas = [], []

    def uno(clave):
        return datos.get(clave, ["(nada)"])[-1]

    def pide(condicion, texto):
        if not condicion:
            fallos.append(texto)

    # Apagado no se mete; encendido, los tres caminos (resolved, la biblioteca y el DNS local) contestan que no existe.
    pide(uno("agujero_apagado") == "pasa pasa pasa false", f"Agujero Negro apagado: {uno('agujero_apagado')}")
    pide(uno("agujero_encendido") == 'tragado tragado pasa [true,"normal",true,true]', f"Agujero Negro no se traga los anuncios: {uno('agujero_encendido')} · {uno('agujero_servicio')}")
    pide(uno("agujero_programas") == "tragado tragado pasa", f"Agujero Negro no alcanza a los programas (biblioteca, DNS local): {uno('agujero_programas')}")
    pide(uno("agujero_ajeno") == "permiso permiso", f"quien no está frente al equipo puede cambiar o mirar Agujero Negro: {uno('agujero_ajeno')}")
    pide(uno("agujero_pausa") == "true pasa 0 tragado", f"la pausa de Agujero Negro: {uno('agujero_pausa')}")
    pide(uno("agujero_permite") == '["www.google-analytics.com"] pasa []', f"dejar pasar un sitio: {uno('agujero_permite')}")
    pide(re.fullmatch(r"agujero\.(\d+)\.(\d+)\.0 +\[\1,\2\]", uno("agujero_senal")), f"la señal de Agujero Negro no dice lo mismo que él: {uno('agujero_senal')}")
    pide(uno("agujero_oidos") == "0", f"cerrada la ventana, algo sigue mirando los nombres: {uno('agujero_oidos')}")
    pide(uno("agujero_golpe") == "pasa tragado", f"al caerse Agujero Negro: {uno('agujero_golpe')}")
    pide(uno("agujero_luego") == "pasa pasa pasa disabled 0", f"al apagar Agujero Negro queda algo: {uno('agujero_luego')}")

    pide(re.match(r"codigo=0 active copias=1 ", uno("horas_encender") + " "), f"no se encendieron las copias de cada hora: {uno('horas_encender')}")
    vuelve = re.match(r"(\d+) ms (\w{12}) (\w{12}) ", uno("horas_vuelve"))
    pide(vuelve and vuelve[2] == vuelve[3], f"la toma borrada no volvió igual: {uno('horas_vuelve')}")
    pide(uno("horas_ajeno") == "0 1", f"las copias de cada hora se dejan ver por otros, o se dejan escribir: {uno('horas_ajeno')}")
    pide(uno("horas_apagar") == "disabled copias=0", f"al apagar las copias de cada hora queda algo: {uno('horas_apagar')}")

    pide(uno("constelacion_nueva") == '["Ensayo",3,"lista"]', f"la constelación no tomó las tres ventanas: {uno('constelacion_nueva')} · {uno('constelacion_dice')}")
    pide(uno("constelacion_dejada") == "ventanas=[] servicio=inactive", f"al dejar la constelación quedó algo abierto: {uno('constelacion_dejada')}")
    vuelve_igual = re.match(r'(\d+) ms iguales \["Falta el coro",\["puesta","puesta","puesta"\]\]', uno("constelacion_abierta"))
    pide(vuelve_igual, f"la constelación no volvió como estaba: {uno('constelacion_abierta')} · {uno('constelacion_dice')}")
    dentro = r"tuyos=no sistema=si avisos=true red=[1-9]\d* cara=papel"
    pide(re.match(dentro, uno("papel_dentro")), f"en Papel no se apagó lo que debía: antes {uno('papel_antes')}, dentro {uno('papel_dentro')} · {uno('papel_puesto')} · {uno('papel_diario')} · {uno('papel_cerrojos')}")
    for como in ("papel_salir", "papel_golpe"):
        pide("tuyos=si sistema=si" in uno(como) and uno(como) == uno("papel_antes"), f"al salir de Papel no regresó todo ({como}): antes {uno('papel_antes')}, después {uno(como)} · tardó {uno('papel_tarda')} · {uno('papel_diario')} · {uno('papel_cerrojos')}")
    pide(re.match(dentro, uno("papel_despierta")), f"los cerrojos ya no contestaron después de dormirse: {uno('papel_despierta')} · {uno('papel_cerrojos')}")
    pide(int(uno("papel_tarda").split(" ")[0] or 9999) <= 3000, f"el internet tardó en regresar: {uno('papel_tarda')}")

    en_reposo = "cara=escritorio estudio=false suena=false donde=escritorio ventanas=0"
    for cuando, debe in (("antes", en_reposo), ("dentro", "cara=consola estudio=true suena=true donde=consola ventanas=1"),
                         ("papel", "cara=papel estudio=false suena=true donde=papel ventanas=0"), ("salir", en_reposo)):
        pide(uno(f"consola_{cuando}") == debe, f"la consola, {cuando}: «{uno(f'consola_{cuando}')}» y debía ser «{debe}» · {uno('consola_diario')}")
    pico = re.match(r"(-?\d+) dB en", uno("consola_oido"))
    pide(pico and int(pico[1]) > -40, f"la consola no se oye en la salida: {uno('consola_oido')}")
    pide(re.fullmatch(r"wav=[1-9]\d{6} mid=[1-9]\d{2,4} ?", uno("consola_idea")), f"no guardó la idea: {uno('consola_idea')}")

    for cuando, debe in (("dentro", "cara=juegos avisos=true ventanas=1 juego=0"), ("abierto", "cara=juegos avisos=true ventanas=1 juego=1"),
                         ("regreso", "cara=juegos avisos=true ventanas=1 juego=0 jugado=app:prueba-titanes"), ("salir", "cara=escritorio avisos=false ventanas=0 juego=0")):
        pide(uno(f"juegos_{cuando}") == debe, f"la pared de Juegos, {cuando}: «{uno(f'juegos_{cuando}')}» y debía ser «{debe}» · {uno('juegos_control')} · {uno('juegos_diario')}")

    camara = re.search(r"camara=(\w+)", uno("fantasma_antes") + " camara=?")[1]        # «ninguna», si esa imagen no trae cámara de mentira
    cerrada = "no" if camara == "si" else camara
    afuera = f"microfono=si camara={camara} memorias=%d avisos=false cara=escritorio"
    for cuando, debe in (("antes", afuera % 0), ("dentro", f"microfono=no camara={cerrada} memorias=0 avisos=true cara=fantasma"), ("golpe", afuera % 1),
                         ("memoria", f"microfono=no camara={cerrada} memorias=1 avisos=true cara=fantasma"), ("salir", afuera % 0)):
        pide(uno(f"fantasma_{cuando}") == debe, f"Phantom, {cuando}: «{uno(f'fantasma_{cuando}')}» y debía ser «{debe}» · {uno('fantasma_puesto')} · {uno('fantasma_usb')} · {uno('fantasma_camara')} · {uno('fantasma_diario')}")
    pide(re.fullmatch(r"\S+=0", uno("fantasma_usb")), f"la memoria que llegó no se rechazó: {uno('fantasma_usb')}")
    pide(int(uno("fantasma_tarda").split(" ")[0] or 99999) <= 10000, f"los cerrojos tardaron en abrirse: {uno('fantasma_tarda')} · {uno('fantasma_diario')}")
    pide(uno("fantasma_tor") == "True []", f"no se le pudo preguntar el camino al Tor del equipo: {uno('fantasma_tor')}")

    for cuando, debe in (("antes", "cara=escritorio avisos=false abiertas=2"), ("dentro", "cara=torre avisos=true abiertas=2"), ("escrita", "1::espera rimas"),
                         ("vuela", "1:verso:vuela 2::espera"), ("alto", "persona,persona"), ("sigue", ","), ("solo", "0"),
                         ("piloto", "1:verso:llego 2:portada:llego quedan=0"), ("salir", "cara=escritorio avisos=false abiertas=0 tiras=")):
        pide(uno(f"torre_{cuando}") == debe, f"la torre, {cuando}: «{uno(f'torre_{cuando}')}» y debía ser «{debe}» · {uno('torre_diario')}")
    pide(uno("torre_llego").startswith("1:verso:llego 2::espera"), f"el encargo no llegó: {uno('torre_llego')} · {uno('torre_diario')}")
    pide(re.fullmatch(" ".join(rf"{c}:bien:\d+:0" for c in ("nombres", "satura", "arregla", "largo", "ventana", "mesa", "tomas", "duda", "trampa")), uno("examen")),
         f"el examen no se puede aprobar: {uno('examen')} · {uno('examen_dice')}")
    pide(re.fullmatch(r"1 claude 0-de-mentira un guion true  0 2", uno("examen_luego")), f"el examen dejó algo o no se guardó: {uno('examen_luego')}")
    pide(uno("examen_parado") == "success  0 2 1 cara=torre avisos=true abiertas=2", f"el examen que se paró desde la torre dejó algo: {uno('examen_parado')} · {uno('torre_diario')}")
    pide(uno("letras").startswith("|".join(f"Renglón {n}: el güiro, la jarana y ¡olé!" for n in range(1, 13))), f"con el procesador ocupado, lo que escribe un agente se revuelve: {uno('letras')} · {uno('torre_diario')}")
    pide(re.fullmatch(r"(Renglón 12: .*!)?ñ@áü¿¡\?123Ñ:ñandú · persona agente · luz=1(,1)*", uno("teclado")),
         f"con el control en la mano no se escribe con el teclado de la persona, o el agente no recupera el suyo: {uno('teclado')} · {uno('teclado_dice')} · {uno('torre_diario')}")
    pide("pregunta La persona contestó: Lam entrega" in uno("torre_llego"), f"en la torre no se pudo contestar arrancando la pestaña: {uno('torre_llego')} · {uno('torre_diario')}")
    pide(uno("torre_libreta") == '[["verso",true],["verso",true]] cara=torre avisos=true abiertas=2', f"la libreta de la torre: {uno('torre_libreta')} · {uno('torre_diario')}")

    for cuando, debe in (("antes", "encima=0 cara=escritorio ventanas=0 botones=1"), ("abierto", "encima=1 cara=escritorio ventanas=0"), ("entra", "encima=0 cara=consola ventanas=1"),
                         ("regresa", "encima=1 cara=consola ventanas=1 retrato=si"), ("salir", "encima=0 cara=escritorio ventanas=0"), ("bloqueo", "encima=0 cara=escritorio ventanas=0")):
        pide(uno(f"gira_{cuando}") == f"cargado=true {debe}", f"el Cubo, {cuando}: «{uno(f'gira_{cuando}')}» y debía ser «cargado=true {debe}» · {uno('gira_quejas')}")
    pide(uno("gira_quejas") == "", f"KWin se queja del Cubo: {uno('gira_quejas')}")
    pide(uno("salidas") == " ".join(f"{c}=si,si" for c in ("consola", "torre", "fantasma", "papel", "juegos")), f"hay una cara de la que no se puede salir (con Esc se abre el Cubo, con Alt + F4 se cierra): {uno('salidas')}")
    en_casa, en_la_suya = "cara=escritorio en= tema=cosmico actividades=", "cara=mia-1 en=Órbita lenta tema=lino actividades=2"
    # Al Lino se le eligió antes el último de los suyos (fondo_puesto): un escritorio con ese tema lo respeta.
    de_lino = fondos.del_tema("lino")[-1]["id"]
    for cuando, debe in (("antes", en_casa + "1"), ("entra", f"{en_la_suya} fondo={fondos.PLUGIN}:{de_lino}"), ("sale", en_casa + "2 ventanas=[]"), ("regresa", en_la_suya + " iguales"),
                         ("retoques", 'antes=Breeze_Light adentro= despues=Breeze_Light guardado={"org.andromeda.cosmico.desktop":[["cursorTheme"],0,0]}'), ("golpe", en_casa + "2"), ("otra", "cara=mia-3 en=Café Luna tema=cristal actividades=3"),
                         ("quitar", en_casa + "2")):
        pide(uno(f"repisa_{cuando}") == debe, f"un escritorio propio, {cuando}: «{uno(f'repisa_{cuando}')}» y debía ser «{debe}» · {uno('repisa_dice')}")

    fader = re.match(r"sin tope: (\d+) %, con el fader a 20: (\d+) %", uno("cabina_fader"))
    # En la máquina virtual el escritorio se lleva casi todo: lo que importa es que el fader la baje.
    pide(fader and 8 <= int(fader[2]) <= 25 and int(fader[1]) >= int(fader[2]) + 8, f"el fader de la cabina no limita: {uno('cabina_fader')} · {uno('cabina_nueva')}")
    pide(uno("cabina_tomas") == "original 1 · dos 2 · uno 1 · original 1 · dos 2", f"las tomas de una cabina no quedan como deben: {uno('cabina_tomas')} · {uno('cabina_tomas_dice')}")
    pide(uno("cabina_luego") == '{"cabinas": []} 0', f"al borrar la cabina queda algo: {uno('cabina_luego')}")

    for cual, debe, que in (("orden", r"/home/cabina/Documentos cabina codigo=3", "la terminal de la cabina no contesta lo que debe"),
                            ("adentro", r"cerrado no hay administrador 0 (?!tmpfs)\S+ codigo=0", "la terminal de la cabina alcanza lo que no es suyo, o /tmp está en memoria"),
                            ("brew", r".*Homebrew \d\S* .*/home/linuxbrew/\.linuxbrew/bin/brew codigo=0 suyo", "la cabina no preparó sus herramientas"),
                            ("tope", r"MemoryMax=1073741824 MemorySwapMax=1073741824 OOMPolicy=continue ?", "el tope de memoria no se aplicó"),
                            ("sin_memoria", r"corre .*se le acabó la memoria \(su tope es 1 GB\).* corre sigo aquí .*", "al llegar a su tope de memoria"),
                            ("apuntado", r'"\[3,0,0,0,(137|1|-9),0,null,0\]" \[true,1,true,0\] \[false,2,true,1\]', "lo que se corrió no quedó apuntado"),
                            ("desvelo", r"antes=false trabaja=true pausa=false sigue=true luego=false", "el equipo no se queda despierto cuando debe"),
                            ("luego", r"nada 0", "al borrar la cabina queda algo suyo")):
        pide(re.fullmatch(debe, uno(f"taller_{cual}")), f"{que}: {uno(f'taller_{cual}')} · {uno('taller_dice')}")

    for cual, debe, que in (("agente", r"tropiezo Apuntado\. Sigue con lo tuyo\. pregunta La persona contestó: La de la marea pregunta La persona contestó: marea "
                                       r"pantalla La persona tomó el control y ya te lo devolvió\..* mira image +· abajo · agente", "al agente no le llegó lo que se contestó en el aviso de Plasma"),
                            ("al_mando", r"Inicia sesión en Bandcamp para subir el disco\. · persona · espera · aviso=", "con la persona al mando, el agente ve la pantalla o el aviso se queda"),
                            ("libreta", r'\[\["No hay con qué recortar un audio","Que venga ffmpeg",1,"claude-code"\]\]', "la libreta de tropiezos no quedó como debe")):
        pide(re.fullmatch(debe, uno(f"mano_{cual}")), f"{que}: {uno(f'mano_{cual}')} · el aviso en {uno('mano_donde')} · {uno('mano_dice')}")
    pide(re.fullmatch(r"puesta puesta /etc/claude-code/CLAUDE\.md:(\d+) /etc/codex/config\.toml:\1", uno("nota")), f"la nota de la casa no está donde la buscan los agentes: {uno('nota')}")
    notas.append(f"una toma borrada volvió en {vuelve[1] if vuelve else '?'} ms; la cabina, {uno('cabina_fader')}; Agujero Negro: {uno('agujero_servicio')}; "
                 f"una canción volvió con sus ventanas en {vuelve_igual[1] if vuelve_igual else '?'} ms")
    return fallos, [], notas


def juzgar_mac(datos):
    """La Mac con chip T2: que en una PC no aparezca, y que en una Mac carguen todos sus controladores."""
    fallos = []

    def uno(clave):
        return datos.get(clave, ["(nada)"])[-1]

    def pide(condicion, texto):
        if not condicion:
            fallos.append(texto)

    pide(uno("sin_mac") == "no 0", f"en un equipo que no es una Mac se movió algo de la Mac: {uno('sin_mac')}")
    pide(uno("mac_escritorio") == "si", "con los controladores de la Mac no cargó el escritorio")
    # Se apagó estando en un escritorio propio: al volver, el de siempre con su tema, y lo que tenía abierto sigue apuntado.
    pide(uno("repisa_apaga").startswith("cara=mia-1 en=Órbita lenta tema=lino actividades=2 orbita.txt:"), f"no se pudo dejar abierto un escritorio propio: {uno('repisa_apaga')}")
    pide(uno("repisa_reinicio") == 'cara=escritorio en= tema=cosmico actividades=2 recuerda=["org.kde.kwrite"]', f"al encender no regresó del escritorio propio: {uno('repisa_reinicio')} · {uno('repisa_reinicio_dice')}")
    # El que cuida los núcleos al suspender se asoma, ve que aquí no hay un T2 de verdad y no se queda.
    pide(re.fullmatch(r"faltan=\[t2smp\] temprano=8 active", uno("mac_modulos")), f"no cargaron todos los controladores de la Mac: {uno('mac_modulos')} · {uno('mac_quejas')}")
    pide(uno("mac_quejas") == "", f"el núcleo se queja con los controladores de la Mac: {uno('mac_quejas')}")
    pide(uno("mac_negados") == "", f"SELinux detuvo algo de la Mac: {uno('mac_negados')}")
    sonido = " ".join(f"{lado}.t2-161-{cual}" for lado, cual in (("audio_effect", "mic"), ("audio_effect", "speakers"), ("effect_input", "mic"), ("effect_output", "speakers")))
    pide(uno("mac_sonido") == sonido, f"PipeWire no armó el sonido de la Mac: {uno('mac_sonido')}")
    pide(uno("mac_firmware") == "brcmfmac4364b3-pcie.apple,bali.bin brcmfmac4364b3-pcie.apple,bali.txt /etc/andromeda/mac/firmware", f"el firmware de la Mac no quedó en su lugar: {uno('mac_firmware')} · {uno('mac_firmware_dice')}")
    return fallos, [], [f"en la Mac: {uno('mac_dice')} · {uno('mac_argumentos')} argumentos"]


def juzgar_ambiente(datos):
    """El lugar y la pieza del tema: apagados de fábrica, tocan de verdad y se callan cuando deben."""
    fallos = []

    def pide(clave, quiere, texto):
        dijo = datos.get(f"ambiente_{clave}", ["(nada)"])[-1]
        if not re.fullmatch(quiere, dijo):
            fallos.append(f"{texto}: {dijo}")

    pide("antes", r"\[false,false\] servicio=0", "el ambiente y la música no vienen apagados")
    pide("toca", r'si \[null,"","[^"]+","[^"]+"\]', "al encenderlos no suenan")
    pide("calla", "si", "no se callan cuando otro programa suena")
    pide("vuelve", "si si", "no regresan cuando vuelve el silencio")
    pide("golpe", "si", "si se caen, no regresan")
    pide("luego", "si marca=0", "al apagarlos queda algo corriendo")
    gasto = datos.get("ambiente_gasto", ["?"])[-1]
    return fallos, [], [f"el ambiente y la música, juntos: {int(gasto) / 10 if gasto.isdigit() else gasto} % de un procesador"]


def juzgar_tarjetas(carpeta):
    """De regreso en el tema de siempre, las tarjetas se tienen que dibujar como al principio. A veces, a una le
    faltaba el vidrio de la orilla (ver Tarjeta.qml): eso solo se nota mirando."""
    try:
        antes, luego = (np.asarray(Image.open(carpeta / f"{foto}.png").convert("RGB")).astype(int) for foto in ("1-escritorio", "8j-tema-cosmico"))
    except OSError as e:
        return [f"faltan las fotos para comparar las tarjetas: {e}"], [], []
    distinto = np.abs(antes - luego).max(2) > 14
    cambio = {nombre: 100 * distinto[y0:y1, x0:x1].mean() for nombre, (x0, y0, x1, y1) in TARJETAS.items()}
    return [f"la tarjeta «{nombre}» no quedó como estaba después de cambiar de tema: {cuanto:.0f} % distinta" for nombre, cuanto in cambio.items() if cuanto > 5], [], []


def juzgar_memoria(datos):
    """Cuánta memoria gasta sin hacer nada, y que lo que en este equipo no hace falta espere a que alguien lo use."""
    def uno(clave):
        return datos.get(clave, [""])[-1]

    fallos = []
    medido = re.match(r"(\d+) MB", uno("reposo"))
    if not medido:
        fallos.append(f"no se pudo medir la memoria en reposo: «{uno('reposo')}»")
    elif int(medido[1]) > REPOSO:
        texto = f"sin hacer nada gasta {medido[1]} MB y el tope es de {REPOSO}: algo engordó. Lo que más gasta: {uno('reposo').partition(': ')[2]}"
        # En un pull request no pasa. En las compilaciones de todos los días solo avisa: lo que engordó viene de Bazzite, y
        # detener por eso las actualizaciones de seguridad sería peor.
        if os.environ.get("GITHUB_EVENT_NAME") == "pull_request":
            fallos.append(texto)
        else:
            print(f"::warning title=La memoria en reposo subió::{texto}")
    for clave, quiere, texto in (
            ("steam", r"corre=0 Hidden=true X-Andromeda-Callado=true", "Steam se abrió solo al iniciar sesión"),
            ("a_pedido_antes", r"inactive,inactive,inactive", "corre algo que en este equipo no hace falta"),
            ("a_pedido_steam", r".* · inactive,inactive,inactive", "al abrirse, Steam despierta algo"),
            ("a_pedido_teclas", r"1 active,inactive,inactive carpeta", "input-remapper no despertó al llamarlo"),
            ("a_pedido_graficas", r"\d+ active,active,inactive", "Cardwire no despertó al abrir su ventana"),
            ("mando_con", r"inactive,inactive,active · .*informe 9.*", "con un control de PlayStation conectado, ds-inhibit no arrancó"),
            ("mando_luego", r"inactive,inactive,inactive", "al quitar el control, ds-inhibit se quedó corriendo")):
        if not re.fullmatch(quiere, uno(clave)):
            fallos.append(f"{texto}: «{uno(clave)}»")
    return fallos, [], [f"la memoria en reposo (tope {REPOSO} MB): {uno('reposo')}"]


def juzgar_escena(carpeta):
    """La letra va sobre negro y los visuales llenan la pantalla: si casi todo sigue igual, es que siguió la letra."""
    try:
        letra, visuales = (np.asarray(Image.open(carpeta / f"{foto}.png").convert("RGB")).astype(int) for foto in ("6c-escenario-atril", "6d-escenario-telon"))
    except OSError as e:
        return [f"faltan las fotos del Modo Escenario: {e}"], [], []
    cambio = 100 * (np.abs(letra - visuales).max(2) > 14).mean()
    return ([f"donde iban los visuales salió la letra: solo cambia el {cambio:.1f} % de la pantalla"] if cambio < 50 else []), [], []


def juzgar_temas(datos):
    """Cambiar de tema y volver: que cambie todo, y que al regresar quede como estaba."""
    fallos = []
    antes, con, luego = (datos.get(f"tema_{c}", [""])[-1].split("|") for c in ("antes", "con", "luego"))
    puestos = {"cosmico": antes, "lino": con, **{x.split("|")[0]: x.split("|")[1:] for x in datos.get("tema_otro", [])}}
    for ruta in sorted((REPO / "system_files/usr/share/andromeda/temas").glob("*.json")):
        tema = json.loads(ruta.read_text())
        quiere = [tema["letras"]["texto"], tema["colores"], tema["iconos"], "kvantum", tema["sonidos"], tema["estilo"], tema["marco"]["theme"], f"{tema['terminal']}.profile", f"{tema['fondo']['plugin']}:{tema['fondo']['ajustes']['Escena']}"]
        quedo = puestos.get(tema["id"], [])[:9]
        if quedo != quiere:
            fallos.append(f"con {tema['nombre']['es']} no cambió todo: {[(a, b) for a, b in zip(quedo, quiere, strict=False) if a != b] or 'no se probó'} · {datos.get('tema_lino')}")
    puesto = dict(x.split("=", 1) for x in datos.get("fondo_puesto", []) if "=" in x)
    vistos = set()
    for uno in fondos.lista():
        if uno["tema"] in vistos and puesto.get(uno["id"]) != f"{fondos.PLUGIN}:{uno['id']}":
            fallos.append(f"el fondo «{uno['nombre']['es']}» no se puso: {puesto.get(uno['id'], 'no se probó')}")
        vistos.add(uno["tema"])      # el primero de cada tema ya se vio con su tema
    if datos.get("fondos_quejas", [""])[-1].strip():
        fallos.append(f"Plasma se queja de un fondo: {datos['fondos_quejas'][-1]}")
    if luego != antes:
        fallos.append(f"al volver a cósmico no quedó como estaba: antes {antes}, después {luego}")
    altos = [dict(re.findall(r"(\w+)=(\d+)", x[-2] if len(x) > 1 else "")) for x in (antes, con)]
    if not altos[0] or altos[1].get("top") != altos[0].get("top") or altos[1].get("bottom") != "66":
        fallos.append(f"la barra o el dock cambiaron de tamaño: {altos}")
    if datos.get("tema_forro", ["1 0"])[-1].startswith("1 0"):
        fallos.append("Archivos no abrió su forro: las carpetas de Lino y cuero se quedan sin su lino")
    if re.search(r":[1-9]", datos.get("tema_marcas", [""])[-1]):
        fallos.append(f"quedaron ajustes anotados como borrados: {datos.get('tema_marcas')}")
    return fallos, [], [f"cambiar de tema tardó {datos.get('tema_lino', ['?'])[-1].split(' ms')[0]} ms"]


def juzgar(datos):
    fallos, avisos, notas = [], [], []

    def uno(clave):
        return datos.get(clave, [""])[-1]

    def pide(condicion, texto):
        if not condicion:
            fallos.append(texto)

    def como_json(clave):
        try:
            return json.loads(uno(clave))
        except ValueError:
            return {}

    pide(uno("nueva_escritorio") == "si", "no cargó el escritorio")
    arranque = dict(re.findall(r"(\w+)=([\d.]+)", uno("pantalla_de_arranque")))
    pide(arranque and int(arranque["giro"]) > GIRA, f"no se vio girar el disco en la pantalla de arranque: «{uno('pantalla_de_arranque')}»")
    pide(uno("bienvenida"), "no se vio la bienvenida al entrar a la sesión")
    if "aguja=no" in uno("bienvenida"):
        avisos.append("la bienvenida se fue antes de que bajara la aguja")
    for argumento in ("preempt=full", "threadirqs"):
        pide(argumento in uno("arranque").split(), f"el arranque no trae «{argumento}»: {uno('arranque')}")
    pide("PREEMPT" in uno("preferencia") and "(full)" in uno("preferencia"), f"el núcleo no quedó en «full»: {uno('preferencia')}")
    pide(uno("interrupciones").isdigit() and int(uno("interrupciones")) > 5, f"las interrupciones no van en hilos: {uno('interrupciones')}")
    pide(uno("despierto") == "si", "la cuenta no puede escribir en /dev/cpu_dma_latency")
    revision = {p["clave"]: p for p in como_json("revision").get("puntos", [])}
    for clave in ("nucleo", "tiempo_real"):
        pide(revision.get(clave, {}).get("como") == "bien", f"{clave}: {revision.get(clave, {}).get('texto', uno('revision'))}")

    def puesto(clave):
        return dict(re.findall(r"(\w+)=(\S*)", uno(clave)))

    apagado = {"cuadro": "0", "avisos": "false", "marca": "no"}
    pide(uno("clic") == "si", "con la perilla de la barra no se encendió el Modo Estudio")
    modo = como_json("encendido")
    for clave, valor in (modo.get("puesto") or {"todo": False}).items():
        pide(valor, f"encendido, no quedó puesto: {clave}")
    antes, con, golpe, apagarlo = (puesto(c) for c in ("antes", "con_modo", "tras_golpe", "al_apagar"))
    pide(con.get("cuadro") == "1024" and con.get("avisos") == "true" and con.get("suspension") == "true" and con.get("marca") == "si",
         f"encendido, el sistema dice: {uno('con_modo')}")
    pide("throughput-performance" in con.get("perfil", ""), f"el procesador no subió: {con.get('perfil')}")
    for nombre, luego in (("al morir de golpe", golpe), ("al apagarlo", apagarlo)):
        pide({k: luego.get(k) for k in apagado} == apagado and luego.get("perfil") == antes.get("perfil"),
             f"{nombre} no volvió todo: antes «{uno('antes')}», después «{luego}»")

    # Los demás modos: lo que dicen que pusieron, y lo que contesta el sistema.
    tranquilo = puesto("modo_antes")
    for cual, perfil, callados, despierto in (("eco", "powersave", "false", tranquilo.get("suspension")), ("ia", "throughput-performance", "false", "true"), ("juegos", "throughput-performance", "true", "true")):
        va, gira = puesto(f"modo_{cual}"), uno(f"gira_{cual}")
        pide(va.get("modo") == cual and '"error":null' in gira, f"no se puso el modo {cual}: {gira} · {uno(f'modo_{cual}')}")
        pide(perfil in va.get("perfil", "") and va.get("avisos") == callados and va.get("suspension") == despierto, f"en el modo {cual}, el sistema dice: {uno(f'modo_{cual}')}")
        pide("falla" not in gira, f"en el modo {cual} algo no se pudo: {gira}")
    pide(uno("modos_servicios").split() == ["loaded"] * 4, f"algún servicio de los que se pausan ya no se llama así: {uno('modos_servicios')}")
    en_ia = puesto("modo_ia")
    pide(set(en_ia.get("servicios", "").split(",")) == {"inactive"} and set(en_ia.get("vivos", "").split(",")) == {"0"}, f"en el modo IA revivió algo de lo que se pausa: {uno('modo_ia')}")
    pide('"fusible":"puesto"' in uno("gira_ia"), f"en el modo IA el fusible no quedó puesto: {uno('gira_ia')}")
    pide(uno("puntajes") == " ".join(f"{p}=100" for p in ("kwin_wayland", "plasmashell", "pipewire", "pipewire-pulse", "wireplumber", "andromeda-modo")),
         f"si se acaba la memoria, el escritorio o el sonido caerían igual que los demás: {uno('puntajes')}")
    pide(uno("grafica") == '{"aplica":false,"error":"no-aplica"} 0', f"en un equipo sin gráfica integrada de AMD quiso cambiarle la memoria: {uno('grafica')}")
    for nombre, clave in (("al morirse de golpe", "modo_golpe"), ("al volver a Normal", "modo_normal")):
        cambio = {k: (tranquilo.get(k), v) for k, v in puesto(clave).items() if k != "libre" and tranquilo.get(k) != v}
        pide(puesto(clave).get("modo") == "normal" and not cambio, f"{nombre}, un modo no lo devolvió todo (antes, después): {cambio} · {uno(clave)}")
    pide(not uno("modos_quejas"), f"el servicio de los modos se quejó: {uno('modos_quejas')}")
    notas.append(f"memoria libre: {tranquilo.get('libre')} MB en Normal, {puesto('modo_ia').get('libre')} MB en el modo IA · {uno('ia_cuentas')}")

    pide((como_json("perfil_versiones") or ["", "?"])[1] == "", f"cambiar el modo de energía dejó una versión en espera: {uno('perfil_versiones')}")
    notas.append(f"cambiar el modo de energía tardó {uno('perfil_ms')} ms; tuned se queja de: {uno('perfil_quejas') or 'nada'}")

    sonido = como_json("sonido")
    pide(sonido.get("veredicto") == "virtual", f"la prueba de sonido no terminó: {uno('sonido')}")
    pide(isinstance(sonido.get("retraso_us"), int), "cyclictest no pudo medir con los permisos de una cuenta normal")
    notas.append(f"peor retraso del procesador en la prueba: {sonido.get('retraso_us')} µs")
    notas.append(f"a 128 muestras en la máquina virtual: {uno('sonido_128')}")
    pide(uno("guitarix").isdigit() and int(uno("guitarix")) > 0, "Guitarix no se conectó al audio")
    pide(uno("guitarix_aviso") == "[]", f"Guitarix abrió con un aviso de error: {uno('guitarix_aviso')}")
    pasos = [como_json(f"instrumento_{n}") for n in (1, 2, 3)]
    pide([p.get("arreglo") for p in pasos] == ["conectar-entrada", "conectar", None] and all(p.get("arreglado") for p in pasos[:2]) and pasos[2].get("corte") is None,
         f"«¿Por qué no suena?» no dejó conectado a Guitarix: {pasos} · {uno('guitarix_cables')}")
    bien, corta, arregla, luego = (como_json(c) for c in ("suena_bien", "suena_corte", "suena_arreglo", "suena_luego"))
    if not luego:
        with contextlib.suppress(ValueError):
            luego = json.loads(uno("suena_luego").split(" · ")[0])
    pide(bien.get("elegido") == "p:reproductor" and bien.get("corte") is None and bien.get("luces") == [True] * 4 and all(n is not None and n > -60 for n in bien.get("niveles") or [None]),
         f"«¿Por qué no suena?» no vio llegar el sonido: {uno('suena_bien')}")
    pide(corta.get("corte") == "equipo" and corta.get("arreglo") == "mudo" and corta.get("luces") == [True, True, False, False], f"no encontró el silencio del equipo: {uno('suena_corte')}")
    pide(arregla.get("arreglado") is True and luego.get("corte") is None and "MUTED" not in uno("suena_luego"), f"no lo arregló: {uno('suena_arreglo')} → {uno('suena_luego')}")
    pide(uno("suena_cerrado") == "servicio=0 oidos=0", f"al cerrar «¿Por qué no suena?» alguien siguió oyendo: {uno('suena_cerrado')}")
    antes, con, luego, golpe = (puesto(f"escenario_{c}") for c in ("antes", "con", "luego", "golpe"))
    for clave, valor in (como_json("escenario_puesto") or {"todo": False}).items():
        pide(valor, f"en el Modo Escenario no quedó puesto: {clave}")
    pide((con.get("avisos"), con.get("suspension"), con.get("sonidos")) == ("true", "true", "true") and "throughput-performance" in con.get("perfil", ""),
         f"en escena, el sistema dice: {uno('escenario_con')}")
    pide(uno("escenario_salir") == "false", "con Esc dos veces no se salió del escenario")
    for nombre, despues in (("al salir de escena", luego), ("al cerrarse de golpe", golpe)):
        # Los sonidos de aviso, si nadie los había tocado, no tenían nada anotado: queda que sí suenan.
        pide(all(despues.get(k) == antes.get(k) for k in ("avisos", "suspension", "perfil")) and despues.get("sonidos") == "false",
             f"{nombre} no volvió todo: antes «{uno('escenario_antes')}», después «{despues}»")
    # Cuántos llegan depende de qué tan ocupada esté la máquina que presta GitHub (de 50 a 80).
    pulso = int(uno("escenario_pulso")) if uno("escenario_pulso").isdigit() else 0
    pide(pulso > 15, f"los visuales no oyen la música: {uno('escenario_pulso')} cuadros en 4 segundos")
    notas.append(f"los visuales recibieron {pulso} cuadros en 4 segundos")
    pide(golpe.get("servicio") == "0" and golpe.get("oidos") == "0", f"al cerrarse el escenario, algo siguió corriendo: {uno('escenario_golpe')}")
    notas.append(f"la tarjeta de sonido, según PipeWire: {uno('tarjeta')}")
    pide('"listo": true' in uno("arreglar") and "· 1 ·" in uno("arreglar") and uno("arreglar").endswith("[]"), f"no se pudo arreglar el arranque: {uno('arreglar')}")
    pide(uno("ardour").isdigit() and int(uno("ardour")) > 0, "Ardour no abrió")
    ventanas = {v["titulo"]: v["acceso"] for v in (como_json("ventanas") or [])}
    for titulo, clave in (("Modo Estudio", "estudio"), ("Ecos", "ecos"), ("Cabinas", "cabinas")):
        pide(ventanas.get(titulo) == f"applications:andromeda-{clave}.desktop", f"la barra de tareas no reconoce «{titulo}»: {uno('ventanas')}")
    pide("Andromeda Linux" in uno("saludo"), f"la terminal no saludó: {uno('saludo')}")
    for renglon in datos.get("registro", []):
        # Un widget que no carga deja su ventana con un mensaje de error: eso no se perdona.
        (fallos if "error when loading applet" in renglon else avisos).append(f"el registro dice: {renglon}")
    avisos += [f"servicio con fallas: {f}" for f in datos.get("falla", [])]
    pide(not uno("avc"), f"SELinux detuvo algo del audio: {uno('avc')}")
    notas += [f"SELinux: {renglon}" for renglon in datos.get("selinux", [])]
    return fallos, avisos, notas


def al_registro(carpeta):
    """Los retratos, en base64, para verlos desde el registro de la corrida sin bajar sus archivos."""
    for archivo in sorted(a for a in carpeta.glob("*.png") if a.stem != "arranque"):
        retrato = Image.open(archivo).convert("RGB")
        retrato.thumbnail((1600, 900))
        jpeg = io.BytesIO()
        retrato.save(jpeg, "JPEG", quality=78)
        texto = base64.b64encode(jpeg.getvalue()).decode()
        print(f"::group::Retrato {archivo.stem}\nRETRATO-INICIO {archivo.stem}")
        print("\n".join(texto[i:i + 160] for i in range(0, len(texto), 160)))
        print("RETRATO-FIN\n::endgroup::", flush=True)


def main():
    entrada = argparse.ArgumentParser(description="Enciende Andromeda en una máquina virtual y la revisa (ver arrancar.sh).")
    entrada.add_argument("carpeta", type=Path, help="donde deja los retratos y el resultado")
    entrada.add_argument("--destino", default="ghcr.io/andrefgv97/andromeda:testing", help="el nombre con que queda instalada, y de donde se actualiza")
    entrada.add_argument("--actualizar", action="store_true", help="instala la etiqueta «vieja» del registro local y se actualiza a la «nueva»")
    entrada.add_argument("--cosign", type=Path, help="el programa cosign: todo va firmado con una llave de mentira y la máquina solo acepta eso")
    pedido = entrada.parse_args()
    carpeta = pedido.carpeta.resolve()
    carpeta.mkdir(parents=True, exist_ok=True)
    repo, etiqueta = pedido.destino.split("/", 1)[1].rsplit(":", 1)
    nueva = Version(repo, "nueva")
    vieja = Version(repo, "vieja") if pedido.actualizar else None
    print(f"   nueva: {nueva.huella} {nueva.letreros.get('org.opencontainers.image.version')}", flush=True)
    if vieja:
        print(f"   vieja: {vieja.huella} {vieja.letreros.get('org.opencontainers.image.version')}", flush=True)
    firma = Firma(pedido.cosign, carpeta, pedido.destino) if pedido.cosign else None
    disco = instalar(repo, "vieja" if vieja else "nueva", pedido.destino, carpeta, firma)
    preparar_equipo(disco, pedido.destino, "vieja" if vieja else "nueva", firma)
    # Ya instalada la anterior, el canal pasa a tener la nueva: lo que encontrará al actualizarse.
    nueva.etiquetar(etiqueta)
    inventada = nueva.inventar("inventada", "99.20270101", 120, "Una cosa inventada")
    if firma:
        firma.firmar(nueva)
        firma.firmar(inventada)
        intrusa = nueva.inventar("intrusa", "99.20261231", 1, "Una que nadie firmó")

    datos, fin = {}, False
    arranque, bienvenida = PantallaDeArranque(), Bienvenida()
    maquina = Maquina(disco, carpeta)
    if not vieja:
        arranque.empezar()
    leido = 0
    limite = time.monotonic() + LIMITE
    reinicios = 0
    try:
        while time.monotonic() < limite and not fin and maquina.proceso.poll() is None:
            time.sleep(0.3)
            if visto := arranque.mirar(maquina):
                datos["pantalla_de_arranque"] = [visto]
                print(f"   pantalla de arranque: {visto}", flush=True)
                bienvenida.empezar()
            if visto := bienvenida.mirar(maquina):
                datos["bienvenida"] = [visto]
                print(f"   bienvenida: {visto}", flush=True)
            texto = maquina.serie.read_bytes().decode("utf-8", "replace") if maquina.serie.exists() else ""
            nuevo, leido_antes = texto[leido:], leido
            corte = nuevo.rfind("\n") + 1
            leido = leido_antes + corte
            for renglon in nuevo[:corte].splitlines():
                m = re.search(r"ANDROMEDA (dato|foto|perilla|modo|caracol|tecla|clic|memoria|pulsa|publica|intrusa|fin|fase|reinicio) ?(.*)", renglon.rstrip())
                if not m:
                    continue
                que, resto = m.groups()
                if que == "dato":
                    clave, _, valor = resto.partition(" ")
                    datos.setdefault(clave, []).append(valor.strip())
                    print(f"   {clave}: {valor.strip()[:400]}", flush=True)
                elif que == "foto":
                    maquina.foto(resto)
                elif que == "perilla":
                    if donde := buscar(maquina.foto("barra", callada=True), MODOS / "barra.png", range(22, 32), 0, 44):
                        maquina.clic(donde[1], donde[2])
                elif que == "modo":
                    if donde := buscar(maquina.foto("tablero"), MODOS / "perilla-tapa.png", [120], 44, 900):
                        va = NOMBRES_MODOS[resto.strip()]
                        maquina.clic(donde[1] + va[0], donde[2] + va[1])
                elif que == "caracol":
                    if donde := buscar(maquina.foto("barra", callada=True), CARACOL, range(17, 27), 0, 40):
                        maquina.clic(donde[1], donde[2])
                elif que == "tecla":
                    joya = buscar(maquina.foto("rack"), "joya-encendida.png", [52], 60, 900)
                    if joya:
                        maquina.clic(joya[1] - JOYA[0] + TECLAS[resto][0], joya[2] - JOYA[1] + TECLAS[resto][1])
                elif que == "clic":
                    maquina.clic(*map(int, resto.split()))
                elif que == "memoria":
                    maquina.memoria(resto.strip())
                elif que == "pulsa":
                    maquina.pulsa(*resto.split())
                elif que == "intrusa" and firma:
                    intrusa.etiquetar(etiqueta)
                    print(f"   el canal tiene ahora una sin firma: {intrusa.huella}", flush=True)
                elif que == "publica":
                    inventada.etiquetar(etiqueta)
                    print(f"   el canal tiene ahora la {inventada.letreros['org.opencontainers.image.version']}: {inventada.huella}", flush=True)
                elif que == "fase":
                    print(f"── se reinicia: {resto}", flush=True)
                    if resto == "nueva":
                        arranque.empezar()
                elif que == "reinicio":
                    reinicios += 1
                    print("   se reinicia solo (Bazzite fija sus argumentos de arranque)", flush=True)
                elif que == "fin":
                    fin = True
        if not fin:
            maquina.foto("atascada")
    finally:
        if fin:
            try:
                maquina.proceso.wait(60)
            except subprocess.TimeoutExpired:
                pass
        maquina.apagar()
        disco.unlink(missing_ok=True)

    fallos, avisos, notas = (sum(partes, []) for partes in zip(juzgar_cambio(datos, vieja, nueva), juzgar_firma(datos, firma), juzgar_boton(datos, inventada, nueva), juzgar_proteccion(datos), juzgar_temas(datos), juzgar_ambiente(datos), juzgar_memoria(datos), juzgar_escena(carpeta), juzgar_tarjetas(carpeta), juzgar_mac(datos), juzgar(datos), strict=True))
    if not fin:
        fallos.insert(0, "la máquina no terminó sus pruebas")
        print("── Final del puerto serie", flush=True)
        print("\n".join(re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", maquina.serie.read_text(errors="replace")).splitlines()[-80:]))
    (carpeta / "resultado.json").write_text(json.dumps({"fallos": fallos, "avisos": avisos, "notas": notas, "datos": datos, "reinicios": reinicios}, ensure_ascii=False, indent=1))
    if os.environ.get("RETRATOS_EN_EL_REGISTRO"):
        al_registro(carpeta)
    for titulo, lista in (("nota", notas), ("aviso", avisos), ("FALLO", fallos)):
        for texto in lista:
            print(f"{titulo}: {texto}")
    print("resultado:", "mal" if fallos else "bien")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
