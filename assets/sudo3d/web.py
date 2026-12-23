"""Prepara a Sudo para la página: mallas ligeras, pesos y texturas en archivos chicos.

    python web.py -- <sudo.blend> <carpeta de salida>

Todo queda en las medidas y ejes de Blender; la página lo pone de pie con un solo giro."""
import base64
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from PIL import Image  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

import materiales as M  # noqa: E402
from campos import Campos  # noqa: E402
from forma import CACHE, garganta  # noqa: E402
from posar import deforma, matrices, poses  # noqa: E402
from retratos import DUENO  # noqa: E402
from taller import aplica, coord, normal, normales, solo, srgb, suave01  # noqa: E402

b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


def cuantiza(v):
    mn, mx = v.min(0), v.max(0); e = np.maximum(mx - mn, 1e-9); return np.round((v - mn) / e * 65535).astype(np.uint16), mn, e


def triangulos(me):
    me.calc_loop_triangles(); n = len(me.loop_triangles); t, l = np.empty(n * 3, np.int32), np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); me.loop_triangles.foreach_get("loops", l); return t.reshape(-1, 3), l.reshape(-1, 3)


def parte_por_uv(ob):
    """Un vértice por cada pareja (punto, uv): (índice original, uv, triángulos)."""
    t, l = triangulos(ob.data); uv = np.empty(len(ob.data.loops) * 2, np.float32); ob.data.uv_layers.active.data.foreach_get("uv", uv); uv = np.round(uv.reshape(-1, 2) * 65535).astype(np.int64); lv = np.empty(len(ob.data.loops), np.int32); ob.data.loops.foreach_get("vertex_index", lv)
    k = np.stack([lv, uv[:, 0], uv[:, 1]], 1); u, inv = np.unique(k, axis=0, return_inverse=True); return u[:, 0], u[:, 1:].astype(np.uint16), inv.reshape(-1)[l]


def ordena(t, n):
    """Triángulos vecinos seguidos (mejor para la tarjeta de video y para comprimir)."""
    c = t.min(1); return t[np.argsort(c, kind="stable")]


def hornea(P, uv, t, atributos, lado):
    """Pinta en la textura el lugar 3D de cada pixel: (máscara, atributos interpolados)."""
    U = uv.astype(float) / 65535 * lado; out = [np.zeros((lado, lado, a.shape[1]), np.float32) for a in atributos]; ma = np.zeros((lado, lado), bool)
    for tr in t:
        a, b, c = U[tr]; x0, y0 = np.floor(np.minimum(np.minimum(a, b), c) - 1).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c) + 1).astype(int); x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, lado), min(y1, lado)
        if x1 <= x0 or y1 <= y0:
            continue
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-9:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); w0 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / d; w1 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / d; w2 = 1 - w0 - w1; k = (w0 >= -.02) & (w1 >= -.02) & (w2 >= -.02)
        if not k.any():
            continue
        w = np.stack([w0[k], w1[k], w2[k]], 1); ma[y0:y1, x0:x1][k] = True
        for o, at in zip(out, atributos):
            o[y0:y1, x0:x1][k] = w @ at[tr]
    return ma, out


def sangra(img, ma, n=10):
    """Extiende los colores fuera de cada isla para que no se vean costuras."""
    from scipy.ndimage import distance_transform_edt
    d, (i, j) = distance_transform_edt(~ma, return_indices=True); return img[i, j]


def sombra(v, n, arb, rayos=72):
    """Qué tanto cielo ve cada punto (0 tapado, 1 abierto)."""
    rng = np.random.default_rng(1); d = normal(rng.normal(size=(rayos, 3))); r = np.zeros(len(v))
    for i, (p, m) in enumerate(zip(v, n)):
        k = d @ m; q = np.where(k[:, None] < 0, d - 2 * k[:, None] * m, d); w = abs(k); o = Vector((p + m * .006).tolist()); s = 0.
        for x, y in zip(q, w):
            h = arb.ray_cast(o, Vector(x.tolist()), .34)
            s += y * (1. if h[0] is None else min(1., h[3] / .34) ** .7 * .8)
        r[i] = s / w.sum()
    return r


