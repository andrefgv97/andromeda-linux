#!/usr/bin/env python3
"""El tocadiscos de Lino y cuero: la mesa con su mantel de lino, el mueble forrado de cuero y el brazo.

    tocadiscos.py CARPETA fotos ANCHO        la mesa, la luz que le llega al disco y lo que le pasa por encima
    tocadiscos.py CARPETA figurin LADO       Sudo DJ dando una vuelta sobre el disco, cuadro por cuadro

La galleta la dibuja en vivo tocadiscos.frag, con la misma cámara. Antes hay que correr vinilo.py en CARPETA.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cv2  # noqa: E402
from comun import *  # noqa: E402,F403

RAIZ = Path(__file__).resolve().parents[3]
LETRAS = RAIZ / "system_files/usr/share/fonts/andromeda"
# Metros. El centro del disco es el origen; z = 0 es la cara de arriba del disco.
OJO, MIRA, ANGULO = Vector((0.040, -0.800, 0.640)), Vector((0.040, 0.012, -0.030)), math.radians(48)
DISCO, GALLETA = 0.1500, 0.0500
MESA = -0.112                                    # a qué altura queda el mantel
ENCIMA = {"brazo", "cabeza", "aguja", "pivote", "peana", "levanta"}
VUELTA = 54                                      # cuadros por vuelta: 33⅓ vueltas por minuto a 30 por segundo


def lino(nombre, color, claro, escala=1150.0):
    """Tela de lino: dos hilos que se cruzan, unos más gordos que otros."""
    t = Tela(nombre)
    v = t.lugar()
    s = t.nodo("SeparateXYZ", {0: v})
    tuerce = t.ruido(60, 3, 0.5, donde=v)
    hx = t.cuenta("ADD", t.cuenta("MULTIPLY", s.outputs[0], escala * math.pi), t.cuenta("MULTIPLY", tuerce, 2.2))
    hy = t.cuenta("ADD", t.cuenta("MULTIPLY", s.outputs[1], escala * math.pi), t.cuenta("MULTIPLY", tuerce, 2.2))
    a, b = t.cuenta("ABSOLUTE", t.cuenta("SINE", hx)), t.cuenta("ABSOLUTE", t.cuenta("SINE", hy))
    par = t.cuenta("MULTIPLY", t.cuenta("SINE", hx), t.cuenta("SINE", hy))      # uno por arriba y otro por abajo
    alto = t.mezcla(t.escala(t.cuenta("MULTIPLY_ADD", par, 0.5, 0.5), (0.45, 0.0), (0.55, 1.0)), a, b)
    gordo = t.ruido(8, 4, 0.6, donde=t.lugar(v, (escala / 14, 1.2, 1)))
    gordo2 = t.ruido(8, 4, 0.6, donde=t.lugar(v, (1.2, escala / 14, 1)))
    hilo = t.mezcla(0.5, gordo, gordo2)
    c = t.mezcla(t.escala(hilo, (0.36, 0.0), (0.64, 1.0)), rgb(color), rgb(claro))
    c = t.mezcla(1.0, c, t.escala(alto, (0.0, 0.45), (0.8, 1.0)), "MULTIPLY")
    return t.listo(t.cuerpo(c, 0.92, normal=t.relieve(t.mezcla(0.35, alto, hilo), 0.65, 0.0006), Sheen_Weight=0.35, Sheen_Roughness=0.5))


def cuero(nombre, color, claro):
    t = Tela(nombre)
    v = t.lugar()
    grano = t.nodo("TexVoronoi", {"Vector": v, "Scale": 620.0}, feature="SMOOTH_F1")
    chico = t.nodo("TexVoronoi", {"Vector": v, "Scale": 1500.0})
    arruga = t.ruido(26, 8, 0.65, donde=v, tuerce=1.2)
    c = t.mezcla(t.escala(arruga, (0.35, 0.0), (0.70, 1.0)), rgb(color), rgb(claro))
    c = t.mezcla(0.45, c, t.escala(grano.outputs[0], (0.0, 1.0), (0.75, 0.55)), "MULTIPLY")
    n = t.relieve(grano.outputs[0], -0.55, 0.0010, t.relieve(chico.outputs[0], -0.22, 0.0004, t.relieve(arruga, 0.35, 0.0030)))
    return t.listo(t.cuerpo(c, t.escala(grano.outputs[0], (0.0, 0.34), (0.8, 0.58)), normal=n, Coat_Weight=0.18, Coat_Roughness=0.35))


def nogal(nombre="nogal"):
    t = Tela(nombre)
    v = t.lugar()
    ancha = t.ruido(16.0, 6, 0.55, donde=t.lugar(v, (0.45, 5.0, 5.0)), tuerce=1.6)
    fina = t.ruido(60.0, 8, 0.7, donde=t.lugar(v, (0.5, 16, 16)))
    poro = t.escala(t.ruido(190.0, 3, 0.6, donde=t.lugar(v, (0.35, 9, 9))), (0.32, 0.45), (0.45, 1.0))
    c = t.mezcla(0.4, t.escala(ancha, (0.30, rgb("#3a1d0e")), (0.52, rgb("#6b3f22")), (0.72, rgb("#925c34"))), t.escala(fina, (0.3, rgb("#3f2212")), (0.7, rgb("#946038"))))
    c = t.mezcla(1.0, c, poro, "MULTIPLY")
    return t.listo(t.cuerpo(c, 0.30, normal=t.relieve(fina, 0.10, 0.0008), Coat_Weight=0.35, Coat_Roughness=0.12))


def laton(nombre="laton", hexa="#eec277", aspera=(0.18, 0.30)):
    t = Tela(nombre)
    r = t.ruido(160, 5, 0.6)
    return t.listo(t.cuerpo(rgb(hexa), t.escala(r, (0.3, aspera[0]), (0.8, aspera[1])), 1.0, normal=t.relieve(r, 0.04, 0.0002)))


def vinil(nombre="vinil"):
    """El disco: surcos tan finos que solo se ven en cómo brilla, y los huecos entre canción y canción."""
    t = Tela(nombre)
    s = t.nodo("SeparateXYZ", {0: t.lugar()})
    r = t.cuenta("SQRT", t.cuenta("ADD", t.cuenta("MULTIPLY", s.outputs[0], s.outputs[0]), t.cuenta("MULTIPLY", s.outputs[1], s.outputs[1])))
    en = t.nodo("CombineXYZ", {0: r})
    fuerte = t.mezcla(0.5, t.ruido(240, 2, 0.5, donde=en), t.ruido(1500, 3, 0.7, donde=en))
    lisos = [(0.0, 1.0), (0.352, 1.0), (0.362, 0.0)]                             # el final del surco
    for x in (0.482, 0.580, 0.688, 0.818):
        lisos += [(x - 0.004, 0.0), (x - 0.0015, 1.0), (x + 0.0015, 1.0), (x + 0.004, 0.0)]
    liso = t.escala(t.cuenta("DIVIDE", r, 0.150), *lisos, (0.965, 0.0), (0.972, 1.0))
    aspera = t.mezcla(liso, t.escala(fuerte, (0.35, 0.25), (0.65, 0.40)), (0.11, 0.11, 0.11, 1))
    aniso = t.mezcla(liso, (0.93, 0.93, 0.93, 1), (0.0, 0.0, 0.0, 1))
    tangente = t.nodo("Tangent", direction_type="RADIAL", axis="Z")
    return t.listo(t.cuerpo(rgb("#070606"), aspera, 0.0, Specular_IOR_Level=0.62, Anisotropic=aniso, Tangent=tangente))


def impreso(nombre, ruta, aspera=0.55):
    t = Tela(nombre)
    i = t.nodo("TexImage", {"Vector": t.nodo("TexCoord").outputs["UV"]})
    i.image = bpy.data.images.load(str(ruta))
    arruga = t.ruido(9, 5, 0.6)
    return t.listo(t.cuerpo(i.outputs[0], t.escala(arruga, (0.3, aspera - 0.12), (0.7, aspera + 0.1)), normal=t.relieve(arruga, 0.12, 0.004), Coat_Weight=0.15, Coat_Roughness=0.3))


def redondo(x, y, r, n=14):
    """Un rectángulo de medios lados x, y con esquinas redondas."""
    return [(cx * (x - r) + r * math.cos(a), cy * (y - r) + r * math.sin(a))
            for cx, cy, de in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in np.radians(np.linspace(de, de + 90, n))]


def costura(contorno, z, m, paso=0.0058, largo=0.0040):
    """Puntadas a lo largo de un contorno cerrado."""
    p = np.array([*contorno, contorno[0]])
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = int(d[-1] / paso)
    for i in range(n):
        s = (i + 0.5) * d[-1] / n
        a, b = ([np.interp(s + q, d, p[:, k]) for k in (0, 1)] for q in (-largo / 2, largo / 2))
        o = tubo("puntada", [(a[0], a[1], z - 0.0005), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + 0.0005), (b[0], b[1], z - 0.0005)], 0.00052, m, seccion=2)
        o.data.use_fill_caps = True


def funda(nombre, ruta, lugar, gira, disco=None):
    """La funda de un disco, acostada: cartón con su foto y, si se quiere, el disco a medio sacar."""
    g, l = 0.0032, 0.1575
    t = Tela(nombre + " canto")
    canto = t.listo(t.cuerpo(rgb("#cdbf9f"), 0.8))
    o = extruye(nombre, [redondo(l, l, 0.0015, 4)], g, canto, 0.0008, 2, 0)
    coloca(o, (lugar[0], lugar[1], lugar[2] + g / 2), (0, 0, gira))
    # La cara, apenas encima, con su foto; el cartón nunca queda plano del todo.
    n = 24
    x, y = np.meshgrid(np.linspace(-l + 0.0008, l - 0.0008, n), np.linspace(-l + 0.0008, l - 0.0008, n))
    z = 0.0006 + 0.0010 * (np.abs(x / l) ** 4 + np.abs(y / l) ** 4)
    cara = cosa(nombre, np.stack([x, y, z], -1).reshape(-1, 3), [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)], impreso(nombre, ruta), True)
    uv = cara.data.uv_layers.new(name="UV")
    p = np.empty(len(cara.data.loops), np.int32)
    cara.data.loops.foreach_get("vertex_index", p)
    q = np.stack([(x.ravel() / l + 1) / 2, (y.ravel() / l + 1) / 2], -1)[p]
    uv.data.foreach_set("uv", q.astype(np.float32).ravel())
    coloca(cara, (lugar[0], lugar[1], lugar[2] + g), (0, 0, gira))


def taza(x, y):
    """Café recién servido. El vapor lo pone el sombreador."""
    def esmalte(nombre, desnudo):
        """Esmalte con pecas; abajo, el barro sin esmaltar."""
        t = Tela(nombre)
        v = t.lugar()
        pinta = t.escala(t.nodo("TexVoronoi", {"Vector": v, "Scale": 260.0}).outputs[0], (0.10, 0.25), (0.17, 1.0))
        c = rgb("#e9ddc6")
        if desnudo:
            alto = t.cuenta("ADD", t.cuenta("MULTIPLY", t.nodo("SeparateXYZ", {0: v}).outputs[2], 14.0), t.cuenta("MULTIPLY", t.ruido(30), 0.25))
            c = t.mezcla(t.escala(alto, (0.40, 1.0), (0.46, 0.0)), c, rgb("#8a5f3f"))
        return t.listo(t.cuerpo(t.mezcla(1.0, c, pinta, "MULTIPLY"), 0.28, normal=t.relieve(t.ruido(40, 4), 0.08, 0.002), Coat_Weight=0.5, Coat_Roughness=0.08))
    barro = esmalte("barro", True)
    base = MESA + 0.0040
    perfil = [(0, 0.004), (0.026, 0.004), (0.0275, 0.001), (0.030, 0.001), (0.0335, 0.006), (0.0385, 0.024), (0.0405, 0.050), (0.0410, 0.078), (0.0404, 0.0806), (0.0388, 0.0806), (0.0380, 0.0785), (0.0372, 0.050), (0.0345, 0.022), (0.026, 0.010), (0, 0.009)]
    coloca(torno("taza", perfil, barro, 128), (x, y, base))
    # El asa nace adentro de la pared, arriba y abajo.
    a = math.radians(-28)
    u = Vector((math.cos(a), math.sin(a), 0))
    def asa(r, z):
        return (x + u.x * r, y + u.y * r, base + z)
    tubo("taza", [asa(0.0385, 0.0655), asa(0.0470, 0.0680), asa(0.0600, 0.0660), asa(0.0660, 0.0500), asa(0.0600, 0.0330), asa(0.0480, 0.0230), asa(0.0365, 0.0245)], 0.0046, esmalte("asa", False), seccion=8)
    t = Tela("cafe")
    r = t.nodo("VectorMath", {0: t.lugar(None, (1, 1, 0))}, operation="LENGTH").outputs["Value"]
    espuma = t.escala(t.cuenta("ADD", t.cuenta("MULTIPLY", r, 26.0), t.cuenta("MULTIPLY", t.ruido(90, 5, 0.7), 0.22)), (0.90, rgb("#1a0b05")), (1.02, rgb("#6b3b1a")), (1.12, rgb("#a8713f")))
    coloca(torno("cafe", [(0, 0), (0.0374, 0), (0.0380, 0.0008)], t.listo(t.cuerpo(espuma, 0.06)), 96), (x, y, base + 0.0655))
    # Un portavasos de cuero cosido
    piel = extruye("portavasos", [[(0.052 * math.cos(q), 0.052 * math.sin(q)) for q in np.linspace(0, TAU, 72, endpoint=False)]], 0.0042, cuero("cuero claro", "#6b3f22", "#a06a3e"), 0.0012, 2, MESA)
    piel.location.x, piel.location.y = x, y
    return [(x + 0.047 * math.cos(q), y + 0.047 * math.sin(q)) for q in np.linspace(0, TAU, 60, endpoint=False)]


def escena(carpeta):
    azar = np.random.default_rng(8)
    oro, viejo = laton(), laton("laton viejo", "#cfa25c", (0.28, 0.44))
    t = Tela("negro")
    negro = t.listo(t.cuerpo(rgb("#181513"), 0.32))
    t = Tela("hilo")
    hilo = t.listo(t.cuerpo(rgb("#e2cba6"), 0.8, Sheen_Weight=0.3))

    # ── La mesa: un mantel de lino con sus arrugas ──
    n = 260
    x, y = np.meshgrid(np.linspace(-1.6, 1.6, n), np.linspace(-0.9, 2.0, n))
    z = np.zeros_like(x)
    for _ in range(26):
        a, l, w = azar.uniform(0, math.pi), azar.uniform(0, TAU), azar.uniform(5, 26)
        z += np.sin((x * math.cos(a) + y * math.sin(a)) * w + l + 1.4 * np.sin(x * 2.1 + y * 1.7 + l)) * 0.010 / w
    plancha = np.minimum(np.hypot(np.maximum(np.abs(x - 0.05) - 0.26, 0), np.maximum(np.abs(y) - 0.21, 0)), np.maximum(np.hypot(x - 0.415, y - 0.150) - 0.06, 0))
    z *= np.clip(plancha / 0.10, 0, 1)                                          # abajo de las cosas queda planchado
    caras = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]
    cosa("mantel", np.stack([x, y, z + MESA], -1).reshape(-1, 3), caras, lino("mantel", "#4b5058", "#868c95"), True)

    # ── El mueble ──
    mx, my, fondo = 0.236, 0.190, 0.084
    centro = Vector((0.052, 0.004, 0))
    o = extruye("mueble", [redondo(mx, my, 0.024)], fondo, nogal(), 0.0030, 3, MESA + 0.012)
    o.location.x, o.location.y = centro.x, centro.y
    tapa = MESA + 0.012 + fondo
    piel = extruye("piel", [redondo(mx - 0.010, my - 0.010, 0.017)], 0.0050, cuero("cuero", "#5a331c", "#91592f"), 0.0022, 3, tapa - 0.0016)
    piel.location.x, piel.location.y = centro.x, centro.y
    arriba = tapa + 0.0034
    costura([(centro.x + a, centro.y + b) for a, b in redondo(mx - 0.0175, my - 0.0175, 0.011)], arriba, hilo)
    for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        coloca(torno("pata", [(0, 0), (0.017, 0), (0.019, 0.004), (0.016, 0.012), (0, 0.012)], negro, 48), (centro.x + a * (mx - 0.04), centro.y + b * (my - 0.04), MESA))
    placa = extruye("placa", [redondo(0.040, 0.0110, 0.003, 6)], 0.0016, viejo, 0.0004, 2, 0)
    placa.rotation_euler, placa.location = (math.pi / 2, 0, 0), (centro.x, centro.y - my - 0.0034, tapa - 0.030)
    c = bpy.data.curves.new("nombre", "FONT")
    c.body, c.font, c.size, c.extrude, c.align_x, c.align_y, c.space_character = "ANDROMEDA", bpy.data.fonts.load(str(LETRAS / "AlfaSlabOne-Regular.ttf")), 0.0096, 0.0004, "CENTER", "CENTER", 1.08
    c.materials.append(negro)
    o = bpy.data.objects.new("nombre", c)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler, o.location = (math.pi / 2, 0, 0), (centro.x, centro.y - my - 0.0046, tapa - 0.0304)

    # ── El plato y el disco ──
    plato = torno("plato", [(0, arriba + 0.002), (0.145, arriba + 0.002), (0.1530, arriba + 0.0035), (0.1548, arriba + 0.006), (0.1548, -0.0060), (0.1530, -0.0040), (0.1505, -0.0036), (0, -0.0036)], oro, 256)
    bisela(plato, 0.0006, 2)
    disco = torno("disco", [(0, -0.0026), (DISCO - 0.001, -0.0026), (DISCO, -0.0014), (DISCO - 0.0006, -0.0002), (DISCO - 0.004, 0.0), (0, 0.0)], vinil(), 300, suave=False)
    # Un estabilizador de latón: ahí baila Sudo
    for perfil, m in (([(0, 0), (0.0148, 0), (0.0152, 0.0008), (0.0152, 0.0052), (0.0146, 0.0060), (0.0128, 0.0064), (0.0124, 0.0074), (0, 0.0074)], oro), ([(0, 0.0074), (0.0118, 0.0074), (0.0114, 0.0080), (0, 0.0080)], cuero("suela", "#2b1a12", "#4a2d1c"))):
        torno("peana", perfil, m, 96)
    for i in range(48):
        a = TAU * i / 48
        coloca(caja("peana", (0.0008, 0.0011, 0.0040), oro, 0.0002, 1), (0.0152 * math.cos(a), 0.0152 * math.sin(a), 0.0030), (0, 0, a))

    # ── El brazo ──
    px, py = 0.2130, 0.1080
    for perfil, m in (([(0, 0), (0.027, 0), (0.0275, 0.004), (0.025, 0.007), (0.0165, 0.008), (0, 0.008)], viejo), ([(0, 0.008), (0.0150, 0.008), (0.0150, 0.030), (0.0135, 0.0325), (0, 0.0325)], oro)):
        coloca(torno("pivote", perfil, m, 80), (px, py, arriba))
    zb = arriba + 0.0400
    coloca(torno("pivote", [(0, -0.011), (0.0125, -0.011), (0.0135, -0.009), (0.0135, 0.009), (0.0125, 0.011), (0, 0.011)], negro, 64), (px, py, zb))
    coloca(torno("pivote", [(0, 0.011), (0.008, 0.011), (0.008, 0.0135), (0.0065, 0.0145), (0, 0.0145)], oro, 48), (px, py, zb))
    toca = Vector((0.0800, -0.0660, 0.0))                                       # donde cae la aguja
    va = Vector((toca.x - px, toca.y - py, 0))
    largo, dire = va.length, va.normalized()
    lado = Vector((-dire.y, dire.x, 0))
    def en(u, v=0.0, h=0.0):
        """Un punto a lo largo del brazo: 0 en el pivote y 1 en la aguja."""
        return (px + dire.x * largo * u + lado.x * v, py + dire.y * largo * u + lado.y * v, zb + (0.0155 - zb) * max(0.0, u) + h)
    tubo("brazo", [en(0.02), en(0.10), en(0.24, 0.003), en(0.36, 0.013), en(0.50, 0.017), en(0.64, 0.013), en(0.76, 0.003), en(0.86, 0.0), en(0.90, 0.0)], 0.0042, oro, seccion=10)
    for u0, u1, r, m in ((-0.015, -0.080, 0.0042, oro), (-0.080, -0.215, 0.0150, negro), (-0.074, -0.084, 0.0156, oro), (-0.212, -0.220, 0.0138, oro)):
        bisela(palo("brazo", en(u0), en(u1), r, m, 64), 0.0008, 2)
    giro = math.atan2(dire.y, dire.x)
    baja = math.atan2(zb - 0.0155, largo)
    def pieza(nombre, medidas, u, v, h, m, bisel):
        return coloca(caja(nombre, medidas, m, bisel, 3), en(u, v, h), (0, baja, giro))
    palo("cabeza", en(0.885), en(0.925), 0.0062, viejo, 48)
    pieza("cabeza", (0.040, 0.0170, 0.0030), 0.985, 0, -0.0010, oro, 0.0009)
    t = Tela("granate")
    granate = t.listo(t.cuerpo(rgb("#8f1a14"), 0.18, Coat_Weight=1.0, Coat_Roughness=0.05))
    pieza("cabeza", (0.026, 0.0140, 0.0090), 0.995, 0, -0.0070, granate, 0.0016)
    pieza("cabeza", (0.012, 0.0110, 0.0040), 1.02, 0, -0.0120, negro, 0.0010)
    palo("aguja", en(1.03, 0, -0.0118), (toca.x + dire.x * 0.006, toca.y + dire.y * 0.006, 0.0002), 0.0006, oro, 12, 0.0002)
    tubo("cabeza", [en(0.985, 0.0085, -0.0005), en(0.985, 0.0150, 0.0010), en(0.990, 0.0220, 0.0060)], 0.0009, oro)
    dx, dy = px + 0.012, py - 0.118
    coloca(torno("descansa", [(0.0050, 0), (0.0050, 0.030), (0, 0.030)], viejo, 32), (dx, dy, arriba))
    tubo("descansa", [(dx - 0.011, dy, arriba + 0.040), (dx - 0.010, dy, arriba + 0.033), (dx, dy, arriba + 0.0305), (dx + 0.010, dy, arriba + 0.033), (dx + 0.011, dy, arriba + 0.040)], 0.0022, negro)
    tubo("levanta", [(px + 0.021, py - 0.024, arriba + 0.0045), (px + 0.024, py - 0.036, arriba + 0.012), (px + 0.024, py - 0.060, arriba + 0.018)], 0.0017, oro)
    coloca(bola("levanta", 0.0040, negro, 24), (px + 0.024, py - 0.061, arriba + 0.0183))

    # ── Perillas, el botón y su foquito ──
    def perilla(x, y, r, h, a):
        k = 40
        coloca(torno("perilla", [(0, 0), (r * 1.12, 0), (r * 1.12, 0.0016), (r, 0.0024), (r * 0.96, h - 0.0012), (r * 0.90, h), (r * 0.80, h), (r * 0.78, h - 0.0006), (0, h - 0.0006)], oro, 96), (x, y, arriba))
        for i in range(k):
            b = TAU * i / k
            coloca(caja("perilla", (0.0010, 0.0014, h * 0.72), oro, 0.0003, 1), (x + r * 0.985 * math.cos(b), y + r * 0.985 * math.sin(b), arriba + h * 0.46), (0, 0, b))
        coloca(caja("perilla", (r * 0.50, 0.0014, 0.0008), negro), (x + r * 0.52 * math.cos(a), y + r * 0.52 * math.sin(a), arriba + h), (0, 0, a))
    perilla(0.2320, -0.1350, 0.0160, 0.0150, 2.2)
    perilla(0.1840, -0.1490, 0.0110, 0.0120, 0.9)
    coloca(torno("boton", [(0, 0.0030), (0.0085, 0.0030), (0.0100, 0.0022), (0.0104, 0), (0, 0)], negro, 64), (-0.1530, -0.1500, arriba))
    coloca(aro("boton", 0.0112, 0.0009, oro, 64), (-0.1530, -0.1500, arriba + 0.0006))
    coloca(bola("foquito", 0.0024, brilla("foquito", rgb("#ffb03a"), 30), 24), (-0.1310, -0.1500, arriba + 0.0004))

    # ── Lo demás de la mesa ──
    funda("funda 2", carpeta / "funda-2.png", (-0.395, 0.175, MESA + 0.004), math.radians(-13))
    funda("funda 1", carpeta / "funda-1.png", (-0.352, 0.020, MESA + 0.0085), math.radians(9))
    puntos = taza(0.415, 0.150)
    costura(puntos, MESA + 0.0042, hilo, 0.0062, 0.0040)

    # ── Las luces: la lámpara (cálida, atrás a la izquierda), la ventana (redonda y fría) y un poco del techo ──
    foco("lampara", (-0.55, 0.62, 0.66), (0.02, 0.0, 0), rgb("#ffbf78"), 21.0, 0.26)
    foco("ventana", (1.05, 0.30, 0.80), (0.05, 0, 0), rgb("#a9c4f0"), 10.0, 0.55)
    foco("techo", (0.10, -0.75, 1.5), (0.05, 0, 0), rgb("#ffe9cf"), 9.0, 1.2)
    return disco


def sudo():
    """Trae a Sudo DJ de su propio archivo, del tamaño de un muñequito."""
    antes = set(bpy.data.objects)
    ruta = str(RAIZ / "assets/sudo3d/Sudo.blend")
    with bpy.data.libraries.load(ruta) as (hay, trae):
        trae.collections = [c for c in hay.collections if c == "dj"]
        trae.objects = [o for o in hay.objects if not o.startswith(("piloto_", "super_", "navidad_", "dj_", "llave", "piso", "relleno", "violeta"))]
        trae.actions = ["bailar"]
    s = bpy.context.scene
    for o in trae.objects:
        if o is not None and o.name not in s.collection.objects:
            s.collection.objects.link(o)
    for o in trae.collections[0].objects:
        s.collection.objects.link(o)
        o.hide_render = False
    for o in [o for o in bpy.data.objects if o not in antes and o.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(o)                                              # la luz es la de esta mesa
    esq = bpy.data.objects["esqueleto"]
    d = esq.animation_data or esq.animation_data_create()
    d.action = trae.actions[0]
    d.action_slot = trae.actions[0].slots[0]
    base = bpy.data.objects.new("base", None)
    s.collection.objects.link(base)
    nuevos = [o for o in bpy.data.objects if o not in antes and o is not base]
    bpy.context.view_layer.update()
    for o in nuevos:
        if o.parent is None or o.parent not in nuevos:
            m = o.matrix_world.copy()
            o.parent = base
            o.matrix_parent_inverse = Matrix()
            o.matrix_world = m
    base.location, base.scale = (0, 0, 0.0080), (0.048,) * 3
    return base, nuevos


def main():
    salida, que, ancho = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
    s = empezar(ancho, round(ancho * 9 / 16), int(os.environ.get("MUESTRAS", 64)))
    mundo(rgb("#3a3230"), 0.35)
    disco = escena(salida)
    c = camara("PERSP", OJO, MIRA, "Y")
    c.data.sensor_fit, c.data.angle = "HORIZONTAL", ANGULO

    def nombre(o):
        return o.name.split(".")[0]

    def cosas():
        return [o for o in bpy.data.objects if o.type not in ("CAMERA", "LIGHT")]

    if que == "figurin":
        base, suyas = sudo()
        s.render.fps = 30
        for o in cosas():
            if o not in suyas and o is not base:
                o.visible_camera = False
                o.hide_render = nombre(o) == "peana"                            # sus patas quedan a ras
        bpy.data.objects["techo"].data.energy *= 2.2
        # La cámara entera, pero solo el pedacito donde está él
        from bpy_extras.object_utils import world_to_camera_view
        bpy.context.view_layer.update()
        m = world_to_camera_view(s, c, Vector((0, 0, 0.0300)))
        medio = 0.0340 / (2 * (Vector((0, 0, 0.03)) - OJO).length * math.tan(ANGULO / 2))
        s.render.resolution_x = round(ancho / (2 * medio))
        s.render.resolution_y = round(s.render.resolution_x * 9 / 16)
        s.render.use_border = s.render.use_crop_to_border = True
        s.render.border_min_x, s.render.border_max_x = m.x - medio, m.x + medio
        s.render.border_min_y, s.render.border_max_y = m.y - medio * 16 / 9, m.y + medio * 16 / 9
        s.render.film_transparent = True
        print("centro en la foto:", m.x, 1 - m.y, "medio:", medio, flush=True)
        cuadros = [int(k) for k in os.environ.get("CUADROS", "").split(",") if k] or range(VUELTA)
        for k in cuadros:
            f = 1 + 60 * k / VUELTA
            s.frame_set(int(f), subframe=f - int(f))
            base.rotation_euler.z = -TAU * k / VUELTA
            x = retrata()
            np.save(salida / f"figurin-{k:02d}.npy", x.astype(np.float16))
            print(k, x.shape, flush=True)
        return

    # 1. La mesa. Sudo todavía no está: su sombra la hace un trompo de su tamaño, que no se ve.
    trompo = torno("trompo", [(0, 0.0085), (0.009, 0.0085), (0.0134, 0.016), (0.0130, 0.026), (0.0140, 0.034), (0.0130, 0.044), (0.006, 0.051), (0, 0.052)], None, 48)
    trompo.visible_camera = trompo.visible_glossy = False
    c.data.dof.use_dof, c.data.dof.focus_distance, c.data.dof.aperture_fstop = True, (Vector((0.04, -0.03, 0)) - OJO).length, 5.6
    foto = retrata()[:, :, :3]
    # 2. Cuánta luz le llega al disco (blanco y mate), con las sombras de lo que tiene encima
    c.data.dof.use_dof = False
    t = Tela("blanco")
    disco.data.materials[0] = t.listo(t.nodo("BsdfDiffuse", {"Color": (1, 1, 1, 1)}))
    for o in cosas():
        o.visible_camera = nombre(o) == "disco"
    s.render.film_transparent = True
    llega = retrata()[:, :, :3]
    # 3. Lo que le pasa por encima
    for o in cosas():
        o.hide_render = nombre(o) not in ENCIMA
        o.visible_camera = True
    s.cycles.samples = 64
    encima = retrata()[:, :, 3]
    np.savez(salida / "crudo.npz", foto=foto.astype(np.float16), llega=llega.astype(np.float16), encima=encima.astype(np.float16))
    cv2.imwrite(str(salida / "prueba.jpg"), (a_pantalla(1 - np.exp(-foto * 1.6)) * 255).round().astype(np.uint8)[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])


if __name__ == "__main__":
    main()
