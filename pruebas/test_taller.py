"""Lo que un agente tiene en su cabina para trabajar sin ventanas: su terminal, los programas que se
instala, cuánta memoria le toca y que el equipo no se duerma a media orden. Sin pantalla.

El interior de la cabina es el de verdad. Donde se puede (Bubblewrap), corre en su espacio aislado."""

import io
import json
import os
import re
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stdout, suppress
from pathlib import Path
from unittest import mock

from apoyo import PYTHON, RAIZ, cargar
from escritorio import Escritorio, espera
from test_cabinas import ConCasa

from andromeda import cabina_mcp, cabinas, encargos, trabajos

try:
    from andromeda import cabina_servicio, wayland
except ImportError:                      # sin python3-dbus
    cabina_servicio = None

cabina = cargar("usr/bin/andromeda-cabina")
ATAJO = RAIZ / "usr/libexec/andromeda-cabina-atajo"
INTERIOR = RAIZ / "usr/libexec/andromeda-cabina-interior"
GB = cabinas.GB


class Terminal(unittest.TestCase):
    """Las órdenes, sin cabina."""

    def setUp(self):
        carpeta = tempfile.TemporaryDirectory(prefix="andromeda-terminal-")
        self.addCleanup(carpeta.cleanup)
        self.casa = Path(os.path.realpath(carpeta.name))
        self.terminal = trabajos.Terminal(self.casa, {"PATH": os.environ["PATH"], "HOME": str(self.casa), "LC_ALL": "C.UTF-8"})
        self.addCleanup(self.terminal.cerrar)

    def corre(self, orden, carpeta="", tope=20):
        r = self.terminal.correr(orden, carpeta)
        if r.get("error"):
            return r
        limite = time.monotonic() + tope
        while self.terminal.mirar(r["trabajo"])["sigue"] and time.monotonic() < limite:
            time.sleep(0.01)
        return self.terminal.mirar(r["trabajo"], leer=True)

    def test_lo_que_dice_y_como_termina(self):
        r = self.corre("echo \"dos  espacios\" 'y \"comillas\"'; echo mal >&2; exit 3")
        self.assertEqual((r["texto"], r["codigo"], r["sigue"], r["fondo"]), ("dos  espacios y \"comillas\"\nmal\n", 3, False, False))
        self.assertEqual(self.corre("cat")["texto"], "")                       # no hay quien conteste: no se queda esperando
        self.assertEqual(self.corre("if")["codigo"], 2)
        self.assertEqual(self.corre("echo $TERM $PAGER $#; echo $0")["texto"], "dumb cat 0\nbash\n")

    def test_se_acuerda_de_la_carpeta(self):
        (self.casa / "Canción" / "tomas").mkdir(parents=True)
        self.assertEqual(self.corre("cd Canción && pwd")["texto"], f"{self.casa}/Canción\n")
        self.assertEqual(self.corre("X=1; cd tomas; exit 1")["carpeta"], f"{self.casa}/Canción/tomas")
        self.assertEqual(self.corre("echo \"$X\"; pwd")["texto"], f"\n{self.casa}/Canción/tomas\n")
        self.assertEqual(self.corre("pwd", "..")["texto"], f"{self.casa}/Canción\n")
        self.assertEqual(self.corre("pwd", str(self.casa))["texto"], f"{self.casa}\n")
        self.assertEqual(self.corre("pwd", "no existe")["error"], "carpeta")
        self.corre("cd Canción/tomas; rmdir ../tomas")                          # se quedó sin piso
        self.assertEqual(self.corre("pwd")["texto"], f"{self.casa}\n")
        # Lo de antes de «cd» no se pierde si la orden todavía corre: la nueva empieza donde iba.
        self.terminal.correr("cd /; sleep 5")
        self.assertEqual(self.corre("pwd")["texto"], f"{self.casa}\n")

    def test_en_limpio(self):
        self.assertEqual(self.corre(r"printf '\033[1;31mrojo\033[0m\n 10%%\r 50%%\r100%%\nlisto\r\n\033]0;título\007fin'")["texto"], "rojo\n100%\nlisto\nfin")
        self.assertEqual(self.corre(r"printf 'a\xffb ñ'")["texto"], "a\ufffdb ñ")

    def test_una_salida_enorme_se_recorta_y_se_cuenta(self):
        r = self.corre("seq 1 100000")
        self.assertTrue(r["texto"].startswith("1\n2\n3\n") and r["texto"].endswith("99999\n100000\n"))
        faltan = int(re.search(r"\[… (\d+) ", r["texto"])[1])
        self.assertEqual(len(re.sub(r"\n\[….*\]\n", "", r["texto"])) + faltan, 588_895)
        self.assertLess(len(r["texto"]), 21_000)
        self.assertEqual(self.terminal.mirar(r["trabajo"], leer=True)["texto"], "")          # lo leído no se repite
        self.assertTrue(r["ultimo"].endswith("99999\n100000\n") and len(r["ultimo"]) <= trabajos.PANTALLA)

    def test_la_que_tarda_se_queda_corriendo(self):
        n = self.terminal.correr("echo uno; sleep 0.4; echo dos; exec sleep 60")["trabajo"]
        espera(lambda: "uno" in self.terminal.mirar(n)["ultimo"])
        self.assertEqual(self.terminal.mirar(n, leer=True)["texto"], "uno\n")
        self.assertEqual(self.corre("echo mientras")["texto"], "mientras\n")
        espera(lambda: "dos" in self.terminal.mirar(n)["ultimo"])
        self.assertEqual([(t["trabajo"], t["sigue"]) for t in self.terminal.lista()], [(n, True), (n + 1, False)])
        r = self.terminal.mirar(n, leer=True, parar=True)
        self.assertEqual((r["texto"], r["sigue"], r["codigo"], self.terminal.vivos()), ("dos\n", False, -15, 0))

    def test_lo_que_deja_en_el_fondo(self):
        r = self.corre("exec 3>&1; (exec sleep 60) & echo servidor")
        self.assertEqual((r["texto"], r["sigue"], r["codigo"], r["fondo"]), ("servidor\n", False, 0, True))
        self.assertEqual(self.terminal.vivos(), 1)
        self.terminal.mirar(r["trabajo"], parar=True)
        espera(lambda: self.terminal.vivos() == 0)

    def test_lo_que_no_se_puede(self):
        self.assertEqual([self.terminal.correr(o)["error"] for o in ("", "  \n", "a\0b", "x" * 200_000, "echo \ud800")], ["vacia", "vacia", "vacia", "larga", "abrir"])
        self.assertEqual(self.terminal.mirar(99), {"error": "no-existe"})
        with mock.patch.object(trabajos, "A_LA_VEZ", 2):
            self.assertEqual([self.terminal.correr("exec sleep 30").get("error") for _ in range(3)], [None, None, "muchas"])

    def test_olvida_las_viejas(self):
        with mock.patch.object(trabajos, "SE_ACUERDA", 3):
            n = self.terminal.correr("exec sleep 30", numero=7)["trabajo"]
            self.assertEqual(n, 7)                                                # el número lo lleva la cabina
            for _ in range(6):
                self.corre("true")
            self.corre("true")
        self.assertIn(n, self.terminal.trabajos)
        self.assertLessEqual(len(self.terminal.trabajos), 5)


