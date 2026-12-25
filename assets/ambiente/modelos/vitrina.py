"""El estante donde se retratan el caracol y la cajita: la misma cámara, la misma luz y los mismos materiales.

La cámara es ortográfica: así lo que se mueve encima (los pines del cilindro) se calcula con una suma.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fondos", "modelos"))

from comun import *  # noqa: E402,F403

UNIDAD = 118                                 # puntos de pantalla por unidad (10 cm)
BAJA = math.radians(34)                      # cuánto mira la cámara hacia abajo
PISO = 50                                    # a cuántos puntos de la orilla de abajo queda el centro del estante
ANCHO_CARACOL, ALTO_CARACOL = 240, 268
ANCHO_CAJA, ALTO_CAJA = 244, 268
CHICO = "chico" in sys.argv                  # los íconos de la barra: sin pie ni sombra, y con menos detalle
DERECHA = Vector((1, 0, 0))
ARRIBA = Vector((0, math.sin(BAJA), math.cos(BAJA)))


def escena(ancho, alto, escala, muestras=None):
    s = empezar(round(ancho * escala), round(alto * escala), muestras or int(os.environ.get("MUESTRAS", "128")), transparente=True, rebotes=10)
    s.cycles.sample_clamp_indirect = 4.0
    mundo((0.80, 0.86, 1.0, 1), 0.27)
    lejos = Vector((0, math.cos(BAJA), -math.sin(BAJA)))
    centro = ARRIBA * ((alto / 2 - PISO) / UNIDAD)
    camara("ORTHO", centro - lejos * 12, centro, ortho_scale=max(ancho, alto) / UNIDAD)
    foco("ventana", (-3.4, -4.2, 5.4), (0, 0, 0.5), rgb("#fff4e4"), 290, 1.8)
    foco("relleno", (4.2, -3.6, 2.2), (0, 0, 0.6), rgb("#cfe0ff"), 26, 3.0)
    foco("contra", (2.6, 3.8, 4.2), (0, 0, 0.7), rgb("#ffffff"), 46, 1.6)
    if CHICO:
        return s
    piso = caja("piso", (9, 9, 0.02))
    piso.location.z = -0.01
    piso.is_shadow_catcher = True
    return s


def guarda(ruta):
    """La foto con toda su luz, en un PNG de 16 bits: lo que pasa de blanco se estira de regreso en hojas.py."""
    import cv2
    luz = retrata()
    luz = np.concatenate([encoge_luz(luz[..., :3]), np.clip(luz[..., 3:], 0, 1)], -1)
    cv2.imwrite(str(ruta), (luz[..., [2, 1, 0, 3]] * 65535 + 0.5).astype(np.uint16))


def en_foto(M, puntos, ancho, alto):
    """Dónde caen esos puntos en la foto, en puntos de pantalla."""
    sale = []
    for p in puntos:
        q = M @ Vector(p)
        sale.append([round(ancho / 2 + UNIDAD * q.dot(DERECHA), 2), round(alto - PISO - UNIDAD * q.dot(ARRIBA), 2)])
    return sale


def vela(lugar, radio, fuerza, color="#ffb45e"):
    l = bpy.data.lights.new("vela", "POINT")
    l.shadow_soft_size, l.energy, l.color = radio, fuerza, rgb(color)[:3]
    o = bpy.data.objects.new("vela", l)
    bpy.context.scene.collection.objects.link(o)
    o.location = lugar
    return o


def laton(nombre="laton", hexa="#e9bd72", aspera=(0.20, 0.34)):
    t = Tela(nombre)
    r = t.ruido(60, 5, 0.6)
    return t.listo(t.cuerpo(rgb(hexa), t.escala(r, (0.3, aspera[0]), (0.8, aspera[1])), 1.0, normal=t.relieve(r, 0.05, 0.002)))


def nogal(nombre="nogal", gira=(1, 1, 1), oscuro=1.0):
    """Nogal barnizado. La veta corre a lo largo de x."""
    t = Tela(nombre)
    v = t.lugar(None, gira)
    ancha = t.ruido(2.4, 6, 0.55, donde=t.lugar(v, (0.45, 5.0, 5.0)), tuerce=1.6)
    fina = t.ruido(9.0, 8, 0.7, donde=t.lugar(v, (0.5, 16, 16)))
    poro = t.escala(t.ruido(30.0, 3, 0.6, donde=t.lugar(v, (0.35, 9, 9))), (0.32, 0.5), (0.45, 1.0))
    c = t.mezcla(0.4, t.escala(ancha, (0.30, rgb("#3a1a0a", oscuro)), (0.52, rgb("#7b421f", oscuro)), (0.72, rgb("#b06d38", oscuro))),
                 t.escala(fina, (0.3, rgb("#40200f", oscuro)), (0.7, rgb("#ad6c3a", oscuro))))
    c = t.mezcla(1.0, c, poro, "MULTIPLY")
    return t.listo(t.cuerpo(c, 0.32, normal=t.relieve(fina, 0.10, 0.006), Coat_Weight=0.55, Coat_Roughness=0.08))


__all__ = [n for n in dir() if not n.startswith("_")]
