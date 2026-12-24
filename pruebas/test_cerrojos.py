"""Los cerrojos del Cubo: que cierren de verdad, que se abran solos y que no le hagan caso a cualquiera."""

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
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


# Con el archivo «obedece», hace lo que haría el de verdad: la regla nuestra vale siempre, y los permisos de
# costumbre, solo cuando el aparato llega («add»).
UDEVADM = '''#!/bin/sh
echo "$*" >> "$FINGIDO/diario"
[ -e "$FINGIDO/obedece" ] || exit 0
case "$*" in trigger*video4linux*)
    for nodo in "$FINGIDO"/dev/video*; do
        case "$*" in *--action=add*) chmod 660 "$nodo" ;; esac
        grep -qs video4linux "$FINGIDO/run/udev/rules.d/72-andromeda-cerrojos.rules" && chmod 0 "$nodo"
    done ;;
esac
exit 0
'''


def espera(que, segundos=10):
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        if que():
            return
        time.sleep(0.03)
    raise AssertionError("se acabó el tiempo")


class Equipo(unittest.TestCase):
    """Un equipo de mentira: una cámara USB (dos interfaces, su micrófono aparte), un disco y otra cámara que no es USB."""

    UID = os.getuid()                    # quién está frente a él
    TODAS = {"1-4:1.0", "1-4:1.1", "1-4:1.2", "2-1:1.0", "1-7:1.0"}

    def setUp(self):
        carpeta = tempfile.TemporaryDirectory(prefix="andromeda-cerrojos-")
        self.addCleanup(carpeta.cleanup)
        self.raiz = Path(carpeta.name)
        for ruta in ("run/systemd/seats", "run/udev/data", "dev", "sys/bus/usb/devices", "sys/dev/char", "sys/devices/video2", "bin"):
            (self.raiz / ruta).mkdir(parents=True)
        (self.raiz / "run/systemd/seats/seat0").write_text(f"IS_SEAT0=1\nACTIVE_UID={self.UID}\n")
        for nombre, clase in {"1-4:1.0": "0e", "1-4:1.1": "0e", "1-4:1.2": "01", "2-1:1.0": "08", "1-7:1.0": "03"}.items():
            self.conectar(nombre, clase)
        (self.raiz / "sys/bus/usb/drivers_probe").write_text("")
        (self.raiz / "dev/video2").write_text("")
        (self.raiz / "dev/video2").chmod(0o660)
        (self.raiz / "sys/dev/char/81:2").symlink_to(self.raiz / "sys/devices/video2")
        (self.raiz / "run/udev/data/c81:2").write_text("E:ID_V4L_CAPABILITIES=:capture:\n")
        (self.raiz / "run/udev/data/c81:9").write_text("E:ID_V4L_CAPABILITIES=:video_m2m:\n")
        for nombre, guion in {"nft": NFT, "udevadm": UDEVADM}.items():
            (self.raiz / "bin" / nombre).write_text(guion)
            (self.raiz / "bin" / nombre).chmod(0o755)
        self.ventanilla = self.raiz / "ventanilla"
        self.servicio = subprocess.Popen([sys.executable, "-B", str(PROGRAMA)], env=self.entorno())
        self.addCleanup(lambda: self.servicio.poll() is None and (self.servicio.kill(), self.servicio.wait()))
        espera(self.contesta)

    def contesta(self):
        """El archivo aparece un instante antes de que alguien atienda."""
        with socket.socket(socket.AF_UNIX) as s:
            try:
                s.connect(str(self.ventanilla))
            except OSError:
                return False
        return True

    def entorno(self):
        return {**os.environ, "ANDROMEDA_CERROJOS_RAIZ": str(self.raiz), "ANDROMEDA_CERROJOS": str(self.ventanilla), "FINGIDO": str(self.raiz), "PATH": f"{self.raiz / 'bin'}:{os.environ['PATH']}"}

    def lee(self, ruta):
        """Sin preguntar antes si está: el servicio lo puede borrar justo en medio."""
        try:
            return (self.raiz / ruta).read_text()
        except FileNotFoundError:
            return ""

    def tabla(self):
        return self.lee("tabla")

    def conectar(self, nombre, clase, usable="1"):
        carpeta = self.raiz / "sys/bus/usb/devices" / nombre
        carpeta.mkdir()
        (carpeta / "bInterfaceClass").write_text(clase + "\n")
        (carpeta / "authorized").write_text(usable + "\n")

    def usables(self):
        return {c.name for c in (self.raiz / "sys/bus/usb/devices").iterdir() if (c / "authorized").read_text().strip() == "1"}

    def reglas(self):
        return self.lee("run/udev/rules.d/72-andromeda-cerrojos.rules")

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
        for malo in ("", "abrir", "cerrar puerta", "cerrar internet; reboot", "cerrar CAMARA", "camino ../../etc", "\0"):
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


