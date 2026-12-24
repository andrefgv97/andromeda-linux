"""Constelaciones sin escritorio: reconocer qué archivo tiene cada ventana, cuáles son de la canción,
cómo se reabren, a cuál le toca cada ventana que llega y qué cables hay que poner o quitar."""

import json
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from test_cabinas import RAIZ, CasaDePrueba          # va primero: de paso deja a mano los módulos de Andromeda

from andromeda import comun, constelaciones, suena

try:
    from andromeda import constelacion_servicio
except ImportError:                                  # sin D-Bus en Python
    constelacion_servicio = None

MENU = {
    "org.kde.kate": "Name=Kate\nExec=kate -b %U\nMimeType=text/plain;application/x-shellscript;\nCategories=Qt;KDE;Utility;TextEditor;\nIcon=kate",
    "org.kde.dolphin": "Name=Dolphin\nExec=dolphin %u\nMimeType=inode/directory;\nCategories=Qt;KDE;System;FileManager;",
    "ardour9": "Name=Ardour 9\nExec=ardour9\nMimeType=application/x-ardour;\nStartupWMClass=Ardour\nCategories=AudioVideo;Audio;X-Recorders;",
    "guitarix": "Name=guitarix\nName[es]=guitarix\nExec=guitarix %f\nCategories=X-DSP;X-Jack;AudioVideo;Audio;\nIcon=gx_head",
    "org.mozilla.firefox": "Name=Firefox\nExec=/usr/bin/flatpak run --command=firefox --file-forwarding org.mozilla.firefox @@u %u @@\nMimeType=text/html;\nCategories=Network;WebBrowser;",
    "org.kde.elisa": "Name=Elisa\nExec=elisa %U\nMimeType=audio/flac;audio/x-wav;\nCategories=Qt;KDE;AudioVideo;Audio;Player;",
    "org.kde.plasma.settings": "Name=Preferencias\nExec=systemsettings",
    "roto": "Name=Sin orden",
}
TIPOS = {".ardour": "application/x-ardour", ".txt": "text/plain", ".md": "text/markdown", ".wav": "audio/x-wav", ".html": "text/html"}


def ventana(titulo, app="", clase="", **mas):
    ventana.n += 1
    return {"id": f"{{{ventana.n}}}", "titulo": titulo, "app": app, "clase": clase or app, "pid": 0, "geo": [ventana.n, 0, 640, 480], "max": 0,
            "entera": False, "min": False, "arriba": ventana.n, "salida": "DP-1", "escritorio": 1, **mas}


ventana.n = 0


class ConMenu(unittest.TestCase):
    def setUp(self):
        self._casa = CasaDePrueba()
        self.casa = Path(os.path.realpath(self._casa.__enter__()))
        self.addCleanup(self._casa.__exit__)
        apps = self.casa / "apps"
        apps.mkdir()
        for nombre, datos in MENU.items():
            (apps / f"{nombre}.desktop").write_text(f"[Desktop Entry]\nType=Application\n{datos}\n\n[Desktop Action otra]\nName=No\nExec=no\n")
        self.menu = constelaciones.Menu([apps])
        self.cancion = self.casa / "Música" / "Órbita"
        (self.cancion / "Sesión").mkdir(parents=True)
        for ruta in ("letra.txt", "Sesión/Órbita.ardour", "Sesión/toma.wav"):
            (self.cancion / ruta).write_text("x")
        parche = mock.patch.object(constelaciones, "tipo_de", side_effect=lambda r: "inode/directory" if os.path.isdir(r) else TIPOS.get(Path(r).suffix, ""))
        parche.start()
        self.addCleanup(parche.stop)


