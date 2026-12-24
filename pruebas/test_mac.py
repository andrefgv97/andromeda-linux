"""Andromeda en una Mac con chip T2: cuándo se mete, qué carga, y el firmware del Wi-Fi.

Todo con una Mac de mentira: carpetas que imitan a /sys y a /proc, y programas que solo apuntan lo
que les piden. Los controladores de verdad se cargan en pruebas/arranque.
"""

import contextlib
import hashlib
import io
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import apoyo

# En la imagen, lo de la Mac ya está instalado; en la repo, va aparte (solo es de una variante).
RAIZ = apoyo.RAIZ if os.environ.get("ANDROMEDA_RAIZ") else apoyo.REPO / "build_files/mac/sistema"
if not (RAIZ / "usr/bin/andromeda-mac").exists():
    raise unittest.SkipTest("esta variante no lleva lo de la Mac")

# El paquete «andromeda» junta las dos carpetas: la de siempre y la de la Mac.
import andromeda  # noqa: E402

andromeda.__path__.append(str(RAIZ / "usr/share/andromeda/python/andromeda"))
from andromeda import firmware_apple, mac, recuperacion_apple  # noqa: E402

CARGADOR = RAIZ / "usr/libexec/andromeda-mac-controladores"
B3 = "wifi/C-4364__s-B3"


class MacDeMentira:
    """Una raíz con lo justo: su PCI, su modelo y sus argumentos de arranque."""

    def __init__(self, modelo="MacBookPro16,1", t2=True, argumentos="quiet"):
        self._temporal = tempfile.TemporaryDirectory(prefix="andromeda-mac-")
        self.raiz = Path(self._temporal.name)
        self.pon("proc/cmdline", f"{argumentos}\n")
        self.pon("proc/sys/kernel/osrelease", "7.0.0-prueba\n")
        self.pon("sys/class/dmi/id/product_name", f"{modelo}\n")
        self.pon("sys/bus/pci/devices/0000:00:02.0/vendor", "0x8086\n")
        self.pon("sys/bus/pci/devices/0000:00:02.0/device", "0x3e9b\n")
        if t2:
            self.pon("sys/bus/pci/devices/0000:04:00.1/vendor", "0x106b\n")
            self.pon("sys/bus/pci/devices/0000:04:00.1/device", "0x1801\n")
        self.pon("usr/share/andromeda/mac/argumentos", (RAIZ / "usr/share/andromeda/mac/argumentos").read_text())

    def pon(self, ruta, texto=""):
        completa = self.raiz / ruta
        completa.parent.mkdir(parents=True, exist_ok=True)
        completa.write_text(texto)
        return completa

    def __enter__(self):
        self._cambios = [mock.patch.object(mac, "RAIZ", self.raiz), mock.patch.object(mac, "FIRMWARE", self.raiz / "etc/andromeda/mac/firmware/brcm"),
                         mock.patch.object(mac, "ARGUMENTOS", self.raiz / "usr/share/andromeda/mac/argumentos")]
        for cambio in self._cambios:
            cambio.start()
        return self

    def __exit__(self, *_):
        for cambio in self._cambios:
            cambio.stop()
        self._temporal.cleanup()


