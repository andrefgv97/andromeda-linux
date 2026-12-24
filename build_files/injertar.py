#!/usr/bin/python3
"""Añade archivos al final de un initramfs, sin rehacerlo.

    injertar.py INITRAMFS RUTA…        (rutas del sistema: quedan en el mismo lugar)

Un initramfs es una cadena de archivos cpio, comprimidos o no, y el núcleo los abre en orden: lo
que venga después se suma a lo anterior, o lo reemplaza. Rehacerlo con dracut cambiaría 268 MB que
Bazzite ya probó con sus controladores; esto deja los suyos intactos y agrega los nuestros.

Los archivos van con fechas y números fijos, para que dos compilaciones den lo mismo. Al terminar
lee la cadena completa, como lo haría el núcleo, y comprueba que lo añadido quedó y que cada
carpeta donde va ya existía o también se añade.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: Apache-2.0
"""

import lzma
import os
import stat
import sys
import zlib
from compression import zstd

FIN = "TRAILER!!!"


def ficha(nombre, numero, modo=0, enlaces=1, contenido=b""):
    """Un archivo en formato cpio «newc», el que entiende el núcleo."""
    letras = nombre.encode() + b"\0"
    campos = (numero, modo, 0, 0, enlaces, 0, len(contenido), 0, 0, 0, 0, len(letras), 0)
    cabeza = b"070701" + b"".join(b"%08X" % c for c in campos) + letras
    cabeza += bytes(-len(cabeza) % 4)
    return cabeza + contenido + bytes(-len(contenido) % 4)


def empacar(rutas, raiz):
    """El cpio con esas rutas; las carpetas entran completas."""
    todas = set()
    for ruta in rutas:
        ruta = ruta.strip("/")
        todas.add(ruta)
        completa = os.path.join(raiz, ruta)
        if os.path.isdir(completa) and not os.path.islink(completa):
            for carpeta, hijas, archivos in os.walk(completa):
                todas.update(os.path.relpath(os.path.join(carpeta, n), raiz) for n in (*hijas, *archivos))
    partes = []
    for numero, ruta in enumerate(sorted(todas), 1):
        completa = os.path.join(raiz, ruta)
        s = os.lstat(completa)
        if stat.S_ISDIR(s.st_mode):
            partes.append(ficha(ruta, numero, s.st_mode, 2))
        elif stat.S_ISLNK(s.st_mode):
            partes.append(ficha(ruta, numero, stat.S_IFLNK | 0o777, 1, os.readlink(completa).encode()))
        elif stat.S_ISREG(s.st_mode):
            with open(completa, "rb") as archivo:
                partes.append(ficha(ruta, numero, s.st_mode, 1, archivo.read()))
        else:
            sys.exit(f"No sé cómo injertar /{ruta}")
    return b"".join(partes) + ficha(FIN, 0)


def abrir(datos):
    """Los cpio de un initramfs, uno por uno, sin comprimir."""
    datos = memoryview(datos)
    aqui = 0
    while aqui < len(datos):
        if datos[aqui] == 0:
            aqui += 1
        elif bytes(datos[aqui:aqui + 6]) == b"070701":
            if aqui % 4:
                raise ValueError(f"un cpio empieza en {aqui}, que no es múltiplo de 4")
            largo = medir(datos[aqui:])
            yield datos[aqui:aqui + largo]
            aqui += largo
        elif bytes(datos[aqui:aqui + 4]) == b"\x28\xb5\x2f\xfd":
            marco = zstd.ZstdDecompressor()
            suelto = marco.decompress(datos[aqui:])
            if not marco.eof:
                raise ValueError("el cpio comprimido está cortado")
            aqui = len(datos) - len(marco.unused_data)
            yield memoryview(suelto)
        elif bytes(datos[aqui:aqui + 6]) == b"\xfd7zXZ\0":
            # El del instalador de Fedora.
            marco = lzma.LZMADecompressor(lzma.FORMAT_XZ)
            suelto = marco.decompress(datos[aqui:])
            if not marco.eof:
                raise ValueError("el cpio comprimido está cortado")
            aqui = len(datos) - len(marco.unused_data)
            yield memoryview(suelto)
        elif bytes(datos[aqui:aqui + 2]) == b"\x1f\x8b":
            # El de Fedora Kinoite termina con uno así, chiquito: /dev/random y /dev/urandom, que añade rpm-ostree.
            marco = zlib.decompressobj(31)
            suelto = marco.decompress(datos[aqui:])
            if not marco.eof:
                raise ValueError("el cpio comprimido está cortado")
            aqui = len(datos) - len(marco.unused_data)
            yield memoryview(suelto)
        else:
            raise ValueError(f"no reconozco lo que hay en {aqui}: {bytes(datos[aqui:aqui + 8])}")


def fichas(cpio):
    aqui = 0
    while True:
        if bytes(cpio[aqui:aqui + 6]) != b"070701":
            raise ValueError(f"cpio roto en {aqui}")
        campos = [int(bytes(cpio[aqui + 6 + i * 8:aqui + 14 + i * 8]), 16) for i in range(13)]
        modo, peso, letras = campos[1], campos[6], campos[11]
        nombre = bytes(cpio[aqui + 110:aqui + 110 + letras - 1]).decode()
        dentro = aqui + 110 + letras
        dentro += -dentro % 4
        aqui = dentro + peso
        aqui += -aqui % 4
        yield nombre, modo, cpio[dentro:dentro + peso], aqui
        if nombre == FIN:
            return


def medir(cpio):
    for *_, fin in fichas(cpio):
        largo = fin
    return largo


def quedo(datos):
    """{ruta: (modo, contenido)}, como lo dejaría el núcleo al abrirlos en orden."""
    sistema = {}
    for cpio in abrir(datos):
        for nombre, modo, contenido, _ in fichas(cpio):
            if nombre != FIN:
                sistema[nombre.removeprefix("./").strip("/")] = (modo, contenido)
    return sistema


def main():
    raiz = os.environ.get("ROOT") or "/"
    initramfs, *rutas = sys.argv[1:]
    nuevo = empacar(rutas, raiz)
    with open(initramfs, "rb") as archivo:
        antes = archivo.read()
    relleno = bytes(-len(antes) % 512)
    esperado = {n: (m, bytes(c)) for n, m, c, _ in fichas(memoryview(nuevo)) if n != FIN}
    sistema = quedo(antes + relleno + nuevo)
    for ruta, (modo, contenido) in esperado.items():
        if sistema.get(ruta, (None, b""))[0] != modo or bytes(sistema[ruta][1]) != contenido:
            sys.exit(f"El injerto no quedó bien: /{ruta}")
        carpeta = os.path.dirname(ruta)
        if not stat.S_ISDIR(sistema.get(carpeta, (0,))[0]):
            sys.exit(f"En el initramfs no existe la carpeta /{carpeta}")
    with open(initramfs, "ab") as archivo:
        archivo.write(relleno + nuevo)
    print(f"{initramfs}: {len(antes) / 1e6:.1f} MB + {len(nuevo) / 1e6:.1f} MB ({len(esperado)} archivos)")


if __name__ == "__main__":
    main()
