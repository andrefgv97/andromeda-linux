"""Las animaciones de Sudo, calculadas cuadro por cuadro (30 por segundo).

Cada animación es una acción del esqueleto; las que se repiten empiezan y terminan
igual. Se calculan con funciones del tiempo (ondas y curvas suaves), no a mano, así
que se pueden afinar cambiando números.

    python animar.py -- <con-esqueleto.blend> <animado.blend>
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from mathutils import Quaternion, Vector  # noqa: E402

from comun import q_mundo  # noqa: E402

FPS = 30
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
PI2 = 2 * math.pi


def suave(t):
    """De 0 a 1 con arranque y llegada suaves."""
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def tramo(f, a, b):
    return suave((f - a) / (b - a)) if b > a else float(f >= b)


def mezcla(a, b, t):
    return a + (b - a) * t


class Pose:
    """La pose de un cuadro: giros por eje del mundo, traslaciones y escalas."""

    def __init__(self):
        self.giros = {}
        self.lugares = {}
        self.escalas = {}

    def girar(self, hueso, eje, grados):
        self.giros.setdefault(hueso, []).append((eje, grados))

    def aleta(self, lado, abajo, adelante=0.0, punta=0.0, giro=0.0):
        """abajo: grados bajo la horizontal (negativo, arriba); adelante: hacia la cara;
        punta: cuánto se dobla la punta hacia abajo; giro: torcer la aleta sobre su eje."""
        s = 1 if lado == "L" else -1
        self.girar(f"aleta.{lado}", (s, 0, 0), giro)
        self.girar(f"aleta.{lado}", Y, s * abajo)
        self.girar(f"aleta.{lado}", Z, -s * adelante)
        self.girar(f"aleta_punta.{lado}", Y, s * punta)

    def mover(self, hueso, delta):
        self.lugares[hueso] = Vector(delta)

    def escalar(self, hueso, vertical, ancho=None):
        if ancho is None:
            ancho = 1.0 / math.sqrt(vertical)  # conserva el volumen
        self.escalas[hueso] = Vector((ancho, vertical, ancho))


def aplicar(arm, pose, cuadro, anteriores):
    for pb in arm.pose.bones:
        q = Quaternion()
        for eje, grados in pose.giros.get(pb.name, []):
            q = q_mundo(pb, eje, grados) @ q
        previo = anteriores.get(pb.name)
        if previo is not None and previo.dot(q) < 0:
            q = -q
        anteriores[pb.name] = q.copy()
        pb.rotation_quaternion = q
        delta = pose.lugares.get(pb.name)
        if delta is not None:
            m = pb.bone.matrix_local.to_3x3()
            pb.location = m.inverted() @ delta
        else:
            pb.location = (0, 0, 0)
        pb.scale = pose.escalas.get(pb.name, Vector((1, 1, 1)))
        pb.keyframe_insert("rotation_quaternion", frame=cuadro)
        pb.keyframe_insert("location", frame=cuadro)
        pb.keyframe_insert("scale", frame=cuadro)


# --- La pose de descanso y las animaciones ---------------------------------------

def descanso(p, abajo=60.0):
    p.aleta("L", abajo, punta=8)
    p.aleta("R", abajo, punta=8)


def reposo(f, n):
    """Respira, se mece un poco, la cabeza mira alrededor y la cresta tiembla."""
    p = Pose()
    t = f / n
    r = math.sin(PI2 * t)
    p.escalar("torso", 1 + 0.02 * r, 1 - 0.008 * r)
    p.girar("pecho", X, -2 * r)
    p.girar("cuerpo", Y, 1.6 * math.sin(PI2 * t + 0.5))
    p.girar("cabeza", Y, 3 * math.sin(PI2 * t + 1.2))
    p.girar("cabeza", Z, 6 * math.sin(PI2 * t + 0.3))
    p.girar("cabeza", X, 2 * math.sin(2 * PI2 * t))
    p.girar("cresta", X, -7 * math.sin(PI2 * t + 0.2))
    p.girar("cresta", Y, 5 * math.sin(PI2 * t + 1.7))
    for lado, fase in (("L", 0.0), ("R", 0.9)):
        p.aleta(lado, 60 + 4 * math.sin(PI2 * t + fase), punta=8 + 4 * math.sin(PI2 * t + fase + 0.7))
    return p


def caminar(f, n):
    """El paso de pingüino: se mece sobre el pie que apoya y levanta el otro."""
    p = Pose()
    fase = PI2 * f / n
    s = math.sin(fase)
    lean = 9 * s
    p.girar("cuerpo", Y, lean)
    p.girar("cuerpo", Z, 5 * math.cos(fase))
    # Al mecerse, el pie de apoyo bajaría: el cuerpo sube lo mismo.
    p.mover("raiz", (0, 0, 0.14 * math.sin(math.radians(abs(lean)))))
    p.girar("cabeza", Y, -6 * s)
    p.girar("cabeza", X, 2.5 * math.cos(2 * fase))
    p.girar("cresta", X, -8 * math.sin(2 * fase + 0.6))
    for lado, signo in (("L", 1), ("R", -1)):
        # El pie levantado es el del lado contrario a donde se inclina.
        alto = max(0.0, -signo * s)
        p.girar(f"pierna.{lado}", Y, -lean * 0.4)
        p.girar(f"pierna.{lado}", X, -16 * alto)
        p.girar(f"pie.{lado}", Y, -lean * 0.6)
        p.girar(f"pie.{lado}", X, 10 * alto)
        p.aleta(lado, 42 - signo * 10 * s, adelante=6 * math.cos(fase) * signo, punta=12)
    return p


def saludo(f, n):
    """Levanta la aleta derecha y saluda tres veces."""
    p = Pose()
    subir = tramo(f, 0, 12) * (1 - tramo(f, n - 16, n - 2))
    ola = math.sin(PI2 * (f - 12) / 14) if 12 <= f <= n - 16 else 0.0
    p.aleta("L", 60, punta=8)
    # Arriba y hacia el frente, para que se vea desde la cara; la aleta va de un lado a
    # otro y la punta se dobla al ritmo.
    p.aleta("R", mezcla(60, -52, subir) + 16 * ola * subir, adelante=mezcla(0, 26, subir),
            punta=mezcla(8, 14, subir) + 20 * ola * subir, giro=-25 * subir)
    p.girar("cuerpo", Y, -4 * subir)
    p.girar("cabeza", Y, -7 * subir + 2 * ola * subir)
    p.girar("cabeza", Z, -10 * subir)
    p.girar("cabeza", X, 4 * subir)
    p.girar("cresta", X, -10 * math.sin(PI2 * f / 14 + 0.5) * subir)
    # Un saltito de gusto al empezar.
    brinco = math.sin(math.pi * min(1.0, max(0.0, (f - 4) / 10))) if 4 <= f <= 14 else 0.0
    p.mover("raiz", (0, 0, 0.035 * brinco))
    return p


def saltar(f, n):
    """Se agacha, salta con las aletas arriba, cae y rebota."""
    p = Pose()
    agacha = tramo(f, 0, 9) * (1 - tramo(f, 9, 13))
    aire0, aire1 = 12, 32
    if aire0 <= f <= aire1:
        u = (f - aire0) / (aire1 - aire0)
        altura = 4 * u * (1 - u) * 0.30
    else:
        altura = 0.0
    caida = tramo(f, 31, 34) * (1 - tramo(f, 34, 42))
    p.mover("raiz", (0, 0, altura - 0.045 * agacha - 0.035 * caida))
    estirar = (tramo(f, 11, 14) * (1 - tramo(f, 16, 24)))
    vertical = 1 - 0.12 * agacha + 0.12 * estirar - 0.10 * caida
    p.escalar("cuerpo", vertical)
    arriba = tramo(f, 11, 15) * (1 - tramo(f, 30, 38))
    aleteo = math.sin(PI2 * (f - 15) / 6) if 15 <= f <= 30 else 0.0
    for lado in ("L", "R"):
        p.aleta(lado, mezcla(mezcla(60, 78, agacha), -55 + 12 * aleteo, arriba), adelante=-12 * agacha,
                punta=8 + 10 * arriba)
        p.girar(f"pie.{lado}", X, 22 * tramo(f, 13, 18) * (1 - tramo(f, 28, 32)))
        p.girar(f"pierna.{lado}", X, 8 * tramo(f, 13, 18) * (1 - tramo(f, 28, 32)))
    p.girar("cabeza", X, 10 * arriba - 8 * caida)
    p.girar("cresta", X, -18 * math.sin(PI2 * f / 12) * (arriba + caida))
    return p


def bailar(f, n):
    """A 120 por minuto: rebota en cada tiempo, se mece cada dos y sube una aleta
    y luego la otra."""
    p = Pose()
    golpe = PI2 * f / 15
    mece = PI2 * f / 30
    rebote = (1 - math.cos(golpe)) / 2
    p.mover("raiz", (0, 0, -0.028 * rebote))
    p.escalar("cuerpo", 1 - 0.06 * rebote)
    p.girar("cuerpo", Y, 8 * math.sin(mece))
    p.girar("cuerpo", Z, 7 * math.sin(mece + 0.8))
    p.girar("cabeza", X, 7 * math.sin(golpe))
    p.girar("cabeza", Y, -5 * math.sin(mece))
    p.girar("cresta", X, -14 * math.sin(golpe + 0.9))
    for lado, signo in (("L", 1), ("R", -1)):
        sube = max(0.0, signo * math.sin(mece))
        p.aleta(lado, 58 - 95 * sube, adelante=10 * sube, punta=8 + 25 * sube * (0.5 + 0.5 * math.sin(golpe * 2)))
        p.girar(f"pierna.{lado}", X, -10 * max(0.0, -signo * math.sin(mece)))
        p.girar(f"pie.{lado}", X, 8 * max(0.0, -signo * math.sin(mece)))
    return p


def volar(f, n):
    """En el aire, aleteando rápido; los pies cuelgan."""
    p = Pose()
    aleteo = math.sin(PI2 * f / 8)
    p.mover("raiz", (0, 0, 0.35 + 0.03 * math.sin(PI2 * f / n * 2)))
    p.girar("cuerpo", X, 8)
    p.girar("cabeza", X, -6)
    for lado in ("L", "R"):
        p.aleta(lado, -10 + 45 * aleteo, adelante=6, punta=10 - 25 * aleteo)
        p.girar(f"pie.{lado}", X, 30)
        p.girar(f"pierna.{lado}", X, 12)
    p.girar("cresta", X, -12 * math.sin(PI2 * f / 8 + 1.2))
    return p


def despegue(f, n):
    """Se agacha, salta y sube aleteando hasta perderse de vista."""
    p = Pose()
    agacha = tramo(f, 0, 12) * (1 - tramo(f, 12, 16))
    sube = max(0.0, (f - 14) / (n - 14))
    altura = 1.8 * sube ** 1.6 + 0.1 * tramo(f, 14, 22)
    p.mover("raiz", (0, 0, altura - 0.05 * agacha))
    p.escalar("cuerpo", 1 - 0.12 * agacha + 0.08 * tramo(f, 14, 18) * (1 - tramo(f, 18, 26)))
    aleteo = math.sin(PI2 * (f - 16) / 7) if f >= 16 else 0.0
    vuelo = tramo(f, 14, 20)
    for lado in ("L", "R"):
        p.aleta(lado, mezcla(mezcla(60, 80, agacha), -10 + 45 * aleteo, vuelo), adelante=6 * vuelo,
                punta=mezcla(8, 10 - 25 * aleteo, vuelo))
        p.girar(f"pie.{lado}", X, 30 * vuelo)
        p.girar(f"pierna.{lado}", X, 12 * vuelo)
    p.girar("cuerpo", X, 8 * vuelo)
    p.girar("cabeza", X, -10 * vuelo + 6 * agacha)
    p.girar("cresta", X, -14 * math.sin(PI2 * f / 7 + 1.2) * vuelo)
    return p


ANIMACIONES = [
    # nombre, función, cuadros, se repite
    ("reposo", reposo, 72, True),
    ("caminar", caminar, 32, True),
    ("saludo", saludo, 72, True),
    ("saltar", saltar, 48, True),
    ("bailar", bailar, 60, True),
    ("volar", volar, 32, True),
    ("despegue", despegue, 90, False),
]


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    origen, salida = args[0], args[1]
    bpy.ops.wm.open_mainfile(filepath=origen)
    esc = bpy.context.scene
    esc.render.fps = FPS
    arm = bpy.data.objects["Esqueleto"]
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    arm.animation_data_create()
    for nombre, funcion, n, repite in ANIMACIONES:
        accion = bpy.data.actions.new(nombre)
        accion.use_fake_user = True
        arm.animation_data.action = accion
        anteriores = {}
        ultimo = n if repite else n - 1
        for f in range(0, ultimo + 1):
            # En las que se repiten, el último cuadro es igual al primero.
            pose = funcion(f % n if repite else f, n)
            aplicar(arm, pose, f + 1, anteriores)
        for curva in _curvas(accion):
            for k in curva.keyframe_points:
                k.interpolation = 'LINEAR'
        accion.use_frame_range = True
        accion.frame_start, accion.frame_end = 1, ultimo + 1
        accion.use_cyclic = repite
        print(nombre, n, "cuadros")
    arm.animation_data.action = bpy.data.actions["reposo"]
    esc.frame_start, esc.frame_end = 1, 73
    bpy.ops.wm.save_as_mainfile(filepath=salida)
    print("guardado")


def _curvas(accion):
    # Acciones con capas (Blender 4.4+): las curvas viven en los canales de cada ranura.
    if hasattr(accion, "fcurves") and len(getattr(accion, "fcurves", [])):
        return list(accion.fcurves)
    curvas = []
    for capa in accion.layers:
        for tira in capa.strips:
            for bolsa in tira.channelbags:
                curvas.extend(bolsa.fcurves)
    return curvas


if __name__ == "__main__":
    main()
