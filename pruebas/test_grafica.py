"""La memoria de la gráfica integrada de AMD: cuánto conviene, a quién le toca y que se deshaga igual que se hizo."""

import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from apoyo import CasaDePrueba, cargar

from andromeda import comun, grafica, ia

programa = cargar("usr/bin/andromeda-modo", "andromeda_modo_grafica")
GB = 1 << 30


class Cuentas(unittest.TestCase):
    def test_cuanto_conviene(self):
        # Con la memoria que ve el sistema: la anunciada menos lo que aparta el BIOS.
        self.assertEqual({x: grafica.propuesta(int(x * GB)) for x in (7.6, 14, 15.2, 22.9, 27.2, 30.7, 46.5, 62.7, 93.9, 125.65)},
                         {7.6: 0, 14: 8, 15.2: 9, 22.9: 16, 27.2: 21, 30.7: 24, 46.5: 40, 62.7: 54, 93.9: 82, 125.65: 109})

    def test_siempre_queda_para_el_sistema(self):
        for x in range(4, 257):
            total = x * GB - 317 * (1 << 20)
            for gigas in (grafica.propuesta(total), grafica.mayor(total)):
                self.assertGreaterEqual(total - gigas * GB, 4 * GB if gigas else 0, x)
            if gigas := grafica.propuesta(total):
                self.assertGreaterEqual(total - gigas * GB, 6 * GB)
                self.assertGreater(gigas * GB, total / 2, "para menos que la mitad no hace falta nada")

    def test_como_las_cuenta_amd(self):
        # El ejemplo de su guía: 100 GB son 26214400 páginas de 4 KB.
        with mock.patch.object(grafica, "PAGINA", 4096):
            self.assertEqual(grafica.paginas(100), 26214400)


