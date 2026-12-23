"""Los retratos de Sudo, con plumas de verdad (Cycles).

    python retratos.py -- <Sudo.blend> <carpeta> <retrato,retrato…|todos|despegue> [lado] [muestras] [plumas]

`despegue` son las cuatro poses de la bienvenida, cada una con un cuadro parpadeando y otro hablando
(solo la zona de la cara). Para abrir a Sudo en Blender está blend.py."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402

import materiales as M  # noqa: E402
from campos import Campos  # noqa: E402
from forma import CACHE, MIRA, garganta, lado  # noqa: E402
from plumas import borrego, nacen, ponlas  # noqa: E402
from posar import deforma, matrices, poses  # noqa: E402
from taller import coord, malla, pon_coord, srgb, tinte  # noqa: E402

DUENO = {"pico_sup": "cabeza", "pico_inf": "pico", "lengua": "pico", "narinas": "cabeza", "borde_ojo.L": "cabeza", "borde_ojo.R": "cabeza", "cuenca.L": "cabeza", "cuenca.R": "cabeza",
         "correa": "pecho", "placas": "pecho", "luces_collar": "pecho", "medalla_aro": "pecho", "medalla_fondo": "pecho", "medalla_estrella": "pecho", "medalla_cristal": "pecho",
         **{f"{n}.{l}": f"aleta.{l}" for n in ("puno", "pantalla", "cristal_puno", "luces_puno") for l in "LR"}, **{f"garras.{l}": f"pie.{l}" for l in "LR"}}


def viste():
    metal = M.bulto(M.liso("metal", "#b9bbdc", 1., .24, aniso=.4), 900, .06); luz = M.liso("luz", "#bdf8ff", brilla="#3fe0ff", fuerza=5)
    r = {"piel": M.piel(), "destello": M.liso("destello", "#ffffff", aspero=.2, brilla="#f4f8ff", fuerza=3.2), "pata": M.bulto(M.liso("pata", tinte=True, aspero=.46, sub=.35), 260, .35, "escamas", .0011), "garra": M.liso("garra", tinte=True, aspero=.28, barniz=.4),
         "pico": M.bulto(M.liso("pico", tinte=True, aspero=.34, barniz=.35, sub=.05), 160, .05), "garganta": M.liso("garganta", tinte=True, aspero=.5, sub=.1), "lengua": M.liso("lengua", tinte=True, aspero=.3, barniz=.4, sub=.3), "delineado": M.liso("delineado", "#070612", aspero=.38),
         "parpado": M.liso("parpado", tinte=True, aspero=.62, esponja=.5), "ojo": M.con_imagen("ojo", M.iris(), aspero=.30, barniz=.35, luz=.20), "correa": M.bulto(M.liso("correa", "#17152b", aspero=.55, esponja=.2), 700, .25, "escamas", .0004), "metal": metal, "luz": luz,
         "medalla": M.con_imagen("medalla", M.fondo_medalla(), aspero=.25, luz=.5), "estrella": M.liso("estrella", "#d9fbff", aspero=.25, brilla="#58e6ff", fuerza=2.6), "cristal": M.vidrio("cristal", ior=1.32), "reloj": M.con_imagen("reloj", M.reloj(), aspero=.2, luz=2.2)}
    de = {"cuerpo": "piel", "pata": "pata", "garras": "garra", "pico": "pico", "narinas": "delineado", "lengua": "lengua", "garganta": "garganta", "borde_ojo": "delineado", "parpado": "parpado", "ojo": "ojo", "destello": "destello", "correa": "correa", "placas": "metal", "luces": "luz",
          "medalla_aro": "metal", "medalla_fondo": "medalla", "medalla_estrella": "estrella", "medalla_cristal": "cristal", "cristal_puno": "cristal", "puno": "metal", "pantalla": "reloj"}
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and not o.get("traje"):
            k = max((k for k in de if o.name.startswith(k)), key=len); o.data.materials.clear(); o.data.materials.append(r[de[k]])
    for k, m in M.de_trajes().items():
        o = bpy.data.objects[k]; o.data.materials.clear(); o.data.materials.append(m)
    r["pluma"] = M.pluma(); return r


def luces(e):
    def area(n, lugar, watts, color, tam, hacia=(0, 0, .5)):
        l = bpy.data.lights.new(n, "AREA"); l.energy = watts; l.color = srgb(color); l.size = tam; l.shape = "DISK"; o = bpy.data.objects.new(n, l); e.collection.objects.link(o); o.location = lugar
        o.rotation_euler = (Vector(hacia) - Vector(lugar)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False; return o
    area("llave", (-1.25, -2.1, 1.95), 84, "#fff1e4", 1.1); area("relleno", (1.6, -1.9, .7), 30, "#cdd6ff", 1.8); area("cian", (1.55, 1.05, 1.05), 74, "#36d6ff", .75); area("violeta", (-1.65, 1.05, .75), 62, "#b06bff", .8); area("cima", (0, .55, 2.3), 26, "#d9d4ff", .9); area("piso", (0, -1.0, -.75), 7, "#8f7bff", 1.4)
    w = bpy.data.worlds.new("cielo"); e.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (.42, .42, .72, 1); b.inputs[1].default_value = .42


def parpados(cierra, sonrie, ceja=0.):
    """Ángulos del párpado de arriba y del de abajo. Dormido cierra abajo (‿); contento, arriba (⌒)."""
    a = min(1, sonrie * 2); b = max(0, sonrie * 2 - 1); sup = 34 - 4 * a - 8 * max(ceja, 0); inf = -58 + 30 * a; sup, inf = sup + (15 - sup) * b, inf + (17 - inf) * b
    return sup + (-28 - sup) * cierra * (1 - b), inf + (-25 - inf) * cierra * (1 - b), 1.05 * b - .62 * cierra * (1 - b)


def arquea(v, arco):
    """Curva el filo de los párpados: ⌒ cuando sonríe, ‿ cuando duerme."""
    r = np.linalg.norm(v, axis=1, keepdims=True); w = v.copy(); w[:, 2] -= arco * .62 * (v[:, 0] / 1.05) ** 2; return w / np.linalg.norm(w, axis=1, keepdims=True) * r


def gira_x(v, g):
    c, s = np.cos(np.radians(-g)), np.sin(np.radians(-g)); return np.stack([v[:, 0], v[:, 1] * c - v[:, 2] * s, v[:, 1] * s + v[:, 2] * c], 1)


class Sudo:
    """Sudo listo para posar: guarda la forma de fábrica y la vuelve a poner en cada retrato."""

    def __init__(self, ruta, plumas=220000):
        bpy.ops.wm.open_mainfile(filepath=ruta); self.e = bpy.context.scene; self.boca, self.baja = garganta(); self.boca0 = coord(self.boca); self.mat = viste(); luces(self.e); d = np.load(CACHE + "/pesos.npz"); self.nom = [str(x) for x in d["nombres"]]; self.pesos = {k: d[k] for k in d.files if k != "nombres"}
        self.po = poses(); self.fab = {k: coord(bpy.data.objects[k]) for k in self.pesos}; self.trajes = {o.name: (o["traje"], o["hueso"]) for o in self.e.objects if o.get("traje")}; self.lugar = {k: bpy.data.objects[k].matrix_world.copy() for k in [*DUENO, *self.trajes]}; pi = np.load(CACHE + "/piel.npz"); self.campos = Campos((pi["v"][::3], pi["n"][::3]))
        self.n = plumas; self.pl = {}; self.ob = None; v = self.fab["cuerpo"]; import scipy.spatial as ss; tinte(bpy.data.objects["cuerpo"].data, self.campos.color(v, pi["n"][ss.cKDTree(pi["v"]).query(v)[1]]) * .80)

    def pose(self, nombre, segundo, cara=None, traje=None, sin=(), cambia=None):
        """traje: piloto, super, dj o navidad; sin: piezas que no salen; cambia(pose) para retocarla."""
        cresta = ("#ff3f9a", "#ffc2e2") if traje == "dj" else None
        mov = self.po["mov"][nombre]; p = mov["cuadros"][min(len(mov["cuadros"]) - 1, int(round(segundo * self.po["fps"])))]; p = {**p, "q": dict(p["q"]), "s": dict(p["s"]), "t": dict(p["t"]), "c": {**p["c"], **(cara or {})}}
        if cambia:
            cambia(p)
        if traje == "navidad":  # el copete, guardado debajo del gorro
            p["s"]["cresta"] = [.45, .45, .16]
        m = matrices(self.po["huesos"], p); self.m = m
        for k, w in self.pesos.items():
            pon_coord(bpy.data.objects[k], deforma(self.fab[k], w, self.nom, m))
        cu = bpy.data.objects["cuerpo"]; cu.data.polygons.foreach_set("use_smooth", [True] * len(cu.data.polygons))
        for k, h in DUENO.items():
            bpy.data.objects[k].matrix_world = Matrix(m[h].tolist()) @ self.lugar[k]
        for k, (t, h) in self.trajes.items():
            o = bpy.data.objects[k]; o.hide_render = t != traje or any(k.endswith(x) for x in sin); o.matrix_world = Matrix(m[h].tolist()) @ self.lugar[k]
            if k == "dj_disco":  # gira en la punta de la aleta, inclinado hacia quien lo ve
                p_ = Matrix(m["punta.R"].tolist()) @ Vector((-.497, .010, .494)); o.matrix_world = Matrix.Translation(p_ + Vector((0, 0, .006))) @ Matrix.Rotation(np.radians(-34), 4, "X") @ Matrix.Rotation(np.radians(-9), 4, "Y") @ Matrix.Translation((0, 0, 0)) @ Matrix.Rotation(np.radians(20), 4, "Y")
        self.gesto(p["c"], m)
        for o in [o for o in self.e.objects if o.name.startswith("pelusa")]:
            bpy.data.objects.remove(o, do_unlink=True)
        if traje == "navidad":
            for k, n, l in (("ribete", 60000, .017), ("pompon", 16000, .019)):
                g = "navidad_" + k
                if g not in self.pl:
                    self.pl[g] = borrego(bpy.data.objects[g], n, l, srgb("#f6f3ff"))
                ponlas(self.pl[g], None, None, self.mat["pluma"], "pelusa_" + k).matrix_world = Matrix(m["cabeza"].tolist())
        if self.ob:
            bpy.data.objects.remove(self.ob, do_unlink=True)
        k = str(cresta)
        if k not in self.pl:
            self.pl[k] = self._nacen(cresta)
        self.ob = ponlas(self.pl[k], self.nom, m, self.mat["pluma"]); return m

    def _nacen(self, cresta):
        cu = bpy.data.objects["cuerpo"]; ahora = coord(cu); pon_coord(cu, self.fab["cuerpo"]); r = nacen(cu, self.pesos["cuerpo"], self.campos, self.n, tinte_cresta=cresta); pon_coord(cu, ahora); return r

    def gesto(self, c, m):
        """Párpados, mirada y pico."""
        for L, k in (("L", 1), ("R", 0)):
            ci, so = c["cierra"][k], c["sonrie"][k]; lat = 1 if L == "L" else -1
            sup, inf, arco = parpados(ci, so, c["ceja"]); giro = -c["ceja"] * 17 * lat; k_ = np.clip(max(ci * 1.4 - .4, so * 2.4 - 1.4), 0, 1); k_ = k_ * k_ * (3 - 2 * k_)
            for n, g in (("sup", sup), ("inf", inf)):
                o = bpy.data.objects[f"parpado_{n}.{L}"]; f = self.fab.setdefault(o.name, coord(o)); pon_coord(o, gira_x(arquea(gira_x(f, g), arco), -g)); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Quaternion((0, 1, 0), np.radians(giro if n == "sup" else 0)) @ Quaternion((1, 0, 0), np.radians(-g))
            # Al cerrar el ojo, el delineado se mete a la cuenca y solo queda la línea del párpado.
            o = bpy.data.objects[f"borde_ojo.{L}"]; o.matrix_world = Matrix(m["cabeza"].tolist()) @ Matrix.Translation(Vector((-lado(MIRA, lat) * .040 * k_).tolist())) @ self.lugar[o.name]
            o = bpy.data.objects[f"ojo.{L}"]; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Quaternion((0, 0, 1), np.radians(-14 * c["mira"][0])) @ Quaternion((1, 0, 0), np.radians(-14 * c["mira"][1]))
        g = Matrix.Translation((0, -.165, .641)) @ Matrix.Rotation(np.radians(24 * c["abre"]), 4, "X") @ Matrix.Translation((0, .165, -.641))
        for k in ("pico_inf", "lengua"):
            bpy.data.objects[k].matrix_world = Matrix(m["pico"].tolist()) @ g @ self.lugar[k]
        a, b, u = np.array(m["cabeza"]), np.array(m["pico"]) @ np.array(g), np.c_[self.boca0, np.ones(len(self.boca0))]; pon_coord(self.boca, (u @ a.T)[:, :3] * (1 - self.baja)[:, None] + (u @ b.T)[:, :3] * self.baja[:, None])


def camara(e, desde, hacia, lente=70, aire=0.):
    c = bpy.data.objects.get("camara") or bpy.data.objects.new("camara", bpy.data.cameras.new("camara"))
    if c.name not in e.collection.objects:
        e.collection.objects.link(c)
    c.data.lens = lente; c.location = desde; c.rotation_euler = (Vector(hacia) - Vector(desde)).to_track_quat("-Z", "Y").to_euler(); e.camera = c; return c


def marco(e, nombres, aire=.035):
    """La parte de la imagen donde salen esas piezas: x0, x1, y0, y1, de 0 a 1."""
    from bpy_extras.object_utils import world_to_camera_view as ve
    bpy.context.view_layer.update(); p = np.array([ve(e, e.camera, o.matrix_world @ Vector(q)) for o in (bpy.data.objects[n] for n in nombres) for q in o.bound_box])[:, :2]
    return p[:, 0].min() - aire, p[:, 0].max() + aire, p[:, 1].min() - aire, p[:, 1].max() + aire


def toma(e, ruta, ancho, alto, muestras, borde=None):
    e.render.engine = "CYCLES"; y = e.cycles; y.samples = muestras; y.use_adaptive_sampling = True; y.adaptive_threshold = .02; y.use_denoising = True; y.denoiser = "OPENIMAGEDENOISE"; y.max_bounces = 8; y.transparent_max_bounces = 16; y.sample_clamp_indirect = 4
    r = e.render; r.resolution_x, r.resolution_y = ancho, alto; r.use_border = bool(borde); r.use_crop_to_border = False
    if borde:
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = borde
    r.film_transparent = True; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"; r.filepath = ruta; r.hair_type = "STRIP" if hasattr(r, "hair_type") else r.hair_type if hasattr(r, "hair_type") else None
    e.view_settings.view_transform = "AgX"; e.view_settings.look = "AgX - Medium High Contrast"; e.view_settings.exposure = .35; t = time.time(); bpy.ops.render.render(write_still=True); print(os.path.basename(ruta), round(time.time() - t), "s", flush=True)


# nombre: pose, segundo, traje, cámara (desde, hacia, lente), ancho×alto, y retoques
F = (0, -.03)
RETRATOS = {
    "cara": dict(p="saludo", t=.0, cam=((.42, -3.0, .84), (.0, -.03, .705), 158), wh=(1, 1), cara={"sonrie": [.35, .35], "abre": .28}),
    "cara-piloto": dict(p="reposo", t=.4, tr="piloto", cam=((.46, -3.2, .88), (.0, -.03, .690), 146), wh=(1, 1), cara={"sonrie": [.35, .35], "abre": .35}),
    "cara-super": dict(p="heroe", t=.0, tr="super", cam=((-.46, -3.0, .80), (.0, -.03, .690), 158), wh=(1, 1), cara={"ceja": 1.}),
    "cara-dj": dict(p="bailar", t=.12, tr="dj", cam=((.52, -3.0, .84), (.0, -.03, .705), 152), wh=(1, 1), cara={"sonrie": [.35, .35], "abre": .5}),
    "cara-navidad": dict(p="reposo", t=.6, tr="navidad", cam=((.52, -3.2, .86), (.02, -.03, .775), 136), wh=(1, 1), cara={"sonrie": [.4, .4], "abre": .5}),
    "cara-no": dict(p="negar", t=.62, tr="super", cam=((-.30, -3.2, .78), (-.05, -.03, .670), 128), wh=(1, 1), cara={"ceja": 1.}),
    "piloto": dict(p="saludoCasco", t=.72, tr="piloto", cam=((.55, -4.4, .92), (.0, 0, .520), 104), wh=(7, 8)),
    "super": dict(p="heroe", t=.0, tr="super", cam=((-.70, -4.4, .82), (.0, 0, .485), 108), wh=(7, 8), cara={"ceja": 1.}),
    "dj": dict(p="presumir", t=.12, tr="dj", cam=((.35, -4.4, .86), (-.05, 0, .500), 106), wh=(7, 8)),
    "navidad": dict(p="celebrar", t=.45, tr="navidad", cam=((.55, -4.4, .86), (.02, 0, .615), 92), wh=(7, 8)),
    "sudo": dict(p="saludo", t=.72, cam=((.45, -4.4, .86), (.0, 0, .500), 108), wh=(7, 8)),
}
# Los de Despegue, en la bienvenida de Andromeda: la misma cámara, de frente, para que al cambiar de
# traje no se mueva y las llamas (que dibuja la ventana) salgan justo de las toberas.
FRENTE = ((0, -5.2, .775), (0, 0, .520), 147)
for k, r in {"piloto": dict(p="reposo", t=.5, tr="piloto", cara={"abre": .30, "sonrie": [.2, .2]}), "piloto-saluda": dict(p="saludoCasco", t=.72, tr="piloto"), "superusuario": dict(p="heroe", t=.0, tr="super", cara={"ceja": 1.}), "dj": dict(p="presumir", t=.12, tr="dj")}.items():
    r = {**r, "cam": FRENTE, "wh": (13, 16)}; RETRATOS["despegue/" + k] = r
    for n, c in (("parpadea", {"cierra": [1, 1]}), ("habla", {"abre": .05 if k == "piloto-saluda" else .85})):
        RETRATOS[f"despegue/{k}-{n}"] = {**r, "cara": {**r.get("cara", {}), **c}, "solo": ["borde_ojo.L", "borde_ojo.R", "pico_sup", "pico_inf"]}


def main():
    a = sys.argv[sys.argv.index("--") + 1:]; os.makedirs(a[1], exist_ok=True)
    cuales = [k for k in RETRATOS if "/" not in k] if a[2] == "todos" else [k for k in RETRATOS if k.startswith("despegue/")] if a[2] == "despegue" else a[2].split(",")
    lado, mu, plumas = (int(a[i]) if len(a) > i else x for i, x in ((3, 640), (4, 128), (5, 420000))); s = Sudo(a[0], plumas); os.makedirs(a[1] + "/despegue", exist_ok=True)
    for k in cuales:
        r = RETRATOS[k]; s.pose(r["p"], r["t"], cara=r.get("cara"), traje=r.get("tr")); camara(s.e, *r["cam"]); w, h = r["wh"]; s.e.render.resolution_x, s.e.render.resolution_y = w * 40, h * 40
        toma(s.e, f"{a[1]}/{k}.png", lado if w >= h else round(lado * w / h), lado, mu, marco(s.e, r["solo"]) if "solo" in r else None)


if __name__ == "__main__":
    main()
