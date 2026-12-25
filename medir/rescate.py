#!/usr/bin/env python3
"""¿Se sigue viendo la pantalla de texto del instalador con systemd.tty.term.console=dumb?

    rescate.py ISO CARPETA

El instalador de Fedora muestra su modo de rescate y su modo de texto con tmux en la primera
pantalla, y ese servicio copia el TERM de PID 1 (PassEnvironment=TERM). Con «dumb», tmux no abre.
Enciende cada caso una vez, retrata la pantalla y lee su texto (/dev/vcs1) desde dentro.

Es una comprobación de una sola vez: no forma parte de Andromeda.
"""
import base64
import io
import json
import lzma
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image

ARGUMENTO = "systemd.tty.term.console=dumb"
UNIDAD = """[Unit]
Description=Lee la primera pantalla
DefaultDependencies=no
After=sysinit.target

[Service]
Type=simple
ExecStart=/bin/sh -c 'exec >/dev/ttyS1 2>&1; for n in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18; do sleep 5; [ -e /etc/initrd-release ] && continue; echo "=== LECTURA $n activa=$(cat /sys/class/tty/tty0/active) columnas=$(stty -F /dev/tty1 size)"; fold -w "$(stty -F /dev/tty1 size | cut -d" " -f2)" /dev/vcs1 | grep -v "^ *$" | head -n 40; echo; echo "--- servicio"; systemctl show anaconda-tmux@tty1.service -p ActiveState,SubState,NRestarts,Result,PassEnvironment,DropInPaths; echo "--- TERM de tmux: $(for p in $(pidof tmux) "$(pidof tmux: client)"; do tr "\\\\0" "\\\\n" </proc/$p/environ 2>/dev/null | grep ^TERM=; done | sort | uniq -c | tr "\\\\n" ";")"; journalctl -b -u anaconda-tmux@tty1.service --no-pager -o cat 2>/dev/null | sort | uniq -c | sort -rn | head -n 6; echo "--- TERM de PID 1: $(tr "\\\\0" "\\\\n" </proc/1/environ | grep ^TERM=)"; done; echo "=== FIN"'
"""
PEDIDO = "[Unit]\nWants=lee-pantalla.service\n"
CURA = {"etc/systemd/system/anaconda-tmux@.service.d/10-andromeda.conf": "[Service]\nPassEnvironment=\n"}


def credencial(nombre, texto):
    return ["-smbios", f"type=11,value=io.systemd.credential.binary:{nombre}={base64.b64encode(texto.encode()).decode()}"]


def cpio(archivos):
    """Un cpio «newc» con esos archivos y sus carpetas."""
    salida, numero = io.BytesIO(), [1]

    def pone(nombre, modo, datos=b""):
        cab = [numero[0], modo, 0, 0, 1, 0, len(datos), 0, 0, 0, 0, len(nombre) + 1, 0]
        numero[0] += 1
        salida.write(b"070701" + b"".join(b"%08x" % c for c in cab) + nombre.encode() + b"\0")
        salida.write(b"\0" * (-salida.tell() % 4) + datos)
        salida.write(b"\0" * (-salida.tell() % 4))

    hechas = set()
    for ruta, texto in archivos.items():
        partes = ruta.split("/")
        for i in range(1, len(partes)):
            carpeta = "/".join(partes[:i])
            if carpeta not in hechas:
                hechas.add(carpeta)
                pone(carpeta, 0o40755)
        pone(ruta, 0o100644, texto.encode())
    pone("TRAILER!!!", 0)
    salida.write(b"\0" * (-salida.tell() % 512))
    return salida.getvalue()


class QMP:
    def __init__(self, ruta):
        self.s = socket.socket(socket.AF_UNIX)
        for _ in range(200):
            try:
                self.s.connect(str(ruta))
                break
            except OSError:
                time.sleep(0.05)
        self.f = self.s.makefile("rw")
        self.f.readline()
        self.orden("qmp_capabilities")

    def orden(self, nombre, **argumentos):
        self.f.write(json.dumps({"execute": nombre, "arguments": argumentos}) + "\n")
        self.f.flush()
        while True:
            r = json.loads(self.f.readline())
            if "return" in r or "error" in r:
                return r


