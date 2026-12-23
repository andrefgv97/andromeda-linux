#!/usr/bin/env python3
"""Los fondos por capas: láminas de vidrio y anillos de neón que se mueven un poco con el puntero,
cada uno a su profundidad.

  python3 capas.py TEMA CARPETA_DEL_FONDO_VIVO CARPETA_DE_FONDOS

Cada capa es una imagen con transparencia, más grande que la pantalla para que al moverse no se le
vea la orilla (ver AIRE y org.andromeda.capas/contents/ui/main.qml).

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import math
import sys
from pathlib import Path

import cairocffi as cairo
import cv2
import materiales as m
import numpy as np

AN, AL = 2560, 1440
AIRE = 0.06                             # lo que cada capa sobresale por lado, en anchos de pantalla


def luces(an, al, manchas):
    """Suma de manchas de luz: (x, y, radio, color, fuerza), con x, y y radio en anchos y altos de pantalla."""
    y, x = np.mgrid[0:al // 4, 0:an // 4].astype(np.float32) * 4 + 2
    t = np.zeros((al // 4, an // 4, 3), np.float32)
    for cx, cy, r, color, fuerza in manchas:
        d = np.hypot((x - cx * an) / al, (y - cy * al) / al) / r
        t += np.exp(-(d ** 2) * 2.2)[..., None] * m.rgb(color) * fuerza
    return cv2.resize(t, (an, al), interpolation=cv2.INTER_CUBIC)


def grano(a, fuerza=0.006, semilla=3):
    """Un poco de grano: sin él, los degradados largos se ven en escalones."""
    return a + (np.random.default_rng(semilla).random(a.shape[:2], np.float32) - 0.5)[..., None] * fuerza * 2


class Capa:
    """Una hoja transparente que cubre la pantalla y su aire. Se dibuja en puntos de pantalla."""

    def __init__(self):
        self.an, self.al = round(AN * (1 + 2 * AIRE)), round(AL + 2 * AIRE * AN)
        self.s = cairo.ImageSurface(cairo.FORMAT_ARGB32, self.an, self.al)
        self.c = cairo.Context(self.s)
        self.c.translate(AIRE * AN, AIRE * AN)

    def arreglo(self):
        self.s.flush()
        a = np.frombuffer(self.s.get_data(), np.uint8).reshape(self.al, self.an, 4).astype(np.float32) / 255
        al = a[..., 3:]
        return np.dstack([np.where(al > 0, a[..., :3][..., ::-1] / np.maximum(al, 1e-6), 0), al])


def degradado(x0, y0, x1, y1, *paradas):
    p = cairo.LinearGradient(x0, y0, x1, y1)
    for t, color, op in paradas:
        p.add_color_stop_rgba(t, *[float(v) for v in m.rgb(color)], op)
    return p


# ── Cristal ──────────────────────────────────────────────────────────────────
def fondo_cristal():
    y = np.linspace(0, 1, AL, dtype=np.float32)[:, None, None]
    a, b, c = m.rgb("#1c7cc6"), m.rgb("#07376a"), m.rgb("#02152c")
    t = np.where(y < .5, a * (1 - y * 2) + b * y * 2, b * (2 - y * 2) + c * (y * 2 - 1)) * np.ones((1, AN, 1), np.float32)
    t += luces(AN, AL, ((.22, .24, .62, "#8fe4ff", .40), (.82, .74, .60, "#3d62ff", .36), (.60, .05, .42, "#c9f3ff", .22), (.05, .95, .5, "#0aa5c9", .22)))
    # La red de luz que hace el agua en el fondo de una alberca.
    n = 1280
    w1, w2 = m.ruido(n, 210, 11, 2), m.ruido(n, 210, 12, 2)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    f = np.zeros((n, n), np.float32)
    for k, (celda, peso) in enumerate(((150, 1.0), (88, .6))):
        q = cv2.remap(m.ruido(n, celda, 21 + k, 1), (xx + 90 * (w1 - .5)) % n, (yy + 90 * (w2 - .5)) % n, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        f += peso * np.clip(1 - np.abs(q - .5) * 9, 0, 1) ** 3.0
    red = cv2.resize(f, (AN, AN), interpolation=cv2.INTER_CUBIC)[:AL]
    cerca = luces(AN, AL, ((.24, .30, .75, "#ffffff", 1.0), (.80, .75, .55, "#ffffff", .55)))[..., :1]
    t += (red[..., None] * cerca * .13) * m.rgb("#c9f1ff")
    return np.clip(grano(t), 0, 1)


def lamina(c, puntos, grueso=26, claro=1.0, tinte="#a9e4ff", semilla=1):
    """Una lámina de vidrio: su cara, apenas; el canto por donde se ve su grueso, y la luz en las aristas."""
    azar = np.random.default_rng(semilla)
    p = [(x * AN, y * AL) for x, y in puntos]
    cx, cy = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
    camino = lambda dx=0, dy=0: (c.new_path(), [c.line_to(x + dx, y + dy) for x, y in p], c.close_path())
    xs, ys = [q[0] for q in p], [q[1] for q in p]
    # La sombra que deja sobre lo de atrás; bajo la lámina no se dibuja, que se vería sucia.
    c.save()
    c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    camino()
    c.rectangle(-AN, -AL, 3 * AN, 3 * AL)
    c.clip()
    c.set_fill_rule(cairo.FILL_RULE_WINDING)
    for k in range(10):
        camino(6 + 4 * k, 10 + 6 * k)
        c.set_source_rgba(.0, .05, .16, .034)
        c.fill()
    c.restore()
    # La cara: más clara hacia donde le pega la luz, con dos franjas que la cruzan.
    camino()
    c.set_source(degradado(min(xs), min(ys), max(xs), max(ys), (0, tinte, .30 * claro), (.38, "#8fd6ff", .13 * claro), (.62, "#5ab4f5", .09 * claro), (1, tinte, .17 * claro)))
    c.fill()
    c.save()
    camino()
    c.clip()
    for _ in range(2):
        x0, w = float(azar.uniform(min(xs), max(xs))), float(azar.uniform(.03, .10)) * AN
        c.new_path()
        for x, y in ((x0, min(ys)), (x0 + w, min(ys)), (x0 + w - .42 * AL, max(ys)), (x0 - .42 * AL, max(ys))):
            c.line_to(x, y)
        c.close_path()
        c.set_source_rgba(1, 1, 1, float(azar.uniform(.035, .075)) * claro)
        c.fill()
    # El canto: una franja por dentro de cada arista, con la luz doblada adentro.
    for i in range(len(p)):
        (x0, y0), (x1, y1) = p[i], p[(i + 1) % len(p)]
        largo = math.hypot(x1 - x0, y1 - y0)
        nx, ny = (y0 - y1) / largo, (x1 - x0) / largo
        if nx * (cx - x0) + ny * (cy - y0) < 0:
            nx, ny = -nx, -ny
        luz = max(0.0, -(nx * -.45 + ny * -.89))     # las aristas de arriba agarran más
        c.new_path()
        for x, y in ((x0, y0), (x1, y1), (x1 + nx * grueso, y1 + ny * grueso), (x0 + nx * grueso, y0 + ny * grueso)):
            c.line_to(x, y)
        c.close_path()
        c.set_source(degradado(x0, y0, x0 + nx * grueso, y0 + ny * grueso, (0, "#e9fbff", (.34 + .34 * luz) * claro), (.30, "#5fc9f7", .20 * claro), (.75, "#0b5fa8", .16 * claro), (1, "#dff6ff", .30 * claro)))
        c.fill()
        # Donde el vidrio parte la luz: un hilo de cada color.
        for q, color in ((grueso + 2.0, "#ff8fb0"), (grueso + 4.0, "#ffe9a0"), (grueso + 6.0, "#8fffd8"), (grueso + 8.0, "#9fb4ff")):
            c.new_path()
            c.move_to(x0 + nx * q, y0 + ny * q)
            c.line_to(x1 + nx * q, y1 + ny * q)
            c.set_line_width(2.0)
            c.set_source(degradado(x0, y0, x1, y1, (0, color, 0), (.25, color, .20 * claro * (.4 + luz)), (.6, color, .05), (1, color, 0)))
            c.stroke()
    c.restore()
    for i in range(len(p)):
        (x0, y0), (x1, y1) = p[i], p[(i + 1) % len(p)]
        a = float(azar.uniform(.15, .6))
        for g, f in ((7.0, .16), (2.4, .95)):
            c.new_path()
            c.move_to(x0, y0)
            c.line_to(x1, y1)
            c.set_line_width(g)
            c.set_source(degradado(x0, y0, x1, y1, (0, "#dff7ff", .28 * f * claro), (max(a - .15, 0), "#ffffff", .45 * f * claro), (a, "#ffffff", f * claro), (min(a + .22, 1), "#dff7ff", .35 * f * claro), (1, "#aee6ff", .20 * f * claro)))
            c.stroke()


def capas_cristal():
    atras, frente = Capa(), Capa()
    lamina(atras.c, ((-.10, .12), (.40, -.14), (.585, .36), (.075, .66)), 22, .62, semilla=4)
    lamina(atras.c, ((.53, -.14), (1.12, .10), (.985, .80), (.42, .52)), 24, .58, semilla=7)
    lamina(atras.c, ((.20, .74), (.56, .50), (.79, 1.16), (.34, 1.20)), 20, .52, semilla=9)
    lamina(frente.c, ((.735, .30), (.905, .05), (1.10, .72), (.93, 1.02)), 34, .95, semilla=12)
    lamina(frente.c, ((-.10, .62), (.145, .43), (.305, 1.14), (-.04, 1.20)), 34, .90, semilla=15)
    lamina(frente.c, ((.455, .83), (.545, .775), (.585, .945), (.50, .995)), 15, .90, semilla=18)
    return [("atras", atras.arreglo(), {"hondo": .012}), ("frente", frente.arreglo(), {"hondo": .034})]


MESAS = {"cristal": (fondo_cristal, capas_cristal, ("Láminas de vidrio", "Panes of glass"))}


def fijo(base, capas):
    """Todo junto y quieto, para el inicio de sesión, el bloqueo y la lista de fondos."""
    a = base.copy()
    q = round(AIRE * AN)
    for _, c, _ in capas:
        c = c[q:q + AL, q:q + AN]
        a = a * (1 - c[..., 3:]) + c[..., :3] * c[..., 3:]
    return a


def webp(ruta, a, calidad=88):
    from PIL import Image
    Image.fromarray(m.ocho(a), "RGBA").save(ruta, "WEBP", quality=calidad, alpha_quality=96, method=6, exact=False)


def jpg(ruta, a, calidad=88):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(ruta), m.ocho(a)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, calidad, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])


if __name__ == "__main__":
    nombre, vivo, quieto = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    if nombre not in MESAS:
        sys.exit()
    hace, hace_capas, (es, en) = MESAS[nombre]
    base, capas = hace(), hace_capas()
    vivo.mkdir(parents=True, exist_ok=True)
    jpg(vivo / f"{nombre}.jpg", base, 90)
    for cual, a, _ in capas:
        webp(vivo / f"{nombre}-{cual}.webp", a)
    todo = fijo(base, capas)
    d = quieto / f"Andromeda{nombre.capitalize()}" / "contents"
    jpg(d / "images/3840x2160.jpg", cv2.resize(todo, (3840, 2160), interpolation=cv2.INTER_CUBIC), 86)
    jpg(d / "images/2560x1440.jpg", todo, 88)
    jpg(d / "images/1920x1080.jpg", cv2.resize(todo, (1920, 1080), interpolation=cv2.INTER_AREA), 90)
    jpg(d / "screenshot.jpg", cv2.resize(todo, (640, 360), interpolation=cv2.INTER_AREA), 88)
    (d.parent / "metadata.json").write_text(json.dumps({"KPlugin": {"Authors": [{"Name": "Andromeda Linux"}], "Id": f"Andromeda{nombre.capitalize()}", "License": "CC-BY-SA-4.0", "Name": en, "Name[es]": es}}, ensure_ascii=False, indent=4) + "\n")
