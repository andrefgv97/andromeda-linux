#!/usr/bin/env python3
"""El escritorio de «La partitura»: el pliego, el tintero, la vela y un pisapapeles de Sudo; y la pluma, aparte.

    escritorio.py CARPETA fotos ANCHO        con la luz de la ventana y con la de la vela, cada una en su foto
    escritorio.py CARPETA pluma ANCHO        la pluma sola, con las dos luces, y su sombra con cada una

Antes hay que correr partitura.py en CARPETA: de ahí sale la hoja. La tinta la escribe en vivo partitura.frag,
con la misma cámara.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cv2  # noqa: E402
from comun import *  # noqa: E402,F403
from nadador import trae_a_sudo  # noqa: E402
from tocadiscos import cuero, impreso, laton, nogal, redondo  # noqa: E402

# Metros; z = 0 es la cara de la hoja.
OJO, MIRA, ANGULO = Vector((0.026, -0.480, 0.590)), Vector((0.026, 0.026, 0.0)), math.radians(48)
HOJA, LADO, GIRO = Vector((-0.040, -0.006, 0.0)), (0.350, 0.350 * 1448 / 2048), math.radians(4.5)
MESA = -0.0022
VELA = Vector((0.292, 0.148, MESA))
FLAMA = VELA + Vector((0, 0, 0.1085))
PLUMA, SOMBRA = (0.05, 0.35, 0.38, 0.02), (0.36, 0.34, 0.06, 0.26)     # izquierda, derecha, arriba y abajo de la punta
TINTERO = Vector((0.196, -0.030, MESA))
g = np.random.default_rng(4)


def papel(nombre, color="#e9dcbc"):
    t = Tela(nombre)
    f = t.ruido(420, 4, 0.7, estira=(1, 6, 1))
    n = t.ruido(14, 4, 0.55)
    c = t.mezcla(t.escala(n, (0.3, 0.0), (0.7, 1.0)), rgb(color), rgb("#dcc99f"))
    return t.listo(t.cuerpo(c, 0.86, normal=t.relieve(f, 0.10, 0.0004, t.relieve(n, 0.25, 0.004)), Subsurface_Weight=0.08, Subsurface_Radius=(0.002, 0.0014, 0.0009)))


def hoja(nombre, lados, m, lugar, gira, esquinas=(0, 0, 0, 0), n=(64, 46), semilla=1):
    """Un pliego que casi se queda plano; esquinas: cuánto se levanta cada una (abajo izq., abajo der., arriba izq., arriba der.)."""
    q = np.random.default_rng(semilla)
    u, v = np.meshgrid(np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1]))
    x, y = (u - 0.5) * lados[0], (v - 0.5) * lados[1]
    # La orilla de un papel hecho a mano nunca es derecha.
    dif = 0.0012 * cv2.GaussianBlur(q.standard_normal(u.shape).astype(np.float32), (0, 0), 1.1)
    x = x + dif * ((u < 0.001) | (u > 0.999)) * 1.3
    y = y + dif * ((v < 0.001) | (v > 0.999)) * 1.3
    z = np.zeros_like(x)
    for (cu, cv_), h in zip(((0, 0), (1, 0), (0, 1), (1, 1)), esquinas):
        d = np.hypot((u - cu) * lados[0], (v - cv_) * lados[1]) / 0.052
        z += h * np.clip(1 - d, 0, 1) ** 2.2
    o = cosa(nombre, np.stack([x, y, z], -1).reshape(-1, 3), [(j * n[0] + i, j * n[0] + i + 1, (j + 1) * n[0] + i + 1, (j + 1) * n[0] + i) for j in range(n[1] - 1) for i in range(n[0] - 1)], m, True)
    uv = o.data.uv_layers.new(name="UV")
    p = np.empty(len(o.data.loops), np.int32)
    o.data.loops.foreach_get("vertex_index", p)
    uv.data.foreach_set("uv", np.stack([u.ravel(), v.ravel()], -1)[p].astype(np.float32).ravel())
    s = o.modifiers.new("grosor", "SOLIDIFY")
    s.thickness, s.offset = 0.00035, -1
    return coloca(o, lugar, (0, 0, gira))


def libro(lugar, gira, medidas=(0.150, 0.215, 0.030)):
    """Empastado en cuero, con sus nervios y filetes dorados."""
    w, h, z = medidas
    piel, oro = cuero("piel del libro", "#4a2114", "#7a3a20"), laton("filete", "#e9bd6c", (0.25, 0.42))
    base = bpy.data.objects.new("libro", None)
    bpy.context.scene.collection.objects.link(base)
    t = Tela("hojas del libro")
    raya = t.ruido(900, 2, 0.5, estira=(0.01, 0.01, 1))
    cantos = t.listo(t.cuerpo(t.mezcla(t.escala(raya, (0.35, 0.0), (0.65, 1.0)), rgb("#b89c6a"), rgb("#ead9b0")), 0.8, normal=t.relieve(raya, 0.4, 0.0005)))
    partes = [coloca(caja("bloque", (w - 0.010, h - 0.010, z - 0.006), cantos, 0.001), (0.002, 0, z / 2)),
              coloca(caja("tapa", (w, h, 0.0032), piel, 0.0013), (0, 0, z - 0.0016)), coloca(caja("tapa", (w, h, 0.0032), piel, 0.0013), (0, 0, 0.0016))]
    lomo = torno("lomo", [(z / 2, -h / 2), (z / 2, h / 2)], piel, 40, arco=math.pi)
    partes.append(coloca(lomo, (-w / 2 + 0.001, 0, z / 2), (math.pi / 2, 0, 0), (0.55, 1, 1)))
    lomo.rotation_euler = (math.radians(90), math.radians(-90), 0)
    for y in np.linspace(-0.34, 0.34, 5) * h:
        n = aro("nervio", z / 2 + 0.0004, 0.0017, piel, 40, 10)
        partes.append(coloca(n, (-w / 2 + 0.001, y, z / 2), (math.pi / 2, 0, 0), (0.58, 1, 1)))
    for m, r in ((0.010, 0.00042), (0.0135, 0.00025)):
        c = redondo(w / 2 - m, h / 2 - m, 0.004 if r > 0.0003 else 0.001, 6)
        partes.append(tubo("filete", [(x, y, z + 0.0001) for x, y in c], r, oro, True, 2))
        partes[-1].data.splines[0].order_u = 2
    # Una espiral estampada en el centro
    for b in (0, math.pi):
        a = np.linspace(0.5, 7.4, 60)
        rr = 0.0022 + 0.0036 * a
        partes.append(tubo("espiral", [(r_ * math.cos(q + b), r_ * 0.86 * math.sin(q + b), z + 0.0001) for q, r_ in zip(a, rr)], 0.00048, oro, seccion=2))
    partes.append(coloca(bola("centro", 0.0040, oro, 24), (0, 0, z), escala=(1, 1, 0.25)))
    for p in partes:
        p.parent = base
    return coloca(base, (lugar[0], lugar[1], lugar[2]), (0, 0, gira))


def tintero():
    """Vidrio grueso de ocho lados, con tinta azul noche adentro y su cuello de latón."""
    cristal = vidrio("cristal", (0.96, 0.99, 0.985, 1), 0.0, 1.50)
    t = Tela("tinta")
    tinta = t.listo(t.cuerpo(rgb("#0a1030"), 0.05, Coat_Weight=1.0, Coat_Roughness=0.02))
    oro = laton("laton del tintero")
    x, y, z = TINTERO
    v = torno("tintero", [(0, 0.0004), (0.0235, 0.0004), (0.0262, 0.0032), (0.0262, 0.0270), (0.0225, 0.0330), (0.0135, 0.0360), (0.0135, 0.0372), (0.0112, 0.0372), (0.0112, 0.0350), (0.0190, 0.0300), (0.0205, 0.0265), (0.0205, 0.0070), (0.0185, 0.0052), (0, 0.0052)], cristal, 8, suave=False)
    coloca(v, (x, y, z), (0, 0, math.radians(22.5 + 8)))
    bisela(v, 0.0009, 3, 20)
    li = torno("tinta", [(0, 0.0053), (0.0186, 0.0053), (0.0204, 0.0071), (0.0204, 0.0205), (0, 0.0205)], tinta, 8, suave=False)
    coloca(li, (x, y, z), (0, 0, math.radians(22.5 + 8)))
    cuello = torno("cuello", [(0.0114, 0.0350), (0.0146, 0.0350), (0.0150, 0.0362), (0.0150, 0.0402), (0.0158, 0.0412), (0.0158, 0.0424), (0.0148, 0.0432), (0.0118, 0.0432), (0.0114, 0.0424), (0.0114, 0.0350)], oro, 72)
    coloca(cuello, (x, y, z))
    # La tapa, abierta hacia atrás
    tapa = torno("tapa del tintero", [(0, 0.0072), (0.0045, 0.0068), (0.0100, 0.0050), (0.0146, 0.0022), (0.0156, 0.0004), (0.0152, 0), (0, 0)], oro, 72)
    coloca(tapa, (x + 0.0060, y + 0.0190, z + 0.0560), (math.radians(-102), 0, math.radians(-16)))
    coloca(bola("perilla", 0.0026, oro, 24), (x + 0.0082, y + 0.0272, z + 0.0576))
    palo("bisagra", (x + 0.0005, y + 0.0165, z + 0.0424), (x + 0.0095, y + 0.0142, z + 0.0424), 0.0016, oro)


def vela():
    """Una palmatoria de latón con una vela ya empezada, escurrida."""
    oro = laton("laton de la palmatoria", "#e6b768", (0.20, 0.36))
    x, y, z = VELA
    coloca(torno("plato", [(0, 0.0016), (0.034, 0.0016), (0.046, 0.0034), (0.0525, 0.0088), (0.0545, 0.0092), (0.0548, 0.0080), (0.0480, 0.0020), (0.040, 0.0), (0, 0.0)], oro, 128), (x, y, z))
    coloca(torno("candelero", [(0.0215, 0.0016), (0.0180, 0.0030), (0.0120, 0.0060), (0.0105, 0.0110), (0.0138, 0.0140), (0.0142, 0.0165), (0.0118, 0.0185), (0.0125, 0.0290), (0.0165, 0.0305), (0.0168, 0.0320), (0.0112, 0.0322), (0.0112, 0.0200)], oro, 96), (x, y, z))
    asa = aro("asa", 0.0135, 0.0019, oro, 64, 14)
    coloca(asa, (x + 0.0625, y - 0.0210, z + 0.0125), (math.radians(90), 0, math.radians(-20)))
    t = Tela("cera")
    n = t.ruido(60, 3, 0.5, estira=(1, 1, 0.35))
    cera = t.listo(t.cuerpo(rgb("#f1e6cd"), 0.42, normal=t.relieve(n, 0.20, 0.0012), Subsurface_Weight=0.75, Subsurface_Radius=(0.011, 0.0058, 0.0024), Subsurface_Scale=1.0, Coat_Weight=0.25, Coat_Roughness=0.2))
    alto = 0.0920
    coloca(torno("cuerpo de la vela", [(0, 0.020), (0.0106, 0.020), (0.0106, alto - 0.004), (0.0108, alto - 0.001), (0.0098, alto + 0.0006), (0.0082, alto - 0.0012), (0.0050, alto - 0.0042), (0, alto - 0.0050)], cera, 72), (x, y, z))
    for a, largo, r in ((0.6, 0.034, 0.0021), (1.5, 0.018, 0.0017), (2.6, 0.047, 0.0024), (3.9, 0.026, 0.0019), (4.5, 0.055, 0.0022), (5.6, 0.016, 0.0016)):
        q = [(x + 0.0104 * math.cos(a + 0.05 * math.sin(k)), y + 0.0104 * math.sin(a + 0.05 * math.sin(k)), z + alto - 0.0008 - largo * k / 8) for k in range(9)]
        tubo("escurrido", q, r * 0.62, cera, seccion=6)
        coloca(bola("gota", r, cera, 20), (x + 0.0108 * math.cos(a), y + 0.0108 * math.sin(a), z + alto - largo), escala=(1, 1, 1.5))
    t = Tela("pabilo")
    tubo("pabilo", [(x, y, z + alto - 0.006), (x, y, z + alto + 0.0035), (x + 0.0012, y, z + alto + 0.0075), (x + 0.0030, y - 0.0004, z + alto + 0.0100)], 0.00062, t.listo(t.cuerpo(rgb("#15100d"), 0.9)), seccion=4)


def lacre():
    """Una carta doblada con su sello, y el sello de mano."""
    t = Tela("lacre")
    n = t.ruido(120, 4, 0.5)
    rojo = t.listo(t.cuerpo(rgb("#8e1418"), 0.30, normal=t.relieve(n, 0.15, 0.0008), Subsurface_Weight=0.25, Subsurface_Radius=(0.002, 0.0004, 0.0003), Coat_Weight=0.5, Coat_Roughness=0.18))
    x, y, gira = 0.246, -0.130, math.radians(-11)
    carta = papel("papel de la carta", "#efe4c8")
    coloca(hoja("carta", (0.128, 0.086), carta, (x, y, MESA + 0.0014), gira, (0.0, 0.002, 0.003, 0.0), (30, 22), 6), (x, y, MESA + 0.0014), (0, 0, gira))
    base = bpy.data.objects.new("carta doblada", None)
    bpy.context.scene.collection.objects.link(base)
    for lado in (-1, 1):                                                        # las dos aletas que se cierran al centro
        a = cosa("aleta", [(lado * 0.0632, -0.042, 0.0008), (lado * 0.0632, 0.042, 0.0008), (0.004 * lado, 0.0010, 0.0026)], [(0, 1, 2) if lado < 0 else (0, 2, 1)], carta)
        s = a.modifiers.new("grosor", "SOLIDIFY")
        s.thickness = 0.0003
        a.parent = base
    for lado in (-1, 1):
        a = cosa("aleta", [(-0.0632, lado * 0.0420, 0.0012), (0.0632, lado * 0.0420, 0.0012), (0.0010, 0.0035 * lado, 0.0032)], [(0, 1, 2) if lado < 0 else (0, 2, 1)], carta)
        s = a.modifiers.new("grosor", "SOLIDIFY")
        s.thickness = 0.0003
        a.parent = base
    # El sello: orilla derramada, hundido en medio y con la espiral de Andrómeda en relieve
    k = 90
    orilla = [0.0128 * (1 + 0.055 * math.sin(3 * a + 0.4) + 0.045 * math.sin(5 * a + 1.9) + 0.02 * math.sin(9 * a)) for a in np.linspace(0, TAU, k, endpoint=False)]
    puntos, caras = [], []
    perfil = [(0.0, 0.0012), (0.55, 0.0012), (0.66, 0.0013), (0.70, 0.0026), (0.84, 0.0030), (0.96, 0.0018), (1.0, 0.0002)]
    for f, zz in perfil:
        for i in range(k):
            a = TAU * i / k
            r = orilla[i] * f if f > 0.75 else 0.0128 * f
            puntos.append((r * math.cos(a), r * math.sin(a), 0.0030 + zz))
    for j in range(len(perfil) - 1):
        caras += [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for i in range(k)]
    sello = cosa("sello", puntos, caras, rojo, True)
    sello.parent = base
    for b in (0, math.pi):
        a = np.linspace(0.4, 5.4, 40)
        e = tubo("espiral del sello", [((0.0008 + 0.00125 * q) * math.cos(q + b), (0.0008 + 0.00125 * q) * math.sin(q + b), 0.00435) for q in a], 0.00042, rojo, seccion=4)
        e.parent = base
    coloca(base, (x, y, MESA + 0.0014), (0, 0, gira))
    # El sello de mano, acostado: mango de nogal y cabeza de latón
    m = torno("mango", [(0, 0), (0.0052, 0.0002), (0.0062, 0.003), (0.0050, 0.010), (0.0072, 0.022), (0.0088, 0.034), (0.0080, 0.046), (0.0046, 0.052), (0, 0.0535)], nogal("nogal del mango"), 48)
    c = torno("cabeza del sello", [(0, -0.0120), (0.0112, -0.0120), (0.0116, -0.0110), (0.0112, -0.0070), (0.0066, -0.0050), (0.0060, -0.0010), (0.0068, 0.0004), (0, 0.0004)], laton("laton del sello"), 72)
    d = bpy.data.objects.new("sello de mano", None)
    bpy.context.scene.collection.objects.link(d)
    for o in (m, c):
        o.parent = d
    coloca(d, (0.296, -0.030, MESA + 0.0104), (math.radians(87), 0, math.radians(24)))


def pisapapeles():
    """Sudo fundido en latón, parado en la esquina de la hoja."""
    oro = laton("bronce", "#d8a65c", (0.24, 0.42))
    base, suyas = trae_a_sudo(os.environ.get("POSE", "presumir"))
    bpy.context.scene.frame_set(int(os.environ.get("CUADRO", 20)))
    for o in suyas:
        if getattr(o.data, "materials", None) is not None and len(o.data.materials):
            for i in range(len(o.data.materials)):
                o.data.materials[i] = oro
        if o.name.split(".")[0] == "peana":
            o.hide_render = True
    alto = 0.0074
    # Va en la esquina de arriba a la izquierda del pliego
    p = Matrix.Rotation(GIRO, 3, "Z") @ Vector((-0.142, 0.098, 0)) + HOJA
    coloca(torno("base del pisapapeles", [(0, 0), (0.0195, 0), (0.0205, 0.0008), (0.0205, 0.0040), (0.0186, 0.0052), (0.0172, 0.0056), (0.0172, alto), (0, alto)], nogal("nogal de la base"), 96), p)
    coloca(aro("filo", 0.0190, 0.0006, oro, 96, 10), (p.x, p.y, p.z + 0.0050))
    coloca(base, (p.x, p.y, p.z + alto), (0, 0, math.radians(20)), 0.066)


def pluma():
    """Una pluma de ganso: el cañón cortado y manchado de tinta, y sus barbas una por una. La punta queda en el origen."""
    L = 0.262
    d = Vector((0.52, 0.30, 0.80)).normalized()
    vista = (OJO - Vector((0, 0, 0.1))).normalized()
    u = d.cross(vista).normalized()                                             # hacia los lados, de cara a la cámara
    w = u.cross(d).normalized()
    def eje(t):
        return d * (L * t) + u * (0.030 * max(0, t - 0.10) ** 2.1) - w * (0.018 * t ** 2.4)
    base = bpy.data.objects.new("pluma", None)
    bpy.context.scene.collection.objects.link(base)
    t = Tela("canon")
    s = t.nodo("VectorMath", {0: t.nodo("NewGeometry").outputs[0], 1: tuple(d)}, operation="DOT_PRODUCT").outputs["Value"]
    c = t.escala(t.cuenta("DIVIDE", s, L), (0.0, rgb("#080a18")), (0.034, rgb("#0c1024")), (0.046, rgb("#b99f6c")), (0.20, rgb("#e6d6b0")), (1.0, rgb("#f4ead2")))
    canon = t.listo(t.cuerpo(c, 0.28, Coat_Weight=0.5, Coat_Roughness=0.15, Subsurface_Weight=0.2, Subsurface_Radius=(0.002, 0.0015, 0.001)))
    # El cañón: un tubo que adelgaza hacia la punta de arriba y termina cortado en pico abajo
    n, k = 60, 18
    puntos, caras = [], []
    for i in range(n + 1):
        q = 0.985 * i / n
        r = 0.0021 * (1 - 0.86 * q ** 1.2) * min(1.0, 0.16 + (q / 0.060) ** 0.8)
        e = eje(q)
        aplana = min(1, 0.35 + q / 0.08)
        for j in range(k):
            a = TAU * j / k
            puntos.append(e + u * (r * math.cos(a)) + w * (r * math.sin(a) * aplana))
    for i in range(n):
        caras += [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for j in range(k)]
    cosa("canon", puntos, caras, canon, True).parent = base
    t = Tela("barbas")
    s = t.nodo("VectorMath", {0: t.nodo("NewGeometry").outputs[0], 1: tuple(d)}, operation="DOT_PRODUCT").outputs["Value"]
    c = t.escala(t.cuenta("DIVIDE", s, L), (0.25, rgb("#f7f0e0")), (0.62, rgb("#efe3cb")), (0.86, rgb("#c9ae86")), (1.02, rgb("#8f6a45")))
    c = t.mezcla(1.0, c, t.escala(t.nodo("ObjectInfo").outputs["Random"], (0.0, 0.93), (1.0, 1.0)), "MULTIPLY")
    a = t.cuerpo(c, 0.62, Sheen_Weight=0.4, Sheen_Roughness=0.4)
    b = t.nodo("BsdfTranslucent", {"Color": c})
    m = t.nodo("MixShader", {0: 0.32, 1: a, 2: b})
    barbas = t.listo(m)
    q = np.random.default_rng(17)
    for lado, ancho in ((-1, 0.0205), (1, 0.0375)):
        n, pasos = 380, 7
        puntos, caras = [], []
        abre = np.convolve(q.standard_normal(n + 40), np.ones(9) / 9, "same")[20:-20] * 0.10
        for corte in (0.36, 0.63) if lado > 0 else (0.52,):                     # se abre en un par de lugares
            i = int(corte * n)
            abre[i:i + 26] += 0.30 * np.linspace(1, 0, 26) ** 1.3
        for i in range(n):
            v = i / (n - 1)
            t0 = 0.215 + 0.785 * v
            l = ancho * (math.sin(math.pi * min(0.985, v * 0.97 + 0.03) ** 0.72) ** 0.62 * (1 - 0.25 * v) + 0.10) * q.uniform(0.95, 1.03)
            if v < 0.07:
                l *= 0.55 + 0.9 * q.random()                                    # la pelusa de abajo
            inclina = math.radians(34 - 12 * v) + abre[i]
            o0 = eje(t0)
            tan = (eje(min(1, t0 + 0.01)) - eje(t0 - 0.01)).normalized()
            fuera = u * lado
            idx = len(puntos)
            for j in range(pasos + 1):
                f = j / pasos
                ang = inclina * (1 - 0.55 * f)                                  # se curva hacia la punta
                p = o0 + (fuera * math.sin(ang + 0.42) + tan * math.cos(ang + 0.42)) * (l * f) + w * (0.0030 * math.sin(math.pi * f * 0.9) - 0.0040 * f * f) + w * (0.00025 * (i % 3))
                g_ = 0.00062 * (1 - 0.65 * f)
                puntos += [p - tan * g_, p + tan * g_]
            caras += [(idx + 2 * j, idx + 2 * j + 1, idx + 2 * j + 3, idx + 2 * j + 2) for j in range(pasos)]
        cosa("barbas", puntos, caras, barbas, True).parent = base
    return base


def luces():
    """La ventana (redonda, a la izquierda) y la vela."""
    s = bpy.context.scene
    ventana = [foco("ventana", (-1.25, 1.75, 1.45), (0.0, 0.0, 0.0), rgb("#fff1da"), 105, 0.66), foco("cielo", (0.3, -0.9, 2.0), (0, 0, 0), rgb("#d6e3f0"), 20, 2.0)]
    p = bpy.data.lights.new("flama", "POINT")
    p.shadow_soft_size, p.color, p.energy = 0.0075, (1.0, 0.545, 0.235), 1.75
    f = bpy.data.objects.new("flama", p)
    s.collection.objects.link(f)
    f.location = FLAMA
    lumbre = coloca(bola("lumbre", 0.0052, brilla("lumbre", (1.0, 0.52, 0.17, 1), 190), 24), FLAMA, escala=(1, 1, 2.0))
    lumbre.visible_camera = False
    for q in ("visible_diffuse", "visible_shadow"):
        setattr(lumbre, q, False)
    # Un poco de lo que rebota en las paredes del cuarto
    cuarto = foco("cuarto", (0.9, 0.9, 1.3), (0, 0, 0), (1.0, 0.56, 0.26), 2.2, 1.6)
    return ventana, [f, lumbre, cuarto]


def prende(ventana, candela, cual):
    for grupo, si in ((ventana, cual == "dia"), (candela, cual == "vela")):
        for o in grupo:
            o.hide_render = not si
    mundo(rgb("#cfdcec" if cual == "dia" else "#3a2a20"), 0.20 if cual == "dia" else 0.012)


def main():
    salida, que, ancho = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
    s = empezar(ancho, ancho * 9 // 16, int(os.environ.get("MUESTRAS", 32)), que == "pluma")
    s.cycles.caustics_refractive = False
    ventana, candela = luces()
    c = camara("PERSP", OJO, MIRA, "Y")
    c.data.sensor_fit, c.data.angle = "HORIZONTAL", ANGULO

    if que == "fotos":
        madera = nogal("mesa")
        cera = next(n for n in madera.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        cera.inputs["Coat Weight"].default_value, cera.inputs["Roughness"].default_value, cera.inputs["Specular IOR Level"].default_value = 0.06, 0.50, 0.36
        coloca(caja("mesa", (2.4, 1.7, 0.03), madera), (0.1, 0.2, MESA - 0.015))
        otra = papel("otro papel")
        hoja("pliego", LADO, impreso("vals", salida / "hoja.png", 0.80), HOJA, GIRO, (0.0045, 0.0, 0.0, 0.0085), (90, 64))
        hoja("debajo", LADO, otra, HOJA + Vector((0.010, 0.006, -0.0008)), GIRO + math.radians(-5.5), (0.0, 0.004, 0.0, 0.006), semilla=3)
        hoja("mas abajo", LADO, otra, HOJA + Vector((-0.012, -0.002, -0.0015)), GIRO + math.radians(3.5), (0.003, 0.0, 0.002, 0.0), semilla=5)
        libro((-0.352, 0.085, MESA), math.radians(8))
        tintero()
        vela()
        lacre()
        pisapapeles()
        c.data.dof.use_dof, c.data.dof.focus_distance, c.data.dof.aperture_fstop = True, (HOJA - OJO).length, 7.0
        capas = {}
        for cual in ("dia", "vela"):
            prende(ventana, candela, cual)
            capas[cual] = retrata()[:, :, :3]
            np.save(salida / f"mesa-{cual}.npy", capas[cual].astype(np.float16))
            cv2.imwrite(str(salida / f"prueba-{cual}.jpg"), (a_pantalla(1 - np.exp(-capas[cual] * 1.5)) * 255).round().astype(np.uint8)[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
        return

    base = pluma()
    base.location = HOJA                                                       # la punta, al centro de la hoja
    piso = caja("piso", (3, 3, 0.01), papel("piso"))
    coloca(piso, (0, 0, -0.005))
    piso.is_shadow_catcher = True
    # Cuadrada, para que quepa entera; las medidas van en anchos de la foto, contando desde la punta
    s.render.resolution_y = ancho
    s.render.use_border = s.render.use_crop_to_border = True
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    m = world_to_camera_view(s, c, HOJA)

    def encuadra(izq, der, arriba, abajo):
        s.render.border_min_x, s.render.border_max_x = m.x - izq, m.x + der
        s.render.border_min_y, s.render.border_max_y = m.y - abajo, m.y + arriba

    print("punta:", m.x, m.y, "lejos:", m.z, flush=True)
    for cual in ("dia", "vela"):
        prende(ventana, candela, cual)
        piso.hide_render = True
        for o in base.children:
            o.visible_camera = True
        encuadra(*PLUMA)
        np.save(salida / f"pluma-{cual}.npy", retrata().astype(np.float16))
        piso.hide_render = False
        for o in base.children:
            o.visible_camera = False
        encuadra(*SOMBRA)
        np.save(salida / f"sombra-{cual}.npy", retrata()[:, :, 3].astype(np.float16))


if __name__ == "__main__":
    main()
