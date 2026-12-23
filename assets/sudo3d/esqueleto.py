"""Cuánto jala cada hueso de cada punto de la piel. Los pesos salen del Sudo que ya se movía bien
(Sudo.blend, calor de hueso) y se pasan a la piel nueva; la cola, el copete y las patas se
reparten aquí.

    python esqueleto.py -- <forma.blend> <Sudo anterior.blend>   → _cache/pesos.npz
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

from forma import CACHE, cuello  # noqa: E402
from posar import poses  # noqa: E402
from taller import coord, suave01  # noqa: E402


def viejos(ruta):
    bpy.ops.wm.open_mainfile(filepath=ruta); ob = bpy.data.objects["Sudo"]; me = ob.data; nom = [g.name.replace("aleta_punta", "punta") for g in ob.vertex_groups]
    w = np.zeros((len(me.vertices), len(nom)))
    for v in me.vertices:
        for g in v.groups:
            w[v.index, g.group] = g.weight
    # Solo el cuerpo: la pieza suelta más grande.
    vec = [[] for _ in me.vertices]
    for e in me.edges:
        a, b = e.vertices; vec[a].append(b); vec[b].append(a)
    visto = np.zeros(len(vec), bool); mejor = []
    for i in range(len(vec)):
        if visto[i]:
            continue
        pila, este = [i], []; visto[i] = True
        while pila:
            x = pila.pop(); este.append(x)
            for y in vec[x]:
                if not visto[y]:
                    visto[y] = True; pila.append(y)
        if len(este) > len(mejor):
            mejor = este
    s = set(mejor); v = coord(ob); me.calc_loop_triangles(); tr = [tuple(t.vertices) for t in me.loop_triangles if t.vertices[0] in s]
    return v, tr, w, nom


def main():
    a = sys.argv[sys.argv.index("--") + 1:]; v0, tr, w0, nom0 = viejos(a[1]); arb = BVHTree.FromPolygons(v0.tolist(), tr)
    bpy.ops.wm.open_mainfile(filepath=a[0]); hu = poses()["huesos"]; nom = [h[0] for h in hu]; r = {"nombres": nom}
    ob = bpy.data.objects["cuerpo"]; v = coord(ob); w = np.zeros((len(v), len(nom))); T = np.array(tr)
    for i, p in enumerate(v):
        q, _, k, _ = arb.find_nearest(p.tolist()); a_, b_, c_ = v0[T[k]]; q = np.array(q)
        e0, e1, e2 = b_ - a_, c_ - a_, q - a_; d00, d01, d11, d20, d21 = e0 @ e0, e0 @ e1, e1 @ e1, e2 @ e0, e2 @ e1; dn = max(d00 * d11 - d01 * d01, 1e-18)
        y = (d11 * d20 - d01 * d21) / dn; z = (d00 * d21 - d01 * d20) / dn; m = np.clip([1 - y - z, y, z], 0, 1); m /= m.sum(); f = m @ w0[T[k]]
        for g, x in zip(nom0, f):
            g = "cuerpo" if g.startswith(("pie", "raiz")) else g
            w[i, nom.index(g)] += x
    # Copete: el que ya tenía peso de cresta se reparte por altura. Cola: su propio hueso.
    k = suave01(.890, .915, v[:, 2]); cr, ca = nom.index("cresta"), nom.index("cabeza"); s = w[:, cr] + w[:, ca]; w[:, cr] = s * k; w[:, ca] = s * (1 - k)
    k = suave01(.212, .262, v[:, 1]) * (v[:, 2] < .21); w *= (1 - k)[:, None]; w[:, nom.index("cola")] += k
    # Junto a la correa nada jala desde el hombro: así el collar no se hunde al bajar las aletas.
    co = suave01(.018, .075, np.abs(v[:, 2] - cuello(np.arctan2(v[:, 0], -v[:, 1])))) ; co = np.where((np.hypot(v[:, 0], v[:, 1]) < .24) & (np.abs(v[:, 0]) < .215), np.maximum(co, suave01(.185, .215, np.abs(v[:, 0]))), 1)
    for L in "LR":
        j = nom.index("aleta." + L); s = w[:, j].copy(); w[:, j] = s * co; w[:, nom.index("pecho")] += s * (1 - co)
    # Un poco de suavizado para que los hombros y el cuello doblen parejo.
    import scipy.sparse as sp
    e = np.empty(len(ob.data.edges) * 2, np.int32); ob.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); n = len(v)
    A = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A = sp.diags(1 / np.asarray(A.sum(1)).ravel()) @ A
    for _ in range(10):
        w = .5 * w + .5 * (A @ w)
    # Los dos lados iguales.
    from scipy.spatial import cKDTree
    esp = v * [-1, 1, 1]; _, j = cKDTree(v).query(esp); per = [nom.index(x.replace(".L", ".#").replace(".R", ".L").replace(".#", ".R")) for x in nom]; w = (w + w[j][:, per]) / 2
    # Cuatro huesos por punto, como pide la tarjeta de video.
    o = np.argsort(-w, 1)[:, :4]; m = np.zeros_like(w); np.put_along_axis(m, o, np.take_along_axis(w, o, 1), 1); w = m / m.sum(1, keepdims=True); r["cuerpo"] = w
    for L in "LR":
        v = coord(bpy.data.objects[f"pata.{L}"]); m = np.zeros((len(v), len(nom))); k = suave01(.088, .046, v[:, 2]); m[:, nom.index("pie." + L)] = k; m[:, nom.index("pierna." + L)] = 1 - k; r[f"pata.{L}"] = m
    np.savez_compressed(CACHE + "/pesos.npz", **r); print("pesos listos", {k: getattr(x, "shape", None) for k, x in r.items()})


if __name__ == "__main__":
    main()