@unittest.skipUnless(all(map(shutil.which, ("tar", "zstd", "flock"))), "hacen falta tar, zstd y flock")
class Atajo(unittest.TestCase):
    """Lo que contestan «brew» y «sudo» adentro."""

    def setUp(self):
        carpeta = tempfile.TemporaryDirectory(prefix="andromeda-atajo-")
        self.addCleanup(carpeta.cleanup)
        self.base = Path(carpeta.name)
        (self.base / "taller").mkdir()
        for nombre in ("brew", "sudo", "apt-get"):
            os.symlink(ATAJO, self.base / nombre)

    def empacar(self, dentro="home/linuxbrew/.linuxbrew", nombre="homebrew.tar.zst"):
        raiz = self.base / "paquete"
        shutil.rmtree(raiz, ignore_errors=True)
        (raiz / dentro / "bin").mkdir(parents=True)
        (raiz / dentro / "Homebrew/bin").mkdir(parents=True)
        (raiz / dentro / "Homebrew/bin/brew").write_text('#!/bin/sh\necho "brew de mentira: $*"\n')
        (raiz / dentro / "Homebrew/bin/brew").chmod(0o755)
        os.symlink("../Homebrew/bin/brew", raiz / dentro / "bin/brew")
        subprocess.run(["tar", "--zstd", "-cf", str(self.base / nombre), "-C", str(raiz), dentro.split("/")[0]], check=True)

    def llamar(self, *orden, idioma="es_MX.UTF-8", **mas):
        ambiente = {"PATH": os.environ["PATH"], "HOME": str(self.base), "LANG": idioma, "ANDROMEDA_TALLER": str(self.base / "taller"),
                    "ANDROMEDA_HOMEBREW": str(self.base / "homebrew.tar.zst"), **mas}
        r = subprocess.run([str(self.base / orden[0]), *orden[1:]], env=ambiente, capture_output=True, text=True)
        return r.returncode, r.stdout, r.stderr

    def test_no_hay_administrador_y_dice_que_si_hay(self):
        codigo, salida, dice = self.llamar("sudo", "dnf", "install", "vlc")
        self.assertEqual((codigo, salida), (1, ""))
        self.assertIn("sudo: en esta cabina no hay administrador", dice)
        self.assertIn("brew install NOMBRE", dice)
        self.assertIn("brew install NAME", self.llamar("apt-get", "update", idioma="en_US.UTF-8")[2])
        self.assertNotIn("brew", self.llamar("sudo", "-i", ANDROMEDA_CABINA_INTERNET="no")[2])          # sin internet, no lo manda a instalar

    def test_la_primera_vez_prepara_sus_herramientas(self):
        self.empacar()
        codigo, salida, dice = self.llamar("brew", "install", "dos palabras")
        self.assertEqual((codigo, salida), (0, "brew de mentira: install dos palabras\n"))
        self.assertIn("primera vez", dice)
        self.assertEqual(sorted(x.name for x in (self.base / "taller").iterdir()), [".candado", ".linuxbrew"])
        (self.base / "homebrew.tar.zst").unlink()                                    # ya no lo necesita
        self.assertEqual(self.llamar("brew", "list"), (0, "brew de mentira: list\n", ""))

    def test_dos_a_la_vez_y_lo_que_quedo_a_medias(self):
        self.empacar("linuxbrew/.linuxbrew")                                        # así venía en versiones de antes
        (self.base / "taller/.linuxbrew/bin").mkdir(parents=True)                    # se fue la luz a medio camino
        (self.base / "taller/.armando/x").mkdir(parents=True)
        salidas = []
        hilos = [threading.Thread(target=lambda: salidas.append(self.llamar("brew", "--version"))) for _ in range(4)]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
        self.assertEqual({(c, s) for c, s, _ in salidas}, {(0, "brew de mentira: --version\n")})

    def test_si_no_se_puede_lo_dice(self):
        (self.base / "homebrew.tar.zst").write_bytes(b"esto no es un paquete")
        codigo, salida, dice = self.llamar("brew", "install", "x")
        self.assertEqual((codigo, salida), (1, ""))
        self.assertIn("no se pudieron preparar las herramientas", dice)
        self.assertFalse((self.base / "taller/.linuxbrew").exists())
        self.empacar()
        codigo, _, dice = self.llamar("brew", "install", "x", ANDROMEDA_CABINA_INTERNET="no")
        self.assertEqual(codigo, 1)
        self.assertIn("no hay administrador ni internet", dice)
        self.assertEqual(self.llamar("brew", "--version", ANDROMEDA_CABINA_INTERNET="no")[0], 0)        # lo demás no lo necesita


