"""Sudo.glb: Sudo con su esqueleto y todos sus movimientos, para la web, Godot, Unity o Blender.

    python glb.py <carpeta de web.py> <poses.json> <salida.glb>

Sale de los mismos archivos que usa la página (web.py) y de los movimientos de poses.js. Aquí no lleva
las plumas sueltas, porque el formato no las tiene: la piel trae su color y sus estrellas en la textura.
Cada movimiento es una animación con su nombre. Los párpados y el ojo son nodos sueltos que giran
sobre X (parpado_sup.L, parpado_inf.L, ojo.L…), y el pico se abre con el hueso «pico»."""
import base64
import io
import json
import struct
import sys

import numpy as np
from PIL import Image

G = np.pi / 180
de64 = lambda s, t: np.frombuffer(base64.b64decode(s), t)
lineal = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


class Glb:
    """Lo mínimo de glTF 2.0: un solo buffer y listas de vistas, accesores, mallas, nodos…"""

    def __init__(self):
        self.b = bytearray(); self.j = dict(asset=dict(version="2.0", generator="Andromeda Linux, assets/sudo3d/glb.py", copyright="Sudo Space Penguin (c) 2026 Andromeda Phantom / Andromeda Linux, CC BY-NC 4.0"), scene=0, scenes=[dict(name="Sudo", nodes=[])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[], buffers=[], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987)], skins=[], animations=[])

    def pon(self, lista, x):
        self.j[lista].append(x); return len(self.j[lista]) - 1

    def vista(self, crudo, **mas):
        while len(self.b) % 4:
            self.b.append(0)
        i = self.pon("bufferViews", dict(buffer=0, byteOffset=len(self.b), byteLength=len(crudo), **mas)); self.b += crudo; return i

    def datos(self, a, tipo, limites=False, normal=False, **mas):
        a = np.ascontiguousarray(a); c = {np.dtype("f4"): 5126, np.dtype("u2"): 5123, np.dtype("u1"): 5121, np.dtype("i1"): 5120}[a.dtype]; r = dict(bufferView=self.vista(a.tobytes(), **mas), componentType=c, count=len(a), type=tipo)
        if limites:
            r["min"], r["max"] = np.atleast_1d(a.min(0)).tolist(), np.atleast_1d(a.max(0)).tolist()
        if normal:
            r["normalized"] = True
        return self.pon("accessors", r)

    def textura(self, im, calidad=90):
        f = io.BytesIO(); im.convert("RGB").save(f, "JPEG", quality=calidad, subsampling=0); return self.pon("textures", dict(sampler=0, source=self.pon("images", dict(mimeType="image/jpeg", bufferView=self.vista(f.getvalue())))))

    def guarda(self, ruta):
        while len(self.b) % 4:
            self.b.append(0)
        self.j["buffers"] = [dict(byteLength=len(self.b))]; t = json.dumps({k: v for k, v in self.j.items() if v != []}, separators=(",", ":"), ensure_ascii=False).encode(); t += b" " * (-len(t) % 4)
        open(ruta, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(self.b)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(self.b), b"BIN\0") + bytes(self.b)); return 28 + len(t) + len(self.b)


def cuat(eje, g):
    s = np.sin(g * G / 2); return np.array([eje[0] * s, eje[1] * s, eje[2] * s, np.cos(g * G / 2)])


def por(a, b):
    x1, y1, z1, w1 = a; x2, y2, z2, w2 = b; return np.array([w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2])


def parpados(ci, so, ce):
    """Los mismos ángulos que en la página y en los retratos."""
    a, b = min(1, so * 2), max(0, so * 2 - 1); s, i = 34 - 4 * a - 8 * max(ce, 0), -58 + 30 * a; s, i = s + (15 - s) * b, i + (17 - i) * b; return s + (-28 - s) * ci * (1 - b), i + (-25 - i) * ci * (1 - b)


