"""De qué está hecho cada pedazo de Sudo (Cycles)."""
import bpy
import numpy as np

from taller import srgb


def _nodo(m):
    m.use_nodes = True; return m.node_tree, m.node_tree.nodes["Principled BSDF"]


def liso(nombre, color="#808080", metal=0., aspero=.5, brilla=None, fuerza=1., barniz=0., tinte=False, esponja=0., aniso=0., sub=0.):
    m = bpy.data.materials.new(nombre); nt, b = _nodo(m); b.inputs["Base Color"].default_value = (*srgb(color), 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = aspero
    b.inputs["Coat Weight"].default_value = barniz; b.inputs["Coat Roughness"].default_value = .06; b.inputs["Anisotropic"].default_value = aniso
    if brilla:
        b.inputs["Emission Color"].default_value = (*srgb(brilla), 1); b.inputs["Emission Strength"].default_value = fuerza
    if esponja:
        b.inputs["Sheen Weight"].default_value = esponja; b.inputs["Sheen Roughness"].default_value = .35
    if sub:
        b.inputs["Subsurface Weight"].default_value = sub; b.inputs["Subsurface Radius"].default_value = (.012, .005, .004)
    if tinte:
        a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "tinte"; nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    return m


def bulto(m, escala, fuerza, tipo="ruido", distancia=.001):
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; co = nt.nodes.new("ShaderNodeTexCoord")
    if tipo == "ruido":
        t = nt.nodes.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = escala; t.inputs["Detail"].default_value = 5; sal = t.outputs[0]
    else:
        t = nt.nodes.new("ShaderNodeTexVoronoi"); t.inputs["Scale"].default_value = escala; t.feature = "SMOOTH_F1"; sal = t.outputs["Distance"]
    nt.links.new(co.outputs["Object"], t.inputs["Vector"]); bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = fuerza; bu.inputs["Distance"].default_value = distancia
    if tipo != "ruido":
        bu.invert = True
    nt.links.new(sal, bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"], b.inputs["Normal"]); return m


def imagen(nombre, px, color=True):
    """px: alto×ancho×(3|4) en sRGB 0…1, con la fila 0 arriba."""
    h, w = px.shape[:2]; im = bpy.data.images.new(nombre, w, h, alpha=True, float_buffer=False); im.colorspace_settings.name = "sRGB" if color else "Non-Color"
    q = np.ones((h, w, 4), np.float32); q[..., :px.shape[2]] = px; im.pixels.foreach_set(q[::-1].ravel()); im.pack(); return im


def con_imagen(nombre, px, aspero=.3, barniz=0., luz=0., metal=0.):
    m = bpy.data.materials.new(nombre); nt, b = _nodo(m); t = nt.nodes.new("ShaderNodeTexImage"); t.image = imagen(nombre, px); t.interpolation = "Cubic"
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = aspero; b.inputs["Coat Weight"].default_value = barniz; b.inputs["Coat Roughness"].default_value = .02; b.inputs["Metallic"].default_value = metal
    if luz:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = luz
    return m


def pluma():
    """Pelo mate y suave: color propio, luz que se cuela por la punta y estrellas encendidas."""
    m = bpy.data.materials.new("pluma"); nt, b = _nodo(m); n, l = nt.nodes, nt.links
    a = n.new("ShaderNodeAttribute"); a.attribute_name = "tinte"; e = n.new("ShaderNodeAttribute"); e.attribute_name = "estrella"; h = n.new("ShaderNodeHairInfo")
    r = n.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (.60, .58, .70, 1); r.color_ramp.elements[1].color = (1, 1, 1, 1); r.color_ramp.elements[1].position = .75; l.new(h.outputs["Intercept"], r.inputs[0])
    x = n.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = 1; l.new(a.outputs["Color"], x.inputs[6]); l.new(r.outputs[0], x.inputs[7])
    y = n.new("ShaderNodeMix"); y.data_type = "RGBA"; l.new(e.outputs["Fac"], y.inputs[0]); l.new(x.outputs[2], y.inputs[6]); y.inputs[7].default_value = (.93, .95, 1, 1)
    l.new(y.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .50; b.inputs["Specular IOR Level"].default_value = .32; b.inputs["Sheen Weight"].default_value = .22; b.inputs["Sheen Roughness"].default_value = .4
    b.inputs["Emission Color"].default_value = (.72, .86, 1, 1); k = n.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = .85; l.new(e.outputs["Fac"], k.inputs[0]); l.new(k.outputs[0], b.inputs["Emission Strength"])
    tr = n.new("ShaderNodeBsdfTranslucent"); l.new(y.outputs[2], tr.inputs["Color"]); mx = n.new("ShaderNodeMixShader"); mx.inputs[0].default_value = .16; s = n["Material Output"]
    l.new(b.outputs[0], mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], s.inputs["Surface"]); return m


def piel():
    """La piel bajo las plumas, del mismo color que ellas."""
    m = liso("piel", tinte=True, aspero=.85); return m


def vidrio(nombre, color=(1, 1, 1), ior=1.12, aspero=0., borde=0):
    m = bpy.data.materials.new(nombre); nt = m.node_tree if m.use_nodes else (setattr(m, "use_nodes", True) or m.node_tree); n, l = nt.nodes, nt.links; s = n["Material Output"]
    for x in list(n):
        if x.type == "BSDF_PRINCIPLED":
            n.remove(x)
    t = n.new("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (*color, 1); g = n.new("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = aspero; f = n.new("ShaderNodeFresnel"); f.inputs["IOR"].default_value = ior
    if borde:  # solo la orilla, como una pompa: un filo de luz violeta y cian
        for k in (g,):
            n.remove(k)
        g = n.new("ShaderNodeEmission"); g.inputs[0].default_value = (*srgb("#a9c8ff"), 1); g.inputs[1].default_value = .62; w = n.new("ShaderNodeLayerWeight"); w.inputs[0].default_value = .5; f = n.new("ShaderNodeMath"); f.operation = "POWER"; f.inputs[1].default_value = borde; l.new(w.outputs["Facing"], f.inputs[0])
    x = n.new("ShaderNodeMixShader"); l.new(f.outputs[0], x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(g.outputs[0], x.inputs[2]); l.new(x.outputs[0], s.inputs["Surface"]); return m


# --- Dibujos --------------------------------------------------------------------------------

def _malla01(n):
    y, x = np.mgrid[0:n, 0:n]; return (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2


def _a_srgb(c):
    c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055).astype(np.float32)


def iris(n=1024, semilla=4):
    """El ojo: una pupila con la galaxia adentro, iris azul que se enciende abajo y un aro oscuro.
    El radio 1 de la imagen es el borde de la esfera vista de frente."""
    from campos import nube
    x, y = _malla01(n); r = np.hypot(x, y); t = np.arctan2(y, x); R = .585; q = r / R; P = .585
    s = lambda a, b, v: np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1))
    pt = np.stack([np.cos(t).ravel() * 6, np.sin(t).ravel() * 6, (q.ravel() * .7)], 1); fib = nube(pt + 5, 3.2, semilla, 4).reshape(n, n); fin = nube(pt + 9, 9, semilla + 7, 3).reshape(n, n)
    c = lambda h: srgb(h)[None, None]
    abajo = s(.55, -.85, y / R)[..., None]
    ir = c("#1046c8") * (1 - abajo) + c("#25c3ff") * abajo; ir = ir * (.72 + .75 * fib + .30 * (fin - .5))[..., None]
    ir = ir + c("#7ff4ff") * (np.exp(-((q - .80) / .13) ** 2) * s(.10, -.80, y / R) * (.55 + .7 * fib) * 1.05)[..., None] + c("#8a5cff") * (np.exp(-((q - .66) / .07) ** 2) * .42 * (.4 + fib))[..., None]
    ir = ir * (1 - .93 * s(.86, 1.0, q))[..., None]
    pu = c("#03040f"); u, v = x / (R * P), y / (R * P); a = np.radians(-28); g, h = u * np.cos(a) + v * np.sin(a), (-u * np.sin(a) + v * np.cos(a)) / .46; rg = np.hypot(g, h); tg = np.arctan2(h, g)
    br = .5 + .5 * np.cos(2 * tg - 5.6 * np.log(rg + .14)); ga = np.exp(-rg ** 2 * 1.6) * (.20 + .9 * br ** 1.8); nu = np.exp(-(rg / .16) ** 2)
    pu = pu + (c("#8d5bff") * .34 * ga[..., None] + c("#27c4ee") * .20 * (ga * s(.2, .9, rg))[..., None] + c("#ffd9ec") * .55 * nu[..., None])
    rng = np.random.default_rng(semilla)
    for _ in range(46):
        a, b = rng.uniform(0, 6.28), .92 * rng.random() ** .5 * R * P; k = rng.uniform(.0014, .0036); pu = pu + (np.exp(-(((x - b * np.cos(a)) ** 2 + (y - b * np.sin(a)) ** 2) / k ** 2)) * rng.uniform(.2, .8))[..., None]
    m = s(P - .025, P + .035, q)[..., None]; o = pu * (1 - m) + ir * m
    # Lo blanco del ojo, con la sombra del párpado arriba.
    bl = c("#fbfaff") * (1 - .34 * s(.15, .95, y))[..., None] * (1 - .30 * s(.80, 1.02, r))[..., None]; m = s(.985, 1.03, q)[..., None]; o = o * (1 - m) + bl * m
    o = o * (1 - .22 * s(.20, .75, y))[..., None]; return _a_srgb(o)


def reloj(n=512, barras=True):
    """La pantalla del puño: un ecualizador de luz (o la estrella), sobre vidrio negro."""
    x, y = _malla01(n); r = np.hypot(x, y); o = srgb("#050818")[None, None] * np.ones((n, n, 1)) + srgb("#0b2a5a") * np.exp(-(r / .7) ** 2)[..., None] * .5
    if barras:
        for i, h in enumerate((.34, .62, .92, .54, .78, .40, .24)):
            cx = (i - 3) * .19; d = abs(x - cx) < .062; seg = ((y + .55) % .125) > .03; k = d & seg & (y > -.55) & (y < -.55 + h * 1.12); t = np.clip((y + .55) / 1.1, 0, 1)[..., None]
            o = np.where(k[..., None], srgb("#22d3ee") * (1 - t) + srgb("#c084fc") * t, o)
        o = o + np.where((abs(r - .90) < .022)[..., None], srgb("#22d3ee") * .55, 0)
    return _a_srgb(o * (r < 1.02)[..., None])


def fondo_medalla(n=512, centro="#ffe3f0"):
    from campos import nube
    x, y = _malla01(n); r = np.hypot(x, y); a = np.radians(-30); u, v = x * np.cos(a) + y * np.sin(a), (-x * np.sin(a) + y * np.cos(a)) / .5; q = np.hypot(u, v); t = np.arctan2(v, u)
    br = .5 + .5 * np.cos(2 * t - 5.8 * np.log(q + .15)); g = np.exp(-q ** 2 * 1.9) * (.25 + .9 * br ** 1.7) * (.6 + .8 * nube(np.stack([x.ravel(), y.ravel(), 0 * x.ravel()], 1), 7, 3).reshape(n, n))
    o = srgb("#07061a")[None, None] + srgb("#8d5bff") * (g * .9)[..., None] + srgb("#22d3ee") * (g * np.clip(q * 1.1, 0, 1) * .8)[..., None] + srgb(centro) * np.exp(-(q / .2) ** 2)[..., None] * .8
    rng = np.random.default_rng(8)
    for _ in range(90):
        b, c = rng.uniform(-1, 1, 2); o = o + (np.exp(-((x - b) ** 2 + (y - c) ** 2) / rng.uniform(.004, .010) ** 2) * rng.uniform(.3, 1))[..., None]
    return _a_srgb(o)


# --- Dibujos de los trajes ----------------------------------------------------------------------

def _estrellas_img(o, n_, semilla, esc=1.):
    """Siembra estrellas chicas y algunas de cuatro puntas sobre una imagen lineal."""
    h, w = o.shape[:2]; rng = np.random.default_rng(semilla)
    for k in range(n_):
        x, y, br = rng.integers(8, w - 8), rng.integers(8, h - 8), rng.uniform(.25, 1) ** 2; r = 1 if rng.random() < .86 else 2; o[y - r + 1:y + r, x - r + 1:x + r] += br * np.array([.85, .92, 1.])
    for k in range(n_ // 34):
        R = int(rng.uniform(9, 20) * esc); x, y = rng.integers(R + 2, w - R - 2), rng.integers(R + 2, h - R - 2); b, a = np.mgrid[-R:R + 1, -R:R + 1] / R; g = np.clip(1 - (np.sqrt(abs(a)) + np.sqrt(abs(b))), 0, 1) ** .7 + .5 * np.exp(-(a * a + b * b) * 26); o[y - R:y + R + 1, x - R:x + R + 1] += (g * rng.uniform(.5, 1))[..., None] * np.array([.88, .94, 1.])
    return o


# La constelación de Andrómeda, con sus posiciones reales (ascensión recta en horas, declinación en grados).
ANDROMEDA = {"Alpheratz": (.140, 29.09), "Delta": (.655, 30.86), "Mirach": (1.162, 35.62), "Almach": (2.065, 42.33), "Pi": (.615, 33.72), "Mu": (.946, 38.50), "Nu": (.830, 41.08), "M31": (.712, 41.27)}
LINEAS = [("Alpheratz", "Delta"), ("Delta", "Mirach"), ("Mirach", "Almach"), ("Alpheratz", "Pi"), ("Mirach", "Mu"), ("Mu", "Nu")]


def cielo(w=1400, h=1000):
    """La tela de la capa: noche con nebulosa, la constelación de Andrómeda y un ribete de luz."""
    import cv2
    from campos import nube
    y, x = np.mgrid[0:h, 0:w]; u, v = x / w, y / h; p = np.stack([(u * w / h * 3).ravel(), (v * 3).ravel(), 0 * u.ravel()], 1); a, b, c = (nube(p + k * 7, e, k, 5).reshape(h, w) for k, e in ((1, 1.1), (2, 1.7), (3, 2.6)))
    s = lambda i, j, t: np.clip((t - i) / (j - i), 0, 1) ** 2 * (3 - 2 * np.clip((t - i) / (j - i), 0, 1))
    o = (srgb("#1c1566")[None, None] * (1 - v)[..., None] + srgb("#0b0836") * v[..., None]) * (.75 + .5 * c)[..., None]; o = o + srgb("#7a35e0") * (.62 * s(.46, .78, a))[..., None] + srgb("#e0489a") * (.30 * s(.55, .82, b) * s(.42, .7, a))[..., None] + srgb("#1a9fd0") * (.34 * s(.52, .80, c))[..., None]
    o = _estrellas_img(o, 900, 6)
    pos = {k: np.array([.5 - (ra - 1.05) * 15 * .79 / 34, .46 - (de - 36.2) / 34 * (w / h)]) * [w, h] for k, (ra, de) in ANDROMEDA.items()}; capa = np.zeros((h, w), np.float32)
    for i, j in LINEAS:
        cv2.line(capa, tuple(int(k) for k in pos[i] * 16), tuple(int(k) for k in pos[j] * 16), 1., 3, cv2.LINE_AA, 4)
    o = o + srgb("#8fe9ff") * (cv2.GaussianBlur(capa, (0, 0), 1.0) * .62 + cv2.GaussianBlur(capa, (0, 0), 9) * 1.2)[..., None]
    for k, q in pos.items():
        d = np.hypot(x - q[0], y - q[1]); R = 30 if k in ("Alpheratz", "Mirach", "Almach") else 19
        if k == "M31":
            t = np.radians(35); m, n_ = (x - q[0]) * np.cos(t) + (y - q[1]) * np.sin(t), (-(x - q[0]) * np.sin(t) + (y - q[1]) * np.cos(t)) / .38; o = o + srgb("#d9b8ff") * np.exp(-(np.hypot(m, n_) / 30) ** 1.3)[..., None] * 1.6; continue
        g = np.clip(1 - (np.sqrt(abs(x - q[0]) / R) + np.sqrt(abs(y - q[1]) / R)), 0, 1); o = o + (g * 1.6 + np.exp(-(d / R * 3) ** 2))[..., None]
    bo = np.minimum(np.minimum(x, w - x) / w * 1.4, (h - y) / h); o = o + srgb("#b07cff") * (np.exp(-((bo - .030) / .0045) ** 2) * 1.1)[..., None] + srgb("#3fdcff") * (np.exp(-((bo - .014) / .0045) ** 2) * 1.0 + np.exp(-((bo - .020) / .022) ** 2) * .20)[..., None]; return _a_srgb(o)


def vinilo(n=1024):
    """El disco: surcos con su reflejo en abanico y la galaxia en la etiqueta."""
    import cv2
    x, y = _malla01(n); r = np.hypot(x, y); t = np.arctan2(y, x); sur = .5 + .5 * np.sin(r * 620); banda = np.isin((r * 9).astype(int), (4, 6)) * .0; aba = np.clip(np.cos(2 * (t - .75)), 0, 1) ** 9 + .55 * np.clip(np.cos(2 * (t - 2.2)), 0, 1) ** 14
    o = srgb("#0a0914")[None, None] * (.8 + .5 * sur)[..., None] + (srgb("#7a5cff") * .5 + srgb("#22d3ee") * .4) * (aba * (.30 + .5 * sur) * (r > .36))[..., None]
    for k in (.50, .66, .81):
        o = o * (1 - .7 * np.exp(-((r - k) / .0055) ** 2))[..., None]
    et = cv2.resize(fondo_medalla(512, "#d6f6ff"), (int(n * .345), int(n * .345)), interpolation=cv2.INTER_AREA); et = np.where(et <= .04045, et / 12.92, ((et + .055) / 1.055) ** 2.4); m = et.shape[0]; i0 = (n - m) // 2; f = np.zeros((n, n, 3), np.float32); f[i0:i0 + m, i0:i0 + m] = et * 1.35 + srgb("#6d2fd0") * .35
    q = (r < .335)[..., None]; o = np.where(q, f, o); o = o + srgb("#5fe6ff") * np.exp(-((r - .335) / .008) ** 2)[..., None] * .8; o = np.where((r < .028)[..., None], .005, o); return _a_srgb(o)


def esmalte(n=512):
    x, y = _malla01(n); t = np.clip((1 - y) / 2 * .8 + (x + 1) / 2 * .25, 0, 1)[..., None]; o = srgb("#0a86d0") * (1 - t) + srgb("#4a0fce") * t; o = o * (.72 + .45 * np.exp(-((x + .35) ** 2 + (y - .45) ** 2) / .4))[..., None]; return _a_srgb(_estrellas_img(o, 60, 4, .8))


def reflejo():
    m = bpy.data.materials.new("reflejo"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.remove(n["Principled BSDF"]); a = n.new("ShaderNodeAttribute"); a.attribute_name = "tinte"; e = n.new("ShaderNodeEmission"); e.inputs[0].default_value = (.93, .96, 1, 1); e.inputs[1].default_value = 1.
    t = n.new("ShaderNodeBsdfTransparent"); x = n.new("ShaderNodeMixShader"); k = n.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = .80; l.new(a.outputs["Alpha"], k.inputs[0]); l.new(k.outputs[0], x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(e.outputs[0], x.inputs[2]); l.new(x.outputs[0], n["Material Output"].inputs[0]); return m


def de_trajes():
    """nombre de la pieza → material."""
    esm = bulto(liso("esmalte_blanco", "#b8b2e4", .25, .27, barniz=.8), 40, .04); vio = liso("esmalte_violeta", "#6a35d8", .55, .28, barniz=.7); ace = bulto(liso("acero", "#b4b6da", 1., .26), 600, .05); osc = liso("acero_oscuro", "#4a4a70", 1., .34); web = bulto(liso("cinta", "#1b1833", aspero=.7, esponja=.4), 900, .5, "escamas", .0005)
    cian = liso("luz_cian", "#c9fbff", brilla="#35dcff", fuerza=6); oro = bulto(liso("oro", "#f2b63c", 1., .22), 300, .04); bro = liso("bronce", "#5a3208", .6, .45); te = con_imagen("cielo", cielo(), aspero=.62, luz=.22); te.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = .45; te.node_tree.nodes["Principled BSDF"].inputs["Sheen Tint"].default_value = (*srgb("#9f7bff"), 1)
    blanco = liso("signo_blanco", "#ffffff", aspero=.25, brilla="#e8f6ff", fuerza=.9, barniz=.5); lil = liso("concha", "#3a1f9e", .35, .20, barniz=1.); coj = bulto(liso("cojin", "#0f9fc0", aspero=.75, esponja=.8, sub=.1), 420, .3, "escamas", .0008); rl = liso("luz_rosa", "#ffd6ec", brilla="#ff5fb4", fuerza=4)
    rojo = bulto(liso("terciopelo", "#8a0619", aspero=.78, esponja=.35), 340, .25); nieve = liso("borrego", "#f4f1ff", aspero=.9, esponja=.6)
    return {"piloto_burbuja": vidrio("burbuja", (.955, .975, 1), borde=5.5), "piloto_reflejos": reflejo(), "piloto_aro": esm, "piloto_aro_luz": cian, "piloto_remaches": ace, "piloto_antena": ace, "piloto_antena_luz": rl, "piloto_tanques": esm, "piloto_franjas": vio, "piloto_toberas": osc, "piloto_luces": cian, "piloto_arnes": web, "piloto_hebillas": ace, "piloto_llave": oro, "piloto_llave_signo": bro,
            "super_capa": te, "super_cuello": te, "super_broches": oro, "super_escudo_filo": ace, "super_escudo": con_imagen("esmalte", esmalte(), aspero=.2, barniz=1.), "super_signo": blanco, "dj_concha": lil, "dj_cojin": coj, "dj_luces": cian, "dj_estrellas": cian, "dj_disco": con_imagen("vinilo", vinilo(), aspero=.22, barniz=.6, luz=.12), "navidad_gorro": rojo, "navidad_ribete": nieve, "navidad_pompon": nieve}
