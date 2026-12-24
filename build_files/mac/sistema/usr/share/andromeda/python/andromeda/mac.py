"""Andromeda en una Mac con chip T2: qué modelo es, qué trabaja ya y qué le falta.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import firmware_apple, recuperacion_apple
from .comun import t
from .firmware_apple import SinFirmware

RAIZ = Path(os.environ.get("ANDROMEDA_MAC_RAIZ") or "/")
FIRMWARE = RAIZ / "etc/andromeda/mac/firmware/brcm"
ARGUMENTOS = RAIZ / "usr/share/andromeda/mac/argumentos"
AYUDANTE = "/usr/libexec/andromeda-mac-raiz"
# Lo que deja el guion de macOS en la partición EFI: el nuestro y el de t2linux.
EN_EFI = ("andromeda-firmware.tar.gz", "firmware-raw.tar.gz", "firmware.tar")

MODELOS = {
    "MacBookAir8,1": ("MacBook Air de 2018", "MacBook Air (2018)"),
    "MacBookAir8,2": ("MacBook Air de 2019", "MacBook Air (2019)"),
    "MacBookAir9,1": ("MacBook Air de 2020", "MacBook Air (2020)"),
    "MacBookPro15,1": ("MacBook Pro de 15 pulgadas, 2018 o 2019", "15-inch MacBook Pro (2018 or 2019)"),
    "MacBookPro15,2": ("MacBook Pro de 13 pulgadas, 2018 o 2019", "13-inch MacBook Pro (2018 or 2019)"),
    "MacBookPro15,3": ("MacBook Pro de 15 pulgadas, 2018 o 2019", "15-inch MacBook Pro (2018 or 2019)"),
    "MacBookPro15,4": ("MacBook Pro de 13 pulgadas de 2019", "13-inch MacBook Pro (2019)"),
    "MacBookPro16,1": ("MacBook Pro de 16 pulgadas de 2019", "16-inch MacBook Pro (2019)"),
    "MacBookPro16,2": ("MacBook Pro de 13 pulgadas de 2020", "13-inch MacBook Pro (2020)"),
    "MacBookPro16,3": ("MacBook Pro de 13 pulgadas de 2020", "13-inch MacBook Pro (2020)"),
    "MacBookPro16,4": ("MacBook Pro de 16 pulgadas de 2019", "16-inch MacBook Pro (2019)"),
    "Macmini8,1": ("Mac mini de 2018", "Mac mini (2018)"),
    "iMac20,1": ("iMac de 27 pulgadas de 2020", "27-inch iMac (2020)"),
    "iMac20,2": ("iMac de 27 pulgadas de 2020", "27-inch iMac (2020)"),
    "iMacPro1,1": ("iMac Pro de 2017", "iMac Pro (2017)"),
    "MacPro7,1": ("Mac Pro de 2019", "Mac Pro (2019)"),
}


def _leer(ruta):
    try:
        return (RAIZ / ruta).read_text(errors="replace").strip("\0\n ")
    except OSError:
        return ""


def modelo():
    """«MacBookPro16,1», como se llama ella misma."""
    return _leer("sys/class/dmi/id/product_name")


def nombre():
    clave = modelo()
    return t(*MODELOS[clave]) if clave in MODELOS else clave


def _pci(fabricante, *aparatos):
    carpeta = RAIZ / "sys/bus/pci/devices"
    for uno in sorted(carpeta.iterdir()) if carpeta.is_dir() else ():
        ruta = uno.relative_to(RAIZ)
        if _leer(ruta / "vendor") == fabricante and (not aparatos or _leer(ruta / "device") in aparatos):
            yield ruta


def hay_t2():
    return "andromeda.mac=1" in _leer("proc/cmdline").split() or any(_pci("0x106b", "0x1801"))


def _con_controlador(*nombres):
    """¿Alguno de esos controladores ya tiene un aparato en la mano?"""
    return any((RAIZ / "sys/bus/hid/drivers" / n).is_dir() and any(e.name.count(":") == 2 for e in (RAIZ / "sys/bus/hid/drivers" / n).iterdir()) for n in nombres)


def _hay(patron):
    return any(True for _ in RAIZ.glob(patron))


def tiene_barra():
    return modelo().startswith("MacBookPro")


def tiene_firmware():
    return FIRMWARE.is_dir() and any(FIRMWARE.iterdir())


def argumentos():
    """Los argumentos de arranque que esta Mac necesita."""
    pedidos = [r.strip() for r in ARGUMENTOS.read_text().splitlines() if r.strip() and not r.startswith("#")]
    cual = modelo()
    if cual.startswith("iMac"):
        # Su tarjeta de red no aguanta que la pongan a dormir.
        pedidos.remove("pcie_aspm=force")
    if cual == "iMacPro1,1":
        pedidos.append("pcie_ports=compat")
    return pedidos


def argumentos_que_faltan(renglon=None):
    puestos = (_leer("proc/cmdline") if renglon is None else renglon).split()
    return [a for a in argumentos() if a not in puestos]


def revisar():
    """[(pieza, bien, detalle)]: qué trabaja ya en esta Mac. bien: True, False o None (no se sabe)."""
    portatil = modelo().startswith("MacBook")
    filas = []
    if portatil:
        filas.append((t("Teclado", "Keyboard"), _con_controlador("t2hid", "apple"), ""))
        filas.append((t("Trackpad", "Trackpad"), _con_controlador("t2_precision_trackpad"), ""))
    if tiene_barra():
        filas.append((t("Touch Bar", "Touch Bar"), _con_controlador("t2touchbar_kbd"), ""))
    filas.append((t("Sonido", "Sound"), "AppleT2" in _leer("proc/asound/cards"), ""))
    if portatil:
        filas.append((t("Cámara", "Camera"), _hay("sys/class/video4linux/video*"), ""))
    hay_red = _hay("sys/class/net/*/wireless")
    filas.append((t("Wi-Fi", "Wi-Fi"), hay_red, "" if hay_red else
                  t("falta el firmware: andromeda mac wifi", "the firmware is missing: andromeda mac wifi") if not tiene_firmware() else
                  t("tiene su firmware y no encendió: reinicia", "it has its firmware and did not start: restart")))
    filas.append((t("Bluetooth", "Bluetooth"), _hay("sys/class/bluetooth/hci*"), ""))
    faltan = argumentos_que_faltan()
    filas.append((t("Ajustes", "Settings"), not faltan, "" if not faltan else
                  t(f"faltan {len(faltan)} argumentos de arranque: andromeda mac ajustes", f"{len(faltan)} boot arguments are missing: andromeda mac ajustes")))
    return filas


# ── Firmware ─────────────────────────────────────────────────────────────────
def guardar_firmware(archivos, destino=None):
    """Escribe el firmware con sus nombres de Linux. Cambia la carpeta entera de una vez."""
    destino = Path(destino or FIRMWARE)
    hechos = firmware_apple.renombrar(archivos)
    destino.parent.mkdir(parents=True, exist_ok=True)
    nuevo = Path(tempfile.mkdtemp(prefix=".nuevo-", dir=destino.parent))
    try:
        for nombre_nuevo, contenido in hechos.items():
            (nuevo / nombre_nuevo).write_bytes(contenido)
            (nuevo / nombre_nuevo).chmod(0o644)
        nuevo.chmod(0o755)
        if destino.exists():
            shutil.rmtree(destino)
        nuevo.rename(destino)
    except BaseException:
        shutil.rmtree(nuevo, ignore_errors=True)
        raise
    return sorted(hechos)


def en_carpeta(carpeta):
    """El primer archivo de firmware que haya en esa carpeta, o None."""
    return next((Path(carpeta) / n for n in EN_EFI if (Path(carpeta) / n).is_file()), None)


def de_imagen(imagen, carpeta):
    """Saca de la imagen de recuperación solo la carpeta del firmware y la empaca, lista para guardar_firmware."""
    carpeta = Path(carpeta)
    fuera = carpeta / "fuera"
    hecho = subprocess.run(["7z", "x", "-y", "-bd", f"-o{fuera}", str(imagen), "-ir!*usr/share/firmware/*"], capture_output=True, text=True)
    origen = next((p for p in fuera.glob("*/usr/share/firmware") if p.is_dir()), None)
    if not origen:
        raise SinFirmware((hecho.stderr or hecho.stdout).strip()[-300:] or "7z")
    # Si algo falta, mejor saberlo antes de pedir la contraseña.
    firmware_apple.renombrar(firmware_apple.de_carpeta(origen))
    paquete = carpeta / EN_EFI[0]
    subprocess.run(["tar", "-czf", str(paquete), "-C", str(origen), "wifi", "bluetooth"], check=True, capture_output=True)
    return paquete


def bajar_de_apple(carpeta, avance=None):
    """Baja de Apple la recuperación de macOS, la comprueba y devuelve el paquete con el firmware."""
    imagen = recuperacion_apple.traer(carpeta, avance)
    try:
        return de_imagen(imagen, carpeta)
    finally:
        imagen.unlink(missing_ok=True)


def instalar(paquete):
    """Pide permiso de administrador y deja el firmware en su lugar. Devuelve el código del ayudante."""
    return subprocess.run(["pkexec", AYUDANTE, "firmware", str(paquete)]).returncode


def hay_sitio(carpeta, octetos):
    try:
        return shutil.disk_usage(carpeta).free > octetos
    except OSError:
        return True

