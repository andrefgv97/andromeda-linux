"""Cabinas sin pantalla: qué carpetas se pueden compartir, deshacer lo que hizo el agente,
el cursor de cada agente, las combinaciones de teclas y la conversación MCP."""

import io
import json
import os
import shutil
import unittest
from pathlib import Path
from unittest import mock

from apoyo import RAIZ, CasaDePrueba, cargar

from andromeda import cabina_mcp, cabinas, cursores, ei, ocupado

cabina = cargar("usr/bin/andromeda-cabina")


class ConCasa(unittest.TestCase):
    def setUp(self):
        self._casa = CasaDePrueba()
        self.casa = Path(os.path.realpath(self._casa.__enter__()))
        self.addCleanup(self._casa.__exit__)
        self.cancion = self.casa / "Música" / "Canción"
        (self.cancion / "tomas").mkdir(parents=True)
        (self.cancion / "letra.txt").write_text("verso uno")
        (self.cancion / "tomas" / "1.flac").write_bytes(b"uno")
        os.symlink("/etc/passwd", self.cancion / "enlace")


class Compartir(ConCasa):
    def test_nunca_todo_ni_lo_privado(self):
        (self.casa / ".ssh").mkdir()
        (self.casa / ".config" / "algo").mkdir(parents=True)
        os.symlink(self.casa / ".ssh", self.casa / "parece inocente")
        for ruta, clave in ((self.casa, "demasiado"), (self.casa.parent, "demasiado"), ("/", "demasiado"), (self.casa / ".ssh", "privada"),
                            (self.casa / ".config" / "algo", "privada"), (self.casa / "parece inocente", "privada"), (self.casa / "no existe", "otro")):
            with self.subTest(ruta=str(ruta)), self.assertRaises(cabinas.Fallo) as f:
                cabinas.puede_compartirse(str(ruta))
            self.assertEqual(f.exception.clave, clave)
        self.assertEqual(cabinas.puede_compartirse(str(self.cancion)), self.cancion)

    def test_nombres(self):
        self.assertEqual(cabinas.nombre_seguro("Mezcla de Órbita (2)!"), "mezcla-de-orbita-2")
        self.assertEqual(cabinas.nombre_seguro("../../etc"), "etc")
        self.assertEqual(cabinas.nombre_seguro("日本"), "")
        self.assertIsNone(cabinas.leer("../x"))
        uno = cabinas.nueva("Mezcla")
        self.assertEqual((uno["nombre"], uno["color"]), ("mezcla", "violeta"))
        self.assertEqual(cabinas.nueva("Otra")["color"], "cian")
        with self.assertRaises(cabinas.Fallo):
            cabinas.nueva("mezcla")
        self.addCleanup(setattr, cabinas, "sistema", cabinas.sistema)
        cabinas.sistema = lambda *a: None
        cabinas.borrar("mezcla")
        self.assertEqual([c["nombre"] for c in cabinas.todas()], ["otra"])


