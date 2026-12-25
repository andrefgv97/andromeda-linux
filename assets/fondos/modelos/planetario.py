#!/usr/bin/env python3
"""El planetario de los siete metales: lo que no se mueve (la mesa, el aro de los meses, la base y el Sol).

    planetario.py CARPETA noche|dia [ancho]

Saca tres fotos desde el mismo lugar: con la luz del cuarto, con el puro rayo que entra por la ventana (los
planetas le hacen sombra en vivo) y el recorte de la columna con su Sol, que va delante de los brazos de atrás.
Los brazos y los planetas los dibuja planeta.frag, con la misma cámara (CAMARA).

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cv2  # noqa: E402
import laboratorio as lab  # noqa: E402
from comun import *  # noqa: E402,F403

# Metros. El ojo mira al centro, un poco arriba de la mesa.
OJO, MIRA, ANGULO = Vector((0.0, -1.92, 0.80)), Vector((0.0, 0.0, 0.085)), math.radians(41)
SOL = (0.0, 0.0, 0.300, 0.052)                 # lugar y radio
RAYO = (lab.VENTANA + Vector((0.06, 0.07, 0.0))).normalized()     # de dónde viene la luz de la ventana
COLUMNA = {"columna", "collar", "sol", "globo", "ecuador", "meridiano", "punta"}
MESA = COLUMNA | {"mesa", "aro", "esmalte", "raya", "signo", "base", "moldura", "pata", "brazo", "vara", "anillo", "mercurio", "venus", "tierra", "marte", "jupiter", "saturno"}
# Cada quien: radio de su órbita, altura, tamaño y altura de su brazo.
PLANETAS = {
    "mercurio": (0.102, 0.262, 0.0135, 0.212), "venus": (0.160, 0.258, 0.0195, 0.196), "tierra": (0.228, 0.252, 0.0205, 0.180),
    "marte": (0.302, 0.246, 0.0170, 0.164), "jupiter": (0.402, 0.240, 0.0430, 0.148), "saturno": (0.520, 0.230, 0.0350, 0.132),
}


def main():
    salida, dia = Path(sys.argv[1]), sys.argv[2] == "dia"
    ancho = int(sys.argv[3]) if len(sys.argv) > 3 else 2560
    prueba = "prueba" in sys.argv
    salida.mkdir(parents=True, exist_ok=True)
    s = empezar(ancho, round(ancho * 9 / 16), int(os.environ.get("MUESTRAS", 160)))
    s.cycles.sample_clamp_indirect = 10
    m = lab.materiales(dia)
    lab.cielo(dia)
    lab.cuarto(m, dia, (-0.66, -0.30, 0.06, 0.42, 0.78))
    lab.horno(m, dia)
    for q in lab.alumbra(m, dia):
        q.data.energy *= 0.34 if dia else 1.0

    # La mesa
    t = Tela("laca")
    if dia:
        # Roble: la veta ancha del corte y los poros finos, todos a lo largo.
        ancha = t.ruido(3.0, 6, 0.55, estira=(0.55, 5.5, 1), tuerce=1.4)
        fina = t.ruido(9.0, 9, 0.7, estira=(0.7, 26, 1), tuerce=0.3)
        poro = t.escala(t.ruido(30.0, 3, 0.6, estira=(0.6, 24, 1)), (0.30, 0.55), (0.42, 1.0))
        c = t.mezcla(0.45, t.escala(ancha, (0.32, rgb("#7d5532")), (0.52, rgb("#a27446")), (0.70, rgb("#b98a58"))), t.escala(fina, (0.30, rgb("#74502f")), (0.70, rgb("#bb8c5a"))))
        c = t.mezcla(1.0, c, poro, "MULTIPLY")
        mesa = t.listo(t.cuerpo(c, 0.34, normal=t.relieve(fina, 0.12, 0.003), Coat_Weight=0.4, Coat_Roughness=0.10))
    else:
        polvo = t.nodo("TexVoronoi", {"Vector": t.lugar(), "Scale": 95.0})
        donde = t.escala(t.ruido(3.2, 6, 0.6), (0.50, 0.0), (0.72, 1.0))
        punto = t.cuenta("MULTIPLY", t.escala(polvo.outputs[0], (0.06, 1.0), (0.10, 0.0)), donde)
        c = t.mezcla(punto, rgb("#0d0d11"), rgb("#c89a48"))
        mesa = t.listo(t.cuerpo(c, 0.16, punto, Coat_Weight=0.6, Coat_Roughness=0.05))
    tabla = torno("mesa", [(0, 0), (1.10, 0), (1.115, -0.006), (1.12, -0.02), (1.115, -0.036), (1.08, -0.04)], mesa, 200, suave=False)
    bisela(tabla, 0.004, 3)

    oro = m["oro"]
    t = Tela("laton")
    r = t.ruido(22, 6, 0.6)
    laton = t.listo(t.cuerpo(t.escala(r, (0.2, rgb("#d6a552")), (0.8, rgb("#e6b863"))), t.escala(r, (0.2, 0.20), (0.8, 0.29)), 1.0))
    # El aro de los meses, incrustado en la mesa
    torno("aro", [(0.578, 0.0), (0.578, 0.0035), (0.581, 0.0050), (0.665, 0.0050), (0.668, 0.0035), (0.668, 0.0)], laton, 240, suave=False)
    t = Tela("esmalte")
    esmalte = t.listo(t.cuerpo(rgb("#dcd2ba" if dia else "#101b3a"), 0.12, Coat_Weight=1.0, Coat_Roughness=0.03))
    torno("esmalte", [(0.590, 0.0052), (0.640, 0.0052)], esmalte, 240)
    t = Tela("tinta")
    tinta = t.listo(t.cuerpo(rgb("#3a2413"), 0.4))
    t = Tela("negra")
    negra = t.listo(t.cuerpo(rgb("#1a120a"), 0.5))
    for i in range(360):
        a, larga = TAU * i / 360, i % 30 == 0
        l = 0.0205 if larga else 0.0135 if i % 10 == 0 else 0.0100 if i % 5 == 0 else 0.0070
        o = caja("raya", (l, 0.0020 if larga else 0.0011, 0.0012), negra)
        coloca(o, ((0.6625 - l / 2) * math.cos(a), (0.6625 - l / 2) * math.sin(a), 0.0054), (0, 0, a))
    letra = bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    for i, signo in enumerate("♈♉♊♋♌♍♎♏♐♑♒♓"):
        a = TAU * (i + 0.5) / 12
        c = bpy.data.curves.new("signo", "FONT")
        c.body, c.font, c.size, c.extrude, c.align_x, c.align_y = signo, letra, 0.062, 0.0008, "CENTER", "CENTER"
        c.offset = 0.0007
        c.materials.append(tinta if dia else oro)
        o = bpy.data.objects.new("signo", c)
        s.collection.objects.link(o)
        coloca(o, (0.615 * math.cos(a), 0.615 * math.sin(a), 0.0058), (0, 0, a + math.pi / 2))

    # La base: madera torneada con molduras de latón
    t = Tela("caoba")
    v = t.ruido(9, 6, 0.6, estira=(1, 1, 0.15), tuerce=1.2)
    caoba = t.listo(t.cuerpo(t.escala(v, (0.3, rgb("#2a0f08")), (0.7, rgb("#6e2c17"))), 0.22, normal=t.relieve(v, 0.06, 0.003), Coat_Weight=0.8, Coat_Roughness=0.06))
    torno("base", [(0, 0.052), (0.075, 0.052), (0.088, 0.046), (0.094, 0.036), (0.110, 0.030), (0.122, 0.022), (0.126, 0.012), (0.126, 0.0)], caoba, 160)
    for r, z, g in ((0.126, 0.008, 0.0045), (0.091, 0.042, 0.0032), (0.066, 0.053, 0.0030)):
        coloca(aro("moldura", r, g, laton, 160), (0, 0, z))
    for i in range(3):
        a = TAU * (i + 0.25) / 3
        coloca(bola("pata", 0.013, laton, 32), (0.112 * math.cos(a), 0.112 * math.sin(a), 0.004), escala=(1, 1, 0.7))
    # La columna con los collares de los que salen los brazos
    perfil = [(0, 0.052), (0.030, 0.053), (0.032, 0.058), (0.022, 0.066), (0.015, 0.078), (0.013, 0.095), (0.016, 0.104), (0.024, 0.108), (0.024, 0.112), (0.012, 0.116), (0.0085, 0.118), (0.0085, 0.232), (0.012, 0.236), (0.012, 0.240), (0.006, 0.244), (0.006, 0.250)]
    torno("columna", perfil, laton, 96)
    for _, _, _, z in PLANETAS.values():
        torno("collar", [(0.0085, z - 0.0066), (0.0165, z - 0.0062), (0.0180, z - 0.0045), (0.0180, z + 0.0045), (0.0165, z + 0.0062), (0.0085, z + 0.0066)], laton, 72)
    # El Sol: de noche, una lámpara; de día, una bola de oro pulido.
    if dia:
        t = Tela("pulido")
        coloca(bola("sol", SOL[3], t.listo(t.cuerpo(rgb("#f0bf5c"), 0.06, 1.0)), 96), SOL[:3])
    else:
        # Más brillante en medio que en la orilla, y con sus granos, como el de verdad.
        t = Tela("sol")
        medio = t.cuenta("SUBTRACT", 1.0, t.nodo("LayerWeight", {"Blend": 0.5}).outputs["Facing"])
        grano = t.escala(t.ruido(95, 7, 0.65, tuerce=0.8), (0.30, 0.55), (0.72, 1.35))
        fuerza = t.cuenta("MULTIPLY", t.cuenta("MULTIPLY_ADD", t.cuenta("POWER", medio, 1.4), 2.7, 0.45), grano)
        color = t.escala(medio, (0.0, rgb("#ff4a08")), (0.45, rgb("#ff8a1e")), (1.0, rgb("#ffc35c")))
        coloca(bola("sol", SOL[3], t.listo(t.nodo("Emission", {"Color": color, "Strength": fuerza})), 96), SOL[:3])
        foquito = bpy.data.lights.new("foquito", "POINT")
        foquito.energy, foquito.color, foquito.shadow_soft_size = 3.4, rgb("#ffb050")[:3], SOL[3]
        o = bpy.data.objects.new("foquito", foquito)
        s.collection.objects.link(o)
        o.location = SOL[:3]
        o.visible_camera = o.visible_glossy = False
        globo = coloca(bola("globo", SOL[3] * 1.06, vidrio("globo", rgb("#ffe2b0"), 0.0, 1.25), 96), SOL[:3])
        globo.visible_shadow = False
        bpy.data.objects["sol"].visible_shadow = False
    for z, r in ((SOL[2], SOL[3] * 1.10),):
        coloca(aro("ecuador", r, 0.0022, laton, 160), (0, 0, z))
    coloca(aro("meridiano", SOL[3] * 1.10, 0.0022, laton, 160), SOL[:3], (math.pi / 2, 0, 0.5))
    coloca(bola("punta", 0.006, laton, 32), (0, 0, SOL[2] + SOL[3] * 1.10 + 0.004))

    if prueba:
        for i, (n, (r, z, g, zb)) in enumerate(PLANETAS.items()):
            a = 0.7 + i * 1.9
            p = Vector((r * math.cos(a), r * math.sin(a), 0))
            color = dict(mercurio="#d8dde4", venus="#d0733a", tierra="#1f4fb0", marte="#8d8a88", jupiter="#cfcabb", saturno="#7d838c")[n]
            t = Tela(n)
            coloca(bola(n, g, t.listo(t.cuerpo(rgb(color), 0.18, 1.0)), 64), p + Vector((0, 0, z)))
            palo("brazo", (0, 0, zb), p + Vector((0, 0, zb)), 0.0032, laton)
            palo("vara", p + Vector((0, 0, zb)), p + Vector((0, 0, z)), 0.0026, laton)
            if n == "saturno":
                o = torno("anillo", [(g * 1.35, 0), (g * 2.1, 0), (g * 2.1, 0.001), (g * 1.35, 0.001)], laton, 128, suave=False)
                coloca(o, p + Vector((0, 0, z)), (0.45, 0.1, 0))

    # El rayo de la luna (o del sol) que entra por la ventana: derecho y con la orilla bien marcada.
    rayo = bpy.data.lights.new("rayo", "SUN")
    rayo.angle, rayo.energy, rayo.color = math.radians(0.6), 0.0, rgb("#fff0d0" if dia else "#b4c8f4")[:3]
    r = bpy.data.objects.new("rayo", rayo)
    s.collection.objects.link(r)
    r.rotation_mode, r.rotation_quaternion = "QUATERNION", (-RAYO).to_track_quat("-Z", "Y")

    c = camara("PERSP", OJO, MIRA, "Y")
    c.data.sensor_fit, c.data.angle = "HORIZONTAL", ANGULO
    quieto = {o for o in bpy.data.objects if o.name.split(".")[0] in MESA}
    lejos = [o for o in bpy.data.objects if o not in quieto and o.type != "CAMERA"]
    alto = s.render.resolution_y

    # 1. El cuarto, fuera de foco y sin la mesa: con la mitad de los puntos sobra.
    for o in quieto:
        o.hide_render = True
    c.data.dof.use_dof = True
    c.data.dof.focus_distance, c.data.dof.aperture_fstop = 1.9, 0.75
    s.render.resolution_percentage = 50
    fondo = cv2.resize(retrata()[:, :, :3], (ancho, alto), interpolation=cv2.INTER_CUBIC)
    # 2. La mesa y la base, nítidas, con todo el cuarto alrededor.
    for o in quieto:
        o.hide_render = False
    for o in lejos:
        o.visible_camera = False
    c.data.dof.use_dof = False
    s.render.resolution_percentage, s.render.film_transparent = 100, True
    cerca = retrata()
    capas = {"cuarto": fondo * (1 - cerca[:, :, 3:]) + cerca[:, :, :3]}
    # 3. El puro rayo.
    luces = [(o.data, o.data.energy) for o in bpy.data.objects if o.type == "LIGHT" and o.data is not rayo]
    for l, _ in luces:
        l.energy = 0
    for x in bpy.data.materials:
        for n in x.node_tree.nodes:
            if n.type == "EMISSION":
                n.inputs[1].default_value = 0
            elif n.type == "BSDF_PRINCIPLED":
                n.inputs["Emission Strength"].default_value = 0
    rayo.energy = 4.2 if dia else 1.6
    s.cycles.samples = max(16, s.cycles.samples // 3)
    capas["rayo"] = retrata()[:, :, :3]
    # 4. La silueta de la columna y su Sol.
    for o in quieto:
        o.hide_render = o.name.split(".")[0] not in COLUMNA
    s.cycles.samples = 32
    capas["columna"] = retrata()[:, :, 3]
    if not prueba:
        for n in ("mesa", "rayo"):
            x = capas["cuarto" if n == "mesa" else n]
            cv2.imwrite(str(salida / f"{n}-{sys.argv[2]}.webp"), (encoge_luz(x) * 255).round().astype(np.uint8)[:, :, ::-1], [cv2.IMWRITE_WEBP_QUALITY, 90])
        cv2.imwrite(str(salida / f"columna-{sys.argv[2]}.webp"), (np.clip(capas["columna"], 0, 1) * 255).round().astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 101])
    todo = capas["cuarto"] + capas["rayo"]
    cv2.imwrite(str(salida / f"prueba-{sys.argv[2]}.jpg"), (a_pantalla(1 - np.exp(-todo * 1.5)) * 255).round().astype(np.uint8)[:, :, ::-1])


if __name__ == "__main__":
    main()
