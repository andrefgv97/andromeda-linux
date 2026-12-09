"""Ayudas compartidas: poses por ejes del mundo, render de vistas."""

import math

import bpy  # noqa: F401
from mathutils import Quaternion, Vector


def preparar_huesos(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'


def q_mundo(pb, eje, grados):
    """Cuaternión local del hueso que gira `grados` alrededor de `eje` (en el espacio
    del esqueleto en reposo)."""
    m = pb.bone.matrix_local.to_3x3()
    eje_local = (m.inverted() @ Vector(eje)).normalized()
    return Quaternion(eje_local, math.radians(grados))


def girar(pb, *giros):
    """giros: (eje, grados), aplicados en orden."""
    q = Quaternion()
    for eje, grados in giros:
        q = q_mundo(pb, eje, grados) @ q
    pb.rotation_quaternion = q


def mover_mundo(pb, delta):
    """Traslación en el espacio del esqueleto convertida al espacio local del hueso."""
    m = pb.bone.matrix_local.to_3x3()
    pb.location = m.inverted() @ Vector(delta)


def escena_render(res=(640, 640), fondo=(0.16, 0.15, 0.24)):
    esc = bpy.context.scene
    esc.render.engine = 'BLENDER_WORKBENCH'
    esc.display.shading.light = 'STUDIO'
    esc.display.shading.color_type = 'TEXTURE'
    esc.display.shading.show_shadows = True
    esc.display.shading.show_cavity = True
    esc.render.resolution_x, esc.render.resolution_y = res
    esc.render.film_transparent = False
    esc.display.shading.background_type = 'VIEWPORT' if hasattr(esc.display.shading, "background_type") else None
    if esc.world is None:
        esc.world = bpy.data.worlds.new("mundo")
    esc.world.color = fondo
    return esc


def camara(nombre="cam", ortho=1.3):
    esc = bpy.context.scene
    cam = bpy.data.objects.get(nombre)
    if cam is None:
        cam = bpy.data.objects.new(nombre, bpy.data.cameras.new(nombre))
        esc.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = ortho
    esc.camera = cam
    return cam


def apuntar(cam, desde, hacia):
    cam.location = Vector(desde)
    cam.rotation_euler = (Vector(hacia) - cam.location).to_track_quat('-Z', 'Y').to_euler()
