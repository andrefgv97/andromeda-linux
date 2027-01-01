#!/usr/bin/env python3
"""Pruebas sin VM para el etiquetado y los controles de Anaconda."""
import io
import pathlib
import runpy
import subprocess
import tarfile
import tempfile
import unittest

AQUI = pathlib.Path(__file__).resolve().parent
modulo = runpy.run_path(str(AQUI.parent / "contextos-instalador.py"))
META = modulo["ETIQUETA"]
MOCK = modulo["MOCK"]
INIT = modulo["INIT"]


def construir(etiqueta=MOCK, modo=0o755, datos=b"binario"):
    flujo = io.BytesIO()
    with tarfile.open(fileobj=flujo, mode="w") as tar:
        for ruta, tipo in [("usr/lib/systemd/systemd", etiqueta), ("etc/prueba", "system_u:object_r:etc_t:s0")]:
            entrada = tarfile.TarInfo("./" + ruta)
            entrada.size = len(datos)
            entrada.mode = modo
            entrada.pax_headers = {META: tipo + "\0", "SCHILY.xattr.security.capability": "\0\x01\0"}
            tar.addfile(entrada, io.BytesIO(datos))
    flujo.seek(0)
    return flujo


class Instalador(unittest.TestCase):
    def test_contexto_y_huella(self):
        with tempfile.TemporaryDirectory() as carpeta:
            reglas = pathlib.Path(carpeta) / "file_contexts"
            reglas.write_text(f"/usr/lib/systemd/[^/]* -- {INIT}\n/etc/prueba -- {INIT}\n")
            tabla = modulo["Contextos"](reglas)
            try:
                flujo = io.BytesIO()
                with tarfile.open(fileobj=construir(), mode="r|") as origen, tarfile.open(fileobj=flujo, mode="w|") as destino:
                    huella = modulo["procesar"](origen, destino, tabla)
            finally:
                tabla.cerrar()
            flujo.seek(0)
            with tarfile.open(fileobj=flujo) as tar:
                self.assertEqual(tar.getmembers()[0].pax_headers[META], INIT + "\0")
                self.assertEqual(tar.getmembers()[1].pax_headers[META], "system_u:object_r:etc_t:s0\0")
            for otro, igual in [(construir(INIT), True), (construir(INIT, modo=0o775), False),
                                (construir(INIT, datos=b"cambio"), False)]:
                with tarfile.open(fileobj=otro, mode="r|") as tar:
                    self.assertEqual(modulo["procesar"](tar, None, None) == huella, igual)
            with tarfile.open(fileobj=construir(), mode="r|") as tar, self.assertRaises(ValueError):
                modulo["procesar"](tar, None, None)

    def test_diagnostico(self):
        with tempfile.TemporaryDirectory() as carpeta:
            consola = pathlib.Path(carpeta) / "serie"
            def probar(tipo, log, pid=1):
                evento = (f'audit: type=1130 audit(1.2:3): pid={pid} uid=0 subj=system_u:system_r:{tipo}:s0 '
                          'msg=\'unit=systemd-sysctl comm="systemd" res=success\'\r\n') if tipo else ""
                consola.write_text(evento + log)
                return subprocess.run(["bash", str(AQUI / "comprobar-selinux-instalador.sh"), consola],
                                      capture_output=True).returncode
            self.assertEqual(probar("init_t", "Anaconda inició"), 0)
            self.assertNotEqual(probar("kernel_t", "Anaconda inició"), 0)
            self.assertNotEqual(probar("init_t", "Anaconda inició", pid=10), 0)
            self.assertNotEqual(probar("", ""), 0)
            self.assertNotEqual(probar("", "Anaconda inició"), 0)
            for dato in ('name="core_pattern"', 'path="/proc/sys/kernel/core_pattern"',
                         'name="ld.so.cache~"', 'path="/etc/ld.so.cache"', 'name="ld.so.cache"'):
                self.assertNotEqual(probar("init_t", 'audit: avc:  denied  { write } for pid=1 '+dato+' permissive=1'), 0)


if __name__ == "__main__":
    unittest.main()
