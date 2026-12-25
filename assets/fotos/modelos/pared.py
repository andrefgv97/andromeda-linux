#!/usr/bin/env python3
"""La pared de los discos: los ocho temas en dos repisas de nogal, con el nautilo, la cajita de música y Sudo.

    PY pared.py CARPETA ANCHO        PY es un Python con bpy; MUESTRAS, la calidad

Deja CARPETA/pared.npz con la foto en luz de verdad (las portadas, todavía de un solo color), la luz que le llega a
cada portada y dónde cae cada una en la foto. Las portadas de verdad, que se mueven, las pega ../discos.py.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
FONDOS, AMBIENTE = RAIZ / "assets/fondos/modelos", RAIZ / "assets/ambiente/modelos"
sys.path[:0] = [str(FONDOS), str(AMBIENTE)]

from comun import *  # noqa: E402,F403
import tocadiscos  # noqa: E402

LADO, GRUESO, RADIO, ASOMA, PASO = 0.315, 0.0046, 0.150, 0.054, 0.384
RECARGO = math.radians(8.5)                      # cuánto se recuesta cada funda en la pared
ARRIBA, ABAJO = 0.030, -0.402                    # las dos repisas
FONDO, LARGO = 0.108, 1.90
OJO, MIRA, ANGULO, FORMA = Vector((0.11, -2.74, 0.10)), Vector((0.006, 0.0, 0.003)), math.radians(40.0), 1.93
# Cada disco: el color de su vinilo (y el de su veta), el promedio de su portada y el canto de la funda.
DISCOS = {
    "cosmico": ("#4a1fa0", "#a56bff", "#2a1746", "#1a0f2e"), "lino": ("#cdb48b", "#efe0c0", "#6b5444", "#cbb892"),
    "cristal": ("#1f9fd6", "#a6ecff", "#3f93c8", "#d9f2fb"), "mercury": ("#0b0a0b", "#241a10", "#2a1a10", "#1a1410"),
    "papel": ("#8a1f1a", "#d9572f", "#7fa6b0", "#e8d9b8"), "consola": ("#0f7a2c", "#5dff7f", "#0b2a12", "#0a140c"),
    "metal": ("#aab0b8", "#e9ecf0", "#8d8a84", "#c9ccd0"), "mercuryclaro": ("#c98a26", "#ffd47a", "#a87e4c", "#efe2c4"),
}
FILAS = ((-0.622, ARRIBA, ("cosmico", "lino", "cristal", "mercury")), (-0.918, ABAJO, ("papel", "consola", "metal", "mercuryclaro")))


def cal():
    """Pintura de cal: brochazos que se enciman, unos más claros que otros."""
    t = Tela("cal")
    v = t.lugar()
    nube = t.ruido(2.1, 8, 0.62, donde=v, tuerce=1.1)
    brocha = t.ruido(9, 6, 0.6, donde=t.lugar(v, (1, 1, 0.35), (0, 0.5, 0)), tuerce=2.0)
    cruza = t.ruido(11, 6, 0.6, donde=t.lugar(v, (0.32, 1, 1), (0, 0.3, 0)), tuerce=1.6)
    mano = t.mezcla(0.5, nube, t.mezcla(0.5, brocha, cruza))
    c = t.escala(mano, (0.34, rgb("#2c2440")), (0.50, rgb("#43365f")), (0.66, rgb("#63548a")))
    fino = t.ruido(260, 4, 0.7, donde=v)
    return t.listo(t.cuerpo(c, 0.93, normal=t.relieve(fino, 0.10, 0.001, t.relieve(mano, 0.45, 0.004))))


def vinilo(nombre, hexa, veta):
    """El de tocadiscos.py, prensado en color y con su veta."""
    t = Tela(nombre)
    v = t.lugar()
    s = t.nodo("SeparateXYZ", {0: v})
    r = t.cuenta("SQRT", t.cuenta("ADD", t.cuenta("MULTIPLY", s.outputs[0], s.outputs[0]), t.cuenta("MULTIPLY", s.outputs[1], s.outputs[1])))
    en = t.nodo("CombineXYZ", {0: r})
    fuerte = t.mezcla(0.5, t.ruido(240, 2, 0.5, donde=en), t.ruido(1500, 3, 0.7, donde=en))
    humo = t.ruido(17, 7, 0.62, donde=t.lugar(v, mueve=(len(nombre) * 0.7, 3.1, 0)), tuerce=1.1)
    c = t.mezcla(t.escala(humo, (0.44, 0.0), (0.66, 1.0)), rgb(hexa), rgb(veta))
    c = t.mezcla(1.0, c, t.escala(fuerte, (0.3, 0.72), (0.7, 1.0)), "MULTIPLY")
    lisos = [(0.0, 0.0)]
    for x in (0.688, 0.818):
        lisos += [(x - 0.005, 0.0), (x - 0.0015, 1.0), (x + 0.0015, 1.0), (x + 0.005, 0.0)]
    liso = t.escala(t.cuenta("DIVIDE", r, RADIO), *lisos, (0.965, 0.0), (0.972, 1.0))
    aspera = t.mezcla(liso, t.escala(fuerte, (0.35, 0.22), (0.65, 0.36)), (0.10, 0.10, 0.10, 1))
    aniso = t.mezcla(liso, (0.92, 0.92, 0.92, 1), (0, 0, 0, 1))
    return t.listo(t.cuerpo(c, aspera, 0.0, Specular_IOR_Level=0.72, Anisotropic=aniso, Tangent=t.nodo("Tangent", direction_type="RADIAL", axis="Z")))


def carton(nombre, hexa):
    t = Tela(nombre)
    r = t.ruido(120, 4, 0.6)
    return t.listo(t.cuerpo(t.mezcla(r, rgb(hexa, 0.8), rgb(hexa, 1.15)), 0.7, normal=t.relieve(r, 0.15, 0.0004)))


def disco(cual, x, z):
    color, veta, promedio, canto = DISCOS[cual]
    M = Matrix.Translation((x + LADO / 2, -0.0030 - LADO * math.sin(RECARGO) - GRUESO, z)) @ Matrix.Rotation(-RECARGO, 4, "X")
    funda = caja("funda", (LADO, GRUESO, LADO), carton("canto " + cual, canto), 0.0009, 3)
    funda.matrix_world = M @ Matrix.Translation((0, 0, LADO / 2))
    d = torno("disco", [(0, -0.0010), (RADIO - 0.0008, -0.0010), (RADIO, 0.0), (RADIO - 0.0008, 0.0010), (0, 0.0010)], vinilo("vinilo " + cual, color, veta), 360, suave=False)
    # Con la cara de los surcos hacia nosotros
    d.matrix_world = M @ Matrix.Translation((LADO / 2 + ASOMA - RADIO, 0, LADO / 2)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    t = Tela("portada " + cual)
    m = t.listo(t.cuerpo(rgb(promedio), 0.42, Coat_Weight=0.22, Coat_Roughness=0.16, normal=t.relieve(t.ruido(5, 3, 0.5), 0.05, 0.004)))
    q = LADO / 2 - 0.0007
    esquinas = [M @ Vector((a, -GRUESO / 2 - 0.0003, LADO / 2 + b)) for a, b in ((-q, q), (q, q), (q, -q), (-q, -q))]
    cara = cosa("portada", esquinas, [(3, 2, 1, 0)], m)
    return cara, esquinas


def carga(ruta):
    """Un modelo del ambiente sin correrlo: solo sus funciones."""
    texto = ruta.read_text().rstrip()
    assert texto.endswith("main()")
    corte = texto.rindex("\n")
    texto = texto[:corte] if not texto[:corte].rstrip().endswith('__main__":') else texto
    antes, sys.argv = sys.argv, [str(ruta)]
    cosas = {"__name__": "pieza", "__file__": str(ruta)}
    exec(compile(texto, str(ruta), "exec"), cosas)  # noqa: S102
    sys.argv = antes
    return cosas


def junta(antes, lugar, gira, escala):
    """Lo que se acaba de modelar (en decímetros), a su tamaño y en su lugar."""
    base = bpy.data.objects.new("base", None)
    bpy.context.scene.collection.objects.link(base)
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o not in antes and o is not base and o.parent is None:
            m = o.matrix_world.copy()
            o.parent, o.matrix_parent_inverse, o.matrix_world = base, Matrix(), m
            if o.type == "LIGHT":
                o.data.energy *= escala ** 2 * 3.0
                o.data.shadow_soft_size *= escala
    base.location, base.rotation_euler.z, base.scale = lugar, gira, (escala,) * 3
    return base


def nautilo(lugar, escala):
    antes, k = set(bpy.data.objects), carga(AMBIENTE / "caracol.py")
    piezas = k["concha"]()
    M = Matrix.Rotation(math.radians(13), 4, "Z") @ Matrix.Rotation(math.radians(90 - 10), 4, "X")
    ro, pared, boca = k["ro"], 1 + k["PARED"], k["BOCA"]
    bajo = min((M @ Vector((float(ro(a)) * pared * math.cos(a), float(ro(a)) * pared * math.sin(a), 0))).z for a in np.linspace(boca - TAU, boca, 400))
    M = Matrix.Translation((-0.165, -0.02, 0.150 - bajo)) @ M
    for o in piezas:
        o.matrix_world = M
    k["pie"](M)
    for i in range(k["CAMARAS"]):
        a = boca - k["SALA"] - (i + 0.72) * k["PASO"]
        rm, h, d = (float(x) for x in k["corte"](a))
        k["vela"](M @ Vector((rm * math.cos(a), rm * math.sin(a), -0.50 * d)), 0.20 * h, (13.0 + 8.0 * (1 - i / k["CAMARAS"])) * h * h)
    for f, fuerza in ((0.14, 1.6), (0.40, 2.6), (0.64, 2.4), (0.84, 1.2)):
        a = boca - k["SALA"] * (1 - f)
        rm, h, d = (float(x) for x in k["corte"](a))
        k["vela"](M @ Vector((rm * math.cos(a), rm * math.sin(a), -0.55 * d)), 0.16 * h, 3.4 * fuerza * h * h)
    return junta(antes, lugar, 0.0, escala)


def cajita(lugar, escala, abierta=74.0):
    antes, k = set(bpy.data.objects), carga(AMBIENTE / "cajita.py")
    k["mueble"]()
    k["maquina"]()
    k["tapa"]().rotation_euler.x = math.radians(-abierta)
    k["vela"]((-0.36, -0.36, 0.44), 0.05, 1.3)
    k["vela"]((0.42, -0.36, 0.44), 0.05, 1.3)
    return junta(antes, lugar, math.radians(-9), escala)


def tira_de_luz(nombre, lugar, mira, largo, ancho, color, fuerza):
    o = foco(nombre, lugar, mira, rgb(color), fuerza, largo, "RECTANGLE")
    o.data.size_y = ancho
    return o


def escena():
    oro, madera = tocadiscos.laton("oro", "#f2cd86", (0.16, 0.26)), tocadiscos.nogal("nogal")
    cosa("pared", [(-2.6, 0, -1.6), (2.6, 0, -1.6), (2.6, 0, 1.6), (-2.6, 0, 1.6)], [(0, 1, 2, 3)], cal())
    for z in (ARRIBA, ABAJO):
        coloca(caja("repisa", (LARGO, FONDO, 0.027), madera, 0.0022, 4), (0, -FONDO / 2, z - 0.0135))
        palo("barandal", (-LARGO / 2 + 0.012, -FONDO + 0.009, z + 0.013), (LARGO / 2 - 0.012, -FONDO + 0.009, z + 0.013), 0.0026, oro, 24)
        for i in range(5):
            x = (i / 2 - 1) * (LARGO / 2 - 0.014)
            palo("postecito", (x, -FONDO + 0.009, z - 0.001), (x, -FONDO + 0.009, z + 0.0125), 0.0030, oro, 20)
            coloca(bola("botoncito", 0.0044, oro, 20), (x, -FONDO + 0.009, z + 0.0140))
    caras = [(cual, *disco(cual, x0 + i * PASO, z)) for x0, z, fila in FILAS for i, cual in enumerate(fila)]

    # ── La lámpara de cuadro: un tubo de latón con sus dos brazos ──
    ly, lz = -0.165, 0.432
    bisela(palo("lampara", (-0.86, ly, lz), (0.86, ly, lz), 0.0125, oro, 64), 0.0012, 2)
    for x in (-0.86, 0.86):
        coloca(bola("remate", 0.0142, oro, 32), (x, ly, lz), escala=(0.55, 1, 1))
    for x in (-0.46, 0.46):
        tubo("brazo", [(x, 0, lz + 0.020), (x, -0.050, lz + 0.034), (x, -0.120, lz + 0.034), (x, ly, lz + 0.010)], 0.0042, oro, seccion=8)
        coloca(torno("florón", [(0, 0), (0.021, 0), (0.021, 0.003), (0.012, 0.007), (0, 0.008)], oro, 48), (x, 0, lz + 0.020), (math.pi / 2, 0, 0))
    tira_de_luz("lampara", (0, ly + 0.002, lz - 0.0145), (0, -0.020, 0.10), 1.66, 0.014, "#ffd3a0", 11.0)
    tira_de_luz("bajo la repisa", (0, -FONDO + 0.022, ARRIBA - 0.0290), (0, -0.035, ABAJO + 0.05), 1.86, 0.010, "#ffcf98", 6.6)
    tira_de_luz("al piso", (0, -0.040, ABAJO - 0.0290), (0, 0.010, ABAJO - 0.30), 1.86, 0.010, "#ffc58a", 1.6)
    foco("ventana", (-2.3, -2.5, 1.5), (0, 0, 0), rgb("#b9c6ff"), 34.0, 1.5)
    foco("sala", (2.0, -3.0, 0.6), (0, 0, 0), rgb("#ffd9b0"), 14.0, 1.8)

    nautilo((-0.838, -0.060, ARRIBA), 0.0720)
    cajita((-0.698, -0.062, ARRIBA), 0.0690)
    base, _ = tocadiscos.sudo()
    base.location, base.scale, base.rotation_euler.z = (0.795, -0.058, ABAJO), (0.205,) * 3, math.radians(-14)
    bpy.context.scene.frame_set(int(os.environ.get("BAILA", "14")))
    return caras


def main():
    destino, ancho = Path(sys.argv[1]), int(sys.argv[2])
    muestras = int(os.environ.get("MUESTRAS", "64"))
    s = empezar(ancho, round(ancho / FORMA / 2) * 2, muestras, rebotes=8)
    mundo(rgb("#6a5f96"), 0.10)
    caras = escena()
    c = camara("PERSP", OJO, MIRA, "Y")
    c.data.sensor_fit, c.data.angle = "HORIZONTAL", ANGULO
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    donde = {}
    for cual, _, esquinas in caras:
        p = [world_to_camera_view(s, c, e) for e in esquinas]
        donde[cual] = [(q.x, 1 - q.y) for q in p]
    foto = retrata()[:, :, :3]
    if os.environ.get("RAPIDO"):
        import cv2
        cv2.imwrite(str(destino / "prueba.jpg"), (a_pantalla(1 - np.exp(-foto * 1.6)) * 255).round().astype(np.uint8)[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93])
        return
    # Cuánta luz le llega a cada portada: blancas y mates, y todo lo demás, recortado
    t = Tela("blanca")
    blanca = t.listo(t.nodo("BsdfDiffuse", {"Color": (1, 1, 1, 1)}))
    propias = {o for _, o, _ in caras}
    for o in propias:
        o.data.materials[0] = blanca
    for o in bpy.data.objects:
        if o not in propias and o.type not in ("CAMERA", "LIGHT", "EMPTY"):
            o.is_holdout = True
    s.render.film_transparent = True
    s.cycles.samples = max(32, muestras // 2)
    luz = retrata()
    np.savez(destino / "pared.npz", foto=foto.astype(np.float16), luz=luz.astype(np.float16), cuales=list(donde), donde=np.array(list(donde.values())),
             promedio=np.array([rgb(DISCOS[k][2])[:3] for k in donde]))


if __name__ == "__main__":
    main()
