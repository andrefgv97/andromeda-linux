"""Prueba partir.py, que reparte lo nuestro en pedazos para que actualizar baje poco.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: Apache-2.0
"""

import filecmp
import importlib.util
import os
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

GUION = next(
    (r for r in (Path(__file__).resolve().parent.parent / "build_files/partir.py", Path("/ctx/partir.py")) if r.exists()),
    None,
)


# Los archivos del único paquete nuevo de la prueba.
PAQUETE = {"usr/share/programa", "usr/share/programa/icono.png", "usr/lib/python/m.pyc", "usr/lib/python/m.opt-1.pyc"}


@unittest.skipUnless(GUION and os.geteuid() == 0, "necesita partir.py y ser root")
class Partir(unittest.TestCase):
    def setUp(self):
        espec = importlib.util.spec_from_file_location("partir", GUION)
        self.m = importlib.util.module_from_spec(espec)
        espec.loader.exec_module(self.m)
        self.aqui = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.aqui, ignore_errors=True)
        self.base, self.obra = self.aqui / "base", self.aqui / "obra"
        for ruta, texto in {
            "etc/hosts": "x",
            "etc/viejo.conf": "x",
            "usr/bin/igual": "igual",
            "usr/bin/cambia": "antes",
            "usr/share/mime/a.xml": "reescrito igual",
            "usr/share/era-carpeta/dentro": "x",
            "usr/lib/modules/7.0/initramfs.img": "el de la base",
            "usr/share/rpm/rpmdb.sqlite": "uno",
            "usr/lib/sysimage/libdnf5/transaction_history.sqlite": "el de la base",
            "usr/share/sobra/dentro": "x",
        }.items():
            (self.base / ruta).parent.mkdir(parents=True, exist_ok=True)
            (self.base / ruta).write_text(texto)
        (self.base / "usr/share/era-enlace").symlink_to("/etc")
        subprocess.run(["cp", "-a", self.base, self.obra], check=True)
        self.construir()

    def construir(self):
        """Lo que haría la compilación, con los casos difíciles."""
        o = self.obra
        (o / "etc/viejo.conf").unlink()
        shutil.rmtree(o / "usr/share/sobra")
        shutil.rmtree(o / "usr/share/era-carpeta")
        (o / "usr/share/era-carpeta").symlink_to("mime")
        (o / "usr/share/era-enlace").unlink()
        (o / "usr/share/era-enlace").mkdir()
        (o / "usr/share/era-enlace/nuevo").write_text("x")
        (o / "usr/bin/cambia").write_text("ahora")
        (o / "usr/bin/cambia").chmod(0o4711)
        (o / "usr/share/mime/a.xml").write_text("reescrito igual")
        os.utime(o / "usr/share/mime/a.xml", (5, 5))
        (o / "usr/lib/modules/7.0/initramfs.img").write_text("el de la base, y algo más")
        (o / "usr/share/rpm/rpmdb.sqlite").write_text("dos")
        for fin in ("", "-wal"):                 # cambia con la hora: no se lleva
            (o / f"usr/lib/sysimage/libdnf5/transaction_history.sqlite{fin}").write_text("a las 12:07")
        (o / "usr/lib/python").mkdir(parents=True)
        (o / "usr/lib/python/m.pyc").write_bytes(b"\x0f\x0e\r\n" + struct.pack("<III", 0, 1796731623, 7) + b"codigo")
        os.link(o / "usr/lib/python/m.pyc", o / "usr/lib/python/m.opt-1.pyc")
        (o / "usr/lib/python/huella.pyc").write_bytes(b"\x0f\x0e\r\n" + struct.pack("<III", 1, 111, 222) + b"codigo")
        (o / "usr/share/dibujo.png").write_text("png")
        (o / "usr/share/lluvia.oga").write_text("cae")
        (o / "usr/share/andromeda/agujero").mkdir(parents=True)
        (o / "usr/share/andromeda/agujero/suave.bin").write_text("huellas")
        (o / "usr/share/enlace.png").symlink_to("dibujo.png")
        os.chown(o / "usr/share/dibujo.png", 5, 6)
        (o / "usr/share/programa").mkdir(mode=0o750)
        (o / "usr/share/programa/icono.png").write_text("del paquete")
        (o / "usr/share/con espacio\ny salto").write_text("x")
        (o / "etc/privado").mkdir(mode=0o700)
        (o / "etc").chmod(0o711)

    def partir(self, destino):
        paquetes = lambda *donde: {"base-1"} if donde else {"base-1", "nuevo-1"}  # noqa: E731
        with (
            mock.patch.object(self.m, "paquetes", paquetes),
            mock.patch.object(self.m, "archivos_de", lambda _: PAQUETE),
            mock.patch("builtins.print"),
        ):
            self.m.partir(str(self.obra), str(self.base), str(destino))

    def archivos(self, pedazo):
        return {str(p.relative_to(pedazo)) for p in pedazo.rglob("*") if p.is_symlink() or not p.is_dir()}

    def test_reparte_cada_cosa_en_su_pedazo(self):
        partes = self.aqui / "partes"
        self.partir(partes)
        self.assertEqual(self.archivos(partes / "programas"), {"usr/share/programa/icono.png", "usr/lib/python/m.pyc", "usr/lib/python/m.opt-1.pyc"})
        self.assertEqual(self.archivos(partes / "arranque"), {"usr/lib/modules/7.0/initramfs.img"})
        self.assertEqual(self.archivos(partes / "registro"), {"usr/share/rpm/rpmdb.sqlite"})
        self.assertEqual(self.archivos(partes / "arte"), {"usr/share/dibujo.png", "usr/share/enlace.png"})
        self.assertEqual(self.archivos(partes / "sonidos"), {"usr/share/lluvia.oga"})
        self.assertEqual(self.archivos(partes / "listas"), {"usr/share/andromeda/agujero/suave.bin"})
        self.assertEqual(
            self.archivos(partes / "andromeda"),
            {"usr/bin/cambia", "usr/share/era-carpeta", "usr/share/era-enlace/nuevo", "usr/lib/python/huella.pyc", "usr/share/con espacio\ny salto"},
        )
        quitar = (partes / "quitar").read_bytes().split(b"\0")
        self.assertEqual(quitar, [b"etc/viejo.conf", b"usr/share/era-carpeta", b"usr/share/era-enlace", b"usr/share/sobra", b""])
        self.assertTrue((partes / "andromeda/etc/privado").is_dir())

    def test_conserva_permisos_y_pone_las_fechas_en_1970(self):
        partes = self.aqui / "partes"
        self.partir(partes)
        self.assertEqual((partes / "andromeda/usr/bin/cambia").stat().st_mode & 0o7777, 0o4711)
        dibujo = (partes / "arte/usr/share/dibujo.png").stat()
        self.assertEqual((dibujo.st_uid, dibujo.st_gid), (5, 6))
        self.assertEqual((partes / "programas/usr/share/programa").stat().st_mode & 0o7777, 0o750)
        for pedazo in self.m.PARTES:
            self.assertEqual({p.lstat().st_mtime for p in (partes / pedazo).rglob("*")}, {0.0}, pedazo)

    def test_los_precompilados_de_python_quedan_vigentes(self):
        partes = self.aqui / "partes"
        self.partir(partes)
        fecha = (partes / "programas/usr/lib/python/m.pyc").read_bytes()
        self.assertEqual(struct.unpack("<III", fecha[4:16]), (0, 0, 7))
        self.assertTrue(fecha.endswith(b"codigo"))
        # Los que se comprueban por huella no llevan fecha: no se tocan.
        huella = (partes / "andromeda/usr/lib/python/huella.pyc").read_bytes()
        self.assertEqual(struct.unpack("<III", huella[4:16]), (1, 111, 222))

    def armar(self, partes):
        """Lo mismo que hace el Containerfile: la base, menos lo que se quita, más los pedazos."""
        armada = self.aqui / "armada"
        subprocess.run(["cp", "-a", self.base, armada], check=True)
        subprocess.run(["xargs", "-0r", "-a", partes / "quitar", "rm", "-rf", "--"], cwd=armada, check=True)
        for pedazo in self.m.PARTES:
            subprocess.run(["cp", "-a", f"{partes / pedazo}/.", armada], check=True)
        return armada

    def test_los_pedazos_juntos_son_el_mismo_sistema(self):
        partes = self.obra / "partes"
        self.m.APARTE.add("partes")
        self.partir(partes)
        armada = self.armar(partes)
        with mock.patch("builtins.print") as dicho:
            self.m.revisar(str(armada), str(self.obra))
        self.assertIn("es igual", dicho.call_args.args[0])
        # Y si algo no cuadra, la compilación se detiene y dice qué.
        (armada / "usr/share/dibujo.png").write_text("pnG")
        os.utime(armada / "usr/share/dibujo.png", (0, 0))
        (armada / "usr/bin/cambia").chmod(0o755)
        (armada / "usr/lib/python/huella.pyc").unlink()
        filecmp.clear_cache()
        with mock.patch("builtins.print") as dicho, self.assertRaises(SystemExit) as final:
            self.m.revisar(str(armada), str(self.obra))
        self.assertEqual(set(dicho.call_args.args), {"Otro contenido: /usr/share/dibujo.png", "Distinto: /usr/bin/cambia", "Falta: /usr/lib/python/huella.pyc"})
        self.assertIn("3 diferencias", str(final.exception))


if __name__ == "__main__":
    unittest.main()
