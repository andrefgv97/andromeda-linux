"""Tomas: la cabina trabaja en una copia de tu carpeta, las veces que quieras, y te quedas con una.

Como en el estudio: se graban varias tomas de lo mismo y al final se circula la buena. Tu
carpeta no se toca hasta que eliges; las demás tomas se quedan ahí por si cambias de opinión.

    ~/.local/share/andromeda/cabinas/NOMBRE/tomas/2/toma.json      cuándo empezó y qué dice de ella el agente
                                                   /original.json  cómo estaba tu carpeta cuando empezó
                                                   /pasado.json    cómo iba la toma cuando la elegiste
                                                   /copia/CARPETA  la copia en la que trabaja
                                                   /foto.png       la pantalla de la cabina al terminarla

En btrfs (lo de fábrica en Andromeda) la copia es instantánea y solo ocupa lo que cambia.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import os
import re
import shutil
import stat
import subprocess
import time
from pathlib import Path

from . import cabinas, comun
from .cabinas import Fallo
from .comun import t


ESTANTE = t("Otras tomas", "Other takes")        # dónde ve el agente las demás, dentro de la cabina


def de_tomas(conf):
    """Las carpetas compartidas que se trabajan en tomas."""
    return [c for c in conf["carpetas"] if c["modo"] == "tomas"]


def carpeta(nombre, numero=""):
    return cabinas.carpeta(nombre) / "tomas" / str(numero)


def copia(nombre, numero, dentro):
    """Dónde está, en tu equipo, la copia de una carpeta en esa toma."""
    return carpeta(nombre, numero) / "copia" / dentro


def numeros(nombre):
    base = carpeta(nombre)
    return sorted(int(d.name) for d in base.iterdir() if d.name.isdigit() and (d / "toma.json").is_file()) if base.is_dir() else []


def leer(nombre, numero):
    datos = comun.leer_json(carpeta(nombre, numero) / "toma.json")
    if not isinstance(datos, dict):
        raise Fallo(f"No hay una toma {numero} en «{nombre}».", f"There is no take {numero} in “{nombre}”.", "no-existe")
    return datos


def _firmas(raiz):
    return {rel: cabinas._firma(s) for rel, s in cabinas._arbol(raiz).items()}


# ── Empezar una ──────────────────────────────────────────────────────────────
def empezar(conf, de=0):
    """La toma que sigue: copia nueva de tus carpetas, o de otra toma («de»). Devuelve su número y la deja puesta."""
    nombre, suyas = conf["nombre"], de_tomas(conf)
    if not suyas:
        raise Fallo("Esa cabina no trabaja en tomas.", "That booth does not work in takes.", "sin-tomas")
    if de:
        leer(nombre, de)
    numero = max([int(conf.get("tomas", 0)), *numeros(nombre)]) + 1
    base = carpeta(nombre)
    base.mkdir(parents=True, mode=0o700, exist_ok=True)
    armando = base / f".{numero}"
    shutil.rmtree(armando, ignore_errors=True)
    (armando / "copia").mkdir(parents=True)
    try:
        original = {}
        for c in suyas:
            origen = copia(nombre, de, c["dentro"]) if de else Path(c["ruta"])
            if not origen.is_dir():
                raise Fallo(f"No encuentro la carpeta «{c['dentro']}». Si está en un disco externo, conéctalo.",
                            f"I cannot find the folder “{c['dentro']}”. If it is on an external drive, plug it in.", "falta")
            if (origen.stat().st_dev != base.stat().st_dev or not cabinas._copia_instantanea(base)) and cabinas._pesa_mas_que(origen, cabinas.TOPE_ANTES):
                raise Fallo(f"«{c['dentro']}» es muy grande para copiarla en cada toma en este disco. Compártele solo la carpeta de la canción.",
                            f"“{c['dentro']}” is too big to copy for every take on this drive. Share only the folder of the song.", "grande")
            if not de:
                original[c["dentro"]] = _firmas(origen)            # antes de copiar: si cambias algo mientras, cuenta como tuyo
            cabinas._copiar_arbol(origen, armando / "copia" / c["dentro"])
        # Una toma que sale de otra se compara con lo mismo que la primera: así se sabe qué cambiaste tú desde entonces.
        comun.escribir_json(armando / "original.json", comun.leer_json(carpeta(nombre, de) / "original.json") if de else original)
        comun.escribir_json(armando / "toma.json", {"numero": numero, "empezo": time.time(), "de": de, "sobre": leer(nombre, de).get("sobre", 0) if de else conf.get("elegida", 0), "nota": ""})
        os.replace(armando, base / str(numero))
    except (subprocess.CalledProcessError, OSError) as e:
        raise Fallo("No pude copiar tu carpeta para la toma. Revisa que haya espacio en el disco.",
                    "I could not copy your folder for the take. Check that there is room on the drive.", "copiar") from e
    finally:
        shutil.rmtree(armando, ignore_errors=True)
    conf["toma"] = conf["tomas"] = numero
    cabinas.guardar(conf)
    return numero


def puesta(conf):
    """En cuál se trabaja ahora: la que se quedó a medias, o una nueva si aquella ya la elegiste (o la borraste)."""
    numero = conf.get("toma", 0)
    if numero not in numeros(conf["nombre"]) or numero == conf.get("elegida"):
        return empezar(conf)
    return numero


def anotar(nombre, numero, nota):
    """Qué tiene de distinto esa toma, en palabras de quien la hizo."""
    datos = leer(nombre, numero)
    datos["nota"] = " ".join(str(nota).split())[:300]
    comun.escribir_json(carpeta(nombre, numero) / "toma.json", datos)


def terminar(nombre, numero):
    datos = leer(nombre, numero)
    datos["termino"] = time.time()
    comun.escribir_json(carpeta(nombre, numero) / "toma.json", datos)


# ── Compararlas ──────────────────────────────────────────────────────────────
def _diferencias(copia_, firmas, tuya):
    """{ruta: «nuevo», «cambiado» o «borrado»}: en qué se aparta la toma de como estaba tu carpeta."""
    hoy, salida = cabinas._arbol(copia_), {}
    for rel, s in hoy.items():
        if rel not in firmas:
            salida[rel] = "nuevo"
        elif cabinas._firma(s) != firmas[rel]:
            try:                                  # se volvió a guardar igual que estaba: no es un cambio
                mia = os.lstat(os.path.join(tuya, rel))
                if cabinas._firma(mia) == firmas[rel] and cabinas._iguales(os.path.join(copia_, rel), s, os.path.join(tuya, rel), mia):
                    continue
            except OSError:
                pass
            salida[rel] = "cambiado"
    salida.update({rel: "borrado" for rel in firmas if rel not in hoy})
    return salida


def _por_nombre(cambio):
    """Como los ordena Dolphin: la pista 2 antes que la 10."""
    return [int(x) if x.isdigit() else x.casefold() for x in re.split(r"(\d+)", cambio[0])], cambio[0]


def _desde(conf, numero):
    """Desde dónde se cuenta lo que falta pasar a tu carpeta: como estaba al empezar la toma o, si ya la elegiste, como iba entonces."""
    donde = carpeta(conf["nombre"], numero)
    return numero == conf.get("elegida") and comun.leer_json(donde / "pasado.json") or comun.leer_json(donde / "original.json") or {}


def cambios(nombre, numero, faltan=False):
    """Lo que hizo una toma: [{"que", "carpeta", "ruta", "aqui", "tuya"}]. De una carpeta nueva basta con nombrarla a ella.

    «faltan»: solo lo que todavía no ha pasado a tu carpeta."""
    conf, salida = cabinas.existe(nombre), []
    leer(nombre, numero)
    original = _desde(conf, numero) if faltan else comun.leer_json(carpeta(nombre, numero) / "original.json") or {}
    for c in de_tomas(conf):
        aqui = copia(nombre, numero, c["dentro"])
        if not aqui.is_dir():
            continue
        dif = _diferencias(aqui, original.get(c["dentro"], {}), c["ruta"])
        salida += [{"que": que, "carpeta": c["dentro"], "ruta": rel, "aqui": str(aqui / rel) if que != "borrado" else "", "tuya": os.path.join(c["ruta"], rel) if os.path.lexists(os.path.join(c["ruta"], rel)) else ""}
                   for rel, que in sorted(dif.items(), key=_por_nombre) if que == "cambiado" or dif.get(os.path.dirname(rel)) != que]
    return salida


def lista(nombre):
    """Todas, de la primera a la última: {"numero", "nota", "empezo", "cambios": cuántos, "faltan": cuántos no han pasado a tu carpeta, "actual", "elegida", "foto"}."""
    conf, salida = cabinas.existe(nombre), []
    for n in numeros(nombre):
        datos, foto, elegida, hechos = leer(nombre, n), carpeta(nombre, n) / "foto.png", n == conf.get("elegida"), len(cambios(nombre, n))
        salida.append({**datos, "cambios": hechos, "faltan": len(cambios(nombre, n, faltan=True)) if elegida else hechos, "actual": n == conf.get("toma"), "elegida": elegida,
                       "foto": str(foto) if foto.is_file() else ""})
    return salida


# ── Quedarse con una ─────────────────────────────────────────────────────────
def _con_apellido(ruta, numero):
    """«letra.txt» → «letra (toma 2).txt», sin pisar nada."""
    ruta = Path(ruta)
    n, destino = 2, ruta.with_name(f"{ruta.stem} ({t('toma', 'take')} {numero}){ruta.suffix}")
    while os.path.lexists(destino):
        destino, n = ruta.with_name(f"{ruta.stem} ({t('toma', 'take')} {numero}, {n}){ruta.suffix}"), n + 1
    return destino


def _poner(origen, destino):
    """Copia un archivo a tu carpeta de un solo golpe: nunca queda a medias."""
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.is_dir() and not destino.is_symlink():
        shutil.rmtree(destino)
    pasando = destino.with_name(f".{destino.name}.andromeda-toma")
    try:
        cabinas._copiar_arbol(origen, pasando)
        os.replace(pasando, destino)
    finally:
        pasando.unlink(missing_ok=True)


def _aplicar(tuya, aqui, firmas, numero):
    """Pasa a tu carpeta lo que cambió la toma. Lo que hayas cambiado tú desde que empezó no se pisa: lo de
    la toma queda junto, con apellido. Devuelve dónde tocaron lo mismo los dos: (ruta, cómo se llama lo de la toma)."""
    dif, hoy, choques, desvios = _diferencias(aqui, firmas, tuya), cabinas._arbol(tuya), [], {}

    def mio(rel):
        """¿Lo cambiaste, lo creaste o lo borraste tú?"""
        return (cabinas._firma(hoy[rel]) if rel in hoy else None) != firmas.get(rel)

    def lugar(rel):
        """Dónde va. Si una carpeta de la toma se topó con un archivo tuyo, lo suyo va a la carpeta con apellido."""
        arriba = next((str(p) for p in Path(rel).parents if str(p) in desvios), None)
        return os.path.join(desvios[arriba], os.path.relpath(rel, arriba)) if arriba else os.path.join(tuya, rel)
    for rel in sorted(r for r, que in dif.items() if que != "borrado"):
        origen, destino = os.path.join(aqui, rel), lugar(rel)
        s = os.lstat(origen)
        es_carpeta, estaba = stat.S_ISDIR(s.st_mode), rel in hoy and destino == os.path.join(tuya, rel)
        choca = estaba and (mio(rel) or stat.S_ISDIR(hoy[rel].st_mode) and not es_carpeta and any(r.startswith(rel + "/") and mio(r) for r in hoy)) or rel in firmas and rel not in hoy
        if estaba and cabinas._iguales(origen, s, destino, hoy[rel]):
            continue                              # llegaron a lo mismo, o es una carpeta que ya tenías
        if choca:
            destino = str(_con_apellido(destino, numero))
            choques.append((rel, os.path.relpath(destino, tuya)))
        if es_carpeta:
            if choca:
                desvios[rel] = destino
            elif estaba:
                os.unlink(destino)                # donde había un archivo, la toma puso una carpeta
            os.makedirs(destino, exist_ok=True)
        else:
            _poner(origen, destino)
    for rel in sorted((r for r, que in dif.items() if que == "borrado" and r in hoy), reverse=True):      # primero lo de adentro
        destino = os.path.join(tuya, rel)
        if stat.S_ISDIR(hoy[rel].st_mode):
            try:
                os.rmdir(destino)                 # si guardaste algo tuyo ahí, se queda
            except OSError:
                pass
        elif mio(rel):
            choques.append((rel, ""))             # la toma lo borraba y tú lo cambiaste: se queda
        else:
            os.unlink(destino)
    return sorted(choques)


def elegir(nombre, numero):
    """Te quedas con una toma: sus cambios pasan a tu carpeta. Se puede deshacer, y elegir otra después.

    En «choques» va cada archivo que cambiaste tú también: {"ruta", "junto": cómo se llama lo de la toma}."""
    conf, datos = cabinas.existe(nombre), leer(nombre, numero)
    for c in de_tomas(conf):
        if not os.path.isdir(c["ruta"]):
            raise Fallo(f"No encuentro tu carpeta «{c['dentro']}». Si está en un disco externo, conéctalo.",
                        f"I cannot find your folder “{c['dentro']}”. If it is on an external drive, plug it in.", "falta")
    abierta = cabinas.estado(nombre)
    if abierta:
        cabinas.sistema("freeze", cabinas.ambito(nombre))            # que nadie escriba mientras tanto
    try:
        # Si ya tenías otra puesta y esta empezó antes de aquella, primero se quita aquella.
        if conf.get("elegida") and conf["elegida"] != numero and datos.get("sobre", 0) != conf["elegida"]:
            cabinas.deshacer(nombre, "tomas")
            conf = cabinas.existe(nombre)
        sin_deshacer = cabinas.guardar_antes(conf, "tomas")
        desde, pasado, hechos, choques = _desde(conf, numero), {}, len(cambios(nombre, numero, faltan=True)), []
        for c in de_tomas(conf):
            aqui = copia(nombre, numero, c["dentro"])
            if aqui.is_dir():
                choques += [{"carpeta": c["dentro"], "ruta": ruta, "junto": junto, "completa": os.path.join(c["ruta"], junto or ruta)}
                            for ruta, junto in _aplicar(c["ruta"], aqui, desde.get(c["dentro"], {}), numero)]
                pasado[c["dentro"]] = _firmas(aqui)
        comun.escribir_json(carpeta(nombre, numero) / "pasado.json", pasado)
        cabinas.guardar_cierre(conf, "tomas")
        conf["elegida"] = numero
        cabinas.guardar(conf)
        datos["elegida"] = time.time()
        comun.escribir_json(carpeta(nombre, numero) / "toma.json", datos)
        return {"cambios": hechos, "choques": choques, "sin_deshacer": sin_deshacer}
    finally:
        if abierta and not abierta.get("pausa"):
            cabinas.sistema("thaw", cabinas.ambito(nombre))


def borrar(nombre, numero):
    """Tira una toma: si tiene cambios, su copia va a la papelera. Si ya la habías elegido, lo que pasó a tu carpeta se queda."""
    conf = cabinas.existe(nombre)
    leer(nombre, numero)
    if numero == conf.get("toma") and cabinas.estado(nombre):
        raise Fallo("Ahí está trabajando la cabina. Empieza otra toma o ciérrala, y luego la borras.",
                    "The booth is working in that one. Start another take or close it, then delete it.", "en-uso")
    subprocess.run(["chmod", "-R", "u+rwX", str(carpeta(nombre, numero))], capture_output=True, check=False)
    con_algo = {x["carpeta"] for x in cambios(nombre, numero)}
    for c in de_tomas(conf):
        if c["dentro"] in con_algo:              # al restaurarla queda junto a la tuya: «Canción (toma 2)»
            cabinas.a_la_papelera_como(copia(nombre, numero, c["dentro"]), Path(c["ruta"]).with_name(f"{Path(c['ruta']).name} ({t('toma', 'take')} {numero})"))
    shutil.rmtree(carpeta(nombre, numero), ignore_errors=True)
