"""Sudo.blend: Sudo listo para abrirlo en Blender, con materiales, luces, trajes, esqueleto y movimientos.

    python blend.py -- <sudo.blend de trajes.py> <salida.blend>

Cada movimiento de poses.js es una acción del objeto «esqueleto»; los ojos y los párpados se mueven con sus
propiedades (mira_x, parpado_sup_L…), así que también van en la acción. Los trajes están en colecciones
apagadas: se enciende la que se quiera. Las plumas sueltas no van aquí: las pone retratos.py en cada retrato."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix  # noqa: E402

from forma import MIRA, lado  # noqa: E402
from glb import cuat, parpados, por  # noqa: E402
from retratos import DUENO, RETRATOS, Sudo, camara  # noqa: E402

PROPIEDADES = ["mira_x", "mira_y", *(f"{n}_{l}" for l in "LR" for n in ("parpado_sup", "parpado_inf", "ceja", "cerrado"))]


def esqueleto(e, huesos):
    """Un hueso por parte, todos sin girar: así las poses de poses.js pasan tal cual."""
    a = bpy.data.armatures.new("esqueleto"); a.display_type = "STICK"; o = bpy.data.objects.new("esqueleto", a); e.collection.objects.link(o); o.show_in_front = True
    bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode="EDIT")
    for n, papa, ini, _ in huesos:
        b = a.edit_bones.new(n); b.head = ini; b.tail = (ini[0], ini[1] + .05, ini[2]); b.roll = 0
        if papa:
            b.parent = a.edit_bones[papa]
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in o.pose.bones:
        b.rotation_mode = "QUATERNION"
    for p in PROPIEDADES:
        o[p] = 0.
    return o


def amarra(o, esq, nombres, pesos):
    """La piel sigue a varios huesos a la vez."""
    for i, n in enumerate(nombres):
        w = pesos[:, i]; g = o.vertex_groups.new(name=n)
        for v in np.flatnonzero(w > .004):
            g.add([int(v)], float(w[v]), "REPLACE")
    o.modifiers.new("esqueleto", "ARMATURE").object = esq


def cuelga(o, esq, hueso):
    """Una pieza dura, de un solo hueso."""
    m = o.matrix_world.copy(); o.parent = esq; o.parent_type = "BONE"; o.parent_bone = hueso; o.matrix_parent_inverse = Matrix(); bpy.context.view_layer.update(); o.matrix_world = m


def maneja(o, que, eje, esq, prop, factor):
    d = o.driver_add(que, eje).driver; d.type = "SCRIPTED"; v = d.variables.new(); v.name = "a"; v.targets[0].id = esq; v.targets[0].data_path = f'["{prop}"]'; d.expression = f"a * {factor:.6f}"


def cara(esq):
    """Las propiedades del esqueleto mueven los ojos, los párpados y su orilla."""
    g = np.pi / 180
    for l, s in (("L", 1), ("R", -1)):
        o = bpy.data.objects[f"ojo.{l}"]; o.rotation_mode = "XYZ"; o.rotation_euler = (0, 0, 0); maneja(o, "rotation_euler", 0, esq, "mira_y", -14 * g); maneja(o, "rotation_euler", 2, esq, "mira_x", -14 * g)
        for n in ("sup", "inf"):
            o = bpy.data.objects[f"parpado_{n}.{l}"]; o.rotation_mode = "XYZ"; o.rotation_euler = (0, 0, 0); maneja(o, "rotation_euler", 0, esq, f"parpado_{n}_{l}", -g)
        maneja(bpy.data.objects[f"parpado_sup.{l}"], "rotation_euler", 1, esq, f"ceja_{l}", g)
        for i, x in enumerate(-lado(MIRA, s) * .040):
            maneja(bpy.data.objects[f"borde_ojo.{l}"], "delta_location", i, esq, f"cerrado_{l}", float(x))


def accion(nombre, m, huesos, fps, esq):
    a = bpy.data.actions.new(nombre); a.use_fake_user = True; ranura = a.slots.new(id_type="OBJECT", name="esqueleto"); bolsa = a.layers.new("movimiento").strips.new(type="KEYFRAME").channelbag(ranura, ensure=True)
    c = m["cuadros"]; t = np.arange(len(c)) + 1.; a.use_frame_range = True; a.frame_start, a.frame_end = 1, len(c); a.use_cyclic = bool(m["ciclo"])

    def pista(ruta, val, quieto, grupo):
        val = np.array(val, float).reshape(len(c), -1)
        if np.abs(val - quieto).max() < 1e-5:
            return
        for i in range(val.shape[1]):
            f = bolsa.fcurves.new(ruta, index=i, group_name=grupo); k = f.keyframe_points; k.add(len(c)); k.foreach_set("co", np.stack([t, val[:, i]], 1).ravel()); k.foreach_set("interpolation", [1] * len(c)); f.update()

    for h, *_ in huesos:
        q = [np.array(x["q"].get(h, [0, 0, 0, 1])) for x in c]
        if h == "pico":
            q = [por(cuat([1, 0, 0], 24 * x["c"]["abre"]), y) for x, y in zip(c, q)]
        for i in range(1, len(q)):  # siempre por el camino corto
            q[i] = -q[i] if q[i] @ q[i - 1] < 0 else q[i]
        r = f'pose.bones["{h}"].'; pista(r + "rotation_quaternion", np.roll(q, 1, axis=1), [1, 0, 0, 0], h); pista(r + "location", [x["t"].get(h, [0, 0, 0]) for x in c], 0, h); pista(r + "scale", [x["s"].get(h, [1, 1, 1]) for x in c], 1, h)
    p = {k: [] for k in PROPIEDADES}
    for x in (x["c"] for x in c):
        p["mira_x"].append(x["mira"][0]); p["mira_y"].append(x["mira"][1])
        for i, l in enumerate("LR"):
            ci, so = x["cierra"][i], x["sonrie"][i]; s, n = parpados(ci, so, x["ceja"]); k = np.clip(max(ci * 1.4 - .4, so * 2.4 - 1.4), 0, 1)
            p[f"parpado_sup_{l}"].append(s); p[f"parpado_inf_{l}"].append(n); p[f"ceja_{l}"].append(-x["ceja"] * 17 * (1 if l == "L" else -1)); p[f"cerrado_{l}"].append(k * k * (3 - 2 * k))
    for k, v in p.items():  # todas, aunque no cambien: al pasar de un movimiento a otro no se queda nada pegado
        pista(f'["{k}"]', v, 1e9, "cara")
    return a, ranura


def main():
    a = sys.argv[sys.argv.index("--") + 1:]; s = Sudo(a[0], 200); e = s.e; esq = esqueleto(e, s.po["huesos"])
    for k, w in s.pesos.items():
        amarra(bpy.data.objects[k], esq, s.nom, w)
    amarra(s.boca, esq, ["cabeza", "pico"], np.stack([1 - s.baja, s.baja], 1)); bpy.data.objects["cuerpo"].data.polygons.foreach_set("use_smooth", [True] * len(bpy.data.objects["cuerpo"].data.polygons))
    for k, h in {**DUENO, **{k: h for k, (_, h) in s.trajes.items()}}.items():
        cuelga(bpy.data.objects[k], esq, h)
    cara(esq); e.render.fps = s.po["fps"]
    for t in ("piloto", "super", "dj", "navidad"):
        c = bpy.data.collections.new(t); e.collection.children.link(c); c.hide_render = c.hide_viewport = True
        for o in [bpy.data.objects[k] for k, (x, _) in s.trajes.items() if x == t]:
            for v in list(o.users_collection):
                v.objects.unlink(o)
            c.objects.link(o); o.hide_render = False
    hechas = {n: accion(n, m, s.po["huesos"], s.po["fps"], esq) for n, m in s.po["mov"].items()}
    d = esq.animation_data_create(); d.action, ranura = hechas["reposo"]; d.action_slot = ranura; e.frame_start, e.frame_end = 1, len(s.po["mov"]["reposo"]["cuadros"]) - 1; e.frame_set(1)
    camara(e, *RETRATOS["sudo"]["cam"]); e.render.resolution_x, e.render.resolution_y = 840, 960; e.render.engine = "CYCLES"; e.cycles.samples = 96; e.view_settings.view_transform = "AgX"; e.view_settings.look = "AgX - Medium High Contrast"; e.view_settings.exposure = .35
    bpy.ops.outliner.orphans_purge(do_recursive=True) if bpy.ops.outliner.orphans_purge.poll() else None
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1]), compress=True); print("Sudo.blend", os.path.getsize(a[1]) // 1024, "KB,", len(hechas), "movimientos", flush=True)


if __name__ == "__main__":
    main()