class Cargador(unittest.TestCase):
    ORDEN = "temprano t2hid\ntemprano t2touchbar_kbd sparse-keymap\ntemprano apple-t2-bridge\ncompleto t2sbs sbshc\ncompleto snd-apple-t2 snd snd-pcm\n"

    def correr(self, m, cuando, falla="", queja="Key was rejected by service"):
        """Corre el cargador con insmod y modprobe de mentira. Devuelve (código, lo que les pidió, lo que dice)."""
        # Funciones y no programas: al compilar la imagen, en /tmp no se puede ejecutar nada.
        falsos = m.pon("falsos.sh", "".join(f'{nombre}() {{ echo "{nombre} $*" >>"{m.raiz}/pedido"; case "$*" in *{falla or "nadie"}*) echo "ERROR: {queja}" >&2; return 1;; esac; }}\n'
                                            for nombre in ("insmod", "modprobe")))
        (m.raiz / "pedido").write_text("")
        hecho = subprocess.run(["bash", str(CARGADOR), cuando], capture_output=True, text=True,
                               env={"PATH": os.environ["PATH"], "BASH_ENV": str(falsos), "ANDROMEDA_MAC_RAIZ": str(m.raiz)})
        pedido = [re.sub(r"\S*/andromeda-mac/", "", r) for r in (m.raiz / "pedido").read_text().splitlines()]
        return hecho.returncode, pedido, hecho.stdout + hecho.stderr

    def con_nucleo(self, m):
        m.pon("usr/lib/modules/7.0.0-prueba/andromeda-mac/orden", self.ORDEN)
        m.pon("usr/share/t2-dsp/models.json", '{"MacBookPro16,1": "16_1"}')
        m.pon("usr/share/t2-dsp/pipewire/16_1.conf", "{}")
        m.pon("sys/module/firmware_class/parameters/path", "")

    def test_en_una_pc_no_hace_nada(self):
        with MacDeMentira("Una PC", t2=False) as m:
            self.con_nucleo(m)
            codigo, pedido, _ = self.correr(m, "completo")
            self.assertEqual((codigo, pedido), (0, []))
            self.assertFalse((m.raiz / "run").exists())
            self.assertFalse((m.raiz / "etc").exists())

    def test_temprano_solo_lo_del_teclado(self):
        with MacDeMentira() as m:
            self.con_nucleo(m)
            codigo, pedido, _ = self.correr(m, "temprano")
            self.assertEqual(codigo, 0)
            self.assertEqual(pedido, ["insmod t2hid.ko", "modprobe -q sparse-keymap", "insmod t2touchbar_kbd.ko", "insmod apple-t2-bridge.ko"])
            self.assertIn("blacklist hid_apple\n", (m.raiz / "run/modprobe.d/andromeda-mac.conf").read_text())
            self.assertFalse((m.raiz / "etc").exists())

    def test_completo_no_repite_y_pone_el_sonido_y_el_firmware(self):
        with MacDeMentira() as m:
            self.con_nucleo(m)
            for ya in ("t2hid", "t2touchbar_kbd", "apple_t2_bridge"):
                (m.raiz / "sys/module" / ya).mkdir(parents=True)
            (m.raiz / "etc/andromeda/mac/firmware/brcm").mkdir(parents=True)
            codigo, pedido, _ = self.correr(m, "completo")
            self.assertEqual(codigo, 0)
            self.assertEqual(pedido, ["modprobe -q sbshc", "insmod t2sbs.ko", "modprobe -q snd", "modprobe -q snd-pcm", "insmod snd-apple-t2.ko"])
            ajuste = m.raiz / "etc/pipewire/pipewire.conf.d/51-t2-dsp.conf"
            self.assertEqual(os.readlink(ajuste), "/usr/share/t2-dsp/pipewire/16_1.conf")
            self.assertEqual((m.raiz / "sys/module/firmware_class/parameters/path").read_text(), "/etc/andromeda/mac/firmware")

    def test_respeta_el_ajuste_de_sonido_de_la_persona(self):
        with MacDeMentira() as m:
            self.con_nucleo(m)
            propio = m.pon("etc/pipewire/pipewire.conf.d/51-t2-dsp.conf", "el mío")
            self.correr(m, "completo")
            self.assertEqual((propio.is_symlink(), propio.read_text()), (False, "el mío"))
            propio.unlink()
            propio.symlink_to("/dev/null")           # así se apaga
            self.correr(m, "completo")
            self.assertEqual(os.readlink(propio), "/dev/null")

    def test_si_uno_falla_sigue_con_los_demas_y_lo_dice(self):
        with MacDeMentira() as m:
            self.con_nucleo(m)
            codigo, pedido, dice = self.correr(m, "completo", falla="t2hid.ko")
            self.assertEqual(codigo, 1)
            self.assertIn("insmod snd-apple-t2.ko", pedido)
            self.assertIn("Key was rejected", dice)

    def test_uno_que_no_encuentra_su_aparato_no_es_una_falla(self):
        with MacDeMentira() as m:
            self.con_nucleo(m)
            codigo, pedido, dice = self.correr(m, "completo", falla="t2sbs.ko", queja="could not insert module: No such device")
            self.assertEqual(codigo, 0)
            self.assertIn("insmod snd-apple-t2.ko", pedido)
            self.assertIn("t2sbs: aquí no hace falta", dice)

    def test_un_nucleo_sin_ellos_se_nota(self):
        with MacDeMentira() as m:
            codigo, pedido, dice = self.correr(m, "temprano")
            self.assertEqual((codigo, pedido), (1, []))
            self.assertIn("no trae los controladores", dice)


