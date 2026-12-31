"""Los widgets y las ventanas: que cada uno cargue completo.

Un nombre repetido o una propiedad que ya no existe no se notan al compilar: la ventana abre, pero
adentro solo hay un mensaje de error. Dentro de la imagen se abren todos, sin pantalla.
"""

import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from apoyo import RAIZ

PLASMOIDES = RAIZ / "usr/share/plasma/plasmoids"
FONDOS = RAIZ / "usr/share/plasma/wallpapers"
MODULO = RAIZ / "usr/lib64/qt6/qml/org/andromeda"
QUEJAS = re.compile(r"error when loading applet|(?:compact|full)Representation of .* is not an Item|is not a type|unavailable|non-existent property|ReferenceError|TypeError|SyntaxError|Unable to assign|is not installed|Cannot open: file:///usr/share/(plasma|andromeda)")


def nuestros(carpeta):
    return sorted(p for p in carpeta.glob("org.andromeda.*") if (p / "contents/ui").is_dir())


class Nombres(unittest.TestCase):
    def test_ninguna_pieza_se_llama_como_una_de_las_comunes(self):
        """Lo que se importa le gana a lo que está en la misma carpeta: la pieza propia ni se vería."""
        comunes = {}
        for q in MODULO.glob("*/qmldir"):
            comunes[f"org.andromeda.{q.parent.name}"] = set(re.findall(r"^(?:singleton )?([A-Z]\w*) [\d.]+ ", q.read_text(), re.M))
        self.assertIn("Boton", comunes["org.andromeda.estilo"])
        choques = []
        for paquete in nuestros(PLASMOIDES) + nuestros(FONDOS):
            for carpeta in {f.parent for f in (paquete / "contents/ui").rglob("*.qml")}:
                propias = {f.stem for f in carpeta.glob("*.qml")}
                for f in carpeta.glob("*.qml"):
                    # Con apodo («import … as Comun») no hay choque.
                    importa = set(re.findall(r"^import (org\.andromeda\.\w+)[ \d.]*$", f.read_text(), re.M))
                    choques += [f"{f.relative_to(RAIZ)}: {x}" for m in importa for x in propias & comunes.get(m, set())]
        self.assertEqual(choques, [])


@unittest.skipUnless(str(RAIZ) == "/" and shutil.which("plasmawindowed") and shutil.which("dbus-run-session"), "solo dentro de la imagen")
class Abrir(unittest.TestCase):
    def test_todos_cargan(self):
        """Cada uno en su propia sesión y con su carpeta vacía, varios a la vez."""
        with tempfile.TemporaryDirectory(prefix="andromeda-ventanas-") as sala:
            corriendo, salidas = [], {}
            for paquete in nuestros(PLASMOIDES):
                casa = Path(sala) / paquete.name
                (casa / "run").mkdir(parents=True, mode=0o700)
                ambiente = {"HOME": str(casa), "XDG_RUNTIME_DIR": str(casa / "run"), "PATH": os.environ.get("PATH", "/usr/bin"), "LANG": "es_MX.UTF-8",
                            "QT_QPA_PLATFORM": "offscreen", "QT_QUICK_BACKEND": "software", "QT_FORCE_STDERR_LOGGING": "1"}
                salidas[paquete.name] = casa / "dice.txt"
                while len([p for p in corriendo if p.poll() is None]) >= 2 * (os.cpu_count() or 1):
                    time.sleep(0.2)
                with salidas[paquete.name].open("w") as f:
                    corriendo.append(subprocess.Popen(["timeout", "-k", "3", "15", "dbus-run-session", "plasmawindowed", paquete.name], env=ambiente, stdin=subprocess.DEVNULL, stdout=f, stderr=f, start_new_session=True))
            for p in corriendo:
                p.wait(60)
                try:
                    os.killpg(p.pid, signal.SIGKILL)          # los servicios que cada sesión haya despertado
                except ProcessLookupError:
                    pass
            self.assertGreater(len(salidas), 12)
            quejas = [f"{nombre}: {renglon[:400]}" for nombre, dice in salidas.items() for renglon in dice.read_text(errors="replace").splitlines() if QUEJAS.search(renglon) and "org.freedesktop" not in renglon]
        self.assertEqual(quejas, [])
