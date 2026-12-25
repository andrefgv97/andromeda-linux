#!/usr/bin/env python3
"""Cuenta cuántos arranques se quedan quietos hasta que alguien pulsa una tecla (error 2439826 de Fedora).

    medir.py iso ISO CARPETA --veces N
    medir.py instalado IMAGEN CARPETA --veces N

Enciende la misma máquina muchas veces, cuatro a la vez, alternando los casos para que todos vivan
lo mismo. Un arranque «pasa» cuando el sistema de verdad (no el initramfs) terminó sysinit.target y
Plymouth ya se fue: ahí avisa por el segundo puerto serie (una unidad que entra por SMBIOS, sin
tocar el disco). Si en LIMITE segundos no avisa, se le retrata, se pulsa Enter y se mira si con eso
sigue: esa es la falla que se busca.

Antes de contar, un arranque por caso con el núcleo anotando cada respuesta que la pantalla le da a
un programa que le pregunta: dice quién pregunta y cuántas veces. Si nadie le
pregunta a la pantalla, la falla no puede pasar.

Es una medición de una sola vez: no forma parte de Andromeda.
"""
import argparse
import base64
import io
import json
import lzma
import re
import shutil
import socket
import statistics
import subprocess
import threading
import time
from pathlib import Path

from PIL import Image

MARCA = "PASO-LA-MEDIDA"
FINAL = "After=sysinit.target plymouth-read-write.service plymouth-quit.service plymouth-quit-wait.service"


def unidad(orden, donde, despues):
    return f"""[Unit]
Description=Aviso de la medida
DefaultDependencies=no
ConditionPathExists={donde}/etc/initrd-release
{despues}

[Service]
Type=oneshot
ExecStart=/bin/sh -c '{orden}'
"""


UNIDADES = {"aviso-medida": unidad(f"echo {MARCA} >/dev/ttyS1", "!", FINAL),
            "aviso-sysinit": unidad("echo PASO-SYSINIT >/dev/ttyS1", "!", "After=sysinit.target"),
            "aviso-initramfs": unidad("echo PASO-INITRAMFS >/dev/ttyS1", "", "After=sysinit.target")}
# Las respuestas de la pantalla (ESC[fila;columnaR) entran al teclado por esta función del núcleo, llamada
# por el mismo programa que preguntó. Por ahí pasa también lo que se copia a Plymouth: se distinguen por su texto.
PREGUNTAN = " ftrace=nop trace_buf_size=8M kprobe_event=p:contesta,__tty_insert_flip_string_flags,b=+0($arg2):x64,largo=$arg5:u64"
LEE_PREGUNTAS = unidad("mount -t tracefs none /sys/kernel/tracing 2>/dev/null; { echo INICIO-PREGUNTAS; cat /sys/kernel/tracing/kprobe_events; "
                       'grep -v "^#" /sys/kernel/tracing/trace; echo FIN-PREGUNTAS; } >/dev/ttyS1 2>&1', "!", FINAL)
ARGUMENTO = "systemd.tty.term.console=dumb SYSTEMD_COLORS=1"
LIMITE = 100
A_LA_VEZ = 4
SIN_ESPERAR = "int fsync(int a){return 0;} int fdatasync(int a){return 0;} int syncfs(int a){return 0;} void sync(void){}"
# Lo que contesta una terminal de verdad conectada al puerto serie: dónde está el cursor, cuánto mide y cómo se llama.
PREGUNTAS = ((b"\x1b[6n", b"\x1b[24;80R"), (b"\x1b[18t", b"\x1b[8;24;80t"), (b"\x1b[c", b"\x1b[?62;22c"),
             (b"\x1bP+q6E616D65\x1b\\", b"\x1bP1+r6E616D65=787465726D2D323536636F6C6F72\x1b\\"))


def corre(*orden, **extra):
    print("$", " ".join(map(str, orden))[:400], flush=True)
    return subprocess.run([str(x) for x in orden], check=True, **extra)


def credencial(nombre, texto):
    return ["-smbios", f"type=11,value=io.systemd.credential.binary:{nombre}={base64.b64encode(texto.encode()).decode()}"]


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


