"""La torre de Cabinas: las tiras de los encargos, el agente que las atiende por MCP, el piloto que se
despierta solo y el servicio que lo cuenta todo."""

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

# Un Claude Code de mentira: se conecta con lo que le den, lee su encargo, cuenta y entrega.
CLAUDE = '''#!/usr/bin/env python3
import json, os, subprocess, sys
de = sys.argv
assert "--strict-mcp-config" in de and de[de.index("--tools") + 1] == "" and de[de.index("--allowedTools") + 1] == "mcp__cabina", de
assert not os.listdir("."), "la carpeta no está vacía"
assert os.environ["CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT"] == os.environ["CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS"] == "0", "se cansaría de esperarte"
if os.environ.get("SE_CAE"): sys.exit(3)
suyo = json.loads(de[de.index("--mcp-config") + 1])["mcpServers"]["cabina"]
p = subprocess.Popen([suyo["command"], *suyo["args"]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
n = 0
def di(metodo, **parametros):
    global n; n += 1
    p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": n, "method": metodo, "params": parametros}) + "\\n"); p.stdin.flush()
    return json.loads(p.stdout.readline())["result"]
di("initialize", clientInfo={"name": "claude-code"})
usa = lambda nombre, **datos: di("tools/call", name=nombre, arguments=datos)["content"][0]["text"]
pide = usa("encargo")
usa("avance", frase="Ya leí lo que quieres")
if not os.environ.get("NO_ENTREGA"): usa("entregar", resumen="Hice esto: " + pide)
print("Listo, quedó.")
p.stdin.close()
'''


class ConCabina(unittest.TestCase):
    def setUp(self):
        casa = CasaDePrueba()
        self.casa = Path(os.path.realpath(casa.__enter__()))
        self.addCleanup(casa.__exit__)
        self.ordenes, self.avisos = [], []
        for modulo, nombre, falsa in ((cabinas, "sistema", lambda *o: self.ordenes.append(" ".join(o)) or mock.Mock(stdout="", stderr="")),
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
        self.assertEqual(encargos.lista(), [])
        self.assertEqual(encargos.nuevo("Otra")["numero"], 2, "los números no se repiten")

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


class Piloto(ConCabina):
    def setUp(self):
        super().setUp()
        self.programas = self.casa / ".local/bin"
        self.programas.mkdir(parents=True)
        for nombre, guion in (("claude", CLAUDE), ("andromeda", f'#!/bin/sh\nshift\nexec {sys.executable} -B {RAIZ}/usr/bin/andromeda-cabina "$@"\n')):
            (self.programas / nombre).write_text(guion)
            (self.programas / nombre).chmod(0o755)
        for parche in (mock.patch.dict(os.environ, {"PATH": f"{self.programas}:{os.environ['PATH']}"}), mock.patch.object(cabinas, "encender", return_value={})):
            parche.start()
            self.addCleanup(parche.stop)

    def test_de_fabrica_nadie(self):
        self.assertEqual(encargos.piloto_de(cabinas.leer("verso")), "")
        encargos.nuevo("Rimas")
        encargos.mandar(1, "verso")
        self.assertFalse([o for o in self.ordenes if "piloto" in o])
        with self.assertRaises(cabinas.Fallo):
            encargos.poner_piloto("verso", "rm -rf")

    def test_hace_el_encargo(self):
        encargos.poner_piloto("verso", "claude")
        encargos.nuevo("Rimas para «nebulosa»")
        encargos.mandar(1, "verso")
        self.assertIn("restart --no-block andromeda-piloto@verso.service", self.ordenes)
        self.assertEqual(encargos.volar("verso"), 0)
        tira = encargos.lista()[0]
        self.assertEqual((tira["estado"], tira["avance"], tira["fallo"]), ("llego", "Ya leí lo que quieres", ""))
        self.assertIn("Hice esto: Encargo 01: Rimas para «nebulosa»", tira["entrega"])

    def test_si_no_lo_entrega_vale_lo_que_dijo(self):
        encargos.poner_piloto("verso", "claude")
        encargos.nuevo("Rimas")
        encargos.mandar(1, "verso")
        with mock.patch.dict(os.environ, {"NO_ENTREGA": "1"}):
            encargos.volar("verso")
        self.assertEqual((encargos.lista()[0]["entrega"], encargos.lista()[0]["fallo"]), ("Listo, quedó.", ""))

    def test_si_se_cae_lo_dice(self):
        encargos.poner_piloto("verso", "claude")
        encargos.nuevo("Rimas")
        encargos.mandar(1, "verso")
        with mock.patch.dict(os.environ, {"SE_CAE": "1"}):
            self.assertEqual(encargos.volar("verso"), 3)
        self.assertIn("código 3", encargos.lista()[0]["fallo"])
        encargos.repetir(1)
        with mock.patch.dict(os.environ, {"SERVICE_RESULT": "signal"}):
            encargos.se_cayo("verso")
        self.assertIn("se cayó", encargos.lista()[0]["fallo"])

    def test_si_ya_no_esta_instalado(self):
        encargos.poner_piloto("verso", "claude")
        encargos.nuevo("Rimas")
        encargos.mandar(1, "verso")
        (self.programas / "claude").unlink()
        with mock.patch.object(encargos, "_buscar", return_value=""):
            encargos.volar("verso")
        self.assertIn("ya no está instalado", encargos.lista()[0]["fallo"])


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
        self.assertEqual((vista["tiras"], [p["id"] for p in vista["pilotos"]]), ([], ["claude"]))
        self.assertEqual(self.hacer("encargar", texto="Rimas")["listo"]["numero"], 1)
        self.assertEqual(self.hacer("mandar", numero=1, cabina="verso")["listo"]["estado"], "vuela")
        self.assertEqual(self.hacer("mandar", numero=9, cabina="verso")["error"], "no-existe")
        self.assertEqual(self.hacer("formatear")["error"], "otro")
        self.assertEqual(json.loads(self.torre.Mirar())["tiras"][0]["cabina"], "verso")
        self.assertIn("andromeda cabina mcp verso", self.hacer("conectar", cabina="verso")["listo"]["claude"])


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
