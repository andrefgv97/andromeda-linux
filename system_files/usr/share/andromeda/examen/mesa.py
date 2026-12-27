#!/usr/bin/python3
"""La mesa de mezclas del examen para agentes (ver «andromeda cabina examen»): cuatro canales, cada uno con su fader y su
botón de silencio, y «Guardar mezcla», que escribe mezcla.json junto a este archivo.

Todo se puede con el ratón y también con el teclado. No es una prueba de puntería: los faders van de uno en uno.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import os
from pathlib import Path

import gi

for cual in ("Gdk", "Gtk"):
    gi.require_version(cual, "3.0")
from gi.repository import Gdk, Gtk  # noqa: E402

ES = next((v for v in map(os.environ.get, ("LC_ALL", "LC_MESSAGES", "LANG")) if v), "").startswith("es")
CANALES = [("voz", "Voz", "Vocals"), ("bajo", "Bajo", "Bass"), ("bateria", "Batería", "Drums"), ("guitarra", "Guitarra", "Guitar")]
DE_FABRICA = 5

ESTILO = b"""
window { background-image: linear-gradient(175deg, #4a3526, #2c1e15 55%, #1d140e); }
.placa { background-image: linear-gradient(178deg, #3b3f45, #2b2e33 40%, #25282c); border: 1px solid #14161a; border-top-color: #5d636b; border-radius: 10px;
         box-shadow: 0 10px 24px rgba(0,0,0,.55), inset 0 1px 0 rgba(255,255,255,.10); padding: 22px 26px; }
.canal { background-image: linear-gradient(90deg, rgba(0,0,0,.28), rgba(255,255,255,.04) 12%, rgba(255,255,255,.04) 88%, rgba(0,0,0,.28)); border-radius: 6px; padding: 14px 20px; }
label { color: #eceae4; font-size: 17px; }
.nombre { font-weight: bold; font-size: 20px; }
.valor { color: #ffd27a; font-size: 30px; font-weight: bold; }
.dice { color: #b9c0c8; }
scale trough { min-width: 10px; background-image: linear-gradient(90deg, #08090b, #1c1f23); border: 1px solid #0a0b0d; border-radius: 6px; }
scale highlight { background-image: linear-gradient(90deg, #8a5a12, #ffc65c); border: none; border-radius: 6px; }
scale slider { min-width: 46px; min-height: 26px; margin: -2px -20px; background-image: linear-gradient(180deg, #f4f1ea, #b9b3a6 45%, #5b564c 50%, #cfc9bc 56%, #97917f);
               border: 1px solid #111; border-radius: 4px; box-shadow: 0 3px 5px rgba(0,0,0,.6); }
button { background-image: linear-gradient(180deg, #5a6068, #3a3e44); color: #f2f0ea; border: 1px solid #131518; border-radius: 6px; padding: 10px 16px; font-size: 17px; text-shadow: none; box-shadow: inset 0 1px 0 rgba(255,255,255,.18); }
button:hover { background-image: linear-gradient(180deg, #6a717a, #454a51); }
button:checked { background-image: linear-gradient(180deg, #d4472c, #8d2413); color: #fff; }
button:focus, scale:focus slider { outline: 2px solid #ffd27a; outline-offset: 2px; }
.guardar { background-image: linear-gradient(180deg, #3f8f63, #22613f); font-weight: bold; padding: 12px 30px; }
.guardar:hover { background-image: linear-gradient(180deg, #4ba574, #297349); }
"""


def en(es, en_):
    return es if ES else en_


class Mesa(Gtk.Window):
    def __init__(self):
        super().__init__(title=en("Mesa de mezclas", "Mixing desk"))
        self.set_default_size(860, 600)
        self.connect("destroy", Gtk.main_quit)
        self.niveles, self.silencios, self.veces = {}, {}, 0
        todo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=22, margin=26)
        self.add(todo)
        placa = Gtk.Box(spacing=16, homogeneous=True)
        placa.get_style_context().add_class("placa")
        todo.pack_start(placa, True, True, 0)
        for clave, *nombres in CANALES:
            placa.pack_start(self.canal(clave, en(*nombres)), True, True, 0)
        abajo = Gtk.Box(spacing=20)
        todo.pack_start(abajo, False, False, 0)
        guardar = Gtk.Button(label=en("Guardar mezcla", "Save mix"))
        guardar.get_style_context().add_class("guardar")
        guardar.connect("clicked", self.guardar)
        abajo.pack_start(guardar, False, False, 0)
        self.dice = Gtk.Label(label=en("Todavía no guardas esta mezcla.", "This mix is not saved yet."), xalign=0)
        self.dice.get_style_context().add_class("dice")
        abajo.pack_start(self.dice, True, True, 0)

    def canal(self, clave, nombre):
        caja = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        caja.get_style_context().add_class("canal")
        letrero, valor = Gtk.Label(label=nombre), Gtk.Label(label=str(DE_FABRICA))
        letrero.get_style_context().add_class("nombre")
        valor.get_style_context().add_class("valor")
        fader = Gtk.Scale.new_with_range(Gtk.Orientation.VERTICAL, 0, 10, 1)
        fader.set_inverted(True)
        fader.set_draw_value(False)
        fader.set_round_digits(0)
        fader.set_value(DE_FABRICA)
        fader.get_accessible().set_name(nombre)
        fader.connect("value-changed", lambda f: (valor.set_text(str(round(f.get_value()))), self.sin_guardar()))
        silencio = Gtk.ToggleButton(label=en("Silencio", "Mute"))
        silencio.connect("toggled", lambda *_: self.sin_guardar())
        self.niveles[clave], self.silencios[clave] = fader, silencio
        for cosa, crece in ((letrero, False), (valor, False), (fader, True), (silencio, False)):
            caja.pack_start(cosa, crece, crece, 0)
        return caja

    def sin_guardar(self):
        self.dice.set_text(en("Todavía no guardas esta mezcla.", "This mix is not saved yet."))

    def guardar(self, *_):
        self.veces += 1
        mezcla = {"niveles": {c: round(f.get_value()) for c, f in self.niveles.items()}, "silencio": [c for c, b in self.silencios.items() if b.get_active()], "veces": self.veces}
        Path(__file__).with_name("mezcla.json").write_text(json.dumps(mezcla, ensure_ascii=False) + "\n", encoding="utf-8")
        self.dice.set_text(en("Mezcla guardada.", "Mix saved."))


if __name__ == "__main__":
    pinta = Gtk.CssProvider()
    pinta.load_from_data(ESTILO)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), pinta, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    Mesa().show_all()
    Gtk.main()
