"""Los widgets y las ventanas: que cada uno cargue completo.

Un nombre repetido o una propiedad que ya no existe no se notan al compilar: la ventana abre, pero
adentro solo hay un mensaje de error. Dentro de la imagen se abren todos, sin pantalla.
"""

import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
import unittest
import wave
from pathlib import Path

from apoyo import RAIZ

PLASMOIDES = RAIZ / "usr/share/plasma/plasmoids"
FONDOS = RAIZ / "usr/share/plasma/wallpapers"
MODULO = RAIZ / "usr/lib64/qt6/qml/org/andromeda"
QUEJAS = re.compile(r"error when loading applet|is not a type|unavailable|non-existent property|ReferenceError|TypeError|SyntaxError|Unable to assign|is not installed|Cannot open: file:///usr/share/(plasma|andromeda)")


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

    def correr(self, casa, guion, hasta):
        """Un widget de prueba con ese guion adentro, sin pantalla ni bocinas. Devuelve lo que dijo, hasta esa palabra."""
        paquete = casa / ".local/share/plasma/plasmoids/org.prueba.piezas"
        (paquete / "contents/ui").mkdir(parents=True)
        (casa / "run").mkdir(mode=0o700)
        (paquete / "metadata.json").write_text(json.dumps({"KPackageStructure": "Plasma/Applet", "X-Plasma-API-Minimum-Version": "6.0", "KPlugin": {"Id": "org.prueba.piezas", "Name": "Piezas"}}))
        (paquete / "contents/ui/main.qml").write_text("import QtQuick\nimport org.kde.plasma.plasmoid\nPlasmoidItem {\n" + guion + "\n}\n")
        ambiente = {"HOME": str(casa), "XDG_RUNTIME_DIR": str(casa / "run"), "PATH": os.environ.get("PATH", "/usr/bin"), "LANG": "es_MX.UTF-8",
                    "QT_QPA_PLATFORM": "offscreen", "QT_QUICK_BACKEND": "software", "QT_FORCE_STDERR_LOGGING": "1"}
        dice = []
        with subprocess.Popen(["timeout", "-k", "3", "30", "dbus-run-session", "plasmawindowed", "org.prueba.piezas"], env=ambiente, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                              text=True, errors="replace", start_new_session=True) as p:
            for renglon in p.stderr:
                dice.append(renglon)
                if hasta in renglon:
                    break
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)          # con los servicios que haya despertado
        return "".join(dice)

    def test_lo_que_se_carga_despues(self):
        """Lo que va en su propio archivo para no estorbar al abrir (el sonido, por ejemplo) no se carga hasta usarse: si no
        abriera, no se notaría hasta que alguien lo tocara. Aquí se cargan todos."""
        piezas = sorted({(f.parent / dicho).resolve() for carpeta in (PLASMOIDES, FONDOS) for paquete in nuestros(carpeta) for f in (paquete / "contents/ui").rglob("*.qml")
                         for dicho in re.findall(r'\bsource: "([A-Z]\w*\.qml)"', f.read_text())})
        self.assertGreater(len(piezas), 8)
        self.assertEqual([str(p) for p in piezas if not p.is_file()], [])
        with tempfile.TemporaryDirectory(prefix="andromeda-piezas-") as sala:
            dice = self.correr(Path(sala), """
    Component.onCompleted: {
        for (const f of %s) {
            const pieza = Qt.createComponent("file://" + f);
            console.warn("PIEZA", f, pieza.status === Component.Ready ? "bien" : pieza.errorString());
        }
        console.warn("PIEZAS LISTAS");
    }""" % json.dumps([str(p) for p in piezas]), "PIEZAS LISTAS")
        self.assertIn("PIEZAS LISTAS", dice)
        self.assertEqual(len(re.findall(r"PIEZA \S+ bien$", dice, re.M)), len(piezas), dice[-3000:])

    def test_ecos_sigue_en_el_mismo_punto(self):
        """Al comparar la canción de antes con la de ahora, la otra sigue donde iba: no vuelve a empezar."""
        with tempfile.TemporaryDirectory(prefix="andromeda-tocador-") as sala:
            casa = Path(sala)
            for cual in ("antes", "ahora"):
                with wave.open(str(casa / f"{cual}.wav"), "wb") as w:
                    w.setnchannels(1)
                    w.setsampwidth(2)
                    w.setframerate(8000)
                    w.writeframes(bytes(2 * 8000 * 30))
            dice = self.correr(casa, """
    Loader { id: t; source: "file://%s"; onLoaded: item.poner("antes", "file://%s/antes.wav") }
    Timer {
        interval: 100; repeat: true; running: true
        property real iba: 0
        property int vueltas: 0
        onTriggered: {
            if (iba === 0 && t.item.position > 1500) {
                iba = t.item.position;
                t.item.poner("ahora", "file://%s/ahora.wav");
            } else if (iba > 0 && t.item.position > 0 && ++vueltas === 4) {
                console.warn("PUNTO", t.item.cual, iba, t.item.position);
            }
        }
    }""" % (PLASMOIDES / "org.andromeda.ecos/contents/ui/Tocador.qml", casa, casa), "PUNTO")
        punto = re.search(r"PUNTO ahora (\d+) (\d+)$", dice, re.M)
        self.assertTrue(punto, dice[-3000:])
        self.assertGreaterEqual(int(punto[2]), int(punto[1]))
