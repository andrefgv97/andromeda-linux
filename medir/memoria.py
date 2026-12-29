#!/usr/bin/env python3
"""Instala una imagen en un disco, la enciende y anota cuánta memoria usa en reposo (ver invitado.py).

    memoria.py IMAGEN CARPETA CASO [CASO…]

Todos los casos salen del mismo disco ya asentado, sin escribir en él: empiezan iguales.
Es una medición de una sola vez: no forma parte de Andromeda ni publica nada.
"""
import base64
import contextlib
import gzip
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

from PIL import Image

AQUI = Path(__file__).resolve().parent
SIN_ESPERAR = "int fsync(int a){return 0;} int fdatasync(int a){return 0;} int syncfs(int a){return 0;} void sync(void){}"
# Como la Beelink SER9 MAX: 8 núcleos, 16 hilos y 32 GB.
BEELINK = {"hilos": 16, "ram": 32768, "pantalla": (1920, 1080)}
MIDE = ["mide@120", "mide@300"]
EXTRA = []                                                   # más argumentos para QEMU
UNA_GRAFICA = ["cardwired.service"]                          # solo sirve con dos gráficas
A_PEDIDO = ["input-remapper.service", "ds-inhibit.service"]  # solo sirven con lo suyo puesto
CASOS = {
    "asentar": {"antes": [], "durante": ["asentar"]},
    "fabrica": {"antes": [], "durante": ["mide@120", "mide@300", "mide@600"]},
    "fabrica-2": {"antes": [], "durante": MIDE},
    "sin-steam": {"antes": ["sin-steam"], "durante": ["mide@120", "mide@300", "mide@600"]},
    "sin-steam-2": {"antes": ["sin-steam"], "durante": MIDE},
    "sin-cubo": {"antes": ["sin-steam", "sin-cubo"], "durante": MIDE},
    "malloc": {"antes": ["sin-steam", "malloc"], "durante": MIDE},
    "transitorias": {"antes": ["sin-steam", "transitorias"], "durante": MIDE},
    "plasma": {"antes": ["sin-steam"], "durante": ["mide@300", "plasma"]},
    "servicios": {"antes": ["sin-steam"], "durante": ["mide@300", "servicios"]},
    "abrir": {"antes": ["sin-steam"], "durante": ["mide@240", "abrir"]},
    "temas": {"antes": ["sin-steam"], "durante": ["mide@240", "temas"]},
    "prototipos": {"antes": ["sin-steam"], "durante": ["mide@240", "kvantum", "prototipos"]},
    "temas-vivos": {"antes": ["sin-steam"], "durante": ["mide@240", "temas"], "mueve": True},
    "contrasena": {"antes": ["sin-steam", "contrasena"], "durante": MIDE},
    "4k": {"antes": ["sin-steam"], "durante": MIDE, "pantalla": (3840, 2160)},
    # Así quedaría: a) lo que no se nota; b) además, lo que él tiene que aprobar.
    "asi-a": {"antes": ["sin-steam", "recortes"], "sin": UNA_GRAFICA, "durante": ["mide@120", "mide@300", "quejas"]},
    "asi-b": {"antes": ["sin-steam", "recortes", "teclado"], "sin": UNA_GRAFICA + A_PEDIDO, "durante": ["mide@120", "mide@300", "mide@600", "quejas"]},
    "4k-asi": {"antes": ["sin-steam", "recortes", "teclado"], "sin": UNA_GRAFICA + A_PEDIDO, "durante": MIDE, "pantalla": (3840, 2160)},
    "abrir-asi": {"antes": ["sin-steam", "recortes", "teclado"], "sin": UNA_GRAFICA + A_PEDIDO, "durante": ["mide@240", "abrir", "quejas"]},
    "fondos": {"antes": ["sin-steam"], "durante": ["mide@240", "fondos"]},
    "encendido": {"antes": ["sin-steam"], "durante": ["mide@240", "encendido"]},
    "estilo": {"antes": ["sin-steam"], "durante": ["mide@240", "beelink", "kvantum"]},
    "chica": {"antes": ["sin-steam"], "durante": MIDE, "hilos": 4, "ram": 8192},
}


def corre(*orden, **extra):
    print("$", " ".join(map(str, orden))[:300], flush=True)
    return subprocess.run([str(x) for x in orden], check=True, **extra)


