"""Las hojas de Papel, la cara 5 del Cubo: archivos de texto en Documentos/Hojas.

No hay formato propio ni base de datos: cada hoja es un .txt con su título por nombre, y se abre
con cualquier programa. Se guardan solas, de un solo movimiento, para que un corte de luz no deje
una a medias.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import comun
from .comun import t

LARGO = 80                                # del título
TOPE = 2_000_000                          # de texto; una hoja no es un libro


def carpeta():
    """Documentos/Hojas (o Documents/Sheets en inglés). Si cambias de idioma, sigue la que ya tenías."""
    documentos = comun.carpeta_usuario("DOCUMENTS", "Documentos", "Documents")
    nombres = [t("Hojas", "Sheets"), "Hojas", "Sheets"]
    return next((documentos / n for n in nombres if (documentos / n).is_dir()), documentos / nombres[0])


def limpio(titulo):
    """Un título que sirve de nombre de archivo en cualquier disco."""
    nombre = re.sub(r'[\x00-\x1f/\\:*?"<>|]+', " ", str(titulo))
    return re.sub(r"\s+", " ", nombre).strip(" .")[:LARGO].strip()


def ruta(nombre):
    """El archivo de una hoja, siempre dentro de la carpeta."""
    seguro = limpio(nombre)
    return carpeta() / f"{seguro}.txt" if seguro else None


def libre(titulo, menos=None):
    """El título, o «título 2», «título 3»… si ya hay una hoja que se llama así."""
    base, n = limpio(titulo) or t("Hoja", "Sheet"), 1
    while True:
        nombre = base if n == 1 else f"{base} {n}"
        archivo = carpeta() / f"{nombre}.txt"
        if nombre == menos or not archivo.exists():
            return nombre
        n += 1


def lista():
    """Todas, la más reciente primero, con sus primeros renglones para reconocerlas."""
    hojas = []
    try:
        archivos = [a for a in carpeta().iterdir() if a.suffix == ".txt" and a.is_file() and not a.name.startswith(".")]
    except OSError:
        return []
    for archivo in archivos:
        try:
            with archivo.open(encoding="utf-8", errors="replace") as f:
                texto = f.read(1200)
            hojas.append({"nombre": archivo.stem, "asoma": "\n".join(texto.splitlines()[:14]), "cuando": archivo.stat().st_mtime})
        except OSError:
            continue
    return sorted(hojas, key=lambda h: -h["cuando"])


def leer(nombre):
    archivo = ruta(nombre)
    if archivo is None or not archivo.is_file():
        return {"nombre": "", "texto": "", "cuando": 0}
    with archivo.open(encoding="utf-8", errors="replace") as f:
        return {"nombre": archivo.stem, "texto": f.read(TOPE).removesuffix("\n"), "cuando": archivo.stat().st_mtime}


def guardar(nombre, texto, cuando=0):
    """Guarda la hoja; si no tiene nombre le pone uno. Si otro programa la cambió mientras tanto,
    lo que hay se queda y lo tuyo va a una hoja aparte: no se pierde ninguna de las dos."""
    texto = str(texto)[:TOPE]
    destino = carpeta()
    destino.mkdir(parents=True, exist_ok=True)
    archivo = ruta(nombre)
    if archivo is None:
        archivo = destino / f"{libre(t('Hoja', 'Sheet'))}.txt"
    elif cuando and archivo.is_file() and archivo.stat().st_mtime > float(cuando) + 0.005:
        ahora = leer(archivo.stem)
        if ahora["texto"] == texto.removesuffix("\n"):
            return {"nombre": ahora["nombre"], "cuando": ahora["cuando"]}
        archivo = destino / f"{libre(archivo.stem + t(' (la tuya)', ' (yours)'))}.txt"
    modo = archivo.stat().st_mode & 0o777 if archivo.exists() else 0o644
    con, nuevo = tempfile.mkstemp(dir=destino, prefix=".hoja-", suffix=".tmp")
    try:
        with os.fdopen(con, "w", encoding="utf-8") as f:
            f.write(texto if texto.endswith("\n") or not texto else texto + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.chmod(nuevo, modo)
        os.replace(nuevo, archivo)
    except BaseException:
        Path(nuevo).unlink(missing_ok=True)
        raise
    return {"nombre": archivo.stem, "cuando": archivo.stat().st_mtime}


def renombrar(antes, despues):
    """Cambia el título. Contesta con el que quedó, que puede llevar un número."""
    archivo, nuevo = ruta(antes), limpio(despues)
    if archivo is None or not archivo.is_file() or not nuevo or nuevo == archivo.stem:
        return {"nombre": archivo.stem if archivo else ""}
    destino = carpeta() / f"{libre(nuevo, menos=archivo.stem)}.txt"
    archivo.rename(destino)
    return {"nombre": destino.stem, "cuando": destino.stat().st_mtime}


def tirar(nombre):
    """A la papelera del escritorio, de donde se puede sacar."""
    archivo = ruta(nombre)
    if archivo is None or not archivo.is_file():
        return {"tirada": False}
    hecho = subprocess.run(["gio", "trash", "--", str(archivo)], capture_output=True, text=True)
    return {"tirada": hecho.returncode == 0}


def a_letras(nombre):
    """Copia la hoja a tus letras: así sale en el widget Letra y en el Modo Escenario."""
    from . import letras
    archivo = ruta(nombre)
    if archivo is None or not archivo.is_file():
        return {"copiada": False}
    destino = letras.carpetas()[0]
    destino.mkdir(parents=True, exist_ok=True)
    copia = destino / archivo.name
    if copia.exists() and copia.read_bytes() != archivo.read_bytes():
        # La versión anterior no se pierde: se queda junto, con su fecha.
        shutil.move(copia, copia.with_name(f"{copia.stem} ({comun.fecha(copia.stat().st_mtime, separador='.')}).txt"))
    shutil.copyfile(archivo, copia)
    return {"copiada": True, "carpeta": str(destino)}
