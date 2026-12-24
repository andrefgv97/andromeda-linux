"""Los cerrojos del Cubo, del lado de quien los pide.

Los echa el sistema (andromeda-cerrojos.service), que es el único que puede. Aquí vive la conexión con
él: mientras dure, lo cerrado sigue cerrado, y al cortarse se abre. También si este programa se cae.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import os
import queue
import select
import socket
import sys
import threading

from gi.repository import GLib

VENTANILLA = "/run/andromeda-cerrojos/ventanilla"
RONDA = 5                                 # segundos entre vuelta y vuelta, para ver que lo cerrado siga cerrado


class Guardia(threading.Thread):
    """Va en su propio hilo: cerrar algo puede tardar un momento, y la ventana no debe esperarlo."""

    def __init__(self):
        super().__init__(daemon=True)
        self.cola = queue.SimpleQueue()
        self.enchufe = self.lector = None
        self.cerrar, self.al_cerrar = "cerrar", None      # lo último que se pidió: si la conexión se cae, se repite
        self.start()

    def pedir(self, orden, al_contestar):
        """Contesta en el hilo del servicio: al_contestar(lo que dijo)."""
        self.cola.put((orden, al_contestar))

    def terminar(self):
        self.cola.put(None)

    def run(self):
        while True:
            try:
                pedido = self.cola.get(timeout=RONDA if self.enchufe else None)
            except queue.Empty:
                # Aquí solo se oye algo cuando se pregunta. Si hay algo que oír es que colgaron.
                if select.select([self.enchufe], [], [], 0)[0]:
                    self.colgar()
                    self.contestar(self.cerrar, self.al_cerrar)
                continue
            if not pedido:
                return self.colgar()
            if pedido[0].startswith("cerrar"):
                self.cerrar, self.al_cerrar = pedido
            self.contestar(*pedido)

    def contestar(self, orden, al_contestar):
        dice = self.decir(orden)
        GLib.idle_add(lambda: al_contestar(dice) and False)

    def colgar(self):
        for cosa in (self.lector, self.enchufe):
            if cosa:
                cosa.close()
        self.enchufe = self.lector = None

    def decir(self, orden):
        for ultimo in (False, True):
            try:
                if not self.enchufe:
                    self.enchufe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    self.enchufe.settimeout(20)
                    self.enchufe.connect(os.environ.get("ANDROMEDA_CERROJOS", VENTANILLA))
                    self.lector = self.enchufe.makefile("r", encoding="utf-8")
                    if orden != self.cerrar and self.cerrar != "cerrar":
                        self.platicar(self.cerrar)
                return self.platicar(orden)
            except (OSError, ValueError) as error:
                self.colgar()
                if ultimo:
                    print(f"cerrojos: {error}", file=sys.stderr, flush=True)
                    return {"error": str(error)}

    def platicar(self, orden):
        self.enchufe.sendall(f"{orden}\n".encode())
        renglon = self.lector.readline()
        if not renglon:
            raise OSError("colgó")
        dice = json.loads(renglon)
        return dice if isinstance(dice, dict) else {}