class Equipo(unittest.TestCase):
    """Un equipo de mentira: su tarjeta en /sys, su memoria, sus argumentos de arranque y su rpm-ostree."""

    def setUp(self):
        casa = CasaDePrueba()
        casa.__enter__()
        self.addCleanup(casa.__exit__)
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.sys = Path(carpeta.name)
        self.ordenes, self.proximo, self.falla = [], ["quiet"], ""
        self.leer, self.sello, self.arranque = grafica._leer, "arranque-1", "quiet"
        for que, valor in ((ia, {"DRM": str(self.sys), "memoria": lambda: {"total": int(27.2 * GB), "libre": 20 * GB, "usada": 0, "intercambio": 0, "intercambio_libre": 0}}),
                           (grafica, {"_leer": self.lee, "_argumentos": self.rpm_ostree, "PAGINA": 4096})):
            parche = mock.patch.multiple(que, **valor)
            parche.start()
            self.addCleanup(parche.stop)
        os.environ.pop("ANDROMEDA_DRM", None)

    def tarjeta(self, numero=1, *, vram=4 * GB, gtt=int(13.6 * GB), voltajes=("vddgfx", "vddnb")):
        d = self.sys / f"card{numero}/device"
        (d / "hwmon/hwmon3").mkdir(parents=True, exist_ok=True)
        for nombre, valor in (("vram_total", vram), ("vram_used", 0), ("gtt_total", gtt), ("gtt_used", 0)):
            (d / f"mem_info_{nombre}").write_text(f"{valor}\n")
        for i, v in enumerate(voltajes):
            (d / f"hwmon/hwmon3/in{i}_label").write_text(v + "\n")

    def lee(self, ruta):
        return {"/proc/cmdline": self.arranque, "/proc/sys/kernel/random/boot_id": self.sello}.get(str(ruta)) or self.leer(ruta)

    def rpm_ostree(self, *orden, espera=30):
        if orden:
            self.ordenes.append(orden)
            if self.falla:
                return subprocess.CompletedProcess(orden, 1, "", self.falla)
            for x in orden:
                clave, _, valor = x.partition("=")
                if clave == "--append":
                    self.proximo.append(valor)
                elif clave == "--delete-if-present":
                    self.proximo.remove(valor)
        return subprocess.CompletedProcess(orden, 0, " ".join(self.proximo) + "\n", "")

    def reinicia(self):
        self.sello, self.arranque = self.sello + "+", " ".join(self.proximo)
        pedido = [x for x in self.proximo if x.startswith("ttm.pages_limit=")]
        self.tarjeta(gtt=int(pedido[0].split("=")[1]) * 4096 if pedido else int(13.6 * GB))

    def test_ida_y_vuelta(self):
        self.tarjeta()
        e = grafica.estado()
        self.assertEqual((e["aplica"], e["aparte"], e["conviene"], e["cambiado"], e["pendiente"]), (True, 4 * GB, 21, False, None))
        e = grafica.cambiar(21)
        self.assertEqual((e["pendiente"], e.get("error"), self.proximo), (21, None, ["quiet", "ttm.pages_limit=5505024"]))
        self.assertEqual(grafica.cambiar(21)["pendiente"], 21)
        self.assertEqual(len(self.ordenes), 1, "pedir lo mismo no vuelve a preparar nada")
        self.reinicia()
        e = grafica.estado()
        self.assertEqual((e["tope"], e["cambiado"], e["pendiente"]), (21 * GB, True, None), "ya se aplicó: nada queda esperando")
        self.assertEqual(grafica.cambiar(0)["pendiente"], 0)
        self.assertEqual(self.proximo, ["quiet"], "no queda rastro")
        self.reinicia()
        self.assertEqual((grafica.estado()["tope"], grafica.estado()["cambiado"]), (int(13.6 * GB), False))

    def test_arrepentirse_antes_de_reiniciar(self):
        self.tarjeta()
        grafica.cambiar(21)
        e = grafica.cambiar(0)
        self.assertEqual((e["pendiente"], self.proximo), (None, ["quiet"]), "vuelve a lo que está puesto: nada que esperar")
        self.assertNotIn("grafica", comun.leer_json(ia.ruta_config()))

    def test_no_toca_lo_demas_de_su_archivo(self):
        self.tarjeta()
        ia.guardar_contexto(16384)
        grafica.cambiar(18)
        self.assertEqual((ia.contexto(), grafica.estado()["pendiente"]), (16384, 18))
        ia.guardar_contexto(4096)
        self.assertEqual((ia.contexto(), grafica.estado()["pendiente"]), (4096, 18))

    def test_a_los_demas_ni_se_acerca(self):
        for nombre, arma in {"sin gráfica de AMD (NVIDIA, Intel, ARM o una máquina virtual)": lambda: None, "una tarjeta de AMD": lambda: self.tarjeta(vram=24 * GB, voltajes=("vddgfx",))}.items():
            with self.subTest(nombre):
                arma()
                e = grafica.cambiar(16)
                self.assertEqual((e["aplica"], e["error"], self.ordenes), (False, "no-aplica", []))
                self.assertNotIn("ajuste", ia.cuentas())

    def test_lo_que_no_se_puede(self):
        self.tarjeta()
        for gigas in (-1, 24, 64):
            self.assertEqual((grafica.cambiar(gigas)["error"], self.ordenes), ("cuanto", []), "a lo más, todo menos 4 GB")
        for dicho, clave in (("error: GDBus.Error:org.freedesktop.DBus.Error.AccessDenied: Not authorized", "permiso"), ("error: Transaction in progress: upgrade", "ocupado"), ("error: ¡zas!", "rpm-ostree")):
            self.falla = dicho
            e = grafica.cambiar(21)
            self.assertEqual((e["error"], e["pendiente"], self.proximo), (clave, None, ["quiet"]))
            self.assertTrue(e["texto"])
        with mock.patch.object(grafica, "_argumentos", side_effect=FileNotFoundError("rpm-ostree")):
            self.assertEqual(grafica.cambiar(21)["error"], "rpm-ostree")

    def corre(self, *partes):
        salida, quejas = io.StringIO(), io.StringIO()
        with mock.patch("sys.argv", ["andromeda-modo", "memoria", "grafica", *partes]), contextlib.redirect_stdout(salida), contextlib.redirect_stderr(quejas):
            try:
                codigo = programa.main()
            except SystemExit as error:
                codigo = error.code
        return codigo, salida.getvalue(), quejas.getvalue()

    def test_el_comando(self):
        self.tarjeta()
        for es, hoy, listo in ((True, "13.6 GB de 27.2 GB", "podrá tomar hasta 21 GB"), (False, "13.6 GB of 27.2 GB", "able to take up to 21 GB")):
            with mock.patch.object(comun, "ES", es):
                self.assertIn(hoy, self.corre()[1])
                self.assertIn(listo, self.corre("mas")[1])
                self.assertEqual(self.corre("fabrica")[0], 0)
                self.assertEqual(self.corre("40")[0], 1)
                self.assertNotIn("Preparando", self.corre("40")[1])
                self.assertEqual(self.corre("mucho")[0], 2)
        codigo, dicho, _ = self.corre("18gb", "--json")
        self.assertEqual((codigo, json.loads(dicho)["pendiente"]), (0, 18))
        avisos = []
        with mock.patch.object(comun, "avisar", lambda *a, **k: avisos.append(a)):
            self.corre("21", "--json", "--aviso")
        self.assertIn("21 GB", avisos[0][1], "lo pidió la ventana, y la ventana pudo cerrarse al salir la contraseña")

    def test_un_equipo_chico_se_queda_como_esta(self):
        self.tarjeta(gtt=int(3.8 * GB))
        with mock.patch.object(ia, "memoria", lambda: {"total": int(7.6 * GB), "libre": 5 * GB, "usada": 0, "intercambio": 0, "intercambio_libre": 0}):
            self.assertEqual(grafica.estado()["conviene"], 0)
            self.assertNotEqual(self.corre("mas")[0], 0)
        self.assertEqual(self.ordenes, [])


if __name__ == "__main__":
    unittest.main()
