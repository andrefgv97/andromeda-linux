"""Lo que comparten los modelos 3D de los fondos: empezar una escena, los materiales, la cámara y guardar.

Se modelan y se iluminan con Blender desde Python (el paquete `bpy`), sin archivos .blend: cada modelo es
código y se puede volver a hacer. Para usarlos:

    python3.13 -m pip install --target CARPETA bpy
    BPY=CARPETA python3.13 -I assets/fondos/modelos/laboratorio.py SALIDA

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import math
import os
import sys

if os.environ.get("BPY"):
    sys.path.insert(0, os.environ["BPY"])

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

TAU = 2 * math.pi


def rgb(hexa, fuerza=1.0):
    """Un color como se escribe en la web, en luz de verdad (lineal)."""
    h = hexa.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) * fuerza for x in c) + (1.0,)


def empezar(ancho, alto, muestras=128, transparente=False, rebotes=8):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = muestras
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.015
    s.cycles.use_denoising = True
    s.cycles.max_bounces = rebotes
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.cycles.sample_clamp_indirect = 6.0
    s.render.film_transparent = transparente
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = ancho, alto, 100
    s.view_settings.view_transform = "Raw"
    s.render.use_persistent_data = True
    s.world = bpy.data.worlds.new("mundo")
    return s


def mundo(color, fuerza=1.0):
    w = bpy.context.scene.world
    w.use_nodes = True
    f = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    f.inputs[0].default_value, f.inputs[1].default_value = color, fuerza
    return w


class Tela:
    """Un material hecho de nodos, para escribirlos en un renglón."""

    def __init__(self, nombre):
        self.m = bpy.data.materials.new(nombre)
        self.m.use_nodes = True
        self.a = self.m.node_tree
        self.a.nodes.clear()
        self.salida = self.a.nodes.new("ShaderNodeOutputMaterial")

    def nodo(self, tipo, _entra=None, **valores):
        n = self.a.nodes.new("ShaderNode" + tipo)
        for k, v in valores.items():
            setattr(n, k, v)
        for k, v in (_entra or {}).items():
            self.pon(n.inputs[k], v)
        return n

    def pon(self, entrada, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.a.links.new(v, entrada)
        elif isinstance(v, bpy.types.Node):
            self.a.links.new(v.outputs[0], entrada)
        elif isinstance(v, (int, float)) and hasattr(entrada.default_value, "__len__"):
            entrada.default_value = [v] * len(entrada.default_value)
        else:
            entrada.default_value = v

    def cuenta(self, que, a, b=0.0, c=0.0):
        n = self.nodo("Math", operation=que)
        for e, v in zip(n.inputs, (a, b, c)):
            self.pon(e, v)
        return n.outputs[0]

    def mezcla(self, f, a, b, modo="MIX"):
        n = self.nodo("MixRGB", blend_type=modo)
        for e, v in zip(n.inputs, (f, a, b)):
            self.pon(e, v)
        return n.outputs[0]

    def escala(self, f, *puntos, tipo="LINEAR"):
        """Una rampa: (lugar, color) (lugar, color)…"""
        n = self.nodo("ValToRGB", {0: f})
        n.color_ramp.interpolation = tipo
        e = n.color_ramp.elements
        while len(e) < len(puntos):
            e.new(0.5)
        for x, (lugar, color) in zip(e, puntos):
            x.position, x.color = lugar, color if hasattr(color, "__len__") else (color, color, color, 1)
        return n.outputs[0]

    def ruido(self, escala=5.0, detalle=4.0, aspereza=0.5, donde=None, estira=None, tuerce=0.0):
        entra = {"Scale": escala, "Detail": detalle, "Roughness": aspereza, "Distortion": tuerce}
        entra["Vector"] = self.lugar(donde, estira)
        return self.nodo("TexNoise", entra).outputs[0]

    def lugar(self, donde=None, estira=None, gira=None, mueve=None):
        v = donde if donde is not None else self.nodo("TexCoord").outputs["Object"]
        if estira is None and gira is None and mueve is None:
            return v
        return self.nodo("Mapping", {"Vector": v, "Scale": estira or (1, 1, 1), "Rotation": gira or (0, 0, 0), "Location": mueve or (0, 0, 0)}).outputs[0]

    def relieve(self, altura, fuerza=0.2, distancia=0.01, normal=None):
        entra = {"Height": altura, "Strength": fuerza, "Distance": distancia}
        if normal is not None:
            entra["Normal"] = normal
        return self.nodo("Bump", entra).outputs[0]

    def cuerpo(self, color=(0.8, 0.8, 0.8, 1), aspera=0.5, metal=0.0, normal=None, **mas):
        entra = {"Base Color": color, "Roughness": aspera, "Metallic": metal}
        if normal is not None:
            entra["Normal"] = normal
        entra.update({k.replace("_", " "): v for k, v in mas.items()})
        return self.nodo("BsdfPrincipled", entra)

    def listo(self, n):
        self.a.links.new(n.outputs[0] if isinstance(n, bpy.types.Node) else n, self.salida.inputs[0])
        return self.m


def brilla(nombre, color, fuerza):
    t = Tela(nombre)
    return t.listo(t.nodo("Emission", {"Color": color, "Strength": fuerza}))


def vidrio(nombre, color=(1, 1, 1, 1), aspera=0.0, indice=1.45):
    t = Tela(nombre)
    return t.listo(t.nodo("BsdfGlass", {"Color": color, "Roughness": aspera, "IOR": indice}))


# ── Formas ───────────────────────────────────────────────────────────────────

def cosa(nombre, puntos, caras, material=None, suave=False, orillas=()):
    m = bpy.data.meshes.new(nombre)
    m.from_pydata([tuple(p) for p in puntos], list(orillas), [tuple(c) for c in caras])
    m.validate()
    m.update()
    o = bpy.data.objects.new(nombre, m)
    bpy.context.scene.collection.objects.link(o)
    if material:
        m.materials.append(material)
    if suave:
        m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    return o


def coloca(o, lugar=(0, 0, 0), gira=(0, 0, 0), escala=1.0):
    o.location, o.rotation_euler = lugar, gira
    o.scale = (escala,) * 3 if isinstance(escala, (int, float)) else escala
    return o


def torno(nombre, perfil, material=None, lados=96, suave=True, arco=TAU):
    """Un perfil de (radio, altura) que da la vuelta, como en un torno."""
    entera = abs(arco - TAU) < 1e-6
    n = lados if entera else lados + 1
    puntos, caras = [], []
    for r, z in perfil:
        for i in range(n):
            a = arco * i / lados
            puntos.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(len(perfil) - 1):
        for i in range(lados):
            k = (i + 1) % n
            caras.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
    return cosa(nombre, puntos, caras, material, suave)


def aro(nombre, radio, grueso, material=None, lados=128, seccion=20):
    return torno(nombre, [(radio + grueso * math.cos(TAU * i / seccion), grueso * math.sin(TAU * i / seccion)) for i in range(seccion + 1)], material, lados)


def caja(nombre, medidas, material=None, bisel=0.0, pasos=3):
    x, y, z = (q / 2 for q in medidas)
    o = cosa(nombre, [(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)],
             [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], material)
    if bisel:
        bisela(o, bisel, pasos)
    return o


def bisela(o, ancho, pasos=3, angulo=30):
    b = o.modifiers.new("bisel", "BEVEL")
    b.width, b.segments, b.limit_method, b.angle_limit = ancho, pasos, "ANGLE", math.radians(angulo)
    b.harden_normals = True
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    return b


def bola(nombre, radio, material=None, lados=48):
    return torno(nombre, [(radio * math.sin(math.pi * i / (lados // 2)), -radio * math.cos(math.pi * i / (lados // 2))) for i in range(lados // 2 + 1)], material, lados)


def palo(nombre, a, b, radio, material=None, lados=24, punta=None):
    """Un cilindro de un punto a otro."""
    a, b = Vector(a), Vector(b)
    largo = (b - a).length
    r2 = radio if punta is None else punta
    o = torno(nombre, [(0, 0), (radio, 0), (r2, largo), (0, largo)], material, lados, suave=False)
    o.data.polygons.foreach_set("use_smooth", [i // lados == 1 for i in range(len(o.data.polygons))])
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (b - a).to_track_quat("Z", "Y")
    o.location = a
    return o


def tubo(nombre, puntos, radio, material=None, cerrado=False, seccion=6):
    """Un alambre que pasa por los puntos."""
    c = bpy.data.curves.new(nombre, "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.resolution_u = "3D", radio, seccion, 12
    s = c.splines.new("NURBS" if len(puntos) > 3 else "POLY")
    s.points.add(len(puntos) - 1)
    for p, q in zip(s.points, puntos):
        p.co = (*q, 1)
    s.use_cyclic_u, s.use_endpoint_u, s.order_u = cerrado, not cerrado, 4
    o = bpy.data.objects.new(nombre, c)
    bpy.context.scene.collection.objects.link(o)
    if material:
        c.materials.append(material)
    return o


def extruye(nombre, contornos, grosor, material=None, bisel=0.0, pasos=2, base=0.0):
    """Una placa con la forma de los contornos (el primero es la orilla, los demás son huecos)."""
    c = bpy.data.curves.new(nombre, "CURVE")
    c.dimensions, c.fill_mode = "2D", "BOTH"
    c.extrude, c.bevel_depth, c.bevel_resolution = max(0.0, grosor / 2 - bisel), bisel, pasos
    for contorno in contornos:
        s = c.splines.new("POLY")
        s.points.add(len(contorno) - 1)
        for p, q in zip(s.points, contorno):
            p.co = (q[0], q[1], 0, 1)
        s.use_cyclic_u = True
    o = bpy.data.objects.new(nombre, c)
    bpy.context.scene.collection.objects.link(o)
    o.location.z = base + grosor / 2
    if material:
        c.materials.append(material)
    return o


def foco(nombre, lugar, mira, color, fuerza, tamano=1.0, forma="DISK"):
    l = bpy.data.lights.new(nombre, "AREA")
    l.shape, l.size, l.color, l.energy = forma, tamano, color[:3], fuerza
    o = bpy.data.objects.new(nombre, l)
    bpy.context.scene.collection.objects.link(o)
    o.location = lugar
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (Vector(mira) - Vector(lugar)).to_track_quat("-Z", "Y")
    return o


def camara(tipo="PERSP", lugar=(0, 0, 10), mira=(0, 0, 0), arriba="Y", **mas):
    c = bpy.data.cameras.new("camara")
    c.type = tipo
    c.clip_end = 1000
    for k, v in mas.items():
        setattr(c, k, v)
    o = bpy.data.objects.new("camara", c)
    bpy.context.scene.collection.objects.link(o)
    o.location = lugar
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (Vector(mira) - Vector(lugar)).to_track_quat("-Z", arriba)
    bpy.context.scene.camera = o
    return o


# ── Sacar la foto ────────────────────────────────────────────────────────────

def retrata(capas=()):
    """La escena en luz de verdad: alto × ancho × RGBA, sin tope. Con capas, un diccionario."""
    import tempfile
    s = bpy.context.scene
    vista = s.view_layers[0]
    for c in capas:
        setattr(vista, "use_pass_" + c, True)
    s.render.image_settings.file_format = "OPEN_EXR"
    s.render.image_settings.color_depth = "32"
    with tempfile.TemporaryDirectory() as d:
        s.render.filepath = d + "/foto.exr"
        bpy.ops.render.render(write_still=True)
        i = bpy.data.images.load(d + "/foto.exr")
        i.colorspace_settings.name = "Non-Color"
        p = np.empty(len(i.pixels), np.float32)
        i.pixels.foreach_get(p)
        w, h = i.size
        bpy.data.images.remove(i)
    return p.reshape(h, w, 4)[::-1].copy()


def a_pantalla(luz):
    x = np.clip(luz, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 1e-7) ** (1 / 2.4) - 0.055)


def encoge_luz(luz):
    """Luz sin tope en una imagen de 0 a 1: el sombreador la estira igual (ver `estira` en los .frag)."""
    x = np.maximum(luz, 0)
    return (x / (1 + x)) ** (1 / 2.2)


__all__ = [n for n in dir() if not n.startswith("_")]