class Reconocer(ConMenu):
    def test_que_app_es(self):
        for datos, cual in ((("x", "org.kde.kate"), "org.kde.kate"), (("x", "", "Ardour-9.11.0"), "ardour9"), (("x", "", "Ardour"), "ardour9"), (("x", "guitarix"), "guitarix"),
                            (("x", "", "kate"), "org.kde.kate"), (("x", "", "nadie"), None), (("x", "", ""), None), (("x", "", "9.11"), None)):
            app = self.menu.de(ventana(*datos))
            self.assertEqual(app and app["id"], cual, datos)
        self.assertEqual(self.menu.apps["guitarix"]["nombre"], "Guitarix")
        self.assertNotIn("roto", self.menu.apps)

    def doc(self, titulo, app, **mas):
        return constelaciones.documento(ventana(titulo, app), self.menu.apps[app], str(self.cancion), cerca=constelaciones.archivos_de(str(self.cancion)), **mas)

    def test_que_archivo_tiene(self):
        self.assertEqual(self.doc("letra.txt — Kate", "org.kde.kate"), str(self.cancion / "letra.txt"))
        self.assertEqual(self.doc("*Órbita - Ardour", "ardour9"), str(self.cancion / "Sesión" / "Órbita.ardour"))     # sin su apellido, por lo que sabe abrir
        self.assertEqual(self.doc("Órbita — Dolphin", "org.kde.dolphin"), str(self.cancion))
        self.assertEqual(self.doc("Guitarix: gx_head", "guitarix"), "")
        self.assertEqual(self.doc("miletra.txt — Kate", "org.kde.kate"), "")                                      # otro archivo que se llama parecido
        self.assertEqual(self.doc("toma - Ardour", "ardour9"), "")                                                # Ardour no abre un wav como proyecto

    def test_fuera_de_la_carpeta(self):
        otra = self.casa / "Documentos" / "letra.txt"
        otra.parent.mkdir()
        otra.write_text("otra")
        os.utime(otra, (time.time() + 60,) * 2)
        self.assertEqual(self.doc("letra.txt — Kate", "org.kde.kate", hace_poco=[str(otra)]), str(self.cancion / "letra.txt"))   # gana la de la canción
        self.assertEqual(constelaciones.documento(ventana("letra.txt — Kate"), self.menu.apps["org.kde.kate"], "", hace_poco=[str(otra)]), str(otra))
        self.assertEqual(constelaciones.documento(ventana("Sin nombre"), self.menu.apps["org.kde.kate"], "", orden=[str(otra)]), str(otra))

    def test_su_orden_y_sus_recientes(self):
        proc = self.casa / "proc" / "77"
        proc.mkdir(parents=True)
        os.symlink(self.cancion, proc / "cwd")
        (proc / "cmdline").write_bytes("kate\0-b\0letra.txt\0no-existe\0".encode() + (self.cancion / "Sesión").as_uri().encode() + b"\0")
        self.assertEqual(constelaciones.de_su_orden(77, self.casa / "proc"), [str(self.cancion / "letra.txt"), str(self.cancion / "Sesión")])
        self.assertEqual(constelaciones.de_su_orden(78, self.casa / "proc"), [])
        datos = comun.carpeta_datos().parent
        datos.mkdir(parents=True, exist_ok=True)
        (datos / "recently-used.xbel").write_text(f'''<?xml version="1.0"?><xbel xmlns:bookmark="http://www.freedesktop.org/standards/desktop-bookmarks">
            <bookmark href="{(self.cancion / 'letra.txt').as_uri()}" modified="2026-12-01T00:00:00Z"><info><metadata><bookmark:applications><bookmark:application name="kate" exec="kate %u"/></bookmark:applications></metadata></info></bookmark>
            <bookmark href="file:///ya/no/esta.txt" modified="2026-12-02T00:00:00Z"><info><metadata><bookmark:applications><bookmark:application name="kate"/></bookmark:applications></metadata></info></bookmark></xbel>''')
        self.assertEqual(constelaciones.recientes(self.menu.apps["org.kde.kate"]), [str(self.cancion / "letra.txt")])
        self.assertEqual(constelaciones.recientes(self.menu.apps["guitarix"]), [])
        (comun.carpeta_config().parent / "ardour9").mkdir(parents=True)
        (comun.carpeta_config().parent / "ardour9" / "recent").write_text(f"Órbita\n{self.cancion / 'Sesión'}\nBorrada\n/no/esta\n")
        self.assertEqual(constelaciones.recientes(self.menu.apps["ardour9"]), [str(self.cancion / "Sesión" / "Órbita.ardour")])

    def test_cuales_son_de_la_cancion(self):
        hay = [ventana("letra.txt — Kate", "org.kde.kate"), ventana("Órbita - Ardour", "", "Ardour"), ventana("Guitarix", "guitarix"), ventana("Inicio — Mozilla Firefox", "org.mozilla.firefox"),
               ventana("Elisa", "org.kde.elisa"), ventana("Preferencias", "org.kde.plasma.settings"), ventana("Cabinas", "org.kde.plasmawindowed"), ventana("lista.txt — Kate", "org.kde.kate")]
        e = constelaciones.estrellas(hay, self.menu, str(self.cancion))
        self.assertEqual([(x["nombre"], x["suya"]) for x in e], [("Kate", True), ("Ardour 9", True), ("Guitarix", True), ("Firefox", False), ("Elisa", False), ("Kate", False)])
        # Lo que ya era de la constelación lo sigue siendo.
        self.assertTrue(constelaciones.estrellas(hay[3:4], self.menu, "", [{"app": "org.mozilla.firefox", "archivo": ""}])[0]["suya"])
        self.assertEqual(set(constelaciones.limpia(e[0])), set(constelaciones.CAMPOS))

    def test_donde_vive_la_cancion(self):
        fuera = self.casa / "Escritorio"
        fuera.mkdir()
        (fuera / "nota.txt").write_text("x")
        una = lambda ruta, arriba: {"archivo": str(ruta), "arriba": arriba}  # noqa: E731
        self.assertEqual(constelaciones.carpeta_probable([una(self.cancion / "letra.txt", 9), una(self.cancion / "Sesión" / "Órbita.ardour", 1)]), str(self.cancion / "Sesión"))
        self.assertEqual(constelaciones.carpeta_probable([una(self.casa, 5), una(self.casa / "Música", 4), una(self.cancion, 3)]), str(self.cancion))
        self.assertEqual(constelaciones.carpeta_probable([una(fuera / "nota.txt", 5), una("/etc/hosts", 4), una("", 3)]), "")


