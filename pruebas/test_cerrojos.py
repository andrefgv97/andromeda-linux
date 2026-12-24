"""Los cerrojos del Cubo: que cierren de verdad, que se abran solos y que no le hagan caso a cualquiera."""

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from apoyo import RAIZ

PROGRAMA = RAIZ / "usr/libexec/andromeda-cerrojos"
# Un cortafuegos de mentira: guarda la tabla que le den, y la enseña si la tiene.
NFT = '''#!/bin/sh
case "$1" in
    -f) t="$(cat)"; case "$t" in *chain*) printf '%s\\n' "$t" >"$FINGIDO/tabla" ;; *) rm -f "$FINGIDO/tabla" ;; esac ;;
    list) cat "$FINGIDO/tabla" ;;
esac
'''


def espera(que, segundos=10):
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        if que():
            return
        time.sleep(0.03)
    raise AssertionError("se acabó el tiempo")


class Equipo(unittest.TestCase):
    UID = os.getuid()                    # quién está frente a él

    def setUp(self):
        carpeta = tempfile.TemporaryDirectory(prefix="andromeda-cerrojos-")
        self.addCleanup(carpeta.cleanup)
        self.raiz = Path(carpeta.name)
        for ruta in ("run/systemd/seats", "bin"):
            (self.raiz / ruta).mkdir(parents=True)
        (self.raiz / "run/systemd/seats/seat0").write_text(f"IS_SEAT0=1\nACTIVE_UID={self.UID}\n")
        (self.raiz / "bin/nft").write_text(NFT)
        (self.raiz / "bin/nft").chmod(0o755)
        self.ventanilla = self.raiz / "ventanilla"
        self.servicio = subprocess.Popen([sys.executable, "-B", str(PROGRAMA)], env=self.entorno())
        self.addCleanup(lambda: self.servicio.poll() is None and (self.servicio.kill(), self.servicio.wait()))
        espera(self.ventanilla.exists)

    def entorno(self):
        return {**os.environ, "ANDROMEDA_CERROJOS_RAIZ": str(self.raiz), "ANDROMEDA_CERROJOS": str(self.ventanilla), "FINGIDO": str(self.raiz), "PATH": f"{self.raiz / 'bin'}:{os.environ['PATH']}"}

    def tabla(self):
        archivo = self.raiz / "tabla"
        return archivo.read_text() if archivo.exists() else ""

    def llamar(self):
        s = socket.socket(socket.AF_UNIX)
        s.settimeout(10)
        s.connect(str(self.ventanilla))
        self.addCleanup(s.close)
        lector = s.makefile("r")
        self.addCleanup(lector.close)

        def di(que):
            s.sendall(que.encode() + b"\n")
            return json.loads(lector.readline())
        return s, di


class Internet(Equipo):
    def test_se_cierra_y_se_abre(self):
        _, di = self.llamar()
        self.assertEqual(di("cerrar internet"), {"cerrado": {"internet": True}})
        self.assertIn(f"meta skuid {{ {self.UID} }} reject", self.tabla(), "solo a los programas de quien lo pidió")
        self.assertEqual(di("cerrar"), {"cerrado": {}})
        self.assertEqual(self.tabla(), "")

    def test_se_abre_al_colgar_aunque_sea_de_golpe(self):
        s, di = self.llamar()
        di("cerrar internet")
        s.shutdown(socket.SHUT_RDWR)
        espera(lambda: not self.tabla())

    def test_dos_a_la_vez(self):
        s, di = self.llamar()
        _, di2 = self.llamar()
        di("cerrar internet")
        di2("cerrar internet")
        s.shutdown(socket.SHUT_RDWR)
        time.sleep(0.3)
        self.assertTrue(self.tabla(), "el otro todavía lo quiere cerrado")
        di2("cerrar")
        self.assertEqual(self.tabla(), "")

    def test_no_presume_lo_que_no_pudo(self):
        (self.raiz / "bin/nft").write_text("#!/bin/sh\nexit 1\n")
        _, di = self.llamar()
        self.assertEqual(di("cerrar internet"), {"cerrado": {"internet": False}})

    def test_lo_que_no_entiende(self):
        s, di = self.llamar()
        for malo in ("", "abrir", "cerrar puerta", "cerrar internet; reboot", "cerrar INTERNET", "\0"):
            self.assertEqual(di(malo), {"error": "no entendí"}, malo)
        self.assertEqual(self.tabla(), "")
        s.sendall(b"cerrar " + b"x" * 5000)            # un renglón sin fin: cuelga
        self.assertEqual(s.recv(100), b"")
        _, di = self.llamar()
        self.assertEqual(di("cerrar internet"), {"cerrado": {"internet": True}}, "y sigue atendiendo")

    def test_si_se_murio_systemd_lo_deja_abierto(self):
        _, di = self.llamar()
        di("cerrar internet")
        self.servicio.kill()
        self.servicio.wait(10)
        self.assertTrue(self.tabla())
        subprocess.run([sys.executable, "-B", str(PROGRAMA), "abrir"], env=self.entorno(), check=True)
        self.assertEqual(self.tabla(), "")