# Cómo se ve cada pieza en la página: color, qué tan áspera, qué tan metálica, cuánta luz propia.
LOOK = {"garras": (None, .30, 0, 0), "pico": (None, .34, 0, 0), "narinas": ("#0c0c18", .6, 0, 0), "lengua": (None, .35, 0, 0), "garganta": (None, .55, 0, 0), "borde_ojo": ("#070612", .38, 0, 0), "correa": ("#1c1933", .58, 0, 0), "placas": ("#b9bbdc", .26, 1, 0), "puno": ("#b9bbdc", .26, 1, 0), "luces": ("#5fe6ff", .4, 0, 1), "medalla_aro": ("#b9bbdc", .24, 1, 0), "medalla_estrella": ("#a8f4ff", .3, 0, .85), "pata": (None, .46, 0, 0),
        "piloto_aro": ("#c6c0ee", .27, .2, 0), "piloto_aro_luz": ("#5fe6ff", .4, 0, 1), "piloto_remaches": ("#b4b6da", .26, 1, 0), "piloto_antena": ("#b4b6da", .26, 1, 0), "piloto_antena_luz": ("#ff7cc4", .4, 0, 1), "piloto_tanques": ("#c6c0ee", .27, .2, 0), "piloto_franjas": ("#6a35d8", .28, .5, 0), "piloto_toberas": ("#4a4a70", .34, 1, 0), "piloto_luces": ("#5fe6ff", .4, 0, 1), "piloto_arnes": ("#1f1b3a", .7, 0, 0), "piloto_hebillas": ("#b4b6da", .26, 1, 0), "piloto_llave": ("#f2b63c", .22, 1, 0), "piloto_llave_signo": ("#5a3208", .45, .6, 0),
        "super_broches": ("#f2b63c", .22, 1, 0), "super_escudo_filo": ("#c4c6e6", .24, 1, 0), "super_escudo": ("degradado", .32, .0, .06), "super_signo": ("#ffffff", .25, 0, .35), "dj_concha": ("#4a29bd", .20, .35, 0), "dj_cojin": ("#ff4f9f", .78, 0, 0), "dj_luces": ("#5fe6ff", .4, 0, 1), "dj_estrellas": ("#ff7cc4", .4, 0, 1), "navidad_gorro": ("#8a0416", .86, 0, 0)}


# Cuántos triángulos le bastan a cada pieza en la pantalla.
TOPE = {"garras": 220, "pico": 9999, "lengua": 700, "narinas": 160, "borde_ojo": 1400, "correa": 1100, "placas": 420, "luces": 200, "medalla_aro": 620, "puno": 1250, "piloto_aro": 1500, "piloto_aro_luz": 420, "piloto_remaches": 300, "piloto_antena": 260, "piloto_antena_luz": 120, "piloto_tanques": 1000, "piloto_franjas": 760, "piloto_toberas": 620, "piloto_luces": 420, "piloto_arnes": 560, "piloto_llave": 900, "piloto_llave_signo": 300, "piloto_burbuja": 2200, "piloto_reflejos": 9999, "dj_concha": 1500, "dj_cojin": 900, "dj_luces": 560, "navidad_gorro": 1500, "parpado": 9999, "destello": 9999, "super": 9999}


