#!/usr/bin/env python3
"""Instala una imagen, la enciende y graba su pantalla desde fuera: cuánto tarda en arrancar, en dejar listo el
escritorio y en abrir cada ventana (ver tiempos_invitado.py, que es lo que corre adentro).

    tiempos.py IMAGEN CARPETA CASO [CASO…]

Es una medición de una sola vez: no forma parte de Andromeda ni publica nada.
"""
import base64
import gzip
import io
import json
import re
import shutil
import socket
import sys
import threading
import time
from pathlib import Path

import memoria
import numpy as np
from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent
EQUIPO = {"hilos": 4, "ram": 12288, "pantalla": (1920, 1080)}
CASOS = {
    "asentar": {"antes": ["sin-steam"], "durante": ["asentar"]},
    "arranque-1": {"antes": ["sin-steam"], "durante": ["arranque"]},
    "arranque-2": {"antes": ["sin-steam"], "durante": ["arranque"]},
    "arranque-3": {"antes": ["sin-steam"], "durante": ["arranque"]},
    "ventanas": {"antes": ["sin-steam"], "durante": ["ventanas"]},
    "ventanas-ab": {"antes": ["sin-steam"], "durante": ["ventanas-ab"]},
    **{f"arranque-{v}{n}": {"antes": ["sin-steam"], "durante": ["arranque"], "variante": v} for v in "abc" for n in (1, 2, 3, 4)},
}
CHICO = (240, 135)


VELOZ = AQUI / "veloz"
PLASMOIDES = "usr/share/plasma/plasmoids"


def variar(disco, cual):
    """Pone en el disco lo que se propone para arrancar más rápido («b»), eso y lo de la memoria de fábrica («c»), o nada
    («a», como está hoy)."""
    with memoria.abierto(disco) as raiz:
        # Tras el primer arranque hay dos instalaciones de lo mismo (Bazzite cambia los argumentos del núcleo): en las dos.
        todos = sorted((raiz / "ostree/deploy/default/deploy").glob("*.[0-9]/etc"))
        casa = raiz / "ostree/deploy/default/var/home/prueba/.local/share/plasma/plasmoids"
        puestos = []
        for etc in todos:
            for grupo, variantes in (("etc", "bc"), ("etc-c", "c")):
                for f in sorted(x for x in (VELOZ / grupo).rglob("*") if x.is_file()):
                    destino = etc / f.relative_to(VELOZ / grupo)
                    if cual in variantes:
                        etiqueta = "udev_rules_t" if "udev" in destino.parts else "systemd_unit_file_t"
                        memoria.escribir(destino, f.read_text(), etiqueta)
                        memoria.etiquetar(destino.parent, etiqueta)
                        puestos.append(str(destino.relative_to(etc.parent.parent)))
                    else:
                        destino.unlink(missing_ok=True)
            for servicio in ("input-remapper", "cardwired", "ds-inhibit"):
                mascara = etc / f"systemd/system/{servicio}.service"
                if cual == "c" and not mascara.is_symlink():
                    mascara.symlink_to("/dev/null")
                    memoria.etiquetar(mascara, "systemd_unit_file_t")
                    puestos.append(str(mascara.relative_to(etc.parent.parent)))
                elif cual != "c" and mascara.is_symlink():
                    mascara.unlink()
        # Las dos tarjetas del escritorio que cargaban la biblioteca del sonido al iniciar la sesión.
        for nombre in ("org.andromeda.ideas", "org.andromeda.metronomo"):
            if cual in "bc":
                shutil.copytree(AQUI.parent / "system_files" / PLASMOIDES / nombre, casa / nombre, dirs_exist_ok=True)
                shutil.copytree(VELOZ / PLASMOIDES / nombre, casa / nombre, dirs_exist_ok=True)
            elif (casa / nombre).exists():
                shutil.rmtree(casa / nombre)
        print(f"   variante {cual}:", [p[56:] for p in puestos], sorted(x.name for x in casa.glob("*")) if casa.exists() else [], flush=True)