class DeSystemd(unittest.TestCase):
    """La ventanilla la abre systemd, y tiene que seguir ahí cuando el servicio se va a dormir."""

    def test_se_va_y_la_ventanilla_se_queda(self):
        with tempfile.TemporaryDirectory(prefix="andromeda-cerrojos-") as carpeta:
            ventanilla = Path(carpeta) / "ventanilla"
            with socket.socket(socket.AF_UNIX) as enchufe:
                enchufe.bind(str(ventanilla))
                enchufe.listen()
                entorno = {**os.environ, "ANDROMEDA_CERROJOS_RAIZ": carpeta, "ANDROMEDA_CERROJOS_PACIENCIA": "0.2", "LISTEN_FDS": "1"}
                for vuelta in range(2):
                    servicio = subprocess.Popen([sys.executable, "-B", str(PROGRAMA)], env=entorno, preexec_fn=lambda: os.dup2(enchufe.fileno(), 3), pass_fds=(3,))
                    with socket.socket(socket.AF_UNIX) as s:
                        s.settimeout(10)
                        s.connect(str(ventanilla))
                        s.sendall(b"cerrar\n")
                        s.recv(100)
                    self.assertEqual(servicio.wait(10), 0)
                    self.assertTrue(ventanilla.exists(), f"vuelta {vuelta + 1}")


class OtraPersona(Equipo):
    """Alguien con una cuenta en el equipo, pero que no está frente a él."""

    UID = 60001 if os.getuid() else 1234

    def test_no_le_hace_caso(self):
        # Como root (así corren las pruebas al compilar la imagen) hay que ponerse en los zapatos de otra cuenta.
        self.raiz.chmod(0o755)
        self.ventanilla.chmod(0o666)
        (self.raiz / "run/systemd/seats/seat0").write_text("IS_SEAT0=1\nACTIVE_UID=1234\n")
        dice = subprocess.run([sys.executable, "-c", "import os, socket, sys\nif not os.getuid(): os.setuid(60001)\ns = socket.socket(socket.AF_UNIX); s.connect(sys.argv[1])\ntry: s.sendall(b'cerrar internet\\n'); print(s.makefile().read())\nexcept OSError: print('colgó')", str(self.ventanilla)], capture_output=True, text=True, timeout=20)
        self.assertIn(dice.stdout.strip(), ('{"error": "permiso"}', "colgó"), dice.stderr)
        time.sleep(0.2)
        self.assertEqual(self.tabla(), "")


class Reglas(unittest.TestCase):
    TEXTO = PROGRAMA.read_text(encoding="utf-8")

    def test_el_cortafuegos_de_verdad_las_entiende(self):
        if not shutil.which("nft") or subprocess.run(["nft", "list", "tables"], capture_output=True).returncode:
            self.skipTest("hace falta nft, y permiso para usarlo")
        reglas = re.search(r'^TABLA.*?^"""$', self.TEXTO, re.S | re.M)[0]
        lugar = {}
        exec(reglas, lugar)              # noqa: S102  (las constantes del programa, tal como están escritas)
        hecho = subprocess.run(["nft", "-c", "-f", "-"], input=lugar["PONE"].replace("QUIENES", "1000, 1001") + lugar["QUITA"], capture_output=True, text=True)
        self.assertEqual((hecho.returncode, hecho.stderr), (0, ""))

    def test_va_antes_que_el_desvio_del_modo_phantom(self):
        """Si no, lo de tus programas ya iría hacia Tor cuando llegara a este cerrojo, y saldría."""
        phantom = (RAIZ / "usr/share/andromeda/phantom/phantom.nft").read_text()
        self.assertIn("type nat hook output priority -100", phantom)
        self.assertIn("hook output priority mangle", self.TEXTO)          # -150

    def test_la_ventanilla(self):
        enchufe = (RAIZ / "usr/lib/systemd/system/andromeda-cerrojos.socket").read_text()
        self.assertIn("ListenStream=/run/andromeda-cerrojos/ventanilla\n", enchufe)
        self.assertNotIn("0.0.0.0", enchufe)
        servicio = (RAIZ / "usr/lib/systemd/system/andromeda-cerrojos.service").read_text()
        self.assertIn("ExecStopPost=/usr/libexec/andromeda-cerrojos abrir\n", servicio)


if __name__ == "__main__":
    unittest.main()