class Bulto:
    """Junta piezas opacas en una sola malla: color y material van en cada punto."""

    def __init__(self):
        self.p, self.n, self.c, self.m, self.h, self.w, self.x, self.t, self.k = [], [], [], [], [], [], [], [], 0

    def mete(self, ob, look, pesos=None, hueso=0, flex=None, tope=None):
        v0, n0 = coord(ob), normales(ob); tris = len(triangulos(ob.data)[0]); tope = TOPE.get(max((q for q in TOPE if ob.name.startswith(q)), key=len, default=None), max(260, tris * .42)) if tope is None else tope
        if pesos is None and tris > tope and ob.data.polygons[0].use_smooth:  # menos triángulos, las mismas normales
            aplica(ob, "TRIANGULATE"); aplica(ob, "DECIMATE", ratio=tope / tris); v = coord(ob); n = n0[cKDTree(v0).query(v)[1]]
        else:
            v, n = v0, n0
        mw = np.array(ob.matrix_world); v = v @ mw[:3, :3].T + mw[:3, 3]; n = normal(n @ np.linalg.inv(mw[:3, :3])); t, _ = triangulos(ob.data)
        # Los cantos duros llevan puntos dobles para no verse inflados.
        plano = not ob.data.polygons[0].use_smooth
        if plano:
            a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; q = normal(np.cross(b - a, c - a)); v, n = v[t].reshape(-1, 3), np.repeat(q, 3, 0); vieja = t.reshape(-1); t = np.arange(len(v)).reshape(-1, 3)
        else:
            vieja = np.arange(len(v))
        col, ru, me, em = look
        if col is None:
            a = ob.data.attributes["tinte"]; c = np.empty(len(ob.data.vertices) * 4, np.float32); a.data.foreach_get("color", c); c = c.reshape(-1, 4)[vieja, :3]
        elif col == "degradado":
            k = np.clip((v[:, 2].max() - v[:, 2]) / np.ptp(v[:, 2]) * .8 + (v[:, 0] - v[:, 0].min()) / np.ptp(v[:, 0]) * .25, 0, 1)[:, None]; c = srgb("#0a8ede") * (1 - k) + srgb("#6a10e6") * k
        else:
            c = np.tile(srgb(col), (len(v), 1))
        s = np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055); self.c.append(np.round(np.clip(s, 0, 1) * 255).astype(np.uint8)); self.m.append(np.tile(np.round(np.array([ru, me, em, 0]) * 255).astype(np.uint8), (len(v), 1)))
        if pesos is None:
            h = np.zeros((len(v), 4), np.uint8); h[:, 0] = hueso; w = np.zeros((len(v), 4), np.uint8); w[:, 0] = 255
        else:
            h, w = cuatro(pesos[vieja])
        self.h.append(h); self.w.append(w); self.x.append(np.zeros(len(v), np.uint8) if flex is None else np.round(np.clip(flex(v), 0, 1) * 255).astype(np.uint8)); self.p.append(v); self.n.append(n); self.t.append(t + self.k); self.k += len(v)

    def json(self):
        p, mn, e = cuantiza(np.concatenate(self.p)); t = np.concatenate(self.t); m = np.concatenate(self.m); m[:, 3] = np.concatenate(self.x)
        return dict(n=int(self.k), min=mn.round(6).tolist(), esc=e.round(6).tolist(), p=b64(p), nor=b64(np.round(np.concatenate(self.n) * 127).astype(np.int8)), c=b64(np.concatenate(self.c)), m=b64(m), h=b64(np.concatenate(self.h)), w=b64(np.concatenate(self.w)), t=b64(t.astype(np.uint16)))


def cuatro(w):
    o = np.argsort(-w, 1)[:, :4]; q = np.take_along_axis(w, o, 1); q = q / q.sum(1, keepdims=True); r = np.floor(q * 255).astype(int); r[:, 0] += 255 - r.sum(1); return o.astype(np.uint8), r.astype(np.uint8)


def con_uv(ob, lejos=None):
    """Malla con textura propia (medallón, pantallas, capa, disco)."""
    v, n = coord(ob), normales(ob); mw = np.array(ob.matrix_world); v = v @ mw[:3, :3].T + mw[:3, 3]; n = normal(n @ np.linalg.inv(mw[:3, :3])); i, uv, t = parte_por_uv(ob); p, mn, e = cuantiza(v[i]); return dict(n=len(i), min=mn.round(6).tolist(), esc=e.round(6).tolist(), p=b64(p), nor=b64(np.round(n[i] * 127).astype(np.int8)), uv=b64(uv), t=b64(t.astype(np.uint16)))


