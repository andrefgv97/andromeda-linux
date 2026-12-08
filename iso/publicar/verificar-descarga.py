#!/usr/bin/env python3
"""Andromeda Linux — descarga una ISO publicada como lo hará Andromeda Capsule y
comprueba que llega completa y sin cambios.

    python3 iso/publicar/verificar-descarga.py [--sha256sums URL] URL-del-manifiesto [...]

Para cada manifiesto:
  1. Lo descarga sin iniciar sesión (sin token: como cualquier persona o app).
  2. Revisa su forma: los campos, los nombres de archivo, los tamaños y las sumas.
  3. Baja cada parte en orden y compara su tamaño y su SHA-256 con el manifiesto.
  4. Compara el SHA-256 de todas las partes unidas con el de la ISO completa.
Con --sha256sums, también revisa que SHA256SUMS diga lo mismo que los manifiestos.

No guarda nada en disco: las partes se leen al vuelo. Sale con 0 si todo coincide.
"""

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request

LIMITE_PARTE = 1900 * 1024 * 1024
BLOQUE = 8 * 1024 * 1024
CAMPOS = ["nombre", "version", "arquitectura", "archivo", "tamano", "sha256", "partes"]
CAMPOS_PARTE = ["archivo", "tamano", "sha256"]
SHA256 = re.compile(r"^[0-9a-f]{64}$")
AGENTE = "andromeda-linux-verificacion/1"


class Falla(Exception):
    pass


def abrir(url):
    pedido = urllib.request.Request(url, headers={"User-Agent": AGENTE})
    return urllib.request.urlopen(pedido, timeout=120)


def descargar_texto(url, intentos=10):
    """Los archivos recién publicados pueden tardar unos segundos en aparecer."""
    for intento in range(1, intentos + 1):
        try:
            with abrir(url) as respuesta:
                return respuesta.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            if error.code not in (404, 429, 500, 502, 503, 504) or intento == intentos:
                raise Falla(f"{url}: HTTP {error.code}") from error
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            if intento == intentos:
                raise Falla(f"{url}: {error}") from error
        time.sleep(min(5 * intento, 30))
    raise Falla(f"{url}: no se pudo descargar")


