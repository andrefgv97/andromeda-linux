#!/usr/bin/env python3
"""La grabadora de cinta del tema Metal: aluminio cepillado, dos carretes, sus medidores y sus teclas.

    grabadora.py CARPETA ANCHO

Tres fotos con la misma cámara: el tablero entero con los carretes tapados por completo (tablero), los carretes
sin cinta y sin su cara de enfrente (vacio) y con toda la cinta (lleno). cinta.frag abre las ventanas de los
carretes, las hace girar y enseña por ellas lo que toque. Antes hay que correr cinta.py en CARPETA.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cv2  # noqa: E402
from comun import *  # noqa: E402,F403
from tocadiscos import impreso, redondo  # noqa: E402

# Metros. El tablero es el plano y = 0; lo que sobresale va hacia −y, que es donde está quien mira.
OJO, MIRA, ANGULO = Vector((0.085, -1.000, 0.135)), Vector((0.004, 0.0, 0.001)), math.radians(38)
TABLERO = (0.90, 0.52)
CUBIERTA = 0.2360                                                                # hasta dónde llega el aluminio; de ahí, tela
CARRETES, RADIO, NUCLEO = ((-0.1120, 0.0640), (0.1120, 0.0640)), 0.0890, 0.0285
CARA, CINTA = -0.0205, -0.0165                                                   # a qué altura va la cara de enfrente y la cinta
GUIAS = ((-0.2060, -0.0300), (0.2060, -0.0300))
MEDIDORES, VENTANA = ((-0.0980, -0.1255), (0.0140, -0.1255)), (0.0490, 0.0290)
CONTADOR = 0.1185
g = np.random.default_rng(6)


def cepillado(nombre, color, aspera=0.30, rumbo="x", aniso=0.75, raya=0.35, letreros=None):
    """Aluminio con sus rayitas, todas para el mismo lado: a lo ancho (x) o en círculos (o)."""
    t = Tela(nombre)
    v = t.lugar()
    if rumbo == "x":
        fina = t.ruido(1.0, 3, 0.6, donde=t.lugar(v, (9, 1, 2600)))
        gruesa = t.ruido(1.0, 2, 0.5, donde=t.lugar(v, (2.2, 1, 420)))
        tangente = t.nodo("CombineXYZ", {0: 1.0, 1: 0.0, 2: 0.0})
    else:
        s = t.nodo("SeparateXYZ", {0: v})
        r = t.cuenta("SQRT", t.cuenta("ADD", t.cuenta("MULTIPLY", s.outputs[0], s.outputs[0]), t.cuenta("MULTIPLY", s.outputs[1], s.outputs[1])))
        en = t.nodo("CombineXYZ", {0: r})
        fina, gruesa = t.ruido(2400, 3, 0.6, donde=en), t.ruido(420, 2, 0.5, donde=en)
        tangente = t.nodo("Tangent", direction_type="RADIAL", axis="Z")
    h = t.mezcla(0.35, fina, gruesa)
    c = t.mezcla(1.0, rgb(color), t.escala(h, (0.25, 0.80), (0.75, 1.06)), "MULTIPLY")
    a = t.escala(h, (0.25, aspera * 0.75), (0.75, aspera * 1.3))
    metal = 1.0
    if letreros:
        i = t.nodo("TexImage", {"Vector": t.nodo("TexCoord").outputs["UV"]}, interpolation="Cubic")
        i.image = bpy.data.images.load(str(letreros))
        c = t.mezcla(i.outputs["Alpha"], c, t.mezcla(1.0, i.outputs["Color"], (0.8, 0.8, 0.8, 1), "MULTIPLY"))
        metal = t.cuenta("SUBTRACT", 1.0, i.outputs["Alpha"])
        a = t.mezcla(i.outputs["Alpha"], a, (0.5, 0.5, 0.5, 1))
    entra = dict(Anisotropic=aniso)
    if tangente is not None:
        entra["Tangent"] = tangente
    return t.listo(t.cuerpo(c, a, metal, normal=t.relieve(h, raya, 0.00012), **entra))


def plastico(nombre, color, aspera=0.35, grano=0.05):
    t = Tela(nombre)
    n = t.ruido(900, 3, 0.6)
    return t.listo(t.cuerpo(rgb(color), aspera, normal=t.relieve(n, grano, 0.0003), Coat_Weight=0.15, Coat_Roughness=0.25))


def de_frente(o, x, z, y=0.0):
    """Lo que se modeló acostado (z hacia arriba) se para de frente: su z queda hacia quien mira."""
    return coloca(o, (x, y, z), (math.radians(90), 0, 0))


def con_uv(o, ancho, alto):
    """La imagen, estirada sobre la cara de enfrente."""
    while o.data.uv_layers:                                                      # las que trae de cuando era curva
        o.data.uv_layers.remove(o.data.uv_layers[0])
    uv = o.data.uv_layers.new(name="UV")
    p = np.empty(len(o.data.loops), np.int32)
    o.data.loops.foreach_get("vertex_index", p)
    q = np.array([v.co[:] for v in o.data.vertices])
    uv.data.foreach_set("uv", np.stack([q[p, 0] / ancho + 0.5, q[p, 1] / alto + 0.5], -1).astype(np.float32).ravel())
    return o


def placa(nombre, ancho, alto, m, y=0.0, x=0.0, z=0.0, r=0.0, huecos=(), grosor=0.003, bisel=0.0005):
    """Una placa de frente, con agujeros."""
    c = [redondo(ancho / 2, alto / 2, max(r, 0.0004), 10), *huecos]
    o = extruye(nombre, c, grosor, m, bisel, 2)
    bpy.context.view_layer.update()
    # A malla, para poder ponerle la imagen
    d = bpy.data.objects.new(nombre, bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())))
    bpy.data.objects.remove(o)
    bpy.context.scene.collection.objects.link(d)
    d.data.polygons.foreach_set("use_smooth", [False] * len(d.data.polygons))
    return de_frente(d, x, z, y + grosor / 2)


def circulo(x, y, r, n=40):
    return [(x + r * math.cos(TAU * i / n), y + r * math.sin(TAU * i / n)) for i in range(n)]


def moleteado(nombre, radio, alto, m, dientes=60, hondo=0.0004, bisel=0.0008):
    """Un cilindro con rayitas para que no se resbale."""
    n = dientes * 4
    c = [((radio - hondo * (0.5 + 0.5 * math.cos(TAU * i / 4))) * math.cos(TAU * i / n), (radio - hondo * (0.5 + 0.5 * math.cos(TAU * i / 4))) * math.sin(TAU * i / n)) for i in range(n)]
    return extruye(nombre, [c], alto, m, bisel, 3)


def main():
    salida, ancho = Path(sys.argv[1]), int(sys.argv[2])
    s = empezar(ancho, ancho * 9 // 16, int(os.environ.get("MUESTRAS", 32)), False)
    claro = cepillado("aluminio", "#c9c8c4", 0.30, letreros=salida / "letreros.png")
    oscuro = cepillado("grafito", "#57544f", 0.36, letreros=salida / "letreros.png")
    vuelta = cepillado("aluminio torneado", "#d6d5d1", 0.24, "o", 0.85, 0.30)
    canto = cepillado("canto", "#dedcd6", 0.18, aniso=0.2, raya=0.05)
    negro, marfil, naranja = plastico("negro", "#161515", 0.38), plastico("marfil", "#d9d3c4", 0.32), plastico("naranja", "#d4531c", 0.30)
    hule = plastico("hule", "#121111", 0.62, 0.2)
    hoyo = plastico("hoyo", "#050505", 0.9)

    # ── El tablero ── Aluminio al centro, la tela de las bocinas a los lados y el grafito abajo.
    def su_parte(o, z):
        """La imagen es del tablero entero: a cada placa, su pedazo."""
        uv = con_uv(o, *TABLERO).data.uv_layers["UV"]
        q = np.empty(len(uv.data) * 2, np.float32)
        uv.data.foreach_get("uv", q)
        q[1::2] += z / TABLERO[1]
        uv.data.foreach_set("uv", q)

    medio = 0.0875
    contador = [(x, y + CONTADOR - medio) for x, y in redondo(0.0270, 0.0098, 0.0016, 6)]
    su_parte(placa("tablero", CUBIERTA * 2, 0.3450, claro, z=medio, r=0.004, huecos=[contador], grosor=0.0040, bisel=0.0008), medio)
    hilo = Tela("tela")
    en = hilo.lugar(estira=(1 / 0.05,) * 3)
    color = hilo.nodo("TexImage", {"Vector": en})
    color.image = bpy.data.images.load(str(salida / "tela.png"))
    alto = hilo.nodo("TexImage", {"Vector": en})
    alto.image = bpy.data.images.load(str(salida / "tela-alto.png"))
    alto.image.colorspace_settings.name = "Non-Color"
    m = hilo.listo(hilo.cuerpo(color, 0.85, normal=hilo.relieve(alto, 0.9, 0.0010), Sheen_Weight=0.35, Sheen_Roughness=0.4))
    for lado in (-1, 1):
        cx, w = lado * (CUBIERTA + 0.1120), 0.1090
        n = 40                                                                    # la bocina de atrás la empuja un poquito
        puntos, caras = [], []
        for j in range(n + 1):
            for i in range(n + 1):
                x, z = (i / n * 2 - 1) * w, (j / n * 2 - 1) * 0.1690
                r = math.hypot(x * 0.95, z - 0.004) / 0.098
                puntos.append((x, z, 0.0055 * (1 / (1 + math.exp((r - 1) * 22))) - 0.0008))
        caras = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
        de_frente(cosa("tela", puntos, caras, m, True), cx, 0.0890, 0.0010)
        de_frente(extruye("filete", [redondo(w + 0.0014, 0.1690, 0.0040, 8), redondo(w - 0.0010, 0.1666, 0.0028, 8)], 0.0036, canto, 0.0008, 2), cx, 0.0890, 0.0004)
    placa("atras", 1.2, 0.8, hoyo, 0.012)
    bajo, centro = 0.1810, -0.1695
    su_parte(placa("franja", TABLERO[0], bajo, oscuro, -0.0030, z=centro, r=0.001, grosor=0.0040, bisel=0.0007,
                   huecos=[[(x + mx, y + mz - centro) for x, y in redondo(*VENTANA, 0.0030, 8)] for mx, mz in MEDIDORES]), centro)
    for x in (-0.2240, 0.2240):                                                   # tornillos
        for z in (0.1720, -0.0690):
            de_frente(torno("tornillo", [(0, 0.0016), (0.0024, 0.0016), (0.0034, 0.0008), (0.0036, 0)], canto, 40), x, z)
            coloca(caja("ranura", (0.0056, 0.0007, 0.0007), hoyo), (x, -0.0015, z), (0, g.uniform(0, 3), 0))

    # ── Los carretes ──
    pack = Tela("cinta")
    e = pack.nodo("SeparateXYZ", {0: pack.lugar()})
    r = pack.cuenta("SQRT", pack.cuenta("ADD", pack.cuenta("MULTIPLY", e.outputs[0], e.outputs[0]), pack.cuenta("MULTIPLY", e.outputs[1], e.outputs[1])))
    vueltas = pack.ruido(900, 4, 0.75, donde=pack.nodo("CombineXYZ", {0: r}))
    cafe = pack.listo(pack.cuerpo(pack.escala(vueltas, (0.3, rgb("#2a1a12")), (0.7, rgb("#5a3a28"))), pack.escala(vueltas, (0.3, 0.24), (0.7, 0.42)), 0.35, normal=pack.relieve(vueltas, 0.3, 0.0002), Anisotropic=0.9, Tangent=pack.nodo("Tangent", direction_type="RADIAL", axis="Z")))
    caras, rollos = [], []
    for x, z in CARRETES:
        de_frente(torno("detras", [(0, 0.0112), (RADIO - 0.0006, 0.0112), (RADIO, 0.0118), (RADIO - 0.0006, 0.0124), (0, 0.0124)], vuelta, 160), x, z)
        de_frente(torno("nucleo", [(0, 0.0124), (NUCLEO, 0.0124), (NUCLEO, -CARA - 0.0004), (0, -CARA - 0.0004)], marfil, 128), x, z)
        rollos.append(de_frente(torno("rollo", [(NUCLEO, -CINTA), (0.0840, -CINTA), (0.0840, 0.0126)], cafe, 200), x, z))
        caras.append(de_frente(torno("cara", [(0.0135, -CARA + 0.0012), (RADIO - 0.0007, -CARA + 0.0012), (RADIO, -CARA + 0.0006), (RADIO - 0.0007, -CARA), (0.0135, -CARA)], vuelta, 200), x, z))
        # El seguro que lo detiene en su eje
        de_frente(torno("base del seguro", [(0, 0.0226), (0.0165, 0.0226), (0.0172, 0.0220), (0.0172, 0.0202)], canto, 96), x, z)
        t = moleteado("seguro", 0.0142, 0.0100, negro, 44, 0.0005, 0.0010)
        t.location.z = 0
        de_frente(t, x, z, -0.0276)
        de_frente(torno("tapa del seguro", [(0, 0.0334), (0.0100, 0.0334), (0.0106, 0.0330), (0.0108, 0.0322)], cepillado("tapita", "#cfcdc8", 0.22, "o", 0.8), 72), x, z)

    # ── El camino de la cinta ──
    for x, z in GUIAS:
        de_frente(torno("rodillo", [(0, 0.0245), (0.0088, 0.0245), (0.0095, 0.0238), (0.0095, 0.0222), (0.0062, 0.0216), (0.0062, 0.0108), (0.0095, 0.0102), (0.0095, 0.0086), (0.0050, 0.0080), (0.0050, 0)], canto, 64), x, z)
    linea = -0.0363                                                               # por debajo de la garganta de las guías
    cinta = Tela("cinta de canto")
    m = cinta.listo(cinta.cuerpo(rgb("#3a2418"), 0.30, 0.3))
    for x0, x1 in ((GUIAS[0][0], -0.0700), (0.0700, GUIAS[1][0])):
        coloca(caja("tramo", (x1 - x0, 0.0063, 0.00025), m), ((x0 + x1) / 2, -0.0162, linea))
    for x in (-0.1180, 0.1520):                                                   # los postes que la tensan
        de_frente(torno("poste", [(0, 0.0250), (0.0030, 0.0250), (0.0036, 0.0244), (0.0036, 0)], canto, 48), x, linea + (0.0037 if x < 0 else -0.0037))
    de_frente(torno("rodillo de hule", [(0, 0.0240), (0.0040, 0.0240), (0.0112, 0.0236), (0.0118, 0.0230), (0.0118, 0.0095), (0.0112, 0.0090), (0, 0.0090)], hule, 80), 0.0985, linea - 0.0120)
    de_frente(torno("eje", [(0, 0.0290), (0.0024, 0.0290), (0.0028, 0.0284), (0.0028, 0)], canto, 40), 0.0985, linea + 0.0029)
    de_frente(torno("tapa del rodillo", [(0, 0.0252), (0.0046, 0.0252), (0.0052, 0.0246), (0.0052, 0.0238)], canto, 48), 0.0985, linea - 0.0120)
    placa("cabezas", 0.1340, 0.0480, cepillado("tapa de las cabezas", "#b9b8b4", 0.28), -0.0275, 0.0, linea + 0.0020, 0.0050, grosor=0.0275, bisel=0.0022)
    placa("raya", 0.1000, 0.0011, naranja, -0.0279, 0.0, linea + 0.0105, 0.0004, grosor=0.0008, bisel=0.0001)

    # ── Los medidores ──
    focos = []
    for x, z in MEDIDORES:
        c = placa("caratula", VENTANA[0] * 2 + 0.004, VENTANA[1] * 2 + 0.004, impreso("caratula", salida / "caratula.png", 0.6), 0.0052, x, z, grosor=0.0008, bisel=0.0)
        con_uv(c, VENTANA[0] * 2 + 0.004, VENTANA[1] * 2 + 0.004)
        marco = [redondo(VENTANA[0] + 0.0034, VENTANA[1] + 0.0034, 0.0056, 10), redondo(VENTANA[0], VENTANA[1], 0.0030, 10)]
        de_frente(extruye("marco", marco, 0.0052, negro, 0.0010, 3), x, z, -0.0052)
        l = bpy.data.lights.new("foquito", "AREA")                                # se alumbran por dentro, desde arriba
        l.shape, l.size, l.size_y, l.color, l.energy = "RECTANGLE", VENTANA[0] * 1.9, 0.004, (1.0, 0.70, 0.40), 0.110
        o = bpy.data.objects.new("foquito", l)
        s.collection.objects.link(o)
        focos.append(o)
        coloca(o, (x, -0.0022, z + VENTANA[1] - 0.0012), (math.radians(-28), 0, 0))
        t = Tela("cristal")
        vid = t.listo(t.nodo("MixShader", {0: t.nodo("Fresnel", {"IOR": 1.45}), 1: t.nodo("BsdfTransparent"), 2: t.nodo("BsdfGlossy", {"Roughness": 0.02, "Color": (1, 1, 1, 1)})}))
        de_frente(cosa("cristal", [(-VENTANA[0], -VENTANA[1], 0), (VENTANA[0], -VENTANA[1], 0), (VENTANA[0], VENTANA[1], 0), (-VENTANA[0], VENTANA[1], 0)], [(0, 1, 2, 3)], vid), x, z, -0.0046)

    # ── Las perillas ──
    for x, gira in ((-0.2370, 38), (-0.1850, -12)):
        z = -0.1245
        t = moleteado("perilla", 0.0160, 0.0150, negro, 64, 0.0005, 0.0010)
        t.location.z = 0
        de_frente(t, x, z, -0.0030 - 0.0075)
        de_frente(torno("cara de la perilla", [(0, 0.0186), (0.0136, 0.0186), (0.0146, 0.0180), (0.0150, 0.0170)], cepillado("cara de perilla", "#c4c2bd", 0.24, "o", 0.85), 96), x, z)
        a = math.radians(90 - gira)
        o = caja("raya de la perilla", (0.0068, 0.0012, 0.0006), naranja)
        o.rotation_euler = (Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(a, 4, "Z")).to_euler()
        o.location = (x + 0.0098 * math.cos(a), -0.0188, z + 0.0098 * math.sin(a))

    # ── Las teclas ──
    for i, x in enumerate((0.1060, 0.1305, 0.1550, 0.1795, 0.2040)):
        hundida = i in (1, 4)
        sale = 0.0060 if hundida else 0.0110
        o = extruye("tecla", [redondo(0.0106, 0.0165, 0.0022, 8)], sale, naranja if i == 4 else marfil, 0.0014, 3)
        o.location.z = 0
        de_frente(o, x, -0.1250, -0.0030 - sale / 2)
        o.rotation_euler.x += math.radians(-5 if hundida else 0)
        y = -0.0030 - sale - 0.0002
        simb = {0: [[(0.0036, 0.0036), (0.0036, -0.0036), (-0.0002, 0)], [(-0.0002, 0.0036), (-0.0002, -0.0036), (-0.0040, 0)]],
                1: [[(-0.0026, 0.0040), (-0.0026, -0.0040), (0.0042, 0)]],
                2: [[(-0.0036, 0.0036), (-0.0036, -0.0036), (0.0002, 0)], [(0.0002, 0.0036), (0.0002, -0.0036), (0.0040, 0)]],
                3: [[(-0.0032, 0.0032), (-0.0032, -0.0032), (0.0032, -0.0032), (0.0032, 0.0032)]],
                4: [circulo(0, 0, 0.0034, 40)]}[i]
        for c in simb:
            de_frente(extruye("simbolo", [c], 0.0003, marfil if i == 4 else negro, 0), x, -0.1250, y)
    # La luz de que está grabando
    de_frente(aro("aro de la luz", 0.0036, 0.0007, canto, 48, 10), 0.2400, -0.1250, -0.0034)
    de_frente(bola("foco rojo", 0.0032, plastico("rojo", "#5a0a08", 0.15), 32), 0.2400, -0.1250, -0.0036)
    # El hueco del contador
    placa("fondo del contador", 0.056, 0.022, hoyo, 0.0045, 0, CONTADOR, grosor=0.001, bisel=0)
    de_frente(extruye("marco del contador", [redondo(0.0292, 0.0120, 0.0030, 8), redondo(0.0270, 0.0098, 0.0016, 8)], 0.0018, canto, 0.0005, 2), 0, CONTADOR, -0.0009)

    # ── La luz ── La ventana de un estudio arriba a la izquierda, un difusor que se refleja en el metal y un
    # rebote cálido del otro lado. Los foquitos de los medidores van en su propia foto.
    mundo(rgb("#b9c4d0"), 0.22)
    cuarto = [foco("ventana", (-1.05, -1.45, 1.30), (0.0, 0.0, 0.03), rgb("#fff4e6"), 66, 1.25),
              foco("difusor", (0.10, -0.62, 1.55), (0.0, 0.0, 0.04), rgb("#eef4ff"), 30, 1.10),
              foco("lampara", (1.45, -0.80, -0.05), (0.05, 0.0, 0.0), rgb("#ffb878"), 13, 0.45)]
    c = camara("PERSP", OJO, MIRA, "Y")
    c.data.sensor_fit, c.data.angle = "HORIZONTAL", ANGULO
    c.data.dof.use_dof, c.data.dof.focus_distance, c.data.dof.aperture_fstop = True, (Vector((0, -0.015, 0.0)) - OJO).length, 11.0

    def toma(nombre):
        x = retrata()[:, :, :3]
        np.save(salida / f"{nombre}.npy", x.astype(np.float16))
        cv2.imwrite(str(salida / f"prueba-{nombre}.jpg"), (a_pantalla(1 - np.exp(-x * 1.5)) * 255).round().astype(np.uint8)[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])

    for o in focos:
        o.hide_render = True
    toma("tablero")
    for o in caras:
        o.hide_render = True
    toma("lleno")
    for o in rollos:
        o.hide_render = True
    toma("vacio")
    for o in cuarto:
        o.hide_render = True
    mundo((0, 0, 0, 1), 0)
    for o in [*caras, *rollos, *focos]:
        o.hide_render = False
    toma("focos")


if __name__ == "__main__":
    main()
