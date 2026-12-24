#!/usr/bin/env python3
"""Filma la visita de Sudo a la lluvia de código y guarda sus cuadros en una sola hoja.

    filmar.py CARPETA [--tres CARPETA_DE_THREE] [--cuadros CARPETA] [--ligero]

Sale de su modelo 3D vivo (assets/sudo3d/vivo) y de visita.mjs, que es donde se le dice qué hacer. Son tres
tramos de 48 cuadros: reposo (4.8 s), saluda (3 s) y atrapa (3.6 s). La hoja `sudo.webp` lleva 12 × 12
cuadros en grises: lo negro es donde no está, y lo demás, cuánta luz le toca a cada signo. La escena
(Lluvia.qml) dice cuál cuadro va en cada momento.

Necesita Python con playwright, opencv y pillow, y un Chrome. Sin red, --tres dice dónde está
three.js 0.187 (la carpeta build de su paquete de npm). Con --cuadros guarda, o vuelve a usar, los cuadros a color.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import argparse
import base64
import functools
import http.server
import json
import threading
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent
TRAMOS = [("vReposo", 4.8, 0.0, 288), ("vSaluda", 3.0, 2.8, 120), ("vAtrapa", 3.6, 2.8, 120)]
CUADROS, COLUMNAS, LADO = 48, 12, 160


def filma(tres, carpeta):
    from playwright.sync_api import sync_playwright

    class Quien(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".mjs": "text/javascript", ".js": "text/javascript", ".webp": "image/webp"}

        def log_message(self, *_):
            pass

    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quien, directory=str(AQUI.parent.parent)))
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    carpeta.mkdir(parents=True, exist_ok=True)
    manos = []
    with sync_playwright() as p:
        chrome = p.chromium.launch(channel="chrome", args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--no-sandbox"])
        pagina = chrome.new_page(viewport={"width": 416, "height": 416})
        pagina.set_default_timeout(1_200_000)
        pagina.on("pageerror", lambda e: print("!", e))
        if tres:
            pagina.route("https://cdn.jsdelivr.net/**", lambda r: r.fulfill(body=(Path(tres) / r.request.url.rsplit("/", 1)[1].replace(".min", "")).read_text(), content_type="text/javascript", headers={"access-control-allow-origin": "*"}))
        pagina.goto(f"http://127.0.0.1:{servidor.server_port}/fondos/visita/index.html")
        momentos = pagina.wait_for_function("window.listo").json_value()
        for i, (nombre, dura, desde, previo) in enumerate(TRAMOS):
            for k, x in enumerate(pagina.evaluate("a => window.filma(...a)", [nombre, dura, CUADROS, desde, previo])):
                (carpeta / f"{i * CUADROS + k:03}.png").write_bytes(base64.b64decode(x["png"]))
                manos.append([round(v, 4) for v in x["manos"]])
            print(nombre, "lista", flush=True)
        chrome.close()
    (carpeta / "manos.json").write_text(json.dumps({"momentos": momentos, "manos": manos}))


def filo(x):
    return np.clip(np.hypot(cv2.Sobel(x, cv2.CV_32F, 1, 0), cv2.Sobel(x, cv2.CV_32F, 0, 1)) * .62, 0, 1)


def luces(a):
    """De un cuadro a color a sus luces y orillas: así se le reconoce aunque lo dibujen puros signos.

    Manda el rojo, porque en él lo blanco y lo rosa (panza, cara, patas) brilla y lo azul (plumas, ojos)
    se queda oscuro. Las orillas se dibujan aparte: sin ellas la aleta se perdería en lo negro."""
    a = a.astype(np.float32) / 255
    todo = a[..., 3]
    alfa = cv2.GaussianBlur(todo, (0, 0), 1.0)
    tono = cv2.GaussianBlur((.06 * a[..., 0] + .22 * a[..., 1] + .72 * a[..., 2]) * todo, (0, 0), 1.6)
    luz = np.clip(.22 + tono ** 1.7 * 1.1 + filo(tono + alfa * .7) * (1 - .7 * tono) * .62, 0, 1)
    # Dentro de él nunca es negro: así, un solo número dice si ahí está Sudo y cuánto brilla.
    cuerpo = np.clip((alfa - .5) / .3, 0, 1) * (.15 + .85 * luz)
    # El casco es de vidrio: solo se le ven la orilla y el brillo.
    casco = filo(cv2.GaussianBlur((todo > .012).astype(np.float32), (0, 0), 1.8)) * .78
    brillo = cv2.GaussianBlur(((todo > .2) & (todo < .55)).astype(np.float32), (0, 0), 1.2) * .42
    return np.maximum(cuerpo, np.maximum(casco, brillo))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("salida", type=Path)
    p.add_argument("--tres")
    p.add_argument("--cuadros", type=Path, default=Path("/tmp/visita-de-sudo"))
    op = p.parse_args()
    if not (op.cuadros / "manos.json").exists():
        filma(op.tres, op.cuadros)
    todos = [luces(cv2.imread(str(op.cuadros / f"{i:03}.png"), cv2.IMREAD_UNCHANGED)) for i in range(len(TRAMOS) * CUADROS)]
    # El mismo recorte para todos: lo que ocupa en cualquiera de sus movimientos.
    lleno = np.max(todos, axis=0) > .05
    ys, xs = np.where(lleno)
    lado = max(np.ptp(ys), np.ptp(xs)) * 1.05
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    e = LADO / lado
    mapa = np.float32([[e, 0, LADO / 2 - cx * e], [0, e, LADO / 2 - cy * e]])
    hoja = np.zeros((LADO * COLUMNAS, LADO * COLUMNAS), np.float32)
    for i, x in enumerate(todos):
        y, c = i // COLUMNAS * LADO, i % COLUMNAS * LADO
        hoja[y:y + LADO, c:c + LADO] = cv2.warpAffine(cv2.GaussianBlur(x, (0, 0), max(.01, .42 / e)), mapa, (LADO, LADO), flags=cv2.INTER_LINEAR)
    Image.fromarray((hoja.clip(0, 1) * 255).round().astype(np.uint8)).convert("RGB").save(op.salida / "sudo.webp", quality=86, method=6)
    datos = json.loads((op.cuadros / "manos.json").read_text())
    lugar = [[round(float((x * 416 - cx) / lado), 3), round(float((y * 416 - cy) / lado), 3)] for x, y in datos["manos"]]
    # Para Lluvia.qml: dónde quedan sus aletas mientras tiene la nota, y qué tan alto es él en su cuadro.
    pies, copa = (np.where(todos[0].max(axis=1) > .05)[0][[-1, 0]] - cy) / lado
    print(json.dumps({"momentos": datos["momentos"], "alto": round(float(pies - copa), 3), "pies": round(float(pies), 3), "manos": lugar[2 * CUADROS + 18:2 * CUADROS + 40:3]}))


main()
