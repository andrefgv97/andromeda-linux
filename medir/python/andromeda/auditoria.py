"""De los registros de auditoría del núcleo a frases: qué ejecutó, qué archivos tocó y a
dónde quiso conectarse cada programa.

Cada acción llega repartida en varios registros con el mismo número (SYSCALL, EXECVE, CWD,
PATH, SOCKADDR) y termina con uno que dice «ya está» (EOE).

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import re
import socket
import struct

SYSCALL, PATH, SOCKADDR, CWD, EXECVE, EOE = 1300, 1302, 1306, 1307, 1309, 1320
INTERESAN = {SYSCALL, PATH, SOCKADDR, CWD, EXECVE, EOE}

# Llamadas que se vigilan, por arquitectura (los números cambian de una a otra).
NOMBRES = {
    "x86_64": {2: "open", 257: "openat", 437: "openat2", 85: "creat", 76: "truncate", 82: "rename", 264: "renameat", 316: "renameat2", 87: "unlink",
               263: "unlinkat", 84: "rmdir", 86: "link", 265: "linkat", 88: "symlink", 266: "symlinkat", 59: "execve", 322: "execveat", 42: "connect"},
    "aarch64": {56: "openat", 437: "openat2", 45: "truncate", 38: "renameat", 276: "renameat2", 35: "unlinkat", 37: "linkat", 36: "symlinkat",
                221: "execve", 281: "execveat", 203: "connect"},
    "i386": {5: "open", 295: "openat", 437: "openat2", 8: "creat", 92: "truncate", 193: "truncate64", 38: "rename", 302: "renameat", 353: "renameat2", 10: "unlink",
             301: "unlinkat", 40: "rmdir", 9: "link", 303: "linkat", 83: "symlink", 304: "symlinkat", 11: "execve", 358: "execveat", 362: "connect", 102: "socketcall"}}
ARQUITECTURAS = {"c000003e": "x86_64", "c00000b7": "aarch64", "40000003": "i386"}
O_DIRECTORY = {"x86_64": 0o200000, "aarch64": 0o40000, "i386": 0o200000}
_CAMPO = re.compile(r"""(\w+)=("[^"]*"|\S+)""")
_CABEZA = re.compile(r"audit\((\d+\.\d+):(\d+)\):\s*(.*)", re.S)


def texto_de(valor):
    """El núcleo escribe en hexadecimal lo que lleva espacios o signos raros."""
    if valor.startswith('"'):
        return valor.strip('"')
    if valor in ("(null)", "(none)"):
        return ""
    if re.fullmatch(r"(?:[0-9A-F]{2})+", valor):
        return bytes.fromhex(valor).decode("utf-8", "replace")
    return valor


def direccion(hexadecimal):
    """Un sockaddr en hexadecimal → ("unix", ruta, 0) o ("inet", dirección, puerto)."""
    try:
        crudo = bytes.fromhex(hexadecimal)
        familia = struct.unpack_from("<H", crudo)[0]
        if familia == socket.AF_UNIX:
            ruta = crudo[2:]
            if ruta[:1] == b"\0":
                return "unix", "@" + ruta[1:].split(b"\0")[0].decode("utf-8", "replace"), 0
            return "unix", ruta.split(b"\0")[0].decode("utf-8", "replace"), 0
        if familia == socket.AF_INET:
            return "inet", socket.inet_ntoa(crudo[4:8]), struct.unpack_from(">H", crudo, 2)[0]
        if familia == socket.AF_INET6:
            dir6 = socket.inet_ntop(socket.AF_INET6, crudo[8:24])
            return "inet", dir6.removeprefix("::ffff:") if dir6.startswith("::ffff:") and "." in dir6 else dir6, struct.unpack_from(">H", crudo, 2)[0]
    except (ValueError, struct.error, OSError):
        pass
    return None


