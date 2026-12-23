"""Las plumas de Sudo, una por una: dónde nacen, cómo se curvan y de qué color son.
Se calculan una vez en la posición de fábrica y cada pose las lleva con su piel."""
import bpy
import numpy as np
from scipy.spatial import cKDTree

from posar import deforma
from taller import normal, srgb, suave01

PTS = 6  # puntos por pluma


def nacen(ob, pesos, campos, n, semilla=5, tinte_cresta=None, grosor=1.):
    me = ob.data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3)
    v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    d = np.load(__import__("forma").CACHE + "/piel.npz"); arb = cKDTree(d["v"]); no = d["n"][arb.query(v)[1]]
    p = v[t]; ar = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1); c = p.mean(1)
    # Más tupido en la cara, que es lo que se ve de cerca.
    ar = ar * (1 + .9 * suave01(.55, .64, c[:, 2]) * suave01(.02, -.10, c[:, 1]) + .5 * (c[:, 2] > .88))
    rng = np.random.default_rng(semilla); k = rng.choice(len(t), n, p=ar / ar.sum()); r, s = np.sqrt(rng.random(n)), rng.random(n); w = np.stack([1 - r, r * (1 - s), r * s], 1)
    P = (p[k] * w[..., None]).sum(1); N = normal((no[t[k]] * w[..., None]).sum(1)); W = (pesos[t[k]] * w[..., None]).sum(1)
    L = campos.largo(P); g = L > .0006; P, N, W, L = P[g], N[g], W[g], L[g]; m = len(P)
    F = campos.peina(P, N); la = np.cross(N, F)
    # Cada pluma se sale un poco de la fila, y se juntan en mechoncitos.
    ang = rng.normal(0, .20, m)[:, None]; F = F * np.cos(ang) + la * np.sin(ang); L = L * rng.uniform(.76, 1.10, m)
    pelusa = rng.random(m) < .07; L = np.where(pelusa, L * 1.30, L)
    cen = rng.choice(m, max(1, m // 26), replace=False); _, j = cKDTree(P[cen]).query(P, workers=-1); hacia = P[cen][j] - P; hacia -= N * (hacia * N).sum(1, keepdims=True)
    acuesta = np.where(pelusa, .55, 1.) * rng.uniform(.80, 1.15, m); pts = []
    for q in range(PTS):
        h = q / (PTS - 1); sube = h * .86 - h * h * .30; va = (h * .28 + h * h * .62) * acuesta
        pts.append(P + N * (L * sube)[:, None] + F * (L * va)[:, None] + hacia * (np.minimum(L / .016, 1) * h ** 1.6 * .26)[:, None])
    X = np.stack(pts, 1); col = campos.color(P, N, tinte_cresta); es = np.maximum(campos.estrellas(X.reshape(-1, 3)).reshape(m, PTS), campos.polvo(P)[:, None] * np.linspace(0, 1, PTS) ** .8); vari = rng.normal(1, .085, m)[:, None]
    rad = np.where(pelusa, .45, 1.) * rng.uniform(.8, 1.15, m) * (.55 + .45 * np.minimum(L / .012, 1)) * grosor
    return dict(x=X.astype(np.float32), w=W, col=np.clip(col * vari, 0, 1).astype(np.float32), es=es.astype(np.float32), rad=rad.astype(np.float32))


def borrego(ob, n, largo, color, semilla=2):
    """Pelusa rizada para el ribete y la borla del gorro."""
    me = ob.data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3); v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    m = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("normal", m); m = m.reshape(-1, 3); p = v[t]; ar = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1); rng = np.random.default_rng(semilla); k = rng.choice(len(t), n, p=ar / ar.sum()); r, s = np.sqrt(rng.random(n)), rng.random(n); w = np.stack([1 - r, r * (1 - s), r * s], 1)
    P = (p[k] * w[..., None]).sum(1); N = normal((m[t[k]] * w[..., None]).sum(1)); a = normal(np.cross(N, rng.normal(size=(n, 3)))); b = np.cross(N, a); L = largo * rng.uniform(.6, 1.15, n)[:, None]; fa = rng.uniform(0, 6.28, n); x = []
    for q in range(PTS):
        h = q / (PTS - 1); g = fa + h * 5.; x.append(P + N * L * (h * .85) + (a * np.cos(g)[:, None] + b * np.sin(g)[:, None]) * L * .20 * h ** .5)
    return dict(x=np.stack(x, 1).astype(np.float32), w=None, col=np.tile(np.asarray(color, np.float32), (n, 1)) * rng.uniform(.9, 1.05, n)[:, None].astype(np.float32), es=np.zeros((n, PTS), np.float32), rad=np.full(n, .9, np.float32))


def ponlas(pl, nombres, mats, material, nombre="plumas"):
    x = pl["x"]; m = len(x); y = deforma(x.reshape(-1, 3), np.repeat(pl["w"], PTS, 0), nombres, mats).astype(np.float32) if mats else x.reshape(-1, 3)
    hc = bpy.data.hair_curves.new(nombre); hc.add_curves([PTS] * m); hc.position_data.foreach_set("vector", y.ravel())
    perfil = np.array([1., .98, .90, .72, .44, .06], np.float32) * .00070; a = hc.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", (pl["rad"][:, None] * perfil).ravel())
    c = np.concatenate([pl["col"], np.ones((m, 1), np.float32)], 1); a = hc.attributes.new("tinte", "FLOAT_COLOR", "CURVE"); a.data.foreach_set("color", c.ravel())
    a = hc.attributes.new("estrella", "FLOAT", "POINT"); a.data.foreach_set("value", pl["es"].ravel())
    ob = bpy.data.objects.new(nombre, hc); bpy.context.scene.collection.objects.link(ob); hc.materials.append(material); return ob
