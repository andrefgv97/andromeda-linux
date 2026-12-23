"""La forma de Sudo: parte del modelo de Tripo (original/) y rehace lo que en él venía
pintado o fundido: ojos, párpados, pico que abre, patas con membrana, collar y puños.

    python forma.py -- <salida.blend>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

from taller import *  # noqa: E402,F403

# Ojos: elipsoides medidos en el modelo original (centro y radios), iguales de los dos lados.
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_cache")
OJO = np.array([.088, -.100, .6825])
OJO_R = np.array([.070, .065, .0805])
MIRA = normal([.27, -.96, .03])  # hacia dónde ve cada ojo, en la esfera sin estirar


def lado(v, s):
    return np.array(v, float) * [s, 1, 1]


# --- Cuerpo -------------------------------------------------------------------------

def importa():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=ORIGINAL)
    ob = bpy.context.selected_objects[0]
    solo(ob)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(ob.data); bm.free()
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="LOOSE"); bpy.ops.object.mode_set(mode="OBJECT")
    piezas = sorted((o for o in bpy.context.scene.objects if o.type == "MESH"), key=lambda o: -len(o.data.vertices))
    for o in piezas[1:]:
        bpy.data.objects.remove(o, do_unlink=True)
    piezas[0].name = "cuerpo"; piezas[0].data.name = "cuerpo"
    return piezas[0]


def laplaciano(ob):
    import scipy.sparse as sp
    e = np.empty(len(ob.data.edges) * 2, np.int32); ob.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
    n = len(ob.data.vertices)
    a = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
    g = np.asarray(a.sum(1)).ravel()
    return sp.diags(1 / g) @ a - sp.identity(n), a


def alisa_zona(ob, zona):
    """Rellena la zona con la superficie más suave que continúa lo de alrededor."""
    import scipy.sparse.linalg as sl
    l, _ = laplaciano(ob)
    q = (l.T @ l).tocsc(); v = coord(ob)
    r, f = np.where(zona)[0], np.where(~zona)[0]
    lu = sl.splu(q[r][:, r].tocsc())
    b = -(q[r][:, f] @ v[f])
    v[r] = np.stack([lu.solve(b[:, k]) for k in range(3)], 1)
    pon_coord(ob, v)


def tapa(bm, dentro, centro, apoyo, anillos=7):
    """Quita los vértices de una zona vista desde arriba (o abajo) y la cierra con una
    cúpula que continúa la curva de alrededor (placa delgada sobre los vecinos)."""
    from scipy.interpolate import RBFInterpolator
    q = np.array([x.co[:] for x in bm.verts if apoyo(x.co)])
    f = RBFInterpolator(q[:, :2], q[:, 2], kernel="thin_plate_spline", smoothing=1e-6)
    antes = {e for e in bm.edges if e.is_boundary}
    bmesh.ops.delete(bm, geom=[x for x in bm.verts if dentro(x.co)], context="VERTS")
    orilla = [e for e in bm.edges if e.is_boundary and e not in antes]
    sig = {}
    for e in orilla:
        for x in e.verts:
            sig.setdefault(x, []).append(e.other_vert(x))
    ini = next(iter(sig)); lazo = [ini]; previo = None
    while True:
        a = [x for x in sig[lazo[-1]] if x is not previo]
        previo = lazo[-1]
        if not a or a[0] is ini:
            break
        lazo.append(a[0])
    n = len(lazo); c = np.array(centro, float); filas = [lazo]
    for k in range(1, anillos):
        t = 1 - k / anillos; pts = np.array([c[:2] + (np.array(x.co[:2]) - c[:2]) * t for x in lazo])
        filas.append([bm.verts.new((*w, z)) for w, z in zip(pts, f(pts))])
    polo = bm.verts.new((*c[:2], float(f(c[None, :2])[0])))
    for a, b in zip(filas, filas[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    for i in range(n):
        bm.faces.new((filas[-1][i], filas[-1][(i + 1) % n], polo))


def cuello(t):
    """Alto de la correa según el ángulo (0 = al frente)."""
    return .55125 - .041 * np.cos(t) - .01525 * np.cos(2 * t)


def cuerpo():
    ob = importa()
    v = coord(ob)
    # El pico sale aparte: aquí la cara sigue de largo por debajo.
    alisa_zona(ob, (v[:, 1] < -.15) & ((v[:, 0] / .080) ** 2 + ((v[:, 2] - .644) / .069) ** 2 < 1))
    # El copete y las patas también salen aparte: el cuerpo se cierra redondo en los dos lados.
    bm = bmesh.new(); bm.from_mesh(ob.data)
    tapa(bm, lambda c: c.z > .858 and c.x ** 2 + (c.y + .012) ** 2 < .108 ** 2, (0, -.012), lambda c: c.z > .78 and c.x ** 2 + (c.y + .012) ** 2 > .108 ** 2)
    tapa(bm, lambda c: c.z < .112, (0, .030), lambda c: .112 < c.z < .17 or (abs(c.x) < .05 and .07 < c.z < .1 and -.1 < c.y < .13), 9)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    # Donde iba la correa el modelo tenía bultos: se alisa sin perder el pliegue.
    v = coord(ob); a = np.arctan2(v[:, 0], -v[:, 1])
    cerca = np.exp(-((v[:, 2] - cuello(a)) / .030) ** 2) * (np.hypot(v[:, 0], v[:, 1]) < .215) * (abs(v[:, 0]) < .19)
    l, _ = laplaciano(ob)
    for i in range(24):
        v = v + (.5 if i % 2 == 0 else -.52) * cerca[:, None] * (l @ v)
    pon_coord(ob, v)
    # Las dos mitades del modelo no eran iguales: se queda la derecha y se refleja.
    bm = bmesh.new(); bm.from_mesh(ob.data)
    todo = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=todo, dist=1e-5, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_outer=True)
    for x in bm.verts:
        if abs(x.co.x) < 2e-4:
            x.co.x = 0
    bmesh.ops.mirror(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), axis="X", merge_dist=1e-4)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    return ob


def rumbo_ojo(v, s):
    """De un punto a (ángulo desde la pupila, rumbo, distancia) en la esfera sin estirar."""
    x, f, z = marco_ojo(s); d = (v - lado(OJO, s)) / OJO_R; r = np.linalg.norm(d, axis=-1); d = d / np.maximum(r, 1e-9)[..., None]
    return np.arccos(np.clip(d @ f, -1, 1)), np.arctan2(d @ z, d @ (x * s)), r


def abertura(b):
    """La forma del ojo: un óvalo parado, medido en tu modelo y sin sus irregularidades.
    b = 0 hacia el pico, 90° arriba."""
    return np.radians(41.0 + 3.8 * np.sin(b) - 2.6 * np.cos(b) - 2.4 * np.cos(2 * b))


MECHONES = [  # raíz, medio, punta y grueso: como los de tu modelo, uno por pluma
    ((-.003, -.052, .884), (-.013, -.076, .921), (-.004, -.072, .962), .0200),
    ((-.018, -.046, .884), (-.042, -.066, .905), (-.067, -.066, .926), .0165),
    ((.017, -.046, .885), (.037, -.052, .914), (.060, -.040, .941), .0175),
    ((.002, -.022, .889), (.010, -.014, .920), (.024, .010, .945), .0165),
    ((-.012, -.020, .888), (-.028, -.012, .912), (-.043, .008, .930), .0135),
    ((.005, -.064, .878), (.012, -.092, .899), (.029, -.107, .915), .0115),
]


def cresta(p):
    d = None
    for a, b, c, g in MECHONES:
        w = funde(capsula(p, a, b, g, g * .80), capsula(p, b, c, g * .80, g * .10), .006)
        d = w if d is None else funde(d, w, .005)
    return d


def cola(p):
    """La colita: corta, aplanada y levantada, como la de los pingüinos."""
    e = np.array([.62, 1, 1.35]); p = p * e
    return funde(capsula(p, np.array([0, .190, .158]) * e, np.array([0, .250, .118]) * e, .052, .030),
                 capsula(p, np.array([0, .250, .118]) * e, np.array([0, .290, .100]) * e, .029, .008), .012)


def cuenca(p, s, cuerpo_):
    """La orilla de plumas que abraza al ojo, y el hueco por donde se asoma."""
    q = (p - lado(OJO, s)) / OJO_R; k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q / OJO_R, axis=-1)
    a, b, _ = rumbo_ojo(p, s); w = (a - abertura(b)) * .070
    por = k0 / np.maximum(k1, 1e-9)
    aro = funde(-(k0 - 1.045) * por, w, .007) * -1  # dentro del elipsoide y fuera del óvalo
    d = funde(cuerpo_, aro, .034)
    hueco = np.maximum(w, (.86 - k0) * por)
    return np.maximum(d, -hueco)


def funde_todo(ob, paso=.0034, caras=5600):
    """El cuerpo, la cola, el copete y las cuencas de los ojos, en una sola piel sin costuras."""
    from scipy.ndimage import gaussian_filter
    from scipy.spatial import cKDTree
    from skimage.measure import marching_cubes
    fino = ob.copy(); fino.data = ob.data.copy(); bpy.context.scene.collection.objects.link(fino)
    aplica(fino, "SUBSURF", levels=3, render_levels=3)
    v, n = coord(fino), normales(fino); bpy.data.objects.remove(fino, do_unlink=True)
    print("muestras", len(v)); arbol_ = cKDTree(v)
    mn = np.array([-.52, -.300, .055]); mx = np.array([.52, .330, .990])
    ejes = [np.arange(a, b + paso, paso) for a, b in zip(mn, mx)]
    g = np.stack(np.meshgrid(*ejes, indexing="ij"), -1).astype(np.float32); forma_ = g.shape[:3]
    d, i = arbol_.query(g.reshape(-1, 3), k=3, workers=-1, distance_upper_bound=.05)
    ok = np.isfinite(d[:, 0]); j = np.where(np.isfinite(d), i, 0)
    # Distancia con signo: promedio de los planos tangentes de los tres puntos más cercanos.
    m = np.einsum("ijk,ijk->ij", g.reshape(-1, 3)[:, None] - v[j], n[j]); m = np.where(np.isfinite(d), m, np.nan)
    f = np.where(ok, np.nanmean(np.where(ok[:, None], m, 0), 1), np.nan).reshape(forma_)
    # Lejos de la piel solo importa el signo: adentro o afuera.
    from scipy.ndimage import distance_transform_edt, label
    lejos = np.isnan(f); et, k = label(lejos); fuera = et == et[0, 0, 0]
    f = np.where(lejos, np.where(fuera, .05, -.05), f)
    f = gaussian_filter(f, 1.1)
    f = funde(f, cola(g), .030)
    f = funde(f, cresta(g), .014)
    for s in (1, -1):
        f = cuenca(g, s, f)
    v, c, _, _ = marching_cubes(gaussian_filter(f, .55), 0, spacing=(paso,) * 3)
    bpy.data.objects.remove(ob, do_unlink=True)
    ob = malla("cuerpo", v + mn, c)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    # Solo la piel de afuera (los huecos dejan burbujas sueltas adentro).
    vistos, grupos = set(), []
    for x in bm.verts:
        if x in vistos:
            continue
        pila, este = [x], []; vistos.add(x)
        while pila:
            y = pila.pop(); este.append(y)
            for e in y.link_edges:
                z = e.other_vert(y)
                if z not in vistos:
                    vistos.add(z); pila.append(z)
        grupos.append(este)
    grupos.sort(key=len, reverse=True)
    for este in grupos[1:]:
        bmesh.ops.delete(bm, geom=este, context="VERTS")
    bm.to_mesh(ob.data); bm.free(); ob.data.update(); print("piel fina", len(ob.data.vertices), "islas", len(grupos))
    return ob


def aligera(ob, tris):
    """Menos triángulos, con las normales de la piel fina."""
    from scipy.spatial import cKDTree
    v, n = coord(ob), normales(ob); np.savez_compressed(CACHE + "/piel.npz", v=v.astype(np.float32), n=n.astype(np.float32))
    aplica(ob, "DECIMATE", ratio=tris / len(ob.data.polygons), use_symmetry=False)
    w = coord(ob); _, i = cKDTree(v).query(w); ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.normals_split_custom_set_from_vertices(n[i].tolist()); print("piel ligera", len(w), len(ob.data.polygons), "normales hacia afuera", round(float(((v - [0, 0, .45]) * n).sum(1).__gt__(0).mean()), 3))
    return ob


def arbol(ob):
    d = bpy.context.evaluated_depsgraph_get()
    return BVHTree.FromObject(ob, d)


# --- Ojos ---------------------------------------------------------------------------

def marco_ojo(s):
    """Ejes del ojo en la esfera sin estirar: a su lado, hacia donde ve y arriba."""
    f = lado(MIRA, s); x = normal(np.cross(f, [0, 0, 1.])); z = np.cross(x, f)
    return x, f, z


def esfera_ojo(nu=36, nv=56):
    """El ojo: una esfera de radio 1 que ve hacia -Y; uv plana vista de frente."""
    vs, uv = [], []
    for i in range(nu + 1):
        a = i / nu * np.pi
        for j in range(nv):
            b = j / nv * 2 * np.pi; r = np.sin(a) if a < np.pi / 2 else 1.
            vs.append((np.sin(a) * np.cos(b), -np.cos(a), np.sin(a) * np.sin(b)))
            uv.append((.5 + .5 * r * np.cos(b), .5 + .5 * r * np.sin(b)))
    caras = [(i * nv + j, i * nv + (j + 1) % nv, (i + 1) * nv + (j + 1) % nv, (i + 1) * nv + j) for i in range(nu) for j in range(nv)]
    return np.array(vs), caras, np.array(uv)


def borde_ojo(s, n=96):
    """El delineado: una orilla oscura, más gruesa arriba, donde el ojo se encuentra con las plumas."""
    x, f, z = marco_ojo(s); c = lado(OJO, s); b = np.arange(n) / n * 2 * np.pi; a = abertura(b)
    d = f[None] * np.cos(a)[:, None] + (x[None] * s * np.cos(b)[:, None] + z[None] * np.sin(b)[:, None]) * np.sin(a)[:, None]
    g = .0040 + .0080 * suave01(-.20, .80, np.sin(b)) + .0022 * suave01(.4, 1, np.cos(b - 2.5))
    return tubo(c + d * OJO_R * 1.016, normal(d / OJO_R), g * 1.5, g, redondeo=.8, lados=10)


def parpado(arriba, nv=40, escala=1.05):
    """Media cáscara sobre la esfera del ojo, con el filo al frente; gira sobre X para cerrar."""
    g = 1 if arriba else -1; vs, col = [], []
    piel, linea = srgb("#e0d8f8"), srgb("#0b0a1c")
    filas = np.radians([0, 1.6, 4.2 if arriba else 2.8, 5.5, 9, 14, 21, 30, 40, 51, 63, 76, 90, 105]); nu = len(filas) - 1
    for i, e in enumerate(filas):
        for j in range(nv + 1):
            h = -np.pi / 2 + j / nv * np.pi
            d = np.array([np.sin(h) * np.cos(e), -np.cos(h) * np.cos(e), g * np.sin(e)])
            punta = suave01(np.radians(43), np.radians(60), abs(h))  # fuera de la abertura se mete bajo las plumas
            vs.append(d * (escala - .075 * punta + ((.030 if arriba else .012) * (i in (1, 2)) + .010 * (i == 0)) * (1 - punta)))
            col.append(linea if i <= 2 else piel * (.80 + .20 * min(1, i / 7)))
    caras = [(i * (nv + 1) + j, i * (nv + 1) + j + 1, (i + 1) * (nv + 1) + j + 1, (i + 1) * (nv + 1) + j) for i in range(nu) for j in range(nv)]
    return np.array(vs), caras, np.array(col)


def ojo(s):
    """cuenca (estira la esfera) → marco (hacia dónde ve) → ojo y párpados, que giran sueltos."""
    L = "L" if s > 0 else "R"; x, f, z = marco_ojo(s)
    cu = bpy.data.objects.new(f"cuenca.{L}", None); ma = bpy.data.objects.new(f"marco.{L}", None)
    for o in (cu, ma):
        bpy.context.scene.collection.objects.link(o); o.empty_display_size = .02
    cu.location = lado(OJO, s); cu.scale = OJO_R; ma.parent = cu
    ma.rotation_mode = "QUATERNION"; ma.rotation_quaternion = Matrix((-x, -f, z)).transposed().to_quaternion()
    v, c, uv = esfera_ojo(); partes = [malla(f"ojo.{L}", v, c, uv=uv)]
    for arriba in (True, False):
        v, c, col = parpado(arriba); partes.append(malla(f"parpado_{'sup' if arriba else 'inf'}.{L}", v, c, col=col))
    # Los destellos: no giran con la mirada, son el reflejo de la luz en el ojo.
    d = []
    for (a, b), r in (((-.30, .345), .150), ((.235, -.215), .062)):
        n = np.array([a, -np.sqrt(1 - a * a - b * b), b]); u = normal(np.cross([0, 0, 1.], n)); w = np.cross(n, u); t = np.arange(28) / 28 * 2 * np.pi; f = []
        for k, h in ((1., .0), (.86, .012), (.55, .020), (.02, .023)):
            q = n + (u * np.cos(t)[:, None] * .88 + w * np.sin(t)[:, None]) * r * k; f.append(normal(q) * (1.012 + h))
        d.append(rejilla(f, cerrada_v=True, tapas=(False, True)))
    v, c = une(d); partes.append(malla(f"destello.{L}", v, c))
    for o in partes:
        o.parent = ma


# --- Pico ---------------------------------------------------------------------------

def curva(ts, t):
    """Curva suave (Catmull-Rom) por los puntos ts en 0…1."""
    p = np.array(ts, float); n = len(p) - 1
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    t = np.clip(np.atleast_1d(t), 0, 1) * n; i = np.minimum(t.astype(int), n - 1); u = (t - i)[:, None]
    a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    return .5 * ((2 * b) + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (-a + 3 * b - 3 * c + d) * u ** 3)


LABIO = [(.0600, -.1620, .6440), (.0575, -.1880, .6385), (.0500, -.2110, .6315), (.0385, -.2330, .6270), (.0235, -.2540, .6222), (.0085, -.2700, .6165), (0, -.2760, .6128)]
LOMO = [(0, -.1650, .6930), (0, -.1920, .6885), (0, -.2130, .6785), (0, -.2325, .6650), (0, -.2505, .6500), (0, -.2660, .6320), (0, -.2768, .6135)]
QUILLA = [(0, -.1600, .5980), (0, -.1850, .5985), (0, -.2060, .6000), (0, -.2260, .6030), (0, -.2455, .6068), (0, -.2600, .6105), (0, -.2685, .6124)]
BISAGRA = np.array([0, -.165, .641])


def pico():
    nt, nf = 30, 28
    t = np.linspace(0, 1, nt); la, lo, qu = curva(LABIO, t), curva(LOMO, t), curva(QUILLA, t)
    pz, bo, ce = srgb("#3b3d5c"), srgb("#686b96"), srgb("#5a5d86")
    # Arriba: del labio izquierdo al derecho pasando por el lomo.
    sup, cs = [], []
    for i in range(nt):
        fila = []
        for j in range(nf + 1):
            h = j / nf * np.pi; c, s_ = np.cos(h), np.sin(h)
            x = la[i, 0] * np.sign(c) * abs(c) ** .96; w = s_ ** 1.32
            fila.append((x, la[i, 1] + (lo[i, 1] - la[i, 1]) * w, la[i, 2] + (lo[i, 2] - la[i, 2]) * w))
            k = suave01(.0, .14, s_); lomo = np.exp(-((h - np.pi / 2) / .35) ** 2)
            cs.append((bo * (1 - k) + pz * k) * (1 - .35 * lomo) + ce * .35 * lomo)
        # El paladar, un poco hundido.
        for j in range(1, 8):
            u = j / 8; x = -la[i, 0] * (1 - 2 * u)
            fila.append((x, la[i, 1], la[i, 2] + .010 * np.sin(u * np.pi) * (1 - t[i]) ** .5)); cs.append(srgb("#6e2f4c"))
        sup.append(fila)
    v, c = rejilla(sup, cerrada_v=True, tapas=(True, True))
    arriba = malla("pico_sup", v, c, col=cs)
    inf, cs = [], []
    for i in range(nt):
        fila = []
        l = la[i] * [.945, 1, 1] + [0, .0035 * t[i], -.0016]
        for j in range(nf + 1):
            h = j / nf * np.pi; c_, s_ = np.cos(h), np.sin(h); w = s_ ** 1.05
            fila.append((l[0] * np.sign(c_) * abs(c_) ** .9, l[1] + (qu[i, 1] - l[1]) * w, l[2] + (qu[i, 2] - l[2]) * w))
            k = suave01(.0, .16, s_); cs.append(bo * .8 * (1 - k) + pz * .86 * k)
        for j in range(1, 8):
            u = j / 8; x = -l[0] * (1 - 2 * u)
            fila.append((x, l[1], l[2] - .013 * np.sin(u * np.pi) * (1 - t[i]) ** .6)); cs.append(srgb("#7a3152"))
        inf.append(fila)
    v, c = rejilla(inf, cerrada_v=True, tapas=(True, True))
    abajo = malla("pico_inf", v, c, col=cs)
    # La lengua, acostada en la mandíbula.
    f = lambda p: capsula(p * [.62, 1, 1.9], np.array([0, -.186, .6285]) * [.62, 1, 1.9], np.array([0, -.236, .6215]) * [.62, 1, 1.9], .0135, .0085)
    v, c = volumen(f, (-.035, -.262, .605), (.035, -.165, .645), .0025)
    lengua = malla("lengua", v, c, col=np.tile(srgb("#ff7f96"), (len(v), 1)))
    # Las narinas: dos rendijas hundidas a los lados del lomo.
    partes = []
    for s in (1, -1):
        f = lambda p: capsula(p, np.array([.0125 * s, -.2155, .6715]), np.array([.0150 * s, -.2245, .6630]), .0029, .0021)
        partes.append(volumen(f, (min(.006 * s, .022 * s), -.232, .654), (max(.006 * s, .022 * s), -.207, .680), .001))
    v, c = une(partes); nar = malla("narinas", v, c, col=np.tile(srgb("#12121f"), (len(v), 1)))
    return arriba, abajo, lengua, nar


def garganta(nu=36, nv=8):
    """El fondo de la boca: una cortina delante de las plumas de la cara, que sigue el labio por dentro,
    va del paladar a la mandíbula y se estira al abrirla. Regresa también cuánto sigue a la mandíbula."""
    w = np.linspace(-1, 1, nu + 1); q = np.clip((abs(w) - .72) / .28, 0, 1); la = curva(LABIO, .40 - .24 * q); c = np.clip(w / .72, -1, 1); s = np.cos(c * np.pi / 2)
    x = la[:, 0] * .965 * c; y = la[:, 1] - .0065 * (1 - c ** 2); vs, k, col = [], [], []
    for j in range(nv + 1):
        v = j / nv; arriba, abajo = la[:, 2] + .0015 + .0085 * s, la[:, 2] - .0040 - .0100 * s
        vs += list(np.stack([x * (1 - .03 * v), y - .015 * v * v * s, arriba * (1 - v) + abajo * v], 1)); k += [v] * (nu + 1); col += [srgb("#36091f") * (.45 + .55 * abs(2 * v - 1))] * (nu + 1)
    caras = [(j * (nu + 1) + i, (j + 1) * (nu + 1) + i, (j + 1) * (nu + 1) + i + 1, j * (nu + 1) + i + 1) for j in range(nv) for i in range(nu)]
    return malla("garganta", np.array(vs), caras, col=np.array(col)), np.array(k)


# --- Patas --------------------------------------------------------------------------

DEDOS = [  # base, media, punta (pata izquierda)
    [(.121, .004, .034), (.099, -.040, .021), (.083, -.079, .0125)],
    [(.141, -.004, .036), (.151, -.056, .022), (.160, -.102, .0125)],
    [(.160, .010, .033), (.186, -.022, .020), (.208, -.048, .0125)],
]


def pata(s):
    def f(p):
        p = p * [s, 1, 1]
        d = capsula(p, (.128, .040, .135), (.137, .034, .052), .0265, .0235)
        d = funde(d, capsula(p, (.137, .034, .052), (.139, .020, .030), .0255, .0265), .018)
        d = funde(d, capsula(p, (.139, .030, .026), (.139, .052, .0215), .0245, .0195), .016)
        for a, b, c in DEDOS:
            w = funde(capsula(p, (.139, .016, .036), a, .023, .0185), capsula(p, a, b, .0180, .0150), .010)
            w = funde(w, capsula(p, b, c, .0156, .0120), .005)
            d = funde(d, w, .010)
        # El dedito de atrás, por dentro.
        d = funde(d, capsula(p, (.118, .042, .024), (.099, .058, .0135), .0125, .0088), .010)
        # La membrana: una lámina entre dedo y dedo, con la orilla en curva hacia adentro.
        for i in (0, 1):
            a, b = DEDOS[i], DEDOS[i + 1]
            o = np.array([.139, .016, .032]); pa, pb = np.array(a[2]) * 1., np.array(b[2]) * 1.
            na = np.cross(pa - o, pb - o); na /= np.linalg.norm(na); na *= np.sign(na[2])
            alto = (p - o) @ na
            ua, ub = pa - o, pb - o
            m = np.array([[ua @ ua, ua @ ub], [ua @ ub, ub @ ub]]); inv = np.linalg.inv(m)
            q = np.stack([(p - o) @ ua, (p - o) @ ub], -1) @ inv
            u, w = q[..., 0], q[..., 1]; su = u + w
            j = np.where(su > 1e-6, w / np.maximum(su, 1e-6), .5)
            limite = .985 - .215 * np.sin(np.clip(j, 0, 1) * np.pi) ** .8
            plano = np.maximum.reduce([-u, -w, su - limite]) * .11
            lam = np.maximum(plano, abs(alto + .0030) - .0024)
            d = funde(d, lam, .0045)
        return np.maximum(d, -(p[..., 2] - .0012))
    c0 = (.055, -.125, -.004) if s > 0 else (-.236, -.125, -.004)
    c1 = (.236, .085, .150) if s > 0 else (-.055, .085, .150)
    v, c = volumen(f, c0, c1, .0018)
    rosa, sombra, punta = srgb("#ff8f9c"), srgb("#d8556f"), srgb("#ffb7ae")
    z = v[:, 2]; k = suave01(.0, .05, z)[:, None]
    lejos = suave01(.02, .13, np.hypot(v[:, 0] - .139 * s, v[:, 1] - .02))[:, None]
    col = (sombra * (1 - k) + rosa * k) * (1 - .4 * lejos) + punta * .4 * lejos
    # La membrana, más oscura que los dedos que la sostienen.
    p = v * [s, 1, 1]; hueso = np.min([np.minimum(capsula(p, a, b, .016, .014), capsula(p, b, c_, .014, .011)) for a, b, c_ in DEDOS], 0)
    m = (suave01(.0015, .0090, hueso) * suave01(.045, .034, v[:, 2]) * suave01(.012, -.018, v[:, 1]))[:, None]
    col = col * (1 - m) + srgb("#e2506f") * m
    ob = malla(f"pata.{'L' if s > 0 else 'R'}", v, c, col=col)
    # Las garras: conos curvos, apenas hundidos en la punta de cada dedo.
    partes = []
    for a, b, q in DEDOS + [[None, (.110, .050, .018), (.099, .058, .0135)]]:
        b, q = lado(b, s), lado(q, s); d = normal(q - b); chico = a is None
        r0 = .0072 if chico else .0104; largo = .015 if chico else .0235; fila = []
        for i in range(9):
            t = i / 8; r = r0 * (1 - t) ** .75 + .0004
            o = q + d * (largo * t - .004) + np.array([0, 0, 1.]) * (.0035 * np.sin(t * np.pi) - .006 * t * t + (.001 if not chico else 0))
            x = normal(np.cross(d, [0, 0, 1.])); y = np.cross(x, d)
            fila.append([o + (x * np.cos(h) * .82 + y * np.sin(h)) * r for h in np.arange(12) / 12 * 2 * np.pi])
        partes.append(rejilla(fila, cerrada_v=True, tapas=(True, True)))
    v, c = une(partes); t = suave01(-.13, -.05, v[:, 1])[:, None] * 0
    garras = malla(f"garras.{'L' if s > 0 else 'R'}", v, c, col=np.tile(srgb("#3a3450"), (len(v), 1)))
    return ob, garras


# --- Collar, medallón y puños ----------------------------------------------------------

MEDALLA = np.array([0, -.2035, .4790])
MED_EJE = normal([0, -.955, .295])


def correa(bvh, n=96):
    t = np.arange(n) / n * 2 * np.pi; z = cuello(t); r = []
    for a, h in zip(t, z):
        d = Vector((np.sin(a), -np.cos(a), 0)); mejor = 0.
        for dz in (-.019, -.012, -.006, 0, .006, .012, .019):
            k = bvh.ray_cast(Vector((0, 0, h + dz)), d, .4)
            if k[0] is not None:
                mejor = max(mejor, k[3])
        r.append(mejor)
    r = np.array(r); g = np.fft.rfft(r); g[6:] = 0; r = np.fft.irfft(g, n) + .0078
    c = np.stack([np.sin(t) * r, -np.cos(t) * r, z], 1)
    af = np.stack([np.sin(t), -np.cos(t), np.full(n, .10)], 1)
    v, k = tubo(c, af, .031, .0115, redondeo=.45, lados=20)
    return malla("correa", v, k), c, af


def caja(centro, x, y, z, a, b, c, bisel=.25):
    """Placa con los cantos redondos: medidas a×b, grueso c; z es hacia afuera."""
    p = []
    for h, k in ((-.5, .90), (-.32, 1.), (.30, 1.), (.5, .86)):
        q = np.arange(28) / 28 * 2 * np.pi + np.pi / 28
        ex = np.sign(np.cos(q)) * abs(np.cos(q)) ** bisel * a / 2 * k; ey = np.sign(np.sin(q)) * abs(np.sin(q)) ** bisel * b / 2 * k
        p.append(np.array(centro) + np.outer(ex, x) + np.outer(ey, y) + np.array(z) * h * c)
    return rejilla(p, cerrada_v=True, tapas=(True, True))


def estrella(centro, eje, r, grueso, puntas=4, ri=.24, n=8, arriba=(0, 0, 1)):
    """La estrella de cuatro puntas de Andromeda, con los lados en curva y lomo al centro."""
    e = normal(eje); a = np.array(arriba, float); a = normal(a - e * (a @ e)); s = np.cross(a, e)
    borde = []
    for k in range(puntas):
        for i in range(n):
            t = i / n; h = (k + t) / puntas * 2 * np.pi
            u = abs(t - .5) * 2
            borde.append((h, r * (ri + (1 - ri) * u ** 3.2)))
    c = np.array(centro, float); p = [c + (s * np.sin(h) + a * np.cos(h)) * q for h, q in borde]
    m = len(p); v = p + [c + e * grueso, c - e * grueso * .3]
    f = [(i, (i + 1) % m, m) for i in range(m)] + [((i + 1) % m, i, m + 1) for i in range(m)]
    return np.array(v), f


def collar(bvh):
    co, cam, af = correa(bvh)
    out = [co]
    e, c = MED_EJE, MEDALLA
    aro = [(.0315, .004), (.0325, .0095), (.0345, .0125), (.0385, .0130), (.0425, .0110), (.0440, .0065), (.0435, -.002), (.0400, -.0085), (.0300, -.0105), (.0010, -.0110)]
    v, k = torno(aro, 72, c, e); out.append(malla("medalla_aro", v, k))
    v, k = torno([(.0001, -.0005), (.012, -.0002), (.024, .0012), (.0322, .0050)], 64, c, e)
    a = np.array([0, 0, 1.]); a = normal(a - e * (a @ e)); s = np.cross(a, e)
    uv = np.stack([(v - c) @ s / .066 + .5, (v - c) @ a / .066 + .5], 1)
    out.append(malla("medalla_fondo", v, k, uv=uv))
    v, k = estrella(c + e * .0045, e, .0245, .0052, ri=.20); out.append(malla("medalla_estrella", v, k, suave=False))
    v, k = torno([(.0327, .0060), (.030, .0105), (.024, .0148), (.016, .0178), (.008, .0193), (.0001, .0197)], 64, c, e)
    out.append(malla("medalla_cristal", v, k))
    # El broche que la une a la correa y dos placas con luz a cada lado.
    v, k = caja(c + np.array([0, .0125, .0385]), (1, 0, 0), normal([0, .30, .95]), normal([0, -.95, .30]), .034, .026, .015, .3)
    partes = [(v, k)]; luces = []
    n = len(cam)
    for g, w in ((27, .030), (-27, .030), (47, .022), (-47, .022)):
        i = int(round(g / 360 * n)) % n; z = normal(af[i]); x = normal(cam[(i + 1) % n] - cam[i - 1]); y = np.cross(z, x)
        partes.append(caja(cam[i] + z * .0035, x, y, z, w, .037, .0125, .28))
        luces.append(caja(cam[i] + z * .0100, x, y, z, w * .42, .0125, .0030, .35))
    v, k = une(partes); out.append(malla("placas", v, k))
    v, k = une(luces); out.append(malla("luces_collar", v, k))
    return out


def puno(bvh, s, n=64):
    """La pulsera: abraza la aleta y lleva encima una pantalla redonda."""
    x0 = .3225; c0 = np.array([x0 * s, .0150, .5005]); t = np.arange(n) / n * 2 * np.pi; r = []
    for a in t:
        d = Vector((0, np.cos(a), np.sin(a))); m = 0.
        for dx in (-.012, 0, .012):
            k = bvh.ray_cast(Vector(c0 + [dx * s, 0, 0]), d, .2); m = max(m, k[3] if k[0] is not None else 0)
        r.append(m)
    r = np.array(r); g = np.fft.rfft(r); g[5:] = 0; r = np.fft.irfft(g, n) + .0044
    d = np.stack([0 * t, np.cos(t), np.sin(t)], 1); cam = c0 + d * r[:, None]
    nom = "L" if s > 0 else "R"
    v, k = tubo(cam, d, .036, .0105, redondeo=.42, lados=20)
    partes = [(v, k)]
    for q in (-1, 1):  # dos filetes
        partes.append(tubo(cam + d * .0048 + [q * .0135, 0, 0], d, .0052, .0040, redondeo=.7, lados=8))
    top = cam[n // 4] + [0, 0, .0045]; e = np.array([0, 0, 1.])
    partes.append(torno([(.0245, .0075), (.0262, .0105), (.0300, .0108), (.0325, .0085), (.0330, .0030), (.0315, -.004), (.001, -.004)], 56, top, e, (0, 1, 0)))
    v, k = une(partes); aro = malla(f"puno.{nom}", v, k)
    v, k = torno([(.0001, .0070), (.012, .0070), (.0250, .0078)], 48, top, e, (0, 1, 0))
    uv = np.stack([(v[:, 0] - top[0]) * s / .0504 + .5, (v[:, 1] - top[1]) / .0504 + .5], 1)
    pan = malla(f"pantalla.{nom}", v, k, uv=uv)
    v, k = torno([(.0252, .0088), (.021, .0112), (.013, .0132), (.006, .0140), (.0001, .0142)], 48, top, e, (0, 1, 0))
    vid = malla(f"cristal_puno.{nom}", v, k)
    luces = []
    for g in (200, 340, 270):
        i = int(g / 360 * n); luces.append(caja(cam[i] + d[i] * .0052, (1, 0, 0), np.cross(d[i], [1, 0, 0]), d[i], .0085, .0105, .0030, .35))
    v, k = une(luces); lu = malla(f"luces_puno.{nom}", v, k)
    return aro, pan, vid, lu


def main():
    salida = sys.argv[sys.argv.index("--") + 1]
    os.makedirs(CACHE, exist_ok=True)
    cu = aligera(funde_todo(cuerpo()), 21000); bvh = arbol(cu)
    pico()
    for s in (1, -1):
        L = "L" if s > 0 else "R"
        ojo(s)
        v, c = borde_ojo(s); malla(f"borde_ojo.{L}", v, c)
        pata(s); puno(bvh, s)
    collar(bvh)
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            solo(o); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
            if o.name != "cuerpo" and not o.name.startswith("parpado"):
                bpy.ops.mesh.normals_make_consistent(inside=False)
            bpy.ops.object.mode_set(mode="OBJECT"); print(o.name, len(o.data.vertices), len(o.data.polygons))
    bpy.ops.wm.save_as_mainfile(filepath=salida)


if __name__ == "__main__":
    main()