class Lector:
    """Junta los registros de cada acción y la cuenta en un diccionario."""

    def __init__(self):
        self._abiertas = {}

    def alimentar(self, tipo, crudo):
        """Un registro del núcleo. Devuelve la acción si con él quedó completa; si no, None."""
        if tipo not in INTERESAN:
            return None
        m = _CABEZA.match(crudo)
        if not m:
            return None
        hora, numero, resto = float(m[1]), m[2], m[3]
        if tipo == EOE:
            partes = self._abiertas.pop(numero, None)
            return self._contar(partes) if partes else None
        if len(self._abiertas) > 4096:                   # registros perdidos: no acumular sin fin
            self._abiertas.pop(next(iter(self._abiertas)))
        self._abiertas.setdefault(numero, {"hora": hora, "rutas": []})
        partes, campos = self._abiertas[numero], dict(_CAMPO.findall(resto))
        if tipo == SYSCALL:
            partes["llamada"] = campos
        elif tipo == CWD:
            partes["desde"] = texto_de(campos.get("cwd", ""))
        elif tipo == PATH:
            partes["rutas"].append((texto_de(campos.get("name", "")), campos.get("nametype", "")))
        elif tipo == SOCKADDR:
            partes["destino"] = direccion(campos.get("saddr", ""))
        elif tipo == EXECVE:
            argumentos = partes.setdefault("args", {})
            for clave, valor in campos.items():
                n = re.fullmatch(r"a(\d+)(?:\[(\d+)\])?", clave)
                if n:                                    # los argumentos muy largos llegan en trozos
                    argumentos[int(n[1])] = argumentos.get(int(n[1]), "") + texto_de(valor)
        return None

    @staticmethod
    def _contar(p):
        s = p.get("llamada")
        if not s:
            return None
        arq = ARQUITECTURAS.get(s.get("arch", ""), "x86_64")
        nombre = NOMBRES[arq].get(int(s.get("syscall", -1)))
        accion = {"hora": p["hora"], "pid": int(s.get("pid", 0)), "ppid": int(s.get("ppid", 0)), "programa": texto_de(s.get("comm", "")),
                  "exe": texto_de(s.get("exe", "")), "bien": s.get("success") == "yes"}
        if s.get("uid") == "0":
            accion["raiz"] = True                        # ya no es la persona: consiguió ser administrador
        if s.get("auid", "").isdigit():
            accion["marca"] = int(s["auid"])             # de parte de quién corre, aunque haya cambiado de usuario

        def completa(ruta):
            return os.path.normpath(ruta if ruta.startswith("/") else os.path.join(p.get("desde") or "/", ruta)) if ruta else ""
        rutas = [(completa(r), n) for r, n in p["rutas"] if n != "PARENT" and r]
        if nombre in ("execve", "execveat"):
            args, ruta = p.get("args") or {}, rutas[0][0] if rutas else accion["exe"]
            args = [args[k] for k in sorted(args)]
            if len(args) > 1 and completa(args[1]) == ruta:
                args = args[1:]                          # un guion: el núcleo le antepone su intérprete
            return {**accion, "que": "ejecuta", "ruta": ruta, "args": args}
        if nombre == "connect" or nombre == "socketcall" and s.get("a0") == "3":
            destino = p.get("destino")
            if not destino or not destino[1]:
                return None
            return {**accion, "que": "conecta", "tipo": destino[0], "destino": destino[1], "puerto": destino[2]}
        if not rutas:
            return None
        if nombre in ("open", "openat", "openat2", "creat"):
            banderas = 0o1101 if nombre == "creat" else int(s.get("a1" if nombre == "open" else "a2", "0"), 16) if nombre != "openat2" else 0
            if banderas & O_DIRECTORY[arq]:
                return {**accion, "que": "lista", "ruta": rutas[-1][0]}
            if any(n == "CREATE" for _, n in rutas):
                return {**accion, "que": "crea", "ruta": rutas[-1][0]}
            return {**accion, "que": "escribe" if banderas & 3 or banderas & 0o1000 else "lee", "ruta": rutas[-1][0]}
        if nombre in ("truncate", "truncate64"):
            return {**accion, "que": "escribe", "ruta": rutas[-1][0]}
        if nombre in ("rename", "renameat", "renameat2"):
            origen = next((r for r, n in rutas if n == "DELETE"), rutas[0][0])
            destino = next((r for r, n in reversed(rutas) if n == "CREATE"), rutas[-1][0])
            return {**accion, "que": "renombra", "ruta": origen, "destino": destino}
        if nombre in ("unlink", "unlinkat", "rmdir"):
            return {**accion, "que": "borra", "ruta": rutas[-1][0]}
        if nombre in ("link", "linkat", "symlink", "symlinkat"):
            return {**accion, "que": "crea", "ruta": rutas[-1][0]}
        return None


def reglas(carpetas, nodos, quien, arq):
    """Las reglas de auditctl: solo lo que salga de esas personas y, de archivos, solo en esas carpetas.

    Se sigue a quien entró (auid), no a quien parece ser (uid): así tampoco se pierde de vista
    si consigue volverse administrador. «quien» es un número o varios."""
    reglas_ = [["-D"], ["-b", "65536"], ["--backlog_wait_time", "0"]]
    for uno in [quien] if isinstance(quien, int) else quien:
        reglas_ += _de_uno(carpetas, nodos, uno, arq)
    return reglas_


def _de_uno(carpetas, nodos, quien, arq):
    reglas_ = []
    for bits, tabla in (("b64", arq), *([("b32", "i386")] if arq == "x86_64" else [])):
        siempre, de_persona = ["-a", "always,exit", "-F", f"arch={bits}"], ["-F", f"auid={quien}"]
        nombres = NOMBRES[tabla].values()
        de_archivos = ",".join(n for n in nombres if n not in ("execve", "execveat", "connect", "socketcall"))
        reglas_ += [[*siempre, "-S", "execve,execveat", *de_persona], [*siempre, "-S", "connect", *de_persona]]
        if "socketcall" in nombres:
            reglas_.append([*siempre, "-S", "socketcall", "-F", "a0=3", *de_persona])
        reglas_ += [[*siempre, "-S", de_archivos, "-F", f"dir={carpeta}", *de_persona] for carpeta in carpetas]
        reglas_ += [[*siempre, "-S", ",".join(n for n in nombres if n in ("open", "openat")), "-F", f"path={nodo}", *de_persona] for nodo in nodos]
    return reglas_