class Aparatos(Equipo):
    def test_cerrar_la_camara(self):
        _, di = self.llamar()
        # La que no es USB sigue con permiso (aquí no hay udev que se lo quite), y no dice que cerró si no.
        self.assertEqual(di("cerrar camara"), {"cerrado": {"camara": False}})
        self.assertEqual(self.usables(), self.TODAS - {"1-4:1.0", "1-4:1.1"}, "solo la imagen: su micrófono es otro cerrojo")
        self.assertIn('ATTR{bInterfaceClass}=="0e", ATTR{authorized}="0"', self.reglas())
        self.assertIn('SUBSYSTEM=="video4linux", ENV{ID_V4L_CAPABILITIES}=="*:capture:*|*:video_output:*", TAG-="uaccess", MODE="0000"', self.reglas())
        self.assertEqual((self.raiz / "diario").read_text().splitlines()[:2], ["control --reload", "trigger --action=change --subsystem-match=video4linux"])
        (self.raiz / "dev/video2").chmod(0)
        self.assertEqual(di("cerrar camara usb"), {"cerrado": {"camara": True, "usb": True}})

    def test_la_que_no_es_usb_se_vuelve_a_abrir(self):
        (self.raiz / "obedece").touch()
        nodo = self.raiz / "dev/video2"
        s, di = self.llamar()
        self.assertEqual(di("cerrar camara"), {"cerrado": {"camara": True}})
        self.assertEqual(nodo.stat().st_mode & 0o777, 0)
        di("cerrar")
        self.assertEqual(nodo.stat().st_mode & 0o777, 0o660, "con sus permisos de siempre, sin tener que reiniciar")
        di("cerrar camara")
        s.shutdown(socket.SHUT_RDWR)     # se cerró de golpe
        espera(lambda: nodo.stat().st_mode & 0o777 == 0o660)

    def test_la_camara_virtual_tambien_cuenta(self):
        """La de OBS se anuncia como salida mientras nadie la usa. Si sigue con permiso, no está cerrada."""
        (self.raiz / "dev/video2").chmod(0)
        (self.raiz / "sys/devices/video4").mkdir()
        (self.raiz / "sys/dev/char/81:4").symlink_to(self.raiz / "sys/devices/video4")
        (self.raiz / "run/udev/data/c81:4").write_text("E:ID_V4L_CAPABILITIES=:video_output:\n")
        (self.raiz / "dev/video4").write_text("")
        (self.raiz / "dev/video4").chmod(0o660)
        _, di = self.llamar()
        self.assertEqual(di("cerrar camara"), {"cerrado": {"camara": False}})
        (self.raiz / "dev/video4").chmod(0)
        self.assertEqual(di("cerrar camara"), {"cerrado": {"camara": True}})

    def test_se_abre_al_colgar_aunque_sea_de_golpe(self):
        s, di = self.llamar()
        di("cerrar camara usb")
        s.shutdown(socket.SHUT_RDWR)
        espera(lambda: not self.reglas())
        espera(lambda: self.usables() == self.TODAS)
        espera(lambda: (self.raiz / "sys/bus/usb/drivers_probe").read_text() == "1-4:1.1")

    def test_las_memorias_que_ya_estaban_siguen(self):
        _, di = self.llamar()
        self.assertEqual(di("cerrar usb"), {"cerrado": {"usb": True}})
        self.assertEqual(self.usables(), self.TODAS)
        self.assertIn('ATTR{bInterfaceClass}=="08", ATTR{authorized}="0"', self.reglas())
        # Una que llegó mientras tanto: udev la rechazó con la regla. Al abrir, entra.
        self.conectar("2-3:1.0", "08", "0")
        self.assertEqual(di("cerrar"), {"cerrado": {}})
        self.assertIn("2-3:1.0", self.usables())
        self.assertEqual((self.raiz / "sys/bus/usb/drivers_probe").read_text(), "2-3:1.0")

    def test_lo_que_alguien_mas_rechazo_sigue_rechazado(self):
        self.conectar("3-1:1.0", "08", "0")
        self.conectar("3-2:1.0", "0e", "0")
        _, di = self.llamar()
        di("cerrar camara usb")
        di("cerrar")
        self.assertEqual(self.usables(), self.TODAS)

    def test_dos_a_la_vez(self):
        s, di = self.llamar()
        _, di2 = self.llamar()
        di("cerrar camara")
        di2("cerrar camara usb")
        s.shutdown(socket.SHUT_RDWR)
        time.sleep(0.3)
        self.assertNotIn("1-4:1.0", self.usables(), "el otro todavía la quiere cerrada")
        di2("cerrar")
        self.assertEqual((self.usables(), self.reglas()), (self.TODAS, ""))

    def test_si_se_murio_systemd_lo_deja_abierto(self):
        _, di = self.llamar()
        di("cerrar camara usb")
        self.servicio.kill()
        self.servicio.wait(10)
        self.assertNotIn("1-4:1.0", self.usables())
        subprocess.run([sys.executable, "-B", str(PROGRAMA), "abrir"], env=self.entorno(), check=True)
        self.assertEqual((self.usables(), self.reglas()), (self.TODAS, ""))