class Reabrir(ConMenu):
    def test_con_que_orden(self):
        letra, sesion = str(self.cancion / "letra.txt"), str(self.cancion / "Sesión" / "Órbita.ardour")
        orden = lambda app, archivo="": constelaciones.orden_para({"app": app, "archivo": archivo}, self.menu)  # noqa: E731
        self.assertEqual(orden("ardour9", sesion), ["kstart", "--desktopfile", "ardour9", "--", "ardour9", sesion])       # su menú no recibe archivos
        self.assertEqual(orden("guitarix"), ["kstart", "--application", "guitarix"])
        self.assertEqual(orden("org.mozilla.firefox", letra), ["kstart", "--application", "org.mozilla.firefox", "--url", Path(letra).as_uri()])
        self.assertEqual(orden("org.kde.dolphin", str(self.cancion)), ["kstart", "--desktopfile", "org.kde.dolphin", "--", "dolphin", "--new-window", str(self.cancion)])
        self.assertEqual(orden("org.kde.kate", "/ya/no/esta.txt"), ["kstart", "--application", "org.kde.kate"])
        self.assertIsNone(orden("ya-no-esta-instalada", letra))

    def test_a_cual_le_toca(self):
        estrellas = [{"app": "org.kde.kate", "archivo": "/x/letra.txt", "titulo": "letra.txt — Kate"}, {"app": "org.kde.kate", "archivo": "/x/acordes.txt", "titulo": "acordes.txt — Kate"},
                     {"app": "guitarix", "archivo": "", "titulo": "Guitarix: gx_head"}]
        a, b, g = ventana("acordes.txt — Kate", "org.kde.kate"), ventana("Sin título — Kate", "org.kde.kate"), ventana("Guitarix: gx_head", "guitarix")
        self.assertEqual({i: v["id"] for i, v in constelaciones.emparejar(estrellas, [b, a, g], self.menu).items()}, {1: a["id"], 2: g["id"], 0: b["id"]})
        self.assertEqual({i: v["id"] for i, v in constelaciones.emparejar(estrellas, [b, a, g], self.menu, estricto=True).items()}, {1: a["id"], 2: g["id"]})
        self.assertEqual(constelaciones.emparejar(estrellas, [ventana("x", "org.kde.dolphin")], self.menu), {})


