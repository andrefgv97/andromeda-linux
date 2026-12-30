"""El fusible: si la memoria se acaba, cae el modelo y no lo que se estaba haciendo. Y que lo fijo (Ollama, el escritorio, el
sonido) diga lo mismo con la perilla en cualquier posición."""

import errno
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from apoyo import RAIZ

from andromeda import comun, fusible, ia, modo, ocupado

GB = 1 << 30
MOTOR = """import time
suyo = bytearray(%d << 20)
time.sleep(60)
"""


class Proc:
    """Un /proc de mentira, con los programas que haga falta."""

    def __init__(self, caso):
        carpeta = tempfile.TemporaryDirectory()
        caso.addCleanup(carpeta.cleanup)
        self.raiz = Path(carpeta.name)

    def pon(self, pid, programa, *orden, anon=0, grafica=None, puntaje=200):
        d = self.raiz / str(pid)
        (d / "fdinfo").mkdir(parents=True)
        (d / "comm").write_text(programa[:15] + "\n")
        (d / "cmdline").write_bytes(b"\0".join(x.encode() for x in (orden or (programa,))) + b"\0")
        (d / "status").write_text(f"Name:\t{programa}\nRssAnon:\t{anon >> 10} kB\nRssFile:\t9999999 kB\nRssShmem:\t0 kB\nVmSwap:\t0 kB\n")
        (d / "oom_score_adj").write_text(f"{puntaje}\n")
        if grafica:
            (d / "fdinfo/9").write_text("drm-driver:\tamdgpu\ndrm-client-id:\t%d\ndrm-pdev:\t0000:c4:00.0\ndrm-resident-vram:\t%d KiB\ndrm-resident-gtt:\t%d KiB\n" % (pid, grafica[0] >> 10, grafica[1] >> 10))
        return self

    def puntaje(self, pid):
        return int((self.raiz / str(pid) / "oom_score_adj").read_text())