class OtraPersona(Equipo):
    """Alguien con una cuenta en el equipo, pero que no está frente a él."""

    UID = 60001 if os.getuid() else 1234

    def test_no_le_hace_caso(self):
        # Como root (así corren las pruebas al compilar la imagen) hay que ponerse en los zapatos de otra cuenta.
        self.raiz.chmod(0o755)
        self.ventanilla.chmod(0o666)
        (self.raiz / "run/systemd/seats/seat0").write_text("IS_SEAT0=1\nACTIVE_UID=1234\n")
        dice = subprocess.run([sys.executable, "-c", "import os, socket, sys\nif not os.getuid(): os.setuid(60001)\ns = socket.socket(socket.AF_UNIX); s.connect(sys.argv[1])\ntry: s.sendall(b'cerrar internet camara usb\\n'); print(s.makefile().read())\nexcept OSError: print('colgó')", str(self.ventanilla)], capture_output=True, text=True, timeout=20)
        self.assertIn(dice.stdout.strip(), ('{"error": "permiso"}', "colgó"), dice.stderr)
        time.sleep(0.2)
        self.assertEqual((self.tabla(), self.usables(), self.reglas()), ("", self.TODAS, ""))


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
        for pide in ("ExecStopPost=/usr/libexec/andromeda-cerrojos abrir\n", "IPAddressDeny=any\n", "ProtectHome=yes\n", "NoNewPrivileges=yes\n"):
            self.assertIn(pide, servicio)


# ── Tor ──────────────────────────────────────────────────────────────────────
HUELLAS = {n: f"{n:040X}" for n in range(1, 10)}
PAISES = {1: ("185.1.1.1", "is"), 2: ("5.2.2.2", "ro"), 3: ("89.3.3.3", "ch"), 4: ("45.4.4.4", "se"), 5: ("51.5.5.5", "de"), 6: ("80.6.6.6", "??")}


def circuito(numero, *relevos, estado="BUILT", proposito="GENERAL", banderas="NEED_CAPACITY", hora="01"):
    ruta = ",".join(f"${HUELLAS[r]}~nombre{r}" for r in relevos)
    return f"{numero} {estado} {ruta} BUILD_FLAGS={banderas} PURPOSE={proposito} TIME_CREATED=2026-12-24T05:00:{hora}.000000"


