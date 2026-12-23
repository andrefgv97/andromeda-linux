"""Los trajes de Sudo: piloto (casco de cristal, mochila cohete y llave de root), superusuario
(capa de cielo nocturno y escudo «#»), DJ (audífonos y disco galaxia) y el gorro de Navidad.

    python trajes.py -- <forma.blend> <salida.blend>

Cada pieza guarda de qué traje es (`traje`) y qué hueso la lleva (`hueso`)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from forma import MEDALLA, MED_EJE, arbol, caja, curva, estrella  # noqa: E402
from taller import *  # noqa: E402,F403

CASCO = np.array([0, -.018, .712]); CASCO_R = np.array([.302, .312, .292])


def pieza(traje, hueso, nombre, vc, **kw):
    ob = malla(f"{traje}_{nombre}", vc[0], vc[1], **kw); ob["traje"] = traje; ob["hueso"] = hueso; return ob


def signo(centro, x, y, z, alto, grueso, ancho=.17):
    """El «#» de root, en relieve: dos barras inclinadas y dos derechas, con los cantos redondos."""
    c = np.array(centro, float); x, y, z = (np.array(v, float) for v in (x, y, z)); p = []; a = alto; inc = normal(y + x * .16)
    for k in (-1, 1):
        p.append(caja(c + x * k * a * .175, normal(np.cross(inc, z)), inc, z, a * ancho, a, grueso, .3))
        p.append(caja(c + y * k * a * .175, x, y, z, a * .92, a * ancho, grueso * .92, .3))
    return une(p)


def sobre_piel(bvh, desde, dir_, sube):
    h = bvh.ray_cast(Vector(desde), Vector(dir_), .6); return np.array(h[0]) + np.array(h[1]) * sube, np.array(h[1])


