"""Leer un instalador sin instalarlo: .rpm, .deb, .flatpak y programas de Windows.

Puro Python que solo mira octetos: nada de lo que venga adentro se ejecuta ni se desempaca
aquí. Lo usan la Cuarentena por fuera (para decir qué es) y por dentro de la máquina
desechable (para saber qué guiones trae y qué archivos pone).

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import configparser
import io
import lzma
import re
import struct
import tarfile
import zlib

RPM, DEB, OLE = b"\xed\xab\xee\xdb", b"!<arch>\ndebian-binary", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
TOPE_GUION, TOPE_CONTROL = 60000, 32 << 20
PROCESADORES = {"x86_64": "x86_64", "amd64": "x86_64", "i386": "x86", "i486": "x86", "i586": "x86", "i686": "x86", "aarch64": "aarch64", "arm64": "aarch64",
                "armv7hl": "arm", "armhf": "arm", "armel": "arm", "noarch": "", "all": "", "any": ""}
MAQUINAS_PE = {0x14C: "x86", 0x8664: "x86_64", 0xAA64: "aarch64", 0xA641: "aarch64", 0x1C0: "arm", 0x1C4: "arm"}


class Ilegible(ValueError):
    """No es lo que dice ser, o viene cortado."""


def procesador_de(nombre):
    """El procesador con el nombre que usa la casa; vacío si sirve para cualquiera."""
    return PROCESADORES.get(nombre, nombre)


# ── RPM ──────────────────────────────────────────────────────────────────────
NOMBRE, VERSION, REVISION, RESUMEN, TAMANO, VENDEDOR, EMPACA, SISTEMA, ARQUITECTURA = 1000, 1001, 1002, 1004, 1009, 1011, 1015, 1021, 1022
MODOS, CARPETAS_N, NOMBRES, CARPETAS, FUENTE, TAMANO_LARGO = 1030, 1116, 1117, 1118, 1106, 5009
# Cuándo corre cada guion: (etiqueta del texto, etiqueta de con qué se corre, nombre)
GUIONES_RPM = ((1151, 1153, "antes-de-todo"), (1023, 1085, "antes"), (1024, 1086, "despues"), (1152, 1154, "al-final"), (1025, 1087, "antes-de-quitar"), (1026, 1088, "al-quitar"))


def _cabecera_rpm(datos, lugar):
    """El índice de una cabecera de RPM: ({etiqueta: (tipo, desde, cuántos)}, donde acaba)."""
    if datos[lugar:lugar + 4] != b"\x8e\xad\xe8\x01":
        raise Ilegible("cabecera")
    cuantos, largo = struct.unpack_from(">II", datos, lugar + 8)
    almacen = lugar + 16 + 16 * cuantos
    if cuantos > 0xFFFF or almacen + largo > len(datos):
        raise Ilegible("cortado")
    indice = {}
    for n in range(cuantos):
        etiqueta, tipo, desde, veces = struct.unpack_from(">iiiI", datos, lugar + 16 + 16 * n)
        if 0 <= desde < largo:
            indice[etiqueta] = (tipo, almacen + desde, veces)
    return indice, almacen + largo


def _textos_rpm(datos, indice, etiqueta, tope=300000):
    """Los textos de una etiqueta (uno, varios o traducidos)."""
    tipo, lugar, cuantos = indice.get(etiqueta, (0, 0, 0))
    if tipo not in (6, 8, 9):
        return []
    salida = []
    for _ in range(1 if tipo == 6 else min(cuantos, tope)):
        fin = datos.find(b"\0", lugar)
        if fin < 0:
            break
        salida.append(datos[lugar:fin].decode("utf-8", "replace"))
        lugar = fin + 1
    return salida


def _numeros_rpm(datos, indice, etiqueta, tope=300000):
    tipo, lugar, cuantos = indice.get(etiqueta, (0, 0, 0))
    letra = {2: "B", 3: "H", 4: "I", 5: "Q"}.get(tipo)
    cuantos = min(cuantos, tope)
    if not letra or lugar + struct.calcsize(letra) * cuantos > len(datos):
        return []
    return list(struct.unpack_from(f">{cuantos}{letra}", datos, lugar))


def leer_rpm(datos, completo=False):
    """La ficha de un .rpm a partir de sus primeros megas. Con «completo», también sus guiones y archivos."""
    if datos[:4] != RPM or len(datos) < 112:
        raise Ilegible("rpm")
    _, fin = _cabecera_rpm(datos, 96)
    indice, _ = _cabecera_rpm(datos, fin + (-fin % 8))

    def uno(etiqueta):
        return (_textos_rpm(datos, indice, etiqueta, 1) or [""])[0]
    if not uno(NOMBRE):
        raise Ilegible("sin nombre")
    ocupa = _numeros_rpm(datos, indice, TAMANO_LARGO) or _numeros_rpm(datos, indice, TAMANO)
    ficha = {"tipo": "rpm", "nombre": uno(NOMBRE), "version": "-".join(x for x in (uno(VERSION), uno(REVISION)) if x), "procesador": procesador_de(uno(ARQUITECTURA)),
             "resumen": uno(RESUMEN), "de": uno(VENDEDOR) or uno(EMPACA), "ocupa": ocupa[0] if ocupa else 0, "fuente": FUENTE in indice or datos[6:8] == b"\0\1"}
    if completo:
        ficha["guiones"] = []
        for texto, programa, cuando in GUIONES_RPM:
            cuerpo, con = uno(texto), (_textos_rpm(datos, indice, programa) or [""])[0]
            if cuerpo.strip() or con and con != "/bin/sh":
                ficha["guiones"].append({"cuando": cuando, "con": con or "/bin/sh", "texto": cuerpo[:TOPE_GUION]})
        carpetas, cuales = _textos_rpm(datos, indice, CARPETAS), _numeros_rpm(datos, indice, CARPETAS_N)
        nombres, modos = _textos_rpm(datos, indice, NOMBRES), _numeros_rpm(datos, indice, MODOS)
        ficha["archivos"] = [(carpetas[c] + n, m) for n, c, m in zip(nombres, cuales, modos + [0] * (len(nombres) - len(modos))) if c < len(carpetas)]
    return ficha


# ── DEB ──────────────────────────────────────────────────────────────────────
def _miembros_ar(datos, tope=20):
    """(nombre, desde, largo) de cada pieza de un archivo «ar», que es lo que es un .deb."""
    lugar = 8
    while lugar + 60 <= len(datos) and tope:
        cabeza = datos[lugar:lugar + 60]
        if cabeza[58:] != b"`\n":
            raise Ilegible("ar")
        largo = int(cabeza[48:58].decode("ascii", "replace").strip() or 0)
        yield cabeza[:16].decode("ascii", "replace").strip().rstrip("/"), lugar + 60, largo
        lugar += 60 + largo + largo % 2
        tope -= 1


def descomprimir(datos, nombre, tope=TOPE_CONTROL):
    """Lo de adentro de un .gz, .xz, .zst o sin comprimir, sin pasar de «tope» octetos."""
    try:
        if nombre.endswith(".gz"):
            return zlib.decompressobj(31).decompress(datos, tope)
        if nombre.endswith((".xz", ".lzma")):
            return lzma.LZMADecompressor().decompress(datos, tope)
        if nombre.endswith(".zst"):
            from compression import zstd
            return zstd.ZstdDecompressor().decompress(datos, tope)
    except (zlib.error, lzma.LZMAError, EOFError) as e:
        raise Ilegible(str(e)) from None
    except Exception as e:                        # noqa: BLE001 — zstd tiene su propio error, y no siempre está
        raise Ilegible(str(e)) from None
    return datos[:tope]


def leer_deb(datos):
    """La ficha de un .deb, con sus guiones. Descomprime su hoja de datos: solo dentro de la máquina."""
    if not datos.startswith(DEB):
        raise Ilegible("deb")
    for nombre, desde, largo in _miembros_ar(datos):
        if nombre.startswith("control.tar"):
            if desde + largo > len(datos):
                raise Ilegible("cortado")
            crudo = descomprimir(datos[desde:desde + largo], nombre)
            break
    else:
        raise Ilegible("sin control")
    piezas = {}
    try:
        with tarfile.open(fileobj=io.BytesIO(crudo)) as tar:
            for m in tar:
                corto = m.name.removeprefix("./")
                if m.isreg() and corto in ("control", "preinst", "postinst", "prerm", "postrm", "config", "triggers", "conffiles") and m.size < 4 << 20:
                    piezas[corto] = tar.extractfile(m).read().decode("utf-8", "replace")
    except (tarfile.TarError, EOFError, OSError) as e:
        if "control" not in piezas:
            raise Ilegible(str(e)) from None
    campos, clave = {}, ""
    for linea in piezas.get("control", "").splitlines():
        if linea[:1] in " \t" and clave:
            campos[clave] += "\n" + linea.strip()
        elif ":" in linea:
            clave, _, valor = linea.partition(":")
            clave = clave.strip().lower()
            campos[clave] = valor.strip()
    if not campos.get("package"):
        raise Ilegible("sin nombre")
    guiones = []
    for archivo, cuando in (("config", "antes-de-todo"), ("preinst", "antes"), ("postinst", "despues"), ("prerm", "antes-de-quitar"), ("postrm", "al-quitar")):
        if piezas.get(archivo, "").strip():
            con = re.match(r"#!\s*(\S+(?:[ \t]+\S+)?)", piezas[archivo])
            guiones.append({"cuando": cuando, "con": con[1] if con else "/bin/sh", "texto": piezas[archivo][:TOPE_GUION]})
    ocupa = campos.get("installed-size", "")
    return {"tipo": "deb", "nombre": campos["package"], "version": campos.get("version", ""), "procesador": procesador_de(campos.get("architecture", "")),
            "resumen": campos.get("description", "").split("\n")[0], "de": campos.get("maintainer", ""), "ocupa": int(ocupa) * 1024 if ocupa.isdigit() else 0,
            "necesita": campos.get("depends", "")[:2000], "guiones": guiones}


# ── Flatpak ──────────────────────────────────────────────────────────────────
def _ini(texto):
    ini = configparser.RawConfigParser(strict=False, delimiters=("=",), comment_prefixes=("#",), interpolation=None)
    ini.optionxform = str
    try:
        ini.read_string(texto)
    except configparser.Error as e:
        raise Ilegible(str(e)) from None
    return ini


def _lista(valor):
    return [x.strip() for x in valor.split(";") if x.strip()]


def leer_flatpak(datos):
    """La ficha de un .flatpak de un solo archivo: su nombre, lo que necesita y los permisos que pide."""
    m = re.search(rb"metadata\0+(?:[^\0\[]{0,8}\0*)?(\[(?:Application|Runtime)\]\n[^\0]{0,65536})\0", datos) or re.search(rb"(\[(?:Application|Runtime)\]\n[^\0]{0,65536})\0", datos)
    if datos[:7] != b"flatpak" or not m:
        raise Ilegible("flatpak")
    ini = _ini(m[1].decode("utf-8", "replace"))
    seccion = "Application" if ini.has_section("Application") else "Runtime"
    referencia = re.search(rb"(app|runtime)/([\w.-]{3,255})/([\w-]{1,30})/([\w.+-]{1,100})\0", datos)
    permisos = {clave: _lista(ini.get("Context", clave, fallback="")) for clave in ("shared", "sockets", "devices", "features", "filesystems", "persistent")}
    for clave, grupo in (("bus", "Session Bus Policy"), ("bus_del_sistema", "System Bus Policy")):
        permisos[clave] = [f"{n}={v}" for n, v in ini.items(grupo)][:200] if ini.has_section(grupo) else []
    return {"tipo": "flatpak", "nombre": ini.get(seccion, "name", fallback=""), "version": referencia[4].decode() if referencia else "",
            "procesador": procesador_de(referencia[3].decode()) if referencia else "", "motor": ini.get(seccion, "runtime", fallback=""), "orden": ini.get(seccion, "command", fallback=""),
            "es_programa": seccion == "Application", "permisos": permisos, "resumen": "", "de": ""}


def leer_flatpakref(texto):
    """De dónde bajaría su programa un .flatpakref (adentro no trae ninguno)."""
    ini = _ini(texto)
    if not ini.has_section("Flatpak Ref"):
        raise Ilegible("flatpakref")
    return {"nombre": ini.get("Flatpak Ref", "Name", fallback=""), "de": ini.get("Flatpak Ref", "Url", fallback="")}


# ── Windows ──────────────────────────────────────────────────────────────────
def _dato_pe(datos, clave):
    """Un renglón de la ficha de versión («ProductName», «CompanyName»…), que va en UTF-16."""
    ficha = datos.find("VS_VERSION_INFO".encode("utf-16le"))
    aguja = clave.encode("utf-16le") + b"\0\0"
    lugar = datos.find(aguja, ficha, ficha + 16384) if ficha >= 0 else -1
    if lugar < 0:
        return ""
    lugar += len(aguja)
    while datos[lugar:lugar + 2] == b"\0\0" and lugar < len(datos):
        lugar += 2
    letras = datos[lugar:lugar + 400].decode("utf-16le", "ignore")
    return re.split(r"[\0-\x1f]", letras)[0].strip()[:160]


def leer_pe(datos):
    """La ficha de un programa de Windows: para qué procesador, qué es y quién dice haberlo hecho."""
    if datos[:2] != b"MZ" or len(datos) < 64:
        raise Ilegible("exe")
    lugar = struct.unpack_from("<I", datos, 60)[0]
    if datos[lugar:lugar + 4] != b"PE\0\0" or lugar + 96 > len(datos):
        return {"tipo": "dos", "nombre": "", "version": "", "procesador": "x86", "resumen": "", "de": ""}
    maquina, senas = struct.unpack_from("<H", datos, lugar + 4)[0], struct.unpack_from("<H", datos, lugar + 22)[0]
    clase = struct.unpack_from("<H", datos, lugar + 24 + 68)[0]
    # Un programa de .NET apunta a su cabecera desde el renglón 14 de la tabla de directorios.
    ancho = 112 if struct.unpack_from("<H", datos, lugar + 24)[0] == 0x20B else 96
    red = struct.unpack_from("<I", datos, lugar + 24 + ancho + 14 * 8)[0] if lugar + 24 + ancho + 120 <= len(datos) else 0
    hecho_con = next((nombre for sena, nombre in ((b"Inno Setup", "inno"), (b"Nullsoft.NSIS", "nsis"), (b"NullsoftInst", "nsis"), (b"InstallShield", "installshield"),
                                                  (b"WixBundle", "wix"), (b".wixburn", "wix")) if sena in datos), "")
    return {"tipo": "windows", "nombre": _dato_pe(datos, "ProductName") or _dato_pe(datos, "FileDescription"), "version": _dato_pe(datos, "ProductVersion") or _dato_pe(datos, "FileVersion"),
            "procesador": MAQUINAS_PE.get(maquina, "?"), "resumen": _dato_pe(datos, "FileDescription"), "de": _dato_pe(datos, "CompanyName"),
            "es_programa": not senas & 0x2000 and clase in (2, 3), "consola": clase == 3, "net": bool(red), "instalador": hecho_con}


def es_msi(datos):
    """Un .msi es un archivo compuesto (OLE), igual que un .doc viejo: lo delata cómo se llaman sus tablas."""
    return datos[:8] == OLE and (b"Installation Database" in datos or b"W\0i\0n\0d\0o\0w\0s\0 \0I\0n\0s\0t\0a\0l\0l" in datos or b"MsiPackage" in datos)