class TorDeMentira(threading.Thread):
    """La ventanilla de control de Tor, con lo que contesta uno de verdad."""

    def __init__(self, carpeta):
        super().__init__(daemon=True)
        carpeta.mkdir(parents=True)
        (carpeta / "control_auth_cookie").write_bytes(bytes(range(32)))
        self.enchufe = socket.socket(socket.AF_UNIX)
        self.enchufe.bind(str(carpeta / "ventanilla"))
        self.enchufe.listen()
        self.circuitos, self.usos, self.avance, self.ordenes = [], [], 100, []

    def run(self):
        while True:
            try:
                s, _ = self.enchufe.accept()
            except OSError:
                return
            with s, s.makefile("r", newline="\r\n") as lector:
                dentro = False
                for renglon in lector:
                    orden = renglon.strip()
                    self.ordenes.append(orden.split()[0] + (" NEWNYM" if "NEWNYM" in orden else ""))
                    if orden == "AUTHENTICATE " + bytes(range(32)).hex():
                        dentro, dice = True, "250 OK\r\n"
                    elif not dentro:
                        dice = "514 Authentication required.\r\n"
                    elif orden.startswith("GETINFO "):
                        dice = self.contesta(orden.split()[1])
                    else:
                        dice = "250 OK\r\n"
                    s.sendall(dice.encode())

    def contesta(self, que):
        def varios(renglones):
            if len(renglones) == 1:
                return f"250-{que}={renglones[0]}\r\n250 OK\r\n"
            return f"250+{que}=\r\n" + "".join(f"{r}\r\n" for r in renglones) + ".\r\n250 OK\r\n"
        if que == "circuit-status":
            return varios(self.circuitos)
        if que == "stream-status":
            return varios(self.usos)
        if que == "status/bootstrap-phase":
            return varios([f'NOTICE BOOTSTRAP PROGRESS={self.avance} TAG=conn SUMMARY="Connecting"'])
        if que.startswith("ns/id/"):
            n = int(que[6:], 16)
            return varios([f"r nombre{n} AAAA 2038-01-01 00:00:00 {PAISES[n][0]} 9001 0", "s Fast Running Valid"]) if n in PAISES else "552 Unrecognized key\r\n"
        if que.startswith("ip-to-country/"):
            return varios([next(p for ip, p in PAISES.values() if ip == que[14:])])
        return "552 Unrecognized key\r\n"


class Camino(Equipo):
    def setUp(self):
        super().setUp()
        self.tor = TorDeMentira(self.raiz / "var/lib/tor/andromeda-phantom")
        self.addCleanup(self.tor.enchufe.close)
        self.tor.start()

    def test_los_paises_del_que_esta_en_uso(self):
        self.tor.circuitos = [circuito(3, 1, 2, 3, hora="05"), circuito(4, 1, 4, 5, hora="09"), circuito(5, 1, 2, estado="EXTENDED"), circuito(6, 1, 2, 4, proposito="HS_CLIENT_REND"), circuito(7, 4, 2, 5, banderas="IS_INTERNAL,NEED_UPTIME", hora="30")]
        self.tor.usos = ["12 SUCCEEDED 3 93.184.216.34:443", "13 SENTCONNECT 4 1.1.1.1:443"]
        _, di = self.llamar()
        self.assertEqual(di("camino"), {"tor": True, "avance": 100, "paises": ["IS", "RO", "CH"]})
        self.tor.usos = []                             # nadie usa ninguno: el más nuevo
        self.assertEqual(di("camino")["paises"], ["IS", "SE", "DE"])

    def test_pedir_otro(self):
        self.tor.circuitos = [circuito(3, 1, 2, 3, hora="05"), circuito(4, 1, 4, 5, hora="02")]
        _, di = self.llamar()
        self.assertEqual(di("camino")["paises"], ["IS", "RO", "CH"])
        self.assertEqual(di("otro")["paises"], ["IS", "SE", "DE"], "el de antes ya no cuenta, aunque Tor no lo haya cerrado")
        self.assertIn("SIGNAL NEWNYM", self.tor.ordenes)

    def test_mientras_conecta(self):
        self.tor.avance = 45
        _, di = self.llamar()
        self.assertEqual(di("camino"), {"tor": True, "avance": 45, "paises": []})

    def test_un_pais_que_no_se_sabe(self):
        self.tor.circuitos = [circuito(1, 1, 6, 9)]
        _, di = self.llamar()
        self.assertFalse(di("camino")["tor"], "un relevo que ya no existe: se vuelve a preguntar después")
        self.tor.circuitos = [circuito(1, 1, 6, 3)]
        self.assertEqual(di("camino")["paises"], ["IS", "", "CH"])


class SinTor(Equipo):
    def test_apagado(self):
        _, di = self.llamar()
        dice = di("camino")
        self.assertEqual((dice["tor"], dice["paises"]), (False, []))


class Piezas(unittest.TestCase):
    def test_tor_le_abre_solo_a_root(self):
        ajuste = (RAIZ / "etc/tor/andromeda-phantom.torrc").read_text()
        self.assertRegex(ajuste, r"(?m)^ControlSocket /var/lib/tor/andromeda-phantom/ventanilla$")
        self.assertRegex(ajuste, r"(?m)^CookieAuthentication 1$")
        self.assertNotRegex(ajuste, re.compile(r"^(ControlPort|.*WorldWritable|.*GroupWritable)", re.MULTILINE))


if __name__ == "__main__":
    unittest.main()
