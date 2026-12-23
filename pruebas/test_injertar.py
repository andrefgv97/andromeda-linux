"""Prueba injertar.py, que añade archivos al final de un initramfs sin rehacerlo.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: Apache-2.0
"""

import gzip
import importlib.util
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GUION = next(
    (r for r in (Path(__file__).resolve().parent.parent / "build_files/injertar.py", Path("/ctx/injertar.py")) if r.exists()),
    None,
)


@unittest.skipUnless(GUION and sys.version_info >= (3, 14), "necesita injertar.py y Python 3.14")
class Injertar(unittest.TestCase):
    def setUp(self):
        from compression import zstd  # solo desde Python 3.14

        espec = importlib.util.spec_from_file_location("injertar", GUION)
        self.m = importlib.util.module_from_spec(espec)
        espec.loader.exec_module(self.m)
        self.aqui = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.aqui, ignore_errors=True)
        self.raiz = self.aqui / "raiz"
        tema = self.raiz / "usr/share/temas/andromeda"
        tema.mkdir(parents=True)
        (tema / "disco.png").write_bytes(b"png" * 1001)
        (tema / "tecla.png").symlink_to("../otro/tecla.png")
        (self.raiz / "usr/share/defecto").write_text("Theme=andromeda\n")
        # Como los de verdad: un cpio suelto (el microcódigo), relleno, y el grande comprimido.
        carpetas = [(n, stat.S_IFDIR | 0o755, b"") for n in ("usr", "usr/share", "usr/share/temas")]
        temprano = self.cpio([("kernel", stat.S_IFDIR | 0o755, b""), ("kernel/microcode.bin", stat.S_IFREG | 0o644, b"mc")])
        grande = self.cpio([*carpetas, ("usr/share/defecto", stat.S_IFREG | 0o644, b"Theme=otro\n"), ("init", stat.S_IFREG | 0o755, b"x" * 5000)])
        self.initramfs = self.aqui / "initramfs.img"
        self.antes = temprano + bytes(-len(temprano) % 512) + zstd.compress(grande)
        self.initramfs.write_bytes(self.antes)

    def cpio(self, fichas):
        return b"".join(self.m.ficha(n, i, modo, 1, datos) for i, (n, modo, datos) in enumerate(fichas, 1)) + self.m.ficha("TRAILER!!!", 0)

    def injertar(self, *rutas):
        return subprocess.run([sys.executable, "-B", str(GUION), str(self.initramfs), *rutas], env={**os.environ, "ROOT": str(self.raiz)},
                              capture_output=True, text=True, check=False)

    def test_lo_nuestro_va_al_final_y_gana(self):
        salida = self.injertar("usr/share/temas/andromeda", "/usr/share/defecto")
        self.assertEqual(salida.returncode, 0, salida.stderr)
        despues = self.initramfs.read_bytes()
        self.assertTrue(despues.startswith(self.antes))
        sistema = self.m.quedo(despues)
        self.assertEqual(bytes(sistema["usr/share/defecto"][1]), b"Theme=andromeda\n")
        self.assertEqual(bytes(sistema["usr/share/temas/andromeda/disco.png"][1]), b"png" * 1001)
        modo, destino = sistema["usr/share/temas/andromeda/tecla.png"]
        self.assertTrue(stat.S_ISLNK(modo))
        self.assertEqual(bytes(destino), b"../otro/tecla.png")
        self.assertEqual((len(bytes(sistema["init"][1])), bytes(sistema["kernel/microcode.bin"][1])), (5000, b"mc"))

    def test_el_de_fedora_termina_con_un_pedazo_en_gzip(self):
        suelto = self.cpio([("usr", stat.S_IFDIR | 0o755, b""), ("usr/share", stat.S_IFDIR | 0o755, b""), ("init", stat.S_IFREG | 0o755, b"x")])
        self.antes = suelto + gzip.compress(self.cpio([("dev/random", stat.S_IFCHR | 0o666, b"")]))
        self.initramfs.write_bytes(self.antes)
        salida = self.injertar("usr/share/defecto")
        self.assertEqual(salida.returncode, 0, salida.stderr)
        sistema = self.m.quedo(self.initramfs.read_bytes())
        self.assertEqual({"init", "dev/random", "usr/share/defecto"} - set(sistema), set())
        self.initramfs.write_bytes(self.antes[:-9])
        self.assertNotEqual(self.injertar("usr/share/defecto").returncode, 0)

    def test_dos_veces_da_lo_mismo(self):
        self.injertar("usr/share/temas/andromeda")
        uno = self.initramfs.read_bytes()
        self.initramfs.write_bytes(self.antes)
        os.utime(self.raiz / "usr/share/temas/andromeda/disco.png", (5, 5))
        self.injertar("usr/share/temas/andromeda")
        self.assertEqual(self.initramfs.read_bytes(), uno)

    def test_se_detiene_si_la_carpeta_no_existe_alla(self):
        (self.raiz / "usr/lejos/dentro").mkdir(parents=True)
        (self.raiz / "usr/lejos/dentro/algo").write_text("x")
        salida = self.injertar("usr/lejos/dentro/algo")
        self.assertNotEqual(salida.returncode, 0)
        self.assertIn("/usr/lejos/dentro", salida.stderr)
        self.assertEqual(self.initramfs.read_bytes(), self.antes)

    def test_se_detiene_si_no_entiende_el_initramfs(self):
        self.initramfs.write_bytes(self.antes + b"basura")
        salida = self.injertar("usr/share/defecto")
        self.assertNotEqual(salida.returncode, 0)
        self.assertEqual(self.initramfs.read_bytes(), self.antes + b"basura")


if __name__ == "__main__":
    unittest.main()