class Deshacer(ConCasa):
    def setUp(self):
        super().setUp()
        self.papelera = []
        self.addCleanup(setattr, cabinas, "a_la_papelera", cabinas.a_la_papelera)

        def tirar(ruta):
            self.papelera.append(os.path.relpath(ruta, self.cancion))
            shutil.rmtree(ruta) if os.path.isdir(ruta) and not os.path.islink(ruta) else os.unlink(ruta)
        cabinas.a_la_papelera = tirar
        self.conf = cabinas.nueva("Mezcla", [(str(self.cancion), "rw")])
        cabinas.guardar_antes(self.conf)

    def cambios(self):
        return [(c["que"], c["ruta"]) for c in cabinas.cambios("mezcla")]

    def foto(self):
        return {r: (os.readlink(self.cancion / r) if os.path.islink(self.cancion / r) else (self.cancion / r).read_bytes() if (self.cancion / r).is_file() else None)
                for r in cabinas._arbol(self.cancion)}

    def test_sin_tocar_nada(self):
        self.assertEqual(self.cambios(), [])
        os.utime(self.cancion / "letra.txt", (1, 1))          # otra fecha, mismo contenido: no es un cambio
        self.assertEqual(self.cambios(), [])

    def test_vuelve_a_estar_igual(self):
        antes = self.foto()
        (self.cancion / "letra.txt").write_text("otra cosa")
        shutil.rmtree(self.cancion / "tomas")
        (self.cancion / "demos" / "a").mkdir(parents=True)
        (self.cancion / "demos" / "a" / "x").write_text("x")
        os.unlink(self.cancion / "enlace")
        (self.cancion / "enlace").write_text("ahora soy un archivo")
        self.assertEqual(self.cambios(), [("nuevo", "demos"), ("cambiado", "enlace"), ("cambiado", "letra.txt"), ("borrado", "tomas")])
        self.assertEqual(len(cabinas.deshacer("mezcla")), 4)
        self.assertEqual(self.foto(), antes)
        self.assertEqual(self.cambios(), [])
        self.assertEqual(sorted(self.papelera), ["demos", "enlace", "letra.txt"])

    def test_lo_pendiente_sobrevive_a_abrirla_otra_vez(self):
        (self.cancion / "letra.txt").write_text("cambio sin revisar")
        cabinas.guardar_antes(self.conf)                       # como al volver a abrir la cabina
        self.assertEqual(self.cambios(), [("cambiado", "letra.txt")])
        cabinas.aceptar("mezcla")
        cabinas.guardar_antes(self.conf)
        self.assertEqual(self.cambios(), [])

    def test_lo_que_cambias_despues_de_cerrar_es_tuyo(self):
        (self.cancion / "letra.txt").write_text("la cambió el agente")
        (self.cancion / "demos" / "a").mkdir(parents=True)
        (self.cancion / "demos" / "a" / "x").write_text("x")
        (self.cancion / "demos" / "y").write_text("y")
        cabinas.guardar_cierre(self.conf)                      # como al cerrar la cabina
        self.assertEqual(self.cambios(), [("nuevo", "demos"), ("cambiado", "letra.txt")])
        (self.cancion / "mio.txt").write_text("de la persona")
        (self.cancion / "demos" / "mio.txt").write_text("de la persona, en la carpeta del agente")
        shutil.rmtree(self.cancion / "tomas")                  # lo borró la persona
        del_agente = [("nuevo", "demos/a"), ("nuevo", "demos/y"), ("cambiado", "letra.txt")]
        self.assertEqual(self.cambios(), del_agente)
        cabinas.guardar_antes(self.conf)                       # la abre otra vez sin haber revisado
        self.assertEqual(self.cambios(), del_agente)
        cabinas.guardar_cierre(self.conf)
        self.assertEqual(len(cabinas.deshacer("mezcla")), 3)
        self.assertEqual(sorted(self.papelera), ["demos/a", "demos/y", "letra.txt"])
        self.assertNotEqual((self.cancion / "letra.txt").read_text(), "la cambió el agente")
        self.assertTrue((self.cancion / "mio.txt").exists() and (self.cancion / "demos" / "mio.txt").exists())
        self.assertFalse((self.cancion / "tomas").exists())
        self.assertEqual(self.cambios(), [])

    def test_si_sigues_tu_el_trabajo_del_agente_ya_es_tuyo(self):
        (self.cancion / "letra.txt").write_text("la cambió el agente")
        cabinas.guardar_cierre(self.conf)
        (self.cancion / "letra.txt").write_text("y la persona siguió escribiendo")
        self.assertEqual(self.cambios(), [])
        self.assertFalse(cabinas.mal_cerrada("mezcla"))
        (cabinas.carpeta("mezcla") / "cierre.json").unlink()   # se fue la luz con la cabina abierta
        self.assertTrue(cabinas.mal_cerrada("mezcla"))
        self.assertEqual(self.cambios(), [("cambiado", "letra.txt")])

    def test_solo_leer_no_guarda_antes(self):
        conf = cabinas.nueva("Lectora", [(str(self.cancion), "ro")])
        cabinas.guardar_antes(conf)
        self.assertFalse((cabinas.carpeta("lectora") / "antes").exists())


