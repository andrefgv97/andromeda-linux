"""Herramientas para modelar a Sudo con números: superficies por secciones, tubos,
volúmenes que se funden (SDF) y materiales. Todo en metros de Blender; Sudo mira hacia -Y
y su izquierda es +X."""
import math

import bpy
import numpy as np
from mathutils import Vector

AQUI = __file__.rsplit("/", 1)[0]
ORIGINAL = AQUI + "/original/Space_Penguin.obj"


# --- Mallas ----------------------------------------------------------------------

def malla(nombre, verts, caras, suave=True, uv=None, col=None):
    """Objeto a partir de listas; uv por vértice y col (rgb lineal) por vértice, si vienen."""
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, c)) for c in caras])
    me.update()
    if suave:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if uv is not None:
        capa = me.uv_layers.new(name="UV")
        lv = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", lv)
        capa.data.foreach_set("uv", np.asarray(uv, np.float32)[lv].ravel())
    if col is not None:
        tinte(me, col)
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def tinte(me, col, nombre="tinte"):
    col = np.asarray(col, np.float32)
    if col.shape[1] == 3:
        col = np.concatenate([col, np.ones((len(col), 1), np.float32)], 1)
    at = me.attributes.get(nombre) or me.attributes.new(nombre, "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", col.ravel())


def rejilla(puntos, cerrada_u=False, cerrada_v=False, tapas=(False, False)):
    """puntos[u][v] → vértices y caras de una superficie. Las tapas cierran u=0 y u=fin."""
    p = np.asarray(puntos, float)
    nu, nv = p.shape[:2]
    verts = p.reshape(-1, 3)
    caras = []
    for i in range(nu if cerrada_u else nu - 1):
        for j in range(nv if cerrada_v else nv - 1):
            a, b = i * nv + j, i * nv + (j + 1) % nv
            c, d = ((i + 1) % nu) * nv + (j + 1) % nv, ((i + 1) % nu) * nv + j
            caras.append((a, b, c, d))
    if tapas[0]:
        caras.append(tuple(range(nv))[::-1])
    if tapas[1]:
        caras.append(tuple((nu - 1) * nv + j for j in range(nv)))
    return verts, caras


def torno(perfil, n=48, centro=(0, 0, 0), eje=(0, -1, 0), arriba=(0, 0, 1)):
    """Gira un perfil [(radio, altura)…] alrededor de `eje`, como en un torno."""
    e = np.array(eje, float); e /= np.linalg.norm(e)
    a = np.array(arriba, float); a -= e * (a @ e); a /= np.linalg.norm(a)
    s = np.cross(a, e)
    p = []
    for r, h in perfil:
        ang = np.arange(n) / n * 2 * np.pi
        p.append(np.array(centro) + e * h + r * (np.cos(ang)[:, None] * s + np.sin(ang)[:, None] * a))
    return rejilla(p, cerrada_v=True)


def tubo(camino, afuera, ancho, grueso, redondeo=.35, cerrado=True, lados=16):
    """Banda de sección rectangular redondeada a lo largo de un camino; `afuera` es la
    normal de cada punto. ancho y grueso pueden cambiar punto por punto."""
    c = np.asarray(camino, float); n = np.asarray(afuera, float)
    n = n / np.linalg.norm(n, axis=1, keepdims=True)
    t = np.roll(c, -1, 0) - np.roll(c, 1, 0)
    if not cerrado:
        t[0], t[-1] = c[1] - c[0], c[-1] - c[-2]
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    b = np.cross(t, n); b /= np.linalg.norm(b, axis=1, keepdims=True)
    ancho = np.broadcast_to(ancho, len(c)); grueso = np.broadcast_to(grueso, len(c))
    q = np.arange(lados) / lados * 2 * np.pi + np.pi / lados
    k = redondeo
    sx = np.sign(np.cos(q)) * abs(np.cos(q)) ** k
    sy = np.sign(np.sin(q)) * abs(np.sin(q)) ** k
    p = c[:, None] + b[:, None] * (sx[None, :, None] * ancho[:, None, None] / 2) + n[:, None] * (sy[None, :, None] * grueso[:, None, None] / 2)
    return rejilla(p, cerrada_u=cerrado, cerrada_v=True, tapas=(not cerrado, not cerrado))


def une(partes):
    """Junta varias (verts, caras) en una sola lista."""
    vs, cs, n = [], [], 0
    for v, c in partes:
        vs.append(np.asarray(v, float)); cs += [tuple(i + n for i in x) for x in c]; n += len(v)
    return np.concatenate(vs), cs


# --- Volúmenes que se funden ------------------------------------------------------

def capsula(p, a, b, ra, rb):
    a, b = np.array(a, float), np.array(b, float)
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)


def funde(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def volumen(f, mn, mx, paso):
    """Superficie de nivel cero de f(p) en la caja mn…mx."""
    from skimage.measure import marching_cubes
    ejes = [np.arange(a, b + paso, paso) for a, b in zip(mn, mx)]
    g = np.stack(np.meshgrid(*ejes, indexing="ij"), -1)
    v, c, _, _ = marching_cubes(f(g), 0, spacing=(paso,) * 3)
    return v + np.array(mn), c[:, ::-1]


# --- Blender ----------------------------------------------------------------------

def solo(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def aplica(ob, tipo, **kw):
    m = ob.modifiers.new(tipo.lower(), tipo)
    for k, v in kw.items():
        setattr(m, k, v)
    solo(ob)
    bpy.ops.object.modifier_apply(modifier=m.name)


def coord(ob):
    a = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def normales(ob):
    a = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get("normal", a)
    return a.reshape(-1, 3)


def pon_coord(ob, v):
    ob.data.vertices.foreach_set("co", np.asarray(v, float).ravel()); ob.data.update()


def suave01(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def srgb(h):
    """'#rrggbb' → rgb lineal."""
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def normal(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)