class EstaMac(unittest.TestCase):
    def test_sabe_cual_es(self):
        with MacDeMentira("MacBookPro15,2"):
            self.assertTrue(mac.hay_t2())
            self.assertIn("13", mac.nombre())
        with MacDeMentira("Un modelo nuevo"):
            self.assertEqual(mac.nombre(), "Un modelo nuevo")
        with MacDeMentira("MacBookPro14,1", t2=False):
            self.assertFalse(mac.hay_t2())
        with MacDeMentira("Una PC", t2=False, argumentos="quiet andromeda.mac=1"):
            self.assertTrue(mac.hay_t2())

    def test_dice_que_falta(self):
        with MacDeMentira() as m:
            filas = {p: (b, d) for p, b, d in mac.revisar()}
            self.assertFalse(any(b for b, _ in filas.values()))
            self.assertIn("andromeda mac wifi", filas["Wi-Fi"][1])
            for ruta in ("sys/bus/hid/drivers/t2hid/0003:05AC:0340.0001", "sys/bus/hid/drivers/t2_precision_trackpad/0003:05AC:0340.0002", "sys/bus/hid/drivers/t2touchbar_kbd/0003:05AC:8302.0005",
                         "sys/class/video4linux/video0", "sys/class/net/wlan0/wireless", "sys/class/bluetooth/hci0"):
                (m.raiz / ruta).mkdir(parents=True)
            m.pon("proc/asound/cards", " 0 [t2-16_1        ]: AppleT2x6 - AppleT2x6\n")
            m.pon("proc/cmdline", " ".join(mac.argumentos()))
            self.assertTrue(all(b for _, b, _ in mac.revisar()), mac.revisar())

    def test_una_mini_no_tiene_trackpad(self):
        with MacDeMentira("Macmini8,1"):
            self.assertEqual({"Sonido", "Wi-Fi", "Bluetooth", "Ajustes"} if mac.t("a", "b") == "a" else {"Sound", "Wi-Fi", "Bluetooth", "Settings"}, {p for p, _, _ in mac.revisar()})

    def test_argumentos(self):
        with MacDeMentira():
            todos = mac.argumentos()
            self.assertIn("intel_iommu=on", todos)
            self.assertEqual(len(todos), len(set(todos)))
            for uno in todos:
                self.assertRegex(uno, r"^[A-Za-z0-9_.]+=[A-Za-z0-9_,.]+$")
            self.assertEqual(mac.argumentos_que_faltan("quiet iommu=pt"), [a for a in todos if a != "iommu=pt"])
            self.assertEqual(mac.argumentos_que_faltan(" ".join(todos)), [])
        with MacDeMentira("iMacPro1,1"):
            self.assertNotIn("pcie_aspm=force", mac.argumentos())
            self.assertIn("pcie_ports=compat", mac.argumentos())