def piloto(bvh):
    T = "piloto"
    # La burbuja, abierta por abajo donde la recibe el aro.
    z0 = -.605; f = []
    for a in np.linspace(0, np.arccos(z0), 40):
        t = np.arange(72) / 72 * 2 * np.pi; f.append(CASCO + np.stack([np.sin(a) * np.cos(t), np.sin(a) * np.sin(t), np.full(72, np.cos(a))], 1) * CASCO_R)
    pieza(T, "pecho", "burbuja", rejilla(f, cerrada_v=True))
    # Los reflejos del cristal: una ventana curva arriba a la izquierda y una lágrima abajo a la derecha.
    pp, al = [], []
    for (a0, a1), (b0, b1), fz in (((22, 56), (196, 252), .92), ((61, 66), (200, 238), .55), ((96, 121), (-52, -34), .40)):
        for (i0, i1) in ((a0, a1),):
            m, n = 14, 26; g = []
            for i in range(m):
                k = i / (m - 1); q = []
                for j in range(n):
                    w = j / (n - 1); a = np.radians(a0 + (a1 - a0) * k); b = np.radians(b0 + (b1 - b0) * w); d = np.array([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)]); q.append(CASCO + d * CASCO_R * 1.002)
                    o = suave01(0, .16, min(k, 1 - k) * (1 if a1 - a0 > 8 else 3)) * suave01(0, .13, min(w, 1 - w)); al.append((1, 1, 1, fz * o * (1 - .45 * k)))
                g.append(q)
            pp.append(rejilla(g))
    pieza(T, "pecho", "reflejos", une(pp), col=np.array(al))
    zc = CASCO[2] + z0 * CASCO_R[2]; r = np.sin(np.arccos(z0)) * CASCO_R[:2]; n = 96; t = np.arange(n) / n * 2 * np.pi; af = np.stack([np.sin(t), -np.cos(t), 0 * t], 1); cam = np.array([0, CASCO[1], zc]) + af * [r[0], r[1], 0]
    pieza(T, "pecho", "aro", une([tubo(cam + [0, 0, -.006], af, .042, .030, redondeo=.5, lados=20), tubo(cam + [0, 0, .019] + af * .003, af, .012, .024, redondeo=.7, lados=10)]))
    pieza(T, "pecho", "aro_luz", tubo(cam + [0, 0, -.006] + af * .0142, af, .0085, .0040, redondeo=.6, lados=8))
    g = np.radians([24, 58, 92, 126, 160, -24, -58, -92, -126, -160]); pieza(T, "pecho", "remaches", une([torno([(.0001, .0055), (.004, .005), (.0066, .003), (.0072, -.002)], 14, np.array([0, CASCO[1], zc + .0185]) + np.array([np.sin(a), -np.cos(a), 0]) * [r[0] + .014, r[1] + .014, 0], (np.sin(a), -np.cos(a), .2)) for a in g]))
    # Antena con su lucecita, del lado izquierdo.
    b = np.array([.252, .055, zc + .012]); v = curva([b, b + [.020, .012, .075], b + [.030, .020, .150], b + [.030, .024, .205]], np.linspace(0, 1, 14)); pieza(T, "pecho", "antena", une([tubo(v, np.tile([1., 0, 0], (14, 1)), .0065, .0065, 1, False, 8), torno([(.0001, .02), (.010, .018), (.013, .006), (.0145, -.012), (.012, -.016)], 20, b, (.24, .13, 1), (0, 1, 0))]))
    f = lambda p: np.linalg.norm(p - v[-1], axis=-1) - .0135; pieza(T, "pecho", "antena_luz", volumen(f, v[-1] - .02, v[-1] + .02, .003))
    # La mochila cohete: dos tanques con cúpula, aletas y toberas.
    tan, luz, tob, fra = [], [], [], []
    for s in (1, -1):
        c = np.array([.218 * s, .206, .352]); e = (0, 0, 1)
        tan.append(torno([(.0001, .185), (.018, .1825), (.036, .174), (.051, .158), (.060, .136), (.0635, .110), (.0635, -.098), (.060, -.112), (.050, -.120), (.0001, -.120)], 48, c, e, (0, -1, 0)))
        fra += [torno([(.0640, .072), (.0662, .070), (.0662, .050), (.0640, .048)], 48, c, e, (0, -1, 0)), torno([(.0640, -.058), (.0662, -.060), (.0662, -.084), (.0640, -.086)], 48, c, e, (0, -1, 0))]
        tob.append(torno([(.026, -.118), (.029, -.126), (.036, -.142), (.047, -.168), (.0500, -.176), (.0470, -.1775), (.040, -.164), (.028, -.140), (.0001, -.134)], 40, c, e, (0, -1, 0)))
        luz.append(torno([(.0500, -.1745), (.0465, -.1730), (.038, -.158), (.027, -.139), (.0001, -.1335)], 32, c, e, (0, -1, 0))); luz.append(torno([(.0645, .0365), (.0657, .0350), (.0657, .0290), (.0645, .0275)], 48, c, e, (0, -1, 0)))
        q = []  # la aleta de cohete, hacia afuera y atrás
        d = normal([s * .93, .36, 0]); lat = np.cross(d, [0, 0, 1.])
        for k, w in ((-.5, 1), (.5, 1)):
            q.append([c + d * a + np.array([0, 0, b]) + lat * .007 * k * (1.9 - a / .07) for a, b in ((.058, -.020), (.085, -.050), (.112, -.098), (.118, -.150), (.106, -.150), (.086, -.120), (.058, -.108))])
        fra.append(rejilla(q, cerrada_v=True, tapas=(True, True)))
    tan.append(caja((0, .262, .355), (1, 0, 0), (0, 0, 1), (0, 1, 0), .330, .150, .045, .35)); luz.append(estrella((0, .287, .360), (0, 1, 0), .038, .006, ri=.2))
    pieza(T, "torso", "tanques", une(tan)); pieza(T, "torso", "franjas", une(fra)); pieza(T, "torso", "toberas", une(tob)); pieza(T, "torso", "luces", une(luz))
    # El arnés: baja del aro por el pecho y da la vuelta hacia la mochila.
    ci, pl = [], []
    for s in (1, -1):
        pts, ns = [], []
        for u in np.linspace(0, 1, 30):
            a = np.radians(np.interp(u, [0, .45, 1], [38, 62, 128])); z = np.interp(u, [0, .45, 1], [.462, .360, .300]); p, m = sobre_piel(bvh, (0, .0, z), (np.sin(a) * s, -np.cos(a), 0), .0168); pts.append(p); ns.append(m)
        ci.append(tubo(np.array(pts), np.array(ns), .026, .0075, .5, False, 14)); i = 11; x = normal(pts[i + 1] - pts[i - 1]); pl.append(caja(pts[i] + ns[i] * .004, np.cross(x, ns[i]), x, ns[i], .038, .030, .010, .3))
    pieza(T, "torso", "arnes", une(ci)); pieza(T, "torso", "hebillas", une(pl))
    # La llave de root, colgada del arnés.
    c = pts_ll = None; p, m = sobre_piel(bvh, (0, 0, .392), (np.sin(np.radians(56)), -np.cos(np.radians(56)), 0), .030); z = normal(m * [1, 1, .15]); y = normal(np.array([0, 0, 1.]) - z * z[2]); x = np.cross(y, z); c = p - y * .040
    llave = [torno([(.0215, .0035), (.0245, .0058), (.0290, .0062), (.0325, .0045), (.0335, 0), (.0325, -.0045), (.0290, -.0062), (.0245, -.0058), (.0215, -.0035)], 48, c, z, y), torno([(.0001, .0022), (.0235, .0022)], 40, c, z, y), torno([(.0235, -.0022), (.0001, -.0022)], 40, c, z, y),
             tubo(np.array([c - y * (.032 + .092 * k) for k in np.linspace(0, 1, 6)]), np.tile(z, (6, 1)), .0135, .0095, .7, False, 14), caja(c - y * .040, x, y, z, .025, .010, .015, .5), caja(c - y * .096 - x * .0135, x, y, z, .024, .0105, .0082, .35), caja(c - y * .116 - x * .0155, x, y, z, .029, .0115, .0082, .35)]
    q = np.linspace(0, 2 * np.pi, 24, endpoint=False); ani = c + y * .042 + np.cos(q)[:, None] * y * .012 + np.sin(q)[:, None] * normal(x + z * .8) * .012; llave.append(tubo(ani, normal(ani - (c + y * .042)), .0036, .0036, 1, True, 8))
    pieza(T, "torso", "llave", une(llave)); pieza(T, "torso", "llave_signo", signo(c + z * .0032, x, y, z, .029, .0044, .19))