class Terminal(threading.Thread):
    """La persona (o el programa) que mira el puerto serie: contesta lo que le preguntan."""

    def __init__(self, ruta):
        super().__init__(daemon=True)
        self.s = socket.socket(socket.AF_UNIX)
        for _ in range(200):
            try:
                self.s.connect(str(ruta))
                break
            except OSError:
                time.sleep(0.05)
        self.dicho, self.contestadas = b"", 0
        self.start()

    def run(self):
        resto = b""
        while True:
            try:
                trozo = self.s.recv(4096)
            except OSError:
                return
            if not trozo:
                return
            self.dicho += trozo
            resto = (resto + trozo)[-4160:]
            for pregunta, respuesta in PREGUNTAS:
                while pregunta in resto:
                    resto = resto.replace(pregunta, b"", 1)
                    self.contestadas += 1
                    try:
                        self.s.sendall(respuesta)
                    except OSError:
                        return
            resto = resto[-64:]

    def tecla(self):
        self.s.sendall(b"\r")


class Medicion:
    def __init__(self, carpeta, nucleo, inicio, argumentos, discos):
        self.carpeta, self.nucleo, self.inicio, self.argumentos, self.discos = carpeta, nucleo, inicio, argumentos, discos
        ovmf = Path("/usr/share/OVMF")
        self.codigo = next(f for f in (ovmf / "OVMF_CODE_4M.fd", ovmf / "OVMF_CODE.fd") if f.is_file())
        self.cerrojo, self.resultados, self.retratos = threading.Lock(), {}, {}

    def arrancar(self, puesto, caso, fotos=False, suelto=False, preguntas=False):
        """Un arranque. Devuelve (qué pasó, segundos)."""
        unidades = dict(UNIDADES)
        if preguntas:
            unidades["lee-preguntas"] = LEE_PREGUNTAS
        credenciales = [x for n, u in unidades.items() for x in credencial(f"systemd.extra-unit.{n}.service", u)]
        credenciales += credencial("systemd.unit-dropin.sysinit.target", "[Unit]\nWants=" + " ".join(f"{n}.service" for n in unidades) + "\n")
        aqui = self.carpeta / f"vm{puesto}"
        aqui.mkdir(exist_ok=True)
        for nombre in ("qmp", "consola", "aviso.log"):
            (aqui / nombre).unlink(missing_ok=True)
        shutil.copy(str(self.codigo).replace("CODE", "VARS"), aqui / "vars.fd")
        aviso = aqui / "aviso.log"
        aviso.touch()
        argumentos = self.argumentos + caso["extra"] + (PREGUNTAN if preguntas else "")
        serie = ["-chardev", f"socket,id=con,path={aqui}/consola,server=on,wait=off", "-serial", "chardev:con"] if caso["serie"] else ["-serial", "null"]
        discos = [x if suelto else x.replace("SUELTO", "snapshot=on") for x in self.discos]
        discos = [x.replace(",SUELTO", "") for x in discos]
        orden = ["qemu-system-x86_64", "-machine", "q35,accel=kvm", "-cpu", "host", "-smp", "2", "-m", "3072", "-display", "none", "-vga", "none",
                 "-device", "virtio-vga,xres=1280,yres=800", "-nic", "none", "-device", "virtio-rng-pci",
                 "-drive", f"if=pflash,format=raw,readonly=on,file={self.codigo}", "-drive", f"if=pflash,format=raw,file={aqui}/vars.fd",
                 "-kernel", str(self.nucleo), "-initrd", str(self.inicio), "-append", argumentos, *discos, *serie,
                 "-serial", f"file:{aviso}", "-qmp", f"unix:{aqui}/qmp,server=on,wait=off",
                 *credenciales, *(["-no-reboot"] if suelto else [])]
        with (aqui / "qemu.log").open("wb") as registro:
            p = subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=registro, stderr=subprocess.STDOUT)
        t0 = time.monotonic()
        try:
            qmp = QMP(aqui / "qmp")
            terminal = Terminal(aqui / "consola") if caso["serie"] else None
            vistas, siguiente, paso = [], 0.0, None

            def avisado():
                return MARCA in aviso.read_text(errors="replace")

            while (t := time.monotonic() - t0) < LIMITE + (25 if fotos else 0):
                if p.poll() is not None:
                    return "se apagó sola: " + (aqui / "qemu.log").read_text(errors="replace")[-300:], t
                if paso is None and avisado():
                    paso = t
                    if not fotos:
                        break
                if fotos and t >= siguiente:
                    foto = aqui / f"f{len(vistas)}.png"
                    qmp.orden("screendump", filename=str(foto), format="png")
                    vistas.append((round(t, 1), foto))
                    siguiente = t + 0.5
                if fotos and paso is not None and t > paso + fotos:
                    break
                time.sleep(0.05)
            if fotos:
                self.guardar_vistas(caso["nombre"], vistas)
            if suelto:
                t1 = time.monotonic()
                while time.monotonic() - t1 < suelto:
                    if p.poll() is not None:
                        return "se reinició sola", time.monotonic() - t0
                    time.sleep(1)
                qmp.orden("system_powerdown")
                for _ in range(120):
                    if p.poll() is not None:
                        return "asentado y apagado", t
                    time.sleep(1)
                return "asentado, pero no se apagó", t
            if preguntas:
                for _ in range(100):
                    if "FIN-PREGUNTAS" in aviso.read_text(errors="replace"):
                        break
                    time.sleep(0.2)
                time.sleep(1)
                self.contar_preguntas(caso["nombre"], aviso.read_text(errors="replace"), terminal)
            if paso is not None:
                return "pasa", paso
            foto = aqui / "quieta.png"
            qmp.orden("screendump", filename=str(foto), format="png")
            with self.cerrojo:
                self.retratos.setdefault("quieta-" + caso["nombre"], Image.open(foto).convert("RGB"))
            antes = terminal.contestadas if terminal else 0
            llego = " ".join(re.findall(r"PASO-\w+", aviso.read_text(errors="replace"))) or "ni al initramfs"
            if terminal:
                terminal.tecla()
            else:
                qmp.orden("send-key", keys=[{"type": "qcode", "data": "ret"}])
            t1 = time.monotonic()
            while time.monotonic() - t1 < 45:
                if avisado():
                    return f"QUIETA hasta pulsar una tecla (había llegado a: {llego}; siguió en {time.monotonic() - t1:.1f} s; preguntas contestadas: {antes})", time.monotonic() - t0
                time.sleep(0.1)
            return f"atorada por otra cosa (había llegado a: {llego})", time.monotonic() - t0
        finally:
            if p.poll() is None:
                p.kill()
            p.wait()

    def contar_preguntas(self, nombre, texto, terminal):
        """Cuántas respuestas dio la pantalla y a quién."""
        dentro = texto.partition("INICIO-PREGUNTAS")[2].partition("FIN-PREGUNTAS")[0].replace("\r", "")
        if "contesta" not in dentro:
            print(f"PREGUNTAS {nombre}: el núcleo no anotó nada: {dentro[:300]!r}", flush=True)
            return
        lineas = []
        for x in dentro.splitlines():
            m = re.search(r" b=0x([0-9a-f]+) largo=(\d+)", x)
            letras = int(m[1], 16).to_bytes(8, "little")[:int(m[2])] if m else b""
            if re.fullmatch(rb"\x1b\[\d+(;\d*R?)?", letras):
                lineas.append(x.split(" (")[0] + " " + letras.decode().replace("\x1b", "ESC") + ("" if letras.endswith(b"R") else "…"))
        quienes = {}
        for x in lineas:
            quien = x.split("[")[0].strip()
            quienes[quien] = quienes.get(quien, 0) + 1
        print(f"PREGUNTAS {nombre}: la pantalla contestó {len(lineas)} veces {quienes or ''}"
              + (f" · el puerto serie, {terminal.contestadas}" if terminal else ""), flush=True)
        print(f"      ({dentro.count(': contesta:')} anotaciones en total)\n" + "\n".join("      " + x for x in lineas[:16]), flush=True)

    def guardar_vistas(self, nombre, vistas):
        """Las pantallas distintas que se vieron, en una hoja, con su segundo."""
        distintas, ultima = [], None
        for t, ruta in vistas:
            try:
                imagen = Image.open(ruta).convert("RGB")
            except OSError:
                continue
            huella = imagen.resize((160, 100)).tobytes()
            if huella != ultima:
                distintas.append((t, imagen))
                ultima = huella
        print(f"   {nombre}: {len(vistas)} fotos, {len(distintas)} distintas, a los {[t for t, _ in distintas]} s", flush=True)
        with self.cerrojo:
            for t, imagen in distintas[:44]:
                self.retratos[f"{nombre}-{t:05.1f}"] = imagen

    def medir(self, casos, minutos):
        cola = [c for v in range(max(c["veces"] for c in casos)) for c in casos if v < c["veces"]]
        total, hasta, hechos = len(cola), time.monotonic() + minutos * 60, [0]
        cola = iter(cola)

        def trabajar(puesto):
            while time.monotonic() < hasta:
                with self.cerrojo:
                    caso = next(cola, None)
                if caso is None:
                    return
                try:
                    que, t = self.arrancar(puesto, caso)
                except Exception as e:  # noqa: BLE001 — un tropiezo no tira la medición
                    que, t = f"tropiezo: {e!r}", 0
                with self.cerrojo:
                    self.resultados.setdefault(caso["nombre"], []).append((que, round(t, 1)))
                    hechos[0] += 1
                    if que != "pasa":
                        print(f"   #{hechos[0]} {caso['nombre']}: {que} [{t:.0f} s]", flush=True)
                    if hechos[0] % 40 == 0:
                        print(f"-- {hechos[0]} de {total} · {self.resumen()}", flush=True)

        hilos = [threading.Thread(target=trabajar, args=(i,)) for i in range(A_LA_VEZ)]
        for h in hilos:
            h.start()
            time.sleep(1.7)
        for h in hilos:
            h.join()

    def resumen(self):
        partes = []
        for nombre, r in self.resultados.items():
            quietas = sum(q.startswith("QUIETA") for q, _ in r)
            pasan = [t for q, t in r if q == "pasa"]
            partes.append(f"{nombre}: {quietas} quietas de {len(r)} (pasan {len(pasan)}, mediana {statistics.median(pasan) if pasan else 0} s)")
        return " · ".join(partes)

    def terminar(self):
        print("RESULTADO", self.resumen(), flush=True)
        print("DATOS", json.dumps({n: {"arranques": len(r), "quietas": sum(q.startswith("QUIETA") for q, _ in r), "pasan": sum(q == "pasa" for q, _ in r),
                                       "otros": sorted({q for q, _ in r if q != "pasa" and not q.startswith("QUIETA")})} for n, r in self.resultados.items()}, ensure_ascii=False), flush=True)
        for nombre, imagen in self.retratos.items():
            tira = io.BytesIO()
            imagen.save(tira, "WEBP", quality=82)
            letras = base64.b64encode(tira.getvalue()).decode()
            print(f"RETRATO-INICIO {nombre}")
            for i in range(0, len(letras), 3000):
                print(letras[i:i + 3000])
            print("RETRATO-FIN", flush=True)