def firmware_de_mentira(carpeta):
    """Como lo ordena macOS: pocos archivos y muchos enlaces entre ellos."""
    carpeta = Path(carpeta)
    archivos = {f"{B3}/borneo.trx": b"radio", f"{B3}/borneo.clmb": b"reglas", f"{B3}/borneo.txcb": b"potencia",
                f"{B3}/bali.clmb": b"reglas de bali", f"{B3}/bali.txcb": b"potencia de bali",
                f"{B3}/P-bali_M-HRPN_V-u__m-7.7.txt": b"sromrev=11 \n boardrev=0x1\n\n", f"{B3}/P-bali_M-HRPN_V-u__m-7.9.txt": b"sromrev=11 \nboardrev=0x1\n",
                f"{B3}/P-bali_M-HRPN_V-m__m-7.7.txt": b"sromrev=11\nboardrev=0x2\n", f"{B3}/P-bali_M-HRPN_V-m__m-7.9.txt": b"sromrev=11\nboardrev=0x3\n",
                "wifi/C-4378__s-B1/capri.trx": b"de otra Mac", "wifi/bali-PlatformConfig.plist": b"<plist/>",
                "bluetooth/BCM4377B3_97.93.150_PCIE_Formosa_MFG_GEN_20220101_PROD.signed.bin": b"viejo",
                "bluetooth/BCM4377B3_97.93.153_PCIE_Formosa_MFG_GEN_20230208_PROD.signed.bin": b"nuevo",
                "bluetooth/BCM4377B3_97.93.999_PCIE_Formosa_MFG_GEN_20230208_DEV.signed.bin": b"de laboratorio",
                "bluetooth/BCM4377B3__PCIE_Formosa_MFG_GEN__PRODK_R_.ptb": b"ajustes", "bluetooth/BCM4377B3__PCIE_Formosa_MFG_GEN__DEVK_R_.ptb": b"de laboratorio",
                "bluetooth/BCM4378B1_18.1.111.1.1_PCIE_macOS_Capri_MUR.bin": b"de otra Mac"}
    for ruta, contenido in archivos.items():
        (carpeta / ruta).parent.mkdir(parents=True, exist_ok=True)
        (carpeta / ruta).write_bytes(contenido)
    for enlace, a in ((f"{B3}/bali.trx", "borneo.trx"), (f"{B3}/bali-X2.trx", "bali.trx"), (f"{B3}/bali-X2.clmb", "bali.clmb"),
                      (f"{B3}/P-bali-X2_M-HRPN_V-u__m-7.7.txt", "P-bali_M-HRPN_V-u__m-7.7.txt"), (f"{B3}/malo.trx", "/etc/passwd")):
        (carpeta / enlace).symlink_to(a)


ESPERADO = {"brcmbt4377b3-apple,formosa.bin": b"nuevo", "brcmbt4377b3-apple,formosa.ptb": b"ajustes",
            "brcmfmac4364b3-pcie.apple,bali-HRPN-m-7.7.txt": b"sromrev=11\nboardrev=0x2\n", "brcmfmac4364b3-pcie.apple,bali-HRPN-m-7.9.txt": b"sromrev=11\nboardrev=0x3\n",
            "brcmfmac4364b3-pcie.apple,bali-HRPN-u.txt": b"sromrev=11 \nboardrev=0x1\n",
            "brcmfmac4364b3-pcie.apple,bali.bin": b"radio", "brcmfmac4364b3-pcie.apple,bali.clm_blob": b"reglas de bali", "brcmfmac4364b3-pcie.apple,bali.txcap_blob": b"potencia de bali",
            "brcmfmac4364b3-pcie.apple,borneo.bin": b"radio", "brcmfmac4364b3-pcie.apple,borneo.clm_blob": b"reglas", "brcmfmac4364b3-pcie.apple,borneo.txcap_blob": b"potencia"}