class Elegir(unittest.TestCase):
    def setUp(self):
        self.p = Proc(self)
        sin = mock.patch.object(ia, "tarjetas", lambda raiz=None: [])
        sin.start()
        self.addCleanup(sin.stop)

    def test_quien_es_un_motor(self):
        for pid, nombre, *orden in ((10, "llama-server"), (11, "llama-cli"), (12, "llama", "llama", "serve"), (13, "ollama", "/usr/bin/ollama", "serve"), (14, "ollama", "/usr/bin/ollama", "runner", "--model", "x"),
                                    (15, "firefox"), (16, "ardour9"), (17, "llamando")):
            self.p.pon(pid, nombre, *orden)
        self.assertEqual([m["pid"] for m in fusible.motores(self.p.raiz)], [10, 11, 12, 14], "el Ollama que contesta se queda abierto")

    def test_se_marca_al_que_devolveria_memoria(self):
        self.p.pon(20, "llama-server", anon=GB // 16, grafica=(GB, 9 * GB))      # en una integrada: lo suyo es memoria del equipo
        self.p.pon(21, "llama-cli", anon=3 * GB)                                 # en el procesador
        self.p.pon(22, "llama-server", anon=GB // 16, grafica=(20 * GB, 0))      # en una tarjeta: cerrarlo no ayudaría
        self.p.pon(23, "ardour9", anon=6 * GB)
        self.assertEqual([m["pid"] for m in fusible.fundibles(self.p.raiz)], [20, 21])
        self.assertEqual(fusible.marcar(self.p.raiz), 2)
        self.assertEqual([self.p.puntaje(x) for x in (20, 21, 22, 23)], [1000, 1000, 200, 200])

    def test_si_el_nucleo_no_dice_de_quien_es(self):
        self.p.pon(30, "ollama", "/usr/bin/ollama", "runner")
        self.assertEqual(fusible.fundibles(self.p.raiz), [])
        with tempfile.TemporaryDirectory() as t, mock.patch.object(ia, "tarjetas", lambda raiz=None: [Path(t)]):
            Path(t, "mem_info_gtt_used").write_text(str(11 * GB))
            self.assertEqual([m["pid"] for m in fusible.fundibles(self.p.raiz)], [30])

    def test_a_quien_graba_se_le_cuida(self):
        self.p.pon(40, "ardour9").pon(41, "firefox")
        self.assertEqual(fusible.cuidar({40, 999}, self.p.raiz), 1)
        self.assertEqual((self.p.puntaje(40), self.p.puntaje(41)), (100, 200))

    def test_quien_graba(self):
        def nodo(ident, cliente, **p):
            return {"id": ident, "info": {"state": "running", "props": {"client.id": cliente, **{k.replace("_", "."): v for k, v in p.items()}}}}
        lista = [{"id": 1, "info": {"props": {"pipewire.sec.pid": 700, "application.process.id": 2}}}, {"id": 2, "info": {"props": {"pipewire.sec.pid": 50, "client.api": "pipewire-pulse"}}},
                 {"id": 3, "info": {"props": {"pipewire.sec.pid": 800}}},
                 nodo(10, 1, client_api="jack", node_name="ardour"), nodo(11, 2, media_class="Stream/Input/Audio", node_name="audacity", **{"application.process.id": "701"}),
                 nodo(12, 3, media_class="Stream/Output/Audio", node_name="firefox")]
        self.assertEqual(ocupado.quienes_graban(lista), {700, 701}, "con su número de verdad, aunque venga en un flatpak o hable con PulseAudio")


class Cuando(unittest.TestCase):
    def memoria(self, libre, intercambio=16, queda=16):
        return {"total": 27 * GB, "libre": int(libre * GB), "usada": 0, "intercambio": intercambio * GB, "intercambio_libre": int(queda * GB)}

    def test_el_audio_va_primero(self):
        self.assertFalse(fusible.agotada(self.memoria(1.0, queda=2), pronto=True), "todavía hay")
        self.assertTrue(fusible.agotada(self.memoria(0.5, queda=15), pronto=True))
        # En el modo IA se le saca provecho al intercambio antes de soltar el modelo que se está usando.
        self.assertFalse(fusible.agotada(self.memoria(0.5, queda=15), pronto=False))
        self.assertTrue(fusible.agotada(self.memoria(0.5, queda=7), pronto=False))
        self.assertTrue(fusible.agotada(self.memoria(0.5, intercambio=0, queda=0), pronto=False), "sin intercambio no hay qué esperar")

    def test_el_piso(self):
        self.assertEqual([round(fusible.piso(x * GB) / 2**20) for x in (4, 8, 16, 32, 128)], [384, 384, 410, 819, 3277])

    def test_lo_que_se_le_pide_al_nucleo(self):
        que, detenido, ventana = fusible.AVISO.split()
        self.assertIn(que, ("some", "full"))
        self.assertEqual(int(ventana) % 2_000_000, 0, "sin ser administrador, de 2 en 2 segundos")
        self.assertTrue(500_000 <= int(ventana) <= 10_000_000 and int(detenido) < int(ventana))

    def test_el_nucleo_lo_acepta(self):
        try:
            prueba = os.open(fusible.PRESION, os.O_RDWR | os.O_NONBLOCK)
            self.addCleanup(os.close, prueba)
            os.write(prueba, fusible.AVISO.encode() + b"\0")
        except OSError as error:
            self.assertNotEqual(error.errno, errno.EINVAL, "no entiende lo que se le pide")
            self.skipTest(f"aquí no se puede vigilar: {error}")
        f = fusible.Fusible(lambda fuera: None, pronto=True)
        try:
            puesto = f.poner()
        except ImportError:
            self.skipTest("sin GLib")
        self.assertEqual((puesto, f.puesto), (True, True))
        f.quitar()
        self.assertFalse(f.puesto or f.fuentes)


class Fundir(unittest.TestCase):
    """Con programas de verdad que se llaman como un motor."""

    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.casa = Path(carpeta.name)
        for que, valor in ((ia, {"tarjetas": lambda raiz=None: [], "_de_ollama_encendido": lambda: "http://127.0.0.1:9", "PUERTOS": (9,)}),
                           (fusible, {"motores": lambda raiz="/proc": [m for m in self.todos(raiz) if m["pid"] in self.mios]})):
            parche = mock.patch.multiple(que, **valor)
            parche.start()
            self.addCleanup(parche.stop)
        self.mios = set()

    todos = staticmethod(fusible.motores)

    def abre(self, megas, *orden, sordo=False):
        """Un «llama-server» que ocupa tantos MB. El sordo no hace caso cuando se le pide que se vaya."""
        ruta = self.casa / "llama-server"
        if not ruta.exists():
            shutil.copy(sys.executable, ruta)
        p = subprocess.Popen([ruta, "-c", ("import signal; signal.signal(15, signal.SIG_IGN)\n" if sordo else "") + MOTOR % megas, *orden], stderr=subprocess.PIPE, env={**os.environ, "PYTHONHOME": sys.base_prefix})
        self.addCleanup(p.stderr.close)
        self.addCleanup(p.wait)
        self.addCleanup(p.kill)
        self.mios.add(p.pid)
        hasta = time.monotonic() + 10
        while fusible.pesa(p.pid) < megas << 20:
            self.assertIsNone(p.poll(), p.stderr.read() if p.poll() is not None else "")
            self.assertLess(time.monotonic(), hasta)
            time.sleep(0.02)
        return p

    def test_se_va_el_que_estorba_y_nadie_mas(self):
        grande, chico = self.abre(420, "--port", "9", "--alias", "grande"), self.abre(40)
        self.assertEqual(fusible.marcar(), 1)
        self.assertEqual(Path(f"/proc/{grande.pid}/oom_score_adj").read_text().strip(), "1000")
        fuera = fusible.fundir(basta=lambda: grande.poll() is not None)
        self.assertEqual([(m["nombre"], m["motor"], m["cerrado"]) for m in fuera], [("grande", "llama.cpp", True)])
        self.assertGreaterEqual(fuera[0]["bytes"], 420 << 20)
        self.assertEqual((grande.poll(), chico.poll()), (-15, None))

    def test_uno_que_no_hace_caso(self):
        p = self.abre(300, sordo=True)
        with mock.patch.object(fusible, "PACIENCIA", 0.3):
            self.assertTrue(fusible.fundir(basta=lambda: p.poll() is not None))
        self.assertEqual(p.poll(), -9)

    def test_sin_modelos_no_se_cierra_nada(self):
        p = self.abre(20)
        self.assertEqual(fusible.fundir(basta=lambda: False), [])
        self.assertIsNone(p.poll())

    def test_primero_se_le_pide_al_motor(self):
        pedidos, hay = [], [{"nombre": "qwen3:8b", "motor": "Ollama", "bytes": 6 * GB, "suelta": True, "donde": "x"}]
        with mock.patch.multiple(fusible, fundibles=lambda raiz="/proc": [{"pid": 1, "programa": "ollama", "pesa": 6 * GB}]), \
                mock.patch.multiple(ia, cargados=lambda raiz="/proc": hay, soltar=lambda lista: (pedidos.append(lista), (lista, []))[1]):
            fuera = fusible.fundir(basta=lambda: bool(pedidos))
        self.assertEqual((pedidos, [(m["nombre"], m["cerrado"]) for m in fuera]), ([hay], [("qwen3:8b", False)]), "el programa se queda abierto")

    def test_se_dice_en_los_dos_idiomas(self):
        for es in (True, False):
            dicho = []
            with mock.patch.multiple(comun, ES=es, avisar=lambda *a, **k: dicho.append(a)):
                dato = fusible.anotar([{"nombre": "qwen3:8b", "motor": "Ollama", "bytes": 6 * GB, "cerrado": False}])
                hasta = time.monotonic() + 5
                while not dicho and time.monotonic() < hasta:
                    time.sleep(0.01)
                luz = next(x for x in modo.luces("ia", {"fusible": True}, fundido=dato) if x["clave"] == "fusible")
            self.assertIn("qwen3:8b", dicho[0][0])
            self.assertIn("6.0 GB", dicho[0][1])
            self.assertEqual(luz["como"], "fundido")
            self.assertRegex(luz["dice"], r"qwen3:8b.{10,}$")


class Fijo(unittest.TestCase):
    """Lo que vale sin ningún modo puesto."""

    def ajustes(self, unidad, de_quien="user"):
        return (RAIZ / "usr/lib/systemd" / de_quien / f"{unidad}.service.d/10-andromeda.conf").read_text()

    def test_ollama_cae_primero(self):
        for unidad, de_quien in (("ollama", "system"), ("ollama", "user"), ("homebrew.ollama", "user")):
            self.assertRegex(self.ajustes(unidad, de_quien), rf"(?m)^OOMScoreAdjust={fusible.PRIMERO}$")

    def test_el_escritorio_y_el_sonido_al_final(self):
        for unidad in ("plasma-kwin_wayland", "plasma-plasmashell", "pipewire", "pipewire-pulse", "wireplumber"):
            texto = self.ajustes(unidad)
            self.assertRegex(texto, rf"(?m)^OOMScoreAdjust={fusible.ULTIMO}$")
            self.assertIn("\nManagedOOMPreference=avoid\n", texto)
            if RAIZ == Path("/"):
                self.assertTrue(Path(f"/usr/lib/systemd/user/{unidad}.service").exists(), f"{unidad} cambió de nombre: la protección no le llega a nadie")

    def test_quien_vigila_no_se_va_al_intercambio(self):
        for unidad in ("andromeda-modo", "andromeda-estudio"):
            texto = (RAIZ / f"usr/lib/systemd/user/{unidad}.service").read_text()
            self.assertTrue(re.search(r"(?m)^MemorySwapMax=0$", texto) and re.search(rf"(?m)^OOMScoreAdjust={fusible.ULTIMO}$", texto))


if __name__ == "__main__":
    unittest.main()