class Guardar(ConMenu):
    def test_ida_y_vuelta(self):
        c = constelaciones.nueva("  Órbita  ", str(self.cancion), [ventana("letra.txt — Kate", "org.kde.kate", nombre="Kate", icono="kate", archivo="/x/letra.txt", suya=True)])
        self.assertEqual((c["nombre"], c["titulo"], c["carpeta"]), ("orbita", "Órbita", str(self.cancion)))
        self.assertNotIn("id", constelaciones.leer("orbita")["estrellas"][0])
        self.assertEqual(constelaciones.nueva("orbita")["nombre"], "orbita-2")
        self.assertEqual(constelaciones.nueva("日本")["nombre"], "cancion")
        self.assertEqual([x["titulo"] for x in constelaciones.todas()], ["Órbita", "orbita", "日本"])
        (constelaciones.carpeta() / "rota.json").write_text("{")
        self.assertEqual(len(constelaciones.todas()), 3)
        constelaciones.quitar("orbita-2")
        for malo in ("orbita-2", "../orbita", ""):
            with self.assertRaises(constelaciones.Fallo):
                constelaciones.leer(malo)
        for titulo, carpeta in (("", ""), ("x", "/no/esta")):
            with self.assertRaises(constelaciones.Fallo):
                constelaciones.nueva(titulo, carpeta)

    def test_la_nota_y_el_tiempo(self):
        c = constelaciones.nueva("Órbita")
        constelaciones.anotar(c, " Falta el coro ")
        constelaciones.anotar(c, "Falta el coro")
        self.assertEqual((c["nota"], c["bitacora"]), ("Falta el coro", []))
        constelaciones.anotar(c, "")
        self.assertEqual((c["nota"], c["nota_de"], [x["texto"] for x in c["bitacora"]]), ("", 0, ["Falta el coro"]))
        noche = time.mktime((2026, 12, 23, 23, 0, 0, 0, 0, -1))
        for cuando in (noche, noche + 4 * 3600, noche + 12 * 3600):       # las 11 de la noche, las 3 de la mañana y las 11 del otro día
            constelaciones.trabajar(c, 60, cuando)
        self.assertEqual((c["segundos"], c["dias"]), (180, ["2026-12-23", "2026-12-24"]))


def grafo(*nodos, cables=()):
    """Un PipeWire de mentira: nodos («nombre», pid o clase, [salidas], [entradas]) y cables «a:x» → «b:y»."""
    lista, puertos, n = [{"id": 0, "type": "PipeWire:Interface:Core", "info": {}}], {}, 10
    for nombre, quien, salen, entran in nodos:
        nodo, cliente, n = n, n + 1, n + 2
        aparato = isinstance(quien, str)
        lista.append({"id": cliente, "type": "PipeWire:Interface:Client", "info": {"props": {} if aparato else {"application.process.id": quien}}})
        lista.append({"id": nodo, "type": "PipeWire:Interface:Node", "info": {"props": {"node.name": nombre, "client.id": cliente, **({"media.class": quien, "device.api": "alsa"} if aparato else {})}}})
        for puerto, sentido in [(x, "output") for x in salen] + [(x, "input") for x in entran]:
            lista.append({"id": n, "type": "PipeWire:Interface:Port", "info": {"direction": sentido, "props": {"node.id": nodo, "port.name": puerto, "format.dsp": "32 bit float mono audio"}}})
            puertos[f"{nombre}:{puerto}"] = (nodo, n)
            n += 1
    for a, b in cables:
        lista.append({"id": n, "type": "PipeWire:Interface:Link", "info": {"output-node-id": puertos[a][0], "output-port-id": puertos[a][1], "input-node-id": puertos[b][0], "input-port-id": puertos[b][1]}})
        n += 1
    return suena.Grafo(lista), {k: v[1] for k, v in puertos.items()}


GUITARRA, DAW, BOCINAS = ("gx_head_fx", 50, ["out_0"], ["in_0"]), ("ardour", 60, ["Master/out 1"], ["Guitarra/in 1"]), ("alsa_output.usb", "Audio/Sink", [], ["playback_FL"])


class Cables(unittest.TestCase):
    A_ARDOUR, A_BOCINAS, DIRECTO = ("gx_head_fx:out_0", "ardour:Guitarra/in 1"), ("ardour:Master/out 1", "alsa_output.usb:playback_FL"), ("gx_head_fx:out_0", "alsa_output.usb:playback_FL")

    def test_cuales_se_guardan(self):
        g, _ = grafo(GUITARRA, DAW, BOCINAS, ("otro", 99, ["x"], []), cables=(self.A_ARDOUR, self.A_BOCINAS, ("otro:x", "alsa_output.usb:playback_FL")))
        self.assertEqual(constelaciones.cables(g, {50, 60}), sorted(map(list, (self.A_ARDOUR, self.A_BOCINAS))))
        self.assertEqual(constelaciones.cables(g, {1234}), [])

    def test_volver_a_conectar(self):
        guardados = [list(self.A_ARDOUR), list(self.A_BOCINAS)]
        g, p = grafo(GUITARRA, BOCINAS, cables=(self.DIRECTO,))
        poner, quitar, sueltos = constelaciones.por_conectar(g, guardados)
        self.assertEqual((poner, quitar, sueltos), ([], [], guardados))                 # Ardour no ha abierto: la guitarra se queda sonando directo
        g, p = grafo(GUITARRA, DAW, BOCINAS, cables=(self.DIRECTO,))
        poner, quitar, sueltos = constelaciones.por_conectar(g, guardados)
        self.assertEqual(poner, [(p[a], p[b]) for a, b in (self.A_ARDOUR, self.A_BOCINAS)])
        self.assertEqual((quitar, sueltos), ([(p[self.DIRECTO[0]], p[self.DIRECTO[1]])], []))
        g, p = grafo(GUITARRA, DAW, BOCINAS, cables=(self.A_ARDOUR, self.A_BOCINAS))
        self.assertEqual(constelaciones.por_conectar(g, guardados), ([], [], []))

    def test_no_toca_lo_que_no_es_suyo(self):
        g, _ = grafo(GUITARRA, DAW, BOCINAS, ("otro", 99, ["x"], []), cables=(("otro:x", "alsa_output.usb:playback_FL"), ("ardour:Master/out 1", "alsa_output.usb:playback_FL")))
        self.assertEqual(constelaciones.por_conectar(g, [list(self.A_ARDOUR)])[1], [])
        self.assertEqual(constelaciones.por_conectar(g, []), ([], [], []))


