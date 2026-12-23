"""Pone a Sudo en una pose: matrices de cada hueso y piel deformada, con las cuentas de poses.js."""
import json
import subprocess

import numpy as np

from forma import CACHE
from taller import AQUI


def poses():
    f = CACHE + "/poses.json"; open(f, "w").write(subprocess.check_output(["node", AQUI + "/volcar.mjs"], text=True)); return json.load(open(f))


def rot(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def matrices(huesos, pose):
    """nombre → matriz 4×4 que lleva un punto de la posición de fábrica a la pose."""
    g, cab, r = {}, {}, {}
    for n, papa, ini, _ in huesos:
        ini = np.array(ini, float); cab[n] = ini; t = np.eye(4)
        t[:3, 3] = ini - (cab[papa] if papa else 0) + np.array(pose["t"].get(n, [0, 0, 0]))
        m = np.eye(4); m[:3, :3] = rot(pose["q"].get(n, [0, 0, 0, 1])) @ np.diag(pose["s"].get(n, [1, 1, 1]))
        g[n] = (g[papa] if papa else np.eye(4)) @ t @ m; d = np.eye(4); d[:3, 3] = -ini; r[n] = g[n] @ d
    return r


def deforma(v, pesos, nombres, mats, vectores=False):
    """pesos: (n, huesos). Con vectores=True gira sin trasladar (normales, rizos)."""
    m = np.stack([mats[n] for n in nombres]); k = np.einsum("nh,hij->nij", pesos, m[:, :3, :3]); r = np.einsum("nij,nj->ni", k, v)
    return r if vectores else r + pesos @ m[:, :3, 3]
