#!/usr/bin/env python3
"""El nautilo del ambiente: medio caracol en su pie de latón, con la luz que entra por la boca y recorre las cámaras.

    caracol.py CARPETA [ESCALA] [chico] [medidas]        («medidas»: solo el .json, sin fotos)

Deja caracol.png (apagado), caracol-luz.png (todas las cámaras encendidas) y caracol.json, con el contorno de cada
cámara en la foto: hojas.py los recorta. Con «chico», el que va en la barra. Es un nautilo de verdad por dentro: una espiral logarítmica
que crece tres veces por vuelta, tabiques cóncavos hacia la boca cada 22 grados y el sifón que los cruza.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from vitrina import *  # noqa: E402,F403

W = 3.0                                      # cuánto crece en una vuelta
B = math.log(W) / TAU
RADIO = 0.98                                 # el de la boca
BOCA = math.radians(28)                      # dónde termina la concha
SALA = math.radians(128)                     # lo que ocupa la última cámara, donde vive el animal
PASO = math.radians(45 if CHICO else 22.5)   # entre tabique y tabique
CAMARAS = 10 if CHICO else 20                                # las que se encienden
ADENTRO = math.radians(560)                  # las chiquitas del centro, que nunca se encienden
PARED = 0.055 if CHICO else 0.030                                # gruesa, para que se lea en chico


def ro(a):
    return RADIO * np.exp(B * (a - BOCA))


def corte(a):
    """El centro, el medio alto y el fondo del tubo en ese ángulo (sin contar la pared)."""
    fuera, dentro = ro(a), ro(a - TAU) * (1 + PARED)
    h = (fuera - dentro) / 2
    return (fuera + dentro) / 2, h, 1.05 * h


def en_plano(r, a, z):
    return np.stack([r * np.cos(a), r * np.sin(a), z], -1)


def malla(nombre, p, material, suave=True, voltea=False):
    """Una rejilla de puntos (i, j, 3) hecha superficie."""
    n, m = p.shape[:2]
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
    k = (i * m + j).ravel()
    caras = np.stack([k, k + 1, k + m + 1, k + m], -1)
    return cosa(nombre, p.reshape(-1, 3), caras[:, ::-1] if voltea else caras, material, suave)


def nacar():
    t = Tela("nacar")
    v = t.lugar()
    onda = t.ruido(5.0, 5, 0.55, donde=v, tuerce=1.4)
    c = t.escala(onda, (0.25, rgb("#efe3d6")), (0.5, rgb("#f7efe9")), (0.75, rgb("#e6e4ea")))
    return t.listo(t.cuerpo(c, t.escala(onda, (0.3, 0.20), (0.7, 0.34)), normal=t.relieve(t.ruido(30, 4, 0.6, donde=v), 0.05, 0.004),
                            Coat_Weight=0.5, Coat_Roughness=0.10, Thin_Film_Thickness=t.escala(onda, (0.2, 330.0), (0.8, 620.0)), Thin_Film_IOR=1.45))


def canto():
    """La orilla cortada: calcita blanca, con sus capas."""
    t = Tela("canto")
    return t.listo(t.cuerpo(t.escala(t.ruido(40, 3, 0.6), (0.3, rgb("#f3e9dc")), (0.7, rgb("#fffaf3"))), 0.42, Coat_Weight=0.25, Coat_Roughness=0.2))


def afuera():
    """La cara de afuera: crema, con llamas de color teja que salen del centro."""
    t = Tela("afuera")
    s = t.nodo("SeparateXYZ", {0: t.lugar()})
    a = t.cuenta("ARCTAN2", s.outputs[1], s.outputs[0])
    raya = t.cuenta("SINE", t.cuenta("ADD", t.cuenta("MULTIPLY", a, 21.0), t.cuenta("MULTIPLY", t.ruido(3.2, 5, 0.6), 11.0)))
    c = t.mezcla(t.escala(raya, (0.45, 0.0), (0.62, 1.0)), rgb("#f1dfc4"), rgb("#a5481f"))
    return t.listo(t.cuerpo(c, 0.34, Coat_Weight=0.6, Coat_Roughness=0.12))


def concha():
    na, ca, af = nacar(), canto(), afuera()
    vuelta = (na, ca, af)
    inicio = BOCA - SALA - CAMARAS * PASO - ADENTRO
    a = np.linspace(inicio, BOCA, 900)
    s = np.linspace(0, math.pi, 49)
    A, S = np.meshgrid(a, s, indexing="ij")
    # La boca no termina derecha: se adelanta por los lados y se recoge en el lomo.
    labio = np.clip((A - (BOCA - 0.35)) / 0.35, 0, 1) ** 2 * (0.16 * np.sin(S) - 0.05 * np.cos(S))
    A = A + labio
    rm, h, d = corte(A)
    piezas = [malla("cuenco", en_plano(rm + h * np.cos(S), A, -d * np.sin(S)), na)]
    g = PARED * ro(A)
    # Por fuera solo se ve la última vuelta.
    u = a > BOCA - TAU - 0.2
    piezas.append(malla("lomo", en_plano(rm + (h + g) * np.cos(S), A, -(d + g) * np.sin(S))[u], af, voltea=True))
    # El canto cortado de la pared de afuera, de orilla a orilla, apenas redondeado.
    q = np.linspace(0, 1, 7)
    Q, A2 = np.meshgrid(q, a, indexing="ij")
    r = ro(A2) * (1 + PARED * Q)
    piezas.append(malla("canto", en_plano(r, A2, 0.30 * PARED * ro(A2) * np.sqrt(np.maximum(0, 1 - (2 * Q - 1) ** 2))), ca))
    # La capa de color, por fuera de todo: en el corte se ve como una línea a rayas, y se acaba antes de la boca.
    con = (a > BOCA - TAU - 0.1) & (a < BOCA - 1.05)
    q = np.linspace(0.66, 1.05, 5)
    Q, A3 = np.meshgrid(q, a[con], indexing="ij")
    piezas.append(malla("color", en_plano(ro(A3) * (1 + PARED * Q), A3, 0.34 * PARED * ro(A3) * np.sqrt(np.maximum(0, 1 - ((Q - 0.86) / 0.24) ** 2))), af))
    # El principio de la espiral, donde nació.
    piezas.append(coloca(bola("nacio", float(ro(inicio)) * 1.25, na, 24), (0, 0, -float(ro(inicio)) * 0.9)))
    # El labio: junta la cara de adentro con la de afuera.
    orillas = []
    for con in (0, 1):
        orillas.append(en_plano(rm[-1] + (h[-1] + con * g[-1]) * np.cos(s), A[-1], -(d[-1] + con * g[-1]) * np.sin(s)))
    piezas.append(malla("labio", np.stack(orillas), ca, suave=False))
    # Los tabiques.
    for k in range(CAMARAS + 1 + int(ADENTRO / PASO)):
        piezas += tabique(BOCA - SALA - k * PASO, vuelta)
    # El sifón, de tabique en tabique.
    b = np.linspace(inicio + 0.6, BOCA - SALA - 0.70 * PASO, 260)
    rm, h, d = corte(b)
    v = np.linspace(0, TAU, 13)
    V, Bb = np.meshgrid(v, b, indexing="ij")
    grueso = 0.034 * h * (1 + 0.35 * np.cos((b - BOCA + SALA) / PASO * TAU))
    t = Tela("sifon")
    piezas.append(malla("sifon", en_plano(rm - 0.10 * h + grueso * np.cos(V), Bb, -0.22 * d + grueso * np.sin(V)), t.listo(t.cuerpo(rgb("#ecd6bb"), 0.45))))
    return piezas


def curva(a, rho, s):
    """Hasta dónde se hunde un tabique, en ángulo: cóncavo hacia la boca, y por el lomo se adelanta."""
    return a - 0.72 * PASO * (1 - rho ** 2) + 0.18 * PASO * rho * np.cos(s)


def tabique(a, materiales):
    na, ca, _ = materiales
    rho, s = np.linspace(0, 1, 15), np.linspace(0, math.pi, 41)
    R, S = np.meshgrid(rho, s, indexing="ij")
    caras = []
    grueso = 0.030 if CHICO else 0.013
    for lado in (-1, 1):
        A = curva(a, R, S) + lado * grueso
        rm, h, d = corte(A)
        caras.append(malla("tabique", en_plano(rm + R * h * np.cos(S), A, -R * d * np.sin(S)), na))
    # Su canto cortado.
    e = np.concatenate([-rho[::-1], rho[1:]])
    q = np.linspace(-1, 1, 5)
    E, Q = np.meshgrid(e, q, indexing="ij")
    A = curva(a, np.abs(E), np.where(E < 0, math.pi, 0.0)) + Q * grueso
    rm, h, _ = corte(A)
    r = rm + E * h
    caras.append(malla("canto-tabique", en_plano(r, A, 0.006 * RADIO * np.sqrt(1 - Q ** 2) * r / RADIO), ca))
    return caras


def orilla_camara(k):
    """El contorno en el corte de la cámara k (0 es la que sigue de la boca)."""
    a1, a0 = BOCA - SALA - k * PASO, BOCA - SALA - (k + 1) * PASO
    e = np.linspace(-1, 1, 21)

    def linea(a):
        A = curva(a, np.abs(e), np.where(e < 0, math.pi, 0.0))
        rm, h, _ = corte(A)
        return en_plano(rm + e * h, A, 0 * e)
    p, q = linea(a1), linea(a0)
    lomo = np.linspace(curva(a0, 1, 0.0), curva(a1, 1, 0.0), 9)
    panza = np.linspace(curva(a1, 1, math.pi), curva(a0, 1, math.pi), 9)
    dentro = lambda x: corte(x)[0] - corte(x)[1]  # noqa: E731
    return np.concatenate([p, en_plano(ro(lomo[::-1]), lomo[::-1], 0 * lomo), q[::-1], en_plano(dentro(panza[::-1]), panza[::-1], 0 * panza)])


def orilla_sala():
    """El de la última cámara. Se sigue de largo por la boca, porque se le ve el fondo: lo que sobra cae en el aire."""
    a = np.linspace(curva(BOCA - SALA, 1, 0.0), BOCA + 1.0, 40)
    b = np.linspace(curva(BOCA - SALA, 1, math.pi), BOCA + 1.0, 40)
    e = np.linspace(-1, 1, 21)
    A = curva(BOCA - SALA, np.abs(e), np.where(e < 0, math.pi, 0.0))
    rm, h, _ = corte(A)
    m, hh, _ = corte(b)
    return np.concatenate([en_plano(rm + e * h, A, 0 * e), en_plano(ro(a), a, 0 * a), en_plano((m - hh)[::-1], b[::-1], 0 * b)])


def pie(M):
    """El pie: un disco de nogal, un poste de latón y dos garras que abrazan la orilla."""
    la, no = laton(), nogal()
    cosas = [torno("base", [(0, 0), (0.40, 0), (0.43, 0.012), (0.44, 0.03), (0.43, 0.052), (0.385, 0.066), (0.375, 0.085), (0.36, 0.095), (0, 0.095)], no),
             torno("aro", [(0.372, 0.060), (0.392, 0.066), (0.392, 0.076), (0.372, 0.082)], la)]
    fondo = Vector((-0.12, 0.20, 0.0))
    cosas.append(torno("boton", [(0, 0.09), (0.085, 0.09), (0.085, 0.105), (0.05, 0.125), (0.036, 0.15), (0, 0.15)], la))
    coloca(cosas[-1], fondo)
    nudo = Vector((-0.14, 0.20, 0.27))
    cosas.append(tubo("poste", [fondo + Vector((0, 0, 0.09)), fondo + Vector((0, 0, 0.18)), nudo], 0.030, la))
    cosas.append(coloca(bola("nudo", 0.050, la), nudo))
    for lado in (-1, 1):
        a = math.radians(-90 + 27 * lado)
        r = float(ro(a + (0 if a > BOCA - TAU else TAU))) * (1 + PARED)
        rm, h, d = (float(x) for x in corte(a))
        fuera = lambda rr, z, aa=a: M @ Vector((rr * math.cos(aa), rr * math.sin(aa), z))  # noqa: E731
        ruta = [nudo, nudo.lerp(fuera(r * 0.90, -d * 1.10), 0.5) + Vector((0, 0.03, -0.02)), fuera(r * 0.93, -d * 1.02), fuera(r * 1.02, -d * 0.62),
                fuera(r + 0.020, -d * 0.2), fuera(r + 0.024, 0.03), fuera(r - 0.01, 0.055), fuera(r - 0.055, 0.045)]
        cosas.append(tubo("garra", ruta, 0.020, la))
        cosas.append(coloca(bola("yema", 0.031, la), fuera(r - 0.055, 0.045)))
    return cosas


def main():
    destino = Path(sys.argv[1])
    escala = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    escena(ANCHO_CARACOL, ALTO_CARACOL, escala)
    piezas = concha()
    # Parado y un poco recargado, con la cara hacia nosotros y apenas vuelta hacia la caja.
    M = Matrix.Rotation(math.radians(13), 4, "Z") @ Matrix.Rotation(math.radians(90 - 24), 4, "X")
    bajo = min((M @ Vector((float(ro(a)) * (1 + PARED) * math.cos(a), float(ro(a)) * (1 + PARED) * math.sin(a), 0))).z for a in np.linspace(BOCA - TAU, BOCA, 400))
    M = Matrix.Translation((-0.165, -0.02, 0.150 - bajo)) @ M
    for o in piezas:
        o.matrix_world = M
    if not CHICO:
        pie(M)
    # La luz: una vela chiquita en cada cámara y una más grande en la sala.
    velas = []
    for k in range(CAMARAS):
        a = BOCA - SALA - (k + 0.72) * PASO
        rm, h, d = (float(x) for x in corte(a))
        velas.append(vela(M @ Vector((rm * math.cos(a), rm * math.sin(a), -0.50 * d)), 0.20 * h, (13.0 + 8.0 * (1 - k / CAMARAS)) * h * h))
    for f, fuerza in ((0.14, 1.6), (0.40, 2.6), (0.64, 2.4), (0.84, 1.2)):
        a = BOCA - SALA * (1 - f)
        rm, h, d = (float(x) for x in corte(a))
        velas.append(vela(M @ Vector((rm * math.cos(a), rm * math.sin(a), -0.55 * d)), 0.16 * h, 3.4 * fuerza * h * h))
    destino.mkdir(parents=True, exist_ok=True)
    json.dump({"ancho": ANCHO_CARACOL, "alto": ALTO_CARACOL, "escala": escala,
               "camaras": [en_foto(M, orilla_camara(k), ANCHO_CARACOL, ALTO_CARACOL) for k in range(CAMARAS)],
               "sala": en_foto(M, orilla_sala(), ANCHO_CARACOL, ALTO_CARACOL)}, open(destino / "caracol.json", "w"))
    if "medidas" in sys.argv:
        return
    for nombre, prendidas in (("caracol", False), ("caracol-luz", True)):
        for v in velas:
            v.hide_render = not prendidas
        guarda(destino / f"{nombre}.png")


main()
