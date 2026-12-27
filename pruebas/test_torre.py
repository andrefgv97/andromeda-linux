"""La torre de Cabinas: las tiras de los encargos, el agente que las atiende por MCP y el servicio que lo
cuenta todo. El piloto que se despierta solo va en test_pilotos.py."""

import io
import json
import os
import re
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from apoyo import RAIZ, CasaDePrueba, cargar
from escritorio import Escritorio, dbus, espera

from andromeda import cabina_mcp, cabinas, cubo, encargos, tomas


class ConCabina(unittest.TestCase):
    def setUp(self):
        casa = CasaDePrueba()
        self.casa = Path(os.path.realpath(casa.__enter__()))
        self.addCleanup(casa.__exit__)
        self.ordenes, self.avisos = [], []
        for modulo, nombre, falsa in ((cabinas, "sistema", lambda *o: self.ordenes.append(" ".join(o)) or mock.Mock(returncode=0, stdout="", stderr="")),
                                      (encargos.comun, "avisar", lambda *a, **k: self.avisos.append(a[0]))):
            parche = mock.patch.object(modulo, nombre, side_effect=falsa)
            parche.start()
            self.addCleanup(parche.stop)
        self.cancion = self.casa / "Música/Canción"
        self.cancion.mkdir(parents=True)
        (self.cancion / "letra.txt").write_text("verso uno")
        cabinas.nueva("Verso", [(str(self.cancion), "rw")])
        cabinas.nueva("Portada", internet=False)


class Tiras(ConCabina):
    def test_de_la_bahia_a_tu_carpeta(self):
        tira = encargos.nuevo("  Rimas   para «nebulosa»\nque no sean obvias\x07 ")
        self.assertEqual((tira["numero"], tira["texto"], tira["estado"]), (1, "Rimas para «nebulosa»\nque no sean obvias", "espera"))
        encargos.mandar(1, "verso")
        self.assertEqual(self.ordenes, ["start --no-block andromeda-cabina@verso.service"], "sin piloto, solo se abre la cabina")
        self.assertEqual((encargos.en("verso")["leido"], encargos.en("portada")), (0, None))
        self.assertGreater(encargos.leer("verso")["leido"], 0)
        encargos.avance("verso", "Busco  las que\nterminan en -osa")
        self.assertEqual(encargos.en("verso")["avance"], "Busco las que terminan en -osa")
        encargos.entregar("verso", "Quedaron doce.")
        self.assertEqual((encargos.lista()[0]["estado"], encargos.en("verso"), self.avisos), ("llego", None, ["Verso aterrizó"]))
        encargos.quedarme(1)
        self.assertEqual((encargos.lista(), encargos.siguiente()), ([], 2))
        self.assertEqual(encargos.nuevo("Otra")["numero"], 2, "los números no se repiten")
        encargos.nuevo("Y otra")
        encargos.tirar(2, prestado=True)
        self.assertEqual(encargos.siguiente(), 4, "ya salió otra después: ese número se queda gastado")
        encargos.tirar(3, prestado=True)
        self.assertEqual(encargos.siguiente(), 3)

    def test_una_a_la_vez_por_cabina(self):
        encargos.nuevo("Uno")
        encargos.nuevo("Dos")
        encargos.mandar(1, "verso")
        with self.assertRaises(cabinas.Fallo) as error:
            encargos.mandar(2, "verso")
        self.assertEqual((error.exception.clave, encargos.lista()[1]["estado"]), ("ocupada", "espera"))
        encargos.mandar(1, "portada")
        encargos.mandar(2, "verso")
        self.assertEqual([(e["numero"], e["cabina"]) for e in encargos.lista()], [(1, "portada"), (2, "verso")])

    def test_repetir_lleva_lo_que_le_dijiste(self):
        encargos.nuevo("Rimas")
        encargos.mandar(1, "verso")
        encargos.entregar("verso", "Van seis.")
        encargos.repetir(1, "Más raras")
        tira = encargos.en("verso")
        self.assertEqual((tira["nota"], tira["vueltas"], tira["entrega"]), ("Más raras", 2, ""))

    def test_no_me_sirve_deja_la_carpeta_como_estaba(self):
        cabinas.guardar_antes(cabinas.leer("verso"))
        encargos.nuevo("Cambia el verso")
        encargos.mandar(1, "verso")
        (self.cancion / "letra.txt").write_text("otro verso")
        cabinas.guardar_cierre(cabinas.leer("verso"))
        encargos.entregar("verso", "Cambié el verso.")
        hecho = encargos.entrega(1)
        self.assertEqual([(c["que"], c["ruta"]) for c in hecho["cambios"]], [("cambiado", "letra.txt")])
        with mock.patch.object(cabinas, "a_la_papelera", side_effect=lambda r: os.unlink(r)):
            encargos.no_sirve(1)
        self.assertEqual(((self.cancion / "letra.txt").read_text(), encargos.lista()), ("verso uno", []))

    def test_en_tomas_te_quedas_con_la_copia(self):
        conf = cabinas.leer("verso")
        conf["carpetas"][0]["modo"] = "tomas"
        cabinas.guardar(conf)
        toma = tomas.empezar(cabinas.leer("verso"))
        encargos.nuevo("Cambia el verso")
        encargos.mandar(1, "verso")
        (tomas.copia("verso", toma, "Canción") / "letra.txt").write_text("otro verso")
        encargos.entregar("verso", "Listo.")
        self.assertEqual(((self.cancion / "letra.txt").read_text(), encargos.entrega(1)["cuantos"]), ("verso uno", 1), "tu carpeta no cambia hasta que digas")
        encargos.quedarme(1)
        self.assertEqual((self.cancion / "letra.txt").read_text(), "otro verso")

    def test_cerrar_la_cabina_regresa_la_tira(self):
        encargos.nuevo("Rimas")
        encargos.mandar(1, "verso")
        cabinas.cerrar("verso")
        self.assertEqual((encargos.lista()[0]["estado"], encargos.lista()[0]["cabina"]), ("espera", ""))
        self.assertIn("stop --no-block andromeda-piloto@verso.service", self.ordenes)

    def test_un_archivo_roto_no_estorba(self):
        encargos.ruta().parent.mkdir(parents=True, exist_ok=True)
        for roto in ("", "[1]", '{"tiras": 3}', '{"tiras": [{"numero": "x"}, 5, {"numero": 4, "estado": "vuela", "texto": 8}], "siguiente": "z"}'):
            encargos.ruta().write_text(roto)
            for tira in encargos.lista():
                self.assertEqual(tira["texto"], "")
            self.assertGreater(encargos.nuevo("Sigue")["numero"], 0)

    def test_muchos_a_la_vez(self):
        hilos = [threading.Thread(target=encargos.nuevo, args=(f"Encargo {n}",)) for n in range(20)]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
        self.assertEqual(sorted(e["numero"] for e in encargos.lista()), list(range(1, 21)))

    def test_el_comando(self):
        programa = cargar("usr/bin/andromeda-cabina")

        def corre(*argumentos):
            with mock.patch.object(sys, "argv", ["andromeda-cabina", *argumentos]), mock.patch("sys.stdout", io.StringIO()) as sale:
                programa.main()
            return sale.getvalue()
        self.assertIn("en la bahía", corre("encargo", "Rimas para nebulosa"))
        self.assertIn("Verso", corre("encargo", "Otra", "cosa", "--a", "Verso"))
        self.assertEqual([(e["texto"], e["cabina"]) for e in json.loads(corre("encargos", "--json"))["encargos"]], [("Rimas para nebulosa", ""), ("Otra cosa", "verso")])
        encargos.entregar("verso", "Ya está.")
        self.assertIn("Ya está.", corre("entrega", "2"))
        corre("quedarme", "2")
        self.assertIn("01", corre("encargos"))