def de_la_iso(iso, carpeta):
    """El núcleo, el arranque y los argumentos de «Instalar Andromeda Linux», tal como vienen en la ISO."""
    corre("xorriso", "-osirrox", "on", "-indev", iso, "-extract", "/images/pxeboot/vmlinuz", carpeta / "vmlinuz", "-extract", "/images/pxeboot/initrd.img",
          carpeta / "initrd.img", "-extract", "/EFI/BOOT/grub.cfg", carpeta / "grub.cfg", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for f in ("vmlinuz", "initrd.img", "grub.cfg"):
        (carpeta / f).chmod(0o644)
    # Descomprimido se carga en un segundo; el contenido es el mismo.
    crudo = (carpeta / "initrd.img").read_bytes()
    if crudo.startswith(b"\xfd7zXZ"):
        d = lzma.LZMADecompressor()
        abierto = d.decompress(crudo)
        crudo = abierto + b"\0" * (-len(abierto) % 512) + d.unused_data.lstrip(b"\0")
        (carpeta / "initrd.img").write_bytes(crudo)
    menu = (carpeta / "grub.cfg").read_text()
    print(menu[-2600:], flush=True)
    entrada = re.search(r"menuentry 'Instalar Andromeda Linux'.*?\n\s*linux\S*\s+\S+\s+(.*?)\n", menu, re.S)
    return carpeta / "vmlinuz", carpeta / "initrd.img", entrada[1].strip(), ["-drive", f"if=none,id=iso,format=raw,readonly=on,file={iso}", "-device", "virtio-blk-pci,drive=iso"]


def lee_arranque(disco, carpeta):
    """El núcleo, el arranque y los argumentos que el disco tiene puestos ahora: la primera vez, Bazzite los cambia."""
    bucle = subprocess.run(["losetup", "--find", "--show", "--partscan", disco], check=True, capture_output=True, text=True).stdout.strip()
    subprocess.run(["udevadm", "settle"], check=False)
    partes = json.loads(subprocess.run(["lsblk", "-J", "-b", "-o", "PATH,SIZE,TYPE", bucle], check=True, capture_output=True, text=True).stdout)
    raiz = max((p for p in partes["blockdevices"] if p["type"] == "part"), key=lambda p: int(p["size"]))["path"]
    punto = carpeta / "raiz"
    punto.mkdir(exist_ok=True)
    corre("mount", raiz, punto)
    try:
        entradas = sorted((punto / "boot/loader/entries").glob("*.conf"))
        entrada = entradas[-1].read_text()
        print(f"{len(entradas)} entradas; la de ahora, {entradas[-1].name}:\n{entrada}", flush=True)
        argumentos = re.search(r"^options\s+(.*)$", entrada, re.M)[1]
        for clave, nombre in (("linux", "vmlinuz"), ("initrd", "initrd.img")):
            ruta = re.search(rf"^{clave}\s+(\S+)$", entrada, re.M)[1].lstrip("/")
            origen = next(x for x in (punto / "boot" / ruta, punto / ruta) if x.is_file())
            shutil.copy(origen, carpeta / nombre)
    finally:
        corre("umount", punto)
        corre("losetup", "--detach", bucle)
    return argumentos


def del_disco(imagen, carpeta):
    """Instala la imagen en un disco, como un equipo de verdad, y saca su núcleo, su arranque y sus argumentos."""
    disco = carpeta / "disco.raw"
    corre("truncate", "-s", "48G", disco)
    corre("gcc", "-shared", "-fPIC", "-nostdlib", "-x", "c", "-o", carpeta / "sin-esperar.so", "-", input=SIN_ESPERAR.encode())
    corre("podman", "run", "--rm", "--privileged", "--pid=host", "--network=host", "--security-opt", "label=disable", "-v", "/dev:/dev", "-v", f"{carpeta}:/salida",
          "-e", "LD_PRELOAD=/salida/sin-esperar.so", "quay.io/fedora/fedora-bootc:45", "bootc", "install", "to-disk", "--generic-image", "--via-loopback", "--filesystem", "btrfs",
          "--skip-fetch-check", "--source-imgref", f"docker://{imagen}", "--target-imgref", imagen.split("@")[0] + ":testing", "/salida/disco.raw")
    argumentos = lee_arranque(disco, carpeta)
    return carpeta / "vmlinuz", carpeta / "initrd.img", argumentos, ["-drive", f"if=virtio,format=raw,cache=unsafe,SUELTO,file={disco}"]


def principal():
    p = argparse.ArgumentParser()
    p.add_argument("que", choices=("iso", "instalado"))
    p.add_argument("origen")
    p.add_argument("carpeta", type=Path)
    p.add_argument("--veces", type=int, default=300)
    p.add_argument("--minutos", type=float, default=80)
    a = p.parse_args()
    a.carpeta.mkdir(parents=True, exist_ok=True)
    preparado = de_la_iso(Path(a.origen), a.carpeta) if a.que == "iso" else del_disco(a.origen, a.carpeta)
    m = Medicion(a.carpeta, *preparado)
    print("argumentos:", m.argumentos, flush=True)
    if ARGUMENTO in m.argumentos:
        raise SystemExit("ya trae el argumento")
    con = " " + ARGUMENTO
    if a.que == "iso":
        casos = [{"nombre": "iso-sin", "extra": "", "serie": False, "veces": a.veces}, {"nombre": "iso-con", "extra": con, "serie": False, "veces": a.veces}]
        for caso in casos:
            print(caso["nombre"], m.arrancar(0, caso, preguntas=True), flush=True)
        for caso in casos:
            print(caso["nombre"], m.arrancar(0, caso, fotos=3), flush=True)
    else:
        serie = " console=tty0 console=ttyS0,115200"
        casos = [{"nombre": "instalado-sin", "extra": "", "serie": False, "veces": a.veces},
                 {"nombre": "instalado-serie-sin", "extra": serie, "serie": True, "veces": a.veces // 10},
                 {"nombre": "instalado-serie-con", "extra": serie + con, "serie": True, "veces": a.veces // 10}]
        # Los primeros encendidos de un equipo hacen cosas que no se repiten (Bazzite cambia los argumentos y se
        # reinicia sola): se deja asentado y se mide a partir de ahí.
        for vuelta in range(1, 6):
            print(f"encendido {vuelta}:", m.arrancar(0, casos[0], suelto=75), flush=True)
            antes, m.argumentos = m.argumentos, lee_arranque(a.carpeta / "disco.raw", a.carpeta)
            if m.argumentos == antes:
                break
        for caso in (*casos[:1] * 5, *casos[1:], {"nombre": "instalado-con", "extra": con, "serie": False}):
            print(caso["nombre"], m.arrancar(0, caso, preguntas=True), flush=True)
        for nombre, extra in (("tema-sin", ""), ("tema-con", con)):
            print(nombre, m.arrancar(0, {"nombre": nombre, "extra": extra, "serie": False}, fotos=2), flush=True)
    m.medir(casos, a.minutos)
    m.terminar()


principal()