class Orden(ConMenu):
    def test_el_comando(self):
        constelaciones.nueva("Órbita")
        c = constelaciones.leer("orbita")
        constelaciones.anotar(c, "Falta el coro")
        constelaciones.trabajar(c, 3600 * 3)
        constelaciones.guardar(c)

        def correr(*x):
            hecho = subprocess.run([sys.executable, str(RAIZ / "usr/bin/andromeda-constelacion"), *x], capture_output=True, text=True,
                                   env={**os.environ, "ANDROMEDA_PYTHON": str(RAIZ / "usr/share/andromeda/python"), "LANG": "es_MX.UTF-8", "LC_ALL": "", "DBUS_SESSION_BUS_ADDRESS": "unix:path=/no/hay"})
            return hecho.returncode, hecho.stdout + hecho.stderr
        datos = json.loads(correr("--json")[1])
        self.assertIsNone(datos["abierta"])
        self.assertEqual([(x["titulo"], x["nota"], x["noches"], x["tiempo"]) for x in datos["constelaciones"]], [("Órbita", "Falta el coro", 1, "3 horas")])
        self.assertIn("«Falta el coro»", correr()[1])
        for orden, clave in ((("abrir", "nada"), "no-existe"), (("dejar", "x"), "ninguna"), (("abrir",), "cual"), (("nueva",), "sin-nombre")):
            codigo, texto = correr(*orden, "--json")
            self.assertEqual((codigo, json.loads(texto)["error"]), (1, clave), orden)
        self.assertEqual(correr("nota", "orbita", "Regrabar")[0], 0)
        self.assertEqual(constelaciones.leer("orbita")["nota"], "Regrabar")
        self.assertEqual(correr("quitar", "orbita", "--json")[0], 0)
        self.assertEqual(constelaciones.todas(), [])


@unittest.skipUnless(constelacion_servicio, "hace falta D-Bus en Python")
class Repaso(ConMenu):
    def test_a_la_que_se_movio_sola_se_le_repite(self):
        """Pasa en equipos lentos: la ventana ya estaba en su lugar y, al terminar de abrir, ella misma se centra."""
        estrella = {"geo": [60, 60, 640, 420], "max": 0, "entera": False, "min": False, "escritorio": 1, "salida": "DP-1"}
        quieta, movida, grande, cerrada = (ventana(x) for x in "abcd")
        servicio = constelacion_servicio.Servicio.__new__(constelacion_servicio.Servicio)
        servicio.momento, servicio.vivas, servicio.ojo = "lista", dict(enumerate((quieta, movida, grande, cerrada))), mock.Mock()
        servicio.c = {"estrellas": [estrella, estrella, {**estrella, "max": 3}, estrella]}
        servicio.ojo.lista.return_value = [{**quieta, "geo": [60, 60, 640, 420]}, {**movida, "geo": [610, 405, 640, 420]}, {**grande, "geo": [0, 0, 1920, 1080]}]
        servicio.repasar()
        servicio.ojo.acomodar.assert_called_once_with([{"id": movida["id"], **estrella}])
        servicio.momento, servicio.ojo.lista = "cerrando", mock.Mock(side_effect=AssertionError("ya no hay nada que repasar"))
        servicio.repasar()


if __name__ == "__main__":
    unittest.main()