class Memoria(ConCasa):
    def test_el_tope(self):
        with mock.patch.object(cabinas, "memoria_del_equipo", lambda: 16 * GB):
            self.assertEqual([cabinas.memoria_de({"memoria": m}) / GB for m in (None, 0, "x", float("nan"), -3, 4, 1.5, 0.2, 64)], [8, 8, 8, 8, 8, 4, 1.5, 1, 12])
        with mock.patch.object(cabinas, "memoria_del_equipo", lambda: 3 * GB):
            self.assertEqual(cabinas.memoria_de({}), 2 * GB)                       # la mitad no alcanza ni para un navegador
        self.assertEqual(cabinas.tope_de_memoria(2 * GB), ["MemoryMax=2147483648", "MemorySwapMax=1073741824"])
        self.assertEqual([cabinas.en_gb(x * GB) for x in (8, 1.5)], ["8 GB", "1.5 GB"])

    def test_se_guarda_y_se_le_avisa_a_la_que_esta_abierta(self):
        cabinas.nueva("Mezcla")
        with mock.patch.object(cabinas, "memoria_del_equipo", lambda: 16 * GB), mock.patch.object(cabinas, "hablar") as hablar:
            self.assertEqual(cabinas.poner_memoria("mezcla", 4), 4 * GB)
            hablar.assert_not_called()
            self.assertEqual(cabinas.leer("mezcla")["memoria"], 4)
            with mock.patch.object(cabinas, "estado", lambda n: {"lista": True}):
                self.assertEqual(cabinas.poner_memoria("mezcla"), 8 * GB)
            hablar.assert_called_once_with("mezcla", {"hacer": "memoria"})
        self.assertNotIn("memoria", cabinas.leer("mezcla"))

    def test_entre_todas_dejan_un_cuarto(self):
        limites = (RAIZ / "usr/lib/systemd/user/andromeda-cabinas.slice").read_text()
        self.assertIn("\nMemoryMax=75%\n", limites)                                  # lo mismo que cabinas.memoria_de


class LoCorrido(ConCasa):
    def test_la_lista(self):
        cabinas.nueva("Mezcla")
        self.assertEqual(cabinas.comandos("mezcla"), [])
        cabinas.apuntar_comando("mezcla", cuando=1.5, orden="ls\n-la", persona=False)
        cabinas.apuntar_comando("mezcla", cuando=2.5, orden="sleep 9", persona=True)
        cabinas.apuntar_comando("mezcla", de=1.5, codigo=2, tardo=0.1)
        with open(cabinas.carpeta("mezcla") / "comandos.jsonl", "a") as f:
            f.write('{"cuando": 3, "orden": "se fue la l')
        self.assertEqual(cabinas.comandos("mezcla"), [{"cuando": 1.5, "orden": "ls\n-la", "persona": False, "codigo": 2, "tardo": 0.1}, {"cuando": 2.5, "orden": "sleep 9", "persona": True}])
        with mock.patch.object(cabinas, "SE_ACUERDA", 1):
            cabinas.recortar_comandos("mezcla")
        self.assertEqual([c["orden"] for c in cabinas.comandos("mezcla")], ["sleep 9"])
        self.assertEqual((cabinas.carpeta("mezcla") / "comandos.jsonl").stat().st_mode & 0o777, 0o600)

    def test_se_va_con_la_cabina(self):
        cabinas.nueva("Mezcla")
        dura = cabinas.taller("mezcla") / "herramientas" / "solo-leer"
        dura.mkdir(parents=True)
        (dura / "x").write_text("x")
        dura.chmod(0o500)
        with mock.patch.object(cabinas, "sistema", lambda *a: None):
            cabinas.borrar("mezcla")
        self.assertFalse(cabinas.taller("mezcla").exists() or cabinas.carpeta("mezcla").exists())


@unittest.skipUnless(cabina_servicio and shutil.which("dbus-daemon"), "hacen falta python3-dbus y dbus-daemon")
class ConServicio(ConCasa):
    """El servicio de una cabina con su interior de verdad, sin KWin y sin aislar."""

    def setUp(self):
        super().setUp()
        self.temporal = self.casa / "tmp"
        self.temporal.mkdir()
        cabinas.nueva("Mezcla", [(str(self.cancion), "rw")], internet=False)
        self.ordenes = []

        def sistema(*orden):
            self.ordenes.append(" ".join(orden))
            return mock.Mock(stdout="inactive\n", stderr="")
        for donde, que, falso in ((cabinas, "sistema", sistema), (cabina_servicio.comun, "avisar", mock.Mock())):
            parche = mock.patch.object(donde, que, falso)
            parche.start()
            self.addCleanup(parche.stop)
        self.s = cabina_servicio.Servicio("mezcla")
        (self.s.dir / "etc").mkdir(parents=True)
        self.s.publicar = lambda: None
        self.armar()
        self.addCleanup(self.cerrar)

    def proceso(self, clave, orden, **opciones):
        """En lugar de systemd, pasta y Bubblewrap: el interior, aquí mismo."""
        self.args = (self.s.dir / "interior.args").read_bytes().decode().split("\0")
        ambiente = {"PATH": os.environ["PATH"], "HOME": str(cabinas.carpeta("mezcla") / "casa"), "XDG_RUNTIME_DIR": os.environ["XDG_RUNTIME_DIR"], "TMPDIR": str(self.temporal),
                    "LANG": "es_MX.UTF-8", "ANDROMEDA_PYTHON": str(PYTHON)}
        suyo = subprocess.Popen([sys.executable, "-B", str(INTERIOR)], env=ambiente, stdin=subprocess.PIPE, stdout=subprocess.PIPE, start_new_session=True)
        self.addCleanup(self.barrer, suyo.pid)
        return suyo

    @staticmethod
    def barrer(grupo):
        """Su bus. En una cabina de verdad se va con el espacio aislado; aquí se quedaría abierto."""
        with suppress(ProcessLookupError):
            os.killpg(grupo, signal.SIGKILL)

    def armar(self):
        with mock.patch.object(self.s, "proceso", self.proceso):
            self.s.armar_interior()

    def cerrar(self):
        self.s.cerrar_interior()
        self.s.interior.stdout.close()

    def corre(self, orden, **mas):
        return self.s.pedir({"hacer": "terminal", "orden": orden, **mas})

    def pregunta(self, numero, **mas):
        return self.s.pedir({"hacer": "trabajo", "numero": numero, **mas})


