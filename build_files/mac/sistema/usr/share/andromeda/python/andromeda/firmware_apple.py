"""El firmware del Wi-Fi y del Bluetooth de una Mac con chip T2, con los nombres que busca Linux.

macOS lo guarda en /usr/share/firmware, ordenado a su manera:

    wifi/C-4364__s-B3/bali.trx
    wifi/C-4364__s-B3/bali-X2.clmb
    wifi/C-4364__s-B3/P-bali-X2_M-HRPN_V-u__m-7.7.txt
    bluetooth/BCM4377B3_97.93.153_PCIE_Formosa_MFG_GEN_20230208_PROD.signed.bin

y brcmfmac, el controlador de Linux, pide cada archivo por la placa y la antena de esa Mac:

    brcmfmac4364b3-pcie.apple,bali-HRPN-u-7.7-X2.txt

Si no lo encuentra, va quitando apellidos. Por eso, cuando todos los archivos de una rama son
iguales se guarda uno solo con el nombre corto; si son distintos, cada uno con el suyo.

El método es de los proyectos Asahi Linux y t2linux (licencia MIT); esta es una versión propia.

SPDX-FileCopyrightText: The Asahi Linux Contributors
SPDX-FileCopyrightText: 2024 Aditya Garg, Orlando Chamberlain y Sharpened Blade (t2linux)
SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: MIT
"""

import re
import tarfile
from pathlib import Path, PurePosixPath

# Los chips de Wi-Fi que Apple usó en las Mac con T2: BCM4355, BCM4364 (dos versiones) y BCM4377.
CHIPS = ("C-4355__s-C1", "C-4364__s-B2", "C-4364__s-B3", "C-4377__s-B3")
TERMINA = {"trx": "bin", "txt": "txt", "clmb": "clm_blob", "txcb": "txcap_blob"}
# El orden de los apellidos: placa, módulo, fabricante, versión y antena.
APELLIDOS = ("P", "M", "V", "m", "A")
FABRICANTES = {"MUR": "m", "USI": "u", "GEN": None}
# Lo más grande que he visto pesa 1.5 MB. Un archivo mucho mayor no es firmware.
TOPE = 8 << 20
NOMBRE_BUENO = re.compile(r"(brcmfmac4(355|364|377)[a-c][0-9]-pcie|brcmbt4377[a-c][0-9])[A-Za-z0-9.,_-]*\.(bin|txt|clm_blob|txcap_blob|ptb)")


class SinFirmware(Exception):
    """Ahí no hay firmware de una Mac."""


def _placa(ruta):
    """(chip, versión, extensión, apellidos) de un archivo de Wi-Fi de macOS, o None."""
    carpeta, nombre = ruta.parent.name, ruta.name
    if carpeta not in CHIPS or "." not in nombre:
        return None
    base, extension = nombre.rsplit(".", 1)
    if extension not in TERMINA:
        return None
    datos = {}
    for pieza in f"{carpeta}_{base if extension == 'txt' else f'P-{base}'}".split("_"):
        if pieza:
            letra, _, valor = pieza.partition("-")
            if letra == "P" and "-" in valor:
                valor, _, datos["A"] = valor.partition("-")
            datos[letra] = valor
    if not {"C", "s", "P"} <= datos.keys() or datos.keys() - {"C", "s", *APELLIDOS}:
        return None
    return datos["C"], datos["s"].lower(), extension, [datos[a] for a in APELLIDOS if a in datos]


def _ajustes(contenido):
    """La NVRAM sin los espacios de sobra y los renglones vacíos que a Linux no le gustan."""
    renglones = []
    for renglon in contenido.decode("latin-1").split("\n"):
        if renglon.strip():
            clave, igual, valor = renglon.partition("=")
            renglones.append(f"{clave.strip()}{igual}{valor}\n")
    return "".join(renglones).encode("latin-1")


def _podar(rama):
    """Una rama es {apellido: rama} y, en None, su archivo. Si todas sus hijas son el mismo archivo, basta el suyo."""
    hijas = {a: r for a, r in rama.items() if a is not None}
    for hija in hijas.values():
        _podar(hija)
    if hijas and None not in rama:
        unos = [hija.get(None) for hija in hijas.values()]
        completas = [{a: r for a, r in hija.items() if a is not None} for hija in hijas.values()]
        if unos[0] is not None and all(uno == unos[0] for uno in unos) and all(c == completas[0] for c in completas):
            rama[None] = unos[0]
    if None in rama and all(hija == {None: rama[None]} for hija in hijas.values()):
        for apellido in hijas:
            del rama[apellido]


def _hojas(rama, apellidos=()):
    if None in rama:
        yield apellidos, rama[None]
    for apellido, hija in rama.items():
        if apellido is not None:
            yield from _hojas(hija, (*apellidos, apellido))