class Firmware(unittest.TestCase):
    """Los nombres se compararon con los del guion de t2linux, sobre la recuperación de Sonoma: 92 de 92 iguales."""

    def setUp(self):
        temporal = tempfile.TemporaryDirectory(prefix="andromeda-firmware-")
        self.addCleanup(temporal.cleanup)
        self.lugar = Path(temporal.name)
        firmware_de_mentira(self.lugar / "firmware")

    def test_de_carpeta_y_de_paquete_da_lo_mismo(self):
        self.assertEqual(firmware_apple.renombrar(firmware_apple.de_carpeta(self.lugar / "firmware")), ESPERADO)
        paquete = self.lugar / "p.tar.gz"
        subprocess.run(["tar", "-czf", paquete, "-C", self.lugar / "firmware", "wifi", "bluetooth"], check=True)
        self.assertEqual(firmware_apple.renombrar(firmware_apple.de_archivo(paquete)), ESPERADO)

    def test_lo_que_ya_viene_con_su_nombre_pasa_igual(self):
        with tarfile.open(self.lugar / "t2linux.tar", "w") as tar:
            for nombre, contenido in ESPERADO.items():
                ficha = tarfile.TarInfo(nombre)
                ficha.size = len(contenido)
                tar.addfile(ficha, io.BytesIO(contenido))
        self.assertEqual(firmware_apple.renombrar(firmware_apple.de_archivo(self.lugar / "t2linux.tar")), ESPERADO)

    def test_un_paquete_malo_no_pasa(self):
        with tarfile.open(self.lugar / "malo.tar", "w") as tar:
            for nombre in (f"../../{B3}/../../../etc/x.trx", "etc/passwd", f"{B3}/bali.sh"):
                ficha = tarfile.TarInfo(nombre)
                ficha.size = 4
                tar.addfile(ficha, io.BytesIO(b"hola"))
            ficha = tarfile.TarInfo(f"{B3}/bali.trx")
            ficha.type, ficha.linkname = tarfile.SYMTYPE, "/etc/shadow"
            tar.addfile(ficha)
        with self.assertRaises(firmware_apple.SinFirmware):
            firmware_apple.renombrar(firmware_apple.de_archivo(self.lugar / "malo.tar"))
        (self.lugar / "basura").write_bytes(b"no soy un tar")
        with self.assertRaises(firmware_apple.SinFirmware):
            firmware_apple.renombrar(firmware_apple.de_archivo(self.lugar / "basura"))

    def test_guardar_cambia_todo_de_una_vez(self):
        destino = self.lugar / "etc/firmware/brcm"
        destino.mkdir(parents=True)
        (destino / "viejo.bin").write_bytes(b"")
        self.assertEqual(mac.guardar_firmware(firmware_apple.de_carpeta(self.lugar / "firmware"), destino), sorted(ESPERADO))
        self.assertEqual({a.name: a.read_bytes() for a in destino.iterdir()}, ESPERADO)
        self.assertEqual({oct(a.stat().st_mode & 0o777) for a in destino.iterdir()}, {"0o644"})
        with self.assertRaises(firmware_apple.SinFirmware):
            mac.guardar_firmware([], destino)
        self.assertEqual(len(list(destino.iterdir())), len(ESPERADO))
        self.assertEqual([p.name for p in destino.parent.iterdir()], ["brcm"])

    def test_el_guion_de_macos(self):
        """Con un macOS de mentira: el paquete que deja se instala tal cual."""
        guion = apoyo.REPO / "mac/firmware-para-linux.sh"
        if not guion.exists():
            self.skipTest("solo en la repo")
        (self.lugar / "firmware" / B3 / "malo.trx").unlink()
        texto = guion.read_text().replace("origen=/usr/share/firmware", f"origen={self.lugar}/firmware")
        (self.lugar / "guion.sh").write_text(texto)
        programas, efi = self.lugar / "programas", self.lugar / "EFI"
        programas.mkdir()
        efi.mkdir()
        de_mentira = {"uname": "echo Darwin", "sudo": '"$@"',
                      "diskutil": f'''echo "$*" >>"{self.lugar}/diskutil"
case "$1" in
    list) printf '%s\\n' "/dev/disk0 (internal, physical):" "   #:                       TYPE NAME                    SIZE       IDENTIFIER" "   1:                        EFI EFI                     314.6 MB   disk0s1" "   2:                 Apple_APFS Container disk1         500.0 GB   disk0s2" ;;
    info) printf '%s\\n' "   Device Node:               /dev/disk0s1" "   Mount Point:               {efi}" ;;
esac'''}
        for nombre, cuerpo in de_mentira.items():
            (programas / nombre).write_text(f"#!/bin/bash\n{cuerpo}\n")
            (programas / nombre).chmod(0o755)
        entorno = {**os.environ, "PATH": f"{programas}:{os.environ['PATH']}"}
        hecho = subprocess.run(["bash", self.lugar / "guion.sh"], capture_output=True, text=True, env=entorno)
        self.assertEqual(hecho.returncode, 0, hecho.stderr)
        self.assertEqual(firmware_apple.renombrar(firmware_apple.de_archivo(mac.en_carpeta(efi))), ESPERADO)
        self.assertEqual((self.lugar / "diskutil").read_text().split("\n")[-2], "unmount disk0s1")
        otra = self.lugar / "memoria"
        otra.mkdir()
        subprocess.run(["bash", self.lugar / "guion.sh", otra], check=True, capture_output=True, env=entorno)
        self.assertEqual(firmware_apple.renombrar(firmware_apple.de_archivo(mac.en_carpeta(otra))), ESPERADO)


