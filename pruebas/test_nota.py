"""La nota de la casa: que los archivos que leen los agentes sean los que dice su módulo, que no mande a órdenes que
no existen, y que se quite y se ponga sin tocar lo que hayas escrito tú."""

import io
import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from apoyo import RAIZ, cargar

from andromeda import nota

PROGRAMA = RAIZ / "usr/bin/andromeda-nota"
CLAUDE, CODEX = "/etc/claude-code/CLAUDE.md", "/etc/codex/config.toml"


class LoQueDice(unittest.TestCase):
    def test_los_archivos_son_los_del_modulo(self):
        """Si falla: PYTHONPATH=system_files/usr/share/andromeda/python python3 -m andromeda.nota system_files"""
        for ruta, texto in nota.archivos().items():
            self.assertEqual((RAIZ / ruta[1:]).read_text(encoding="utf-8"), texto, ruta)
            self.assertEqual((RAIZ / ruta[1:]).stat().st_mode & 0o777, 0o644, ruta)

    def test_claude_code(self):
        texto = nota.archivos()[CLAUDE]
        aparte, _, suyo = texto.partition("-->\n\n")
        self.assertTrue(aparte.startswith("<!--\n"))
        self.assertEqual(suyo, nota.para_agentes())
        self.assertNotIn("<!--", suyo)
        self.assertNotRegex(suyo, r"(^|\s)@\S", "«@algo» le haría cargar otro archivo")

    def test_codex(self):
        """Solo agrega la nota: ni modelo, ni permisos, ni nada que decida por ti."""
        self.assertEqual(tomllib.loads(nota.archivos()[CODEX]), {"developer_instructions": nota.para_agentes()})

    def test_es_corta_y_viene_en_los_dos_idiomas(self):
        self.assertLess(len(nota.para_agentes().split()), 400)
        for es, en in nota.PUNTOS:
            self.assertTrue(es and en and es != en)
            self.assertEqual(es.count("`"), en.count("`"), es)
            self.assertNotRegex(es + en, r"[\n']{3}")

    def test_manda_a_ordenes_que_existen(self):
        andromeda = (RAIZ / "usr/bin/andromeda").read_text(encoding="utf-8")
        reparto = andromeda[andromeda.rindex('case "${command}" in'):]
        conocidas = {n.strip() for linea in re.findall(r"^([\w |-]+)\)", reparto, re.M) for n in linea.split("|")}
        todas = {o for es, en in nota.PUNTOS for texto in (es, en) for o in re.findall(r"`andromeda (\w+)", texto)}
        self.assertGreater(len(todas), 8)
        self.assertLessEqual(todas, conocidas)
        self.assertLessEqual({"nota", "note"}, conocidas)


class PonerYQuitar(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.raiz = Path(carpeta.name)
        (self.raiz / "etc").mkdir()

    def nota(self, *orden, idioma="es_MX.UTF-8"):
        r = subprocess.run([sys.executable, "-B", PROGRAMA, *orden], env={**os.environ, "ANDROMEDA_NOTA_RAIZ": str(self.raiz), "LANG": idioma, "LANGUAGE": "", "LC_ALL": ""},
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout + r.stderr

    def como(self):
        return json.loads(self.nota("--json")[1])["archivos"]

    def test_ida_y_vuelta(self):
        self.assertEqual(self.como(), {CLAUDE: "quitada", CODEX: "quitada"})
        self.assertIn("Puesta", self.nota("poner")[1])
        self.assertEqual(self.como(), {CLAUDE: "puesta", CODEX: "puesta"})
        self.assertEqual((self.raiz / CODEX[1:]).stat().st_mode & 0o777, 0o644)
        self.assertIn("Quitada", self.nota("quitar")[1])
        self.assertEqual(self.como(), {CLAUDE: "quitada", CODEX: "quitada"})
        self.assertEqual(self.nota("quitar")[0], 0, "otra vez no es un error")

    def test_lo_tuyo_no_se_toca(self):
        self.nota("poner")
        (self.raiz / CODEX[1:]).write_text("model = 'el-mio'\n")
        for orden in ("quitar", "poner"):
            self.assertIn("la cambiaste tú", self.nota(orden)[1])
        self.assertEqual((self.raiz / CODEX[1:]).read_text(), "model = 'el-mio'\n")
        self.assertEqual(self.como(), {CLAUDE: "puesta", CODEX: "tuya"})

    def test_se_lee_en_tu_idioma(self):
        self.assertIn("El sistema es una imagen completa: /usr es de solo lectura", self.nota()[1])
        self.assertIn("The system is one whole image: /usr is read-only", self.nota(idioma="en_US.UTF-8")[1])
        self.assertEqual(self.nota("bailar")[0], 2)
        self.assertIn("andromeda nota quitar", self.nota("ayuda")[1])

    def test_dice_como_cambiarla(self):
        self.assertIn("Ponerla: andromeda nota poner", self.nota()[1])
        self.nota("poner")
        self.assertIn("Quitarla: andromeda nota quitar", self.nota()[1])

    def test_si_no_se_puede_lo_dice(self):
        programa = cargar("usr/bin/andromeda-nota")
        with mock.patch.dict(os.environ, {"ANDROMEDA_NOTA_RAIZ": str(self.raiz)}), mock.patch.object(programa, "como_root", lambda *a, **k: False), \
                mock.patch.object(sys, "argv", ["andromeda-nota", "poner"]), mock.patch.object(sys, "stderr", io.StringIO()) as dice:
            with self.assertRaises(SystemExit):
                programa.main()
        self.assertIn("No se pudo cambiar", dice.getvalue())


if __name__ == "__main__":
    unittest.main()
