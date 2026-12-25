"""Lo que pasa en PipeWire, al momento y sin volver a preguntar.

«pw-dump --monitor» cuenta primero todo lo que hay y después solo lo que cambia: aquí se lleva esa cuenta. Volver a
correr pw-dump con cada aviso sería el cuento de nunca acabar: él mismo se conecta a PipeWire, y eso ya es un cambio.

Va con el bucle de GLib. al_cambiar() se llama un momento después de que cambió algo de verdad (un nodo, un cable, un
aparato o un ajuste), nunca porque un programa nada más se asomó.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import codecs
import json
import os
import subprocess

from gi.repository import GLib

from . import suena

CUENTAN = ("Node", "Link", "Device", "Metadata")


class GrafoVivo:
    def __init__(self, al_cambiar, espera=150):
        self.al_cambiar, self.espera = al_cambiar, espera    # en milésimas: un cambio casi nunca llega solo
        self.proceso, self.vigia, self.pronto, self.regreso = None, 0, 0, 0
        self.limpiar()

    def limpiar(self):
        self.objetos, self.resto = {}, ""
        self.letras = codecs.getincrementaldecoder("utf-8")("replace")

    @property
    def grafo(self):
        return suena.Grafo(list(self.objetos.values()))

    def abrir(self):
        if self.proceso is not None:
            return
        self.limpiar()
        try:
            self.proceso = subprocess.Popen(["pw-dump", "--no-colors", "--monitor"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError:
            return
        self.vigia = GLib.io_add_watch(self.proceso.stdout.fileno(), GLib.IO_IN | GLib.IO_HUP, self.llego)

    def cerrar(self):
        for fuente in (self.vigia, self.pronto, self.regreso):
            if fuente:
                GLib.source_remove(fuente)
        self.vigia = self.pronto = self.regreso = 0
        if self.proceso:
            self.proceso.kill()
            self.proceso.wait()
            self.proceso.stdout.close()
            self.proceso = None
        self.limpiar()

    # ── Lo que va llegando ───────────────────────────────────────────────────
    def llego(self, fd, condicion):
        datos = os.read(fd, 1 << 20) if condicion & GLib.IO_IN else b""
        if datos:
            if self.recibir(datos):
                self.avisar()
            return True
        self.vigia = 0                                       # PipeWire se reinició: al rato se le vuelve a preguntar
        self.regreso = GLib.timeout_add_seconds(3, self.volver)
        self.limpiar()
        self.avisar()
        return False

    def volver(self):
        self.regreso = 0
        self.cerrar()
        self.abrir()
        return False

    def avisar(self):
        if not self.pronto:
            self.pronto = GLib.timeout_add(self.espera, self.contar)

    def contar(self):
        self.pronto = 0
        self.al_cambiar()
        return False

    def recibir(self, datos):
        """Anota lo que cambió. Contesta si algo de eso importa."""
        self.resto += self.letras.decode(datos)
        importa, lector = False, json.JSONDecoder()
        while True:
            self.resto = self.resto.lstrip()
            try:
                lista, hasta = lector.raw_decode(self.resto)
            except ValueError:                               # llegó a medias: lo que falta viene en camino
                return importa
            self.resto = self.resto[hasta:]
            for objeto in lista if isinstance(lista, list) else []:
                cual = objeto.get("id")
                if objeto.get("info", 0) is None:            # se fue
                    viejo = self.objetos.pop(cual, None)
                    importa |= viejo is not None and self.cuenta(viejo)
                else:
                    self.objetos[cual] = self.junta(self.objetos.get(cual), objeto)
                    importa |= self.cuenta(objeto)

    @staticmethod
    def junta(viejo, nuevo):
        """Los objetos llegan completos, menos los ajustes: de esos solo llega el que cambió (sin valor, se quitó)."""
        if not viejo or "metadata" not in viejo:
            return nuevo
        datos = {(d.get("subject"), d.get("key")): d for d in viejo["metadata"]}
        for d in nuevo.get("metadata") or []:
            if d.get("key") is None:
                datos = {k: v for k, v in datos.items() if k[0] != d.get("subject")}
            elif d.get("value") is None:
                datos.pop((d.get("subject"), d["key"]), None)
            else:
                datos[(d.get("subject"), d["key"])] = d
        return {**viejo, **nuevo, "metadata": list(datos.values())}

    @staticmethod
    def cuenta(objeto):
        return str(objeto.get("type", "")).rsplit(":", 1)[-1].split("/")[0] in CUENTAN