# ── El disco ─────────────────────────────────────────────────────────────────
def instalar(imagen, carpeta):
    disco = carpeta / "disco.raw"
    corre("truncate", "-s", "56G", disco)
    corre("gcc", "-shared", "-fPIC", "-nostdlib", "-x", "c", "-o", carpeta / "sin-esperar.so", "-", input=SIN_ESPERAR.encode())
    corre("podman", "run", "--rm", "--privileged", "--pid=host", "--network=host", "--security-opt", "label=disable", "-v", "/dev:/dev", "-v", f"{carpeta}:/salida",
          "-e", "LD_PRELOAD=/salida/sin-esperar.so", "quay.io/fedora/fedora-bootc:45", "bootc", "install", "to-disk", "--generic-image", "--via-loopback", "--filesystem", "btrfs",
          "--skip-fetch-check", "--source-imgref", f"docker://{imagen}", "--target-imgref", re.sub(r"@sha256:\w+$", ":testing", imagen), "/salida/disco.raw")
    return disco


@contextlib.contextmanager
def abierto(disco):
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


def etiquetar(ruta, etiqueta):
    os.setxattr(ruta, "security.selinux", f"system_u:object_r:{etiqueta}:s0\0".encode(), follow_symlinks=False)


def escribir(archivo, texto, etiqueta, modo=0o644):
    archivo.parent.mkdir(parents=True, exist_ok=True)
    archivo.write_text(texto)
    archivo.chmod(modo)
    etiquetar(archivo, etiqueta)


ANTES = """[Unit]
Description=Medir la memoria: la cuenta y los cambios del caso
Before=display-manager.service plasma-setup.service systemd-user-sessions.service
After=local-fs.target systemd-tmpfiles-setup.service systemd-sysusers.service

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /var/lib/medir/invitado.py antes

[Install]
WantedBy=multi-user.target
"""
DURANTE = """[Unit]
Description=Medir la memoria
After=systemd-user-sessions.service medir-antes.service

[Service]
Type=simple
ExecStart=/usr/bin/python3 -u /var/lib/medir/invitado.py
StandardOutput=tty
StandardError=journal
TTYPath=/dev/ttyS0

[Install]
WantedBy=multi-user.target
"""


def preparar(disco):
    with abierto(disco) as raiz:
        etc = next((raiz / "ostree/deploy/default/deploy").glob("*.0/etc"))
        var = raiz / "ostree/deploy/default/var"
        escribir(etc / "locale.conf", "LANG=es_MX.UTF-8\n", "locale_t")
        unidades = etc / "systemd/system"
        for nombre, texto in (("medir-antes.service", ANTES), ("medir.service", DURANTE)):
            escribir(unidades / nombre, texto, "systemd_unit_file_t")
            enlace = unidades / "multi-user.target.wants" / nombre
            enlace.parent.mkdir(exist_ok=True)
            enlace.symlink_to(f"/etc/systemd/system/{nombre}")
            etiquetar(enlace, "systemd_unit_file_t")
        # Lo que solo pasa el primer día o una vez al día, y bajaría gigas: las apps de Bazzite y la actualización.
        for unidad in ("bazzite-flatpak-manager.service", "uupd.timer", "serial-getty@ttyS0.service"):
            (unidades / unidad).unlink(missing_ok=True)
            (unidades / unidad).symlink_to("/dev/null")
            etiquetar(unidades / unidad, "systemd_unit_file_t")
        for nombre in ("invitado.py", "memoria-beelink.py"):
            escribir(var / "lib/medir" / nombre, (AQUI / nombre).read_text(), "bin_t", 0o755)
        etiquetar(var / "lib/medir", "var_lib_t")


