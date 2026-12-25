#!/usr/bin/env python3
"""El laboratorio donde viven los metales de Mercury: lo que se refleja en las gotas y en el planetario.

    laboratorio.py CARPETA [noche|dia]

Es un cuarto redondo con cúpula. Arriba, a la izquierda, una ventana redonda (de noche, la luna entre nubes);
alrededor, repisas con frascos, un candil con velas y un horno encendido. La foto se toma desde la mesa y
mirando hacia arriba, con un lente que ve medio mundo; en ella x crece a la derecha y y hacia arriba.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from comun import *  # noqa: E402,F403

LADO = 768
VENTANA = Vector((-0.42, 0.40, 1.0)).normalized()      # hacia dónde queda, vista desde la mesa


def materiales(dia):
    m = {}
    t = Tela("pared")
    r = t.ruido(2.2, 6, 0.6)
    if dia:
        c = t.escala(r, (0.25, rgb("#c3c7ce")), (0.75, rgb("#efeff0")))
    else:
        c = t.escala(r, (0.25, rgb("#8f949c")), (0.75, rgb("#cfd1d3")))
    m["pared"] = t.listo(t.cuerpo(c, 0.85, normal=t.relieve(t.ruido(14, 8, 0.7), 0.5, 0.02)))
    t = Tela("madera")
    v = t.ruido(3.0, 6, 0.6, estira=(1, 1, 14), tuerce=0.6)
    c = t.escala(v, (0.3, rgb("#a97a42" if dia else "#2a170c")), (0.7, rgb("#dcb27a" if dia else "#6b4022")))
    m["madera"] = t.listo(t.cuerpo(c, 0.42, normal=t.relieve(v, 0.25, 0.01)))
    t = Tela("oro")
    m["oro"] = t.listo(t.cuerpo(rgb("#e3b45a"), t.escala(t.ruido(9, 5), (0.3, 0.16), (0.8, 0.34)), 1.0))
    t = Tela("fierro")
    m["fierro"] = t.listo(t.cuerpo(rgb("#2b2a2c"), 0.5, 0.9))
    t = Tela("cera")
    m["cera"] = t.listo(t.cuerpo(rgb("#f4e3c0"), 0.45, Subsurface_Weight=0.4, Subsurface_Radius=(0.02, 0.012, 0.006), Emission_Color=rgb("#ff9a3c"), Emission_Strength=0.0 if dia else 0.35))
    m["estrella"] = brilla("estrella", rgb("#ffc65a"), 2.6 if dia else 2.2)
    m["llama"] = brilla("llama", rgb("#ffb45a"), 90)
    m["brasa"] = brilla("brasa", rgb("#ff3a1c"), 9)
    m["vidrio"] = vidrio("vidrio", (0.97, 1, 0.98, 1))
    for n, h in dict(rubi="#c21a17", ambar="#d97c18", jade="#2f8a58", azul="#355fa8", malva="#7a4a9c", clara="#c4d0cc").items():
        t = Tela(n)
        m[n] = t.listo(t.cuerpo(rgb(h), 0.05, Transmission_Weight=0.85, IOR=1.36, Emission_Color=rgb(h), Emission_Strength=0.05 if dia else 0.05 if n == "clara" else 0.17))
    t = Tela("hoja")
    m["hoja"] = t.listo(t.cuerpo(t.escala(t.ruido(6), (0.3, rgb("#2f5a24")), (0.7, rgb("#7fae48"))), 0.45, Subsurface_Weight=0.2))
    t = Tela("libro")
    i = t.nodo("ObjectInfo").outputs["Random"]
    c = t.escala(i, (0.0, rgb("#5a1614")), (0.25, rgb("#1f3a2c")), (0.5, rgb("#6e4a1c")), (0.75, rgb("#22284e")), (1.0, rgb("#3a1f3c")), tipo="CONSTANT")
    m["libro"] = t.listo(t.cuerpo(c, 0.6, normal=t.relieve(t.ruido(40, 4), 0.2, 0.004)))
    return m


def cielo(dia):
    """Lo que se ve por la ventana."""
    t = Tela("cielo")
    v = t.nodo("NewGeometry").outputs["Position"]
    n = t.nodo("VectorMath", operation="NORMALIZE")
    t.pon(n.inputs[0], v)
    dire = n.outputs[0]
    luna = (VENTANA + Vector((0.06, 0.07, 0.0))).normalized()
    p = t.nodo("VectorMath", operation="DOT_PRODUCT")
    t.pon(p.inputs[0], dire)
    t.pon(p.inputs[1], tuple(luna))
    lejos = t.cuenta("ARCCOSINE", t.cuenta("MINIMUM", p.outputs["Value"], 0.999999))
    nube = t.ruido(3.4, 9, 0.62, donde=dire, estira=(1.0, 1.7, 1.2), tuerce=0.5)
    if dia:
        c = t.mezcla(t.escala(nube, (0.38, 0.0), (0.62, 1.0)), rgb("#8fc0e8", 3.4), rgb("#fff4e0", 8.5))
        f = 1.0
    else:
        cerca = t.cuenta("EXPONENT", t.cuenta("MULTIPLY", lejos, -5.5))
        fondo = t.mezcla(t.escala(nube, (0.36, 0.0), (0.64, 1.0)), rgb("#0c1a34", 0.9), rgb("#a8bcdc", 1.0))
        c = t.mezcla(1.0, fondo, t.mezcla(cerca, rgb("#38507c", 0.9), rgb("#f2f4ff", 7.5)), "MULTIPLY")
        mar = t.ruido(16, 5, 0.6, donde=dire)
        disco = t.escala(lejos, (0.060, 1.0), (0.064, 0.0))
        c = t.mezcla(disco, c, t.mezcla(t.escala(mar, (0.4, 0.0), (0.6, 1.0)), rgb("#cfd8ea", 9), rgb("#fbf8ee", 17)))
        f = 1.0
    b = bola("cielo", 60, t.listo(t.nodo("Emission", {"Color": c, "Strength": f})), 32)
    b.visible_shadow = False


def cuarto(m, dia, filas=(0.16, 0.52, 0.88)):
    R, centro = 3.3, Vector((0, 0, 0.55))
    # La cúpula es una esfera con un hueco: el torno gira alrededor del eje de la ventana.
    eje = (VENTANA * 3.2 - centro).normalized()
    giro = eje.to_track_quat("Z", "Y")

    def en_eje(o):
        o.rotation_mode, o.rotation_quaternion, o.location = "QUATERNION", giro, centro
        return o

    hueco = 0.40
    en_eje(torno("cupula", [(R * math.sin(a), R * math.cos(a)) for a in np.linspace(hueco, math.pi, 60)], m["pared"], 160))
    en_eje(torno("canto", [(R * math.sin(hueco) * k, R * math.cos(hueco) * k) for k in np.linspace(1.0, 1.16, 5)], m["pared"], 160))
    # El marco: tres molduras de oro, con volumen.
    r, z = R * math.sin(hueco), R * math.cos(hueco)
    perfil = [(r + 0.17, z - 0.02), (r + 0.17, z - 0.09), (r + 0.14, z - 0.12), (r + 0.10, z - 0.12), (r + 0.085, z - 0.09), (r + 0.05, z - 0.09), (r + 0.035, z - 0.15), (r - 0.02, z - 0.15), (r - 0.045, z - 0.11), (r - 0.05, z + 0.05)]
    marco = en_eje(torno("marco", perfil, m["oro"], 160))
    bisela(marco, 0.012, 3, 20)
    en_eje(aro("vara", r - 0.13, 0.014, m["oro"])).location = centro + eje * z
    for i in range(24):
        a = TAU * i / 24
        b = en_eje(bola("remache", 0.021, m["oro"], 16))
        b.location = centro + giro @ Vector(((r + 0.12) * math.cos(a), (r + 0.12) * math.sin(a), z - 0.12))
    # Los nervios salen de la ventana como rayos.
    for i in range(16):
        a = TAU * (i + 0.5) / 16
        puntos = [centro + giro @ Vector((math.cos(a) * R * 0.985 * math.sin(t), math.sin(a) * R * 0.985 * math.sin(t), R * 0.985 * math.cos(t))) for t in np.linspace(hueco + 0.07, 2.2, 14)]
        tubo("nervio", puntos, 0.024, m["oro"])
    # Y entre los nervios, estrellas de oro.
    azar = np.random.default_rng(11)
    for _ in range(150):
        a, t, k = azar.uniform(0, TAU), hueco + 0.18 + 1.5 * azar.random() ** 0.8, azar.uniform(0.026, 0.062)
        punta = [((k if j % 2 == 0 else k * 0.42) * math.cos(TAU * j / 10), (k if j % 2 == 0 else k * 0.42) * math.sin(TAU * j / 10)) for j in range(10)]
        o = extruye("estrella", [punta], 0.006, m["estrella"])
        fuera = Vector((math.cos(a) * math.sin(t), math.sin(a) * math.sin(t), math.cos(t)))
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = giro @ (-fuera).to_track_quat("Z", "Y")
        o.location = centro + giro @ (fuera * R * 0.992)
    # El muro y sus repisas.
    torno("muro", [(2.75, -1.0), (2.75, 1.30)], m["pared"], 128)
    torno("cornisa", [(2.76, 1.24), (2.52, 1.26), (2.50, 1.33), (2.56, 1.40), (2.90, 1.42)], m["madera"], 128, suave=False)
    azar = np.random.default_rng(4)
    formas = [
        [(0, 0), (0.060, 0), (0.075, 0.02), (0.075, 0.06), (0.05, 0.10), (0.018, 0.13), (0.018, 0.20), (0.024, 0.205)],
        [(0, 0), (0.050, 0.004), (0.085, 0.05), (0.085, 0.09), (0.045, 0.14), (0.016, 0.16), (0.016, 0.25), (0.024, 0.255)],
        [(0, 0), (0.090, 0), (0.092, 0.012), (0.022, 0.16), (0.018, 0.21), (0.026, 0.215)],
        [(0, 0), (0.042, 0), (0.042, 0.17), (0.030, 0.19), (0.030, 0.22), (0.036, 0.225)],
    ]
    colores = ["rubi", "ambar", "jade", "azul", "malva", "clara", "ambar", "rubi"]
    for z in filas:
        torno("repisa", [(2.74, z), (2.40, z), (2.395, z + 0.012), (2.40, z + 0.03), (2.74, z + 0.03)], m["madera"], 128, suave=False)
        a = azar.uniform(0, 0.1)
        while a < TAU:
            que = azar.random()
            if abs((a + 0.25) % TAU - 0.25) < 0.34 and z < 0.6:       # ahí va el horno
                a += 0.05
                continue
            if que < 0.36:
                k = azar.uniform(0.9, 1.35)
                forma = formas[azar.integers(len(formas))]
                o = torno("frasco", [(r * k, h * k) for r, h in forma], m["clara" if dia else colores[azar.integers(len(colores))]] if azar.random() < 0.25 else m[colores[azar.integers(len(colores))]], 28)
                coloca(o, (2.55 * math.cos(a), 2.55 * math.sin(a), z + 0.031))
                a += 0.09 * k
            elif que < 0.86:
                for _ in range(azar.integers(3, 8)):
                    g, h = azar.uniform(0.028, 0.055), azar.uniform(0.18, 0.27)
                    o = caja("libro", (0.17, g, h), m["libro"], 0.004, 1)
                    coloca(o, (2.55 * math.cos(a), 2.55 * math.sin(a), z + 0.031 + h / 2), (0, 0, a))
                    a += (g + 0.004) / 2.5
            elif dia:
                for _ in range(26):
                    b, c = azar.uniform(0, TAU), azar.uniform(0.1, 0.30)
                    o = cosa("hoja", [(0, 0, 0), (0.035, 0.05, 0.01), (0, 0.13, -0.01), (-0.035, 0.05, 0.01)], [(0, 1, 2, 3)], m["hoja"])
                    coloca(o, (2.52 * math.cos(a) + c * 0.3 * math.cos(b), 2.52 * math.sin(a) + c * 0.3 * math.sin(b), z + c), (azar.uniform(-0.8, 0.8), azar.uniform(-0.8, 0.8), b))
                a += 0.13
            else:
                vela(m, (2.50 * math.cos(a), 2.50 * math.sin(a), z + 0.031), azar.uniform(0.08, 0.16), True)
                a += 0.10
            a += azar.uniform(0.01, 0.06)


def vela(m, p, alto, encendida=True, radio=0.022):
    perfil = [(0, alto - 0.004), (radio * 0.7, alto - 0.004), (radio * 0.95, alto + 0.002), (radio, alto - 0.004), (radio * 1.02, 0.01), (radio * 1.5, 0)]
    coloca(torno("vela", perfil, m["cera"], 24), p)
    if encendida:
        f = [(0, 0), (0.007, 0.006), (0.0105, 0.017), (0.0085, 0.032), (0.004, 0.047), (0, 0.060)]
        coloca(torno("llama", f, m["llama"], 16), (p[0], p[1], p[2] + alto + 0.006), escala=1.25)


def candil(m, dia):
    """Un aro con ocho velas que cuelga a la derecha de la mesa."""
    c, r = Vector((1.02, -0.30, 1.75)), 0.52
    coloca(aro("candil", r, 0.020, m["oro"]), c)
    coloca(aro("candil2", r * 0.93, 0.008, m["oro"]), c + Vector((0, 0, 0.035)))
    for i in range(8):
        a = TAU * i / 8
        p = c + Vector((r * math.cos(a), r * math.sin(a), 0))
        coloca(torno("platito", [(0, 0.022), (0.030, 0.022), (0.046, 0.034), (0.049, 0.032), (0.034, 0.014), (0, 0.010)], m["oro"], 32), p)
        vela(m, (p.x, p.y, p.z + 0.024), 0.13, not dia, 0.017)
        if i % 2 == 0:
            palo("tirante", p, c + Vector((0, 0, 0.62)), 0.005, m["oro"], 10)
    palo("cadena", c + Vector((0, 0, 0.62)), c + Vector((0, 0, 1.9)), 0.007, m["oro"], 10)
    coloca(bola("nudo", 0.035, m["oro"], 24), c + Vector((0, 0, 0.62)))


def horno(m, dia):
    """El atanor: un horno de ladrillo con la boca encendida, a la derecha."""
    arco = [(0.17 * math.cos(a), 0.10 + 0.17 * math.sin(a)) for a in np.linspace(0, math.pi, 24)]
    boca = [(0.17, -0.12)] + arco + [(-0.17, -0.12)]
    fuera = [(0.40, -0.55), (0.40, 0.42), (0.30, 0.50), (-0.30, 0.50), (-0.40, 0.42), (-0.40, -0.55)]
    t = Tela("ladrillo")
    n = t.nodo("TexBrick", {"Vector": t.lugar(), "Color1": rgb("#7a3524"), "Color2": rgb("#54261c"), "Mortar": rgb("#2c2320"), "Scale": 9.0, "Mortar Size": 0.012})
    frente = extruye("horno", [fuera, boca], 0.30, t.listo(t.cuerpo(n.outputs[0], 0.85, normal=t.relieve(n.outputs[1], -0.6, 0.02))))
    frente.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
    frente.location = (2.36, 0.0, 0.10)
    coloca(caja("fuego", (0.02, 0.40, 0.48), m["brasa"]), (2.50, 0.0, 0.10))


def alumbra(m, dia):
    """La luz de la ventana, la que rebota en el piso y la de las velas."""
    # La luz que de verdad entra por la ventana, para que no todo salga del azar de los rayos.
    luz = foco("ventana", VENTANA * 4.4, (0, 0, 0), rgb("#fffaf0" if dia else "#b9ccf0"), 620 if dia else 190, 2.6)
    todas = [luz]
    if not dia:
        # La luna rebota en el piso y aclara la bóveda; las velas de la cornisa le dan calor por la orilla.
        for i in range(10):
            a = TAU * i / 10
            fuerte = 1.0 + 0.75 * math.cos(a + 0.5)
            todas.append(foco("cornisa", (2.45 * math.cos(a), 2.45 * math.sin(a), 1.46), (2.62 * math.cos(a), 2.62 * math.sin(a), 3.4), rgb("#ffe0b8"), 9 * fuerte, 0.30))
            todas.append(foco("repisas", (1.9 * math.cos(a), 1.9 * math.sin(a), 0.6), (3 * math.cos(a), 3 * math.sin(a), 0.5), rgb("#ffb668"), 5, 0.4))
        todas.append(foco("luna", (0.5, -0.5, -0.5), (0.4, -0.4, 3), rgb("#dfe8fb"), 15, 2.4))
    else:
        for i in range(8):
            a = TAU * i / 8
            todas.append(foco("orilla", (2.45 * math.cos(a), 2.45 * math.sin(a), 1.46), (2.62 * math.cos(a), 2.62 * math.sin(a), 3.4), rgb("#ffffff"), 10 + 8 * math.cos(a - 2.4), 0.30))
        todas.append(foco("rebote", (0, 0, -0.6), (0, 0, 3), rgb("#f2f5ff"), 24, 3.0))
    for q in todas:
        q.visible_camera = q.visible_glossy = False
    return todas


def main():
    salida = Path(sys.argv[1])
    salida.mkdir(parents=True, exist_ok=True)
    from PIL import Image
    for dia in ([False, True] if len(sys.argv) < 3 else [sys.argv[2] == "dia"]):
        s = empezar(LADO, LADO, int(os.environ.get("MUESTRAS", 220)))
        s.cycles.sample_clamp_indirect = 12
        m = materiales(dia)
        cielo(dia)
        cuarto(m, dia)
        candil(m, dia)
        horno(m, dia)
        alumbra(m, dia)
        c = camara("PANO", (0, 0, 0.02), (0, 0, 1))
        c.data.panorama_type = "FISHEYE_EQUIDISTANT"
        c.data.fisheye_fov = math.pi
        foto = retrata()[:, ::-1, :3]
        nombre = "dia" if dia else "noche"
        Image.fromarray((encoge_luz(foto) * 255).round().astype(np.uint8)).save(salida / f"laboratorio-{nombre}.webp", quality=88, method=6)
        print(nombre, (salida / f"laboratorio-{nombre}.webp").stat().st_size, "luz media", foto.mean((0, 1)), "tope", foto.max())


if __name__ == "__main__":
    main()