class Agente(ConCabina):
    def conversar(self, *usos):
        """Lo que contesta la cabina «verso» a cada (herramienta, datos)."""
        mensajes = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"clientInfo": {"name": "agente-de-prueba"}}}]
        mensajes += [{"jsonrpc": "2.0", "id": n + 1, "method": "tools/call", "params": {"name": nombre, "arguments": datos}} for n, (nombre, datos) in enumerate(usos)]
        salida = io.StringIO()
        cabina_mcp.Servidor("verso").servir(io.StringIO("".join(json.dumps(m) + "\n" for m in mensajes)), salida)
        hechos = [json.loads(r)["result"] for r in salida.getvalue().splitlines()]
        self.assertIn("«encargo»", hechos[0]["instructions"])
        return [(h["content"][0]["text"], h["isError"]) for h in hechos[1:]]

    def test_lee_cuenta_y_entrega(self):
        encargos.nuevo("Rimas para «nebulosa»")
        encargos.mandar(1, "verso", "que sean raras")
        lee, cuenta, entrega, otra = self.conversar(("encargo", {}), ("avance", {"frase": "Voy en la quinta"}), ("entregar", {"resumen": "Van diez."}), ("encargo", {}))
        self.assertIn("Encargo 01: Rimas para «nebulosa»", lee[0])
        self.assertIn("que sean raras", lee[0])
        self.assertEqual((cuenta[1], entrega[1], otra), (False, False, ("No hay ningún encargo para esta cabina por ahora.", False)))
        tira = encargos.lista()[0]
        self.assertEqual((tira["avance"], tira["entrega"], tira["estado"]), ("Voy en la quinta", "Van diez.", "llego"))
        self.assertEqual(encargos.agente("verso"), "agente-de-prueba")

    def test_se_queda_atento(self):
        threading.Timer(0.8, lambda: (encargos.nuevo("Llegué tarde"), encargos.mandar(1, "verso"))).start()
        antes = time.monotonic()
        (lee, _), = self.conversar(("encargo", {"esperar": 20}))
        self.assertIn("Llegué tarde", lee)
        self.assertLess(time.monotonic() - antes, 5)

    def test_si_no_pudo_lo_dice(self):
        encargos.nuevo("Vuela")
        encargos.mandar(1, "verso")
        self.conversar(("entregar", {"resumen": "No tengo alas.", "no_pude": True}))
        tira = encargos.lista()[0]
        self.assertEqual((tira["entrega"], bool(tira["fallo"]), self.avisos), ("No tengo alas.", True, ["Verso no llegó"]))

    def test_sin_encargo_no_hay_que_entregar(self):
        self.assertEqual([mal for _, mal in self.conversar(("avance", {"frase": "x"}), ("entregar", {"resumen": "x"}))], [True, True])


