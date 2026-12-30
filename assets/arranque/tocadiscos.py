#!/usr/bin/env python3
"""El tocadiscos del arranque y de la bienvenida, modelado y con luz de verdad.

Es el de andromedaphantom.com, vuelto a hacer para el sistema: el mismo mueble, plato, brazo en S y disco con el emblema, y las teclas del lado derecho, donde sí caben.

    BPY=CARPETA python3.13 -I assets/arranque/tocadiscos.py SALIDA prueba ANCHO    todo junto, para verlo
    BPY=CARPETA python3.13 -I assets/arranque/tocadiscos.py SALIDA capas ANCHO     lo que usa armar.py

Una unidad es la décima parte del ancho del mueble. El centro del mueble es el origen y z = 0 es su
cara de arriba. Antes hay que dibujar la cara del disco: cara.py SALIDA/cara.png.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math
import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "fondos/modelos"))

from comun import *  # noqa: E402,F403

RAIZ = AQUI.parents[1]
LETRAS = RAIZ / "system_files/usr/share/fonts/andromeda"

ANCHO, HONDO, GRUESO = 10.0, 7.6, 0.86           # el mueble
PLATO, DISCO = 3.30, 3.05                        # radios
CX, CY = -1.25, 0.0                              # el centro del plato
SURCO = 0.500                                    # la altura de la cara del disco
PX, PY, EJE = 3.95, 2.45, 0.760                  # el pivote del brazo y su altura
BRAZO = 5.55                                     # del pivote a la aguja
DESCANSA, TOCA = 0.415, 0.637                    # el ángulo del brazo dormido y sonando
AGUJA = (0.1275, 5.572)                          # dónde queda la aguja, desde el pivote: a un lado y al frente
ALZA = 0.075                                     # cuánto se levanta para moverse
PROPIA, HUECO = 0.55, 0.62                       # la luz propia del emblema y lo oscuro entre canción y canción

# La cámara: el mismo punto de vista de la página.
DISTANCIA, SUBE, LADEA = 25.0, math.radians(54.0), math.radians(-7.5)
PUNTOS = 67.0                                    # puntos por unidad en el centro, con el lienzo sencillo
LIENZO, CORRE = (760, 580), (21.5, -5.5)         # el lienzo sencillo y cuánto se recorre la vista
MIRA = Vector((0.0, -0.12, -0.10))
OJO = MIRA + DISTANCIA * Vector((math.sin(LADEA) * math.cos(SUBE), -math.cos(LADEA) * math.cos(SUBE), math.sin(SUBE)))

# Las estrellas de Andrómeda: ascensión recta en horas y declinación en grados.
ESTRELLAS = {"alpheratz": (0.140, 29.09, 1.0), "delta": (0.655, 30.86, 0.62), "mirach": (1.162, 35.62, 1.0), "almach": (2.065, 42.33, 0.95),
             "pi": (0.615, 33.72, 0.5), "mu": (0.946, 38.50, 0.55), "nu": (0.830, 41.08, 0.5), "m31": (0.712, 41.27, 0.0)}
LINEAS = [("alpheratz", "delta"), ("delta", "mirach"), ("mirach", "almach"), ("alpheratz", "pi"), ("mirach", "mu"), ("mu", "nu")]


# ── Materiales ───────────────────────────────────────────────────────────────

def laca():
    """Laca negra con una nebulosa y polvo de estrellas adentro, bajo una capa de barniz."""
    t = Tela("laca")
    v = t.lugar()
    grande = t.ruido(0.34, 6, 0.62, donde=v, tuerce=1.1)
    otra = t.ruido(0.27, 5, 0.6, donde=t.lugar(v, mueve=(7.3, 2.1, 0)), tuerce=0.8)
    c = t.escala(grande, (0.34, rgb("#0a0718")), (0.50, rgb("#24125a")), (0.63, rgb("#5426ac")), (0.78, rgb("#8a4af0")))
    azul = t.escala(otra, (0.48, (0, 0, 0, 1)), (0.70, rgb("#12709a")))
    c = t.mezcla(1.0, c, azul, "ADD")
    rosa = t.escala(t.ruido(0.30, 5, 0.6, donde=t.lugar(v, mueve=(-3.1, 9.4, 0)), tuerce=1.0), (0.55, (0, 0, 0, 1)), (0.78, rgb("#a83284")))
    c = t.mezcla(1.0, c, rosa, "ADD")
    # El polvo: motas de tres tamaños, cada una con su color.
    for escala, radio, cuantas, fuerza in ((3.2, 0.055, 0.55, 1.0), (6.5, 0.085, 0.50, 0.80), (14.0, 0.14, 0.45, 0.45)):
        voro = t.nodo("TexVoronoi", {"Vector": v, "Scale": escala})
        suerte = t.nodo("SeparateColor", {0: voro.outputs["Color"]})
        mota = t.cuenta("MULTIPLY", t.escala(voro.outputs["Distance"], (0.0, 1.0), (radio, 0.0), tipo="EASE"), t.escala(suerte.outputs[0], (cuantas, 0.0), (1.0, 1.0)))
        tinte = t.escala(suerte.outputs[1], (0.0, rgb("#ffffff")), (0.45, rgb("#dcd4ff")), (0.70, rgb("#8fe6ff")), (0.88, rgb("#ffb8dc")), tipo="CONSTANT")
        c = t.mezcla(t.cuenta("MULTIPLY", mota, fuerza), c, tinte)
    return t.listo(t.cuerpo(c, 0.42, 0.15, Specular_IOR_Level=0.3, Coat_Weight=1.0, Coat_Roughness=0.035, Coat_IOR=1.55))


def cepillado(nombre, hexa, aspera=(0.26, 0.40), estira=(0.6, 60, 60), relieve=0.10, aniso=0.0):
    """Metal cepillado en una dirección."""
    t = Tela(nombre)
    r = t.ruido(3.2, 6, 0.75, estira=estira)
    c = t.mezcla(0.35, rgb(hexa), t.escala(r, (0.3, 0.55), (0.7, 1.0)), "MULTIPLY")
    return t.listo(t.cuerpo(c, t.escala(r, (0.3, aspera[0]), (0.75, aspera[1])), 1.0, normal=t.relieve(r, relieve, 0.004), Anisotropic=aniso))


def torneado(nombre, hexa, aspera=(0.13, 0.26), centro=(0, 0), fuerza=0.05):
    """Aluminio torneado: marcas en círculos, así que brilla en cuñas."""
    t = Tela(nombre)
    s = t.nodo("SeparateXYZ", {0: t.lugar()})
    x, y = t.cuenta("SUBTRACT", s.outputs[0], centro[0]), t.cuenta("SUBTRACT", s.outputs[1], centro[1])
    r = t.cuenta("SQRT", t.cuenta("ADD", t.cuenta("MULTIPLY", x, x), t.cuenta("MULTIPLY", y, y)))
    marcas = t.ruido(38, 5, 0.8, donde=t.nodo("CombineXYZ", {0: r, 1: t.cuenta("MULTIPLY", s.outputs[2], 1.0)}))
    return t.listo(t.cuerpo(rgb(hexa), t.escala(marcas, (0.3, aspera[0]), (0.72, aspera[1])), 1.0, normal=t.relieve(marcas, fuerza, 0.004),
                            Anisotropic=0.75, Anisotropic_Rotation=0.25, Tangent=t.nodo("Tangent", direction_type="RADIAL", axis="Z")))


def liso(nombre, hexa, aspera, metal=1.0, **mas):
    t = Tela(nombre)
    r = t.ruido(5, 5, 0.65)
    return t.listo(t.cuerpo(rgb(hexa), t.escala(r, (0.3, aspera * 0.8), (0.75, aspera * 1.25)), metal, **mas))


def vinil(cara=None, blanco=None):
    """El disco: surcos que solo se ven en cómo brillan, y los huecos entre canción y canción."""
    t = Tela("vinil")
    s = t.nodo("SeparateXYZ", {0: t.lugar()})
    r = t.cuenta("SQRT", t.cuenta("ADD", t.cuenta("MULTIPLY", s.outputs[0], s.outputs[0]), t.cuenta("MULTIPLY", s.outputs[1], s.outputs[1])))
    en = t.nodo("CombineXYZ", {0: r})
    fuerte = t.mezcla(0.5, t.ruido(9, 2, 0.5, donde=en), t.ruido(75, 3, 0.7, donde=en))
    huecos = []
    for x in (0.172, 0.370, 0.495, 0.620, 0.745, 0.870):
        huecos += [(x - 0.0050, 0.0), (x - 0.0030, 1.0), (x + 0.0030, 1.0), (x + 0.0050, 0.0)]
    en_disco = t.cuenta("DIVIDE", r, DISCO)
    oscuro = t.escala(en_disco, *huecos)
    hueco = t.cuenta("MAXIMUM", oscuro, t.escala(en_disco, (0.165, 1.0), (0.172, 0.0), (0.955, 0.0), (0.968, 1.0)))
    aspera = t.mezcla(hueco, t.escala(fuerte, (0.35, 0.26), (0.65, 0.40)), (0.12, 0.12, 0.12, 1))
    aniso = t.mezcla(hueco, (0.985, 0.985, 0.985, 1), (0.0, 0.0, 0.0, 1))
    color, propia = blanco or rgb("#030207"), 0.0
    if cara:
        i = t.nodo("TexImage", {"Vector": t.lugar(None, (0.5 / DISCO, 0.5 / DISCO, 1), mueve=(0.5, 0.5, 0))}, interpolation="Cubic")
        i.image = bpy.data.images.load(str(cara))
        color, propia = t.mezcla(t.cuenta("MULTIPLY", oscuro, HUECO), i.outputs[0], (0, 0, 0, 1)), PROPIA
    return t.listo(t.cuerpo(color, aspera, 0.0, Specular_IOR_Level=0.42, Anisotropic=aniso, Anisotropic_Rotation=0.25, Tangent=t.nodo("Tangent", direction_type="RADIAL", axis="Z"),
                            Emission_Color=color, Emission_Strength=propia))


# ── Luces ────────────────────────────────────────────────────────────────────

def panel(nombre, lugar, mira, ancho, alto, color, fuerza, suave=0.40):
    """Un difusor de estudio: se apaga hacia las orillas, así que en la laca se refleja sin filo."""
    t = Tela(nombre)
    s = t.nodo("SeparateXYZ", {0: t.nodo("TexCoord").outputs["Generated"]})
    f = 1.0
    for i in (0, 1):
        orilla = t.cuenta("SUBTRACT", 0.5, t.cuenta("ABSOLUTE", t.cuenta("SUBTRACT", s.outputs[i], 0.5)))
        f = t.cuenta("MULTIPLY", f, t.escala(orilla, (0.0, 0.0), (suave, 1.0), tipo="EASE"))
    m = t.listo(t.nodo("Emission", {"Color": color, "Strength": t.cuenta("MULTIPLY", f, fuerza)}))
    x, y = ancho / 2, alto / 2
    o = cosa(nombre, [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], [(0, 1, 2, 3)], m)
    o.location, o.rotation_mode = lugar, "QUATERNION"
    o.rotation_quaternion = (Vector(mira) - Vector(lugar)).to_track_quat("Z", "Y")
    o.visible_camera = False
    return o


def rendija(nombre, lugar, mira, ancho, alto, color, fuerza):
    """Una lámpara rectangular. A quien no alumbra no le tapa nada, como sí haría un difusor."""
    o = foco(nombre, lugar, mira, color, fuerza, ancho, "RECTANGLE")
    o.data.size_y = alto
    return o


def reparte(luces, cosas, incluye):
    """Que esas luces solo le den a esas cosas, o a todo menos a ellas."""
    for l in luces:
        c = bpy.data.collections.new("alumbra " + l.name)
        for o in cosas:
            c.objects.link(o)
        for q in c.collection_objects:
            q.light_linking.link_state = "INCLUDE" if incluye else "EXCLUDE"
        l.light_linking.receiver_collection = c


# ── Piezas ───────────────────────────────────────────────────────────────────

def redondo(x, y, r, n=16):
    """Un rectángulo de medios lados x, y con esquinas redondas."""
    return [(cx * (x - r) + r * math.cos(a), cy * (y - r) + r * math.sin(a))
            for cx, cy, de in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in np.radians(np.linspace(de, de + 90, n))]


def letrero(texto, x, y, z, alto, m, letra="Syncopate-Bold.ttf", aire=1.0, gira=0.0):
    """Letras impresas, centradas de verdad: por lo que miden y no por su renglón."""
    c = bpy.data.curves.new(texto, "FONT")
    c.body, c.font, c.size, c.extrude, c.align_x, c.space_character = texto, bpy.data.fonts.load(str(LETRAS / letra)), 1.0, 0.0, "LEFT", aire
    c.materials.append(m)
    o = bpy.data.objects.new("letra " + texto, c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    puntos = np.array([tuple(p) for p in o.bound_box])
    (x0, y0), (x1, y1) = puntos.min(0)[:2], puntos.max(0)[:2]
    k = alto / (y1 - y0)
    medio = Vector((-(x0 + x1) / 2 * k, -(y0 + y1) / 2 * k, 0))
    medio.rotate(Matrix.Rotation(gira, 3, "Z"))
    coloca(o, (x + medio.x, y + medio.y, z), (0, 0, gira), k)
    return o


def placa(nombre, x, y, z, ancho, hondo, alto, radio, m, bisel=0.03, pasos=4):
    """Una pieza de esquinas redondas apoyada en z."""
    o = extruye(nombre, [redondo(ancho / 2 - bisel, hondo / 2 - bisel, max(0.004, radio - bisel))], alto, m, bisel, pasos, z)
    o.location.x, o.location.y = x, y
    return o


def tornillo(nombre, x, y, z, r, m, gira=0.4):
    coloca(torno(nombre, [(0, 0), (r, 0), (r, 0.012), (r * 0.86, 0.028), (r * 0.30, 0.030), (r * 0.28, 0.008), (0, 0.008)], m, 6 if r < 0.05 else 40), (x, y, z), (0, 0, gira))


def puntitos(m):
    """Los del estroboscopio: cuatro hileras de botoncitos en el canto del plato."""
    v, c = [], []
    for hilera, cuantos in enumerate((150, 158, 166, 174)):
        z = SURCO - 0.335 + hilera * 0.072
        for i in range(cuantos):
            a, base = TAU * (i + 0.5 * (hilera % 2)) / cuantos, len(v)
            e, lado = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
            centro = e * (PLATO - 0.004) + np.array((0, 0, z))
            for r, sale in ((0.034, 0.0), (0.027, 0.016)):
                for j in range(10):
                    b = TAU * j / 10
                    v.append(centro + lado * r * math.cos(b) * 1.25 + np.array((0, 0, r * math.sin(b))) + e * sale)
            v.append(centro + e * 0.022)
            for j in range(10):
                k = (j + 1) % 10
                c += [(base + j, base + k, base + 10 + k, base + 10 + j), (base + 10 + j, base + 10 + k, base + 20)]
    o = cosa("puntitos", v, c, m, True)
    o.location = (CX, CY, 0)
    return o


def constelacion(plata, luz):
    """Andrómeda, incrustada en la esquina que quedó libre. M31 es una luz."""
    ar0, dec0, z = 1.02, 35.6, 0.0142
    p = {k: np.array((-(a - ar0) * 15 * math.cos(math.radians(d)), d - dec0)) for k, (a, d, _) in ESTRELLAS.items()}
    g = math.radians(-15)
    gira = np.array(((math.cos(g), -math.sin(g)), (math.sin(g), math.cos(g))))
    p = {k: gira @ q * 0.0440 + np.array((-3.86, -2.95)) for k, q in p.items()}
    p["m31"] = p["nu"] + (p["m31"] - p["nu"]) * 1.9          # en el cielo casi se toca con ν: aquí se aparta un poco
    for a, b in LINEAS:
        u = (p[b] - p[a]) / np.linalg.norm(p[b] - p[a])
        n, q, r = np.array((-u[1], u[0])) * 0.0085, p[a] + u * 0.078, p[b] - u * 0.078
        cosa("raya", [(*(q + n), z), (*(q - n), z), (*(r - n), z), (*(r + n), z)], [(0, 1, 2, 3)], plata)
    for k, (_, _, brillo) in ESTRELLAS.items():
        x, y = p[k]
        if k == "m31":
            coloca(bola("galaxia", 0.030, luz, 24), (x, y, z), (0, 0, math.radians(20)), (1.7, 0.8, 0.5))
        else:
            r = 0.022 + 0.024 * brillo
            coloca(torno("estrella", [(0, 0), (r, 0), (r * 0.9, 0.008), (0, 0.012)], plata, 32), (x, y, z))


def brazo(plata, cromo, seda, negro, violeta, cian):
    """El brazo entero, acostado sobre su eje: adelante es −y. Devuelve de qué cuelga."""
    eje = bpy.data.objects.new("eje", None)
    bpy.context.scene.collection.objects.link(eje)
    antes = set(bpy.data.objects)

    def en(lado, frente, alto=0.0):
        return (lado, -frente, alto)

    curva = []
    for a, b, c, d in ((( 0, 2.0), (0, 3.05), (0.62, 3.2), (0.44, 4.3)),):
        for i in range(1, 25):
            s = i / 24
            q = [(1 - s) ** 3 * a[k] + 3 * s * (1 - s) ** 2 * b[k] + 3 * s * s * (1 - s) * c[k] + s ** 3 * d[k] for k in (0, 1)]
            curva.append(en(*q))
    tubo("brazo", [en(0, -0.30), en(0, 0.4), en(0, 1.2), en(0, 2.0), *curva, en(0.395, 4.48), en(0.375, 4.62)], 0.066, seda, seccion=12)
    palo("brazo", en(0, -1.42), en(0, -0.20), 0.082, plata, 40)
    # El cojinete: dos quijadas, su eje y el bloque del centro
    for s in (-1, 1):
        placa("brazo", s * 0.225, 0, -0.25, 0.10, 0.46, 0.44, 0.045, plata, 0.018)
        bisela(palo("brazo", (s * 0.27, 0, 0), (s * 0.315, 0, 0), 0.075, cromo, 32), 0.008, 2)
    palo("brazo", (-0.24, 0, 0), (0.24, 0, 0), 0.055, cromo, 24)
    bisela(caja("brazo", (0.25, 0.34, 0.25), violeta), 0.03, 3)
    # El contrapeso, con su aro graduado
    peso = [(0, -0.35), (0.27, -0.35), (0.335, -0.30), (0.335, -0.10), (0.318, -0.085), (0.318, -0.045), (0.335, -0.03), (0.335, 0.20), (0.0, 0.20)]
    o = torno("brazo", peso, violeta, 96)
    coloca(o, en(0, -1.06), (math.pi / 2, 0, 0))
    bisela(o, 0.012, 2)
    o = torno("brazo", [(0, 0.20), (0.345, 0.20), (0.345, 0.335), (0.31, 0.365), (0, 0.365)], plata, 96)
    coloca(o, en(0, -1.06), (math.pi / 2, 0, 0))
    bisela(o, 0.010, 2)
    for i in range(40):
        a = TAU * i / 40
        largo = 0.085 if i % 5 == 0 else 0.045
        coloca(caja("brazo", (0.010, largo, 0.006), negro), (0.3455 * math.sin(a), 1.06 - 0.215 - largo / 2, 0.3455 * math.cos(a)), (0, a, 0))
    for i in range(56):
        a = TAU * i / 56
        coloca(caja("brazo", (0.018, 0.17, 0.014), violeta, 0.004, 1), (0.335 * math.sin(a), 1.06 + 0.20, 0.335 * math.cos(a)), (0, a, 0))
    # La cabeza: casquillo, portacápsula con sus tornillos, la cápsula, la aguja y su levantadedos
    cabeza = bpy.data.objects.new("cabeza", None)
    bpy.context.scene.collection.objects.link(cabeza)
    cabeza.location, cabeza.rotation_euler = en(0.365, 4.58), (0, 0, -0.235)
    dentro = set(bpy.data.objects)
    bisela(palo("brazo", en(0, -0.06), en(0, 0.13), 0.112, plata, 48), 0.014, 2)
    placa("brazo", 0, -0.60, -0.035, 0.44, 0.98, 0.095, 0.10, seda, 0.028)
    for s in (-1, 1):
        placa("brazo", s * 0.115, -0.62, 0.0575, 0.050, 0.44, 0.006, 0.024, negro, 0.002, 1)
        tornillo("brazo", s * 0.115, -0.66, 0.058, 0.048, cromo)
    placa("brazo", 0, -0.70, -0.215, 0.33, 0.52, 0.18, 0.05, negro, 0.02)
    placa("brazo", 0, -0.90, -0.235, 0.25, 0.20, 0.15, 0.04, cian, 0.018)
    palo("brazo", en(0, 0.93, -0.215), en(0, 1.02, -0.258), 0.012, cromo, 12, 0.007)
    tubo("brazo", [en(0.20, 0.78, 0.010), en(0.34, 0.80, 0.015), en(0.47, 0.84, 0.045), en(0.56, 0.90, 0.110), en(0.585, 0.94, 0.165)], 0.026, seda, seccion=8)
    for o in set(bpy.data.objects) - dentro:
        o.parent = cabeza
    for o in set(bpy.data.objects) - antes:
        if o.parent is None:
            o.parent = eje
    eje.location = (PX, PY, EJE)
    return eje


def gira_brazo(eje, angulo, alza=0.0):
    eje.rotation_euler = (-alza, 0, -angulo)          # primero se levanta y luego gira


def escena(cara=None):
    plata, cromo = torneado("aluminio", "#d3d3e2"), liso("cromo", "#e4e6f0", 0.075)
    negro = liso("negro", "#0a090f", 0.45, 0.0)
    violeta = cepillado("anodizado", "#2a1c55", (0.22, 0.34), (40, 1.5, 40), 0.06)
    marco = cepillado("marco", "#1d1738", (0.24, 0.40), (0.5, 46, 46), 0.10)
    tecla = cepillado("tecla", "#c9c8dc", (0.24, 0.36), (0.7, 60, 60), 0.10)
    t = Tela("tinta")
    tinta = t.listo(t.cuerpo(rgb("#0c0918"), 0.6))
    t = Tela("claro")
    claro = t.listo(t.cuerpo(rgb("#d9d4f2"), 0.55))
    cian, luz_cian = brilla("cian", rgb("#2fd9f0"), 1.7), brilla("led", rgb("#3fe6ff"), 9.0)
    rubi = brilla("lampara", rgb("#ff5a34"), 34.0)

    # ── El mueble: un marco de metal, un filete y la laca ──
    placa("mueble", 0, 0, -GRUESO, ANCHO, HONDO, GRUESO, 0.52, marco, 0.085, 6)
    o = extruye("filete", [redondo(ANCHO / 2 - 0.235, HONDO / 2 - 0.235, 0.330), redondo(ANCHO / 2 - 0.275, HONDO / 2 - 0.275, 0.300)[::-1]], 0.030, cromo, 0.006, 2, -0.006)
    placa("cara", 0, 0, -0.030, ANCHO - 0.56, HONDO - 0.56, 0.044, 0.300, laca(), 0.012, 3)
    z = 0.014
    for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        coloca(torno("pata", [(0, -0.36), (0.42, -0.36), (0.46, -0.31), (0.42, 0), (0, 0)], negro, 48), (a * 4.1, b * 3.0, -GRUESO))

    # ── El plato, sus puntos y el disco ──
    t = Tela("pozo")
    coloca(torno("pozo", [(0, 0.004), (PLATO + 0.085, 0.004), (PLATO + 0.115, 0.0)], t.listo(t.cuerpo(rgb("#040308"), 0.6, Specular_IOR_Level=0.12)), 200, False), (CX, CY, z))
    s = SURCO
    perfil = [(0, s - 0.44), (PLATO - 0.09, s - 0.44), (PLATO - 0.03, s - 0.425), (PLATO, s - 0.395), (PLATO, s - 0.075), (PLATO + 0.012, s - 0.060), (PLATO + 0.012, s - 0.030),
              (PLATO - 0.020, s - 0.006), (PLATO - 0.075, s + 0.004), (PLATO - 0.165, s + 0.004), (PLATO - 0.195, s - 0.010), (PLATO - 0.200, s - 0.055), (0, s - 0.055)]
    o = coloca(torno("plato", perfil, plata, 256, False), (CX, CY, 0))
    bisela(o, 0.007, 3, 12)
    puntitos(liso("puntito", "#f1eefb", 0.22, 0.25))
    disco = torno("disco", [(0, s - 0.055), (DISCO - 0.022, s - 0.055), (DISCO, s - 0.040), (DISCO, s - 0.014), (DISCO - 0.022, s), (0, s)], vinil(cara), 300, False)
    disco.location = (CX, CY, 0)
    coloca(torno("espiga", [(0.074, 0), (0.074, 0.185), (0.062, 0.222), (0.034, 0.246), (0, 0.252)], cromo, 40), (CX, CY, s))

    # ── El pie del brazo ──
    pie = [(0, 0), (0.72, 0), (0.735, 0.03), (0.715, 0.105), (0.62, 0.135), (0.595, 0.30), (0.555, 0.345), (0.47, 0.350), (0.455, 0.335), (0, 0.335)]
    o = coloca(torno("pie", pie, plata, 128, False), (PX, PY, z))
    bisela(o, 0.010, 3, 14)
    for i in range(72):
        a = TAU * i / 72
        coloca(caja("raya pie", (0.034 if i % 6 else 0.060, 0.009, 0.004), tinta), (PX + 0.665 * math.cos(a), PY + 0.665 * math.sin(a), z + 0.1235), (0, math.radians(17), a))
    bisela(coloca(torno("pie", [(0, 0.335), (0.44, 0.335), (0.44, 0.42), (0.40, 0.45), (0.17, 0.455), (0.17, 0.53), (0, 0.53)], violeta, 96, False), (PX, PY, z)), 0.012, 2, 14)
    # La palanca que lo sube y la perilla que lo compensa
    tubo("palanca", [(PX + 0.50, PY - 0.42, z + 0.10), (PX + 0.62, PY - 0.52, z + 0.24), (PX + 0.70, PY - 0.70, z + 0.33), (PX + 0.72, PY - 0.92, z + 0.36)], 0.028, cromo, seccion=8)
    coloca(bola("palanca", 0.062, negro, 32), (PX + 0.72, PY - 0.95, z + 0.363))

    # ── Donde duerme el brazo ──
    dx, dy = PX - math.sin(DESCANSA) * 2.32, PY - math.cos(DESCANSA) * 2.32
    o = coloca(torno("poste", [(0, 0), (0.165, 0), (0.165, 0.03), (0.13, 0.065), (0.075, 0.10), (0.062, 0.48), (0.085, 0.52), (0.085, 0.56), (0, 0.57)], plata, 64, False), (dx, dy, z))
    bisela(o, 0.006, 2, 14)
    lado, frente = np.array((math.cos(DESCANSA), -math.sin(DESCANSA))), np.array((-math.sin(DESCANSA), -math.cos(DESCANSA)))
    for q in (-1, 1):
        o = caja("poste", (0.050, 0.17, 0.20), negro, 0.014, 2)
        coloca(o, (dx + lado[0] * q * 0.105, dy + lado[1] * q * 0.105, EJE + 0.005), (0, 0, -DESCANSA))
    coloca(caja("poste", (0.26, 0.17, 0.06), negro, 0.014, 2), (dx, dy, EJE - 0.115), (0, 0, -DESCANSA))

    # ── La velocidad, a la derecha ──
    fx, fy = 4.17, -0.42
    placa("carril", fx, fy, z - 0.004, 0.56, 2.72, 0.016, 0.10, marco, 0.006, 2)
    placa("carril", fx, fy, z + 0.008, 0.115, 2.46, 0.008, 0.055, negro, 0.003, 1)
    for i in range(-8, 9):
        for q in (-1, 1):
            largo = 0.105 if i % 4 == 0 else 0.060
            coloca(caja("raya", (largo, 0.013, 0.004), claro), (fx + q * (0.085 + largo / 2), fy + i * 0.137, z + 0.0125))
    placa("perilla", fx, fy, z + 0.030, 0.47, 0.30, 0.150, 0.055, tecla, 0.030)
    placa("perilla", fx, fy, z + 0.1795, 0.47 - 0.06, 0.022, 0.003, 0.010, tinta, 0.001, 1)
    placa("perilla", fx, fy, z + 0.012, 0.09, 0.16, 0.05, 0.02, negro, 0.004, 1)

    # ── Arrancar, 33 y 45: abajo a la derecha, con aire entre ellas ──
    ax, ay = 4.04, -2.86
    placa("tecla marco", ax, ay, z - 0.004, 1.10, 1.04, 0.050, 0.13, negro, 0.016, 2)
    placa("tecla", ax, ay, z + 0.030, 0.93, 0.87, 0.150, 0.085, tecla, 0.034, 5)
    letrero("START", ax, ay + 0.110, z + 0.1815, 0.112, tinta)
    letrero("STOP", ax, ay - 0.110, z + 0.1815, 0.112, tinta)
    for x, numero, puesta in ((2.62, "45", False), (1.92, "33", True)):
        placa("tecla marco", x, ay - 0.30, z - 0.004, 0.60, 0.42, 0.040, 0.075, negro, 0.012, 2)
        placa("tecla", x, ay - 0.30, z + 0.022, 0.50, 0.32, 0.105 if puesta else 0.135, 0.050, tecla if not puesta else violeta, 0.024, 4)
        letrero(numero, x, ay - 0.30, z + (0.1290 if puesta else 0.1590), 0.132, luz_cian if puesta else tinta)
    coloca(torno("led", [(0, 0), (0.078, 0), (0.078, 0.014), (0.060, 0.022), (0.055, 0.010), (0, 0.010)], cromo, 40), (3.18, ay - 0.30, z))
    coloca(bola("led", 0.046, luz_cian, 24), (3.18, ay - 0.30, z + 0.012))

    # ── La lámpara del estroboscopio: su ventana mira al canto del plato, y de ahí sale la luz ──
    a = math.radians(-57)
    lx, ly = CX + 3.735 * math.cos(a), CY + 3.735 * math.sin(a)
    o = coloca(torno("lampara", [(0, 0), (0.225, 0), (0.225, 0.035), (0.195, 0.055), (0.195, 0.115), (0.180, 0.120), (0.180, 0.345), (0.195, 0.350), (0.195, 0.515), (0.165, 0.555), (0, 0.560)], plata, 72, False), (lx, ly, z))
    bisela(o, 0.007, 2, 14)
    hacia = math.atan2(CY - ly, CX - lx) + math.radians(26)
    ventana = torno("ventana", [(0.187, 0.130), (0.189, 0.150), (0.189, 0.315), (0.187, 0.335)], rubi, 40, True, math.radians(150))
    coloca(ventana, (lx, ly, z), (0, 0, hacia - math.radians(75)))
    for q in (0, math.pi):
        coloca(caja("lampara", (0.05, 0.03, 0.23), plata, 0.006, 1), (lx + 0.175 * math.cos(hacia - math.pi / 2 + q), ly + 0.175 * math.sin(hacia - math.pi / 2 + q), z + 0.232), (0, 0, hacia))

    # ── Las dos esquinas de la izquierda ──
    qx, qy = -4.05, 2.86
    coloca(torno("hueco", [(0, 0.003), (0.455, 0.003), (0.470, 0.0)], negro, 96, False), (qx, qy, z))
    o = coloca(torno("centro 45", [(0.082, 0.02), (0.41, 0.02), (0.425, 0.05), (0.425, 0.105), (0.39, 0.135), (0.27, 0.140), (0.255, 0.165), (0.12, 0.170), (0.082, 0.150), (0.082, 0.02)], plata, 128, False), (qx, qy, z))
    bisela(o, 0.007, 3, 12)
    t = Tela("incrustada")
    constelacion(t.listo(t.cuerpo(rgb("#cfc9ee"), 0.42, 0.0, Emission_Color=rgb("#b9b0ee"), Emission_Strength=0.16)), luz_cian)

    # ── La luz: para el mueble, difusores de estudio; para el disco, dos rendijas que dibujan sus cuñas ──
    eje = brazo(plata, cromo, liso("seda", "#d9dcf0", 0.24), negro, violeta, liso("punta", "#14b8d4", 0.35, 0.0))
    todas = [panel("atras", (1.0, 17.0, 13.5), (0, 0, 0), 26, 9, rgb("#8a78ff"), 2.6, 0.5),
             panel("ventanal", (-12.5, 4.5, 11.0), (-1.0, 0, 0), 7, 9, rgb("#f2eeff"), 13.0),
             panel("canto", (13.5, 1.0, 6.0), (2.0, -0.5, 0), 4, 9, rgb("#59dcff"), 9.0),
             panel("frente", (-3.0, -15.0, 3.2), (0, -3.8, -0.4), 16, 5, rgb("#b48cff"), 2.6),
             panel("abajo", (-1.5, -11.0, -13.0), (0, -3.8, -0.4), 24, 9, rgb("#7a5cf5"), 1.7, 0.5),
             panel("rosa", (-13.0, -9.0, 5.0), (-3, -2, 0), 5, 5, rgb("#ff8fd0"), 4.0)]
    suyas = [rendija("cuna", (-9.0, 13.5, 8.2), (CX, CY, SURCO), 0.9, 5.0, rgb("#d6cbff"), 1900.0),
             rendija("cuna cian", (12.0, 6.5, 8.0), (CX, CY, SURCO), 1.0, 4.0, rgb("#74d6ff"), 260.0)]
    # El metal lleva la suya, blanca, para que el aro del plato y el brazo brillen sin aclarar la laca.
    metal = [o for o in bpy.data.objects if o.name.split(".")[0] in ("plato", "pie", "brazo", "poste", "lampara", "centro 45", "tecla", "perilla", "filete")]
    brillos = [rendija("aro", (-2.0, 13.0, 15.0), (CX, CY, 0), 11, 3.4, rgb("#f3efff"), 900.0)]
    reparte(todas, [disco], False)
    reparte(suyas, [disco], True)
    reparte(brillos, metal, True)
    return disco, eje


def cielo():
    """Lo que se refleja: arriba violeta, abajo casi negro."""
    w = mundo((0, 0, 0, 1), 1.0)
    a = w.node_tree
    c = a.nodes.new("ShaderNodeTexCoord")
    s = a.nodes.new("ShaderNodeSeparateXYZ")
    r = a.nodes.new("ShaderNodeValToRGB")
    a.links.new(c.outputs["Generated"], s.inputs[0])
    a.links.new(s.outputs[2], r.inputs[0])
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.0, rgb("#050309")
    e[1].position, e[1].color = 1.0, rgb("#4a3a86")
    m = e.new(0.45)
    m.color = rgb("#17102f")
    a.links.new(r.outputs[0], a.nodes["Background"].inputs[0])


def enfoca(ancho, muestras):
    """La cámara, con el lienzo del tamaño que se pida: solo cambia cuántos puntos tiene."""
    s = empezar(ancho, round(ancho * LIENZO[1] / LIENZO[0]), muestras, transparente=True)
    c = camara("PERSP", OJO, MIRA, "Y")
    c.data.sensor_fit = "HORIZONTAL"
    c.data.angle = 2 * math.atan(LIENZO[0] / 2 / (PUNTOS * DISTANCIA))
    c.data.shift_x, c.data.shift_y = CORRE[0] / LIENZO[0], CORRE[1] / LIENZO[0]
    return s


def plano(z):
    """De las medidas del modelo, a la altura z, a puntos del lienzo sencillo: una matriz de 3 × 3."""
    from bpy_extras.object_utils import world_to_camera_view
    s = bpy.context.scene
    lados, filas = [(-5, -4), (5, -4), (5, 4), (-5, 4)], []
    for x, y in lados:
        q = world_to_camera_view(s, s.camera, Vector((x, y, z)))
        u, v = q.x * LIENZO[0], (1 - q.y) * LIENZO[1]
        filas += [[x, y, 1, 0, 0, 0, -u * x, -u * y, u], [0, 0, 0, x, y, 1, -v * x, -v * y, v]]
    filas = np.array(filas)
    return np.append(np.linalg.solve(filas[:, :8], filas[:, 8]), 1.0).reshape(3, 3)


def recorta(caja):
    """Que solo saque ese pedazo del lienzo (izquierda, arriba, derecha, abajo; de 0 a 1)."""
    r = bpy.context.scene.render
    r.use_border, r.use_crop_to_border = caja is not None, False
    if caja:
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = caja[0], caja[2], 1 - caja[3], 1 - caja[1]


def capas(salida, disco, eje):
    """Lo que arma armar.py: el mueble, cuánta luz le llega a la cara, el brazo y su sombra, por separado.

    La sombra va dos veces, con el brazo dormido y sonando: ahí también le tapa luz al disco. Con SOLO=sonando,tapada
    se sacan nada más esas."""
    import json
    solo = [n for n in os.environ.get("SOLO", "").split(",") if n]
    del_brazo = [o for o in bpy.data.objects if o.type != "EMPTY" and o.name.split(".")[0] == "brazo"]
    lo_demas = [o for o in bpy.data.objects if o.type in ("MESH", "CURVE", "FONT") and o not in del_brazo]
    seven = {o: o.visible_camera for o in lo_demas}

    def pinta(color):
        disco.data.materials[0] = vinil(None, color)

    def guarda(nombre, caja=None):
        if solo and nombre not in solo:
            return
        recorta(caja)
        np.save(salida / (nombre + ".npy"), retrata().astype(np.float16))
        print("lista", nombre, flush=True)

    # El centro del plano del brazo y el del disco, para moverlos después sin volver a sacar la foto
    json.dump({"lienzo": LIENZO, "centro": (CX, CY), "disco": DISCO, "pivote": (PX, PY, EJE), "descansa": DESCANSA, "toca": TOCA, "alza": ALZA,
               "aguja": AGUJA, "cara": plano(SURCO).tolist(), "mesa": plano(0.014).tolist(), "camara": matriz().tolist()}, open(salida / "medidas.json", "w"), indent=1)
    for o in del_brazo:
        o.visible_camera = False
    pinta((0, 0, 0, 1))
    guarda("sombra", (0.55, 0.0, 1.0, 1.0))
    for o in del_brazo:
        o.hide_render = True
    guarda("mueble")
    pinta((1, 1, 1, 1))
    guarda("luz", (0.05, 0.14, 0.68, 0.86))
    for o in del_brazo:
        o.hide_render, o.visible_camera = False, True
    for o in lo_demas:
        o.visible_camera = False
    guarda("brazo", (0.55, 0.0, 1.0, 0.75))
    for o, v in seven.items():
        o.visible_camera = v
    # Y con la aguja puesta: la sombra y el reflejo en el mueble, y la luz que le queda al disco
    for o in del_brazo:
        o.visible_camera = False
    gira_brazo(eje, TOCA)
    pinta((0, 0, 0, 1))
    guarda("sonando", (0.42, 0.0, 0.90, 0.86))
    pinta((1, 1, 1, 1))
    guarda("tapada", (0.42, 0.14, 0.68, 0.86))


def matriz():
    """La cámara entera, de (x, y, z, 1) a puntos del lienzo sencillo: 3 × 4."""
    a, b = plano(0.0), plano(1.0)
    # Las dos comparten las columnas de x y de y; la de z sale de la diferencia, con la misma escala.
    k = (a[:, 0] @ b[:, 0]) / (b[:, 0] @ b[:, 0])
    b = b * k
    return np.stack([a[:, 0], a[:, 1], b[:, 2] - a[:, 2], a[:, 2]], 1)


def main():
    salida, que, ancho = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
    enfoca(ancho, int(os.environ.get("MUESTRAS", 96))).cycles.adaptive_threshold = 0.008
    cielo()
    disco, eje = escena(salida / "cara.png" if que == "prueba" else None)
    gira_brazo(eje, float(os.environ.get("ANGULO", DESCANSA)), float(os.environ.get("ALZA", 0)))
    if que == "capas":
        return capas(salida, disco, eje)
    import cv2
    x = retrata()
    fondo = np.array(rgb("#0e0b22")[:3], np.float32)
    y = x[..., :3] + fondo * (1 - x[..., 3:4])
    y = a_pantalla(1 - np.exp(-y * float(os.environ.get("LUZ", 1.5))))
    cv2.imwrite(str(salida / os.environ.get("NOMBRE", "prueba.png")), (y * 255).round().astype(np.uint8)[:, :, ::-1])
    ys, xs = np.nonzero(x[..., 3] > 0.01)
    k = LIENZO[0] / ancho
    print("ocupa", [round(float(q) * k, 1) for q in (xs.min(), ys.min(), xs.max(), ys.max())], "de", LIENZO)


if __name__ == "__main__":
    main()
