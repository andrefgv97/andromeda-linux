"""Levantar la mano: lo que un agente te pide a media tarea, y tu respuesta de regreso.

Hay dos maneras de pedir. Una pregunta se contesta con palabras o escogiendo una de sus opciones. Y lo que solo
puedes hacer tú (entrar a una cuenta, pagar, comprobar que no eres un robot) lo haces en la pantalla de la cabina:
tomas el control y, al devolverlo, el agente sigue. Así ninguna contraseña pasa por escrito.

Cada cabina tiene una sola mano: levantarla otra vez cambia la pregunta. Se baja cuando contestas, cuando el agente
entrega su encargo o cuando se va. La ves en un aviso, en el vidrio de la cabina, en la torre y en la terminal.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import html
import re
import threading
import time

import dbus

from .comun import en_un_renglon, t

LARGO = 400                               # letras en una pregunta
OPCIONES, OPCION = 4, 60                  # cuántas se pueden ofrecer, y de cuántas letras
RESPUESTA = 2000
CABE = 24                                 # letras de una opción para que quepa en el botón de un aviso
TERCO = 600                               # segundos en los que un «ahora no» sigue valiendo para la misma pregunta…
SEGUIDAS = 5                              # …y cuántas veces, en ese tiempo, puede llamarte con un aviso

# Lo que no se debe contestar por escrito. Solo sirve para advertirlo: preguntar por el botón de «Olvidé mi
# contraseña» se vale.
DELICADO = re.compile(r"contraseñ|password|passphrase|passcode|\bnip\b|\bpin\b|\bcv[vc]\b|api.?key|\b2fa\b|(?:tu|su) clave\b|clave (?:de acceso|de seguridad|del banco|del wi-?fi)|"
                      r"c[óo]digo (?:de (?:verificaci|seguridad|acceso)|que te)|(?:verification|security|one-time|login) code|(?:n[úu]mero|datos) de (?:la |tu |su )?tarjeta|card number|frase semilla|seed phrase", re.IGNORECASE)


class Mano:
    """Lo que se pide y lo que se contestó. La usan varios hilos: el del agente que espera y el de D-Bus."""

    def __init__(self):
        self.novedad = threading.Condition()
        self.numero = 0
        self.pide = None                  # {"numero", "pregunta", "opciones", "pantalla", "delicada", "cuando"}; None: está abajo
        self.de = 0                       # el proceso que la levantó
        self.tomada = False               # ya tienes el control por lo que pidió
        self.dicho = None                 # lo que contestaste, mientras el agente no lo lea
        self.atentos = 0                  # cuántos esperan ahora mismo: a ellos les toca leerlo
        self.nos = {}                     # pregunta → cuándo dijiste que ahora no
        self.veces = []                   # cuándo se ha levantado

    def levantar(self, pregunta, opciones=(), pantalla=False, de=0):
        """Contesta el número de lo que se pide. La misma pregunta otra vez es la misma mano."""
        pregunta = en_un_renglon(pregunta, LARGO)
        if not pregunta:
            raise ValueError(t("falta la pregunta", "the question is missing"))
        limpias = [en_un_renglon(o, OPCION) for o in opciones] if isinstance(opciones, (list, tuple)) and not pantalla else []
        nueva = {"pregunta": pregunta, "opciones": list(dict.fromkeys(filter(None, limpias)))[:OPCIONES], "pantalla": bool(pantalla)}
        with self.novedad:
            self.de = de
            if self.pide and all(self.pide[k] == v for k, v in nueva.items()):
                return self.pide["numero"]
            ahora = time.time()
            self.numero += 1
            self.tomada = False           # si justo tenías el control, no era por esto
            if ahora - self.nos.get(pregunta, 0) < TERCO:          # ya dijiste que no: no se te pregunta otra vez
                self.pide, self.dicho = None, {"numero": self.numero, "pregunta": pregunta, "como": "no", "texto": ""}
            else:
                self.pide, self.dicho = {"numero": self.numero, **nueva, "delicada": not pantalla and bool(DELICADO.search(pregunta)), "cuando": ahora}, None
                self.veces = [v for v in self.veces if ahora - v < TERCO] + [ahora]
            self.novedad.notify_all()
            return self.numero

    def insiste(self):
        """Lleva muchas seguidas: se queda en el vidrio, sin otro aviso."""
        return len(self.veces) > SEGUIDAS

    def esperar(self, numero, segundos, se_fue=lambda: False):
        """Lo que contestaste; None si todavía nada, o si quien esperaba ya no está."""
        limite = time.monotonic() + segundos
        with self.novedad:
            self.atentos += 1
            try:
                while True:
                    if self.dicho and self.dicho["numero"] == numero:
                        return self._leer()
                    if not self.pide or self.pide["numero"] != numero:
                        return {"numero": numero, "pregunta": "", "como": "baja", "texto": ""}
                    falta = limite - time.monotonic()
                    if falta <= 0 or se_fue():
                        return None
                    self.novedad.wait(min(1.0, falta))
            finally:
                self.atentos -= 1

    def _leer(self):
        dicho, self.dicho = self.dicho, None
        return dicho

    def sin_leer(self):
        """Contestaste, y nadie lo está esperando."""
        return bool(self.dicho) and not self.atentos

    def leer(self):
        """Lo que contestaste cuando el agente ya no esperaba; None si no hay nada."""
        with self.novedad:
            return self._leer() if self.sin_leer() else None

    def contestar(self, numero, como, texto=""):
        """«como»: texto, no, o hecho (tomaste el control y ya lo devolviste). Falso si eso ya no se pide."""
        with self.novedad:
            if not self.pide or numero not in (0, self.pide["numero"]):
                return False
            if como == "no":
                self.nos[self.pide["pregunta"]] = time.time()
            self.dicho = {"numero": self.pide["numero"], "pregunta": self.pide["pregunta"], "como": como, "texto": str(texto).strip()[:RESPUESTA]}
            self.pide, self.tomada = None, False
            self.novedad.notify_all()
            return True

    def bajar(self):
        """Ya no hace falta. Contesta si estaba arriba."""
        with self.novedad:
            estaba, self.pide, self.tomada = bool(self.pide), None, False
            self.novedad.notify_all()
            return estaba

    def toman_el_control(self):
        self.tomada = bool(self.pide)

    def devuelven_el_control(self):
        """Si era para eso, con devolverlo basta: el agente ya puede ver cómo quedó."""
        if self.pide and (self.pide["pantalla"] or self.pide["delicada"]) and self.tomada:
            return self.contestar(0, "hecho")
        self.tomada = False
        return False


class Aviso:
    """Lo mismo, en un aviso de Plasma, para contestar sin abrir nada. Se queda hasta que lo atiendas: al caducar, Plasma
    le quita los botones. Cerrarlo no contesta: la mano sigue arriba.

    https://specifications.freedesktop.org/notification/latest-single/ y, para escribir ahí mismo, lo que Plasma
    llama «inline-reply»."""

    SERVICIO, RUTA = "org.freedesktop.Notifications", "/org/freedesktop/Notifications"

    def __init__(self, bus, titulo, al_tocar):
        self.bus, self.titulo, self.al_tocar = bus, titulo, al_tocar        # al_tocar(que, numero, texto, permiso)
        self.id = 0
        self.pide = None                                                    # de lo que habla
        self.permiso = ""                                                   # el de Plasma, para que una ventana pueda ponerse al frente
        for senal, hacer in (("NotificationReplied", self._escribio), ("ActionInvoked", self._toco), ("ActivationToken", self._dio_permiso), ("NotificationClosed", self._se_cerro)):
            bus.add_signal_receiver(hacer, senal, self.SERVICIO, self.SERVICIO, self.RUTA)

    @staticmethod
    def botones(pide):
        """Por pares: la clave y lo que dice."""
        if pide["pantalla"]:
            suyos = ["control", t("Tomar el control", "Take control"), "no", t("Ahora no", "Not now")]
        elif pide["delicada"] or any(len(o) > CABE for o in pide["opciones"]):
            suyos = ["ver", t("Contestar en la cabina", "Answer in the booth"), "no", t("Ahora no", "Not now")]
        else:
            # Plasma pone primero el de escribir, venga donde venga; y si es el único, enseña de una vez el renglón.
            suyos = [x for i, o in enumerate(pide["opciones"]) for x in (f"opcion-{i}", o)]
            suyos = ["inline-reply", t("Escribir…", "Write…") if suyos else t("Contestar", "Answer"), *suyos]
        return [*suyos, "default", t("Ver la cabina", "See the booth")]

    def _llamar(self, que, firma, datos, luego=lambda *_: None):
        self.bus.call_async(self.SERVICIO, self.RUTA, self.SERVICIO, que, firma, datos, luego, lambda e: print("sin aviso:", e, flush=True))

    def poner(self, pide):
        self.pide = pide
        dice = html.escape(pide["pregunta"], quote=False)                   # el cuerpo acepta etiquetas, y esto lo escribió un agente
        if pide["pantalla"]:
            dice += "\n" + t("Hazlo tú en su pantalla. Mientras tengas el control, el agente no la ve.", "Do it yourself on its screen. While you have control, the agent cannot see it.")
        pistas = {"desktop-entry": "andromeda-cabinas", "urgency": dbus.Byte(1), "x-kde-reply-placeholder-text": t("Tu respuesta", "Your answer"),
                  "x-kde-reply-submit-button-text": t("Contestar", "Answer")}

        def puesto(numero):
            self.id = int(numero)
            if self.pide is not pide:                                       # se bajó mientras Plasma lo ponía
                self.quitar()
        self._llamar("Notify", "susssasa{sv}i", (t("Cabinas", "Booths"), dbus.UInt32(self.id), "andromeda-cabinas", t(f"«{self.titulo}» levantó la mano", f"“{self.titulo}” raised its hand"),
                                                 dice, self.botones(pide), pistas, 0), puesto)

    def quitar(self):
        self.pide = None
        if self.id:
            self._llamar("CloseNotification", "u", (dbus.UInt32(self.id),))
            self.id = 0

    def _tocaron(self, que, texto=""):
        pide, permiso, self.permiso = self.pide, self.permiso, ""
        self.id = 0                                                         # al tocarlo, Plasma lo cierra
        if pide:
            self.al_tocar(que, pide["numero"], texto, permiso)

    def _escribio(self, cual, texto):
        if self.id and int(cual) == self.id:
            self._tocaron("texto" if str(texto).strip() else "ver", str(texto))

    def _toco(self, cual, clave):
        if not self.id or int(cual) != self.id:
            return
        clave = str(clave)
        if clave.startswith("opcion-") and self.pide:
            self._tocaron("texto", self.pide["opciones"][int(clave.removeprefix("opcion-"))])
        elif clave in ("control", "no", "ver", "default"):
            self._tocaron("ver" if clave == "default" else clave)

    def _dio_permiso(self, cual, permiso):
        if self.id and int(cual) == self.id:
            self.permiso = str(permiso)

    def _se_cerro(self, cual, _motivo):
        if self.id and int(cual) == self.id:
            self.id = 0