# ── La máquina ───────────────────────────────────────────────────────────────
class Maquina:
    def __init__(self, disco, carpeta, caso, suelto):
        self.carpeta, self.caso = carpeta, caso
        ovmf = Path("/usr/share/OVMF")
        codigo = next(f for f in (ovmf / "OVMF_CODE_4M.fd", ovmf / "OVMF_CODE.fd") if f.is_file())
        shutil.copy(str(codigo).replace("CODE", "VARS"), carpeta / "uefi.fd")
        self.serie, enchufe = carpeta / "serie.log", carpeta / "qmp"
        for f in (self.serie, enchufe):
            f.unlink(missing_ok=True)
        self.serie.touch()
        ancho, alto = caso["pantalla"]
        gl = os.environ.get("CON_GRAFICA")
        credencial = base64.b64encode(json.dumps({k: v for k, v in caso.items() if k not in ("hilos", "ram", "pantalla")}).encode()).decode()
        nucleos = caso["hilos"] // 2
        orden = ["qemu-system-x86_64", "-machine", "q35,accel=kvm", "-cpu", "host", "-smp", f"{caso['hilos']},sockets=1,cores={nucleos},threads=2", "-m", str(caso["ram"]),
                 "-drive", f"if=pflash,format=raw,readonly=on,file={codigo}", "-drive", f"if=pflash,format=raw,file={carpeta}/uefi.fd",
                 "-drive", f"if=virtio,format=raw,cache=unsafe,{'' if suelto else 'snapshot=on,'}file={disco}",
                 "-vga", "none", "-device", f"{'virtio-vga-gl' if gl else 'virtio-vga'},xres={ancho},yres={alto}", "-display", "sdl,gl=on" if gl else "none",
                 "-audiodev", "none,id=mudo", "-device", "ich9-intel-hda", "-device", "hda-duplex,audiodev=mudo",
                 "-device", "qemu-xhci", "-device", "usb-kbd", "-device", "usb-tablet", "-device", "virtio-rng-pci",
                 "-netdev", "user,id=red", "-device", "virtio-net-pci,netdev=red", "-rtc", "base=utc",
                 "-serial", f"file:{self.serie}", "-qmp", f"unix:{enchufe},server=on,wait=off",
                 "-smbios", f"type=11,value=io.systemd.credential.binary:medir.caso={credencial}"]
        orden += [x.replace("{carpeta}", str(carpeta)) for x in EXTRA]
        self.registro = (carpeta / "qemu.log").open("wb")
        self.proceso = subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=self.registro, stderr=subprocess.STDOUT, env={**os.environ, "TMPDIR": str(carpeta)})
        for _ in range(200):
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

    def clic(self, x, y):
        ancho, alto = self.caso["pantalla"]
        lugar = [{"type": "abs", "data": {"axis": eje, "value": int(v * 32767 / (total - 1))}} for eje, v, total in (("x", x, ancho), ("y", y, alto))]
        self.orden("input-send-event", events=lugar)
        time.sleep(0.6)
        for abajo in (True, False):
            self.orden("input-send-event", events=[{"type": "btn", "data": {"button": "left", "down": abajo}}])
            time.sleep(0.1)

    def pulsa(self, teclas):
        for tecla in teclas:
            self.orden("send-key", keys=[{"type": "qcode", "data": x} for x in tecla.split("+")])
            time.sleep(0.3)

    def retrato(self, nombre):
        archivo = self.carpeta / f"{nombre}.png"
        if os.environ.get("CON_GRAFICA"):
            subprocess.run(["import", "-window", "root", str(archivo)], check=False)
        else:
            self.orden("screendump", filename=str(archivo), format="png")
        try:
            imagen = Image.open(archivo).convert("RGB")
        except OSError as e:
            print("   sin retrato:", e, flush=True)
            return
        imagen.thumbnail((1280, 800))
        tira = io.BytesIO()
        imagen.save(tira, "WEBP", quality=70)
        letras = base64.b64encode(tira.getvalue()).decode()
        print(f"RETRATO-INICIO {nombre}")
        for i in range(0, len(letras), 3000):
            print(letras[i:i + 3000])
        print("RETRATO-FIN", flush=True)

    def seguir(self, limite):
        """Lee lo que dice la máquina hasta que termina. Devuelve si terminó bien."""
        leido, pedazos, t0, bien = 0, [], time.monotonic(), False
        while time.monotonic() - t0 < limite:
            apagada = self.proceso.poll() is not None
            texto = self.serie.read_bytes()
            entero = texto.rfind(b"\n") + 1
            for renglon in texto[leido:entero].decode(errors="replace").replace("\r", "").splitlines():
                if (m := re.search(r"MEDIDA-Z (\d+)/(\d+) (\S+)$", renglon)):
                    pedazos.append(m[3])
                    if m[1] != m[2]:
                        continue
                    dato = json.loads(gzip.decompress(base64.b64decode("".join(pedazos))))
                    pedazos = []
                elif (m := re.search(r"MEDIDA (\{.*\})$", renglon)):
                    dato = json.loads(m[1])
                else:
                    continue
                self.atender(dato, time.monotonic() - t0)
                bien = bien or dato["que"] == "fin"
            leido = entero
            if apagada:
                return bien
            time.sleep(0.3)
        print(f"   se acabó el tiempo ({limite} s)", flush=True)
        self.retrato(f"atorada-{self.caso['nombre']}")
        return False

    def atender(self, dato, t):
        if dato["que"] == "foto":
            self.retrato(dato["nombre"])
            return
        if dato["que"] == "clic":
            self.clic(dato["x"], dato["y"])
            return
        if dato["que"] == "pulsa":
            self.pulsa(dato["teclas"])
            return
        dato["caso_nombre"] = self.caso["nombre"]
        crudo = json.dumps(dato, ensure_ascii=False)
        if len(crudo) < 1500:
            print(f"[{t:5.0f} s] {crudo}", flush=True)
        else:
            letras = base64.b64encode(gzip.compress(crudo.encode(), 9)).decode()
            print(f"DATO-INICIO {dato['que']} {self.caso['nombre']} {dato.get('etiqueta', '')}")
            for i in range(0, len(letras), 3000):
                print(letras[i:i + 3000])
            print("DATO-FIN", flush=True)
        if dato["que"] == "medida":
            resumen(dato)

    def apagar(self):
        if self.proceso.poll() is None:
            self.proceso.kill()
        self.proceso.wait()
        self.registro.close()


