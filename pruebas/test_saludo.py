"""El saludo de la terminal y las sorpresas de «andromeda»."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import apoyo

SALUDO = apoyo.RAIZ / "usr/libexec/andromeda-saludo"
SORPRESAS = apoyo.RAIZ / "usr/libexec/andromeda-sorpresas"
TEXTOS = apoyo.RAIZ / "usr/share/andromeda/saludo"
sorpresas = apoyo.cargar("usr/libexec/andromeda-sorpresas")


def en_terminal(orden, columnas=100, **ambiente):
    """Lo que sale en una terminal de ese ancho (con sus colores)."""
    import fcntl
    import pty
    import struct
    import termios

    maestro, esclavo = pty.openpty()
    fcntl.ioctl(esclavo, termios.TIOCSWINSZ, struct.pack("HHHH", 40, columnas, 0, 0))
    entorno = {**os.environ, "TERM": "xterm-256color", "COLORTERM": "truecolor", "LC_ALL": "", "LC_MESSAGES": "", **ambiente}
    proceso = subprocess.Popen(orden, stdin=esclavo, stdout=esclavo, stderr=esclavo, env=entorno, start_new_session=True)
    os.close(esclavo)
    crudo = b""
    while True:
        try:
            trozo = os.read(maestro, 65536)
        except OSError:
            break
        if not trozo:
            break
        crudo += trozo
    os.close(maestro)
    return proceso.wait(10), crudo.decode("utf-8")


def sin_color(texto):
    return re.sub(r"\033\[[0-9;?]*[A-Za-z]", "", texto)


class Textos(unittest.TestCase):
    def renglones(self, nombre):
        return (TEXTOS / nombre).read_text(encoding="utf-8").splitlines()

    def test_los_dos_idiomas_dicen_lo_mismo_en_el_mismo_renglon(self):
        for tema in ("consejos", "frases"):
            es, en = self.renglones(f"{tema}.es.txt"), self.renglones(f"{tema}.en.txt")
            self.assertEqual(len(es), len(en), tema)
            for a, b in zip(es, en):
                self.assertEqual(a.startswith("[ujust] "), b.startswith("[ujust] "), a)
                self.assertEqual(a.count("`"), b.count("`"), a)
                self.assertEqual(a.count("`") % 2, 0, a)
                self.assertTrue(a.strip() and b.strip())

    def test_los_consejos_solo_mencionan_ordenes_que_existen(self):
        principal = (apoyo.RAIZ / "usr/bin/andromeda").read_text(encoding="utf-8")
        casos = {p.strip() for linea in re.findall(r"^([\w| áéíóú-]+)\) ", principal, re.M) for p in linea.split("|")}
        for archivo in ("consejos.es.txt", "consejos.en.txt"):
            for orden in re.findall(r"`andromeda (\w+)", "\n".join(self.renglones(archivo))):
                self.assertIn(orden, casos, archivo)

    def test_los_dibujos_caben_junto_al_texto(self):
        for pose, ancho in (("piloto", 29), ("dj", 34), ("superusuario", 25)):
            for renglon in self.renglones(f"{pose}.ansi"):
                self.assertEqual(len(sin_color(renglon)), ancho, pose)
            self.assertLessEqual(len(self.renglones(f"{pose}.ansi")), 11)
            self.assertTrue((TEXTOS / f"{pose}-entero.ansi").exists())


class Saludo(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.info = Path(temporal.name) / "info.json"
        self.info.write_text(json.dumps({"name": "andromeda", "version": "45.20301231", "build-channel": "stable"}, indent=2))
        self.ambiente = {"ANDROMEDA_SALUDO": str(TEXTOS), "ANDROMEDA_INFO_FILE": str(self.info)}

    def saludar(self, *partes, columnas=100, **mas):
        codigo, texto = en_terminal(["/usr/bin/bash", str(SALUDO), *partes], columnas, **self.ambiente, **mas)
        self.assertEqual(codigo, 0, texto)
        return texto

    def test_dice_la_version_y_un_consejo(self):
        for idioma in ("es_MX.UTF-8", "en_US.UTF-8"):
            texto = self.saludar(LANG=idioma)
            limpio = sin_color(texto)
            self.assertIn("Andromeda Linux 45.20301231 · stable", limpio)
            self.assertIn("▀", texto)
            self.assertNotIn("`", limpio)
            lengua = idioma[:2]
            consejos = (TEXTOS / f"consejos.{lengua}.txt").read_text(encoding="utf-8").replace("`", "")
            junto = " ".join(re.sub(r"[▀▄]", " ", limpio).split())
            self.assertTrue(any(c.removeprefix("[ujust] ") in junto for c in consejos.splitlines() if c and not c.startswith("#")), junto)

    def test_nada_se_sale_de_la_terminal(self):
        for columnas in (40, 64, 72, 80, 100, 160):
            for _ in range(4):
                for renglon in self.saludar(columnas=columnas).splitlines():
                    # Con dibujo, el texto empieza en la columna que dice \033[NG.
                    salto = re.search(r"\033\[(\d+)G", renglon)
                    largo = int(salto[1]) - 1 + len(sin_color(renglon[salto.end():])) if salto else len(sin_color(renglon))
                    self.assertLessEqual(largo, columnas, renglon)

    def test_sin_color_de_verdad_no_hay_dibujo(self):
        self.assertNotIn("▀", self.saludar(COLORTERM=""))
        self.assertNotIn("\033[38", self.saludar(NO_COLOR="1"))

    def test_sudo_dice_algo_en_un_globo_parejo(self):
        for idioma in ("es_MX.UTF-8", "en_US.UTF-8"):
            for _ in range(12):
                globo = [r for r in sin_color(self.saludar("sudo", LANG=idioma)).splitlines() if "│" in r or "╭──" in r]
                self.assertEqual(len({len(r) for r in globo}), 1, globo)

    def test_sin_los_archivos_no_estorba(self):
        self.ambiente = {"ANDROMEDA_SALUDO": "/no/existe", "ANDROMEDA_INFO_FILE": "/no/existe"}
        self.assertIn("Andromeda Linux", sin_color(self.saludar()))


class Sorpresas(unittest.TestCase):
    def test_la_galaxia_se_dibuja_entera(self):
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("sin numpy")
        cielo = sorpresas.Galaxia(80, 23)
        cuadro = cielo.cuadro(0.3, 1.0)
        self.assertEqual(cuadro.shape, (46, 80, 3))
        self.assertGreater(int(cuadro[23, 40].min()), 200)          # el núcleo brilla
        self.assertLess(int(cuadro[0].mean()), 70)                  # la orilla es noche
        renglones = sin_color(sorpresas.pintar(cuadro)).split("\r\n")
        self.assertEqual([len(r) for r in renglones], [80] * 23)

    def test_el_la_mide_440(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("sin numpy")
        wav = sorpresas.onda(440, 1.0)
        self.assertEqual(wav[:4], b"RIFF")
        x = np.frombuffer(wav[44:], "<i2").astype(float)
        self.assertEqual(int(np.argmax(np.abs(np.fft.rfft(x)))), 440)
        self.assertLess(np.abs(x).max(), 32767 * 0.6)

    def test_el_sandwich_se_pide_con_sudo(self):
        for uid, esperado in ((1000, 1), (0, 0)):
            guion = ("import os, runpy, sys; os.geteuid = lambda: %d; sys.argv = ['x', 'sandwich']; "
                     "runpy.run_path(%r, run_name='__main__')" % (uid, str(SORPRESAS)))
            salida = subprocess.run([sys.executable, "-B", "-c", guion], capture_output=True, text=True, check=False)
            self.assertEqual(salida.returncode, esperado)
            self.assertEqual("=====" in salida.stdout, uid == 0)

    def test_un_la_imposible_se_explica(self):
        salida = subprocess.run([sys.executable, "-B", str(SORPRESAS), "la", "muy alto"], capture_output=True, text=True, check=False)
        self.assertEqual(salida.returncode, 2)
        self.assertIn("440", salida.stderr)


if __name__ == "__main__":
    unittest.main()
