"""Lo que comparten las pruebas en el navegador: un servidor de la carpeta y un Chromium que no sale a internet.

Three.js y las letras se toman de node_modules (npm i three@0.187.0 @fontsource/almendra @fontsource/alegreya-sans); NODE_MODULES
dice dónde está, si no es aquí.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""
import functools
import http.server
import mimetypes
import os
import re
import threading
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
NPM = Path(os.environ.get("NODE_MODULES", RAIZ / "node_modules"))
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("audio/matroska", ".mka")


class Callado(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def sirve():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Callado, directory=str(RAIZ)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s.server_address[1]


def cdn(ruta):
    u = ruta.request.url
    if "cdn.jsdelivr.net/npm/three@" in u:
        f = NPM / "three" / u.split("/npm/three@")[1].split("/", 1)[1]
        return ruta.fulfill(status=200, body=f.read_bytes(), headers={"access-control-allow-origin": "*", "content-type": "text/javascript"})
    if "fonts.googleapis.com" in u:
        caras = [("Almendra", 700, "almendra", "almendra-latin-700-normal"), ("Alegreya Sans", 500, "alegreya-sans", "alegreya-sans-latin-500-normal"), ("Alegreya Sans", 700, "alegreya-sans", "alegreya-sans-latin-700-normal")]
        return ruta.fulfill(status=200, headers={"content-type": "text/css", "access-control-allow-origin": "*"}, body="".join(f"@font-face{{font-family:'{f}';font-weight:{w};font-display:block;src:url(https://fonts.gstatic.com/{d}/{a}.woff2) format('woff2')}}" for f, w, d, a in caras))
    if "fonts.gstatic.com" in u:
        d, a = u.rsplit("/", 2)[1:]
        return ruta.fulfill(status=200, headers={"content-type": "font/woff2", "access-control-allow-origin": "*"}, body=(NPM / "@fontsource" / d / "files" / a).read_bytes())
    return ruta.abort()


def navegador(p, w, h, **mas):
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required"])
    c = b.new_context(viewport={"width": w, "height": h}, **mas)
    c.route(re.compile(r"^https:"), cdn)
    g = c.new_page()
    g.on("console", lambda m: print("consola:", m.type, m.text[:400]) if m.type in ("error", "warning") and "GPU stall" not in m.text else None)
    g.on("pageerror", lambda e: print("ERROR:", str(e)[:1200]))
    return b, g