def capa(viento=0., nu=57, nv=34):
    """La capa: nace en la correa, cae por la espalda y se abre en pliegues. uv: u a lo ancho, v de arriba a abajo."""
    p, uv = [], []
    for j in range(nv):
        v = j / (nv - 1); f = []
        for i in range(nu):
            u = i / (nu - 1) * 2 - 1; a = u * np.radians(110 - 34 * v ** .7)
            r = .186 + .030 * suave01(0, .10, v) + .245 * v ** 1.25 + .030 * np.sin(v * np.pi)
            pl = ((np.cos(u * 21 + .5 * np.sin(v * 3)) * .5 + .5) * .040 * (1 - .30 * abs(u)) - .050 * suave01(.72, 1, abs(u))) * suave01(.06, .75, v)
            on = viento * v ** 1.6 * (.05 + .035 * np.sin(u * 4 + v * 5))
            z = .578 - .035 * abs(u) ** 2.2 - .492 * v ** .97 + .016 * np.cos(u * 21) * v ** 3 + viento * .10 * v ** 2
            f.append((np.sin(a) * (r + pl) * (1 + .05 * v), np.cos(a) * (r * (.94 + .10 * v) + pl) + .012 + on, z)); uv.append((i / (nu - 1), 1 - v))
        p.append(f)
    return (*rejilla(p), np.array(uv))


