#!/usr/bin/env python3
"""Quita de una imagen recién subida las capas de la base que la nuestra ya reemplaza.

    relevar.py REGISTRO/NOMBRE:ETIQUETA [--digestfile ARCHIVO] [--sin-tls]

Andromeda cambia el initramfs de Bazzite por el suyo (la pantalla de arranque), y ese archivo pesa
268 MB. La capa de Bazzite que lo trae seguiría en la imagen, tapada por la nuestra: nadie la vería,
pero todos la descargarían en cada actualización. Bazzite pone ese archivo solo en una capa (lo dice
la historia de la imagen), así que basta con sacarla de la lista: las capas son independientes.

Antes de tocar nada lee la capa que va a quitar y las nuestras, y comprueba que todo lo que trae
aquella esté en alguna de estas. Si no, se detiene. Donde la base no viene en capas así (Fedora
Kinoite, en ARM), no hace nada.

Corre en la máquina que publica, después de «podman push». Necesita skopeo y zstd.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: Apache-2.0
"""

import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# Lo que se releva, con el nombre que le pone chunkah (la herramienta con que Bazzite arma sus capas).
RELEVOS = {"bigfiles/initramfs.img"}
MANIFIESTO = "application/vnd.oci.image.manifest.v1+json"


class SinCredencialAjena(urllib.request.HTTPRedirectHandler):
    """Los registros mandan a otro servidor por cada capa: allá no va nuestra credencial."""

    def redirect_request(self, pedido, archivo, codigo, texto, cabezas, nueva):
        otro = super().redirect_request(pedido, archivo, codigo, texto, cabezas, nueva)
        if otro and urllib.parse.urlsplit(nueva).netloc != urllib.parse.urlsplit(pedido.full_url).netloc:
            otro.remove_header("Authorization")
        return otro


