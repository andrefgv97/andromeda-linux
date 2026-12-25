#!/usr/bin/python3
"""Parte lo que Andromeda añade a la base en siete pedazos, para que actualizar baje poco.

    partir.py BASE DESTINO          reparte lo que cambió (en la imagen recién construida)
    partir.py --revisar CONSTRUIDA  comprueba que la imagen armada con los pedazos quedó igual

Una imagen baja por capas, y una capa se vuelve a bajar entera si cambia un solo byte. Antes
todo lo nuestro iba en una: corregir una frase eran 278 MB. Aquí se compara el sistema con la
base (montada en BASE) y lo que cambió se reparte en DESTINO, con los mismos permisos y dueños:

    arranque    el initramfs, con la pantalla de arranque; cambia con cada núcleo
    programas   los paquetes que instala Andromeda; cambian cuando sale una versión nueva
    registro    la base de datos de paquetes; cambia con cada base nueva
    arte        imágenes y letras propias; cambian poco
    sonidos     los avisos, el ambiente y la música de cada tema; cambian menos todavía
    listas      los nombres que se traga Agujero Negro; cambian una vez por semana
    andromeda   los programas propios, los ajustes y los índices del sistema; unos megas
    quitar      la lista de lo que Andromeda borra de la base (rutas separadas por \\0)

Para que un pedazo que no cambió salga idéntico, todas las fechas quedan en 1970. En el equipo
no se nota: ostree ya guarda así todo lo de /usr. De paso, los precompilados de Python apuntan
esa misma fecha; si no, Python los daría por vencidos y los haría de nuevo en cada arranque.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: Apache-2.0
"""

import filecmp
import os
import re
import stat
import struct
import subprocess
import sys

# Lo que no es del sistema, o no se guarda en la imagen. Lo de /var lo dejan dnf y flatpak al
# correr durante la construcción, y es de cada equipo: ahí lo crean ellos mismos.
APARTE = {"proc", "sys", "dev", "run", "tmp", "sysroot", "ostree", ".dockerenv", "var/lib/dnf", "var/lib/flatpak"}
# El historial de dnf apunta a qué hora se instaló cada cosa: con él, la capa del registro (40 MB)
# salía distinta en cada compilación. Se queda el de la base.
APARTE |= {f"usr/lib/sysimage/libdnf5/transaction_history.sqlite{fin}" for fin in ("", "-wal", "-shm")}
ARRANQUE = re.compile(r"^usr/lib/modules/[^/]+/initramfs\.img$")
REGISTRO = re.compile(r"^usr/(share/rpm|lib/sysimage)(/|$)")
LISTAS = re.compile(r"^usr/share/andromeda/agujero(/|$)")
ARTE = re.compile(r"\.(png|jpe?g|jxl|webp|svgz?|gif|ico|ttf|otf|woff2?|glb|ansi)$", re.I)
SONIDOS = re.compile(r"\.(oga|ogg|flac|wav)$", re.I)
PARTES = ("arranque", "programas", "registro", "arte", "sonidos", "listas", "andromeda")


def datos(ruta):
    """Lo que hace distinto a un archivo, sin leerlo y sin su fecha."""
    s = os.lstat(ruta)
    if stat.S_ISREG(s.st_mode):
        try:
            capacidades = os.getxattr(ruta, "security.capability", follow_symlinks=False)
        except OSError:
            capacidades = b""
        return s, (s.st_mode, s.st_uid, s.st_gid, s.st_size, capacidades)
    if stat.S_ISLNK(s.st_mode):
        return s, (s.st_mode, s.st_uid, s.st_gid, os.readlink(ruta))
    return s, (s.st_mode, s.st_uid, s.st_gid)


def distintos(uno, otro):
    a, de_a = datos(uno)
    b, de_b = datos(otro)
    if de_a != de_b:
        return True
    # Misma ficha y otra fecha: puede ser el mismo archivo vuelto a escribir (los índices del
    # sistema se rehacen enteros). Solo entonces se leen los dos.
    return stat.S_ISREG(a.st_mode) and a.st_mtime_ns != b.st_mtime_ns and not filecmp.cmp(uno, otro, shallow=False)


