"""La pantalla en los modos: en Eco baja a 60 Hz y con menos brillo; en Juegos sigue el ritmo del juego (VRR).

Es prestado como todo lo demás, con una diferencia: Plasma guarda estos ajustes en el disco, así que si el equipo se apaga de
golpe seguirían igual al volver. Por eso lo de antes se apunta en ~/.local/state/andromeda/modo-pantalla.json antes de tocar
nada, y lo devuelve quien llegue primero: el servicio al terminar o andromeda-modo-pendiente.service al iniciar sesión.

Solo se devuelve lo que sigue como lo dejó el modo. Si la persona movió el brillo o los hercios mientras tanto, manda ella.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import subprocess
import time

from . import comun

BRILLO = "org.kde.ScreenBrightness"
OBJETO_BRILLO = "/org/kde/ScreenBrightness"
PROPIEDADES = "org.freedesktop.DBus.Properties"
CALLADO = 1                              # que el cambio de brillo no saque su letrero
NUNCA, AUTOMATICO = 0, 2                 # cómo cuenta kscreen el VRR
PARTE = 0.7                              # en Eco, el brillo baja al 70 % de donde estaba…
PISO = 0.25                              # …sin pasar de un cuarto del tope: oscura no sirve de nada
OLVIDO = 45 * 86400                      # una pantalla que no vuelve en mes y medio ya no se espera


def ruta():
    return comun.carpeta_estado() / "modo-pantalla.json"


# ── Los hercios y el VRR, con kscreen-doctor ─────────────────────────────────
def salidas():
    """Las pantallas encendidas, como las cuenta kscreen-doctor: [{"name", "currentModeId", "modes", "vrrPolicy"…}]"""
    try:
        hecho = subprocess.run(["kscreen-doctor", "-j"], capture_output=True, text=True, timeout=15, check=False)
        todas = json.loads(hecho.stdout).get("outputs", [])
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return []
    return [s for s in todas if s.get("enabled") and s.get("connected") and s.get("modes")]


def _doctor(ordenes):
    if not ordenes:
        return True
    try:
        return subprocess.run(["kscreen-doctor", *ordenes], capture_output=True, timeout=20, check=False).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def modo_de(salida):
    return next((m for m in salida["modes"] if m.get("id") == salida.get("currentModeId")), None)


def parecido(salida, ancho, alto, hercios, holgura):
    """El modo de esa pantalla con ese tamaño y los hercios más cercanos, si hay uno dentro de la holgura."""
    iguales = [m for m in salida["modes"] if m["size"]["width"] == ancho and m["size"]["height"] == alto and abs(m["refreshRate"] - hercios) <= holgura]
    return min(iguales, key=lambda m: abs(m["refreshRate"] - hercios), default=None)


# ── El brillo, con Plasma ────────────────────────────────────────────────────
class Brillo:
    """Las pantallas que dejan mover su brillo. En las de Plasma el tope es 10 000."""

    def __init__(self):
        import dbus                                          # solo cuando hace falta: sin brillo que mover no se carga
        self.dbus, self.bus = dbus, dbus.SessionBus()

    def _lee(self, objeto, interfaz, cual):
        return self.dbus.Interface(self.bus.get_object(BRILLO, objeto, introspect=False), PROPIEDADES).Get(interfaz, cual, timeout=5)

    def lista(self):
        salida = []
        try:
            for nombre in self._lee(OBJETO_BRILLO, BRILLO, "DisplaysDBusNames"):
                objeto = f"{OBJETO_BRILLO}/{nombre}"
                salida.append({"objeto": str(objeto), "etiqueta": str(self._lee(objeto, f"{BRILLO}.Display", "Label")),
                               "valor": int(self._lee(objeto, f"{BRILLO}.Display", "Brightness")), "tope": int(self._lee(objeto, f"{BRILLO}.Display", "MaxBrightness"))})
        except self.dbus.DBusException:
            pass                                             # sin Plasma, o sin pantallas que lo permitan
        return salida

    def pon(self, objeto, valor):
        try:
            self.dbus.Interface(self.bus.get_object(BRILLO, objeto, introspect=False), f"{BRILLO}.Display").SetBrightness(self.dbus.Int32(valor), self.dbus.UInt32(CALLADO), timeout=10)
            return True
        except self.dbus.DBusException:
            return False


# ── Pedir ────────────────────────────────────────────────────────────────────
def pedir(cual):
    """Pone la pantalla como la quiere el modo. Contesta cuántas pantallas quedaron así, {"hercios", "brillo", "ritmo"}, y
    «falla» si alguna no se dejó."""
    apunte = {"cuando": time.time(), "modo": cual, "hercios": [], "ritmo": [], "brillo": []}
    ordenes, ya_lo_seguian = [], 0
    for s in salidas():
        ahora = modo_de(s)
        if cual == "eco" and ahora and ahora["refreshRate"] > 61:
            a = parecido(s, ahora["size"]["width"], ahora["size"]["height"], 60, 1)
            if a:
                apunte["hercios"].append({"pantalla": s["name"], "ancho": ahora["size"]["width"], "alto": ahora["size"]["height"], "de": ahora["refreshRate"], "a": a["refreshRate"]})
                ordenes.append(f"output.{s['name']}.mode.{a['id']}")
        if cual == "juegos" and s.get("vrrPolicy") == NUNCA:
            apunte["ritmo"].append({"pantalla": s["name"]})
            ordenes.append(f"output.{s['name']}.vrrpolicy.automatic")
        ya_lo_seguian += cual == "juegos" and bool(s.get("vrrPolicy"))
    brillo = Brillo() if cual == "eco" else None
    for p in brillo.lista() if brillo else ():
        nuevo = max(round(p["valor"] * PARTE), round(p["tope"] * PISO))
        if nuevo < p["valor"]:
            apunte["brillo"].append({"objeto": p["objeto"], "etiqueta": p["etiqueta"], "de": p["valor"], "a": nuevo})
    cuantas = {"hercios": len(apunte["hercios"]), "brillo": len(apunte["brillo"]), "ritmo": len(apunte["ritmo"]) + ya_lo_seguian, "falla": False}
    if not (ordenes or apunte["brillo"]):
        return cuantas
    # Lo que ya estaba apuntado es de una pantalla que se fue antes de que se le pudiera devolver lo suyo: se conserva.
    viejo = comun.leer_json(ruta())
    for clave, quien in (("hercios", "pantalla"), ("ritmo", "pantalla"), ("brillo", "etiqueta")):
        aqui = {x[quien] for x in apunte[clave]}
        apunte[clave] += [x for x in (viejo.get(clave) or [] if isinstance(viejo, dict) else []) if x.get(quien) not in aqui]
    comun.escribir_json(ruta(), apunte)
    bien = _doctor(ordenes)
    for p in apunte["brillo"][:cuantas["brillo"]]:
        bien = brillo.pon(p["objeto"], p["a"]) and bien
    return {**cuantas, "falla": not bien}


# ── Devolver ─────────────────────────────────────────────────────────────────
def devolver():
    """Deja las pantallas como estaban. Lo de una que ahora no está conectada se queda apuntado para cuando vuelva."""
    apunte = comun.leer_json(ruta())
    if not isinstance(apunte, dict):
        return
    vivas = {s["name"]: s for s in salidas()}
    ordenes, faltan = [], {"hercios": [], "ritmo": [], "brillo": []}
    for x in apunte.get("hercios") or []:
        s = vivas.get(x["pantalla"])
        if s is None:
            faltan["hercios"].append(x)
            continue
        ahora = modo_de(s)
        sigue = ahora and ahora["size"] == {"width": x["ancho"], "height": x["alto"]} and abs(ahora["refreshRate"] - x["a"]) < 0.5
        antes = parecido(s, x["ancho"], x["alto"], x["de"], 0.5)
        if sigue and antes:
            ordenes.append(f"output.{x['pantalla']}.mode.{antes['id']}")
    for x in apunte.get("ritmo") or []:
        if x["pantalla"] not in vivas:
            faltan["ritmo"].append(x)
        elif vivas[x["pantalla"]].get("vrrPolicy") == AUTOMATICO:
            ordenes.append(f"output.{x['pantalla']}.vrrpolicy.never")
    bien = _doctor(ordenes)
    if apunte.get("brillo"):
        brillo = Brillo()
        ahora = brillo.lista()
        for x in apunte["brillo"]:
            suyas = [p for p in ahora if p["etiqueta"] == x["etiqueta"]]
            p = next((p for p in suyas if p["objeto"] == x["objeto"]), suyas[0] if len(suyas) == 1 else None)
            if p is None:
                faltan["brillo"].append(x)
            # Con un poco de holgura: Plasma redondea, y una pantalla externa contesta en pasos de uno por ciento.
            elif abs(p["valor"] - x["a"]) <= p["tope"] * 0.015:
                bien = brillo.pon(p["objeto"], x["de"]) and bien
    if time.time() - (apunte.get("cuando") or 0) > OLVIDO or (bien and not any(faltan.values())):
        ruta().unlink(missing_ok=True)
    elif bien:
        comun.escribir_json(ruta(), {"cuando": apunte.get("cuando") or 0, "modo": apunte.get("modo"), **faltan})