def guarda(ruta, px, calidad=86, **kw):
    Image.fromarray(np.round(np.clip(px, 0, 1) * 255).astype(np.uint8)).save(ruta, "WEBP", quality=calidad, method=6, **kw); print(os.path.basename(ruta), px.shape, os.path.getsize(ruta) // 1024, "KB", flush=True)


def main():
    a = sys.argv[sys.argv.index("--") + 1:]; sale = a[1]; piezas = "piezas" in a; os.makedirs(sale, exist_ok=True); bpy.ops.wm.open_mainfile(filepath=a[0]); d = np.load(CACHE + "/pesos.npz"); nom = [str(x) for x in d["nombres"]]; po = poses(); piel = np.load(CACHE + "/piel.npz"); ca = Campos((piel["v"][::3], piel["n"][::3])); O = bpy.data.objects; r = {"huesos": po["huesos"], "mallas": {}}
    # ---- La piel con plumas ----
    if piezas:  # la piel de la vez pasada sirve igual
        r["mallas"]["cuerpo"] = json.load(open(sale + "/sudo.json"))["mallas"]["cuerpo"]
    else:
        cu = O["cuerpo"]; solo(cu); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=np.radians(74), island_margin=.0045, area_weight=.2, correct_aspect=True, scale_to_bounds=False); bpy.ops.object.mode_set(mode="OBJECT")
        v = coord(cu); no = piel["n"][cKDTree(piel["v"]).query(v)[1]]; w = d["cuerpo"]; i, uv, t = parte_por_uv(cu); print("piel", len(v), "→", len(i), "puntos", len(t), "triángulos")
        m = matrices(po["huesos"], po["mov"]["reposo"]["cuadros"][0]); vp, npz = deforma(v, w, nom, m), normal(deforma(no, w, nom, m, True)); tr, _ = triangulos(cu.data); ao = sombra(vp, npz, BVHTree.FromPolygons(vp.tolist(), tr.tolist())); print("sombra", ao.min().round(2), ao.mean().round(2))
        L = ca.largo(v); F = ca.peina(v, no); p, mn, e = cuantiza(v[i]); h, ww = cuatro(w[i])
        r["mallas"]["cuerpo"] = dict(n=len(i), min=mn.round(6).tolist(), esc=e.round(6).tolist(), p=b64(p), nor=b64(np.round(no[i] * 127).astype(np.int8)), flujo=b64(np.round(F[i] * 127).astype(np.int8)), largo=b64(np.round(np.clip(L[i] / .0170, 0, 1) * 255).astype(np.uint8)), ao=b64(np.round(np.clip(ao[i], 0, 1) * 255).astype(np.uint8)), uv=b64(uv), h=b64(h), w=b64(ww), t=b64(ordena(t, len(i)).astype(np.uint16)))
        lado = 2048; ma, (P, N) = hornea(v, uv, t, [v[i], no[i]], lado); q, z = P[ma], normal(N[ma]); g = range(0, len(q), 200000); col = np.concatenate([ca.color(q[k:k + 200000], z[k:k + 200000]).astype(np.float32) for k in g]); es = np.concatenate([np.maximum(ca.estrellas(q[k:k + 200000]), ca.polvo(q[k:k + 200000]) * .9).astype(np.float32) for k in g]); img = np.zeros((lado, lado, 4), np.float32); img[ma] = np.concatenate([M._a_srgb(col), es[:, None]], 1); print("textura llena al", round(ma.mean() * 100), "%")
        img = sangra(img, ma); img = img[::-1]; guarda(sale + "/plumas.webp", img[..., :3], 88); guarda(sale + "/estrellas.webp", np.repeat(img[..., 3:], 3, 2), 80)
    # ---- Lo que siempre trae puesto ----
    for k, n in (("pata.L", 1500), ("pata.R", 1500)):
        x = O[k]; q0 = coord(x); w0 = d[k]; ar = cKDTree(q0); aplica(x, "DECIMATE", ratio=n * 2 / len(x.data.polygons)); d_ = w0[ar.query(coord(x))[1]]; x["pesos"] = 1; O[k]["n"] = 1; PES[k] = d_
        at = x.data.attributes["tinte"]  # el color sobrevive al recorte
    base = Bulto(); quien = lambda k: LOOK[max((q for q in LOOK if k.startswith(q)), key=len)]
    for k in ("pata.L", "pata.R"):
        base.mete(O[k], quien(k), pesos=PES[k])
    for k, hu in DUENO.items():
        if k.startswith(("cuenca", "medalla_fondo", "medalla_cristal", "cristal", "pantalla", "pico_inf", "lengua")):
            continue
        # El delineado va marcado: al cerrar el ojo se mete a la cuenca y solo queda la línea del párpado.
        base.mete(O[k], quien(k), hueso=nom.index(hu), flex=(lambda v: np.ones(len(v))) if k.startswith("borde_ojo") else None)
    g, baja = garganta(); w = np.zeros((len(baja), len(nom)), np.float32); w[:, nom.index("cabeza")] = 1 - baja; w[:, nom.index("pico")] = baja; base.mete(g, quien("garganta"), pesos=w)
    r["mallas"]["base"] = base.json(); man = Bulto(); [man.mete(O[k], quien(k), hueso=nom.index("pico")) for k in ("pico_inf", "lengua")]; r["mallas"]["mandibula"] = man.json()
    for k in ("medalla_fondo", "pantalla.L", "pantalla.R"):
        r["mallas"][k] = {**con_uv(O[k]), "hueso": DUENO[k]}
    for k in ("medalla_cristal", "cristal_puno.L", "cristal_puno.R"):
        b = Bulto(); b.mete(O[k], ("#ffffff", .05, 0, 0), hueso=nom.index(DUENO[k])); r["mallas"][k] = b.json()
    # Ojos: el nodo que estira la esfera y el que la orienta.
    r["ojos"] = {l: dict(lugar=[round(x, 6) for x in O[f"cuenca.{l}"].location], radios=[round(x, 6) for x in O[f"cuenca.{l}"].scale], marco=[round(x, 6) for x in (lambda q: (q.x, q.y, q.z, q.w))(O[f"marco.{l}"].rotation_quaternion)]) for l in "LR"}
    for k in ("parpado_sup.L", "parpado_inf.L", "destello.L"):
        ob = O[k]; b = Bulto(); mw = ob.matrix_world.copy(); ob.parent = None; ob.matrix_world.identity(); ob.matrix_basis.identity(); bpy.context.view_layer.update(); b.mete(ob, (None, .7, 0, .16) if k[0] == "p" else ("#ffffff", .2, 0, 1), flex=(lambda v: (v[:, 0] / 1.05) ** 2) if k[0] == "p" else None); r["mallas"][k.split(".")[0]] = b.json()
    # ---- Trajes ----
    for tj in ("piloto", "super", "dj", "navidad"):
        b = Bulto()
        for o in [o for o in bpy.context.scene.objects if o.get("traje") == tj]:
            k = o.name
            if k in ("super_capa", "super_cuello", "dj_disco"):
                r["mallas"][k] = {**con_uv(o), "hueso": o["hueso"]}; continue
            if k in ("piloto_burbuja", "piloto_reflejos", "navidad_ribete", "navidad_pompon"):
                q = Bulto(); 
                if k.startswith("navidad"):
                    aplica(o, "DECIMATE", ratio=(2600 if "ribete" in k else 700) / len(o.data.polygons)); fl = (lambda v: np.ones(len(v))) if "pompon" in k else None; q.mete(o, ("#f6f3ff", .9, 0, 0), hueso=nom.index(o["hueso"]), flex=fl)
                else:
                    q.mete(o, (None if "reflejos" in k else "#ffffff", .05, 0, 0), hueso=nom.index(o["hueso"]))
                r["mallas"][k] = q.json()
                if "reflejos" in k:
                    c = np.empty(len(o.data.vertices) * 4, np.float32); o.data.attributes["tinte"].data.foreach_get("color", c); r["mallas"][k]["alfa"] = b64(np.round(c.reshape(-1, 4)[:, 3] * 255).astype(np.uint8))
                continue
            fl = None
            if k == "navidad_gorro":
                fl = lambda v: suave01(.88, 1.02, v[:, 2]) * .35 + suave01(.02, .20, v[:, 0]) * .65
            if k in ("piloto_antena", "piloto_antena_luz"):
                fl = lambda v: np.clip((v[:, 2] - .55) / .2, 0, 1) ** 2
            if k.startswith("piloto_llave"):
                fl = lambda v: np.full(len(v), .5)
            b.mete(o, LOOK[k], hueso=nom.index(o["hueso"]), flex=fl)
        r["mallas"][tj] = b.json(); print(tj, b.k, "puntos")
    json.dump(r, open(sale + "/sudo.json", "w"), separators=(",", ":")); print("sudo.json", os.path.getsize(sale + "/sudo.json") // 1024, "KB", {k: x["n"] for k, x in r["mallas"].items()})
    # ---- Dibujos ----
    if piezas:
        return
    guarda(sale + "/iris.webp", M.iris(1024)[::2, ::2] * .5 + M.iris(1024)[1::2, 1::2] * .5, 90); guarda(sale + "/medalla.webp", M.fondo_medalla(256), 86); guarda(sale + "/capa.webp", np.asarray(Image.fromarray(np.round(M.cielo() * 255).astype(np.uint8)).resize((1024, 732), Image.LANCZOS)) / 255, 84); guarda(sale + "/vinilo.webp", np.asarray(Image.fromarray(np.round(M.vinilo() * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS)) / 255, 86)


PES = {}
if __name__ == "__main__":
    main()
