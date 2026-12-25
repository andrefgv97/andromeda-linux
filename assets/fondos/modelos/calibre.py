#!/usr/bin/env python3
"""El reloj por dentro del tema Metal: la platina perlada, los puentes con sus franjas, los rubíes y la esfera.

    calibre.py CARPETA ANCHO

Cuatro fotos con la misma cámara: el reloj sin ruedas (base) y con las ruedas como discos enteros, piso por piso
(abajo, medio, arriba); mecanismo.frag les recorta los dientes y los rayos y las hace girar. La quinta, alto,
dice a qué altura está lo que se ve en cada punto. Todo va en milímetros. Antes hay que correr mecanismo.py.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cv2  # noqa: E402
from comun import *  # noqa: E402,F403

# Las mismas medidas de mecanismo.frag
OJO, MIRA, ANGULO = Vector((1.80, -19.70, 56.30)), Vector((0.0, 0.10, 0.0)), math.radians(30)
VOLANTE, R_VOLANTE = (8.90, -2.40), 5.00
ANCORA = (3.10, -4.00)
ESCAPE, R_ESCAPE = (0.20, -5.20), 2.30
SEGUNDOS, R_SEGUNDOS = (0.30, -1.20), 3.50
TERCERA, R_TERCERA = (1.70, 3.60), 4.45
ESFERA, R_ESFERA = (-7.40, -0.20), 5.45
TROQUETE, R_TROQUETE = (9.60, 7.40), 4.20
CORONA, R_CORONA = (3.60, 9.60), 2.10
CAMPO = (40.0, 26.0)
g = np.random.default_rng(2)


# ── Siluetas ── Se escriben como distancias y se recortan donde valen cero.
PASO = 0.02
X, Y = np.meshgrid(np.arange(-21, 21, PASO, np.float32), np.arange(-14, 14, PASO, np.float32))


def circ(c, r):
    return np.hypot(X - c[0], Y - c[1]) - r


def barra(a, b, r0, r1=None):
    """Un dedo de un punto a otro, que se puede ir adelgazando."""
    ax, ay, bx, by = *a, *b
    t = np.clip(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
    return np.hypot(X - ax - t * (bx - ax), Y - ay - t * (by - ay)) - (r0 + ((r0 if r1 is None else r1) - r0) * t)


def une(k, *d):
    s = d[0]
    for q in d[1:]:
        h = np.clip(0.5 + 0.5 * (q - s) / k, 0, 1)
        s = q + (s - q) * h - k * h * (1 - h)
    return s


def quita(k, a, *b):
    for q in b:
        a = -une(k, -a, q)
    return a


def contornos(d):
    """Los contornos de donde d < 0: primero la orilla de afuera."""
    m = np.clip(127.5 - d / PASO * 60, 0, 255).astype(np.uint8)
    m = cv2.GaussianBlur(m, (0, 0), 1.0)
    cs, jerarquia = cv2.findContours((m > 127).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    salen = []
    for c, h in zip(cs, jerarquia[0]):
        p = c[:, 0].astype(np.float32)
        if len(p) < 40:
            continue
        # A medio punto de precisión y sin escalones
        n = len(p)
        q = np.stack([np.convolve(np.r_[p[-9:, i], p[:, i], p[:9, i]], np.hanning(21)[1:-1] / np.hanning(21).sum(), "same")[9:9 + n] for i in (0, 1)], -1)
        q = q[::max(1, n // 700)]
        salen.append((h[3] >= 0, [(X[0, 0] + a * PASO, Y[0, 0] + b * PASO) for a, b in q]))
    return [c for _, c in sorted(salen, key=lambda s: s[0])]


# ── Acabados ──

def de_mapa(t, ruta, donde):
    """Un mapa de mecanismo.py: hacia dónde va la lija y qué tan alto está."""
    i = t.nodo("TexImage", {"Vector": donde}, interpolation="Cubic")
    i.image = bpy.data.images.load(str(ruta))
    i.image.colorspace_settings.name = "Non-Color"
    s = t.nodo("SeparateColor", {0: i.outputs[0]})
    v = t.nodo("CombineXYZ", {0: t.cuenta("MULTIPLY_ADD", s.outputs[0], 2.0, -1.0), 1: t.cuenta("MULTIPLY_ADD", s.outputs[1], 2.0, -1.0), 2: 0.0})
    return v, s.outputs[2]


def con_filo(t, arriba, color, aspera=0.07):
    """Lo de arriba con su acabado; los biseles, pulidos a espejo."""
    z = t.nodo("SeparateXYZ", {0: t.nodo("NewGeometry").outputs["Normal"]}).outputs[2]
    f = t.escala(z, (0.955, 0.0), (0.985, 1.0))
    return t.nodo("MixShader", {0: f, 1: t.cuerpo(color, aspera, 1.0), 2: arriba})


def puente(nombre, salida, gira=0.0, color="#d9d5cf"):
    t = Tela(nombre)
    ancho = 1.35
    v = t.lugar(gira=(0, 0, gira), estira=(1 / ancho, 1 / ancho, 1))
    rumbo, alto = de_mapa(t, salida / "franjas.png", v)
    if gira:                                                                      # el rumbo de la lija gira con las franjas
        rumbo = t.nodo("VectorRotate", {"Vector": rumbo, "Angle": -gira}, rotation_type="Z_AXIS")
    e = t.nodo("SeparateXYZ", {0: v}).outputs[0]
    s = t.cuenta("MULTIPLY_ADD", t.cuenta("FRACT", e), 2.0, -1.0)
    # Cada franja queda un poquito de lado: una orilla mira a la luz y la otra no
    normal = t.relieve(alto, 0.22, 0.02)
    ladea = t.nodo("VectorRotate", {"Vector": t.nodo("CombineXYZ", {0: t.cuenta("MULTIPLY", s, 0.115), 1: 0.0, 2: 0.0}), "Angle": -gira}, rotation_type="Z_AXIS")
    n = t.nodo("VectorMath", {0: t.nodo("VectorMath", {0: normal, 1: ladea}, operation="ADD")}, operation="NORMALIZE")
    # Lo grabado, relleno de oro
    c = t.nodo("Mapping", {"Vector": t.nodo("NewGeometry").outputs["Position"], "Scale": (1 / CAMPO[0], 1 / CAMPO[1], 1), "Location": (0.5, 0.5, 0)})
    i = t.nodo("TexImage", {"Vector": c}, interpolation="Cubic", extension="CLIP")
    i.image = bpy.data.images.load(str(salida / "grabado.png"))
    i.image.colorspace_settings.name = "Non-Color"
    letra, orilla, fondo = t.nodo("SeparateColor", {0: i.outputs[0]}).outputs[:3]     # lo grabado, su orilla y qué tan hondo va
    n = t.relieve(fondo, 0.75, 0.045, n)
    plano = t.cuerpo(t.mezcla(t.cuenta("MULTIPLY", orilla, 0.86), rgb(color), rgb("#241a10")), 0.25, 1.0, n, Anisotropic=0.80, Tangent=rumbo)
    oro = t.cuerpo(rgb("#e0a03a"), 0.34, 1.0, t.relieve(fondo, 0.60, 0.045))
    return t.listo(con_filo(t, t.nodo("MixShader", {0: letra, 1: plano, 2: oro}), rgb("#ece9e4")))


def platina(salida):
    t = Tela("platina")
    v = t.lugar(estira=(1 / 11.0, 1 / 11.0, 1))
    rumbo, alto = de_mapa(t, salida / "perlado.png", v)
    return t.listo(t.cuerpo(rgb("#c3beb6"), 0.27, 1.0, t.relieve(alto, 0.35, 0.05), Anisotropic=0.85, Tangent=rumbo))


def torneado(nombre, color, aspera=0.24, aniso=0.85, sol=False, raya=0.25):
    """Pulido en círculos, o en rayos que salen del centro (sol). Las rayitas van con el objeto."""
    t = Tela(nombre)
    s = t.nodo("SeparateXYZ", {0: t.lugar()})
    if sol:
        a = t.cuenta("ARCTAN2", s.outputs[1], s.outputs[0])
        en = t.nodo("CombineXYZ", {0: t.cuenta("COSINE", a), 1: t.cuenta("SINE", a)})
        h = t.ruido(75, 3, 0.7, donde=en)
    else:
        r = t.cuenta("SQRT", t.cuenta("ADD", t.cuenta("MULTIPLY", s.outputs[0], s.outputs[0]), t.cuenta("MULTIPLY", s.outputs[1], s.outputs[1])))
        h = t.ruido(26, 4, 0.7, donde=t.nodo("CombineXYZ", {0: r}))
    cuerpo = t.cuerpo(t.mezcla(1.0, rgb(color), t.escala(h, (0.25, 0.82), (0.75, 1.0)), "MULTIPLY"), t.escala(h, (0.25, aspera * 0.8), (0.75, aspera * 1.25)), 1.0,
                      t.relieve(h, raya, 0.02), Anisotropic=aniso, Anisotropic_Rotation=0.25 if sol else 0.0, Tangent=t.nodo("Tangent", direction_type="RADIAL", axis="Z"))
    return t.listo(con_filo(t, cuerpo, rgb(color)))


def pulido(nombre, color, aspera=0.08):
    t = Tela(nombre)
    return t.listo(t.cuerpo(rgb(color), aspera, 1.0))


def dentada(centro, r, dientes, hondo, m, z, grosor, bisel=0.05):
    """Una rueda de verdad, con sus dientes: las que no se mueven."""
    p = []
    for i in range(dientes):
        for u, q in ((-0.50, 1.0), (-0.34, 1.0), (-0.20, 0.12), (0.0, 0.0), (0.20, 0.12), (0.34, 1.0)):
            a = TAU * (i + u) / dientes
            p.append((centro[0] * 0 + (r - hondo * q) * math.cos(a), (r - hondo * q) * math.sin(a)))
    o = extruye("rueda", [p], grosor, m, bisel, 2)
    o.location = (*centro, z + grosor / 2)
    return o


def main():
    salida, ancho = Path(sys.argv[1]), int(sys.argv[2])
    s = empezar(ancho, ancho * 9 // 16, int(os.environ.get("MUESTRAS", 32)), False, 10)
    oro, acero = pulido("oro", "#e6b455", 0.12), pulido("acero", "#d5d6d8", 0.10)
    azul = torneado("azul", "#1b3fa8", 0.16, 0.5, raya=0.05)
    laton = torneado("laton", "#e3bd72", 0.25)
    negro = Tela("negro")
    negro = negro.listo(negro.cuerpo((0.01, 0.01, 0.012, 1), 0.6))
    r = Tela("rubi")
    rubi = r.listo(r.cuerpo(rgb("#e0103c"), 0.04, 0.0, Transmission_Weight=0.55, IOR=1.76, Coat_Weight=1.0, Coat_Roughness=0.02, Emission_Color=rgb("#c00028"), Emission_Strength=0.10))

    def pon(d, z, grosor, m, bisel=0.16, nombre="puente"):
        return extruye(nombre, contornos(d), grosor, m, bisel, 3, z)

    def tornillo(x, y, z, r=0.62, m=azul):
        """Azulado al fuego, hundido en su asiento pulido."""
        coloca(torno("asiento", [(r + 0.17, 0.012), (r + 0.10, 0.030), (r + 0.03, -0.02), (r + 0.02, -0.20)], acero, 64), (x, y, z))
        coloca(torno("tornillo", [(0, 0.10), (r - 0.10, 0.10), (r - 0.02, 0.05), (r, -0.02), (r, -0.20)], m, 64), (x, y, z))
        coloca(caja("ranura", (r * 2.1, 0.17, 0.10), negro), (x, y, z + 0.066), (0, 0, g.uniform(0, 3.14)))

    def joya(x, y, z, r=0.62, chaton=True, espiga=True):
        """Un rubí con su aceitera, en su chatón de oro; en medio asoma la punta del eje."""
        if chaton:
            coloca(torno("chaton", [(r - 0.01, -0.25), (r, 0.02), (r + 0.06, 0.085), (r + 0.22, 0.095), (r + 0.30, 0.03), (r + 0.31, -0.02)], oro, 96), (x, y, z))
        perfil = [(0.13, 0.02), (0.15, 0.028)] + [(0.15 + (r * 0.62 - 0.15) * q, 0.028 + 0.10 * q ** 2.2) for q in np.linspace(0.15, 1, 7)] + [(r * 0.80, 0.150), (r * 0.94, 0.120), (r - 0.005, 0.040), (r - 0.005, -0.22), (0.13, -0.22)]
        coloca(torno("rubi", perfil, rubi, 96), (x, y, z))
        coloca(torno("fondo", [(0, -0.23), (r, -0.23)], oro, 48), (x, y, z))
        if espiga:
            coloca(torno("espiga", [(0, 0.085), (0.07, 0.075), (0.115, 0.03), (0.12, -0.2)], acero, 32), (x, y, z))

    # ── La platina ── perlada, con el hueco donde gira el volante
    pozo = quita(0.05, np.maximum(np.abs(X) - 20.5, np.abs(Y) - 13.5), circ(VOLANTE, R_VOLANTE + 0.85), circ(ESCAPE, R_ESCAPE + 0.55), circ(SEGUNDOS, 1.1), circ(TERCERA, 1.1))
    fina = platina(salida)
    pon(pozo, -0.55, 0.55, fina, 0.10, "platina")
    pon(np.maximum(np.abs(X) - 20.5, np.abs(Y) - 13.5), -1.4, 0.60, fina, 0.0, "fondo")
    for c in (ESCAPE, SEGUNDOS, TERCERA, VOLANTE):
        joya(*c, -0.80, 0.50, espiga=False)

    # ── Los puentes ──
    con_franjas = puente("puente", salida, math.radians(-24))
    baja = np.clip((-8.0 - X) / 4.5, 0, 1)
    grande = une(0.9, 4.75 - 2.4 * baja * baja * (3 - 2 * baja) - Y, circ(TERCERA, 1.75), circ((15.6, 4.3), 1.7))
    grande = quita(0.35, grande, circ(VOLANTE, R_VOLANTE + 0.80), circ(ESFERA, R_ESFERA + 0.92))
    grande = np.maximum(grande, np.maximum(np.abs(X) - 20.4, Y - 13.4))
    pon(grande, 1.90, 1.00, con_franjas, 0.20, "puente grande")
    pie = (-2.25, -8.70)
    dedo = une(0.75, barra(SEGUNDOS, ESCAPE, 0.62, 0.62), circ(SEGUNDOS, 1.28), circ(ESCAPE, 1.22), barra(ESCAPE, pie, 0.80, 1.20), circ(pie, 1.75))
    pon(dedo, 1.90, 0.90, con_franjas, 0.18, "puente de rodaje")
    # El del áncora, chiquito
    p2 = (5.05, -7.75)
    pon(une(0.5, circ(ANCORA, 0.92), barra(ANCORA, p2, 0.52, 0.70), circ(p2, 1.02)), 1.45, 0.60, con_franjas, 0.13, "puente del ancora")
    # El gallo: el puente del volante
    pata = (13.45, -5.35)
    gallo = une(1.1, circ(VOLANTE, 1.32), barra(VOLANTE, pata, 0.78, 1.65), circ(pata, 2.35), circ((15.9, -7.6), 2.9))
    pon(gallo, 4.70, 1.00, puente("gallo", salida, math.radians(58)), 0.20, "gallo")
    pon(une(0.8, circ(pata, 1.9), circ((15.9, -7.6), 2.5)), -0.5, 5.3, acero, 0.0, "pata del gallo")
    # La raqueta con que se le da y se le quita
    raqueta = une(0.18, quita(0.02, circ(VOLANTE, 1.02), circ(VOLANTE, 0.78)), barra((VOLANTE[0] - 0.62, VOLANTE[1] + 0.62), (VOLANTE[0] - 2.05, VOLANTE[1] + 2.05), 0.17, 0.045))
    pon(raqueta, 5.72, 0.16, acero, 0.05, "raqueta")

    # ── Rubíes y tornillos ──
    joya(*TERCERA, 2.90, 0.66)
    joya(*SEGUNDOS, 2.80, 0.60)
    joya(*ESCAPE, 2.80, 0.56)
    joya(*ANCORA, 2.05, 0.38)
    joya(*VOLANTE, 5.72, 0.50)
    for x, y, z, q in ((*pie, 2.80, 0.66), (*p2, 2.05, 0.42), (15.6, 4.05, 2.90, 0.60), (-15.35, 5.6, 2.90, 0.66), (-0.95, 5.55, 2.90, 0.60), (15.55, -8.15, 5.70, 0.80)):
        tornillo(x, y, z, q)
    for x, y in ((-15.2, -7.7), (-4.9, -8.0), (15.3, 0.9)):                       # en la platina
        tornillo(x, y, 0.0, 0.55)

    # ── El barrilete ── el trinquete y la rueda de corona: solo se mueven al darle cuerda
    sol = torneado("sol", "#cfcfd1", 0.26, 0.90, True)
    dentada(TROQUETE, R_TROQUETE, 56, 0.34, sol, 2.92, 0.36)
    coloca(torno("base", [(0, 0.40), (1.35, 0.40), (1.45, 0.34), (1.46, 0.0)], acero, 96), (*TROQUETE, 2.92))
    tornillo(*TROQUETE, 3.36, 1.05)
    dentada(CORONA, R_CORONA, 28, 0.34, sol, 2.92, 0.36)
    coloca(torno("base", [(0, 0.40), (0.95, 0.40), (1.02, 0.34), (1.03, 0.0)], acero, 96), (*CORONA, 2.92))
    tornillo(*CORONA, 3.36, 0.72)
    # El trinquete chiquito que no lo deja regresar, con su resorte
    c = (4.75, 6.55)
    pon(une(0.3, circ(c, 0.62), barra(c, (5.72, 6.72), 0.34, 0.10)), 2.93, 0.30, acero, 0.07, "gatillo")
    tornillo(*c, 3.26, 0.36)

    # ── La esfera ──
    t = Tela("esmalte")
    i = t.nodo("TexImage", {"Vector": t.nodo("Mapping", {"Vector": t.nodo("TexCoord").outputs["Object"], "Scale": (0.5 / R_ESFERA, 0.5 / R_ESFERA, 1), "Location": (0.5, 0.5, 0)})}, interpolation="Cubic")
    i.image = bpy.data.images.load(str(salida / "esfera.png"))
    esmalte = t.listo(t.cuerpo(i, 0.35, Specular_IOR_Level=0.2, Coat_Weight=0.55, Coat_Roughness=0.04))
    coloca(torno("esfera", [(0, 0.0), (R_ESFERA * 0.5, -0.005), (R_ESFERA * 0.9, -0.03), (R_ESFERA + 0.05, -0.10)], esmalte, 200), (*ESFERA, 2.60))
    coloca(torno("bisel", [(R_ESFERA - 0.05, -0.30), (R_ESFERA - 0.02, 0.16), (R_ESFERA + 0.10, 0.36), (R_ESFERA + 0.30, 0.44), (R_ESFERA + 0.52, 0.38), (R_ESFERA + 0.68, 0.16), (R_ESFERA + 0.72, -0.4), (R_ESFERA + 0.72, -2.6)], acero, 200), (*ESFERA, 2.60))

    # ── Las ruedas ── como discos enteros
    def disco(c, r, z, grosor, m, eje):
        a = coloca(torno("disco", [(0, z + grosor), (r - 0.04, z + grosor), (r, z + grosor - 0.04), (r, z)], m, 256), (*c, 0))
        b = coloca(torno("eje", [(0, z + grosor + 0.5), (eje, z + grosor + 0.5), (eje, z + grosor)], acero, 48), (*c, 0))
        return [a, b]

    abajo = disco(TERCERA, R_TERCERA, 0.50, 0.20, laton, 0.42) + disco(ESCAPE, R_ESCAPE, 0.90, 0.20, torneado("acero torneado", "#d2d3d6", 0.22), 0.36)
    medio = disco(SEGUNDOS, R_SEGUNDOS, 1.32, 0.22, laton, 0.42)
    arriba = [coloca(torno("volante", [(0, 3.98), (R_VOLANTE - 0.05, 3.98), (R_VOLANTE, 3.93), (R_VOLANTE, 3.60)], torneado("glucydur", "#e8b765", 0.20), 256), (*VOLANTE, 0))]

    # ── La luz ── La ventana del relojero, una tira que se refleja en los biseles y el cuarto, oscuro.
    mundo(rgb("#aab6c6"), 0.27)
    foco("ventana", (-40, 45, 52), (0, 0, 0), rgb("#fff5e8"), 36000, 30)
    foco("tira", (30, 30, 34), (4, 0, 0), rgb("#dfe9ff"), 15000, 14)
    foco("frente", (6, -46, 34), (0, 0, 0), rgb("#ffd9ae"), 15000, 18)
    k = camara("PERSP", OJO, MIRA, "Y")
    k.data.sensor_fit, k.data.angle = "HORIZONTAL", ANGULO
    k.data.clip_start, k.data.clip_end = 1, 400
    k.data.dof.use_dof, k.data.dof.focus_distance, k.data.dof.aperture_fstop = True, (Vector((0, -0.5, 2.8)) - OJO).length, 0.085

    def toma(nombre):
        x = retrata()[:, :, :3]
        np.save(salida / f"{nombre}.npy", x.astype(np.float16))
        cv2.imwrite(str(salida / f"prueba-{nombre}.jpg"), (a_pantalla(1 - np.exp(-x * 1.3)) * 255).round().astype(np.uint8)[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])

    def esconde(cuales, si):
        for o in cuales:
            o.hide_render = si

    toma("arriba")
    esconde(arriba, True)
    toma("medio")
    esconde(medio, True)
    toma("abajo")
    esconde(abajo, True)
    toma("base")
    # A qué altura está cada cosa: cada objeto brilla lo que mide su z.
    t = Tela("alto")
    z = t.nodo("SeparateXYZ", {0: t.nodo("NewGeometry").outputs["Position"]}).outputs[2]
    s.view_layers[0].material_override = t.listo(t.nodo("Emission", {"Color": z, "Strength": 1.0}))
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = 24, False, 0
    k.data.dof.use_dof = False
    mundo((0, 0, 0, 1), 0)
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        o.hide_render = True
    np.save(salida / "alto.npy", retrata()[:, :, 0].astype(np.float16))


if __name__ == "__main__":
    main()