class LasLetras(ConServicio):
    """Lo que escribe un agente en una ventana ocupada. En Qt las letras entran en cuanto llegan y las teclas hacen fila."""

    def setUp(self):
        super().setUp()
        self.quedo, self.fila, self.ocupada, tarda = [], [], 0.0, 0.08

        def tecla(_, codigo, abajo):
            if abajo:
                self.fila.append({28: "\n", 15: "\t"}.get(codigo, ""))
                self.ocupada = time.monotonic() + tarda

        def texto(_, letras):
            self.atender()
            self.quedo.append(letras)
        self.s.manos = type("App", (), {"tecla": tecla, "texto": texto})()
        self.s.quehacer = lambda: int(min(time.monotonic(), self.ocupada) * 1e6)            # crece mientras atiende

    def atender(self, ya=False):
        if ya or time.monotonic() >= self.ocupada:
            self.quedo += self.fila
            self.fila.clear()

    def escribe(self, texto):
        antes = time.monotonic()
        self.assertTrue(self.s.ejecutar({"hacer": "escribir", "texto": texto})["listo"])
        tardo = time.monotonic() - antes
        self.atender(ya=True)
        return "".join(self.quedo), tardo

    def test_no_se_adelantan_a_un_intro(self):
        for texto in ("a las 7.\nTrae el güiro\n\n\t— Sudo\n", "Un párrafo largo, que va a trozos. " * 5 + "\nY otro.\n" + "Fin. " * 9):
            self.quedo.clear()
            self.assertEqual(self.escribe(texto)[0], texto)

    def test_tampoco_a_una_tecla_de_antes(self):
        self.s.ejecutar({"hacer": "tecla", "tecla": "return"})
        self.assertEqual(self.escribe("hola")[0], "\nhola")

    def test_sin_teclas_no_se_espera(self):
        self.assertLess(self.escribe("hola")[1], 0.08)
        self.quedo.clear()

        def nunca():
            raise OSError
        self.s.quehacer = nunca
        self.assertLess(self.escribe("a\nb")[1], 0.25, "sin cómo medir, se espera un rato fijo")

    def test_a_un_texto_de_puras_letras_raras_se_le_da_un_respiro(self):
        """KWin le manda a la app el mapa de teclas dos veces por cada una: con quinientas en fila, se perdía el final."""
        respiros, asentar = [], self.s.asentar

        def cuenta():
            respiros.append(self.s.fila)
            asentar()
        self.s.asentar = cuenta
        texto = "Ελλάδα " * 200
        self.assertEqual(self.escribe(texto)[0], texto)
        self.assertEqual(sum(respiros), len(texto.replace(" ", "")) // (cabina_servicio.RARAS + 1))
        respiros.clear()
        self.quedo.clear()
        self.escribe("¿Cuántas canciones más, señor? " * 10)
        self.assertEqual(sum(respiros), 0, "al español no le hace falta")

    def test_una_app_que_no_para_no_lo_atora(self):
        self.s.quehacer = lambda: int(time.monotonic() * 1e6)
        self.assertLess(self.escribe("a\nb")[1], 1.5 * cabina_servicio.SE_ASIENTA)

    def test_que_hacer_es_trabajar_y_esperar_turno(self):
        """Con el procesador lleno, una app que no avanza todavía no termina. Y mientras KWin trabaje, falta que le llegue."""
        del self.s.quehacer
        (self.casa / "cpu.stat").write_text("usage_usec 700\nuser_usec 500\nsystem_usec 200\n")
        (self.casa / "cpu.pressure").write_text("some avg10=1.20 avg60=0.00 avg300=0.00 total=5300\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=9\n")
        dormido = subprocess.Popen(["sleep", "60"])
        self.addCleanup(lambda: (dormido.kill(), dormido.wait()))
        with mock.patch.object(self.s, "grupo", lambda suyo="": self.casa), mock.patch.dict(self.s.procesos, kwin=dormido):
            espera(lambda: self.s.quehacer() == 6000)
            self.s.procesos["kwin"] = mock.Mock(pid=os.getpid())         # quien pregunta está trabajando
            self.assertIsNone(self.s.quehacer())


class EnElServicio(ConServicio):
    def test_corre_y_queda_apuntado(self):
        r = self.corre("  echo hola; exit 4\n")
        self.assertEqual((r["texto"], r["codigo"], r["sigue"], r["trabajo"], r["sin_memoria"]), ("hola\n", 4, False, 1, False))
        self.assertEqual({k: self.s.tele[k] for k in ("numero", "orden", "sigue", "codigo", "texto")}, {"numero": 1, "orden": "echo hola; exit 4", "sigue": False, "codigo": 4, "texto": "hola\n"})
        uno, = cabinas.comandos("mezcla")
        self.assertEqual((uno["orden"], uno["codigo"], uno["persona"]), ("echo hola; exit 4", 4, False))
        self.assertGreater(self.s.actividad, time.time() - 5)
        self.assertEqual([self.corre(o)["error"] for o in ("", "x" * 200_000)], ["vacia", "larga"])
        self.assertIn("no existe", self.corre("ls", carpeta="nada")["mensaje"])
        self.assertIn("No hay un trabajo", self.pregunta(99)["mensaje"])
        self.assertEqual(self.pregunta("doce")["error"], "orden")
        self.assertEqual(self.corre("echo ñ \ud800")["texto"], "ñ ?\n")

    def test_la_que_tarda_no_deja_esperando_a_nadie(self):
        antes = time.monotonic()
        r = self.corre("echo uno; sleep 1.2; echo dos", segundos=0.3)
        self.assertLess(time.monotonic() - antes, 1.1)
        self.assertEqual((r["texto"], r["sigue"], self.s.tele["sigue"], self.s.corren), ("uno\n", True, True, 1))
        self.assertEqual([(t["trabajo"], t["sigue"]) for t in self.s.pedir({"hacer": "trabajo"})["trabajos"]], [(1, True)])
        r = self.pregunta(1, segundos=20)
        self.assertEqual((r["texto"], r["sigue"], r["codigo"]), ("dos\n", False, 0))
        self.assertEqual(self.s.corriendo, {})
        r = self.corre("exec sleep 60", segundos=0)
        self.assertEqual(self.pregunta(2, parar=True)["codigo"], -15)
        self.assertEqual([c["codigo"] for c in cabinas.comandos("mezcla")], [0, -15])

    def test_si_nadie_pregunta_el_vigilante_se_entera(self):
        self.corre("sleep 0.3", segundos=0)
        time.sleep(0.6)
        self.assertNotIn("codigo", cabinas.comandos("mezcla")[0])
        self.assertEqual(self.s.al_interior({"hacer": "trabajos"}, espera=0), {})
        espera(lambda: cabinas.comandos("mezcla")[0].get("codigo") == 0)
        self.assertFalse(self.s.tele["sigue"])

    def test_la_persona_manda(self):
        self.s.control = "persona"
        self.assertEqual(self.corre("ls")["error"], "espera")
        self.assertEqual(self.corre("echo soy yo", persona=True)["texto"], "soy yo\n")
        self.s.control = "agente"
        threading.Timer(0.4, lambda: setattr(self.s, "control", "persona")).start()
        r = self.corre("sleep 0.8; echo sigue", segundos=20)
        self.assertEqual((r["error"], r["trabajo"]), ("espera", 2))
        self.assertIn("trabajo 2", r["mensaje"])
        self.s.control = "agente"
        self.assertEqual(self.pregunta(2, segundos=20)["texto"], "sigue\n")
        self.s.pausa = "persona"
        self.assertEqual(self.corre("ls", persona=True)["error"], "espera")
        self.s.pausa, self.s.cambiando = "", True
        self.assertIn("otra toma", self.corre("ls")["mensaje"])

    def test_lo_que_llega_tarde_no_se_pierde(self):
        n = self.corre("echo tarde", segundos=0)["trabajo"]
        self.corre("echo x")
        self.s.sin_leer.clear()
        self.corre("echo perdido?; sleep 30", segundos=0.3)
        self.assertEqual(n, 1)
        self.s.al_interior({"hacer": "terminal", "orden": "echo a tiempo", "numero": 9})
        time.sleep(0.2)
        self.s.al_interior({"hacer": "trabajo", "numero": 9, "leer": True}, espera=0)          # quien preguntó ya se fue
        espera(lambda: 9 in self.s.sin_leer)
        self.assertEqual(self.pregunta(9)["texto"], "a tiempo\n")
        self.assertEqual(self.pregunta(9)["texto"], "")

    def test_otra_toma_empieza_en_limpio(self):
        self.corre("exec sleep 60", segundos=0)
        self.cerrar()
        self.s.corriendo.clear()
        self.armar()
        self.assertEqual(self.corre("echo otra")["trabajo"], 2)                       # el 1 no puede ser dos cosas
        self.assertEqual(self.pregunta(1)["error"], "no-existe")

    def test_como_se_arma_su_espacio(self):
        args = " ".join(self.args)
        taller = cabinas.taller("mezcla")
        self.assertIn(f"--bind {taller}/tmp /tmp", args)
        self.assertIn(f"--bind {taller}/herramientas /home/linuxbrew", args)
        self.assertNotIn("--tmpfs /tmp", args)
        for atajo in ("brew", "sudo", "dnf", "apt"):
            self.assertIn(f"--symlink {cabina_servicio.ATAJO} /run/atajos/{atajo} ", args)
        ambiente = {self.args[i + 1]: self.args[i + 2] for i, a in enumerate(self.args) if a == "--setenv"}
        self.assertTrue(ambiente["PATH"].startswith("/run/atajos:"))
        self.assertEqual((ambiente["ANDROMEDA_CABINA_INTERNET"], ambiente["HOMEBREW_NO_ANALYTICS"]), ("no", "1"))
        # Lo temporal no pasa de una vez a otra; las herramientas, sí.
        for sub in ("tmp", "herramientas"):
            (taller / sub / "algo").write_text("x")
        self.cerrar()
        self.armar()
        self.assertEqual([(taller / sub / "algo").exists() for sub in ("tmp", "herramientas")], [False, True])


class LaMemoriaDeLaCabina(ConServicio):
    def setUp(self):
        super().setUp()
        self.grupos = self.casa / "cgroup"
        for suyo in ("", cabinas.ambito("mezcla")):
            (self.grupos / suyo).mkdir(parents=True, exist_ok=True)
            (self.grupos / suyo / "cpu.stat").write_text("usage_usec 1000\nuser_usec 1\n")
        self.gasta(100 << 20)
        self.s.grupo = lambda suyo="": self.grupos / suyo
        self.s.Uso, self.s.Memoria = mock.Mock(), mock.Mock()
        self.s.tope = 2 * GB

    def gasta(self, octetos, ahogos=0, guardados=50 << 20):
        grupo = self.grupos / cabinas.ambito("mezcla")
        (grupo / "memory.current").write_text(f"{octetos + guardados}\n")
        (grupo / "memory.stat").write_text(f"anon {octetos}\ninactive_file {guardados}\n")
        (grupo / "memory.events").write_text(f"low 0\nhigh 0\nmax 3\noom {ahogos}\noom_kill {ahogos}\n")

    def test_cuanta_usa(self):
        self.assertTrue(self.s.medir())
        self.s.Memoria.assert_called_once_with(float(100 << 20), float(2 * GB))          # sin lo que el núcleo guarda por si acaso
        self.gasta(101 << 20)
        self.s.medir()
        self.s.Memoria.assert_called_once()                                              # un pelo más no se cuenta
        self.gasta(900 << 20)
        self.s.medir()
        self.assertEqual((self.s.Memoria.call_count, self.s.memoria), (2, 900 << 20))

    def test_cuando_no_alcanza(self):
        avisar = cabina_servicio.comun.avisar
        self.s.medir()
        threading.Timer(0.2, lambda: self.gasta(1 << 30, ahogos=1)).start()
        r = self.corre("sleep 0.5; exit 137")
        self.assertTrue(r["sin_memoria"])
        self.assertIn("se le acabó la memoria (su tope es 2 GB)", cabina_mcp.dicho(r))
        self.assertFalse(self.corre("true")["sin_memoria"])                              # la siguiente ya no tiene la culpa
        n = self.corre("sleep 0.3", segundos=0)["trabajo"]
        self.gasta(1 << 30, ahogos=2)
        time.sleep(0.6)
        self.s.al_interior({"hacer": "trabajos"})                                        # el vigilante se enteró antes que el agente
        self.assertEqual(self.s.corriendo, {})
        self.assertTrue(self.pregunta(n)["sin_memoria"])
        self.s.medir()
        self.gasta(1 << 30, ahogos=5)
        self.s.medir()
        espera(lambda: avisar.call_count)
        time.sleep(0.1)
        self.assertEqual(avisar.call_count, 1)                                           # un aviso, no cinco
        self.assertIn("«Mezcla» no le alcanzó la memoria", avisar.call_args[0][0])
        self.gasta(0, ahogos=0)                                                          # otra toma, otro grupo
        self.s.medir()
        self.assertEqual(self.s.ahogos, 0)

    def test_se_cambia_sin_cerrarla(self):
        with mock.patch.object(cabinas, "memoria_del_equipo", lambda: 16 * GB):
            conf = cabinas.leer("mezcla")
            cabinas.guardar({**conf, "memoria": 3})
            self.assertEqual(self.s.pedir({"hacer": "memoria"}), {"listo": True, "tope": 3 * GB})
        self.assertIn(f"set-property --runtime {cabinas.ambito('mezcla')} MemoryMax={3 * GB} MemorySwapMax={GB}", self.ordenes)

    def test_cuando_se_desvela(self):
        ahora = time.time()
        with mock.patch.object(cabina_servicio.ocupado, "con_poca_bateria", return_value=False) as bateria, \
                mock.patch.object(encargos, "en", return_value=None) as tira, mock.patch.object(encargos, "agente", return_value="claude-code"):
            self.assertFalse(self.s.trabajando())                                        # recién abierta, sin nadie
            self.s.actividad = ahora - 60
            self.assertTrue(self.s.trabajando())
            for donde, valor in (("pausa", "persona"), ("control", "persona")):
                with mock.patch.object(self.s, donde, valor):
                    self.assertFalse(self.s.trabajando())
            bateria.return_value = True
            self.assertFalse(self.s.trabajando())
            bateria.return_value = False
            self.s.actividad = ahora - 600
            self.assertFalse(self.s.trabajando())
            tira.return_value = {"numero": 3}                                            # está pensando en su encargo
            self.assertTrue(self.s.trabajando())
            self.s.actividad = ahora - 3600
            self.assertFalse(self.s.trabajando())
            # Algo largo corriendo cuenta mientras de verdad trabaje: un servidor que solo espera, no.
            self.corre("exec sleep 60", segundos=0)
            self.s.actividad = ahora - 3600
            self.s.medir()
            time.sleep(0.05)
            (self.grupos / "cpu.stat").write_text("usage_usec 1100\n")
            self.s.medir()
            self.assertFalse(self.s.trabajando())
            time.sleep(0.05)
            (self.grupos / "cpu.stat").write_text("usage_usec 900000\n")
            self.s.medir()
            self.assertTrue(self.s.trabajando())


DESVELADO = """
import sys
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
DBusGMainLoop(set_as_default=True)
from andromeda.desvelo import Desvelo
suyo, bucle = Desvelo("Un agente trabaja", "An agent works"), GLib.MainLoop()
def leer(*_):
    orden = sys.stdin.readline().strip()
    if not orden:
        bucle.quit()
        return False
    print(suyo.poner(orden == "si"), suyo.despierto, flush=True)
    return True
GLib.io_add_watch(sys.stdin, GLib.IO_IN | GLib.IO_HUP, leer)
bucle.run()
"""


class Desvelo(Escritorio):
    def test_lo_pide_una_vez_y_lo_suelta(self):
        otro = subprocess.Popen([sys.executable, "-B", "-c", DESVELADO], env={**os.environ, "PYTHONPATH": str(PYTHON)}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.addCleanup(lambda: (otro.stdin.close(), otro.wait(10), otro.stdout.close()))

        def pedir(que):
            otro.stdin.write(que + "\n")
            return otro.stdout.readline().strip()
        self.assertEqual([pedir("no"), pedir("si"), pedir("si")], ["False False", "True True", "False True"])
        espera(lambda: self.diarios("pide") == ["suspension"])
        self.assertEqual(pedir("no"), "True False")
        espera(lambda: self.diarios("suelta") == ["suspension"])
        self.assertEqual(pedir("si"), "True True")
        espera(lambda: self.diarios("pide") == ["suspension"] * 2)
        otro.kill()                                                                      # de golpe, también se suelta
        espera(lambda: self.diarios("suelta") == ["suspension"] * 2)


@unittest.skipUnless(cabina_servicio, "hace falta python3-dbus")
class Ventanas(unittest.TestCase):
    """Cuántas hay, según lo que avisa KWin."""

    def test_cuenta_las_del_ultimo_aviso(self):
        kwin, nuestro = socket.socketpair()
        self.addCleanup(kwin.close)
        self.addCleanup(nuestro.close)
        cliente = wayland.Cliente.__new__(wayland.Cliente)
        cliente.__dict__.update(enchufe=nuestro, _ultimo=3, _pendiente=b"", _registro=2, eventos={}, globales={}, _ventanas=3)

        def avisa(numero, *datos):
            kwin.sendall(struct.pack("<II", 3, (8 + 4 * len(datos)) << 16 | numero) + struct.pack(f"<{len(datos)}I", *datos))
        self.assertIsNone(cliente.cuantas_ventanas())
        avisa(1, 41)                                                                     # se abrió una
        avisa(2, 4, 41)                                                                  # la lista, de abajo a arriba
        avisa(2, 8, 41, 42)
        cliente.atender(1)
        self.assertEqual((cliente.cuantas_ventanas(), cliente.cuantas_ventanas()), (2, None))
        avisa(2, 0)
        cliente.atender(1)
        self.assertEqual(cliente.cuantas_ventanas(), 0)


class LoQueLeeElAgente(ConCasa):
    def setUp(self):
        super().setUp()
        cabinas.nueva("Mezcla", [(str(self.cancion), "rw")])
        self.pedidos = []
        self.respuesta = {"listo": True, "trabajo": 3, "orden": "make", "texto": "listo\n\n", "sigue": False, "fondo": False, "codigo": 0, "carpeta": "/home/cabina/Canción", "tardo": 1.234}

    def usar(self, nombre, **argumentos):
        with mock.patch.object(cabinas, "estado", lambda n: {"lista": True}), \
                mock.patch.object(cabinas, "hablar", lambda n, pedido, espera=0: self.pedidos.append(pedido) or self.respuesta):
            contenido, mal = cabina_mcp.Servidor("mezcla").usar(nombre, argumentos)
        self.assertEqual([c["type"] for c in contenido], ["text"])
        return contenido[0]["text"], mal

    def test_terminal_y_trabajo(self):
        self.assertEqual(self.usar("terminal", orden="make", persona=True), ("listo\n\n[Terminó con código 0 (1.2 s). Estás en ~/Canción]", False))
        self.assertEqual(self.pedidos, [{"segundos": 20, "orden": "make", "hacer": "terminal"}])          # «persona» no es cosa del agente
        self.respuesta.update(texto="", codigo=2, carpeta="/home/cabina")
        self.assertEqual(self.usar("terminal", orden="make", segundos=5), ("[Terminó con código 2 (1.2 s). Estás en ~]", False))
        self.respuesta.update(sigue=True, codigo=None, tardo=61.7, texto="compilando…\n")
        self.assertEqual(self.usar("trabajo", numero=3)[0], "compilando…\n\n[Sigue corriendo (62 s). Es el trabajo 3: pregunta por él con «trabajo».]")
        self.assertEqual(self.pedidos[-1], {"segundos": 10, "numero": 3, "hacer": "trabajo"})
        self.respuesta.update(sigue=False, codigo=0, fondo=True)
        self.assertIn("Dejó algo corriendo en el fondo. Es el trabajo 3", self.usar("trabajo", numero=3)[0])
        self.respuesta = {"listo": True, "trabajos": [{**self.respuesta, "orden": "uno\ndos"}]}
        self.assertEqual(self.usar("trabajo")[0], "3. uno…  →  Terminó con código 0 (62 s). Dejó algo corriendo en el fondo.")
        self.respuesta = {"error": "espera", "mensaje": "La cabina está en pausa."}
        self.assertEqual(self.usar("terminal", orden="ls"), ("La cabina está en pausa.", True))

    def test_lo_que_se_le_explica(self):
        conf = cabinas.leer("mezcla")
        dice = cabina_mcp.instrucciones(conf)
        self.assertIn("«terminal»", dice)
        self.assertIn("brew install NOMBRE", dice)
        self.assertNotIn("brew install", cabina_mcp.instrucciones({**conf, "internet": False}))
        for h in cabina_mcp.herramientas(conf):
            if h["name"] in cabina_mcp.DE_TEXTO:
                self.assertNotIn("ver", h["inputSchema"]["properties"])
                self.assertFalse(h["annotations"]["readOnlyHint"])


class DesdeTuTerminal(ConCasa):
    def setUp(self):
        super().setUp()
        cabinas.nueva("Mezcla", [(str(self.cancion), "rw")])
        self.pedidos, self.respuestas = [], []
        for que, falso in (("encender", lambda n: None), ("hablar", lambda n, pedido: self.pedidos.append(pedido) or self.respuestas.pop(0))):
            parche = mock.patch.object(cabinas, que, falso)
            parche.start()
            self.addCleanup(parche.stop)
        antes = os.getcwd()
        self.addCleanup(os.chdir, antes)

    def andromeda(self, *orden):
        salida, codigo = io.StringIO(), 0
        with mock.patch.object(sys, "argv", ["andromeda-cabina", *orden]), redirect_stdout(salida):
            try:
                cabina.main()
            except SystemExit as e:
                codigo = e.code
        return codigo, salida.getvalue()

    def test_correr(self):
        os.chdir(self.cancion / "tomas")
        base = {"trabajo": 1, "carpeta": "/home/cabina/Canción", "codigo": None}
        self.respuestas = [{**base, "texto": "uno\n", "sigue": True}, {**base, "texto": "dos\n", "sigue": False, "codigo": 3}]
        self.assertEqual(self.andromeda("correr", "Mezcla", "ls", "-la", "mi carpeta", "--json"), (3, "uno\ndos\n"))
        self.assertEqual(self.pedidos, [{"hacer": "terminal", "orden": "ls -la 'mi carpeta' --json", "carpeta": "/home/cabina/Canción/tomas", "segundos": 0.5, "persona": True},
                                        {"hacer": "trabajo", "numero": 1, "segundos": 0.5, "persona": True}])
        os.chdir("/")
        self.respuestas = [{**base, "texto": "x\n", "sigue": False, "codigo": -9}]
        codigo, salida = self.andromeda("run", "--json", "mezcla", "ls | wc -l")
        self.assertEqual((codigo, json.loads(salida)["codigo"]), (137, -9))
        self.assertEqual((self.pedidos[-1]["orden"], self.pedidos[-1]["carpeta"]), ("ls | wc -l", ""))
        self.respuestas = [{"error": "espera", "mensaje": "La cabina está en pausa."}]
        with mock.patch.object(sys, "stderr", io.StringIO()) as dice:
            self.assertEqual(self.andromeda("correr", "mezcla", "ls")[0], 1)
        self.assertIn("en pausa", dice.getvalue())

    def test_memoria_y_comandos(self):
        with mock.patch.object(cabinas, "memoria_del_equipo", lambda: 16 * GB):
            self.assertIn("8 GB, la mitad", self.andromeda("memoria", "mezcla")[1])
            self.assertIn("hasta 2.5 GB.", self.andromeda("memoria", "mezcla", "2,5")[1])
            self.assertEqual(json.loads(self.andromeda("memory", "mezcla", "6GB", "--json")[1]), {"listo": True, "tope": 6 * GB, "usada": 0, "auto": False})
            with mock.patch.object(sys, "stderr", io.StringIO()):
                self.assertEqual(self.andromeda("memoria", "mezcla", "mucha")[0], 1)
            self.assertTrue(json.loads(self.andromeda("memoria", "mezcla", "auto", "--json")[1])["auto"])
        self.assertIn("Nada todavía", self.andromeda("comandos", "mezcla")[1])
        cabinas.apuntar_comando("mezcla", cuando=time.time(), orden="uno\ndos", persona=True)
        self.assertRegex(self.andromeda("comandos", "mezcla")[1], r"… .*\(tú\)  uno …")
        self.assertEqual(json.loads(self.andromeda("comandos", "mezcla", "--json")[1])["comandos"][0]["orden"], "uno\ndos")


# Con Bubblewrap de verdad: el laboratorio va en una carpeta compartida, porque adentro solo se ve /usr y lo que se comparte.
ARRANCA = """import os, runpy, sys
aqui = os.path.dirname(os.path.abspath(__file__))
os.environ["ANDROMEDA_PYTHON"] = aqui + "/python"
runpy.run_path(aqui + "/interior", run_name="__main__")
"""
SYSTEMD_RUN = "#!/bin/sh\necho \"$@\" >>\"$0.txt\"\nwhile [ \"$1\" != -- ]; do shift; done\nshift\nexec \"$@\"\n"


def hay_bubblewrap():
    try:
        return subprocess.run(["bwrap", "--unshare-user", "--unshare-pid", "--unshare-net", "--ro-bind", "/", "/", "--proc", "/proc", "/bin/true"], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


@unittest.skipUnless(cabina_servicio and shutil.which("dbus-daemon") and Path("/usr/bin/python3").exists() and hay_bubblewrap(), "aquí Bubblewrap no puede aislar nada")
class Aislada(ConCasa):
    INTERNET = False

    def setUp(self):
        super().setUp()
        lab = self.casa / "lab"
        shutil.copytree(PYTHON, lab / "python", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(INTERIOR, lab / "interior")
        shutil.copy(ATAJO, lab / "atajo")
        (lab / "arranca.py").write_text(ARRANCA)
        programas = self.casa / "programas"
        programas.mkdir()
        self.systemd = programas / "systemd-run"
        self.systemd.write_text(SYSTEMD_RUN)
        self.systemd.chmod(0o755)
        (self.casa / "secreto.txt").write_text("de la persona")
        cabinas.nueva("Mezcla", [(str(self.cancion), "rw"), (str(lab), "ro")], internet=self.INTERNET)
        for parche in (mock.patch.object(cabina_servicio, "INTERIOR", "/home/cabina/lab/arranca.py"), mock.patch.object(cabina_servicio, "ATAJO", "/home/cabina/lab/atajo"),
                       mock.patch.object(cabinas, "sistema", lambda *a: mock.Mock(stdout="inactive\n")), mock.patch.dict(os.environ, {"PATH": f"{programas}:{os.environ['PATH']}"})):
            parche.start()
            self.addCleanup(parche.stop)
        self.s = cabina_servicio.Servicio("mezcla")
        self.s.publicar = lambda: None
        for sub in ("puerta", "etc"):
            (self.s.dir / sub).mkdir(parents=True)
        (self.s.dir / "puerta" / "wayland-0").touch()
        self.s.armar_interior()
        self.addCleanup(self.cerrar)

    def cerrar(self):
        self.s.cerrar_interior()
        self.s.interior.stdout.close()

    def corre(self, orden, **mas):
        r = self.s.pedir({"hacer": "terminal", "orden": orden, "segundos": 45, **mas})
        return r["texto"], r["codigo"]

    def test_alcanza_lo_suyo_y_nada_mas(self):
        self.assertEqual(self.corre("cd Canción && cat letra.txt && echo ' y dos' >>letra.txt && pwd"), ("verso uno/home/cabina/Canción\n", 0))
        self.assertEqual((self.cancion / "letra.txt").read_text(), "verso uno y dos\n")
        self.assertNotEqual(self.corre(f"cat '{self.casa}/secreto.txt'")[1], 0)
        for ruta in ("/usr", "/etc", "~/lab"):
            self.assertNotEqual(self.corre(f"touch {ruta}/x")[1], 0)
        texto, codigo = self.corre("sudo dnf install vlc")
        self.assertEqual(codigo, 1)
        self.assertIn("sudo: en esta cabina no hay administrador", texto)
        self.assertEqual(self.corre("command -v brew sudo apt")[0], "/run/atajos/brew\n/run/atajos/sudo\n/run/atajos/apt\n")
        self.assertIn("OOMPolicy=continue", Path(f"{self.systemd}.txt").read_text())
        self.assertEqual(self.corre("cat /proc/self/oom_score_adj /proc/1/oom_score_adj"), ("500\n500\n", 0))      # si a todo el equipo le falta memoria, esto va primero

    def test_sus_carpetas_de_trabajo(self):
        self.assertEqual(self.corre("echo a >/tmp/a; cat /var/tmp/a; mkdir -p /home/linuxbrew/.linuxbrew/bin; printf '#!/bin/sh\\necho mío\\n' >/home/linuxbrew/.linuxbrew/bin/saluda; chmod +x /home/linuxbrew/.linuxbrew/bin/saluda; saluda"), ("a\nmío\n", 0))
        taller = cabinas.taller("mezcla")
        self.assertTrue((taller / "tmp/a").is_file() and (taller / "herramientas/.linuxbrew/bin/saluda").is_file())
        self.cerrar()
        self.s.tirar_temporales()
        self.assertFalse((taller / "tmp").exists())
        self.s.armar_interior()
        self.assertEqual(self.corre("ls /tmp/a 2>/dev/null; saluda"), ("mío\n", 0))

    def test_al_cerrarla_se_va_todo(self):
        self.corre("(setsid sleep 987654 &) ; sleep 987653 & echo listo")
        self.assertEqual(subprocess.run(["pgrep", "-fc", "^sleep 98765[34]"], capture_output=True, text=True).stdout.strip(), "2")
        self.cerrar()
        espera(lambda: subprocess.run(["pgrep", "-fc", "^sleep 98765[34]"], capture_output=True, text=True).stdout.strip() == "0")


@unittest.skipUnless(os.environ.get("ANDROMEDA_PRUEBA_RED"), "necesita internet: la corre maquina.sh")
class ConInternet(Aislada):
    """Lo mismo, pero con su internet (pasta), y además instala un programa de verdad."""

    INTERNET = True

    def test_instala_un_programa(self):
        if subprocess.run(["curl", "-sSo", "/dev/null", "https://ghcr.io"], capture_output=True).returncode:
            self.skipTest("ghcr.io no contesta ni desde afuera")
        self.assertEqual(self.corre("curl -sSo /dev/null https://ghcr.io && echo hay"), ("hay\n", 0))
        for _ in range(3):
            r = self.s.pedir({"hacer": "terminal", "orden": "brew install hyperfine && hyperfine --version", "segundos": 45})
            dicho = r["texto"]
            limite = time.monotonic() + 600
            while r["sigue"] and time.monotonic() < limite:
                r = self.s.pedir({"hacer": "trabajo", "numero": r["trabajo"], "segundos": 45})
                dicho += r["texto"]
            if r["codigo"] == 0:
                break
        print(dicho[-1500:], flush=True)
        self.assertRegex(dicho, r"hyperfine \d+\.\d+")
        self.assertNotIn("anonymous analytics", dicho)
        self.assertTrue((cabinas.taller("mezcla") / "herramientas/.linuxbrew/bin/hyperfine").exists())
        self.assertIsNone(shutil.which("hyperfine"))                                      # afuera no quedó nada


if __name__ == "__main__":
    unittest.main()