def super_(bvh):
    T = "super"; v, c, uv = capa(); ob = pieza(T, "pecho", "capa", (v, c), uv=uv)
    # El cuello alto que enmarca la cabeza, y los dos broches que la sostienen.
    # Abajo abraza la correa por fuera (la mide), para que no se asome entre el cuello y la capa; las
    # puntas de adelante se cierran hacia los broches, que quedan encima.
    p, uv = [], []; n = 49; co = coord(bpy.data.objects["correa"]); g_ = np.degrees(np.arctan2(co[:, 0], co[:, 1])); r_ = np.hypot(co[:, 0], co[:, 1]); en = np.arange(-120, 121, 10); r0, z0 = np.array([(r_[k].max() + .0045, co[k, 2].min() - .005) for k in (abs(g_ - e) < 9 for e in en)]).T
    for j in range(11):
        k = j / 10; f = []
        for i in range(n):
            u = i / (n - 1) * 2 - 1; g = u * 112; a = np.radians(g); r1, z1 = np.interp(g, en, r0), np.interp(g, en, z0); ab = 1 - .80 * suave01(.74, 1, abs(u)); r = r1 + ((.265 - r1) * k ** 1.1 + .012 * np.sin(k * np.pi)) * ab; alto_ = .572 - .040 * abs(u) ** 2.2 + (.072 + .028 * np.cos(u * np.pi / 2)) * (1 - .45 * abs(u) ** 5); f.append((np.sin(a) * r, np.cos(a) * r * (1 - .03 * k) + .006 * k, z1 + (alto_ - z1) * k)); uv.append((i / (n - 1), .98 - k * .10))
        p.append(f)
    pieza(T, "pecho", "cuello", rejilla(p), uv=np.array(uv))
    br = []
    for s in (1, -1):
        a = np.radians(69 * s); c = np.array([np.sin(a) * .2150, -np.cos(a) * .2150, .533]); e = normal([np.sin(a), -np.cos(a), .02]); br += [torno([(.0001, .011), (.010, .0105), (.017, .0085), (.0205, .004), (.0205, -.013)], 32, c, e)]
    pieza(T, "pecho", "broches", une(br))
    # El escudo, sobre el pecho, curvo como la panza.
    centro, m = sobre_piel(bvh, (0, 0, .318), (0, -1, 0), .013); alto, an = .172, .150
    def borde(k):
        h = np.concatenate([np.linspace(-1, 1, 15)[:-1], [1] * 0]); q = []
        for x in np.linspace(-1, 1, 13): q.append((x * .5 * an, .5 * alto - .012 * (1 - x * x) * -1 - .010))
        for y in np.linspace(0, 1, 15)[1:]: q.append((.5 * an * (1 - y ** 2.3) * (1 + .05 * np.sin(y * np.pi)), .5 * alto - .010 - y * (alto - .010)))
        for y in np.linspace(1, 0, 15)[1:-1]: q.append((-.5 * an * (1 - y ** 2.3) * (1 + .05 * np.sin(y * np.pi)), .5 * alto - .010 - y * (alto - .010)))
        return np.array(q) * k
    def lleva(q, h):
        r = []
        for x, y in q:
            b, w = sobre_piel(bvh, (x * .92, 0, centro[2] + y), (x * .5, -1, 0), 0); r.append(b * [1, 1, 1] + np.array([0, -1, .0]) * (.013 + h) + [0, 0, 0])
        return np.array(r)
    fil = [lleva(borde(k), h) for k, h in ((1.0, -.008), (1.0, .003), (.975, .0085), (.915, .0085), (.895, .0045))]; pieza(T, "torso", "escudo_filo", rejilla(fil, cerrada_v=True, tapas=(True, False)))
    f2 = [lleva(borde(k), h) for k, h in ((.90, .0045), (.80, .0075), (.60, .0105), (.35, .012), (.02, .0125))]; vv, cc = rejilla(f2, cerrada_v=True, tapas=(False, True)); pieza(T, "torso", "escudo", (vv, cc), uv=np.stack([vv[:, 0] / an + .5, (vv[:, 2] - centro[2]) / alto + .5], 1))
    c = lleva([(0, .010)], .0125)[0]; z = normal([0, -1, -.10]); y = normal(np.array([0, 0, 1.]) - z * z[2]); pieza(T, "torso", "signo", signo(c, (1, 0, 0), y, z, .076, .011, .165))


def disco(centro, eje, r, arriba=(0, 0, 1)):
    e = normal(eje); v, c = torno([(.0001, .0035), (r * .30, .0035), (r * .32, .0030), (r * .985, .0030), (r, .0012), (r, -.0012), (r * .985, -.0030), (r * .32, -.0030), (r * .30, -.0035), (.0001, -.0035)], 96, centro, e, arriba)
    a = normal(np.array(arriba, float) - e * (np.array(arriba, float) @ e)); s = np.cross(a, e); w = v - np.array(centro); return v, c, np.stack([w @ s / r / 2 + .5, w @ a / r / 2 + .5], 1)


