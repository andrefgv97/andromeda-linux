"""La memoria, libre: Steam se calla una sola vez y después manda la persona, y lo que solo le sirve a algunos
equipos arranca cuando hace falta (paso 82). Y las hojas de la barra, que se descargan al dejar de usarlas."""

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from apoyo import RAIZ, REPO, CasaDePrueba

DE_FABRICA = """[Desktop Entry]
Name=Steam
Comment[es]=Aplicación para administrar y ejecutar juegos en Steam
Exec=/usr/bin/bazzite-steam -silent %U
Type=Application

[Desktop Action Store]
Name=Store
Exec=/usr/bin/bazzite-steam steam://store
"""


class Steam(unittest.TestCase):
    def setUp(self):
        self.casa = CasaDePrueba()
        self.archivo = self.casa.__enter__() / ".config/autostart/steam.desktop"
        self.archivo.parent.mkdir(parents=True)
        self.addCleanup(self.casa.__exit__, None, None, None)

    def se_abre(self):
        return subprocess.run([RAIZ / "usr/libexec/andromeda-steam-callado"], check=False).returncode == 0

    def test_una_cuenta_de_antes(self):
        self.archivo.write_text(DE_FABRICA)
        self.assertFalse(self.se_abre())
        dice = self.archivo.read_text()
        self.assertTrue(dice.startswith("[Desktop Entry]\nHidden=true\nX-Andromeda-Callado=true\nName=Steam\n"))
        self.assertEqual(dice.count("Hidden=true"), 1)
        # Lo enciende en las Preferencias: KDE quita «Hidden». Desde ahí se abre, siempre.
        self.archivo.write_text(dice.replace("Hidden=true\n", ""))
        for _ in range(2):
            self.assertTrue(self.se_abre())
        self.assertNotIn("Hidden", self.archivo.read_text())

    def test_lo_que_puso_la_persona_no_se_toca(self):
        suyo = DE_FABRICA.replace("/usr/bin/bazzite-steam -silent %U", "/usr/bin/steam %U -silent")
        self.archivo.write_text(suyo)
        self.assertTrue(self.se_abre())
        self.assertEqual(self.archivo.read_text(), suyo)
        self.archivo.unlink()
        self.assertTrue(self.se_abre())
        self.assertFalse(self.archivo.exists())


class Graficas(unittest.TestCase):
    def hacen_falta(self, *clases, abierta=False):
        with tempfile.TemporaryDirectory() as t:
            for i, clase in enumerate(clases):
                aparato = Path(t) / f"sys/bus/pci/devices/0000:0{i}:00.0"
                aparato.mkdir(parents=True)
                (aparato / "class").write_text(clase + "\n")
            if abierta:
                (Path(t) / "run/user/1000/andromeda").mkdir(parents=True)
                (Path(t) / "run/user/1000/andromeda/pide-cardwired").touch()
            return subprocess.run([RAIZ / "usr/libexec/andromeda-dos-graficas"], env={**os.environ, "ANDROMEDA_EQUIPO": t}, check=False).returncode == 0

    def test_con_una_no_y_con_dos_si(self):
        red, sonido, video, sin_salidas = "0x020000", "0x040300", "0x030000", "0x030200"
        self.assertFalse(self.hacen_falta(red, video, sonido))
        self.assertFalse(self.hacen_falta(red))
        self.assertTrue(self.hacen_falta(video, red, video))
        self.assertTrue(self.hacen_falta(video, sin_salidas), "la segunda de una portátil no tiene salidas propias")
        self.assertTrue(self.hacen_falta(video, red, abierta=True), "si alguien abre su ventana, también")