class DeApple(unittest.TestCase):
    """La comprobación de la descarga, con una llave propia: la de Apple firma solo lo de Apple."""

    # Dos primos de 1024 bits hechos para esta prueba.
    @classmethod
    def setUpClass(cls):
        from cryptography.hazmat.primitives.asymmetric import rsa
        llave = rsa.generate_private_key(public_exponent=0x10001, key_size=2048).private_numbers()
        cls.d, cls.n = llave.d, llave.public_numbers.n

    def lista(self, imagen, tamano=1000, firma=True):
        trozos = [imagen[i:i + tamano] for i in range(0, len(imagen), tamano)]
        cuerpo = recuperacion_apple.CABEZA.pack(b"CNKL", 36, 1, 1, 1, len(trozos), 36, 36 + 36 * len(trozos))
        cuerpo += b"".join(recuperacion_apple.TROZO.pack(len(t), hashlib.sha256(t).digest()) for t in trozos)
        suma = hashlib.sha256(cuerpo if firma else b"otra cosa").digest()
        bloque = b"\x00\x01" + b"\xff" * 202 + b"\x00" + bytes.fromhex("3031300d060960864801650304020105000420") + suma
        return cuerpo + pow(int.from_bytes(bloque, "big"), self.d, self.n).to_bytes(256, "little")

    def revisar(self, imagen, lista):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(recuperacion_apple.trozos, "__defaults__", (self.n,)):
            (Path(d) / "i").write_bytes(imagen)
            (Path(d) / "l").write_bytes(lista)
            recuperacion_apple.revisar(Path(d) / "i", Path(d) / "l")

    def test_la_buena_pasa_y_las_demas_no(self):
        imagen = os.urandom(2500)
        self.revisar(imagen, self.lista(imagen))
        malas = {"dañada": (imagen[:-1] + bytes([imagen[-1] ^ 1]), self.lista(imagen)), "cortada": (imagen[:2000], self.lista(imagen)), "de más": (imagen + b"x", self.lista(imagen)),
                 "sin firma buena": (imagen, self.lista(imagen, firma=False)), "vacía": (imagen, b""), "otra cosa": (imagen, os.urandom(500))}
        for como, (una, lista) in malas.items():
            with self.subTest(como), self.assertRaises(recuperacion_apple.NoSePudo):
                self.revisar(una, lista)

    def test_no_manda_nada_de_la_mac(self):
        """A Apple le llega siempre el mismo modelo y ninguna serie."""
        pedidos = []

        class Respuesta(io.BytesIO):
            headers = mock.Mock(get_all=lambda _: ["session=abc; path=/"])

        def abrir(pedido, timeout):
            pedidos.append((pedido.full_url, pedido.data))
            return Respuesta(b"AP: x\nAU: http://a/i.dmg\nAT: t\nCU: http://a/l\nCT: u\n")

        with mock.patch("urllib.request.urlopen", abrir), MacDeMentira("MacBookPro16,1"):
            self.assertEqual(recuperacion_apple.pedir()["AU"], "http://a/i.dmg")
        campos = dict(r.split("=", 1) for r in pedidos[-1][1].decode().split("\n"))
        self.assertEqual((campos["bid"], campos["sn"], campos["os"]), (recuperacion_apple.SONOMA, "0" * 17, "latest"))
        self.assertEqual(set(campos), {"cid", "sn", "bid", "k", "fg", "os"})