def recorrer(raiz, base):
    """Lo que cambió ({ruta: es carpeta}) y lo que hay que quitar, con rutas sin / al inicio."""
    cambios, quitados = {}, []
    pendientes = [("", True)]
    while pendientes:
        carpeta, en_base = pendientes.pop()
        aqui = {e.name: e for e in os.scandir(os.path.join(raiz, carpeta))}
        antes = {e.name: e for e in os.scandir(os.path.join(base, carpeta))} if en_base else {}
        for nombre, entrada in aqui.items():
            ruta = f"{carpeta}/{nombre}" if carpeta else nombre
            if ruta in APARTE:
                continue
            es_carpeta = entrada.is_dir(follow_symlinks=False)
            existia = nombre in antes
            # Una carpeta que ahora es un enlace (o al revés) primero se quita.
            if existia and es_carpeta != antes[nombre].is_dir(follow_symlinks=False):
                quitados.append(ruta)
                existia = False
            if not existia or distintos(os.path.join(raiz, ruta), os.path.join(base, ruta)):
                cambios[ruta] = es_carpeta
            if es_carpeta:
                pendientes.append((ruta, existia))
        idos = (f"{carpeta}/{nombre}" if carpeta else nombre for nombre in antes if nombre not in aqui)
        quitados += [ruta for ruta in idos if ruta not in APARTE]
    return cambios, sorted(quitados)


def montados():
    """Lo que el constructor monta mientras trabaja (/etc/resolv.conf, las cachés…): no es de la imagen."""
    with open("/proc/self/mountinfo", encoding="utf-8") as archivo:
        return {linea.split()[4].encode().decode("unicode_escape") for linea in archivo}


def paquetes(*donde):
    salida = subprocess.run(["rpm", *donde, "-qa", "--qf", "%{NEVRA}\\n"], check=True, capture_output=True, text=True).stdout
    return set(salida.split("\n")) - {""}


def archivos_de(nuevos):
    """Los archivos de los paquetes que la base no traía, o traía en otra versión."""
    if not nuevos:
        return set()
    salida = subprocess.run(["rpm", "-ql", *sorted(nuevos)], check=True, capture_output=True, text=True).stdout
    dueno = set()
    for linea in salida.split("\n"):
        if linea.startswith("/"):
            # /bin, /lib64… son enlaces a /usr: la ruta de verdad es la de la carpeta resuelta.
            dueno.add(os.path.join(os.path.realpath(os.path.dirname(linea)), os.path.basename(linea)).lstrip("/"))
    return dueno


def parte(ruta, de_paquetes):
    if ARRANQUE.search(ruta):
        return "arranque"
    if REGISTRO.search(ruta):
        return "registro"
    if LISTAS.search(ruta):
        return "listas"
    if ruta in de_paquetes:
        return "programas"
    if SONIDOS.search(ruta):
        return "sonidos"
    return "arte" if ARTE.search(ruta) else "andromeda"


def calcar(origen, destino):
    """La misma carpeta, con sus permisos y dueño, en el pedazo."""
    s = os.lstat(origen)
    os.mkdir(destino)
    os.chown(destino, s.st_uid, s.st_gid)
    os.chmod(destino, stat.S_IMODE(s.st_mode))


def repartir(raiz, destino, cambios, de_paquetes):
    hechas, peso, cuantos, gemelos = set(), dict.fromkeys(PARTES, 0), dict.fromkeys(PARTES, 0), {}

    def carpetas(donde, ruta):
        partes = ruta.split("/")
        for i in range(1, len(partes) + 1):
            sub = "/".join(partes[:i])
            if (donde, sub) not in hechas:
                calcar(os.path.join(raiz, sub), os.path.join(destino, donde, sub))
                hechas.add((donde, sub))

    for ruta in sorted(cambios):
        origen = os.path.join(raiz, ruta)
        donde = parte(ruta, de_paquetes)
        if cambios[ruta]:
            # Una carpeta de la base que solo cambió de permisos también cuenta.
            carpetas(donde, ruta)
            continue
        s = os.lstat(origen)
        # Dos nombres del mismo archivo van juntos: así se comprimen como uno.
        if s.st_nlink > 1:
            donde = gemelos.setdefault((s.st_dev, s.st_ino), donde)
        if "/" in ruta:
            carpetas(donde, os.path.dirname(ruta))
        os.link(origen, os.path.join(destino, donde, ruta), follow_symlinks=False)
        peso[donde] += s.st_size
        cuantos[donde] += 1
    return peso, cuantos