class Registro:
    def __init__(self, imagen, tls):
        self.servidor, _, resto = imagen.partition("/")
        self.repo, _, self.etiqueta = resto.rpartition(":")
        self.base = f"{'https' if tls else 'http'}://{self.servidor}/v2/{self.repo}"
        self.permiso = {}
        self.red = urllib.request.build_opener(SinCredencialAjena)

    def pedir(self, ruta, **cabezas):
        for intento in (1, 2):
            try:
                return self.red.open(urllib.request.Request(f"{self.base}/{ruta}", headers={**cabezas, **self.permiso}))
            except urllib.error.HTTPError as error:
                reto = error.headers.get("WWW-Authenticate", "")
                if error.code != 401 or intento == 2 or not reto.startswith("Bearer "):
                    raise
                self.permiso = {"Authorization": f"Bearer {self.pase(dict(re.findall(r'(\w+)="([^"]*)"', reto)))}"}
        raise AssertionError

    def pase(self, reto):
        cabezas = {}
        guardadas = Path(os.environ.get("DOCKER_CONFIG", Path.home() / ".docker")) / "config.json"
        if guardadas.exists():
            credencial = json.loads(guardadas.read_text()).get("auths", {}).get(self.servidor, {}).get("auth")
            if credencial:
                cabezas["Authorization"] = f"Basic {credencial}"
        lugar = f"{reto['realm']}?{urllib.parse.urlencode({'service': reto.get('service', ''), 'scope': f'repository:{self.repo}:pull'})}"
        with self.red.open(urllib.request.Request(lugar, headers=cabezas)) as respuesta:
            datos = json.load(respuesta)
        return datos.get("token") or datos["access_token"]

    def leer(self, ruta, **cabezas):
        with self.pedir(ruta, **cabezas) as respuesta:
            return respuesta.read()

    def entradas(self, capa):
        """Lo que trae una capa: (rutas de sus archivos y enlaces, rutas que borra)."""
        orden = {"zstd": ["zstd", "-dc"], "gzip": ["gzip", "-dc"]}.get(capa["mediaType"].rpartition("+")[2], ["cat"])
        archivos, borrados = set(), set()
        with self.pedir(f"blobs/{capa['digest']}") as respuesta, subprocess.Popen(orden, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as abre:
            def pasar():
                with abre.stdin:
                    shutil.copyfileobj(respuesta, abre.stdin, 1 << 20)
            # Uno escribe mientras el otro lee: la capa no cabe en la tubería.
            hilo = threading.Thread(target=pasar)
            hilo.start()
            with tarfile.open(fileobj=abre.stdout, mode="r|") as tar:
                for uno in tar:
                    ruta = uno.name.removeprefix("./").strip("/")
                    carpeta, _, nombre = ruta.rpartition("/")
                    if nombre.startswith(".wh."):
                        borrados.add(f"{carpeta}/{nombre[4:]}")
                    elif not uno.isdir():
                        archivos.add(ruta)
            abre.stdout.read()
            hilo.join()
        return archivos, borrados


def main():
    entrada = argparse.ArgumentParser(description="Quita las capas de la base que la imagen ya reemplaza.")
    entrada.add_argument("imagen")
    entrada.add_argument("--digestfile", type=Path)
    entrada.add_argument("--sin-tls", action="store_true")
    pedido = entrada.parse_args()
    registro = Registro(pedido.imagen, not pedido.sin_tls)
    crudo = registro.leer(f"manifests/{registro.etiqueta}", Accept=MANIFIESTO)
    huella = f"sha256:{hashlib.sha256(crudo).hexdigest()}"
    manifiesto = json.loads(crudo)
    ajustes = json.loads(registro.leer(f"blobs/{manifiesto['config']['digest']}"))

    historia = ajustes.get("history", [])
    con_capa = [i for i, paso in enumerate(historia) if not paso.get("empty_layer")]
    capas = manifiesto["layers"]
    if not len(con_capa) == len(capas) == len(ajustes["rootfs"]["diff_ids"]):
        sys.exit(f"La historia de la imagen no cuadra con sus capas: {len(con_capa)}, {len(capas)}")
    de_base = [n for n, i in enumerate(con_capa) if historia[i].get("created_by") == "chunkah"]
    sobran = [n for n in de_base if historia[con_capa[n]].get("comment") in RELEVOS]

    if sobran:
        nuestras = set()
        for capa in capas[max(de_base) + 1:]:
            archivos, borrados = registro.entradas(capa)
            nuestras |= archivos | borrados
        for n in sobran:
            archivos, _ = registro.entradas(capas[n])
            falta = archivos - nuestras
            if falta or not archivos:
                sys.exit(f"No se puede quitar «{historia[con_capa[n]]['comment']}»: la imagen no reemplaza {sorted(falta)[:5]}")
            print(f"Se releva «{historia[con_capa[n]]['comment']}» ({capas[n]['size'] / 1e6:.0f} MB): {', '.join(sorted(archivos)[:3])}")

        ajustes = copy.deepcopy(ajustes)
        for n in sorted(sobran, reverse=True):
            del capas[n], ajustes["rootfs"]["diff_ids"][n], ajustes["history"][con_capa[n]]
        nuevos_ajustes = json.dumps(ajustes, separators=(",", ":")).encode()
        manifiesto["config"] |= {"digest": f"sha256:{hashlib.sha256(nuevos_ajustes).hexdigest()}", "size": len(nuevos_ajustes)}
        nuevo = json.dumps(manifiesto, separators=(",", ":")).encode()
        huella = f"sha256:{hashlib.sha256(nuevo).hexdigest()}"
        with tempfile.TemporaryDirectory() as aparte:
            # Solo van la configuración y el manifiesto: las capas ya están en el registro.
            cosas = Path(aparte) / "blobs/sha256"
            cosas.mkdir(parents=True)
            for contenido in (nuevos_ajustes, nuevo):
                (cosas / hashlib.sha256(contenido).hexdigest()).write_bytes(contenido)
            (Path(aparte) / "oci-layout").write_text('{"imageLayoutVersion": "1.0.0"}')
            (Path(aparte) / "index.json").write_text(json.dumps({"schemaVersion": 2, "manifests": [
                {"mediaType": MANIFIESTO, "digest": huella, "size": len(nuevo), "annotations": {"org.opencontainers.image.ref.name": "nueva"}}]}))
            subprocess.run(["skopeo", "copy", "-q", "--preserve-digests", *(["--dest-tls-verify=false"] if pedido.sin_tls else []),
                            f"oci:{aparte}:nueva", f"docker://{pedido.imagen}"], check=True)
    else:
        print("Nada que relevar: la base no trae esos archivos en capas sueltas.")

    if pedido.digestfile:
        pedido.digestfile.write_text(huella)
    print(huella)


if __name__ == "__main__":
    main()