class Fader(ConCasa):
    def test_lo_que_dice_el_fader(self):
        self.assertEqual([cabinas.fuerza_de({"fuerza": f}) for f in (0, 5, 42.4, 100, 900, "x", None)], [5, 5, 42, 100, 100, 100, 100])
        self.assertEqual(cabinas.fuerza_de({}), 100)
        self.assertEqual(cabinas.reparto(100, 8), ["CPUWeight=100", "IOWeight=100", "CPUQuota="])        # sin tope
        self.assertEqual(cabinas.reparto(25, 8), ["CPUWeight=25", "IOWeight=25", "CPUQuota=200%"])       # dos núcleos de ocho
        self.assertEqual([cabinas.cuadros_de(f) for f in (5, 20, 50, 100)], [5, 12, 30, 60])

    def test_se_guarda_aunque_este_cerrada(self):
        cabinas.nueva("Mezcla")
        with mock.patch.object(cabinas, "hablar") as hablar:
            self.assertEqual(cabinas.poner_fuerza("mezcla", 35), 35)
        hablar.assert_not_called()
        self.assertEqual(cabinas.fuerza_de(cabinas.leer("mezcla")), 35)

    def test_solo_pausa_a_las_demas_y_las_devuelve(self):
        pausas = {"mezcla": "", "portada": "", "correos": ""}
        for titulo in ("Mezcla", "Portada", "Correos", "Cerrada"):
            cabinas.nueva(titulo)

        def hablar(nombre, pedido):
            pausas[nombre] = "persona" if pedido["valor"] else ""
        with mock.patch.object(cabinas, "estado", lambda n: {"pausa": pausas[n]} if n in pausas else None), mock.patch.object(cabinas, "hablar", hablar):
            self.assertTrue(cabinas.solo("portada"))
            self.assertEqual(pausas, {"mezcla": "persona", "portada": "", "correos": "persona"})
            self.assertTrue(cabinas.solo("mezcla"))                 # cambia a otra sin pasar por «todas»
            self.assertEqual(pausas, {"mezcla": "", "portada": "persona", "correos": "persona"})
            self.assertFalse(cabinas.solo("mezcla"))
            self.assertEqual(set(pausas.values()), {""})
            with self.assertRaises(cabinas.Fallo):
                cabinas.solo("cerrada")


class Teclas(unittest.TestCase):
    def test_combinaciones(self):
        self.assertEqual(ei.combinacion("ctrl+s"), [29, 31])
        self.assertEqual(ei.combinacion("Ctrl + Mayús + Z"), [29, 42, 44])
        self.assertEqual(ei.combinacion("ctrl++"), [29, 13])
        self.assertEqual(ei.combinacion("Return"), [28])
        for mala in ("", "ctrl+nada", "hola"):
            with self.assertRaises(ValueError):
                ei.combinacion(mala)


class Grabando(unittest.TestCase):
    def nodo(self, estado="running", **props):
        return {"info": {"state": estado, "props": {k.replace("_", "."): v for k, v in props.items()}}}

    def test_que_cuenta_como_grabar(self):
        graba = {"media_class": "Stream/Input/Audio", "node_name": "ardour"}
        self.assertTrue(ocupado.grabando([self.nodo(**graba)]))
        self.assertTrue(ocupado.grabando([self.nodo(client_api="jack", node_name="ardour")]))
        self.assertFalse(ocupado.grabando([]))
        self.assertFalse(ocupado.grabando([self.nodo("idle", **graba)]))
        self.assertFalse(ocupado.grabando([self.nodo(media_class="Stream/Input/Audio", node_name="andromeda-semefue")]))
        self.assertFalse(ocupado.grabando([self.nodo(media_class="Stream/Input/Audio", node_name="plasmashell", stream_monitor="true")]))
        self.assertFalse(ocupado.grabando([self.nodo(media_class="Stream/Output/Audio", node_name="firefox")]))


@unittest.skipUnless(cursores.BASE.is_dir(), "sin el tema de cursores Breeze")
class Cursores(unittest.TestCase):
    def test_flecha_del_color_de_la_cabina(self):
        dibujo, x, y = cursores.flecha(cursores.COLORES["cian"])
        original = next(i for i in cursores.leer((cursores.BASE / "default").read_bytes()) if i[0] == 24)
        self.assertEqual((dibujo.size, (x, y)), (original[1:3], original[3:5]))     # la punta sigue en su lugar
        r, _, b, a = dibujo.getpixel((x + 2, y + 6))
        self.assertGreater(b, r)                           # cian, no negro
        self.assertEqual(a, 255)

    def test_la_ventana_usa_los_mismos_colores(self):
        qml = (RAIZ / "usr/share/plasma/plasmoids/org.andromeda.cabinas/contents/ui/main.qml").read_text(encoding="utf-8")
        for nombre, rgb in cursores.COLORES.items():
            self.assertIn('%s: "#%02X%02X%02X"' % (nombre, *rgb), qml)