@unittest.skipUnless((REPO / "build_files").is_dir() and shutil.which("systemctl"), "solo desde el repositorio")
class Paso82(unittest.TestCase):
    """El paso, sobre una copia chica de lo que trae Bazzite."""

    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name)
        self.pon("usr/libexec/andromeda-steam-callado", (RAIZ / "usr/libexec/andromeda-steam-callado").read_text())
        for carpeta in ("usr/lib/udev/rules.d", "usr/share/dbus-1/system-services", "usr/share/dbus-1/system.d", "etc/skel/.config/autostart"):
            (self.raiz / carpeta).mkdir(parents=True)

    def pon(self, ruta, texto):
        archivo = self.raiz / ruta
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text(texto)

    def lee(self, ruta):
        return (self.raiz / ruta).read_text()

    def servicio(self, nombre, destino):
        self.pon(f"usr/lib/systemd/system/{nombre}.service", f"[Service]\nExecStart=/usr/bin/{nombre}\n[Install]\nWantedBy={destino}\n")
        enlace = self.raiz / f"etc/systemd/system/{destino}.wants/{nombre}.service"
        enlace.parent.mkdir(parents=True, exist_ok=True)
        enlace.symlink_to(f"/usr/lib/systemd/system/{nombre}.service")
        return enlace

    def corre(self):
        return subprocess.run(["bash", REPO / "build_files/82-memoria.sh"], env={**os.environ, "ROOT": str(self.raiz), "CTX": str(REPO / "build_files")}, capture_output=True, text=True, check=False)

    def test_en_bazzite(self):
        self.pon("etc/skel/.config/autostart/steam.desktop", DE_FABRICA)
        teclas, graficas, mandos = (self.servicio(*x) for x in (("input-remapper", "default.target"), ("cardwired", "multi-user.target"), ("ds-inhibit", "multi-user.target")))
        self.pon("usr/lib/udev/rules.d/99-input-remapper.rules", 'ACTION=="add", KERNEL=="event*", RUN+="/bin/input-remapper-control --command autoload --device $env{DEVNAME}"\n')
        self.pon("usr/share/applications/cardwire-gui.desktop", "[Desktop Entry]\nExec=cardwire-gui\n")
        hecho = self.corre()
        self.assertEqual(hecho.returncode, 0, hecho.stderr)
        self.assertIn("\nHidden=true\n", self.lee("etc/skel/.config/autostart/steam.desktop"))
        self.assertFalse(teclas.is_symlink())
        self.assertFalse(mandos.is_symlink())
        self.assertTrue(graficas.is_symlink(), "con dos gráficas arranca con el equipo, como siempre")
        self.assertIn("andromeda-dos-graficas", self.lee("usr/lib/systemd/system/cardwired.service.d/10-andromeda.conf"))
        self.assertIn("SystemdService=input-remapper.service\n", self.lee("usr/share/dbus-1/system-services/inputremapper.Control.service"))
        self.assertFalse((self.raiz / "usr/share/dbus-1/system-services/org.opengamingcollective.cardwire.service").exists(), "Steam se quedaría esperándolo")
        self.assertIn('TEST=="/run/input-remapper", RUN+="/bin/input-remapper-control ', self.lee("usr/lib/udev/rules.d/99-input-remapper.rules"))
        self.assertIn("RuntimeDirectory=input-remapper\n", self.lee("usr/lib/systemd/system/input-remapper.service.d/10-andromeda.conf"))
        self.assertTrue((self.raiz / r"usr/lib/systemd/user/app-input\x2dremapper\x2dautoload@autostart.service.d/10-andromeda.conf").is_file())
        self.assertIn("Exec=/usr/libexec/andromeda-despierta cardwired.service cardwire-gui\n", self.lee("usr/share/applications/cardwire-gui.desktop"))
        reglas = self.lee("usr/lib/udev/rules.d/72-andromeda-al-conectar.rules")
        self.assertEqual(re.findall(r'ENV\{SYSTEMD_WANTS\}\+="([^"]+)"', reglas), ["cardwired.service", "ds-inhibit.service"])

    def test_en_una_base_sin_nada_de_eso(self):
        hecho = self.corre()
        self.assertEqual(hecho.returncode, 0, hecho.stderr)
        self.assertNotIn("SYSTEMD_WANTS", self.lee("usr/lib/udev/rules.d/72-andromeda-al-conectar.rules"))

    def test_si_bazzite_cambia_como_abre_steam_se_nota(self):
        self.pon("etc/skel/.config/autostart/steam.desktop", DE_FABRICA.replace("-silent %U", "%U"))
        hecho = self.corre()
        self.assertEqual(hecho.returncode, 1)
        self.assertIn("andromeda-steam-callado", hecho.stderr)


class Globos(unittest.TestCase):
    """Plasma abre el panel y el Loader de Andromeda libera su contenido al cerrarlo."""

    def test_los_cinco(self):
        for cual in ("cubo", "ambiente", "estudio", "actualizar", "modos"):
            with self.subTest(cual):
                qml = (RAIZ / f"usr/share/plasma/plasmoids/org.andromeda.{cual}/contents/ui/main.qml").read_text()
                self.assertIn("import org.andromeda.estilo", qml)
                self.assertIn("preloadFullRepresentation: enBarra", qml)
                panel = re.search(r"fullRepresentation:\s*Globo\s*\{([^}]*)\}", qml)
                self.assertIsNotNone(panel)
                for dato in ("enBarra: raiz.enBarra", "abierto: raiz.expanded",
                             "boton: raiz.compactRepresentationItem", "sourceComponent: raiz.lamina"):
                    self.assertIn(dato, panel.group(1))

    def test_abrir_y_soltar(self):
        rutas = ("qmltestrunner6", "qmltestrunner-qt6", "/usr/lib64/qt6/bin/qmltestrunner",
                 "/usr/lib/qt6/bin/qmltestrunner")
        ejecutor = next((r for r in rutas if shutil.which(r)), None)
        if not ejecutor:
            self.skipTest("hace falta qmltestrunner de Qt 6")
        with tempfile.TemporaryDirectory() as carpeta:
            shutil.copy(RAIZ / "usr/lib64/qt6/qml/org/andromeda/estilo/Globo.qml", carpeta)
            prueba = shutil.copy(Path(__file__).parent / "qml/tst_globo.qml", carpeta)
            orden = [ejecutor, "-input", prueba]
            entorno = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "QT_QUICK_BACKEND": "software"}
            resultado = subprocess.run(orden, env=entorno, timeout=30, capture_output=True, text=True, check=False)
            self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
            self.assertNotRegex(resultado.stdout + resultado.stderr, r"TypeError|ReferenceError|Unable to assign")


if __name__ == "__main__":
    unittest.main()
