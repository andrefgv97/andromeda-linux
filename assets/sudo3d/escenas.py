"""Sudo en escena: el fantasma de la sábana (cara Phantom del Cubo), el trineo de Nochebuena
y el fondo de pantalla en el que mira su galaxia.

    python escenas.py -- <sudo.blend> <carpeta> fantasma,trineo,fondo [muestras]
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import materiales as M  # noqa: E402
from forma import OJO, caja, curva, estrella  # noqa: E402
from retratos import DUENO, Sudo, camara, toma  # noqa: E402
from taller import *  # noqa: E402,F403


def orto(e, desde, hacia, alto):
    c = camara(e, desde, hacia); c.data.type = "ORTHO"; c.data.ortho_scale = alto; return c


def tela(nombre, color, aspero=.8):
    m = M.liso(nombre, color, aspero=aspero, esponja=.35, sub=.12); return M.bulto(m, 1500, .18, "escamas", .0003)


PERFIL = [(.030, .915), (.075, .909), (.128, .890), (.180, .850), (.217, .790), (.239, .710), (.249, .620), (.259, .530), (.272, .430), (.290, .310), (.311, .200), (.334, .100)]


def sabana(nu=420, nv=150):
    """La sábana: una campana con sus pliegues, dos bultos donde levanta las aletas y la orilla ondulada."""
    from campos import nube
    t = np.linspace(0, 1, nv); pr = curva(np.array([(r, 0, z) for r, z in PERFIL]), t); th = np.arange(nu) / nu * 2 * np.pi; f = []
    az = nube(np.stack([np.cos(th) * 2, np.sin(th) * 2, 0 * th], 1), 1.4, 5, 3) - .5
    for i in range(nv):
        r, z = pr[i, 0], pr[i, 2]; k = suave01(.46, 1, t[i]); on = (.5 + .5 * np.cos(13 * th + 5 * az + 1.1 * np.sin(t[i] * 3))) ** 1.25
        la = np.exp(-(((th - np.pi / 2 + np.pi) % (2 * np.pi) - np.pi) / .40) ** 2) + np.exp(-(((th + np.pi / 2 + np.pi) % (2 * np.pi) - np.pi) / .40) ** 2); al = la * np.exp(-((z - .365) / (.060 if z > .365 else .105)) ** 2)
        R = r + k * (.040 * on - .014) + .118 * al; Z = z + k ** 3 * .016 * np.cos(13 * th + 5 * az) + al * .030; f.append(np.stack([np.sin(th) * R, -np.cos(th) * R * .97 + .004, Z], 1))
    v, c = rejilla(f, cerrada_v=True); return v, c


def fantasma(s, ruta, mu):
    """Sudo debajo de su sábana, con dos hoyos cosidos para los ojos y el copete de fuera."""
    def abre(p):
        for l in "LR":
            p["s"]["aleta." + l] = [.18, .18, .18]; p["q"].pop("aleta." + l, None)
        p["q"]["cabeza"] = p["q"]["cuerpo"] = [0, 0, 0, 1]
    m = s.pose("reposo", 0, cambia=abre); e = s.e
    for o in e.objects:
        if o.name.startswith(("puno", "pantalla", "cristal_puno", "luces_puno", "correa", "placas", "luces_collar", "medalla")):
            o.hide_render = True
    v, c = sabana(); sa = malla("sabana", v, c); mw = np.array(m["cabeza"]); d = np.full(len(v), 9.); cen = []
    for g in (1, -1):
        q = (mw @ np.r_[np.array([.1005, -.1, .686]) * [g, 1, 1], 1])[:3]; cen.append(q); w = v - q; d = np.where(w[:, 1] < 0, np.minimum(d, np.hypot(w[:, 0] / .0600, w[:, 2] / .0715)), d)
    sa.data.attributes.new("hoyo", "FLOAT", "POINT").data.foreach_set("value", d.astype(np.float32)); so = sa.modifiers.new("grosor", "SOLIDIFY"); so.thickness = .006; so.offset = 1
    mt = tela("sabana", "#bdb5e4"); nt = mt.node_tree; p = nt.nodes["Principled BSDF"]; h = nt.nodes.new("ShaderNodeAttribute"); h.attribute_name = "hoyo"; q = nt.nodes.new("ShaderNodeMath"); q.operation = "GREATER_THAN"; q.inputs[1].default_value = 1.; nt.links.new(h.outputs["Fac"], q.inputs[0]); nt.links.new(q.outputs[0], p.inputs["Alpha"]); sa.data.materials.append(mt)
    # Los ojales, el parche y sus puntadas, pegados a la tela.
    arb = arbol_de(v, c); hilo = M.liso("hilo", "#8a78dc", aspero=.7, esponja=.5); pun = []
    def pega(x, z, sube=.0):
        h_ = arb.ray_cast(Vector((x, -.8, z)), Vector((0, 1, 0)), 1.); return np.array(h_[0]) + np.array([0, -1, 0]) * (.0062 + sube)
    for q in cen:
        t = np.arange(72) / 72 * 2 * np.pi; cam = np.array([pega(q[0] + np.cos(k) * .0610, q[2] + np.sin(k) * .0725) for k in t]); vv, cc = tubo(cam, np.tile([0, -1., 0], (72, 1)), .0105, .0070, .8, True, 10); o = malla("ojal", vv, cc); o.data.materials.append(hilo)
    px, pz, an = .128, .275, np.radians(-9); esq = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; g = []
    for i in range(12):
        fila = []
        for j in range(12):
            a, b = (i / 11 * 2 - 1) * .040, (j / 11 * 2 - 1) * .038; fila.append(pega(px + a * np.cos(an) - b * np.sin(an), pz + a * np.sin(an) + b * np.cos(an), .0016))
        g.append(fila)
    vv, cc = rejilla(g); o = malla("parche", vv, cc); o.modifiers.new("g", "SOLIDIFY").thickness = .0035; o.data.materials.append(tela("parche", "#9d86f0")); hi = M.liso("puntada", "#4b3a9c", aspero=.6)
    for k in range(4):
        (a0, b0), (a1, b1) = esq[k], esq[(k + 1) % 4]
        for i in range(5):
            u0, u1 = (i + .22) / 5, (i + .78) / 5; P = []
            for u in (u0, (u0 + u1) / 2, u1):
                a, b = (a0 + (a1 - a0) * u) * .0345, (b0 + (b1 - b0) * u) * .0325; P.append(pega(px + a * np.cos(an) - b * np.sin(an), pz + a * np.sin(an) + b * np.cos(an), .0052))
            vv, cc = tubo(np.array(P), np.tile([0, -1., 0], (3, 1)), .0032, .0026, .9, False, 8); o = malla("puntada", vv, cc); o.data.materials.append(hi)
    orto(e, (0, -4, .523), (0, 0, .523), 1.034); toma(e, ruta, round(900 * 264 / 306), 900, mu)


def arbol_de(v, c):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons([tuple(map(float, x)) for x in v], [tuple(map(int, x)) for x in c])


def trineo(s, ruta, mu):
    """De perfil, listo para volar: corredores dorados, cuerpo rojo y el costal de regalos."""
    def sienta(p):
        for l, g in (("L", 1), ("R", -1)):
            p["q"]["pierna." + l] = [np.sin(np.radians(-34)), 0, 0, np.cos(np.radians(-34))]; p["q"]["aleta." + l] = [*(np.array([0, 0, -g * .5])), .87]
    s.pose("reposo", .5, traje="navidad", cambia=sienta, cara={"sonrie": [.4, .4], "abre": .55}); r = M.liso("rojo", "#a3101f", aspero=.28, barniz=.8); o = M.liso("dorado", "#f0b84a", 1., .24); w = M.liso("costal", "#6b4526", aspero=.9, esponja=.4); M.bulto(w, 220, .5, "escamas", .002)
    f = []
    for u in np.linspace(0, 1, 40):  # el cuerpo: una cáscara que sube al frente
        y = .52 - 1.04 * u; alto = .20 + .20 * np.exp(-((u - .02) / .16) ** 2) + .16 * suave01(.70, 1, u); an = .30 * (1 - .75 * suave01(.72, 1, u)) * (.80 + .20 * suave01(0, .12, u)); z0 = .015 + .16 * suave01(.72, 1., u) ** 1.4 + .05 * (1 - suave01(0, .12, u)); h = np.linspace(-1, 1, 25); f.append([(np.sin(k * np.pi / 2) * an, y, z0 + (1 - np.cos(k * np.pi / 2)) * alto) for k in h])
    v, c = rejilla(f); b = malla("trineo", v, c); b.modifiers.new("g", "SOLIDIFY").thickness = .022; b.data.materials.append(r)
    for g in (1, -1):
        t = np.linspace(0, 1, 60); y = .56 - 1.22 * t; z = -.105 + .30 * suave01(.76, 1, t) ** 1.5; q = np.stack([np.full(60, .235 * g), y, z], 1); q[-9:, 1] += np.linspace(0, .11, 9) ** 1.2; v, c = tubo(q, np.tile([g, 0, 0], (60, 1)), .024, .024, .9, False, 10); k = malla(f"corredor{g}", v, c); k.data.materials.append(o)
        for y in (.30, -.18):
            v, c = tubo(np.array([(.235 * g, y, -.10), (.215 * g, y, .07)]), np.tile([g, 0, 0], (2, 1)), .020, .020, .9, False, 10); k = malla(f"poste{g}{y}", v, c); k.data.materials.append(o)
        v, c = tubo(np.array([(p[0 if g > 0 else -1][0], p[0][1], p[0][2]) for p in f]), np.tile([g, 0, .3], (40, 1)), .020, .020, .9, False, 10); k = malla(f"filo{g}", v, c); k.data.materials.append(o)
    from campos import nube
    fo = lambda p: funde(np.linalg.norm((p - [0, .40, .36]) / [1.05, .82, 1.1], axis=-1) - .225, np.linalg.norm((p - [0, .36, .64]) / [1, 1, .7], axis=-1) - .075, .10) + (nube(p.reshape(-1, 3), 9, 4, 3).reshape(p.shape[:-1]) - .5) * .045; v, c = volumen(fo, (-.32, .10, .05), (.32, .70, .78), .012); k = malla("costal", v, c); k.data.materials.append(w)
    for i, (x, y, z, h, q) in enumerate(((.10, .34, .70, "#2fae74", 20), (-.09, .42, .72, "#3f7fe0", -14), (.01, .28, .74, "#e0b03a", 35))):
        a = np.radians(q); X = (np.cos(a), np.sin(a), 0); Y = (-np.sin(a), np.cos(a), .2); v, c = caja((x, y, z), X, normal(Y), normal(np.cross(X, Y)), .13, .13, .12, .22); k = malla(f"regalo{i}", v, c); k.data.materials.append(M.liso(f"papel{i}", h, aspero=.35, barniz=.4))
    s.e.collection.objects.link(bpy.data.objects.new("nada", None)); orto(s.e, (-2.9, -2.7, 1.45), (0, .02, .50), 1.66); toma(s.e, ruta, 760, 640, mu)


def andromeda(W, H, cx=.645, cy=.355):
    """El cielo del fondo de pantalla: la galaxia de Andrómeda pintada con números (luz lineal)."""
    import cv2
    from campos import nube
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); u, k = (x - W * cx) / H, (y - H * cy) / H; a = np.radians(-24); p, q_ = u * np.cos(a) + k * np.sin(a), (-u * np.sin(a) + k * np.cos(a)) / .31; R = np.hypot(p, q_); th = np.arctan2(q_, p); esc = H / 1200
    N = lambda e, z, s_, c, m=1.: nube(np.stack([(p * 9 * m).ravel(), (q_ * 9 * m).ravel(), 0 * p.ravel() + z], 1), e, s_, c).reshape(H, W); C = lambda e, z, s_, c: nube(np.stack([(x / H * 2.1).ravel(), (y / H * 2.1).ravel(), 0 * p.ravel() + z], 1), e, s_, c).reshape(H, W); gr, gf = N(1.6, 0, 3, 6), N(5.5, 5, 9, 4)
    br = .5 + .5 * np.cos(2 * th - 7.2 * np.log(R + .035) + 1.6 * (gr - .5)); dis = np.exp(-(R / .30) ** 1.35) * (.16 + .95 * br ** 1.8) * (.35 + 1.15 * gr) * (.6 + .8 * gf); polvo = np.exp(-(((R - .19) / .045) ** 2)) * br ** 2 * suave01(.42, .7, gf); nu = np.exp(-(np.hypot(p, q_ * .55) / .030) ** 1.1)
    f = srgb("#04030f") + srgb("#1b0f4a") * (.55 * suave01(.38, .75, C(1.3, 2, 21, 5)))[..., None] + srgb("#0b3a63") * (.40 * suave01(.50, .80, C(1.7, 8, 31, 4)))[..., None]; c1 = suave01(.02, .26, R)[..., None]
    f = f + (srgb("#d9b6ff") * (1 - c1) + srgb("#4f8dff") * c1) * (dis * 1.55 * (1 - .55 * polvo))[..., None] + srgb("#ff7ac8") * (np.exp(-((R - .23) / .06) ** 2) * br ** 5 * suave01(.55, .8, gf) * .55)[..., None] + srgb("#fff0dc") * (nu * 2.6)[..., None] + srgb("#8f6bff") * (np.exp(-(R / .42) ** 1.2) * .10)[..., None]; rng = np.random.default_rng(12); f = f.astype(np.float32); pt = np.zeros_like(f)
    for _ in range(3000):
        X, Y, g = rng.uniform(3, W - 3), rng.uniform(3, H - 3), rng.random() ** 11; t = np.array([1., .92, .84]) if rng.random() < .25 else np.array([.80, .90, 1.]); cv2.circle(pt, (int(X * 16), int(Y * 16)), int((.30 + 1.25 * g) * esc * 16), tuple(float(k) for k in t * (rng.uniform(.05, .42) + 1.6 * g)), -1, cv2.LINE_AA, 4)
    f = f + pt
    for _ in range(15):
        X, Y, L = rng.integers(40, W - 40), rng.integers(40, int(H * .62)), int(rng.uniform(7, 17) * esc); b_, a_ = np.mgrid[-L:L + 1, -L:L + 1] / L; k_ = np.clip(1 - (np.sqrt(abs(a_)) + np.sqrt(abs(b_))), 0, 1) + .8 * np.exp(-(a_ ** 2 + b_ ** 2) * 30); f[Y - L:Y + L + 1, X - L:X + L + 1] += (k_ * 1.1)[..., None] * np.array([.86, .93, 1.])
    return (f + cv2.GaussianBlur(f, (0, 0), 14 * esc) * .22 + cv2.GaussianBlur(f, (0, 0), 60 * esc) * .16).astype(np.float32)


def fondo(s, ruta, mu, ancho=int(os.environ.get("ANCHO", 1920)), alto=int(os.environ.get("ANCHO", 1920)) * 5 // 8):
    """De espaldas, con la capa al viento, parado en la orilla de un disco enorme, mirando Andrómeda."""
    from trajes import capa as hace_capa
    def mira(p):
        p["q"]["raiz"] = [0, 0, np.sin(np.radians(-20)), np.cos(np.radians(-20))]; g = np.radians(-64 / 2); h = np.radians(-10 / 2); a, b = np.array([0, 0, np.sin(g), np.cos(g)]), np.array([np.sin(h), 0, 0, np.cos(h)]); x1, y1, z1, w1 = a; x2, y2, z2, w2 = b; p["q"]["cabeza"] = [w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2]
    s.pose("reposo", .9, traje="super", sin=("escudo", "signo", "filo"), cambia=mira, cara={"abre": .25, "sonrie": [.3, .3]}); e = s.e; v, c, uv = hace_capa(.42); pon_coord(bpy.data.objects["super_capa"], v)
    c = camara(e, (1.10, 5.0, 1.12), (-1.06, 0, .845), 55); bpy.context.view_layer.update(); mw = np.array(c.matrix_world)
    # El cielo, en una pantalla lejana: así se refleja de verdad en el disco.
    cielo = andromeda(ancho, alto); D = 60.; w = D * 36 / 55; h = w * alto / ancho; q = [(mw @ np.array([x * w / 2 * 1.004, y * h / 2 * 1.004, -D, 1]))[:3] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; pl = malla("cielo", q, [(0, 1, 2, 3)], uv=[(0, 0), (1, 0), (1, 1), (0, 1)]); im = bpy.data.images.new("cielo", ancho, alto, alpha=False, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"; px = np.ones((alto, ancho, 4), np.float32); px[..., :3] = cielo[::-1]; im.pixels.foreach_set(px.ravel())
    m = bpy.data.materials.new("cielo"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.remove(n["Principled BSDF"]); t = n.new("ShaderNodeTexImage"); t.image = im; em = n.new("ShaderNodeEmission"); em.inputs[1].default_value = 1.35; l.new(t.outputs[0], em.inputs[0]); l.new(em.outputs[0], n["Material Output"].inputs[0]); pl.data.materials.append(m)
    # El disco: surcos y una orilla que se pierde en la noche.
    r = np.r_[np.linspace(.001, 9.5, 60), 9.6, 9.64]; z = np.zeros(len(r)); z[-1] = -.10; v, c_ = torno(np.stack([r, z], 1), 260, (0, 0, 0), (0, 0, 1), (0, 1, 0)); d = malla("discote", v, c_); d.location = (-2.6, -6.6, -.006); m = M.liso("vinilo_grande", "#030208", aspero=.16, barniz=.25); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; nd = nt.nodes.new
    co = nd("ShaderNodeTexCoord"); le = nd("ShaderNodeVectorMath"); le.operation = "LENGTH"; nt.links.new(co.outputs["Object"], le.inputs[0]); w_ = nd("ShaderNodeMath"); w_.operation = "MULTIPLY"; w_.inputs[1].default_value = 62; nt.links.new(le.outputs["Value"], w_.inputs[0]); q = nd("ShaderNodeMath"); q.operation = "SINE"; nt.links.new(w_.outputs[0], q.inputs[0]); bu = nd("ShaderNodeBump"); bu.inputs["Strength"].default_value = .30; bu.inputs["Distance"].default_value = .008; nt.links.new(q.outputs[0], bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"], b.inputs["Normal"]); d.data.materials.append(m)
    for n_, f_ in (("llave", .0), ("relleno", .0), ("cian", .34), ("violeta", .42), ("cima", .55), ("piso", .0)):
        bpy.data.objects[n_].data.energy *= f_
    l = bpy.data.lights.new("galaxia", "AREA"); l.energy = 210; l.size = 2.2; l.color = srgb("#c3b0ff"); o = bpy.data.objects.new("galaxia", l); e.collection.objects.link(o); o.location = (-2.6, -3.0, 2.7); o.rotation_euler = (Vector((0, 0, .55)) - o.location).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = o.visible_glossy = False; e.world.node_tree.nodes["Background"].inputs[1].default_value = .07
    toma(e, ruta, ancho, alto, mu)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; mu = int(a[3]) if len(a) > 3 else 96; os.makedirs(a[1], exist_ok=True)
    for k in a[2].split(","):
        {"fantasma": fantasma, "trineo": trineo, "fondo": fondo}[k](Sudo(a[0], 260000), f"{a[1]}/{k}.png", mu); print(k, "listo", flush=True)