def fechar_precompilado(ruta):
    """Un .pyc lleva apuntada la fecha de su fuente (PEP 552): si es una fecha, pasa a 1970."""
    with open(ruta, "r+b") as archivo:
        cabeza = archivo.read(16)
        if len(cabeza) == 16 and struct.unpack("<I", cabeza[4:8]) == (0,) and cabeza[8:12] != bytes(4):
            archivo.seek(8)
            archivo.write(bytes(4))


def fechar(destino):
    """Todo a 1970, de adentro hacia afuera: tocar un archivo cambia la fecha de su carpeta."""
    for carpeta, _, _ in os.walk(destino, topdown=False):
        for entrada in os.scandir(carpeta):
            if entrada.name.endswith(".pyc") and entrada.is_file(follow_symlinks=False):
                fechar_precompilado(entrada.path)
            os.utime(entrada.path, ns=(0, 0), follow_symlinks=False)
    os.utime(destino, ns=(0, 0))


def partir(raiz, base, destino):
    cambios, quitados = recorrer(raiz, base)
    registro = os.path.join(base, os.path.relpath(os.path.realpath(os.path.join(raiz, "usr/lib/sysimage/rpm")), raiz))
    nuevos = paquetes() - paquetes("--dbpath", registro)
    de_paquetes = archivos_de(nuevos)
    os.mkdir(destino)
    for nombre in PARTES:
        calcar(raiz, os.path.join(destino, nombre))
    peso, cuantos = repartir(raiz, destino, cambios, de_paquetes)
    with open(os.path.join(destino, "quitar"), "wb") as archivo:
        archivo.write(b"".join(os.fsencode(q) + b"\0" for q in quitados))
    fechar(destino)
    print(f"{len(nuevos)} paquetes que la base no trae. Se quitan {len(quitados)}: {' '.join(quitados)[:600]}")
    for nombre in PARTES:
        print(f"{nombre:10} {cuantos[nombre]:6} archivos {peso[nombre] / 1e6:8.1f} MB")


def revisar(raiz, construida):
    """Los pedazos, juntos otra vez, son el mismo sistema: mismos archivos, permisos y contenido."""
    cambios, quitados = recorrer(raiz, construida)
    fallas = [f"Distinto: /{ruta}" for ruta in sorted(cambios)] + [f"Falta: /{ruta}" for ruta in quitados]
    # Lo que pasó por los pedazos se lee completo; lo demás es la base, tal cual.
    leidos = 0
    for nombre in PARTES:
        pedazo = os.path.join(construida, "partes", nombre)
        for carpeta, _, archivos in os.walk(pedazo):
            for archivo in archivos:
                origen = os.path.join(carpeta, archivo)
                ruta = os.path.relpath(origen, pedazo)
                if os.path.islink(origen) or ruta in cambios or ruta in quitados:
                    continue
                leidos += 1
                if not filecmp.cmp(origen, os.path.join(raiz, ruta), shallow=False):
                    fallas.append(f"Otro contenido: /{ruta}")
    if fallas:
        print(*fallas[:200], sep="\n", file=sys.stderr)
        sys.exit(f"La imagen armada con los pedazos no es igual a la que se construyó: {len(fallas)} diferencias.")
    print(f"La imagen armada con los pedazos es igual a la que se construyó ({leidos} archivos leídos).")


def main():
    raiz = "/"
    sueltas = [os.path.realpath(p) for p in sys.argv[1:] if not p.startswith("--")]
    APARTE.update(os.path.relpath(p, raiz) for p in (*sueltas, *montados()) if p != raiz)
    if sys.argv[1:2] == ["--revisar"]:
        # Los pedazos se quedaron en la imagen construida; en esta no van.
        APARTE.add("partes")
        revisar(raiz, *sueltas)
    else:
        partir(raiz, *sueltas)


if __name__ == "__main__":
    main()
