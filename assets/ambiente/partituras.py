"""Lo que suena en cada tema: su ambiente y su pieza. Las notas van en MIDI; los tiempos de la música, en pulsos.

Cada pieza es una vuelta de acordes. Para cada acorde se escribe el bajo (b), el colchón (c), con qué notas se
arpegia (a) y con cuáles se canta (m). Quien la toca (andromeda/ambiente.py) escoge en cada vuelta qué voces entran
y qué frase va, así que no se oye dos veces igual; pero todo lo que puede sonar junto, está escrito para sonar junto.

Los decibeles de una cama o de un suceso son contra lo normal de su lugar; los de una voz, contra las demás. En
«vueltas» va quién toca en cada una; «canta@2» entra en el tercer acorde. «suelta» es cuándo cae el apagador sobre
la cuerda, como al cambiar de pedal: sin eso, los acordes se encimarían.

El tono de cada pieza es el de los avisos de su tema (CASA, en andromeda/sonidos.py): un correo que llega cae en la
armonía.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

# Frases: (en qué pulso, cuál de las notas de «m» contando desde abajo, qué tan fuerte)
LENTAS = [
    [(1, 3, .8), (3, 4, .7), (6, 2, .6)],
    [(2, 5, .7), (4, 4, .8), (5, 3, .6), (8, 2, .5)],
    [(1, 1, .6), (2, 3, .7), (4, 5, .8), (7, 4, .55)],
    [(3, 6, .6), (6, 5, .7), (9, 3, .5)],
    [(2, 2, .7), (7, 4, .6)],
    [(4, 5, .55)],
    [(1, 4, .7), (1.5, 5, .55), (4, 3, .75), (8, 1, .5)],
]
CORTAS = [
    [(0, 2, .7), (1, 3, .6), (2, 5, .8), (4, 4, .6)],
    [(1, 4, .8), (2, 3, .6), (3, 2, .6), (5, 3, .7)],
    [(0, 5, .8), (1.5, 4, .6), (3, 3, .7)],
    [(2, 1, .6), (3, 2, .7), (4, 4, .8), (6, 3, .55)],
    [(1, 6, .6), (3, 4, .7)],
    [(0, 3, .7), (0.5, 4, .55), (1, 5, .7), (3, 3, .6), (5, 2, .5)],
    [(3, 5, .6)],
]

# Quien toca también apaga. Al pisar una nota, el dedo levanta la que venía sonando a esta distancia o menos (en
# semitonos; con 0, solo ella misma) y tarda esto en irse. El que hace el bajo canta una sola a la vez, y los de PEDAL lo
# cambian con cada acorde: al tocar en el nuevo, se va todo lo del anterior.
MANO = {
    "piano": (2, .35), "guitarra": (2, .25), "arpa": (1, .5), "salterio": (1, .5), "celesta": (1, .5), "vibrafono": (1, .6), "rhodes": (0, .4),
    "cajita": (1, .6), "campana": (1, .9), "copa": (1, .9), "titilan": (1, .6), "grave": (1, 1.6), "cuerdas": (1, 1.6),
}
PEDAL = {"rhodes", "vibrafono"}

PIEZAS = {
    "cosmico": {
        "lugar": {"es": "Espacio abierto", "en": "Open space"},
        "nombre": {"es": "Deriva", "en": "Drift"},
        "camas": [{"cama": "espacio", "db": 0}],
        "sucesos": [{"que": "silbador", "cuantos": 5, "cada": [35, 110], "db": [-7, 0]}, {"que": "pulsar", "cuantos": 3, "cada": [120, 320], "db": [-8, -2]}],
        "musica": {
            "pulso": 40, "compas": 12, "cuarto": [3101, 6.5, 0.50, 1.15, 0.05, 0.0, 1.15, 0.12], "mezcla": 0.62,
            "voces": {"bajo": ["grave", -11, {"dura": 20}], "colchon": ["coro", -7, {"dura": 23}], "canta": ["campana", -4, {}], "arpegio": ["titilan", -16, {}]},
            "acordes": [
                {"b": 33, "c": [45, 52, 59, 61], "a": [57, 64, 71], "m": [64, 69, 71, 73, 76, 81, 83]},
                {"b": 30, "c": [49, 52, 57, 59], "a": [54, 61, 69], "m": [61, 66, 69, 71, 73, 76, 81]},
                {"b": 38, "c": [45, 54, 61, 64], "a": [57, 66, 69], "m": [66, 69, 73, 76, 78, 81, 85]},
                {"b": 35, "c": [45, 50, 54, 64], "a": [59, 62, 66], "m": [62, 66, 69, 71, 74, 76, 81]},
                {"b": 37, "c": [52, 57, 59, 64], "a": [61, 64, 69], "m": [64, 69, 71, 73, 76, 81, 88]},
                {"b": 38, "c": [54, 57, 61, 64], "a": [57, 66, 69], "m": [66, 69, 73, 76, 78, 81, 85]},
                {"b": 30, "c": [49, 52, 57, 59], "a": [54, 64, 69], "m": [61, 66, 69, 71, 76, 78, 81]},
                {"b": 28, "c": [47, 52, 57, 66], "a": [59, 64, 71], "m": [64, 66, 71, 76, 78, 83, 88]},
            ],
            "vueltas": [["colchon", "bajo@1", "canta@2"], ["bajo", "colchon", "canta", "arpegio@4"], ["colchon", "arpegio", "canta@3"], ["bajo", "colchon", "canta@1"]],
            "frases": LENTAS, "figura": [(0, 0, .8), (4, 1, .6), (8, 2, .7)], "canta": 0.78, "descanso": [6, 15],
        },
    },
    "consola": {
        "lugar": {"es": "Cuarto de máquinas", "en": "Engine room"},
        "nombre": {"es": "Núcleo", "en": "Core"},
        "camas": [{"cama": "maquinas", "db": 0}],
        "sucesos": [{"que": "relevador", "cuantos": 6, "cada": [18, 75], "db": [-15, -8]}, {"que": "gota_verde", "cuantos": 4, "cada": [25, 90], "db": [-9, -2]}],
        "musica": {
            "pulso": 48, "compas": 12, "cuarto": [3201, 4.2, 0.35, 1.2, 0.03, 0.05, 1.1, 0.05], "mezcla": 0.45,
            "voces": {"bajo": ["grave", -9, {"dura": 17}], "colchon": ["analogico", -8, {"dura": 20.5}], "arpegio": ["titilan", -9, {}], "canta": ["copa", -10, {"dura": 9}]},
            "acordes": [
                {"b": 33, "c": [45, 52, 59], "a": [57, 64, 71, 76], "m": [69, 71, 76, 78, 81]},
                {"b": 31, "c": [50, 57, 59], "a": [55, 62, 69, 74], "m": [67, 69, 74, 76, 79]},
                {"b": 38, "c": [45, 52, 57], "a": [57, 62, 64, 69], "m": [66, 69, 71, 74, 76]},
                {"b": 28, "c": [47, 55, 66], "a": [59, 62, 66, 71], "m": [66, 71, 74, 76, 78]},
                {"b": 33, "c": [45, 52, 62], "a": [57, 62, 64, 71], "m": [69, 71, 74, 76, 81]},
                {"b": 35, "c": [50, 54, 57], "a": [59, 62, 66, 73], "m": [66, 69, 71, 73, 78]},
                {"b": 31, "c": [50, 57, 59], "a": [55, 62, 66, 69], "m": [66, 69, 71, 74, 78]},
                {"b": 28, "c": [45, 52, 59], "a": [57, 59, 64, 69], "m": [64, 69, 71, 76, 81]},
            ],
            "vueltas": [["colchon", "bajo@1", "arpegio@2", "canta@4"], ["bajo", "colchon", "arpegio", "canta@2"], ["colchon", "canta"], ["bajo", "arpegio", "colchon@4"]],
            "frases": [[(2, 2, .7), (7, 3, .6)], [(1, 4, .6), (6, 1, .7)], [(4, 3, .6)], [(0, 0, .6), (5, 2, .7), (9, 4, .5)]],
            "figura": [(0, 0, .9), (3, 1, .7), (6, 2, .8), (9, 3, .6)], "canta": 0.6, "descanso": [6, 14],
        },
    },
    "cristal": {
        "lugar": {"es": "Un arroyo entre piedras", "en": "A brook between stones"},
        "nombre": {"es": "Vidrio", "en": "Glass"},
        "camas": [{"cama": "arroyo", "salta": True, "db": 0}, {"cama": "grillos", "salta": True, "db": -5, "cuando": "noche"}],
        "sucesos": [{"que": "movil", "cuantos": 6, "cada": [22, 80], "db": [-9, -2]}, {"que": "zorzal", "cuantos": 5, "cada": [14, 50], "db": [-5, 3], "cuando": "dia"}],
        "musica": {
            "pulso": 52, "compas": 12, "cuarto": [3301, 3.6, 0.65, 0.95, 0.03, 0.08, 1.1, 0.03], "mezcla": 0.45,
            "voces": {"bajo": ["grave", -13, {"dura": 16}], "colchon": ["copa", -11, {"dura": 21}], "arpegio": ["celesta", -10, {}], "canta": ["celesta", -5, {}]},
            "acordes": [
                {"b": 36, "c": [55, 64, 71, 74], "a": [60, 64, 67, 71, 74, 79], "m": [67, 69, 71, 74, 76, 79, 83]},
                {"b": 33, "c": [52, 60, 67, 71], "a": [57, 60, 64, 67, 71, 76], "m": [64, 67, 69, 71, 76, 79, 83]},
                {"b": 41, "c": [57, 60, 64, 67], "a": [60, 64, 69, 72, 76, 79], "m": [67, 69, 72, 76, 79, 81, 84]},
                {"b": 31, "c": [55, 59, 62, 69], "a": [59, 62, 67, 69, 74, 79], "m": [62, 67, 69, 71, 74, 79, 83]},
                {"b": 40, "c": [55, 59, 62, 67], "a": [59, 64, 67, 71, 74, 79], "m": [64, 67, 71, 74, 76, 79, 83]},
                {"b": 41, "c": [57, 64, 67, 72], "a": [60, 64, 69, 72, 76, 81], "m": [67, 69, 72, 76, 79, 81, 84]},
                {"b": 38, "c": [53, 57, 62, 69], "a": [57, 62, 65, 69, 74, 77], "m": [62, 65, 69, 72, 74, 77, 81]},
                {"b": 31, "c": [55, 60, 62, 69], "a": [60, 62, 67, 72, 74, 79], "m": [62, 67, 69, 72, 74, 79, 84]},
            ],
            "vueltas": [["colchon", "bajo@1", "canta@1"], ["colchon", "arpegio", "canta@4"], ["bajo", "colchon", "canta"], ["bajo", "colchon", "arpegio@2"]],
            "frases": LENTAS + CORTAS[:3], "figura": [(0, 0, .6), (1, 1, .55), (2, 2, .6), (3, 3, .65), (4, 4, .7), (5, 5, .6), (8, 3, .45)], "canta": 0.75, "descanso": [5, 12],
        },
    },
    "lino": {
        "lugar": {"es": "Lluvia en la ventana", "en": "Rain on the window"},
        "nombre": {"es": "Siesta", "en": "Siesta"},
        "camas": [{"cama": "lluvia", "salta": True, "db": 0}, {"cama": "aguja", "db": -27, "con": "musica"}],
        "sucesos": [{"que": "trueno", "cuantos": 4, "cada": [90, 260], "db": [-7, -1]}],
        "musica": {
            "pulso": 56, "compas": 8, "cuarto": [3401, 1.3, 0.40, 1.1, 0.012, 0.35, 1.0, 0.0], "mezcla": 0.24,
            "voces": {"bajo": ["guitarra", -5, {}], "arpegio": ["guitarra", -9, {}], "canta": ["guitarra", -4, {}], "colchon": ["cuerdas", -21, {"dura": 11.5}]},
            "acordes": [
                {"b": 41, "c": [53, 57, 64], "a": [53, 57, 60, 64], "m": [60, 64, 67, 69, 72, 76, 79]},
                {"b": 38, "c": [53, 57, 60], "a": [50, 57, 60, 65], "m": [57, 60, 62, 65, 69, 72, 74]},
                {"b": 46, "c": [53, 62, 69], "a": [53, 58, 62, 69], "m": [58, 62, 65, 67, 69, 74, 77]},
                {"b": 36, "c": [55, 58, 65], "a": [55, 58, 62, 65], "m": [60, 62, 65, 67, 70, 72, 74]},
                {"b": 45, "c": [52, 55, 60], "a": [52, 57, 60, 67], "m": [60, 64, 67, 69, 72, 76, 79]},
                {"b": 38, "c": [53, 57, 60], "a": [50, 57, 60, 65], "m": [57, 62, 65, 67, 69, 72, 77]},
                {"b": 43, "c": [53, 58, 62], "a": [50, 58, 62, 65], "m": [58, 62, 65, 67, 70, 74, 77]},
                {"b": 36, "c": [55, 58, 64], "a": [52, 58, 60, 67], "m": [60, 62, 64, 67, 70, 72, 76]},
            ],
            "vueltas": [["bajo", "arpegio", "canta@2"], ["bajo", "arpegio", "canta", "colchon@4"], ["bajo", "arpegio", "colchon", "canta@4"], ["bajo", "arpegio", "canta@1"]],
            "frases": CORTAS, "figura": [(1, 0, .55), (2, 1, .5), (3, 2, .6), (4, 3, .7), (5, 2, .5), (6, 1, .45)], "canta": 0.78, "descanso": [4, 11],
        },
    },
    "metal": {
        "lugar": {"es": "Taller de relojes", "en": "Clock workshop"},
        "nombre": {"es": "Turno de noche", "en": "Night shift"},
        "camas": [{"cama": "relojes", "db": 0}],
        "sucesos": [{"que": "cuerda_de_reloj", "cuantos": 3, "cada": [70, 220], "db": [-13, -7]}],
        "musica": {
            "pulso": 50, "compas": 8, "cuarto": [3501, 1.9, 0.38, 1.1, 0.016, 0.3, 1.0, 0.0], "mezcla": 0.28,
            "voces": {"bajo": ["grave", -14, {"dura": 11}], "acorde": ["rhodes", -9, {"dura": 9.5}], "canta": ["vibrafono", -7, {}]},
            "acordes": [
                {"b": 36, "c": [52, 55, 59, 62], "m": [59, 62, 64, 67, 71, 74, 76]},
                {"b": 33, "c": [55, 59, 60, 64], "m": [62, 64, 67, 69, 71, 74, 76]},
                {"b": 38, "c": [53, 57, 60, 64], "m": [60, 62, 67, 69, 72, 74, 76]},
                {"b": 31, "c": [53, 57, 60, 64], "m": [60, 62, 64, 67, 69, 74, 76]},
                {"b": 40, "c": [50, 55, 59, 62], "m": [59, 62, 64, 67, 71, 74, 79]},
                {"b": 41, "c": [52, 57, 60, 67], "m": [60, 64, 67, 69, 72, 76, 79]},
                {"b": 38, "c": [53, 57, 60, 67], "m": [60, 62, 65, 67, 69, 74, 77]},
                {"b": 31, "c": [53, 57, 62, 64], "m": [59, 62, 64, 67, 69, 74, 76]},
            ],
            "vueltas": [["acorde", "bajo@1", "canta@2"], ["bajo", "acorde", "canta"], ["acorde", "canta@1"], ["bajo", "acorde", "canta@3"]],
            "golpes": [[(0, None, .72), (4.5, [1, 3], .5)], [(0, None, .72)], [(0, None, .7), (3, [2, 3], .5), (5.5, [0, 1], .45)], [(0, [0, 1], .65), (1, [2, 3], .6)]],
            "frases": CORTAS + LENTAS[:2], "canta": 0.68, "descanso": [4, 11],
        },
    },
    "papel": {
        "lugar": {"es": "Junto a la chimenea", "en": "By the fireplace"},
        "nombre": {"es": "Vals de papel", "en": "Paper waltz"},
        "camas": [{"cama": "chimenea", "salta": True, "db": 0}],
        "sucesos": [{"que": "hoja", "cuantos": 5, "cada": [30, 110], "db": [-12, -5]}, {"que": "pluma", "cuantos": 4, "cada": [20, 80], "db": [-17, -10]}],
        "musica": {
            "pulso": 60, "compas": 3, "cuarto": [3601, 1.5, 0.42, 1.1, 0.014, 0.32, 1.0, 0.0], "mezcla": 0.26,
            "voces": {"canta": ["piano", -4, {}], "bajo": ["piano", -9, {"dura": 4.5, "suelta": 3.0}], "acorde": ["piano", -14, {"dura": 3, "suelta": 1.8}], "eco": ["cajita", -13, {}], "colchon": ["cuerdas", -17, {"dura": 15}]},
            # El mismo vals que escribe la pluma en su fondo animado (assets/fondos/partitura.py)
            "melodia": "VALS",
            "acordes": [
                {"b": 36, "c": [55, 59, 64], "p": [55, 64]}, {"b": 35, "c": [55, 59, 62]}, {"b": 33, "c": [55, 60, 64]}, {"b": 41, "c": [57, 60, 64]},
                {"b": 38, "c": [57, 60, 65], "p": [57, 62]}, {"b": 33, "c": [52, 57, 60]}, {"b": 31, "c": [53, 59, 62], "rubato": 1.08}, {"b": 36, "c": [52, 57, 60], "rubato": 1.16},
                {"b": 33, "c": [57, 60, 64], "p": [64, 67], "matiz": 1.5}, {"b": 40, "c": [55, 59, 62], "matiz": 1.5}, {"b": 41, "c": [57, 60, 64], "matiz": 1}, {"b": 43, "c": [55, 60, 62]},
                {"b": 40, "c": [55, 60, 64], "p": [55, 62]}, {"b": 41, "c": [57, 60, 65], "matiz": -0.5}, {"b": 31, "c": [53, 59, 62], "rubato": 1.12, "matiz": -1.5}, {"b": 36, "c": [52, 55, 60], "rubato": 1.3, "matiz": -2.5},
            ],
            "golpes": [[(1, None, .62), (2, None, .5)], [(1, None, .62), (2, None, .5)], [(1, None, .55)], [(1, [0, 1], .55), (2, [2], .5)]],
            "vueltas": [["canta", "bajo@4", "acorde@8"], ["canta", "bajo", "acorde", "colchon@8"], ["eco", "colchon", "bajo@8"], ["canta", "bajo", "acorde", "colchon"], ["canta", "colchon", "eco@8"]],
            "descanso": [4, 12],
        },
    },
    "mercury": {
        "lugar": {"es": "El laboratorio, de noche", "en": "The laboratory at night"},
        "nombre": {"es": "Opus nocturno", "en": "Night opus"},
        "camas": [{"cama": "alambique", "salta": True, "db": 0}, {"cama": "grillos", "salta": True, "db": -11, "cuando": "noche"}],
        "sucesos": [{"que": "vidrio", "cuantos": 6, "cada": [20, 85], "db": [-14, -6]}],
        "musica": {
            "pulso": 46, "compas": 12, "cuarto": [3701, 4.4, 0.42, 1.2, 0.035, 0.08, 1.1, 0.05], "mezcla": 0.46,
            "voces": {"bajo": ["cuerdas", -11, {"dura": 20.5}], "colchon": ["cuenco", -11, {"dura": 24}], "canta": ["salterio", -5, {}], "arpegio": ["salterio", -12, {}]},
            "acordes": [
                {"b": 35, "c": [54, 57, 62], "a": [47, 54, 59, 66], "m": [59, 62, 64, 66, 69, 71, 74]},
                {"b": 43, "c": [50, 59, 66], "a": [50, 55, 59, 66], "m": [59, 62, 66, 69, 71, 74, 78]},
                {"b": 42, "c": [50, 57, 62], "a": [50, 54, 57, 64], "m": [57, 62, 64, 66, 69, 74, 76]},
                {"b": 40, "c": [50, 55, 66], "a": [52, 55, 59, 62], "m": [59, 62, 64, 66, 71, 74, 76]},
                {"b": 42, "c": [52, 57, 61], "a": [49, 54, 57, 64], "m": [57, 61, 64, 66, 69, 73, 76]},
                {"b": 43, "c": [50, 57, 59], "a": [50, 55, 59, 62], "m": [59, 62, 66, 69, 71, 74, 78]},
                {"b": 38, "c": [50, 57, 64], "a": [50, 57, 62, 64], "m": [57, 62, 64, 66, 69, 74, 76]},
                {"b": 45, "c": [50, 52, 59], "a": [52, 57, 59, 62], "m": [59, 62, 64, 69, 71, 74, 76]},
            ],
            "vueltas": [["colchon", "bajo@1", "canta@2"], ["bajo", "colchon", "arpegio", "canta@3"], ["colchon", "canta"], ["bajo", "colchon", "canta@1", "arpegio@4"]],
            "frases": LENTAS + CORTAS[:2], "figura": [(0, 0, .7), (2, 1, .6), (4, 2, .6), (6, 3, .7), (9, 1, .45)], "canta": 0.72, "descanso": [6, 15],
        },
    },
    "mercuryclaro": {
        "lugar": {"es": "Un jardín de hierbas", "en": "A herb garden"},
        "nombre": {"es": "Rocío", "en": "Dew"},
        "camas": [{"cama": "brisa", "salta": True, "db": 0}, {"cama": "alambique", "salta": True, "db": -9}, {"cama": "grillos", "salta": True, "db": -8, "cuando": "noche"}],
        "sucesos": [{"que": "cenzontle", "cuantos": 5, "cada": [16, 60], "db": [-5, 2], "cuando": "dia"}, {"que": "gorrion", "cuantos": 5, "cada": [9, 34], "db": [-12, -3], "cuando": "dia"},
                    {"que": "huilota", "cuantos": 3, "cada": [35, 120], "db": [-8, -1], "cuando": "dia"}, {"que": "gota", "cuantos": 4, "cada": [30, 100], "db": [-15, -7]}],
        "musica": {
            "pulso": 58, "compas": 8, "cuarto": [3801, 2.4, 0.55, 1.0, 0.022, 0.16, 1.05, 0.0], "mezcla": 0.34,
            "voces": {"bajo": ["arpa", -6, {}], "arpegio": ["arpa", -10, {}], "canta": ["arpa", -5, {}], "colchon": ["flautas", -16, {"dura": 11.5}]},
            "acordes": [
                {"b": 43, "c": [62, 69, 71], "a": [50, 55, 59, 62, 69], "m": [62, 67, 69, 71, 74, 79, 81]},
                {"b": 40, "c": [62, 66, 71], "a": [52, 55, 59, 62, 66], "m": [62, 64, 66, 71, 74, 76, 78]},
                {"b": 48, "c": [64, 67, 71], "a": [55, 60, 64, 67, 71], "m": [62, 64, 67, 71, 74, 76, 79]},
                {"b": 38, "c": [62, 67, 71], "a": [50, 57, 62, 67, 71], "m": [62, 64, 67, 69, 74, 76, 81]},
                {"b": 47, "c": [62, 66, 69], "a": [54, 59, 62, 66, 69], "m": [62, 66, 69, 71, 74, 78, 81]},
                {"b": 48, "c": [62, 64, 71], "a": [55, 60, 62, 64, 71], "m": [62, 67, 71, 74, 76, 79, 83]},
                {"b": 45, "c": [60, 64, 67], "a": [52, 57, 60, 64, 67], "m": [64, 67, 69, 72, 76, 79, 81]},
                {"b": 38, "c": [60, 62, 69], "a": [50, 57, 60, 62, 66], "m": [62, 66, 69, 72, 74, 78, 81]},
            ],
            "vueltas": [["bajo", "arpegio", "canta@2"], ["bajo", "arpegio", "canta", "colchon@4"], ["colchon", "canta", "bajo@4"], ["bajo", "arpegio", "colchon", "canta@3"]],
            "frases": CORTAS, "figura": [(0.5, 0, .55), (1, 1, .5), (1.5, 2, .55), (2, 3, .6), (3, 4, .7), (5, 2, .45), (6, 1, .4)], "canta": 0.75, "descanso": [4, 11],
        },
    },
}
