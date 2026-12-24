"""El cielo de Mercury, para los fondos de sus dos temas.

El oscuro es el de la app: tinta, el oro que entra por la esquina de arriba, el rubí de la de abajo y
sus quince estrellas, cada una en su lugar. El claro es su pergamino, con la luz por la derecha. En
medio, como en una página vacía de Mercury, el sigilo de Alchemia Arcana.

Lo que se mueve va aparte, y es poco: las estrellas que titilan, y el sigilo, que se ladea hacia el
puntero. Está sacado de frente y de los dos lados: al ladearse se mezclan, y el oro cambia de brillo
como el de verdad. Los lugares de cada cosa se escriben una sola vez, aquí, y de aquí los lee el fondo
vivo (org.andromeda.capas/contents/ui/cielos.js).

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
from pathlib import Path

import cv2
import materiales as m
import numpy as np

AN, AL = 2560, 1440
MESA = 1440                             # el ancho de la ventana para la que están medidos los tamaños de Mercury
ORO, RUBI, HUESO, PLATA = "#d9b46a", "#d5322a", "#ede6d6", "#c5cbd3"
SIGILO = Path(__file__).parent / "sigilo"

# (x, y, radio, color, fuerza): las de Mercury. x, y en anchos y altos de pantalla.
FIJAS = ((.27, .21, 2.6, "hueso", .55), (.63, .08, 3.2, "oro", .55), (.08, .47, 2.4, "hueso", .42), (.73, .58, 2.2, "hueso", .38), (.55, .86, 2.8, "oro", .42), (.36, .66, 2.0, "hueso", .30),
         (.84, .27, 2.6, "hueso", .45), (.19, .82, 1.8, "hueso", .30), (.92, .72, 2.2, "oro", .36), (.45, .33, 1.6, "hueso", .26))
TITILAN = ((.14, .13, 1.6, "hueso", .42), (.67, .38, 2.0, "oro", .40), (.88, .09, 1.6, "hueso", .34), (.31, .92, 1.8, "hueso", .30), (.78, .89, 2.2, "oro", .32))
# Las de cuatro puntas, que en la app son las del chat vacío.
PUNTAS = ((.205, .345, 15, "oro", .62), (.745, .185, 19, "hueso", .60), (.865, .505, 12, "oro", .55), (.105, .690, 11, "hueso", .46))
# De día, en vez de estrellas: el polvo que se ve flotar en un rayo de luz.
MOTAS = ((.70, .13, 5.5, "luz", .60), (.79, .21, 4.0, "luz", .55), (.90, .16, 7.0, "luz", .50), (.84, .34, 5.0, "luz", .45), (.66, .27, 3.4, "luz", .45), (.74, .42, 4.2, "luz", .34), (.93, .41, 3.6, "luz", .36),
         (.58, .16, 3.0, "luz", .36), (.96, .27, 4.6, "luz", .42), (.62, .47, 2.8, "luz", .26))

PINTA = {
    "mercury": dict(color=ORO, nombre=("Cielo de Mercury, de noche", "Mercury's sky, by night"), sigilo=(.5, .468, .60, .23), estrellas=FIJAS + TITILAN, puntas=PUNTAS, titila=len(FIJAS), piedra=.20),
    "mercuryclaro": dict(color="#8e6a1e", nombre=("Cielo de Mercury, de día", "Mercury's sky, by day"), sigilo=(.5, .468, .60, .30), estrellas=MOTAS, puntas=(), titila=0, piedra=.10),
}


def rayo(cx, cy, rx, ry, color, fuerza, hasta=.70):
    """Un degradado radial como los de CSS: de ese color en su centro a nada."""
    y, x = np.mgrid[0:AL, 0:AN].astype(np.float32)
    d = np.hypot((x / AN - cx) / rx, (y / AL - cy) / ry)
    return np.clip(1 - d / hasta, 0, 1)[..., None] * fuerza, m.rgb(color)


def sobre(a, manto):
    op, color = manto
    return a * (1 - op) + color * op


def grano(semilla):
    """El de su cielo: ruido fino, de media cero, que se repite sin costura."""
    n = 1280
    blanco = lambda k, s: m.desenfoca(np.random.default_rng(semilla + k).standard_normal((n, n)).astype(np.float32), s)
    q = sum(p * (r - r.mean()) / r.std() for p, r in ((.8, blanco(0, .55)), (.5, blanco(1, 1.1)), (.25, blanco(2, 2.3))))
    return np.tile(q, (2, 2))[:AL, :AN][..., None]


def estrella(color, lado=96):
    """Una estrella lejana: un centro que no llega a punto y el halo que la hace ver encendida."""
    y, x = np.mgrid[0:lado, 0:lado].astype(np.float32) + .5
    d = np.hypot(x - lado / 2, y - lado / 2) / (lado / 2)
    op = np.exp(-(d / .17) ** 2) + .34 * np.exp(-(d / .40) ** 2)
    op *= np.clip((1 - d) / .25, 0, 1)
    blanco = np.exp(-(d / .13) ** 2)[..., None] * .7
    return np.dstack([m.rgb(color) * (1 - blanco) + blanco, np.clip(op, 0, 1)])


def puntas(color, lado=160):
    """Una de cuatro puntas, como las que pintan los mapas viejos."""
    y, x = (np.mgrid[0:lado, 0:lado].astype(np.float32) + .5) / lado * 2 - 1
    x, y, d = np.abs(x), np.abs(y), np.hypot(x, y)
    raya = lambda a, b: np.exp(-(b / (.030 * np.clip(1 - a, 0, 1) + .004)) ** 1.6) * np.clip(1 - a, 0, 1) ** 1.3
    op = np.clip(raya(x, y) + raya(y, x), 0, 1) + .9 * np.exp(-(d / .075) ** 2) + .20 * np.exp(-(d / .30) ** 2)
    op *= np.clip((1 - d) / .3, 0, 1)
    blanco = np.exp(-(d / .10) ** 2)[..., None] * .8
    return np.dstack([m.rgb(color) * (1 - blanco) + blanco, np.clip(op, 0, 1)])


def brasa(color, lado=256):
    """La luz que echa la piedra."""
    y, x = np.mgrid[0:lado, 0:lado].astype(np.float32) + .5
    d = np.hypot(x - lado / 2, y - lado / 2) / (lado / 2)
    op = np.clip(.95 * np.exp(-(d / .34) ** 2) + .30 * np.exp(-(d / .62) ** 2), 0, 1) * np.clip((1 - d) / .35, 0, 1)
    return np.dstack([np.broadcast_to(m.rgb(color), (lado, lado, 3)), op])


DIBUJOS = {"estrella-hueso": lambda: estrella("#f3ecdc"), "estrella-oro": lambda: estrella("#f0dca6"), "estrella-luz": lambda: estrella("#fffaf0"), "puntas-hueso": lambda: puntas("#f3ecdc"), "puntas-oro": lambda: puntas("#f0dca6"),
           "brasa": lambda: brasa("#ff3a26")}
ANCHO_ESTRELLA = 5.6                    # lo que mide el dibujo de una estrella, en radios de los de Mercury


def sigilo(cual="frente"):
    a = cv2.cvtColor(cv2.imread(str(SIGILO / f"{cual}.webp"), cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)
    return a.astype(np.float32) / 255


def pega(a, dibujo, cx, cy, lado, op=1.0):
    """Ese dibujo RGBA, de `lado` pixeles, con su centro en (cx, cy)."""
    n = max(3, round(lado))
    d = dibujo.copy()
    d[..., :3] *= d[..., 3:]
    M = np.float32([[n / d.shape[1], 0, 0], [0, n / d.shape[0], 0]])
    x0, y0 = int(np.floor(cx - n / 2)), int(np.floor(cy - n / 2))
    M[0, 2], M[1, 2] = cx - n / 2 - x0, cy - n / 2 - y0
    if n < d.shape[0]:
        d = cv2.resize(d, (n, n), interpolation=cv2.INTER_AREA)
        M = np.float32([[1, 0, M[0, 2]], [0, 1, M[1, 2]]])
    d = cv2.warpAffine(d, M, (n + 1, n + 1), flags=cv2.INTER_LINEAR) * op
    x1, y1 = max(0, x0), max(0, y0)
    x2, y2 = min(a.shape[1], x0 + n + 1), min(a.shape[0], y0 + n + 1)
    if x2 <= x1 or y2 <= y1:
        return
    t = d[y1 - y0:y2 - y0, x1 - x0:x2 - x0]
    a[y1:y2, x1:x2] = a[y1:y2, x1:x2] * (1 - t[..., 3:]) + t[..., :3]


def fondo(cual):
    """Lo que no se mueve: el cielo, el polvo más lejano y el resplandor del sigilo."""
    azar = np.random.default_rng(1926)
    y, x = np.mgrid[0:AL, 0:AN].astype(np.float32)
    if cual == "mercury":
        d = np.clip(np.hypot((x / AN - .5) / .9, (y / AL - .4) / .7) / .8, 0, 1)[..., None]
        a = m.rgb("#121318") * (1 - d) + m.rgb("#0a0b0d") * d
        a = sobre(sobre(a, rayo(.96, 1.04, .50, .40, RUBI, .10)), rayo(.12, -.06, .60, .46, ORO, .14))
        # El polvo de estrellas: tan lejos que casi no se nota. Sin él, una pantalla grande se ve vacía.
        lejos = {q: estrella(q) for q in ("#f3ecdc", "#f0dca6", "#cfd6e2")}
        puestas = [(p[0] * AN, p[1] * AL) for p in FIJAS + TITILAN + PUNTAS]
        while len(puestas) < 150:
            px, py = azar.uniform(0, AN), azar.uniform(0, AL)
            if min(np.hypot(px - qx, py - qy) for qx, qy in puestas) > 78:
                puestas.append((px, py))
                pega(a, lejos[azar.choice(list(lejos), p=(.62, .20, .18))], px, py, azar.uniform(7.0, 12.0), float(azar.uniform(.12, .40)))
        fuerza = .0085
    else:
        a = np.broadcast_to(m.rgb("#ece4d2"), (AL, AN, 3)).astype(np.float32)
        a = sobre(sobre(a, rayo(0, 1, .60, .36, RUBI, .07)), rayo(.88, 0, .70, .42, ORO, .30))
        a = sobre(a, rayo(.94, -.10, .55, .75, "#fff6df", .55))
        # La fibra del pergamino, apenas.
        n = 1280
        fibra = np.tile(m.ruido(n, 9, 41, 2, celda_y=3) - .5, (2, 2))[:AL, :AN][..., None]
        nube = cv2.resize(m.ruido(640, 150, 44, 3), (AN, AN), interpolation=cv2.INTER_CUBIC)[:AL][..., None] - .5
        a = a * (1 + .016 * fibra + .040 * nube * np.array([.7, .9, 1.25], np.float32))
        fuerza = .0072
    # El resplandor de oro que lleva el sigilo alrededor.
    sx, sy, lado, op = PINTA[cual]["sigilo"]
    q = np.zeros((AL // 4, AN // 4, 4), np.float32)
    s = sigilo()
    s[..., :3] = m.rgb(ORO)
    capa = np.zeros((AL // 4, AN // 4, 3), np.float32)
    pega(capa, np.dstack([np.ones_like(s[..., :3]), s[..., 3]]), sx * AN / 4, sy * AL / 4, lado * AL / 4)
    q = cv2.resize(cv2.GaussianBlur(capa[..., 0], (0, 0), 30 * AN / MESA / 4), (AN, AL), interpolation=cv2.INTER_CUBIC)[..., None]
    a = sobre(a, (np.clip(q, 0, 1) * (.24 if cual == "mercury" else .14), m.rgb(ORO)))
    return np.clip(a + grano(7) * fuerza * (.55 + .45 * np.clip(a.mean(-1, keepdims=True) * 4, 0, 1)), 0, 1)


def quieto(cual, base):
    """Todo junto, como se ve cuando nada se mueve: para el inicio de sesión, el bloqueo y la lista de fondos."""
    k, a, hechos = PINTA[cual], base.copy(), {n: f() for n, f in DIBUJOS.items()}
    for x, y, r, color, op in k["estrellas"]:
        pega(a, hechos[f"estrella-{color}"], x * AN, y * AL, r * ANCHO_ESTRELLA * AN / MESA, op_estrella(op))
    for x, y, r, color, op in k["puntas"]:
        pega(a, hechos[f"puntas-{color}"], x * AN, y * AL, 2 * r * AN / MESA, op)
    sx, sy, lado, op = k["sigilo"]
    pega(a, sigilo(), sx * AN, sy * AL, lado * AL, op)
    pega(a, hechos["brasa"], sx * AN, sy * AL, lado * AL * PIEDRA, k["piedra"])
    return a


PIEDRA = .42                            # lo que mide la luz de la piedra, en tamaños del sigilo


def op_estrella(op):
    return min(1, op * 1.5)


def guion():
    """Los mismos lugares, para el fondo vivo."""
    datos = {}
    for cual, k in PINTA.items():
        estrellas = [{"x": x, "y": y, "lado": round(r * ANCHO_ESTRELLA, 2), "dibujo": f"estrella-{c}", "op": round(op_estrella(op), 3), "hondo": round(.004 + .0022 * r, 4), "titila": i >= k["titila"], "fase": round((i * .618) % 2, 3)}
                     for i, (x, y, r, c, op) in enumerate(k["estrellas"])]
        estrellas += [{"x": x, "y": y, "lado": 2 * r, "dibujo": f"puntas-{c}", "op": op, "hondo": .013, "titila": True, "fase": round(.35 + i * .55, 3)} for i, (x, y, r, c, op) in enumerate(k["puntas"])]
        sx, sy, lado, op = k["sigilo"]
        datos[cual] = {"estrellas": estrellas, "sigilo": {"x": sx, "y": sy, "lado": lado, "op": op, "piedra": PIEDRA, "brasa": k["piedra"]}}
    return ("// Lo escribe assets/temas/cielos.py: los lugares del cielo de Mercury. x, y: en anchos y altos de pantalla; lado: en pixeles de\n"
            f"// una ventana de {MESA} (el del sigilo, en altos de pantalla); hondo: cuánto se recorre con el puntero; fase: en qué momento va.\n"
            "//\n// SPDX-FileCopyrightText: 2026 Andromeda Linux\n// SPDX-License-Identifier: GPL-2.0-or-later\n\n.pragma library\n\n"
            f"var cielos = {json.dumps(datos, ensure_ascii=False, indent=1)};\n")