def resumen(d):
    m, limpio = d["meminfo"], d["meminfo_limpio"]
    usado = m["MemTotal"] - m["MemAvailable"]
    print(f"== {d['caso_nombre']} {d['etiqueta']} (a los {d['desde']} s de sesión): ocupada {usado / 1024:.0f} MB de {m['MemTotal'] / 1024:.0f}; "
          f"sin lo guardado por si acaso, {d['limpio'] / 1024:.0f} MB", flush=True)
    print("   " + " · ".join(f"{k} {limpio.get(k, 0) / 1024:.0f}" for k in ("AnonPages", "Shmem", "Slab", "SReclaimable", "KernelStack", "PageTables", "Percpu", "VmallocUsed", "MemFree", "Cached")))
    juntos = {}
    for p in d["procesos"]:
        g = juntos.setdefault(p["nombre"], [0, 0, 0, 0, 0])
        for i, k in enumerate(("pss", "anon", "archivo", "compartida")):
            g[i] += p[k]
        g[4] += 1
    print(f"   PSS de todos: {sum(p['pss'] for p in d['procesos']) / 1024:.0f} MB, propia y sin archivo {sum(p['anon'] + p['compartida'] for p in d['procesos']) / 1024:.0f} MB, {len(d['procesos'])} procesos")
    for nombre, (pss, anon, archivo, compartida, n) in sorted(juntos.items(), key=lambda x: -x[1][0])[:32]:
        print(f"   {pss / 1024:7.1f} MB  (propia {anon / 1024:6.1f} · archivos {archivo / 1024:6.1f} · compartida {compartida / 1024:5.1f})  {nombre} ×{n}")
    sys.stdout.flush()


def principal():
    imagen, carpeta, nombres = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
    carpeta.mkdir(parents=True, exist_ok=True)
    disco = instalar(imagen, carpeta)
    preparar(disco)
    for nombre in ["asentar", *nombres]:
        caso = {"nombre": nombre, **BEELINK, **CASOS[nombre]}
        suelto = nombre == "asentar"
        print(f"\n######## {nombre}", flush=True)
        maquina = Maquina(disco, carpeta, caso, suelto)
        try:
            bien = maquina.seguir(1900 if suelto else 5400)
        finally:
            maquina.apagar()
        print("terminó bien" if bien else "NO terminó: " + (carpeta / "qemu.log").read_text(errors="replace")[-600:], flush=True)
        if suelto and not bien:
            sys.exit(1)


if __name__ == "__main__":
    principal()