def dj():
    T = "dj"; con, coj, luz, cara = [], [], [], []
    for s in (1, -1):
        c = np.array([.213 * s, .012, .690]); e = normal([s, .02, .05]); up = (0, 0, 1)
        coj.append(torno([(.030, -.030), (.046, -.0345), (.062, -.030), (.073, -.018), (.075, -.004), (.069, .004), (.050, .006)], 48, c, e, up))
        con.append(torno([(.0001, .034), (.034, .034), (.0405, .032), (.043, .0275), (.0445, .0275), (.050, .0290), (.058, .026), (.064, .016), (.066, .004), (.064, -.002), (.040, -.004)], 56, c, e, up))
        luz.append(torno([(.0425, .0270), (.0435, .0300), (.0458, .0300), (.0470, .0268)], 56, c, e, up)); v, k = estrella(c + e * .0335, e, .030, .0050, ri=.21, arriba=up); cara.append((v, k))
    n = 44; t = np.linspace(-1, 1, n); a = t * np.radians(97); r = .236; cam = np.stack([np.sin(a) * r * 1.03, .040 + .016 * np.cos(a), .700 + np.cos(a) * r], 1); af = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); an = np.interp(abs(t), [0, .7, 1], [.044, .036, .024])
    con.append(tubo(cam, af, an, .012, .5, False, 16)); acol = slice(7, n - 7); coj.append(tubo(cam[acol] - af[acol] * .0105, af[acol], an[acol] * .84, .0165, .75, False, 14)); luz.append(tubo(cam[4:-4] + af[4:-4] * .0062, af[4:-4], .0055, .0024, .6, False, 8))
    pieza(T, "cabeza", "concha", une(con)); pieza(T, "cabeza", "cojin", une(coj)); pieza(T, "cabeza", "luces", une(luz)); pieza(T, "cabeza", "estrellas", une(cara))
    # El disco galaxia: lo hace girar en la punta de la aleta (aquí, centrado en el origen y viendo al frente).
    v, c, uv = disco((0, 0, 0), (0, -1, 0), .150); pieza(T, "punta.R", "disco", (v, c), uv=uv)


def navidad():
    T = "navidad"; n = 30; base = np.array([-.012, -.020, .868]); eje = [base, base + [-.004, .010, .070], base + [.022, .030, .140], base + [.085, .050, .172], base + [.150, .058, .140], base + [.186, .062, .078]]
    t = np.linspace(0, 1, n); c = curva(eje, t); r = np.interp(t, [0, .12, .35, .6, .85, 1], [.146, .137, .102, .066, .034, .018]); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); f = []
    for i in range(n):
        x = normal(np.cross([0, 1., .15], d[i])); y = np.cross(d[i], x); q = np.arange(48) / 48 * 2 * np.pi; ar = 1 + .035 * np.sin(q * 5 + t[i] * 16) * suave01(.10, .4, t[i]) + .030 * np.sin(q * 3 - t[i] * 23) * suave01(.2, .5, t[i])
        f.append(c[i] + (np.cos(q)[:, None] * x * 1.02 + np.sin(q)[:, None] * y * 1.02) * (r[i] * ar)[:, None])
    pieza(T, "cabeza", "gorro", rejilla(f, cerrada_v=True, tapas=(False, True)))
    from campos import nube
    q = np.arange(120) / 120 * 2 * np.pi
    def ribete(p):
        w = p - base - [0, 0, -.006]; rr = np.hypot(w[..., 0] / 1.02, w[..., 1] / 1.0); d = np.hypot(rr - .147, w[..., 2] * .82 + w[..., 1] * .10) - .0275; k = nube(p.reshape(-1, 3), 62, 3, 3).reshape(p.shape[:-1]); return d + (k - .5) * .017
    pieza(T, "cabeza", "ribete", volumen(ribete, base - [.205, .205, .06], base + [.205, .205, .06], .0050)); b = c[-1] + d[-1] * .022
    pompon = lambda p: np.linalg.norm(p - b, axis=-1) - .040 + (nube(p.reshape(-1, 3), 70, 5, 3).reshape(p.shape[:-1]) - .5) * .018; pieza(T, "cabeza", "pompon", volumen(pompon, b - .062, b + .062, .0040))


def main():
    a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); bvh = arbol(bpy.data.objects["cuerpo"])
    piloto(bvh); super_(bvh); dj(); navidad()
    for o in bpy.context.scene.objects:
        if o.get("traje"):
            solo(o); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
            if not o.name.endswith(("capa", "cuello", "burbuja", "reflejos")):
                bpy.ops.mesh.normals_make_consistent(inside=False)
            bpy.ops.object.mode_set(mode="OBJECT"); print(o.name, len(o.data.vertices), len(o.data.polygons), o["hueso"])
    bpy.ops.wm.save_as_mainfile(filepath=a[1])


if __name__ == "__main__":
    main()