class Orden(unittest.TestCase):
    def correr(self, *orden, **entorno):
        ruta = f"{apoyo.PYTHON}"
        programa = "import sys, runpy, andromeda\n" \
                   f"andromeda.__path__.append({str(RAIZ / 'usr/share/andromeda/python/andromeda')!r})\n" \
                   f"sys.argv = ['andromeda-mac', *{list(orden)!r}]\n" \
                   f"runpy.run_path({str(RAIZ / 'usr/bin/andromeda-mac')!r}, run_name='__main__')\n"
        return subprocess.run([sys.executable, "-B", "-c", programa], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              env={**os.environ, "PYTHONPATH": ruta, "LANG": "es_MX.UTF-8", "LC_ALL": "", **entorno})

    def test_en_una_pc_lo_dice_y_el_saludo_se_calla(self):
        with MacDeMentira("Una PC", t2=False) as m:
            hecho = self.correr(ANDROMEDA_MAC_RAIZ=str(m.raiz))
            self.assertEqual(hecho.returncode, 1)
            self.assertIn("chip T2", hecho.stderr)
            hecho = self.correr("saludo", ANDROMEDA_MAC_RAIZ=str(m.raiz))
            self.assertEqual((hecho.returncode, hecho.stdout, hecho.stderr), (0, "", ""))

    def test_en_una_mac_dice_que_trabaja(self):
        with MacDeMentira() as m:
            hecho = self.correr(ANDROMEDA_MAC_RAIZ=str(m.raiz))
            self.assertEqual(hecho.returncode, 0, hecho.stderr)
            self.assertIn("MacBook Pro de 16 pulgadas de 2019", hecho.stdout)
            self.assertIn("andromeda mac wifi", hecho.stdout)
            self.assertEqual(self.correr("volar", ANDROMEDA_MAC_RAIZ=str(m.raiz)).returncode, 2)


class EnLaImagen(unittest.TestCase):
    """Con los controladores ya hechos (solo corre dentro de la imagen)."""

    def setUp(self):
        if not os.environ.get("ANDROMEDA_RAIZ"):
            self.skipTest("solo en la imagen")
        self.nucleo = next(p for p in Path("/usr/lib/modules").iterdir() if (p / "vmlinuz").exists())
        self.carpeta = self.nucleo / "andromeda-mac"

    def test_son_para_este_nucleo_y_no_estan_en_los_indices(self):
        orden = [r.split() for r in (self.carpeta / "orden").read_text().splitlines()]
        self.assertEqual({p.name for p in self.carpeta.glob("*.ko")}, {f"{r[1]}.ko" for r in orden})
        for _, nombre, *pide in orden:
            sello = subprocess.run(["modinfo", "-F", "vermagic", self.carpeta / f"{nombre}.ko"], check=True, capture_output=True, text=True).stdout
            self.assertEqual(sello.split()[0], self.nucleo.name)
            for otro in pide:
                self.assertEqual(subprocess.run(["modinfo", "-k", self.nucleo.name, otro], capture_output=True).returncode, 0, f"{nombre} pide {otro}")
        for indice in ("modules.dep", "modules.alias"):
            texto = (self.nucleo / indice).read_text()
            self.assertNotIn("andromeda-mac", texto)
            self.assertNotIn("t2hid", texto)

    def test_el_sonido_de_cada_modelo_esta_completo(self):
        import json
        base = Path("/usr/share/t2-dsp")
        for modelo, perfil in json.loads((base / "models.json").read_text()).items():
            with self.subTest(modelo):
                texto = (base / "pipewire" / f"{perfil}.conf").read_text()
                for archivo in re.findall(r"/usr/share/t2-dsp/[^\"]+\.wav", texto):
                    self.assertTrue(Path(archivo).is_file(), archivo)

    def test_los_servicios_estan_listos(self):
        for unidad in ("andromeda-mac.service", "andromeda-mac-firmware.service"):
            self.assertEqual(subprocess.run(["systemctl", "--root=/", "is-enabled", unidad], capture_output=True, text=True).stdout.strip(), "enabled")
        with contextlib.suppress(FileNotFoundError):
            self.assertFalse(Path("/usr/lib/systemd/system/sysinit.target.wants/andromeda-mac-temprano.service").exists())


if __name__ == "__main__":
    unittest.main()
