#!/usr/bin/env python3
"""Arranca una imagen de Andromeda en una máquina virtual y la revisa encendida.

    sudo pruebas/arranque/probar.py IMAGEN CARPETA

Lo que no se puede probar al compilar porque hace falta un equipo encendido: que el arranque
traiga la baja latencia, que el audio vaya en tiempo real, que un clic en la luz de la barra
encienda el modo, que Plasma calle los avisos y no suspenda, que todo vuelva si el servicio se
muere de golpe, que Guitarix y Ardour abran, que el dock reconozca las ventanas propias y que
la terminal salude. La máquina tiene UEFI, una tarjeta de audio con entrada y salida (muda) y
no tiene red.

Deja en CARPETA los retratos (PNG), el puerto serie y resultado.json; con
RETRATOS_EN_EL_REGISTRO=1 también los escribe en base64 en la salida. IMAGEN tiene que estar en
el almacén de podman de root. Necesita KVM, qemu-system-x86, ovmf, python3-numpy y python3-pil.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import base64
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parent.parent
IMAGENES = REPO / "system_files/usr/share/plasma/plasmoids/org.andromeda.estudio/contents/images"
JOYA = (748, 78)                                 # la joya, dentro del rack (840 × 546; ver Rack.qml)
TECLAS = {"ardour": (224, 515), "guitarix": (432, 515), "conexiones": (640, 515)}
ANCHO, ALTO = 1920, 1080
LIMITE = 30 * 60


def corre(*orden, **extra):
    print("$", " ".join(map(str, orden)), flush=True)
    return subprocess.run([str(x) for x in orden], check=True, **extra)


# ── El disco ─────────────────────────────────────────────────────────────────
def instalar(imagen, carpeta):
    """Lo mismo que hace un equipo de verdad: bootc instala la imagen en un disco vacío."""
    corre("podman", "build", "-q", "--build-arg", f"IMAGEN={imagen}", "-t", "localhost/andromeda-arranque", AQUI)
    disco = carpeta / "disco.raw"
    disco.unlink(missing_ok=True)
    corre("truncate", "-s", "48G", disco)
    corre("podman", "run", "--rm", "--privileged", "--pid=host", "--security-opt", "label=disable", "-v", "/dev:/dev",
          "-v", "/var/lib/containers:/var/lib/containers", "-v", f"{carpeta}:/salida", "localhost/andromeda-arranque",
          "bootc", "install", "to-disk", "--generic-image", "--via-loopback", "--filesystem", "btrfs", "--skip-fetch-check",
          "--karg", "console=tty0", "--karg", "console=ttyS0,115200", "/salida/disco.raw")
    return disco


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
            "-nic", "none", "-rtc", "base=utc", "-serial", f"file:{self.serie}", "-qmp", f"unix:{enchufe},server=on,wait=off"])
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

    def foto(self, nombre):
        archivo = self.carpeta / f"{nombre}.png"
        respuesta = self.orden("screendump", filename=str(archivo), format="png")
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

    def apagar(self):
        if self.proceso.poll() is None:
            self.proceso.kill()
        self.proceso.wait()


def buscar(foto, imagen, lados, arriba, abajo):
    """El centro de un dibujo en la mitad derecha de la pantalla, entre dos alturas: por su forma, no por su lugar."""
    franja = np.asarray(Image.open(foto).convert("RGB"), np.float32)[arriba:abajo] / 255
    mejor = (-1.0, 0, 0, 0)
    for lado in lados:
        dibujo = np.asarray(Image.open(IMAGENES / f"{imagen}.png").convert("RGBA").resize((lado, lado), Image.LANCZOS), np.float32) / 255
        dentro = dibujo[..., 3] > 0.95
        modelo = dibujo[..., :3][dentro]
        modelo = (modelo - modelo.mean()) / modelo.std()
        for y in range(franja.shape[0] - lado + 1):
            for x in range(franja.shape[1] // 2, franja.shape[1] - lado + 1):
                zona = franja[y:y + lado, x:x + lado][dentro]
                desvio = zona.std()
                if desvio > 0.05:
                    parecido = float(((zona - zona.mean()) / desvio * modelo).mean())
                    if parecido > mejor[0]:
                        mejor = (parecido, x + lado // 2, arriba + y + lado // 2, lado)
    print(f"   {imagen}: {mejor}", flush=True)
    return mejor if mejor[0] > 0.6 else None


# ── Lo que tiene que cumplirse ───────────────────────────────────────────────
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

    pide(uno("escritorio") == "si", "no cargó el escritorio")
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
    pide(uno("clic") == "si", "un clic en la luz de la barra no encendió el modo")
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

    sonido = como_json("sonido")
    pide(sonido.get("veredicto") == "virtual", f"la prueba de sonido no terminó: {uno('sonido')}")
    pide(isinstance(sonido.get("retraso_us"), int), "cyclictest no pudo medir con los permisos de una cuenta normal")
    notas.append(f"peor retraso del procesador en la prueba: {sonido.get('retraso_us')} µs")
    notas.append(f"a 128 muestras en la máquina virtual: {uno('sonido_128')}")
    pide(uno("guitarix").isdigit() and int(uno("guitarix")) > 0, "Guitarix no se conectó al audio")
    pide(uno("guitarix_aviso") == "[]", f"Guitarix abrió con un aviso de error: {uno('guitarix_aviso')}")
    pide('"listo": true' in uno("arreglar") and "· 1 ·" in uno("arreglar") and uno("arreglar").endswith("[]"), f"no se pudo arreglar el arranque: {uno('arreglar')}")
    pide(uno("ardour").isdigit() and int(uno("ardour")) > 0, "Ardour no abrió")
    ventanas = {v["titulo"]: v["acceso"] for v in (como_json("ventanas") or [])}
    for titulo, clave in (("Modo Estudio", "estudio"), ("Ecos", "ecos"), ("Cabinas", "cabinas")):
        pide(ventanas.get(titulo) == f"applications:andromeda-{clave}.desktop", f"la barra de tareas no reconoce «{titulo}»: {uno('ventanas')}")
    pide("Andromeda Linux" in uno("saludo"), f"la terminal no saludó: {uno('saludo')}")
    avisos += [f"el registro dice: {r}" for r in datos.get("registro", [])]
    avisos += [f"servicio con fallas: {f}" for f in datos.get("falla", [])]
    pide(not uno("avc"), f"SELinux detuvo algo del audio: {uno('avc')}")
    return fallos, avisos, notas


def al_registro(carpeta):
    """Los retratos, en base64, para verlos desde el registro de la corrida sin bajar sus archivos."""
    for archivo in sorted(carpeta.glob("*.png")):
        retrato = Image.open(archivo).convert("RGB")
        retrato.thumbnail((1600, 900))
        jpeg = io.BytesIO()
        retrato.save(jpeg, "JPEG", quality=78)
        texto = base64.b64encode(jpeg.getvalue()).decode()
        print(f"::group::Retrato {archivo.stem}\nRETRATO-INICIO {archivo.stem}")
        print("\n".join(texto[i:i + 160] for i in range(0, len(texto), 160)))
        print("RETRATO-FIN\n::endgroup::", flush=True)


def main():
    imagen, carpeta = sys.argv[1], Path(sys.argv[2]).resolve()
    carpeta.mkdir(parents=True, exist_ok=True)
    disco = instalar(imagen, carpeta)
    datos, luz, fin = {}, None, False
    maquina = Maquina(disco, carpeta)
    leido = 0
    limite = time.monotonic() + LIMITE
    reinicios = 0
    try:
        while time.monotonic() < limite and not fin and maquina.proceso.poll() is None:
            time.sleep(0.3)
            texto = maquina.serie.read_bytes().decode("utf-8", "replace") if maquina.serie.exists() else ""
            nuevo, leido_antes = texto[leido:], leido
            corte = nuevo.rfind("\n") + 1
            leido = leido_antes + corte
            for renglon in nuevo[:corte].splitlines():
                m = re.search(r"ANDROMEDA (dato|foto|luz|tecla|fin|reinicio) ?(.*)", renglon.rstrip())
                if not m:
                    continue
                que, resto = m.groups()
                if que == "dato":
                    clave, _, valor = resto.partition(" ")
                    datos.setdefault(clave, []).append(valor.strip())
                    print(f"   {clave}: {valor.strip()[:400]}", flush=True)
                elif que == "foto":
                    foto = maquina.foto(resto)
                    if resto.startswith("1-"):
                        luz = buscar(foto, "joya-apagada", range(22, 36, 2), 0, 44)
                elif que == "luz" and luz:
                    maquina.clic(luz[1], luz[2])
                elif que == "tecla":
                    joya = buscar(maquina.foto("rack"), "joya-encendida", [52], 60, 170)
                    if joya:
                        maquina.clic(joya[1] - JOYA[0] + TECLAS[resto][0], joya[2] - JOYA[1] + TECLAS[resto][1])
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

    fallos, avisos, notas = juzgar(datos)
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
