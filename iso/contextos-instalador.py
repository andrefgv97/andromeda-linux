#!/usr/bin/env python3
"""Aplicar los contextos del propio instalador a los archivos aún etiquetados por Mock.

El flujo se lee con sqfs2tar y se escribe con tar2sqfs, sin montar la imagen.
La huella incluye las etiquetas esperadas, el contenido y los demás atributos.
"""
import argparse
import ctypes as c
import errno
import hashlib
import os
import stat
import sys
import tarfile

ETIQUETA = "SCHILY.xattr.security.selinux"
MOCK = "system_u:object_r:mock_var_lib_t:s0"
INIT = "system_u:object_r:init_exec_t:s0"
SYSTEMD = "/usr/lib/systemd/systemd"
TIPOS = {tarfile.DIRTYPE: stat.S_IFDIR, tarfile.REGTYPE: stat.S_IFREG,
         tarfile.SYMTYPE: stat.S_IFLNK, tarfile.CHRTYPE: stat.S_IFCHR,
         tarfile.BLKTYPE: stat.S_IFBLK, tarfile.FIFOTYPE: stat.S_IFIFO}


class Opcion(c.Structure):
    _fields_ = [("tipo", c.c_int), ("valor", c.c_char_p)]


class Contextos:
    """Consultar file_contexts aunque el contenedor de trabajo no tenga SELinux activo."""

    def __init__(self, ruta):
        self.lib = lib = c.CDLL("libselinux.so.1", use_errno=True)
        lib.selabel_open.restype = c.c_void_p
        lib.selabel_lookup_raw.argtypes = [c.c_void_p, c.POINTER(c.c_char_p), c.c_char_p, c.c_int]
        lib.freecon.argtypes = [c.c_char_p]
        lib.selabel_close.argtypes = [c.c_void_p]
        # SELABEL_CTX_FILE y SELABEL_OPT_PATH de <selinux/label.h>
        self.tabla = lib.selabel_open(0, c.byref(Opcion(3, os.fsencode(ruta))), 1)
        if not self.tabla:
            raise OSError(c.get_errno(), "No se pudo abrir la política de archivos", ruta)

    def buscar(self, ruta, modo):
        valor = c.c_char_p()
        if self.lib.selabel_lookup_raw(self.tabla, c.byref(valor), os.fsencode(ruta), modo):
            if c.get_errno() == errno.ENOENT:
                return None
            raise OSError(c.get_errno(), "No se pudo consultar la etiqueta", ruta)
        try:
            return valor.value.decode("ascii")
        finally:
            self.lib.freecon(valor)

    def cerrar(self):
        self.lib.selabel_close(self.tabla)


def ruta_de(ficha):
    ruta = ficha.name.removeprefix("./")
    if ruta in ("", ".") and ficha.isdir():
        return "/"
    if ruta.startswith("/") or ".." in ruta.split("/"):
        raise ValueError(f"Ruta inesperada en el instalador: {ruta!r}")
    return "/" + ruta


def contexto(ficha):
    return ficha.pax_headers.get(ETIQUETA, "").rstrip("\0")


def corregir(ficha, tabla):
    # Una liga dura hereda el atributo de su inodo.
    if ficha.islnk() or contexto(ficha) != MOCK:
        return False
    nuevo = tabla.buscar(ruta_de(ficha), TIPOS[ficha.type] | ficha.mode)
    if nuevo is None or nuevo == MOCK:
        return False
    ficha.pax_headers[ETIQUETA] = nuevo + "\0"
    return True


class Lectura:
    def __init__(self, archivo, huella):
        self.archivo = archivo
        self.huella = huella

    def read(self, cantidad):
        datos = self.archivo.read(cantidad)
        self.huella.update(datos)
        return datos


def procesar(origen, destino, tabla):
    huella = hashlib.sha256()
    cambios = entradas = n_init = 0
    for ficha in origen:
        entradas += 1
        ruta = ruta_de(ficha)
        if tabla:
            cambios += int(corregir(ficha, tabla))
        if ruta == SYSTEMD:
            if not ficha.isfile() or contexto(ficha) != INIT:
                raise ValueError("systemd no tiene el contexto esperado de Fedora")
            n_init += 1
        atributos = sorted((k, v) for k, v in ficha.pax_headers.items() if ".xattr." in k)
        datos = (ruta, ficha.type, ficha.mode, ficha.uid, ficha.gid, ficha.size,
                 ficha.mtime, ficha.linkname, ficha.devmajor, ficha.devminor, atributos)
        huella.update(ascii(datos).encode("ascii") + b"\0")
        lectura = Lectura(origen.extractfile(ficha), huella) if ficha.isfile() else None
        if destino:
            destino.addfile(ficha, lectura)
        elif lectura:
            while lectura.read(1024 * 1024):
                pass
    if n_init != 1:
        raise ValueError(f"Se esperaba un único {SYSTEMD}")
    print(f"Instalador: {entradas} entradas, {cambios} etiquetas modificadas", file=sys.stderr)
    return huella.hexdigest()


def principal():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("accion", choices=("examinar", "corregir", "verificar"))
    p.add_argument("--contextos")
    p.add_argument("--huella")
    args = p.parse_args()
    with tarfile.open(fileobj=sys.stdin.buffer, mode="r|", bufsize=1024*1024) as origen:
        if args.accion == "examinar":
            # sqfs2tar -r . -d usr/lib/systemd/systemd presenta el ejecutable como ./.
            unico, = origen
            if not unico.isfile() or contexto(unico) not in (MOCK, INIT):
                raise ValueError("La etiqueta de systemd ha cambiado. Revisar el instalador de Fedora.")
            print("corregir" if contexto(unico) == MOCK else "conservar")
        elif args.accion == "corregir":
            tabla = Contextos(args.contextos)
            try:
                with tarfile.open(fileobj=sys.stdout.buffer, mode="w|", bufsize=1024*1024,
                                  format=tarfile.PAX_FORMAT) as destino:
                    suma = procesar(origen, destino, tabla)
            finally:
                tabla.cerrar()
            with open(args.huella, "x", encoding="ascii") as f:
                print(suma, file=f)
        else:
            with open(args.huella, encoding="ascii") as f:
                esperada = f.read().strip()
            if procesar(origen, None, None) != esperada:
                raise ValueError("Al recomprimir cambiaron archivos, permisos o atributos")
            print(f"Contenido y atributos del instalador verificados ({esperada})")


if __name__ == "__main__":
    principal()