class Conversacion(ConCasa):
    def setUp(self):
        super().setUp()
        cabinas.nueva("Mezcla", [(str(self.cancion), "rw")], internet=False)
        self.pedidos = []
        captura = self.casa / "c.png"
        captura.write_bytes(b"\x89PNG de mentira")

        def hablar(nombre, pedido, espera=0):
            self.pedidos.append(pedido)
            if pedido["hacer"] == "ver":
                return {"listo": True, "archivo": str(captura)}
            if pedido.get("x") == 666:
                return {"error": "espera", "mensaje": "La persona tomó el control."}
            return {"listo": True, "x": 10, "y": 20}
        for nombre, falsa in (("hablar", hablar), ("estado", lambda n: {"lista": True})):
            self.addCleanup(setattr, cabinas, nombre, getattr(cabinas, nombre))
            setattr(cabinas, nombre, falsa)

    def conversar(self, *mensajes):
        salida = io.StringIO()
        cabina_mcp.Servidor("mezcla").servir(io.StringIO("".join((m if isinstance(m, str) else json.dumps(m)) + "\n" for m in mensajes)), salida)
        return [json.loads(linea) for linea in salida.getvalue().splitlines()]

    def test_saludo_herramientas_y_uso(self):
        pedir = lambda n, metodo, **p: {"jsonrpc": "2.0", "id": n, "method": metodo, "params": p}  # noqa: E731
        r = self.conversar(
            pedir(1, "initialize", protocolVersion="2025-06-18", capabilities={}), {"jsonrpc": "2.0", "method": "notifications/initialized"},
            pedir(2, "tools/list"), pedir(3, "tools/call", name="clic", arguments={"x": 5, "y": 6, "ver": True}),
            pedir(4, "tools/call", name="escribir", arguments={"texto": "hola", "ver": False}), pedir(5, "tools/call", name="clic", arguments={"x": 666, "y": 1}),
            pedir(6, "tools/call", name="borrar_todo"), pedir(7, "nada"), "esto no es json", pedir(8, "ping"))
        self.assertEqual([m.get("id") for m in r], [1, 2, 3, 4, 5, 6, 7, None, 8])
        self.assertEqual(r[0]["result"]["protocolVersion"], "2025-06-18")
        self.assertIn("~/Canción (puedes escribir)", r[0]["result"]["instructions"])
        self.assertIn("No tiene internet", r[0]["result"]["instructions"])
        nombres = {h["name"] for h in r[1]["result"]["tools"]}
        self.assertLessEqual({"ver", "clic", "escribir", "tecla", "abrir", "arrastrar", "rueda"}, nombres)
        for h in r[1]["result"]["tools"]:
            self.assertLessEqual(set(h["inputSchema"]["required"]), set(h["inputSchema"]["properties"]))
        self.assertEqual([c["type"] for c in r[2]["result"]["content"]], ["text", "image"])
        self.assertEqual([c["type"] for c in r[3]["result"]["content"]], ["text"])
        self.assertTrue(r[4]["result"]["isError"])
        self.assertIn("error", r[5])
        self.assertEqual(r[6]["error"]["code"], -32601)
        self.assertEqual(self.pedidos[0], {"x": 5, "y": 6, "hacer": "clic"})
        self.assertFalse({"toma_nueva", "toma_nota"} & nombres)

    def test_en_tomas(self):
        conf = cabinas.leer("mezcla")
        conf["carpetas"][0]["modo"] = "tomas"
        cabinas.guardar(conf)
        cabinas.hablar = lambda nombre, pedido, espera=0: self.pedidos.append(pedido) or {"listo": True, "toma": 2}
        pedir = lambda n, metodo, **p: {"jsonrpc": "2.0", "id": n, "method": metodo, "params": p}  # noqa: E731
        r = self.conversar(pedir(1, "initialize"), pedir(2, "tools/list"), pedir(3, "tools/call", name="toma_nueva", arguments={"nota": "Coro más lento", "ver": False, "persona": True}),
                           pedir(4, "tools/call", name="toma_nota", arguments={"nota": "Con más bajo"}))
        self.assertIn("~/Canción (una copia: puedes escribir)", r[0]["result"]["instructions"])
        self.assertIn("toma_nueva", r[0]["result"]["instructions"])
        self.assertLessEqual({"toma_nueva", "toma_nota"}, {h["name"] for h in r[1]["result"]["tools"]})
        self.assertIn("toma 2", r[2]["result"]["content"][0]["text"])
        self.assertEqual(self.pedidos, [{"nota": "Coro más lento", "hacer": "toma"}, {"nota": "Con más bajo", "hacer": "nota"}])        # «persona» no es cosa del agente


if __name__ == "__main__":
    unittest.main()