class Grabadora(threading.Thread):
    """Un retrato de la pantalla cada pocos cientos de segundo, en chico, con la hora de fuera."""

    def __init__(self, enchufe, carpeta):
        super().__init__(daemon=True)
        self.archivo, self.cuadros, self.sigue = carpeta / "cuadro.ppm", [], True
        self.qmp = socket.socket(socket.AF_UNIX)
        self.qmp.connect(str(enchufe))
        self.lector = self.qmp.makefile("r")
        self.lector.readline()
        self.orden("qmp_capabilities")
        self.pausa = 0.07

    def orden(self, nombre, **argumentos):
        self.qmp.sendall(json.dumps({"execute": nombre, "arguments": argumentos}).encode() + b"\n")
        while True:
            r = json.loads(self.lector.readline())
            if "return" in r or "error" in r:
                return r

    def run(self):
        while self.sigue:
            t = time.monotonic()
            try:
                if "error" not in self.orden("screendump", filename=str(self.archivo)):
                    self.cuadros.append((t, self.leer()))
            except (OSError, ValueError):
                return
            time.sleep(max(0.0, self.pausa - (time.monotonic() - t)))

    def leer(self):
        crudo = self.archivo.read_bytes()
        m = re.match(rb"P6\s+(\d+)\s+(\d+)\s+255\s", crudo)
        ancho, alto = int(m[1]), int(m[2])
        foto = np.frombuffer(crudo, np.uint8, offset=m.end()).reshape(alto, ancho, 3)
        # El promedio de cada cuadrito: un solo punto se perdería lo delgado.
        px, py = ancho // CHICO[0], alto // CHICO[1]
        if ancho % CHICO[0] == 0 and alto % CHICO[1] == 0:
            return foto[::max(1, py // 2), ::max(1, px // 2)][:2 * CHICO[1], :2 * CHICO[0]].reshape(CHICO[1], 2, CHICO[0], 2, 3).mean((1, 3)).astype(np.uint8)
        return np.asarray(Image.fromarray(foto).resize(CHICO, Image.BOX))

    def entre(self, a, b):
        return [(t, c) for t, c in self.cuadros if a <= t <= b]


def cambia(a, b, cuanto=18):
    """Qué parte de la pantalla es distinta, en %."""
    return 100 * float((np.abs(a.astype(np.int16) - b).max(2) > cuanto).mean())


def hoja(cuadros, t0, nombre, columnas=6):
    """Los retratos que cambian, en una sola hoja con su hora."""
    elegidos = []
    for t, c in cuadros:
        if not elegidos or cambia(elegidos[-1][1], c) > 2.5:
            elegidos.append((t, c))
    if len(elegidos) > 30:
        paso = len(elegidos) / 30
        elegidos = [elegidos[int(i * paso)] for i in range(29)] + [elegidos[-1]]
    filas = -(-len(elegidos) // columnas)
    papel = Image.new("RGB", (columnas * 250, filas * 158), "#111")
    lapiz = ImageDraw.Draw(papel)
    for i, (t, c) in enumerate(elegidos):
        x, y = (i % columnas) * 250 + 5, (i // columnas) * 158 + 18
        papel.paste(Image.fromarray(c), (x, y))
        lapiz.text((x, y - 14), f"{t - t0:.2f} s", fill="#fff")
    tira = io.BytesIO()
    papel.save(tira, "WEBP", quality=72)
    letras = base64.b64encode(tira.getvalue()).decode()
    print(f"RETRATO-INICIO {nombre}")
    for i in range(0, len(letras), 3000):
        print(letras[i:i + 3000])
    print("RETRATO-FIN", flush=True)


class Maquina(memoria.Maquina):
    def __init__(self, disco, carpeta, caso, suelto):
        self.t_encendido = time.monotonic()
        (carpeta / "qmp-foto").unlink(missing_ok=True)
        super().__init__(disco, carpeta, caso, suelto)
        self.desfase, self.eventos = None, []
        self.graba = None
        if not suelto:
            self.graba = Grabadora(carpeta / "qmp-foto", carpeta)
            self.graba.start()

    def afuera(self, encendido):
        """La hora de aquí para una hora de adentro (segundos desde que arrancó su núcleo)."""
        return encendido + self.desfase

    def seguir(self, limite):
        leido, pedazos, t0, bien = 0, [], time.monotonic(), False
        while time.monotonic() - t0 < limite:
            apagada = self.proceso.poll() is not None
            texto = self.serie.read_bytes()
            ahora = time.monotonic()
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
                self.recibe(dato, ahora, ahora - t0)
                bien = bien or dato["que"] == "fin"
            leido = entero
            if apagada:
                return bien
            time.sleep(0.02)
        print(f"   se acabó el tiempo ({limite} s)", flush=True)
        self.retrato(f"atorada-{self.caso['nombre']}")
        return False

    def recibe(self, dato, ahora, t):
        if dato["que"] == "reloj":
            d = ahora - dato["encendido"]
            self.desfase = d if self.desfase is None else min(self.desfase, d)
        elif dato["que"] == "arranque-listo":
            self.arranque(dato)
        elif dato["que"] == "ventana":
            self.ventana(dato)
        else:
            self.atender(dato, t)

    def arranque(self, dato):
        """Lo que se vio desde que se encendió hasta que el escritorio quedó completo."""
        nucleo = self.afuera(0.0)
        cuadros = self.graba.entre(self.t_encendido, time.monotonic())
        final = np.median(np.stack([c for t, c in cuadros[-40:]]), axis=0).astype(np.uint8)
        resto = [cambia(final, c) for t, c in cuadros]
        piso = float(np.median(resto[-40:]))
        completo = next((t for (t, _), r, s in zip(cuadros, resto, zip(resto[1:], resto[2:], resto[3:])) if max(r, *s) <= piso + 1.5), None)
        primero = next((t for (t, _), r in zip(cuadros, resto) if r < 60), None)
        print(f"== {self.caso['nombre']}: el núcleo arranca {nucleo - self.t_encendido:.2f} s después de encender; desde ahí, "
              f"escritorio completo a los {completo - nucleo if completo else -1:.2f} s (piso {piso:.1f} %)", flush=True)
        serie = [[round(t - nucleo, 2), round(r, 1), round(float(c.mean()), 1)] for (t, c), r in zip(cuadros, resto)]
        memoria.Maquina.atender(self, {"que": "pantalla", "etiqueta": "arranque", "serie": serie, "primero": primero and round(primero - nucleo, 2), "completo": completo and round(completo - nucleo, 2)}, 0)
        hoja([(t, c) for t, c in cuadros if t < (completo or cuadros[-1][0]) + 4], nucleo, f"arranque-{self.caso['nombre']}")
        self.graba.cuadros = []

    def ventana(self, dato):
        """Cuándo se vio lo primero de la ventana y cuándo quedó completa."""
        t0 = self.afuera(dato["t"])
        fin = self.afuera(dato["fin"])
        antes = [c for t, c in self.graba.entre(t0 - 1.2, t0)]
        cuadros = self.graba.entre(t0, fin)
        if not antes or len(cuadros) < 20:
            print("   sin cuadros para", dato["nombre"], flush=True)
            return
        nada = np.median(np.stack(antes), axis=0).astype(np.uint8)
        final = np.median(np.stack([c for t, c in cuadros[-20:]]), axis=0).astype(np.uint8)
        distinto = [cambia(nada, c) for t, c in cuadros]
        falta = [cambia(final, c) for t, c in cuadros]
        piso = float(np.median(falta[-20:]))
        tope = max(distinto)
        primero = next((t for (t, _), d in zip(cuadros, distinto) if d > max(3.0, 0.12 * tope)), None)
        completo = next((t for (t, _), r, s in zip(cuadros, falta, zip(falta[1:], falta[2:], falta[3:])) if max(r, *s) <= piso + 1.0), None)
        serie = [[round(t - t0, 2), round(d, 1), round(f, 1)] for (t, _), d, f in zip(cuadros, distinto, falta)]
        print(f"== ventana {dato['nombre']} vez {dato['vez']}: se ve a los {primero - t0 if primero else -1:.2f} s, completa a los {completo - t0 if completo else -1:.2f} s "
              f"(cambia el {tope:.0f} %, piso {piso:.1f} %)", flush=True)
        memoria.Maquina.atender(self, {**dato, "etiqueta": f"{dato['nombre']}-{dato['vez']}", "serie": serie, "primero": primero and round(primero - t0, 2), "completo": completo and round(completo - t0, 2)}, 0)
        hoja([(t, c) for t, c in cuadros if t < (completo or fin) + 1.0], t0, f"ventana-{dato['nombre']}-{dato['vez']}")
        self.graba.cuadros = [x for x in self.graba.cuadros if x[0] > fin - 2]

    def apagar(self):
        if self.graba:
            self.graba.sigue = False
        super().apagar()


def principal():
    imagen, carpeta, nombres = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
    carpeta.mkdir(parents=True, exist_ok=True)
    memoria.AQUI = AQUI
    disco = memoria.instalar(imagen, carpeta)
    memoria.ANTES = memoria.ANTES.replace("invitado.py antes", "tiempos_invitado.py antes")
    memoria.DURANTE = memoria.DURANTE.replace("/var/lib/medir/invitado.py", "/var/lib/medir/tiempos_invitado.py")
    memoria.preparar(disco)
    with memoria.abierto(disco) as raiz:
        etc = next((raiz / "ostree/deploy/default/deploy").glob("*.0/etc"))
        var = raiz / "ostree/deploy/default/var"
        memoria.escribir(var / "lib/medir/tiempos_invitado.py", (AQUI / "tiempos_invitado.py").read_text(), "bin_t", 0o755)
        for f in sorted((VELOZ / "usr").rglob("*")):
            if f.is_file():
                memoria.escribir(var / "lib/medir/veloz" / f.relative_to(VELOZ), f.read_text(), "var_lib_t", f.stat().st_mode & 0o777)
        # Lo que anota el uso del procesador y cada programa que termina, desde lo más temprano que se puede.
        memoria.escribir(etc / "systemd/system/medir-muestra.service", "[Unit]\nDescription=Medir el arranque\nDefaultDependencies=no\nAfter=local-fs.target\nBefore=sysinit.target shutdown.target\nConflicts=shutdown.target\n"
                         "[Service]\nType=simple\nRuntimeDirectory=medir\nRuntimeDirectoryPreserve=yes\nExecStart=/usr/bin/python3 -S /var/lib/medir/tiempos_invitado.py muestra\n[Install]\nWantedBy=sysinit.target\n", "systemd_unit_file_t")
        enlace = etc / "systemd/system/sysinit.target.wants/medir-muestra.service"
        enlace.parent.mkdir(exist_ok=True)
        enlace.symlink_to("/etc/systemd/system/medir-muestra.service")
        memoria.etiquetar(enlace, "systemd_unit_file_t")
    # La grabadora habla con QEMU por su propio enchufe.
    memoria.EXTRA += ["-qmp", "unix:{carpeta}/qmp-foto,server=on,wait=off"]
    for nombre in ["asentar", *nombres]:
        caso = {"nombre": nombre, **EQUIPO, **CASOS[nombre]}
        suelto = nombre == "asentar"
        print(f"\n######## {nombre}", flush=True)
        if caso.get("variante"):
            variar(disco, caso["variante"])
        maquina = Maquina(disco, carpeta, caso, suelto)
        try:
            bien = maquina.seguir(1900 if suelto else 3600)
        finally:
            maquina.apagar()
        print("terminó bien" if bien else "NO terminó: " + (carpeta / "qemu.log").read_text(errors="replace")[-600:], flush=True)
        if suelto and not bien:
            sys.exit(1)


if __name__ == "__main__":
    principal()