def entero(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def revisar_forma(manifiesto, url):
    if not isinstance(manifiesto, dict) or list(manifiesto) != CAMPOS:
        raise Falla(f"campos del manifiesto: {list(manifiesto) if isinstance(manifiesto, dict) else manifiesto!r}; se esperaba {CAMPOS} en ese orden")
    version = manifiesto["version"]
    arq = manifiesto["arquitectura"]
    if manifiesto["nombre"] != "Andromeda Linux":
        raise Falla(f"nombre: {manifiesto['nombre']!r}")
    if not isinstance(version, str) or not re.fullmatch(r"[0-9]+(\.[0-9]+){1,2}", version):
        raise Falla(f"versión: {version!r}")
    if arq not in ("x86_64", "aarch64"):
        raise Falla(f"arquitectura: {arq!r}")
    base = f"andromeda-linux-{version}-{arq}"
    if not url.endswith(f"/{base}.json"):
        raise Falla(f"el manifiesto se llama distinto de {base}.json: {url}")
    if manifiesto["archivo"] != f"{base}.iso":
        raise Falla(f"archivo: {manifiesto['archivo']!r}; se esperaba {base}.iso")
    if not entero(manifiesto["tamano"]) or manifiesto["tamano"] <= 0:
        raise Falla(f"tamano: {manifiesto['tamano']!r}")
    if not isinstance(manifiesto["sha256"], str) or not SHA256.match(manifiesto["sha256"]):
        raise Falla(f"sha256: {manifiesto['sha256']!r}")
    partes = manifiesto["partes"]
    if not isinstance(partes, list) or not partes:
        raise Falla("el manifiesto no trae partes")
    suma = 0
    for numero, parte in enumerate(partes, start=1):
        if not isinstance(parte, dict) or list(parte) != CAMPOS_PARTE:
            raise Falla(f"parte {numero}: campos {parte!r}; se esperaba {CAMPOS_PARTE}")
        if parte["archivo"] != f"{base}.iso.part{numero:02d}":
            raise Falla(f"parte {numero}: {parte['archivo']!r}; se esperaba {base}.iso.part{numero:02d}")
        if not entero(parte["tamano"]) or not 0 < parte["tamano"] <= LIMITE_PARTE:
            raise Falla(f"{parte['archivo']}: tamano {parte['tamano']!r} (máximo {LIMITE_PARTE})")
        if not isinstance(parte["sha256"], str) or not SHA256.match(parte["sha256"]):
            raise Falla(f"{parte['archivo']}: sha256 {parte['sha256']!r}")
        suma += parte["tamano"]
    if suma != manifiesto["tamano"]:
        raise Falla(f"las partes suman {suma} bytes y la ISO mide {manifiesto['tamano']}")


def verificar_manifiesto(url):
    manifiesto = json.loads(descargar_texto(url))
    revisar_forma(manifiesto, url)
    carpeta = url.rsplit("/", 1)[0]
    total = hashlib.sha256()
    leidos_total = 0
    inicio = time.monotonic()
    print(f"── {manifiesto['archivo']}: {len(manifiesto['partes'])} partes, {manifiesto['tamano']} bytes")
    for parte in manifiesto["partes"]:
        suma = hashlib.sha256()
        leidos = 0
        with abrir(f"{carpeta}/{parte['archivo']}") as respuesta:
            while True:
                bloque = respuesta.read(BLOQUE)
                if not bloque:
                    break
                suma.update(bloque)
                total.update(bloque)
                leidos += len(bloque)
        leidos_total += leidos
        if leidos != parte["tamano"]:
            raise Falla(f"{parte['archivo']}: llegaron {leidos} bytes y el manifiesto dice {parte['tamano']}")
        if suma.hexdigest() != parte["sha256"]:
            raise Falla(f"{parte['archivo']}: SHA-256 {suma.hexdigest()} y el manifiesto dice {parte['sha256']}")
        print(f"   {parte['archivo']}: {leidos} bytes, SHA-256 correcto")
    if leidos_total != manifiesto["tamano"] or total.hexdigest() != manifiesto["sha256"]:
        raise Falla(f"{manifiesto['archivo']}: unida mide {leidos_total} bytes con SHA-256 {total.hexdigest()}; "
                    f"el manifiesto dice {manifiesto['tamano']} y {manifiesto['sha256']}")
    segundos = max(time.monotonic() - inicio, 0.001)
    print(f"   unidas: {manifiesto['archivo']} con el SHA-256 del manifiesto "
          f"({leidos_total / segundos / 1024 / 1024:.0f} MiB/s)")
    return manifiesto


def verificar_sumas(url, manifiestos):
    lineas = {}
    for linea in descargar_texto(url).splitlines():
        if not linea.strip():
            continue
        partes = re.fullmatch(r"([0-9a-f]{64}) [ *](\S+)", linea)
        if not partes:
            raise Falla(f"SHA256SUMS: línea no válida: {linea!r}")
        lineas[partes.group(2)] = partes.group(1)
    esperadas = {}
    for manifiesto in manifiestos:
        esperadas[manifiesto["archivo"]] = manifiesto["sha256"]
        for parte in manifiesto["partes"]:
            esperadas[parte["archivo"]] = parte["sha256"]
    if lineas != esperadas:
        faltan = sorted(set(esperadas) - set(lineas))
        sobran = sorted(set(lineas) - set(esperadas))
        distintas = sorted(n for n in set(lineas) & set(esperadas) if lineas[n] != esperadas[n])
        raise Falla(f"SHA256SUMS no coincide con los manifiestos (faltan {faltan}, sobran {sobran}, distintas {distintas})")
    print(f"── SHA256SUMS: {len(lineas)} líneas, iguales a los manifiestos")


def main():
    argumentos = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    argumentos.add_argument("--sha256sums", help="URL de SHA256SUMS para compararlo con los manifiestos")
    argumentos.add_argument("manifiestos", nargs="+", help="URL de cada manifiesto .json")
    datos = argumentos.parse_args()
    try:
        manifiestos = [verificar_manifiesto(url) for url in datos.manifiestos]
        if datos.sha256sums:
            verificar_sumas(datos.sha256sums, manifiestos)
    except (Falla, json.JSONDecodeError, urllib.error.URLError, OSError) as error:
        print(f"::error::Descarga pública: {error}", file=sys.stderr)
        return 1
    print("La descarga pública coincide con los manifiestos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