def _wifi(archivos):
    arboles = {}
    for ruta, contenido in archivos:
        placa = _placa(ruta)
        if not placa:
            continue
        chip, version, extension, apellidos = placa
        rama = arboles.setdefault((chip, version, extension), {})
        for apellido in apellidos:
            rama = rama.setdefault(apellido, {})
        rama[None] = _ajustes(contenido) if extension == "txt" else contenido
    for (chip, version, extension), arbol in arboles.items():
        # La placa se queda siempre: dos Mac con el mismo chip no comparten archivos.
        for placa, rama in arbol.items():
            _podar(rama)
            for apellidos, contenido in _hojas(rama, (placa,)):
                yield f"brcmfmac{chip}{version}-pcie.apple,{'-'.join(apellidos)}.{TERMINA[extension]}", contenido


def _bluetooth(archivos):
    """Solo el del BCM4377. En las otras Mac con T2, el chip de Bluetooth trae el suyo adentro."""
    for ruta, contenido in archivos:
        partes = ruta.stem.split("_")
        chip = re.fullmatch(r"BCM(4377)([A-Z][0-9])", partes[0], re.I)
        # Los que dicen DEV son para las Mac de los laboratorios de Apple.
        if ruta.suffix not in (".bin", ".ptb") or not chip or "PCIE" not in partes or "_DEV" in ruta.name:
            continue
        resto = partes[partes.index("PCIE") + 1:]
        placa = next((p for p in resto if p != "macOS"), "")
        de = {FABRICANTES[p] for p in partes if p in FABRICANTES}
        if not placa or len(de) != 1:
            continue
        fabricante = de.pop()
        # Algunas placas llevan pegado un ES2, de cuando el chip era una muestra.
        yield (f"brcmbt{chip[1]}{chip[2].lower()}-apple,{placa.removesuffix('ES2').lower()}"
               f"{f'-{fabricante}' if fabricante else ''}{ruta.suffix}"), contenido


def _sirve(ruta):
    return ruta.parent.name in CHIPS or "bluetooth" in ruta.parts or NOMBRE_BUENO.fullmatch(ruta.name)


def de_carpeta(carpeta):
    """[(ruta, contenido)] del firmware de una carpeta «firmware» de macOS.

    Varios son enlaces a otro de la misma carpeta: se siguen, mientras no se salgan de ella.
    """
    carpeta = Path(carpeta).resolve()
    for ruta in sorted(carpeta.rglob("*")):
        corta = PurePosixPath(ruta.relative_to(carpeta))
        if _sirve(corta) and ruta.is_file() and ruta.resolve().is_relative_to(carpeta) and ruta.stat().st_size <= TOPE:
            yield corta, ruta.read_bytes()


def de_archivo(archivo):
    """Lo mismo, de un .tar o .tar.gz. Solo se leen los archivos: nada se desempaca en el disco."""
    try:
        with tarfile.open(archivo) as tar:
            # Todas las fichas primero: un enlace puede ir antes que el archivo al que lleva.
            for ficha in tar.getmembers():
                ruta = PurePosixPath(ficha.name)
                if not _sirve(ruta) or not (ficha.isreg() or ficha.issym() or ficha.islnk()):
                    continue
                try:
                    contenido = tar.extractfile(ficha).read(TOPE + 1)
                except (KeyError, AttributeError):      # un enlace a algo que no viene en el paquete
                    continue
                if len(contenido) <= TOPE:
                    yield ruta, contenido
    except (tarfile.TarError, EOFError, OSError) as error:
        raise SinFirmware(str(error)) from error


def renombrar(archivos):
    """{nombre para Linux: contenido} a partir de lo que guarda macOS. Lo que ya viene con su nombre pasa igual."""
    # En orden: del Bluetooth puede venir más de una versión con el mismo nombre final, y se queda la última.
    archivos = sorted(((PurePosixPath(ruta), contenido) for ruta, contenido in archivos), key=lambda a: a[0])
    hechos = {ruta.name: contenido for ruta, contenido in archivos if NOMBRE_BUENO.fullmatch(ruta.name)}
    hechos |= dict(_wifi(a for a in archivos if a[0].parent.name in CHIPS))
    hechos |= dict(_bluetooth(a for a in archivos if "bluetooth" in a[0].parts))
    hechos = {nombre: hechos[nombre] for nombre in sorted(hechos) if NOMBRE_BUENO.fullmatch(nombre)}
    if not any(nombre.startswith("brcmfmac") and nombre.endswith(".bin") for nombre in hechos):
        raise SinFirmware("No trae el firmware del Wi-Fi")
    return hechos
