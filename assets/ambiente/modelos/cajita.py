#!/usr/bin/env python3
"""La cajita de música: se abre tanto como el volumen, y por dentro gira su cilindro.

    cajita.py CARPETA [ESCALA] [CUADRO…] [chico]

Un cuadro por cada apertura de la tapa (ABRE, en grados) y cajita.json con dónde va el cilindro en la foto: los pines
los dibuja el widget encima, porque la cámara es ortográfica y se calculan con una suma. Por dentro es una de verdad:
el tambor de la cuerda, el cilindro, el peine de acero con sus dientes de grave a agudo y el regulador de aspas.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from vitrina import *  # noqa: E402,F403

ANCHO, FONDO, ALTO, TABLA = 1.50, 0.98, 0.54, 0.075
TAPA = 0.115                                 # lo gruesa que es
# Cerrada, dos que van de paso y una por cada 5 % de volumen.
ABRE = [0.0, 7.0, 14.0, *(round(104 * (v / 20) ** 0.55, 2) for v in range(1, 21))]
CILINDRO = Vector((0.06, 0.15, 0.392))       # el centro de su eje
LARGO, RADIO = 0.72, 0.135
GIRO = math.radians(-11)                    # vuelta hacia el caracol


def acero(nombre="acero", hexa="#c9cdd2", aspera=0.26):
    t = Tela(nombre)
    return t.listo(t.cuerpo(rgb(hexa), t.escala(t.ruido(14, 4, 0.6, estira=(1, 22, 1)), (0.3, aspera), (0.8, aspera + 0.12)), 1.0))


def terciopelo(nombre="terciopelo", hexa="#2b1c52"):
    t = Tela(nombre)
    r = t.ruido(26, 6, 0.65)
    return t.listo(t.cuerpo(t.mezcla(r, rgb(hexa, 0.75), rgb(hexa, 1.35)), 0.95, normal=t.relieve(r, 0.25, 0.01), Sheen_Weight=0.9, Sheen_Roughness=0.35, Sheen_Tint=rgb("#a493ff")))


def cartulina():
    """La tarjeta de la tapa: cinco pentagramas impresos en crema, con su marco."""
    t = Tela("cartulina")
    s = t.nodo("SeparateXYZ", {0: t.lugar()})
    x, y = s.outputs[0], s.outputs[1]
    papel = t.escala(t.ruido(7, 6, 0.65), (0.3, rgb("#ead9b6")), (0.7, rgb("#f8ecd2")))
    # Tres sistemas de cinco líneas: la distancia a la línea más cercana, solo donde toca.
    def entre(v, a, b):
        return t.cuenta("MULTIPLY", t.cuenta("GREATER_THAN", v, a), t.cuenta("LESS_THAN", v, b))
    tinta = 0.0
    for centro in (-0.17, 0.0, 0.17):
        for k in range(-2, 3):
            tinta = t.cuenta("MAXIMUM", tinta, entre(y, centro + k * 0.021 - 0.0022, centro + k * 0.021 + 0.0022))
    tinta = t.cuenta("MULTIPLY", tinta, entre(x, -0.46, 0.46))
    marco = t.cuenta("MAXIMUM", t.cuenta("SUBTRACT", t.cuenta("ABSOLUTE", x), 0.52), t.cuenta("SUBTRACT", t.cuenta("ABSOLUTE", y), 0.29))
    tinta = t.cuenta("MAXIMUM", tinta, entre(marco, -0.008, 0.0))
    return t.listo(t.cuerpo(t.mezcla(t.cuenta("MULTIPLY", tinta, 0.82), papel, rgb("#4a2c1c")), 0.72))


def notas(padre):
    """Las notas de la tarjeta: un compás del vals en cada sistema."""
    tinta = Tela("tinta")
    tinta = tinta.listo(tinta.cuerpo(rgb("#3a2116"), 0.6))
    for j, altos in enumerate(((0, 2, 4, 3, 1, 2, 5, 4), (4, 3, 5, 6, 2, 3, 1, 0), (1, 4, 2, 5, 3, 6, 4, 2))):
        for i, a in enumerate(altos):
            x, y = -0.38 + i * 0.108 + 0.02 * math.sin(i * 2.1 + j), (0.17, 0.0, -0.17)[j] + (a - 3) * 0.0105
            o = coloca(bola("nota", 0.0135, tinta, 14), (x, y, 0.004), (0, 0, 0.5), (1.3, 0.92, 0.2))
            p = coloca(caja("plica", (0.0045, 0.062, 0.002), tinta), (x + 0.0145, y + 0.033, 0.004))
            for q in (o, p):
                q.parent = padre


def tornillo(lugar, radio=0.030, gira=0.4):
    azul = acero("azul", "#4b6fb5", 0.18)
    o = coloca(torno("tornillo", [(0, 0), (radio, 0), (radio, 0.010), (radio * 0.75, 0.020), (0, 0.022)], azul, 32), lugar)
    n = Tela("ranura")
    r = coloca(caja("ranura", (radio * 1.9, 0.007, 0.004), n.listo(n.cuerpo((0.01, 0.01, 0.015, 1), 0.7))), (lugar[0], lugar[1], lugar[2] + 0.021), (0, 0, gira))
    return o, r


def mueble():
    ma, claro, la, te = nogal("madera", oscuro=0.92), nogal("claro", oscuro=2.4), laton(), terciopelo()
    x, y = ANCHO / 2, FONDO / 2
    caja_ = []
    base = 0.045                             # lo que la levantan las patitas
    alto = ALTO - base
    q = 0.010                                # el bisel de una curva crece hacia afuera: se descuenta
    fx, fy, dentro_x, dentro_y = x - q, y - q, x - TABLA + q, y - TABLA + q
    marco = extruye("paredes", [[(-fx, -fy), (fx, -fy), (fx, fy), (-fx, fy)], [(-dentro_x, -dentro_y), (-dentro_x, dentro_y), (dentro_x, dentro_y), (dentro_x, -dentro_y)]],
                    alto, ma, q, 3, base)
    caja_.append(marco)
    coloca(caja("piso-caja", (ANCHO - 0.04, FONDO - 0.04, 0.05), ma), (0, 0, base + 0.03))
    coloca(caja("forro", (ANCHO - 2 * TABLA, FONDO - 2 * TABLA, 0.02), te), (0, 0, base + 0.065))
    # El zócalo, con su moldura, y las cuatro patitas de latón.
    coloca(caja("zocalo", (ANCHO + 0.05, FONDO + 0.05, 0.075), ma, 0.022, 4), (0, 0, base + 0.03))
    for sx in (-1, 1):
        for sy in (-1, 1):
            coloca(bola("pata", 0.048, la, 28), (sx * (x - 0.07), sy * (y - 0.07), 0.040), escala=(1, 1, 0.85))
    # El filete de madera clara alrededor del frente, embutido.
    f = -y - 0.0012
    ax, az, g = x - 0.085, (base + 0.125, ALTO - 0.060), 0.013
    for z in az:
        coloca(caja("filete", (2 * ax + g, 0.004, g), claro), (0, f, z))
    for sx in (-1, 1):
        coloca(caja("filete", (g, 0.004, az[1] - az[0]), claro), (sx * ax, f, sum(az) / 2))
    # En medio, embutida en nácar, la espiral del caracol.
    na = Tela("nacar")
    na = na.listo(na.cuerpo(rgb("#f4efe8"), 0.18, Coat_Weight=0.6, Coat_Roughness=0.06, Thin_Film_Thickness=420.0, Thin_Film_IOR=1.45))
    cz = sum(az) / 2
    a = np.linspace(-1.62 * TAU, 0, 150)
    r = 0.112 * np.exp(math.log(3.0) / TAU * a)
    g = r * 0.155 * np.clip((-a) / 0.5, 0, 1) ** 0.6
    lejos = [((r[i] + g[i]) * math.cos(a[i] + 0.5) + 0.018, (r[i] + g[i]) * math.sin(a[i] + 0.5) + 0.004) for i in range(150)]
    cerca = [((r[i] - g[i]) * math.cos(a[i] + 0.5) + 0.018, (r[i] - g[i]) * math.sin(a[i] + 0.5) + 0.004) for i in range(150)]
    coloca(extruye("espiral", [lejos + cerca[::-1]], 0.004, na), (0, f, cz), (math.pi / 2, 0, 0))
    # La mariposa de la cuerda, a la izquierda.
    palo("eje", (-x, 0.05, 0.30), (-x - 0.10, 0.05, 0.30), 0.022, la)
    for s in (-1, 1):
        coloca(aro("ala", 0.050, 0.016, la, 40, 12), (-x - 0.115, 0.05 + s * 0.012, 0.30 + s * 0.058), (0, math.pi / 2, 0.35))


def maquina():
    la, ac, bruno = laton("laton-m", "#eec57c", (0.16, 0.28)), acero(), acero("bruno", "#8f959d", 0.34)
    z0 = 0.212
    coloca(caja("platina", (1.28, 0.74, 0.030), la, 0.008), (0, 0.01, z0))
    c = CILINDRO
    # El cilindro, con sus tapas y su eje.
    o = palo("cilindro", c - Vector((LARGO / 2, 0, 0)), c + Vector((LARGO / 2, 0, 0)), RADIO, la, 96)
    bisela(o, 0.006, 2)
    for s in (-1, 1):
        palo("eje", c + Vector((s * LARGO / 2, 0, 0)), c + Vector((s * (LARGO / 2 + 0.055), 0, 0)), 0.026, ac)
        coloca(caja("soporte", (0.030, 0.13, 0.25), la, 0.008), (c.x + s * (LARGO / 2 + 0.040), c.y, z0 + 0.120))
    # El tambor de la cuerda, con su corona dentada.
    t = Vector((c.x - LARGO / 2 - 0.175, c.y + 0.005, 0.380))
    palo("tambor", t - Vector((0.085, 0, 0)), t + Vector((0.075, 0, 0)), 0.128, la, 64)
    dientes = []
    for i in range(44 * 4):
        a = TAU * i / (44 * 4)
        r = 0.146 if i % 4 in (1, 2) else 0.131
        dientes.append((r * math.cos(a), r * math.sin(a)))
    coloca(extruye("corona", [dientes], 0.022, la, 0.002), (t.x + 0.088, t.y, t.z), (0, math.pi / 2, 0))
    palo("tapita", t - Vector((0.095, 0, 0)), t - Vector((0.085, 0, 0)), 0.060, bruno, 40)
    # El regulador: un tornillo sin fin con sus aspas.
    r = Vector((c.x + LARGO / 2 + 0.150, c.y - 0.02, 0.0))
    coloca(caja("torre", (0.11, 0.16, 0.13), la, 0.008), (r.x, r.y, z0 + 0.070))
    palo("sinfin", (r.x, r.y, z0 + 0.13), (r.x, r.y, z0 + 0.30), 0.012, ac)
    for k in range(5):
        coloca(aro("rosca", 0.013, 0.005, ac, 24, 8), (r.x, r.y, z0 + 0.150 + 0.017 * k), (0.25, 0, 0))
    coloca(caja("aspas", (0.120, 0.006, 0.050), ac), (r.x, r.y, z0 + 0.268), (0, 0, 0.6))
    # El peine: una placa de acero y sus dientes, los graves más largos. Las puntas llegan a los pines.
    n, x0, x1 = 30, c.x - LARGO / 2 + 0.030, c.x + LARGO / 2 - 0.030
    borde = -0.215
    coloca(caja("talon", (LARGO + 0.02, 0.140, 0.085), la, 0.008), (c.x, borde - 0.055, z0 + 0.055))
    coloca(caja("placa", (LARGO + 0.01, 0.125, 0.030), ac, 0.004), (c.x, borde - 0.055, z0 + 0.110))
    punta = c.y - RADIO - 0.018
    for i in range(n):
        x = x0 + (x1 - x0) * i / (n - 1)
        largo = (punta - borde) + 0.030 * (1 - i / (n - 1))
        coloca(caja("diente", (0.0155, largo, 0.016), ac), (x, punta - largo / 2, z0 + 0.118), (0.0, 0, 0))
    for q in (-0.24, 0.0, 0.24):
        tornillo((c.x + q, borde - 0.060, z0 + 0.124), gira=0.4 + 2 * q)


def tapa():
    """Con las bisagras en el canto de atrás: gira alrededor de su orilla."""
    eje = bpy.data.objects.new("bisagra", None)
    bpy.context.scene.collection.objects.link(eje)
    eje.location = (0, FONDO / 2, ALTO)
    ma, claro, te, la = nogal("madera-tapa", oscuro=0.92), nogal("claro-tapa", oscuro=2.4), terciopelo("forro-tapa"), laton("laton-t")
    piezas = [coloca(caja("tabla", (ANCHO + 0.03, FONDO + 0.03, TAPA), ma, 0.030, 5), (0, -FONDO / 2, TAPA / 2 + 0.004)),
              coloca(caja("forro", (ANCHO - 0.20, FONDO - 0.20, 0.010), te, 0.003), (0, -FONDO / 2, 0.001))]
    tarjeta = coloca(caja("tarjeta", (1.10, 0.64, 0.004), cartulina()), (0, -FONDO / 2, -0.006), (math.pi, 0, 0))
    notas(tarjeta)
    piezas.append(tarjeta)
    ax, ay, g, z = ANCHO / 2 - 0.10, FONDO / 2 - 0.10, 0.013, TAPA + 0.0045
    for s in (-1, 1):
        piezas.append(coloca(caja("filete", (2 * ax + g, g, 0.003), claro), (0, -FONDO / 2 + s * ay, z)))
        piezas.append(coloca(caja("filete", (g, 2 * ay, 0.003), claro), (s * ax, -FONDO / 2, z)))
    piezas.append(coloca(caja("broche", (0.105, 0.016, 0.085), la, 0.007), (0, -FONDO - 0.020, 0.018)))
    piezas.append(coloca(bola("boton", 0.020, la, 20), (0, -FONDO - 0.034, -0.002)))
    # La bisagra de piano: corre de lado a lado y junta la tapa con la caja.
    largo = ANCHO - 0.10
    piezas.append(coloca(caja("hoja", (largo, 0.036, 0.006), la, 0.002), (0, -0.026, -0.001)))
    coloca(caja("hoja-caja", (largo, 0.036, 0.006), la, 0.002), (0, FONDO / 2 - 0.026, ALTO + 0.001))
    n = 21
    for k in range(n):
        a = -largo / 2 + largo * k / n
        palo("nudillo", (a + 0.002, FONDO / 2, ALTO + 0.004), (a + largo / n - 0.002, FONDO / 2, ALTO + 0.004), 0.0150, la)
    palo("perno", (-largo / 2, FONDO / 2, ALTO + 0.004), (largo / 2, FONDO / 2, ALTO + 0.004), 0.0125, la)
    for o in piezas:
        if o.parent is None:
            o.parent = eje
    return eje


def main():
    destino = Path(sys.argv[1])
    escala = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    cuales = [int(x) for x in sys.argv[3:] if x.isdigit()] or range(len(ABRE))
    escena(ANCHO_CAJA, ALTO_CAJA, escala)
    mueble()
    maquina()
    eje = tapa()
    # La luz de adentro, tibia: sale por la rendija y alumbra la tarjeta.
    vela((-0.36, -0.36, 0.44), 0.05, 1.3)
    vela((0.42, -0.36, 0.44), 0.05, 1.3)
    m = Matrix.Rotation(GIRO, 4, "Z")
    for o in list(bpy.context.scene.objects):
        if o.parent is None and o.type != "CAMERA" and o.name.split(".")[0] not in ("ventana", "relleno", "contra", "piso"):
            bpy.context.view_layer.update()
            o.matrix_world = m @ o.matrix_world
    destino.mkdir(parents=True, exist_ok=True)
    for i in cuales:
        eje.rotation_mode = "QUATERNION"
        eje.rotation_quaternion = (m @ Matrix.Rotation(-math.radians(ABRE[i]), 4, "X")).to_quaternion()
        bpy.context.view_layer.update()
        guarda(destino / f"cajita-{i:02d}.png")
        print("cajita", i, ABRE[i], flush=True)
    # El cilindro en la foto: un punto de su cara es origen + x·largo + (cos a)·atras + (sen a)·arriba, y se ve si su
    # normal mira a la cámara: (cos a)·mira[0] + (sen a)·mira[1] > 0.
    o, x, y, z = (Vector(p) for p in en_foto(m, [CILINDRO, CILINDRO + Vector((LARGO, 0, 0)), CILINDRO + Vector((0, RADIO, 0)), CILINDRO + Vector((0, 0, RADIO))], ANCHO_CAJA, ALTO_CAJA))
    hacia = Vector((0, -math.cos(BAJA), math.sin(BAJA)))
    mira = [round((m.to_3x3() @ Vector((0, 1, 0))).dot(hacia), 4), round(hacia.z, 4)]
    json.dump({"ancho": ANCHO_CAJA, "alto": ALTO_CAJA, "escala": escala, "abre": ABRE, "origen": [round(q, 2) for q in o],
               "largo": [round(q, 2) for q in x - o], "atras": [round(q, 2) for q in y - o], "arriba": [round(q, 2) for q in z - o], "mira": mira}, open(destino / "cajita.json", "w"))


main()