class Torre(Escritorio):
    PROGRAMA = "usr/bin/andromeda-cubo"
    CARPETA = "andromeda-cubo"

    def setUp(self):
        super().setUp()
        cabinas.nueva("Verso", internet=False)
        self.servir()
        bus = dbus.bus.BusConnection(os.environ["DBUS_SESSION_BUS_ADDRESS"])
        self.addCleanup(bus.close)
        espera(lambda: bus.name_has_owner(cubo.NOMBRE_BUS))
        self.ventana = self.llamar(cubo.NOMBRE_BUS, cubo.OBJETO)
        self.assertEqual(json.loads(self.ventana[1].Entrar("torre"))["cara"], "torre")
        self.torre = dbus.Interface(self.ventana[1], cubo.NOMBRE_BUS + ".Torre")

    def hacer(self, orden, **datos):
        return json.loads(self.torre.Hacer(orden, json.dumps(datos)))

    def test_mirar_y_encargar(self):
        vista = json.loads(self.torre.Mirar())
        self.assertEqual([(c["titulo"], c["estado"], c["piloto"]) for c in vista["cabinas"]], [("Verso", None, "")])
        self.assertEqual((vista["tiras"], [p["id"] for p in vista["pilotos"]]), ([], ["claude", "codex"]))
        self.assertEqual(self.hacer("encargar", texto="Rimas")["listo"]["numero"], 1)
        self.assertEqual(self.hacer("mandar", numero=1, cabina="verso")["listo"]["estado"], "vuela")
        self.assertEqual(self.hacer("mandar", numero=9, cabina="verso")["error"], "no-existe")
        self.assertEqual(self.hacer("formatear")["error"], "otro")
        luego = json.loads(self.torre.Mirar())
        self.assertEqual((luego["tiras"][0]["cabina"], luego["siguiente"], luego["cabinas"][0]["examen"]), ("verso", 2, False))
        ordenes = self.hacer("conectar", cabina="verso")["listo"]
        self.assertEqual([ordenes[q] for q in ("claude", "codex")], [f"{q} mcp add cabina-verso -- andromeda cabina mcp verso" for q in ("claude", "codex")])


@unittest.skipUnless((RAIZ / "usr/share/andromeda/caras/torre").is_dir(), "esta imagen salió sin caras")
class Ventana(unittest.TestCase):
    def test_cada_pieza_del_tablero_trae_su_color_y_su_relieve(self):
        cara = RAIZ / "usr/share/andromeda/caras/torre"
        texto = "\n".join(p.read_text(encoding="utf-8") for p in cara.glob("*.qml"))
        piezas = {p for renglon in re.findall(r"cual: ([^;\n]+)", texto) for p in re.findall(r'"([a-z]+[01]?)"', renglon)}
        self.assertGreater(len(piezas), 8)
        for pieza in piezas:
            for archivo in (f"{pieza}.webp", f"{pieza}-r.webp"):
                self.assertTrue((cara / "imagenes" / archivo).is_file(), archivo)

    @unittest.skipUnless(dbus, "hace falta D-Bus en Python")
    def test_todo_lo_que_pide_la_ventana_existe(self):
        """Una orden mal escrita en el QML no haría nada, y nadie se enteraría."""
        from andromeda import torre
        cara = RAIZ / "usr/share/andromeda/caras/torre"
        texto = "\n".join(p.read_text(encoding="utf-8") for p in cara.glob("*.qml"))
        pedidas = set(re.findall(r'hacer\("([a-z-]+)"', texto))
        self.assertGreater(len(pedidas), 8)
        self.assertFalse(pedidas - set(torre.ORDENES))


if __name__ == "__main__":
    unittest.main()