def main():
    web, poses, salida = sys.argv[1:4]; d = json.load(open(web + "/sudo.json")); po = json.load(open(poses)); M = d["mallas"]; g = Glb()
    im = lambda n: Image.open(f"{web}/{n}.webp").convert("RGB")
    pl, es = np.asarray(im("plumas"), np.float32), np.asarray(im("estrellas").convert("L"), np.float32)[..., None] / 255
    piel = g.pon("materials", dict(name="plumas", pbrMetallicRoughness=dict(baseColorTexture=dict(index=g.textura(Image.fromarray(np.round(pl * (1 - es) + np.array([226, 236, 255]) * es).astype(np.uint8)))), metallicFactor=0, roughnessFactor=.82)))
    iris = g.pon("materials", dict(name="ojo", pbrMetallicRoughness=dict(baseColorTexture=dict(index=g.textura(im("iris"), 94)), metallicFactor=0, roughnessFactor=.12), emissiveFactor=[.25] * 3, emissiveTexture=dict(index=len(g.j["textures"]) - 1)))
    medalla = g.pon("materials", dict(name="medalla", pbrMetallicRoughness=dict(baseColorTexture=dict(index=g.textura(im("medalla"))), metallicFactor=0, roughnessFactor=.3)))
    brillo = g.pon("materials", dict(name="destello", pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=0, roughnessFactor=.2), emissiveFactor=[1, 1, 1])); vidrio = g.pon("materials", dict(name="cristal", alphaMode="BLEND", pbrMetallicRoughness=dict(baseColorFactor=[.8, .9, 1, .14], metallicFactor=0, roughnessFactor=.03))); pantalla = g.pon("materials", dict(name="pantalla", pbrMetallicRoughness=dict(baseColorFactor=[.01, .05, .12, 1], metallicFactor=0, roughnessFactor=.2), emissiveFactor=[.02, .20, .32])); de = {}

    def material(r, m, e):
        k = (int(r), int(m), int(e))
        if k not in de:
            x = dict(name=f"pieza_{len(de)}", pbrMetallicRoughness=dict(metallicFactor=round(m / 255, 3), roughnessFactor=round(r / 255, 3)))
            if e > 60:
                x["emissiveFactor"] = [round(e / 255 * c, 3) for c in (.35, .92, 1)]
            de[k] = g.pon("materials", x)
        return de[k]

    def malla(n, mat=None, suelta=False):
        m = M[n]; q = de64(m["p"], np.uint16).reshape(-1, 3); p = (np.array(m["min"]) + q / 65535 * np.array(m["esc"])).astype(np.float32); no = de64(m["nor"], np.int8).reshape(-1, 3).astype(np.float32); no /= np.maximum(np.linalg.norm(no, axis=1, keepdims=True), 1e-6)
        t = de64(m["t"], np.uint16).reshape(-1, 3); at = dict(POSITION=g.datos(p, "VEC3", True, target=34962), NORMAL=g.datos(no, "VEC3", target=34962))
        if "uv" in m and mat not in (None, pantalla):
            u = de64(m["uv"], np.uint16).reshape(-1, 2) / 65535; at["TEXCOORD_0"] = g.datos(np.stack([u[:, 0], 1 - u[:, 1]], 1).astype(np.float32), "VEC2", target=34962)
        if "h" in m and not suelta:
            w = de64(m["w"], np.uint8).reshape(-1, 4); at["JOINTS_0"] = g.datos(np.where(w > 0, de64(m["h"], np.uint8).reshape(-1, 4), 0).astype(np.uint8), "VEC4", target=34962); at["WEIGHTS_0"] = g.datos(w, "VEC4", normal=True, target=34962)
        if mat is None:  # color en cada punto, y un material por cada acabado
            c = lineal(de64(m["c"], np.uint8).reshape(-1, 3) / 255); at["COLOR_0"] = g.datos(np.round(np.c_[c, np.ones(len(c))] * 65535).astype(np.uint16), "VEC4", normal=True, target=34962); a = de64(m["m"], np.uint8).reshape(-1, 4)[:, :3]; u, k = np.unique(a[t[:, 0]], axis=0, return_inverse=True); k = k.reshape(-1)
            pr = [dict(attributes=at, indices=g.datos(t[k == i].reshape(-1), "SCALAR", target=34963), material=material(*u[i])) for i in range(len(u))]
        else:
            pr = [dict(attributes=at, indices=g.datos(t.reshape(-1), "SCALAR", target=34963), material=mat)]
        return g.pon("meshes", dict(name=n, primitives=pr))

    # El esqueleto: cada hueso sin girar, en su lugar, colgado de su papá.
    ini = {h[0]: np.array(h[2], float) for h in po["huesos"]}; nodo = {}
    for n, papa, _, _ in po["huesos"]:
        o = ini[n] - (ini[papa] if papa else 0); nodo[n] = g.pon("nodes", dict(name=n, translation=o.round(6).tolist()))
        if papa:
            g.j["nodes"][nodo[papa]].setdefault("children", []).append(nodo[n])
    inv = np.tile(np.eye(4, dtype=np.float32), (len(ini), 1, 1)); inv[:, 3, :3] = -np.array(list(ini.values())); piel_ = g.pon("skins", dict(name="Sudo", skeleton=nodo["raiz"], joints=list(nodo.values()), inverseBindMatrices=g.datos(inv.reshape(-1, 16), "MAT4")))
    hijos = [nodo["raiz"]] + [g.pon("nodes", dict(name=n, mesh=malla(n, m), skin=piel_)) for n, m in (("cuerpo", piel), ("base", None), ("mandibula", None), ("medalla_cristal", vidrio), ("cristal_puno.L", vidrio), ("cristal_puno.R", vidrio))]
    for n, m in (("medalla_fondo", medalla), ("pantalla.L", pantalla), ("pantalla.R", pantalla)):  # piezas fijas a un hueso
        h = M[n]["hueso"]; g.j["nodes"][nodo[h]].setdefault("children", []).append(g.pon("nodes", dict(name=n, mesh=malla(n, m), translation=(-ini[h]).round(6).tolist())))
    # Los ojos: la cuenca estira la esfera, el marco la orienta y el ojo y los párpados giran sueltos.
    nu, nv, v, u, t = 26, 40, [], [], []
    for i in range(nu + 1):
        for j in range(nv + 1):
            a, b = i / nu * np.pi, j / nv * 2 * np.pi; r = np.sin(a) if a < np.pi / 2 else 1.; v.append((np.sin(a) * np.cos(b), -np.cos(a), np.sin(a) * np.sin(b))); u.append((.5 + .5 * r * np.cos(b), .5 - .5 * r * np.sin(b)))
            if i < nu and j < nv:
                k = i * (nv + 1) + j; t += [k, k + nv + 2, k + 1, k, k + nv + 1, k + nv + 2]
    v = np.array(v, np.float32); esfera = g.pon("meshes", dict(name="ojo", primitives=[dict(attributes=dict(POSITION=g.datos(v, "VEC3", True, target=34962), NORMAL=g.datos(v, "VEC3", target=34962), TEXCOORD_0=g.datos(np.array(u, np.float32), "VEC2", target=34962)), indices=g.datos(np.array(t, np.uint16), "SCALAR", target=34963), material=iris)])); sup, inf, des = malla("parpado_sup", suelta=True), malla("parpado_inf", suelta=True), malla("destello", brillo, True); pa = {}
    for k in de.values():
        g.j["materials"][k]["doubleSided"] = True
    for l in "LR":
        o = d["ojos"][l]; s0, i0 = parpados(0, 0, 0); pa[l] = [g.pon("nodes", dict(name=f"parpado_sup.{l}", mesh=sup, rotation=cuat([1, 0, 0], -s0).round(6).tolist())), g.pon("nodes", dict(name=f"parpado_inf.{l}", mesh=inf, rotation=cuat([1, 0, 0], -i0).round(6).tolist()))]
        ma = g.pon("nodes", dict(name=f"marco.{l}", rotation=o["marco"], children=[g.pon("nodes", dict(name=f"ojo.{l}", mesh=esfera)), g.pon("nodes", dict(name=f"destello.{l}", mesh=des)), *pa[l]])); g.j["nodes"][nodo["cabeza"]]["children"].append(g.pon("nodes", dict(name=f"cuenca.{l}", translation=(np.array(o["lugar"]) - ini["cabeza"]).round(6).tolist(), scale=o["radios"], children=[ma])))
    g.j["scenes"][0]["nodes"] = [g.pon("nodes", dict(name="Sudo", rotation=[-.70710678, 0, 0, .70710678], children=hijos))]  # de Z arriba a Y arriba
    # Los movimientos.
    for n, m in po["mov"].items():
        if n == "saludoCasco":
            continue
        c = m["cuadros"]; t = g.datos((np.arange(len(c)) / po["fps"]).astype(np.float32), "SCALAR", True); an = dict(name=n, channels=[], samplers=[])
        def pista(nodo_, que, val):
            val = np.array(val, np.float32); quieto = {"rotation": [0, 0, 0, 1], "scale": [1, 1, 1]}.get(que, g.j["nodes"][nodo_].get(que))
            if np.abs(val - np.array(g.j["nodes"][nodo_].get(que, quieto), np.float32)).max() < 1e-5:
                return  # este hueso no se mueve aquí
            if que == "rotation":  # siempre por el camino corto
                for i in range(1, len(val)):
                    if val[i] @ val[i - 1] < 0:
                        val[i] = -val[i]
            an["samplers"].append(dict(input=t, output=g.datos(val, "VEC4" if que == "rotation" else "VEC3"), interpolation="LINEAR")); an["channels"].append(dict(sampler=len(an["samplers"]) - 1, target=dict(node=nodo_, path=que)))
        for h, papa, _, _ in po["huesos"]:
            q = [np.array(x["q"].get(h, [0, 0, 0, 1])) for x in c]
            if h == "pico":
                q = [por(cuat([1, 0, 0], 24 * x["c"]["abre"]), y) for x, y in zip(c, q)]
            o = ini[h] - (ini[papa] if papa else 0); pista(nodo[h], "rotation", q); pista(nodo[h], "translation", [o + np.array(x["t"].get(h, [0, 0, 0])) for x in c]); pista(nodo[h], "scale", [x["s"].get(h, [1, 1, 1]) for x in c])
        for i, l in enumerate("LR"):
            a = [parpados(x["c"]["cierra"][i], x["c"]["sonrie"][i], x["c"]["ceja"]) for x in c]; pista(pa[l][0], "rotation", [cuat([1, 0, 0], -x[0]) for x in a]); pista(pa[l][1], "rotation", [cuat([1, 0, 0], -x[1]) for x in a])
        g.pon("animations", an)
    print("Sudo.glb", g.guarda(salida) // 1024, "KB,", len(g.j["animations"]), "movimientos,", sum(len(de64(M[n]["t"], np.uint16)) // 3 for n in M if not n.startswith(("piloto", "super", "dj", "navidad"))), "triángulos")


if __name__ == "__main__":
    main()
