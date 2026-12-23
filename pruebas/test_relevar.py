"""Prueba relevar.py, que saca de la imagen publicada las capas de la base que ya reemplazamos.

Con un registro de mentira en este mismo equipo.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: Apache-2.0
"""

import gzip
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tarfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

GUION = next(
    (r for r in (Path(__file__).resolve().parent.parent / "build_files/relevar.py", Path("/ctx/relevar.py")) if r.exists()),
    None,
)
MANIFIESTO = "application/vnd.oci.image.manifest.v1+json"
INITRAMFS = "usr/lib/modules/7.0/initramfs.img"


def huella(datos):
    return f"sha256:{hashlib.sha256(datos).hexdigest()}"


def capa(*rutas):
    """Un tar con esos archivos; los que terminan en / son carpetas."""
    bulto = io.BytesIO()
    with tarfile.open(fileobj=bulto, mode="w") as tar:
        for ruta in rutas:
            ficha = tarfile.TarInfo(ruta.rstrip("/"))
            if ruta.endswith("/"):
                ficha.type = tarfile.DIRTYPE
                tar.addfile(ficha)
            else:
                ficha.size = len(ruta)
                tar.addfile(ficha, io.BytesIO(ruta.encode()))
    return bulto.getvalue()


class RegistroDeMentira(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def contesta(self, codigo, datos=b"", **cabezas):
        self.send_response(codigo)
        self.send_header("Content-Length", str(len(datos)))
        for clave, valor in cabezas.items():
            self.send_header(clave.replace("_", "-"), valor)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(datos)

    def do_GET(self):
        que, _, cual = self.path.rpartition("/")
        guardado = self.server.manifiestos if que.endswith("manifests") else self.server.blobs
        if self.path == "/v2/":
            self.contesta(200)
        elif cual in guardado:
            datos = guardado[cual]
            tipo = MANIFIESTO if que.endswith("manifests") else "application/octet-stream"
            self.contesta(200, datos, Content_Type=tipo, Docker_Content_Digest=huella(datos))
        else:
            self.contesta(404)

    do_HEAD = do_GET

    def do_POST(self):
        self.contesta(202, Location=f"{self.path.rstrip('/')}/uno", Docker_Upload_UUID="uno")

    def cuerpo(self):
        if "Content-Length" in self.headers:
            return self.rfile.read(int(self.headers["Content-Length"]))
        datos = b""
        while largo := int(self.rfile.readline(), 16):
            datos += self.rfile.read(largo)
            self.rfile.readline()
        self.rfile.readline()
        return datos

    def do_PATCH(self):
        self.server.pendiente = self.cuerpo()
        self.contesta(202, Location=self.path, Docker_Upload_UUID="uno")

    def do_PUT(self):
        datos = self.cuerpo()
        if "/manifests/" in self.path:
            self.server.manifiestos[self.path.rpartition("/")[2]] = self.server.manifiestos[huella(datos)] = datos
        else:
            datos = datos or self.server.pendiente
            self.server.blobs[huella(datos)] = datos
        self.contesta(201, Docker_Content_Digest=huella(datos))


@unittest.skipUnless(GUION and shutil.which("skopeo"), "necesita relevar.py y skopeo")
class Relevar(unittest.TestCase):
    def setUp(self):
        self.servidor = ThreadingHTTPServer(("127.0.0.1", 0), RegistroDeMentira)
        self.servidor.blobs, self.servidor.manifiestos = {}, {}
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        self.addCleanup(self.servidor.server_close)
        self.addCleanup(self.servidor.shutdown)

    def publicar(self, de_base, nuestras):
        """Una imagen con las capas de la base ([(componente, rutas)]) y las nuestras ([rutas])."""
        historia, tipos, huellas = [], [], []
        for quien, rutas in [*de_base, *((None, r) for r in nuestras)]:
            suelta = capa(*rutas)
            junta = gzip.compress(suelta, mtime=0)
            self.servidor.blobs[huella(junta)] = junta
            tipos.append({"mediaType": "application/vnd.oci.image.layer.v1.tar+gzip", "digest": huella(junta), "size": len(junta)})
            huellas.append(huella(suelta))
            historia.append({"created_by": "chunkah", "comment": quien} if quien else {"created_by": "COPY"})
            if quien is None:
                historia.append({"created_by": "LABEL", "empty_layer": True})
        ajustes = json.dumps({"architecture": "amd64", "os": "linux", "config": {"Labels": {"a": "b"}}, "rootfs": {"type": "layers", "diff_ids": huellas}, "history": historia}).encode()
        self.servidor.blobs[huella(ajustes)] = ajustes
        self.servidor.manifiestos["prueba"] = json.dumps({"schemaVersion": 2, "mediaType": MANIFIESTO, "config": {
            "mediaType": "application/vnd.oci.image.config.v1+json", "digest": huella(ajustes), "size": len(ajustes)}, "layers": tipos, "annotations": {"c": "d"}}).encode()

    def relevar(self):
        lugar = f"127.0.0.1:{self.servidor.server_port}/andro/meda:prueba"
        return subprocess.run([sys.executable, "-B", str(GUION), lugar, "--sin-tls"], capture_output=True, text=True, check=False)

    def quedo(self):
        manifiesto = json.loads(self.servidor.manifiestos["prueba"])
        return manifiesto, json.loads(self.servidor.blobs[manifiesto["config"]["digest"]])

    def test_saca_la_capa_del_initramfs_y_nada_mas(self):
        self.publicar([("rpm/bash", ["usr/", "usr/bin/bash"]), ("bigfiles/initramfs.img", ["usr/", "usr/lib/modules/7.0/", INITRAMFS]), ("rpm/vim", ["usr/bin/vim"])],
                      [["usr/bin/.wh.vim"], ["usr/lib/modules/7.0/", INITRAMFS], ["usr/bin/andromeda"]])
        antes, _ = self.quedo()
        salida = self.relevar()
        self.assertEqual(salida.returncode, 0, salida.stderr)
        despues, ajustes = self.quedo()
        self.assertEqual(despues["layers"], [c for n, c in enumerate(antes["layers"]) if n != 1])
        self.assertEqual(len(ajustes["rootfs"]["diff_ids"]), 5)
        self.assertEqual([h.get("comment") for h in ajustes["history"] if not h.get("empty_layer")], ["rpm/bash", "rpm/vim", None, None, None])
        self.assertEqual(ajustes["config"]["Labels"], {"a": "b"})
        self.assertEqual(despues["annotations"], {"c": "d"})
        self.assertEqual(salida.stdout.split()[-1], huella(self.servidor.manifiestos["prueba"]))

    def test_no_toca_nada_si_la_capa_trae_algo_que_no_reemplazamos(self):
        self.publicar([("bigfiles/initramfs.img", [INITRAMFS, "usr/lib/modules/7.0/otro.img"])], [[INITRAMFS]])
        antes = self.servidor.manifiestos["prueba"]
        salida = self.relevar()
        self.assertNotEqual(salida.returncode, 0)
        self.assertIn("otro.img", salida.stderr)
        self.assertEqual(self.servidor.manifiestos["prueba"], antes)

    def test_sin_capas_sueltas_no_hace_nada(self):
        self.publicar([("rpm/bash", ["usr/bin/bash"])], [[INITRAMFS]])
        antes = self.servidor.manifiestos["prueba"]
        salida = self.relevar()
        self.assertEqual(salida.returncode, 0, salida.stderr)
        self.assertEqual(self.servidor.manifiestos["prueba"], antes)


if __name__ == "__main__":
    unittest.main()