def principal():
    iso, carpeta = Path(sys.argv[1]), Path(sys.argv[2])
    carpeta.mkdir(parents=True, exist_ok=True)
    subprocess.run(["xorriso", "-osirrox", "on", "-indev", iso, "-extract", "/images/pxeboot/vmlinuz", carpeta / "vmlinuz", "-extract", "/images/pxeboot/initrd.img",
                    carpeta / "initrd.img", "-extract", "/EFI/BOOT/grub.cfg", carpeta / "grub.cfg"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for f in ("vmlinuz", "initrd.img", "grub.cfg"):
        (carpeta / f).chmod(0o644)
    crudo = (carpeta / "initrd.img").read_bytes()
    if crudo.startswith(b"\xfd7zXZ"):
        d = lzma.LZMADecompressor()
        abierto = d.decompress(crudo)
        crudo = abierto + b"\0" * (-len(abierto) % 512) + d.unused_data.lstrip(b"\0")
    crudo += b"\0" * (-len(crudo) % 512)
    (carpeta / "initrd.img").write_bytes(crudo)
    (carpeta / "initrd-cura.img").write_bytes(crudo + cpio({"updates/" + r: t for r, t in CURA.items()}))
    menu = (carpeta / "grub.cfg").read_text()

    def entrada(titulo):
        return re.search(r"menuentry '" + titulo + r"'.*?\n\s*linux\S*\s+\S+\s+(.*?)\n", menu, re.S)[1].strip()

    rescate, instalar = entrada("Rescatar un sistema instalado"), entrada("Instalar Andromeda Linux")
    casos = [("rescate-sin", rescate, "initrd.img"), ("rescate-con", rescate + " " + ARGUMENTO, "initrd.img"), ("rescate-cura", rescate + " " + ARGUMENTO, "initrd-cura.img"),
             ("texto-sin", instalar + " inst.text", "initrd.img"), ("texto-con", instalar + " inst.text " + ARGUMENTO, "initrd.img"), ("texto-cura", instalar + " inst.text " + ARGUMENTO, "initrd-cura.img")]
    ovmf = Path("/usr/share/OVMF")
    codigo = next(f for f in (ovmf / "OVMF_CODE_4M.fd", ovmf / "OVMF_CODE.fd") if f.is_file())
    retratos = {}
    for nombre, argumentos, inicio in casos:
        aqui = carpeta / nombre
        aqui.mkdir(exist_ok=True)
        shutil.copy(str(codigo).replace("CODE", "VARS"), aqui / "vars.fd")
        lectura = aqui / "lectura.log"
        lectura.touch()
        orden = ["qemu-system-x86_64", "-machine", "q35,accel=kvm", "-cpu", "host", "-smp", "4", "-m", "4096", "-display", "none", "-vga", "none",
                 "-device", "virtio-vga,xres=1280,yres=800", "-nic", "none", "-device", "virtio-rng-pci",
                 "-drive", f"if=pflash,format=raw,readonly=on,file={codigo}", "-drive", f"if=pflash,format=raw,file={aqui}/vars.fd",
                 "-kernel", str(carpeta / "vmlinuz"), "-initrd", str(carpeta / inicio), "-append", argumentos,
                 "-drive", f"if=none,id=iso,format=raw,readonly=on,file={iso}", "-device", "virtio-blk-pci,drive=iso", "-serial", "null",
                 "-serial", f"file:{lectura}", "-qmp", f"unix:{aqui}/qmp,server=on,wait=off",
                 *credencial("systemd.extra-unit.lee-pantalla.service", UNIDAD), *credencial("systemd.unit-dropin.sysinit.target", PEDIDO)]
        print(f"\n══════ {nombre}: {argumentos}", flush=True)
        with (aqui / "qemu.log").open("wb") as registro:
            p = subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=registro, stderr=subprocess.STDOUT)
        try:
            qmp, t0 = QMP(aqui / "qmp"), time.monotonic()
            for t in (55, 75, 95):
                while time.monotonic() - t0 < t and p.poll() is None:
                    time.sleep(0.5)
                if p.poll() is not None:
                    print("se apagó:", (aqui / "qemu.log").read_text(errors="replace")[-400:])
                    break
                foto = aqui / f"{t}.png"
                qmp.orden("screendump", filename=str(foto), format="png")
                retratos[f"{nombre}-{t}"] = Image.open(foto).convert("RGB")
        finally:
            if p.poll() is None:
                p.kill()
            p.wait()
        lecturas = lectura.read_text(errors="replace").replace("\r", "").split("=== LECTURA ")
        print(f"{len(lecturas) - 1} lecturas; la última:\n" + lecturas[-1][:5000], flush=True)
    for nombre, imagen in retratos.items():
        tira = io.BytesIO()
        imagen.save(tira, "WEBP", quality=82)
        letras = base64.b64encode(tira.getvalue()).decode()
        print(f"RETRATO-INICIO {nombre}")
        for i in range(0, len(letras), 3000):
            print(letras[i:i + 3000])
        print("RETRATO-FIN", flush=True)


principal()
