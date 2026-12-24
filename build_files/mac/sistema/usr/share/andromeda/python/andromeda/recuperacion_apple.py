"""Baja de Apple la imagen de recuperación de macOS y comprueba que sea la suya.

Es la misma que baja una Mac cuando enciendes con Opción-Comando-R. Adentro viene el firmware del
Wi-Fi y del Bluetooth, que Andromeda no puede repartir porque es de Apple.

A Apple solo se le pide «la recuperación de macOS Sonoma»: ni el número de serie de tu Mac ni su
modelo. La lista de sumas con la que se comprueba la imagen va firmada con la llave de Apple, así
que da igual por dónde haya pasado.

El protocolo y la llave salen de macrecovery.py, de OpenCorePkg (vit9696 y otros, licencia BSD de
3 cláusulas: /usr/share/licenses/andromeda-mac/OpenCorePkg.txt).

SPDX-FileCopyrightText: 2019 vit9696
SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: BSD-3-Clause
"""

import hashlib
import secrets
import struct
import urllib.request
from pathlib import Path

SERVIDOR = "http://osrecovery.apple.com"
# La MacBook Air de 2018, que se quedó en macOS Sonoma: esa versión trae el firmware de todos los
# chips que usan las Mac con T2.
SONOMA = "Mac-827FAC58A8FDFA22"
SIN_SERIE = "0" * 17
# Lo que ocupa la imagen, más o menos; para avisar antes de bajarla.
MEGAS = 750

LLAVE = int(
    "C3E748CAD9CD384329E10E25A91E43E1A762FF529ADE578C935BDDF9B13F2179D4855E6FC89E9E29CA12517D17DFA1ED"
    "CE0BEBF0EA7B461FFE61D94E2BDF72C196F89ACD3536B644064014DAE25A15DB6BB0852ECBD120916318D1CCDEA3C84C"
    "92ED743FC176D0BACA920D3FCF3158AFF731F88CE0623182A8ED67E650515F75745909F07D415F55FC15A35654D118C5"
    "5A462D37A3ACDA08612F3F3F6571761EFCCBCC299AEE99B3A4FD6212CCFFF5EF37A2C334E871191F7E1C31960E010A54"
    "E86FA3F62E6D6905E1CD57732410A3EB0C6B4DEFDABE9F59BF1618758C751CD56CEF851D1C0EAA1C558E37AC108DA908"
    "9863D20E2E7E4BF475EC66FE6B3EFDCF", 16)
CABEZA = struct.Struct("<4sIBBBxQQQ")
TROZO = struct.Struct("<I32s")


class NoSePudo(Exception):
    """Apple no contestó lo esperado, o lo que llegó no es suyo."""


def _abrir(direccion, galleta=None, cuerpo=None):
    encabezados = {"User-Agent": "InternetRecovery/1.0", "Connection": "close"}
    if galleta:
        encabezados["Cookie"] = galleta
    if cuerpo is not None:
        encabezados["Content-Type"] = "text/plain"
    pedido = urllib.request.Request(direccion, headers=encabezados, data=cuerpo)
    try:
        return urllib.request.urlopen(pedido, timeout=60)
    except OSError as error:
        raise NoSePudo(f"{direccion}: {error}") from error


def pedir(modelo=SONOMA):
    """Los datos de la imagen: dónde está, con qué permiso se baja y dónde está su lista de sumas."""
    with _abrir(f"{SERVIDOR}/") as respuesta:
        sesion = next((g.split(";")[0] for g in respuesta.headers.get_all("Set-Cookie") or [] if g.startswith("session=")), None)
    if not sesion:
        raise NoSePudo("Apple no abrió la sesión de recuperación")
    datos = {"cid": secrets.token_hex(8), "sn": SIN_SERIE, "bid": modelo, "k": secrets.token_hex(32),
             "fg": secrets.token_hex(32), "os": "latest"}
    cuerpo = "\n".join(f"{c}={v.upper() if c in ('cid', 'k', 'fg') else v}" for c, v in datos.items()).encode()
    with _abrir(f"{SERVIDOR}/InstallationPayload/RecoveryImage", sesion, cuerpo) as respuesta:
        texto = respuesta.read(65536).decode("utf-8", "replace")
    ficha = dict(renglon.split(": ", 1) for renglon in texto.splitlines() if ": " in renglon)
    if not {"AU", "AT", "CU", "CT"} <= ficha.keys():
        raise NoSePudo("Apple no dijo dónde está la imagen de recuperación")
    return ficha


def bajar(direccion, permiso, destino, avance=None):
    """Guarda el archivo en destino; avance(llevados, total) en bytes."""
    with _abrir(direccion, f"AssetToken={permiso}") as respuesta, open(destino, "wb") as archivo:
        total = int(respuesta.headers.get("Content-Length") or 0)
        llevados = 0
        while trozo := respuesta.read(1 << 20):
            archivo.write(trozo)
            llevados += len(trozo)
            if avance:
                avance(llevados, total)
    if total and llevados != total:
        raise NoSePudo("La descarga se cortó")


def trozos(lista, llave=LLAVE):
    """[(tamaño, suma)] de la lista de Apple, si su firma es buena."""
    if len(lista) < CABEZA.size:
        raise NoSePudo("La lista de sumas está cortada")
    marca, cabeza, version, metodo, firma, cuantos, desde, donde_firma = CABEZA.unpack_from(lista)
    if (marca, cabeza, version, metodo, firma, desde) != (b"CNKL", CABEZA.size, 1, 1, 1, CABEZA.size) or \
            not 0 < cuantos < 1 << 20 or donde_firma != desde + TROZO.size * cuantos or len(lista) != donde_firma + 256:
        raise NoSePudo("No reconozco la lista de sumas de Apple")
    # Firma RSA con PKCS #1 v1.5 y SHA-256: se compara el bloque entero.
    suma = hashlib.sha256(lista[:donde_firma]).digest()
    esperado = b"\x00\x01" + b"\xff" * 202 + b"\x00" + bytes.fromhex("3031300d060960864801650304020105000420") + suma
    numero = int.from_bytes(lista[donde_firma:], "little")
    if numero >= llave or pow(numero, 0x10001, llave).to_bytes(256, "big") != esperado:
        raise NoSePudo("La lista de sumas no está firmada por Apple")
    return [TROZO.unpack_from(lista, desde + n * TROZO.size) for n in range(cuantos)]


def revisar(imagen, lista):
    """Comprueba la imagen entera contra la lista firmada."""
    with open(imagen, "rb") as archivo:
        for tamano, suma in trozos(Path(lista).read_bytes()):
            trozo = archivo.read(tamano)
            if len(trozo) != tamano or hashlib.sha256(trozo).digest() != suma:
                raise NoSePudo("La imagen de recuperación llegó dañada")
        if archivo.read(1):
            raise NoSePudo("La imagen de recuperación trae algo de más")


def traer(carpeta, avance=None):
    """Deja en carpeta la imagen de recuperación, ya comprobada, y devuelve su ruta."""
    carpeta = Path(carpeta)
    ficha = pedir()
    lista, imagen = carpeta / "recuperacion.chunklist", carpeta / "recuperacion.dmg"
    bajar(ficha["CU"], ficha["CT"], lista)
    trozos(lista.read_bytes())
    bajar(ficha["AU"], ficha["AT"], imagen, avance)
    revisar(imagen, lista)
    return imagen
