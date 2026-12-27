"""La libreta de tropiezos: lo que les estorbó a tus agentes, apuntado por ellos.

Cuando a un agente le falta un programa, algo falla sin decir por qué o no entiende su cabina, lo escribe aquí con
«tropiezo» (cabina_mcp.py) y sigue con lo suyo. Tú la lees en la torre o con «andromeda cabina libreta», y así sabes
qué arreglar. No sale del equipo: si quieres contárselo a alguien, la copias tú.

    ~/.local/share/andromeda/tropiezos.json

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import time

from . import cabinas, comun
from .comun import en_un_renglon, t

LARGO = 300                               # letras en cada parte de una nota
HOJAS = 200                               # notas que caben: la más vieja se va
DE_FABRICA = {"numero": 0, "cuando": 0.0, "cabina": "", "titulo": "", "color": "", "agente": "", "que": "", "ayudaria": "", "veces": 1, "visto": False}


def ruta():
    return comun.carpeta_datos() / "tropiezos.json"


def _leer():
    datos = comun.leer_json(ruta())
    datos = datos if isinstance(datos, dict) else {}
    guardadas = datos.get("notas")
    notas = [{**DE_FABRICA, **{k: v for k, v in n.items() if k in DE_FABRICA and isinstance(v, str) == isinstance(DE_FABRICA[k], str)}}
             for n in (guardadas if isinstance(guardadas, list) else []) if isinstance(n, dict) and isinstance(n.get("numero"), int) and n.get("que")]
    siguiente = datos.get("siguiente")
    return {"siguiente": max([siguiente if isinstance(siguiente, int) else 1, *(n["numero"] + 1 for n in notas)]), "notas": notas}


def _abierta():
    return comun.json_a_solas(ruta(), _leer)


def apuntar(cabina, que, ayudaria="", agente=""):
    """Una nota más. La misma otra vez no se repite: se cuenta cuántas van."""
    que, ayudaria = en_un_renglon(que, LARGO), en_un_renglon(ayudaria, LARGO)
    if not que:
        raise ValueError(t("falta decir qué pasó", "what happened is missing"))
    conf = cabinas.leer(cabina) or {"titulo": cabina, "color": ""}
    with _abierta() as datos:
        nota = next((n for n in datos["notas"] if n["cabina"] == cabina and n["que"].casefold() == que.casefold()), None)
        if nota:
            datos["notas"].remove(nota)          # va al final, con las recientes
            nota.update(cuando=time.time(), veces=nota["veces"] + 1, visto=False, ayudaria=ayudaria or nota["ayudaria"])
        else:
            nota = {**DE_FABRICA, "numero": datos["siguiente"], "cuando": time.time(), "cabina": cabina, "titulo": conf["titulo"], "color": conf["color"],
                    "agente": en_un_renglon(agente, 60), "que": que, "ayudaria": ayudaria}
            datos["siguiente"] += 1
        datos["notas"].append(nota)
        del datos["notas"][:-HOJAS]
    return nota


def lista():
    """Las notas, de la más vieja a la más nueva."""
    return _leer()["notas"]


def cuenta():
    """Cuántas hay y cuántas no has visto, para la tapa."""
    notas = lista()
    return {"hay": len(notas), "nuevas": sum(not n["visto"] for n in notas)}


def leer():
    """Las notas; desde ahora, vistas. Las que eran nuevas todavía lo dicen en lo que contesta."""
    with _abierta() as datos:
        notas = [dict(n) for n in datos["notas"]]
        for n in datos["notas"]:
            n["visto"] = True
    return notas


def borrar(numero=None):
    """Una nota, o todas. Contesta cuántas se fueron."""
    with _abierta() as datos:
        antes = len(datos["notas"])
        datos["notas"] = [n for n in datos["notas"] if numero is not None and n["numero"] != int(numero)]
        cuantas = antes - len(datos["notas"])
    if numero is not None and not cuantas:
        raise cabinas.Fallo(f"No hay una nota {int(numero)} en la libreta.", f"There is no note {int(numero)} in the notebook.", "no-existe")
    return cuantas


def en_texto(notas):
    """Para llevársela: a un chat, a un correo o a quien arregle esto."""
    return "\n".join(f"- {comun.fecha(n['cuando'])} · {n['titulo']}{' · ' + n['agente'] if n['agente'] else ''}{' · ×' + str(n['veces']) if n['veces'] > 1 else ''}: {n['que']}"
                     + (f" → {n['ayudaria']}" if n["ayudaria"] else "") for n in notas)
