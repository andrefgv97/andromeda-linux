#!/usr/bin/python3
"""Baja las listas de Agujero Negro y las compacta: listas.py CARPETA

Son las de HaGeZi (https://github.com/hagezi/dns-blocklists, GPL-3.0), hechas a mano y conocidas
por romper poco. Cada nombre queda como una huella de cinco bytes (ver andromeda/agujero.py).
Antes de aceptarlas se revisan: que tengan el tamaño de siempre, que se traguen lo que deben y
que no toquen nada de lo que este sistema necesita para actualizarse.

En GitHub Actions se bajan una vez por semana y se guardan: así las compilaciones de una misma
semana salen con las mismas, y quien se actualiza no las vuelve a bajar.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import re
import sys
import time
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
for lugar in (AQUI.parent / "system_files", AQUI / "system_files"):          # en la repo, o en el contexto de la compilación
    if lugar.is_dir():
        sys.path.insert(0, str(lugar / "usr/share/andromeda/python"))
sys.dont_write_bytecode = True
from andromeda import agujero  # noqa: E402

FUENTE = "https://raw.githubusercontent.com/hagezi/dns-blocklists/main"
# Nuestra lista: la suya, y entre cuántos nombres debe andar.
CUALES = {
    "suave": ("light", 60_000, 220_000),
    "normal": ("multi", 120_000, 420_000),
    "estricta": ("pro", 150_000, 600_000),
    "malware": ("tif.medium", 120_000, 700_000),
    "adultos": ("nsfw", 50_000, 700_000),
    "apuestas": ("gambling.medium", 50_000, 400_000),
    "social": ("social", 1_500, 40_000),
}
# De aquí sale el sistema: ni una lista equivocada puede dejar al equipo sin actualizaciones.
NUNCA = """ghcr.io pkg-containers.githubusercontent.com github.com objects.githubusercontent.com raw.githubusercontent.com codeload.github.com
quay.io cdn01.quay.io registry.fedoraproject.org fedoraproject.org mirrors.fedoraproject.org fedorapeople.org dl.flathub.org flathub.org
universal-blue.org formulae.brew.sh brew.sh torproject.org dist.torproject.org check.torproject.org cdn.fwupd.org kernel.org kde.org
addons.mozilla.org mozilla.org pool.ntp.org time.cloudflare.com letsencrypt.org r3.o.lencr.org""".split()
# Sitios que nadie espera ver desaparecer (salvo que encienda «redes sociales»).
CONOCIDOS = """google.com youtube.com googlevideo.com wikipedia.org archive.org duckduckgo.com microsoft.com apple.com amazon.com netflix.com
spotify.com scdn.co bandcamp.com soundcloud.com distrokid.com tunecore.com genius.com musicbrainz.org freesound.org splice.com
steampowered.com steamcommunity.com steamcontent.com epicgames.com gog.com itch.io nvidia.com discord.com whatsapp.com whatsapp.net
paypal.com mercadolibre.com.mx gob.mx unam.mx claude.ai anthropic.com openai.com""".split()
DEBE = {"suave": ["stats.g.doubleclick.net", "pagead2.googlesyndication.com", "www.google-analytics.com"], "adultos": ["pornhub.com"], "apuestas": ["bet365.com"], "social": ["tiktok.com", "instagram.com"]}


def bajar(ruta):
    for intento in range(1, 6):
        try:
            with urllib.request.urlopen(f"{FUENTE}/{ruta}", timeout=90) as r:
                return r.read().decode("utf-8")
        except OSError as e:
            print(f"{ruta}: {e} (intento {intento})", file=sys.stderr)
            time.sleep(8 * intento)
    sys.exit(f"No se pudo bajar {ruta}")


def nombres(texto):
    salida = set()
    for renglon in texto.splitlines():
        m = re.fullmatch(r"\|\|([^\^/$*]+)\^", renglon.strip())
        nombre = m and agujero.limpiar(m[1])
        if nombre:
            salida.add(nombre)
    return salida


def quitar_lo_intocable(lista, clave):
    """Fuera lo que taparía algo necesario: el nombre mismo o uno que lo contenga."""
    cuidados = NUNCA + (CONOCIDOS if clave not in ("social",) else [])
    tapan = {n for c in cuidados for n in agujero.familia(c)} & lista
    if tapan:
        print(f"::warning::La lista «{clave}» traía {', '.join(sorted(tapan))}: se quita.")
    return lista - tapan


def main():
    destino = Path(sys.argv[1])
    destino.mkdir(parents=True, exist_ok=True)
    # Primero se baja y se revisa todo; hasta el final se escribe. Si algo falla, lo que hubiera
    # en la carpeta (las de la semana pasada) sigue completo.
    listas, version, licencia = {}, "", bajar("LICENSE")
    for clave, (suya, menos, mas) in CUALES.items():
        texto = bajar(f"adblock/{suya}.txt")
        lista = nombres(texto)
        if not menos <= len(lista) <= mas:
            sys.exit(f"La lista «{clave}» trae {len(lista)} nombres; se esperaban entre {menos} y {mas}.")
        version = max(version, (re.search(r"^! Version: (\S+)", texto, re.M) or [None, ""])[1])
        listas[clave] = quitar_lo_intocable(lista, clave)
        faltan = [d for d in DEBE.get(clave, []) if not any(n in listas[clave] for n in agujero.familia(d))]
        if faltan:
            sys.exit(f"La lista «{clave}» ya no trae {', '.join(faltan)}: algo cambió en la fuente.")
    # Cada nivel guarda solo lo que le añade al anterior.
    listas["normal"] -= listas["suave"]
    listas["estricta"] -= listas["suave"] | listas["normal"]
    ficha = {"version": version, "fuente": "HaGeZi's DNS Blocklists", "direccion": "https://github.com/hagezi/dns-blocklists", "licencia": "GPL-3.0", "cuantas": {}}
    for clave, lista in listas.items():
        (destino / f"{clave}.bin").write_bytes(agujero.armar(lista))
        ficha["cuantas"][clave] = agujero.Lista(destino / f"{clave}.bin").cuantas
    (destino / "LICENCIA.txt").write_text(licencia, encoding="utf-8")
    # Al final: si esto existe, todo lo demás está completo.
    (destino / "listas.json").write_text(json.dumps(ficha, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(ficha, ensure_ascii=False))


if __name__ == "__main__":
    main()
