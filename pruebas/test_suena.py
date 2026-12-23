"""¿Por qué no suena?: con grafos armados a mano, cada falla se encuentra en su lugar y se
propone el arreglo que toca. Las tarjetas se copian de cómo las describe PipeWire 1.6."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from apoyo import RAIZ, cargar

from andromeda import suena, suena_servicio

programa = cargar("usr/bin/andromeda-suena")


class Mesa:
    """Un grafo de PipeWire de mentira: se le van poniendo aparatos, programas y cables."""

    def __init__(self):
        self.objetos, self.n = [], 30
        self.puesta(None, None)

    def _nuevo(self, tipo, info, **mas):
        self.n += 1
        self.objetos.append({"id": self.n, "type": f"PipeWire:Interface:{tipo}", "info": info, **mas})
        return self.n

    def puesta(self, salida=None, entrada=None):
        self.objetos = [o for o in self.objetos if not o["type"].endswith("Metadata")]
        datos = [{"subject": 0, "key": f"default.audio.{k}", "type": "Spa:String:JSON", "value": {"name": v}}
                 for k, v in (("sink", salida), ("source", entrada)) if v]
        self.objetos.append({"id": 38, "type": "PipeWire:Interface:Metadata", "props": {"metadata.name": "default"}, "metadata": datos})

    def nodo(self, nombre, clase, entra=(), sale=(), monitor=(), volumen=1.0, mudo=False, estado="running", **props):
        self.n += 1
        ident = self.n
        p = {"node.name": nombre, "object.serial": 1000 + ident, "client.id": 5, **{k.replace("__", "-").replace("_", "."): v for k, v in props.items()}}
        if clase:
            p["media.class"] = clase
        self.objetos.append({"id": ident, "type": "PipeWire:Interface:Node", "info": {
            "state": estado, "props": p, "params": {"Props": [{"mute": mudo, "channelVolumes": [volumen ** 3] * 2}]}}})
        for sentido, nombres, es_monitor in (("input", entra, False), ("output", sale, False), ("output", monitor, True)):
            for i, puerto in enumerate(nombres):
                self._nuevo("Port", {"direction": sentido, "props": {"node.id": ident, "port.id": i, "port.name": puerto,
                                                                     "format.dsp": "32 bit float mono audio", **({"port.monitor": True} if es_monitor else {})}})
        return ident

    def salida(self, nombre, titulo, puesta=False, **mas):
        ident = self.nodo(nombre, "Audio/Sink", entra=("playback_FL", "playback_FR"), monitor=("monitor_FL", "monitor_FR"),
                          node_description=titulo, device_api="alsa", **mas)
        if puesta:
            self.puesta(nombre, self._cual("source"))
        return ident

    def entrada(self, nombre, titulo, puertos=("capture_FL", "capture_FR"), puesta=False, **mas):
        ident = self.nodo(nombre, "Audio/Source", sale=puertos, node_description=titulo, device_api="alsa", **mas)
        if puesta:
            self.puesta(self._cual("sink"), nombre)
        return ident

    def _cual(self, clave):
        meta = next(o for o in self.objetos if o["type"].endswith("Metadata"))["metadata"]
        return next((d["value"]["name"] for d in meta if d["key"].endswith(clave)), None)

    def suena(self, nombre, titulo="Una canción", **mas):
        return self.nodo(nombre.lower(), "Stream/Output/Audio", sale=("output_FL", "output_FR"),
                         application_name=nombre, media_name=titulo, **mas)

    def jack(self, nombre, binario, entra=(), sale=()):
        cliente = self._nuevo("Client", {"props": {"application.name": binario, "application.process.binary": binario}})
        return self.nodo(nombre, "", entra=entra, sale=sale, client_api="jack", client_id=cliente)

    def une(self, uno, otro, cual=None, donde=None):
        """Cables de un nodo a otro, puerto por puerto."""
        puertos = [(o["id"], o["info"]) for o in self.objetos if o["type"].endswith("Port")]
        salen = [i for i, p in puertos if p["props"]["node.id"] == uno and p["direction"] == "output"]
        entran = [i for i, p in puertos if p["props"]["node.id"] == otro and p["direction"] == "input"]
        pares = [(salen[cual], entran[donde or 0])] if cual is not None else list(zip(salen, entran))
        for s, e in pares:
            self._nuevo("Link", {"output-node-id": uno, "output-port-id": s, "input-node-id": otro, "input-port-id": e})

    def tarjeta(self, titulo, perfil, perfiles, rutas=()):
        return self._nuevo("Device", {"props": {"device.description": titulo, "media.class": "Audio/Device"}, "params": {
            "Profile": [{"index": 0, "name": perfil}], "EnumProfile": perfiles, "Route": list(rutas)}})

    @property
    def grafo(self):
        return suena.Grafo(json.loads(json.dumps(self.objetos)))


def normal():
    """La escena de todos los días: una interfaz puesta, las bocinas de la compu y Firefox sonando."""
    m = Mesa()
    m.interfaz = m.salida("alsa_output.usb-Scarlett", "Scarlett 2i2 USB Analog Stereo", puesta=True, device_bus="usb", priority_session=1100)
    m.bocinas = m.salida("alsa_output.pci-interno", "Audio interno Estéreo analógico", priority_session=1000)
    m.firefox = m.suena("Firefox")
    return m


def ver(mesa, elegido="p:firefox", **mas):
    return suena.diagnosticar(mesa.grafo, elegido, **mas)


FUERTE = {"programa": -12.0, "salida": -12.0}


class DeUnPrograma(unittest.TestCase):
    def corte(self, d, lugar, que=None):
        self.assertIsNotNone(d["corte"], d)
        self.assertEqual(d["corte"]["lugar"], lugar, d["corte"])
        self.assertEqual((d["corte"]["arreglo"] or [None])[0], que, d["corte"])
        return d["corte"]

    def test_todo_bien(self):
        m = normal()
        m.une(m.firefox, m.interfaz)
        d = ver(m, niveles=FUERTE)
        self.assertIsNone(d["corte"])
        self.assertEqual([e["id"] for e in d["estaciones"]], ["programa", "suyo", "equipo", "salida"])
        self.assertTrue(all(e["luz"] for e in d["estaciones"]) and all(c["luz"] and c["puesto"] for c in d["cables"]))
        self.assertEqual(d["llega"], "Scarlett 2i2 USB")
        self.assertEqual([s["nombre"] for s in d["salidas"]], ["Scarlett 2i2 USB", "Audio interno"])
        self.assertEqual(d["estaciones"][0]["detalle"], "Una canción")

    def test_nadie_toca(self):
        m = normal()
        d = ver(m, "p:")
        self.corte(d, "programa", "probar")
        self.assertFalse(any(e["luz"] for e in d["estaciones"]))

    def test_en_pausa(self):
        m = Mesa()
        sal = m.salida("alsa_output.pci-interno", "Audio interno", puesta=True)
        m.une(m.suena("Firefox", estado="suspended", pulse_corked=True), sal)
        self.assertEqual(self.corte(ver(m), "programa")["boton"], "")
        mpris = [{"nombre": "Mozilla Firefox", "pid": 0, "estado": "Paused", "titulo": "Un video", "bus": "org.mpris.MediaPlayer2.firefox"}]
        c = self.corte(ver(m, reproductores=mpris), "programa", "play")
        self.assertEqual(c["arreglo"], ["play", "org.mpris.MediaPlayer2.firefox"])

    def test_dice_que_toca_pero_no_manda_nada(self):
        m = Mesa()
        m.salida("alsa_output.pci-interno", "Audio interno", puesta=True)
        mpris = [{"nombre": "Firefox", "pid": 0, "estado": "Playing", "titulo": "Un video", "bus": "x"}]
        self.assertEqual([o["id"] for o in suena.opciones(m.grafo, mpris) if o["tipo"] == "programa"], ["p:firefox"])
        self.assertIn("pestaña", self.corte(ver(m, reproductores=mpris), "programa")["texto"])

    def test_silencio_por_dentro(self):
        m = normal()
        m.une(m.firefox, m.interfaz)
        self.corte(ver(m, niveles={"programa": -120.0, "salida": -120.0}), "programa")
        # Mientras no se sabe, no se acusa a nadie.
        self.assertIsNone(ver(m, niveles={})["corte"])

    def test_su_volumen(self):
        for mas, que in (({"mudo": True}, "mudo"), ({"volumen": 0.0}, "volumen"), ({"volumen": 0.03}, "volumen")):
            m = Mesa()
            sal = m.salida("alsa_output.pci-interno", "Audio interno", puesta=True)
            ident = m.suena("Firefox", **mas)
            m.une(ident, sal)
            # Con su volumen en cero se mide silencio: no hay que culpar al programa.
            d = ver(m, niveles={"programa": -120.0, "salida": -120.0})
            c = self.corte(d, "suyo", que)
            self.assertEqual(c["arreglo"][1], ident)
            self.assertEqual([e["luz"] for e in d["estaciones"]], [True, False, False, False])

    def test_muy_bajo_es_un_aviso(self):
        m = Mesa()
        m.une(m.suena("Firefox", volumen=0.10), m.salida("alsa_output.pci-interno", "Audio interno", puesta=True))
        d = ver(m, niveles=FUERTE)
        self.assertTrue(self.corte(d, "suyo", "volumen")["aviso"])
        self.assertTrue(all(e["luz"] for e in d["estaciones"]))
        self.assertIn("10 %", d["corte"]["texto"])

    def test_lo_grave_le_gana_a_lo_leve(self):
        m = Mesa()
        sal = m.salida("alsa_output.pci-interno", "Audio interno", puesta=True, mudo=True)
        m.une(m.suena("Firefox", volumen=0.10), sal)
        d = ver(m, niveles=FUERTE)
        self.assertEqual(self.corte(d, "equipo", "mudo")["arreglo"], ["mudo", sal])
        self.assertEqual([e["estado"] for e in d["estaciones"]], ["bien", "aviso", "mal", "apagada"])

    def test_sin_conectar_y_por_otra_salida(self):
        m = normal()
        c = self.corte(ver(m), "cable", "conectar")
        self.assertEqual(c["arreglo"], ["conectar", m.firefox, m.interfaz])
        m.une(m.firefox, m.bocinas)
        d = ver(m, niveles=FUERTE)
        c = self.corte(d, "cable", "mover")
        self.assertTrue(c["aviso"])
        self.assertEqual(c["arreglo"], ["mover", m.firefox, m.interfaz])
        self.assertEqual(d["salida"], m.bocinas)

    def test_volumen_del_equipo(self):
        for mas, que in (({"mudo": True}, "mudo"), ({"volumen": 0.0}, "volumen")):
            m = Mesa()
            sal = m.salida("alsa_output.pci-interno", "Audio interno", puesta=True, **mas)
            m.une(m.suena("Firefox"), sal)
            # En la salida se mide antes de su volumen: el nivel solo no delata el problema.
            d = ver(m, niveles=FUERTE)
            c = self.corte(d, "equipo", que)
            self.assertEqual(c["arreglo"][1], sal)
            self.assertEqual([e["luz"] for e in d["estaciones"]], [True, True, False, False])
            self.assertIsNone(d["estaciones"][3]["nivel"])
        self.assertEqual(c["arreglo"][2], suena.SUBIR_EQUIPO)      # nunca de cero a todo

    def test_el_nivel_descuenta_el_volumen(self):
        m = Mesa()
        m.une(m.suena("Firefox"), m.salida("alsa_output.pci-interno", "Audio interno", puesta=True, volumen=0.5))
        niveles = [e["nivel"] for e in ver(m, niveles=FUERTE)["estaciones"]]
        self.assertEqual(niveles[:2], [-12.0, -12.0])
        self.assertAlmostEqual(niveles[3], -12 - 18.06, places=1)

    def test_no_hay_bocinas(self):
        m = Mesa()
        m.nodo("auto_null", "Audio/Sink", entra=("playback_FL",), monitor=("monitor_FL",), node_description="Dummy Output")
        m.suena("Firefox")
        self.corte(ver(m), "salida", "reiniciar")
        m.tarjeta("Scarlett 2i2 USB", "off", [
            {"index": 0, "name": "off", "priority": 0, "available": "yes"},
            {"index": 1, "name": "output:analog-stereo", "priority": 6500, "available": "yes", "classes": [1, ["Audio/Sink", 1, "card.profile.devices", [2]]]},
            {"index": 2, "name": "output:analog-stereo+input:analog-stereo", "priority": 6565, "available": "yes",
             "classes": [2, ["Audio/Source", 1, "x", [1]], ["Audio/Sink", 1, "x", [2]]]},
            {"index": 3, "name": "pro-audio", "priority": 9999, "available": "yes", "classes": [2, ["Audio/Source"], ["Audio/Sink"]]}])
        c = self.corte(ver(m), "salida", "perfil")
        self.assertEqual(c["arreglo"][2], 2)
        self.assertIn("Scarlett", c["texto"])

    def test_nada_conectado_en_el_conector(self):
        m = Mesa()
        tarjeta = m.tarjeta("Audio interno", "output:analog-stereo", [], [
            {"index": 4, "direction": "Output", "name": "analog-output-headphones", "description": "Audífonos", "available": "no", "device": 7}])
        m.une(m.suena("Firefox"), m.salida("alsa_output.pci-interno", "Audio interno", puesta=True, device_id=tarjeta, card_profile_device=7))
        self.assertIn("Audífonos", self.corte(ver(m, niveles=FUERTE), "salida")["texto"])
        otra = m.salida("alsa_output.usb-Scarlett", "Scarlett 2i2 USB")
        self.assertEqual(self.corte(ver(m, niveles=FUERTE), "salida", "usar")["arreglo"], ["usar", otra])

    def test_alguien_se_quedo_con_la_tarjeta(self):
        m = Mesa()
        m.une(m.suena("Firefox"), m.salida("alsa_output.usb-Scarlett", "Scarlett", puesta=True, alsa_card=1))
        self.assertIn("Ardour", self.corte(ver(m, niveles=FUERTE, tomadas=[(1, "Ardour")]), "salida")["texto"])
        self.assertIsNone(ver(m, niveles=FUERTE, tomadas=[(0, "Ardour")])["corte"])

    def test_el_motor_apagado(self):
        d = suena.diagnosticar(suena.Grafo([]), "p:")
        self.corte(d, "programa", "reiniciar")
        self.assertEqual(len(d["estaciones"]), 4)

    def test_a_traves_de_un_ecualizador(self):
        m = Mesa()
        real = m.salida("alsa_output.pci-interno", "Audio interno", puesta=False)
        falsa = m.nodo("easyeffects_sink", "Audio/Sink", entra=("playback_FL", "playback_FR"), monitor=("monitor_FL", "monitor_FR"),
                       node_description="EasyEffects Sink")
        filtro = m.jack("ee_soe_equalizer", "easyeffects", entra=("in_l", "in_r"), sale=("out_l", "out_r"))
        m.puesta("easyeffects_sink")
        firefox = m.suena("Firefox")
        m.une(firefox, falsa)
        m.une(falsa, filtro)
        m.une(filtro, real)
        d = ver(m, niveles=FUERTE)
        self.assertIsNone(d["corte"], d["corte"])
        self.assertEqual(d["salida"], real)
        self.assertEqual(list(m.grafo.programas()), ["firefox"])      # el ecualizador no es quien suena
        for o in m.objetos:
            if o["id"] == falsa:
                o["info"]["params"]["Props"][0]["mute"] = True
        self.assertEqual(self.corte(ver(m, niveles=FUERTE), "equipo", "mudo")["arreglo"], ["mudo", falsa])

    def test_los_avisos_y_los_medidores_no_cuentan(self):
        m = normal()
        m.nodo("andromeda-suena-programa", "Stream/Input/Audio", entra=("input_MONO",))
        m.nodo("andromeda-semefue", "Stream/Input/Audio", entra=("input_FL",))
        m.suena("Plasma", media_role="Notification")
        m.nodo("speech-dispatcher-dummy", "Stream/Output/Audio", sale=("output_FL",), application_name="speech-dispatcher-dummy")
        self.assertEqual(list(m.grafo.programas()), ["firefox"])
        self.assertIsNone(suena.IGNORADOS.match(suena.PRUEBA))


class DeUnInstrumento(unittest.TestCase):
    def setUp(self):
        self.m = m = normal()
        m.guitarra = m.entrada("alsa_input.usb-Scarlett", "Scarlett 2i2 USB Analog Stereo", puesta=True, device_bus="usb")
        self.toca = {"entrada": [-120.0, -18.0]}

    def ver(self, **niveles):
        return suena.diagnosticar(self.m.grafo, "e:alsa_input.usb-Scarlett", {**self.toca, **niveles})

    def guitarix(self):
        m = self.m
        amp = m.jack("gx_head_amp", "guitarix", entra=("in_0",), sale=("out_0",))
        fx = m.jack("gx_head_fx", "guitarix", entra=("in_0",), sale=("out_0", "out_1"))
        m.une(amp, fx, 0)
        return amp, fx

    def test_paso_a_paso_hasta_que_suena(self):
        """Guitarix recién abierto: ni la guitarra ni las bocinas."""
        d = self.ver()
        self.assertEqual(d["corte"]["arreglo"], ["abrir", "guitarix"])
        self.assertEqual(d["estaciones"][0]["detalle"], "entrada 2")
        self.assertTrue(d["estaciones"][0]["luz"])
        amp, fx = self.guitarix()
        d = self.ver()
        self.assertEqual(d["corte"]["arreglo"], ["conectar-entrada", self.m.guitarra, amp, 1])
        self.assertIn("uitarix", d["estaciones"][1]["nombre"])
        self.assertEqual([c["puesto"] for c in d["cables"]], [False, False, True])
        self.m.une(self.m.guitarra, amp, 1)
        d = self.ver(programa=-20.0)
        self.assertEqual(d["corte"]["arreglo"], ["conectar", fx, self.m.interfaz])
        self.assertIn("audífonos", d["corte"]["texto"])
        self.m.une(fx, self.m.interfaz)
        d = self.ver(programa=-20.0, salida=-20.0)
        self.assertIsNone(d["corte"])
        self.assertEqual(d["espera"], "")
        self.assertTrue(all(e["luz"] for e in d["estaciones"]))

    def test_entra_por_la_dos_y_escuchan_la_uno(self):
        amp, fx = self.guitarix()
        self.m.une(self.m.guitarra, amp, 0)
        self.m.une(fx, self.m.interfaz)
        d = self.ver(programa=-120.0, salida=-120.0)
        self.assertEqual(d["corte"]["lugar"], "cable-entrada")
        self.assertIn("entrada 2", d["corte"]["texto"])
        self.assertEqual(d["corte"]["arreglo"], ["conectar-entrada", self.m.guitarra, amp, 1])

    def test_falta_que_toque(self):
        amp, fx = self.guitarix()
        self.m.une(self.m.guitarra, amp, 1)
        self.m.une(fx, self.m.interfaz)
        self.toca = {"entrada": [-120.0, -90.0]}
        d = self.ver(programa=-120.0, salida=-120.0)
        self.assertIsNone(d["corte"])
        self.assertIn("cuando tocas", d["espera"])
        self.assertFalse(any(e["luz"] for e in d["estaciones"]))

    def test_entra_pero_no_sale(self):
        amp, fx = self.guitarix()
        self.m.une(self.m.guitarra, amp, 1)
        self.m.une(fx, self.m.interfaz)
        d = self.ver(programa=-120.0, salida=-120.0)
        self.assertEqual(d["corte"]["lugar"], "programa")

    def test_solo_graba(self):
        graba = self.m.nodo("audacity", "Stream/Input/Audio", entra=("input_FL", "input_FR"), application_name="Audacity")
        self.m.une(self.m.guitarra, graba)
        d = self.ver()
        self.assertEqual(d["corte"]["lugar"], "programa")
        self.assertIsNone(d["corte"]["arreglo"])
        self.assertIn("Audacity", d["corte"]["texto"])
        # Con monitoreo: lo mismo sale por otro nodo del mismo programa.
        suena_ = self.m.suena("Audacity")
        self.m.une(suena_, self.m.interfaz)
        self.assertIsNone(self.ver(programa=-20.0, salida=-20.0)["corte"])

    def test_sin_entrada(self):
        m = normal()
        d = suena.diagnosticar(m.grafo, "e:", {})
        self.assertEqual(d["corte"]["arreglo"], ["reiniciar"])
        m.tarjeta("Scarlett 2i2 USB", "output:analog-stereo", [
            {"index": 1, "name": "output:analog-stereo", "priority": 6500, "available": "yes", "classes": [1, ["Audio/Sink"]]},
            {"index": 2, "name": "output:analog-stereo+input:analog-stereo", "priority": 6565, "available": "yes", "classes": [2, ["Audio/Source"], ["Audio/Sink"]]}])
        self.assertEqual(suena.diagnosticar(m.grafo, "e:", {})["corte"]["arreglo"][0], "perfil")

    def test_la_entrada_en_silencio(self):
        m = Mesa()
        m.salida("alsa_output.usb-Scarlett", "Scarlett", puesta=True)
        ident = m.entrada("alsa_input.usb-Scarlett", "Scarlett", puesta=True, mudo=True)
        d = suena.diagnosticar(m.grafo, "e:alsa_input.usb-Scarlett", {"entrada": [-120.0, -120.0]})
        self.assertEqual(d["corte"]["arreglo"], ["mudo", ident])

    def test_que_se_mide(self):
        amp, fx = self.guitarix()
        self.m.une(self.m.guitarra, amp, 1)
        self.m.une(fx, self.m.interfaz)
        g = self.m.grafo
        p = suena.puntos_de_medida(g, "e:alsa_input.usb-Scarlett")
        self.assertEqual(len(p["entrada"]), 2)                        # cada entrada de la interfaz por separado
        self.assertEqual({g.puertos[i]["nodo"] for i in p["programa"][0]}, {fx})
        self.assertEqual({g.puertos[i]["nodo"] for i in p["salida"][0]}, {self.m.interfaz})
        self.assertTrue(all(g.puertos[i]["monitor"] for i in p["salida"][0]))
        # Con un programa nunca se abre el micrófono.
        self.m.une(self.m.firefox, self.m.interfaz)
        self.assertEqual(set(suena.puntos_de_medida(self.m.grafo, "p:firefox")), {"programa", "salida"})


class QueMirarPrimero(unittest.TestCase):
    def test_gana_lo_que_se_corta(self):
        m = normal()
        m.une(m.firefox, m.interfaz)
        spotify = m.suena("Spotify", mudo=True)
        m.une(spotify, m.interfaz)
        self.assertEqual(suena.elegir(m.grafo, [], {}), "p:spotify")

    def test_guitarix_abierto_lleva_al_instrumento(self):
        m = normal()
        m.une(m.firefox, m.interfaz)
        m.entrada("alsa_input.usb-Scarlett", "Scarlett", puesta=True, device_bus="usb")
        self.assertEqual(suena.elegir(m.grafo, [], {}), "p:firefox")
        m.jack("gx_head_amp", "guitarix", entra=("in_0",), sale=("out_0",))
        self.assertEqual(suena.elegir(m.grafo, [], {}), "e:alsa_input.usb-Scarlett")

    def test_nada(self):
        self.assertEqual(suena.elegir(Mesa().grafo, [], {}), "p:")
        self.assertEqual([o["id"] for o in suena.opciones(Mesa().grafo)], ["e:"])


class Detalles(unittest.TestCase):
    def test_nombres_cortos(self):
        for largo, corto in (("Scarlett 2i2 USB Analog Stereo", "Scarlett 2i2 USB"), ("Audio interno Estéreo analógico", "Audio interno"),
                             ("HDA NVidia Estéreo digital (HDMI)", "HDA NVidia (HDMI)"), ("UMC404HD 192k Pro Audio", "UMC404HD 192k"),
                             ("Analog Stereo", "Analog Stereo")):
            self.assertEqual(suena.corto(largo), corto)

    def test_como_sale_en_el_menu(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(suena, "MENUS", (tmp,)), mock.patch.object(suena, "_menu", None):
            for nombre, texto in (("guitarix", "Name=guitarix\nExec=/usr/bin/guitarix\nIcon=gx_head\n"),
                                  ("org.mozilla.firefox", "Name=Firefox\nExec=/usr/bin/flatpak run --branch=stable --command=firefox org.mozilla.firefox @@u %u @@\n"
                                                          "Icon=org.mozilla.firefox\n\n[Desktop Action nueva]\nName=Ventana nueva\nExec=otra\n"),
                                  ("ardour9", "Name=Ardour 9\nExec=env GTK=1 ardour9\nIcon=ardour9\n")):
                (Path(tmp) / f"{nombre}.desktop").write_text("\n[Desktop Entry]\n" + texto)
            self.assertEqual(suena.del_menu("guitarix"), ("Guitarix", "gx_head"))
            self.assertEqual(suena.del_menu("firefox"), ("Firefox", "org.mozilla.firefox"))
            self.assertEqual(suena.del_menu("org.mozilla.firefox"), ("Firefox", "org.mozilla.firefox"))
            self.assertEqual(suena.del_menu("/opt/ardour/ardour9"), ("Ardour 9", "ardour9"))
            self.assertEqual(suena.del_menu("nada"), ("", ""))

    def test_tarjeta_tomada(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            for tarjeta, hilo, proceso, nombre in ((0, 900, 800, "pipewire"), (1, 901, 801, "ardour-9.11")):
                sub = raiz / f"asound/card{tarjeta}/pcm0p/sub0"
                sub.mkdir(parents=True)
                (sub / "status").write_text(f"state: RUNNING\nowner_pid   : {hilo}\ntrigger_time: 1\n")
                for n in (hilo, proceso):
                    (raiz / str(n)).mkdir()
                (raiz / str(hilo) / "status").write_text(f"Name:\tdata-loop.0\nTgid:\t{proceso}\nPid:\t{hilo}\n")
                (raiz / str(proceso) / "comm").write_text(nombre + "\n")
            (raiz / "asound/card1/pcm1p/sub0").mkdir(parents=True)
            (raiz / "asound/card1/pcm1p/sub0/status").write_text("closed\n")
            tomadas = suena.tarjetas_tomadas(raiz)
            self.assertEqual([t for t, _ in tomadas], [1])
            self.assertIn("rdour", tomadas[0][1])

    def test_se_busca_por_nombre(self):
        m = normal()
        m.entrada("alsa_input.usb-Scarlett", "Scarlett", puesta=True)
        opciones = suena.opciones(m.grafo)
        self.assertEqual(programa.buscar("Fire", opciones), "p:firefox")
        self.assertEqual(programa.buscar("guitarra", opciones), "e:alsa_input.usb-Scarlett")
        self.assertIsNone(programa.buscar("spotify", opciones))

    def test_los_textos_no_se_rompen_en_ingles(self):
        orden = [os.environ.get("PYTHON", "python3"), "-B", str(RAIZ / "usr/bin/andromeda-suena"), "--help"]
        self.assertIn("andromeda suena", subprocess.run(orden, capture_output=True, text=True, env={**os.environ, "LANG": "en_US.UTF-8"}).stdout)


class Arreglos(unittest.TestCase):
    """Lo que se le pide a PipeWire, sin PipeWire."""

    def hacer(self, arreglo, mesa):
        pedidos = []

        def correr(*orden, espera=10):
            pedidos.append(orden)
            return subprocess.CompletedProcess(orden, 0, "", "")
        with mock.patch.object(suena_servicio, "correr", correr), mock.patch.object(suena_servicio.time, "sleep"):
            self.assertTrue(suena_servicio.arreglar(arreglo, mesa.grafo))
        return pedidos

    def puertos(self, mesa, nodo, sentido, monitor=False):
        return [str(o["id"]) for o in mesa.objetos if o["type"].endswith("Port") and o["info"]["props"]["node.id"] == nodo
                and o["info"]["direction"] == sentido and bool(o["info"]["props"].get("port.monitor")) == monitor]

    def test_el_master_de_un_daw(self):
        m = normal()
        ardour = m.jack("ardour", "ardour9", sale=("Audio 1/audio_out 1", "Master/audio_out 1", "Master/audio_out 2"))
        izq, der = self.puertos(m, m.interfaz, "input")
        _, uno, dos = self.puertos(m, ardour, "output")
        self.assertEqual(self.hacer(("conectar", ardour, m.interfaz), m), [("pw-link", uno, izq), ("pw-link", dos, der)])

    def test_uno_mono_va_a_los_dos_lados(self):
        m = normal()
        gx = m.jack("gx_head_amp", "guitarix", entra=("in_0",), sale=("out_0",))
        izq, der = self.puertos(m, m.interfaz, "input")
        sale, = self.puertos(m, gx, "output")
        self.assertEqual(self.hacer(("conectar", gx, m.interfaz), m), [("pw-link", sale, izq), ("pw-link", sale, der)])

    def test_cambiar_de_entrada_quita_la_otra(self):
        m = normal()
        guitarra = m.entrada("alsa_input.usb-Scarlett", "Scarlett")
        gx = m.jack("gx_head_amp", "guitarix", entra=("in_0",), sale=("out_0",))
        m.une(guitarra, gx, 0)
        una, dos = self.puertos(m, guitarra, "output")
        entra, = self.puertos(m, gx, "input")
        self.assertEqual(self.hacer(("conectar-entrada", guitarra, gx, 1), m), [("pw-link", "-d", una, entra), ("pw-link", dos, entra)])


if __name__ == "__main__":
    unittest.main()
