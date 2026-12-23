"""Agujero Negro: las listas, lo que decide y el servicio de punta a punta, haciendo de systemd-resolved."""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from apoyo import PYTHON, RAIZ, REPO, cargar
from andromeda import agujero

orden = cargar("usr/bin/andromeda-agujero")
interruptor = cargar("usr/libexec/andromeda-agujero-interruptor", "interruptor")
servicio = cargar("usr/libexec/andromeda-agujero", "agujero_servicio")

LISTAS = {"suave": ["anuncios.com", "mide.red"], "normal": ["pesado.net"], "estricta": ["dudoso.org"], "malware": ["estafa.top"],
          "adultos": ["solo-grandes.com"], "apuestas": ["apuesta.bet"], "social": ["redsocial.com"]}


def con_listas(carpeta):
    for nombre, nombres in LISTAS.items():
        (Path(carpeta) / f"{nombre}.bin").write_bytes(agujero.armar(nombres))
    (Path(carpeta) / "listas.json").write_text(json.dumps({"version": "2026.1"}))


def puestos(**cambios):
    d = json.loads(json.dumps(agujero.DE_FABRICA))
    d["categorias"].update(cambios.pop("categorias", {}))
    return {**d, **cambios}


class Decidir(unittest.TestCase):
    def setUp(self):
        self.carpeta = self.enterContext(tempfile.TemporaryDirectory())
        con_listas(self.carpeta)

    def filtro(self, **cambios):
        return agujero.Filtro(puestos(**cambios), self.carpeta)

    def test_los_nombres(self):
        for escrito, limpio in (("Ejemplo.COM.", "ejemplo.com"), ("ñandú.mx", "xn--and-6ma2c.mx"), ("localhost", ""), ("", ""), ("a b.com", ""), ("x" * 64 + ".com", ""), ("_dmarc.ejemplo.com", "_dmarc.ejemplo.com")):
            self.assertEqual(agujero.limpiar(escrito), limpio)
        for direccion in ("https://www.ejemplo.com/pagina?x=1", "http://yo:clave@www.ejemplo.com:8080/", "www.ejemplo.com/otra", " www.ejemplo.com "):
            self.assertEqual(agujero.de_una_direccion(direccion), "www.ejemplo.com")
        self.assertEqual(list(agujero.familia("a.b.com")), ["a.b.com", "b.com", "com"])

    def test_la_lista_compacta(self):
        nombres = [f"sitio{i}.com" for i in range(5000)]
        ruta = Path(self.carpeta) / "grande.bin"
        ruta.write_bytes(agujero.armar(nombres + nombres[:9]))
        lista = agujero.Lista(ruta)
        self.assertEqual(lista.cuantas, 5000)
        self.assertTrue(all(agujero.huella(n) in lista for n in nombres[::7]))
        self.assertFalse(any(agujero.huella(f"otro{i}.com") in lista for i in range(3000)))
        ruta.write_bytes(ruta.read_bytes()[:-3])
        with self.assertRaises(ValueError):
            agujero.Lista(ruta)

    def test_intensidad_y_categorias(self):
        suave, normal, estricta = (self.filtro(nivel=n) for n in agujero.NIVELES)
        for nombre, quienes in (("x.anuncios.com", (1, 1, 1)), ("pesado.net", (0, 1, 1)), ("dudoso.org", (0, 0, 1))):
            self.assertEqual([bool(f.decide(nombre)) for f in (suave, normal, estricta)], [bool(q) for q in quienes])
        self.assertEqual([normal.decide(n) for n in ("estafa.top", "www.solo-grandes.com", "apuesta.bet", "redsocial.com", "noanuncios.com", "com", "anuncios.com.mx")],
                         ["malware", "", "", "", "", "", ""])
        todo = self.filtro(categorias={"adultos": True, "apuestas": True, "social": True, "anuncios": False})
        self.assertEqual([todo.decide(n) for n in ("anuncios.com", "www.solo-grandes.com", "apuesta.bet", "redsocial.com")], ["", "adultos", "apuestas", "social"])

    def test_lo_permitido_y_el_canario(self):
        f = self.filtro(permitidos=["bueno.anuncios.com"])
        self.assertEqual([f.decide(n) for n in ("bueno.anuncios.com", "x.bueno.anuncios.com", "malo.anuncios.com", agujero.CANARIO)], ["", "", "anuncios", "canario"])

    def test_ajustes_rotos_quedan_como_de_fabrica(self):
        ruta = Path(self.carpeta) / "ajustes.json"
        with mock.patch.object(agujero, "AJUSTES", ruta):
            self.assertEqual(agujero.ajustes(), agujero.DE_FABRICA)
            ruta.write_text('{"nivel": "bestial", "categorias": {"social": true, "otra": true, "malware": "si"}, "permitidos": ["OK.com", 7, "no vale"], "pausa_hasta": "x"}')
            a = agujero.ajustes()
        self.assertEqual((a["nivel"], a["categorias"]["social"], a["categorias"]["malware"], a["permitidos"], a["pausa_hasta"]), ("normal", True, True, ["ok.com"], 0))
        self.assertNotIn("otra", a["categorias"])


@unittest.skipUnless((REPO / "build_files/listas.py").is_file(), "solo en la repo")
class Compactar(unittest.TestCase):
    def test_de_la_fuente_al_archivo(self):
        ficha = importlib.util.spec_from_file_location("listas", REPO / "build_files/listas.py")
        listas = importlib.util.module_from_spec(ficha)
        ficha.loader.exec_module(listas)
        relleno = {"light": 7, "multi": 9, "pro": 11}
        def bajar(ruta):
            suya = ruta.removeprefix("adblock/").removesuffix(".txt")
            propios = {"light": [d for d in listas.DEBE["suave"]] + ["github.com", "malo.github.com"], "nsfw": listas.DEBE["adultos"], "gambling.medium": listas.DEBE["apuestas"],
                       "social": [*listas.DEBE["social"], "youtube.com"]}.get(suya, [])
            return "[Adblock Plus]\n! Version: 2026.7\n" + "".join(f"||{n}^\n" for n in propios + [f"{'r' if suya in relleno else suya[0]}{i}.com" for i in range(relleno.get(suya, 5))]) + "@@||bueno.com^\n||con*comodin.com^\n"
        with tempfile.TemporaryDirectory() as c, mock.patch.object(listas, "bajar", bajar), mock.patch.object(sys, "argv", ["listas.py", c]), \
                mock.patch.object(listas, "CUALES", {k: (v[0], 3, 40) for k, v in listas.CUALES.items()}), contextlib.redirect_stdout(io.StringIO()) as dicho:
            listas.main()
            ficha = json.loads((Path(c) / "listas.json").read_text())
            f = agujero.Filtro(puestos(), c)
            self.assertEqual((ficha["version"], ficha["cuantas"]["normal"], ficha["cuantas"]["estricta"]), ("2026.7", 2, 2))      # solo lo que cada nivel añade
            self.assertEqual([bool(f.decide(n)) for n in ("www.google-analytics.com", "github.com", "malo.github.com", "bueno.com")], [True, False, True, False])
            self.assertTrue(agujero.Filtro(puestos(categorias={"social": True}), c).decide("youtube.com"))                          # en «redes sociales» sí vale
        self.assertIn("traía github.com: se quita", dicho.getvalue())


class DePuntaAPunta(unittest.TestCase):
    """El servicio de verdad, en otra carpeta; esta prueba le habla como systemd-resolved."""

    def setUp(self):
        c = self.c = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (c / "listas").mkdir()
        (c / "corre").mkdir()
        (c / "senal").mkdir()
        (c / "senal/agujero.9.9.0").touch()      # la que dejó uno que se cayó
        con_listas(c / "listas")
        ayer = (date.today() - timedelta(days=1)).isoformat()
        (c / "cuenta.json").write_text(json.dumps({"dias": {ayer: {"preguntas": 40, "por": {"anuncios": 12, "rara": 3}}, "2020-01-01": {"preguntas": 1, "por": {}}}}))
        self.entorno = {**os.environ, "ANDROMEDA_PYTHON": str(PYTHON), "ANDROMEDA_AGUJERO_LISTAS": str(c / "listas"), "ANDROMEDA_AGUJERO_AJUSTES": str(c / "etc/agujero.json"),
                        "ANDROMEDA_AGUJERO_CORRE": str(c / "corre"), "ANDROMEDA_AGUJERO_GANCHO": str(c / "gancho"), "ANDROMEDA_AGUJERO_SENAL": str(c / "senal"), "ANDROMEDA_AGUJERO_MEMORIA": str(c / "cuenta.json")}
        self.proceso = subprocess.Popen([sys.executable, "-B", str(RAIZ / "usr/libexec/andromeda-agujero")], env=self.entorno, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.proceso.stdout.close)
        self.addCleanup(self.proceso.wait)
        self.addCleanup(self.proceso.terminate)
        self.assertIn("listo", self.proceso.stdout.readline())
        self.conexiones = []

    def conectar(self, donde):
        s = socket.socket(socket.AF_UNIX)
        s.settimeout(5)
        s.connect(str(self.c / donde))
        self.addCleanup(s.close)
        return s

    @staticmethod
    def leer(s, hasta=b"\0"):
        junto = b""
        while not junto.endswith(hasta):
            junto += s.recv(1)
        return json.loads(junto[:-1])

    def preguntar(self, s, *nombres):
        s.sendall(json.dumps({"method": "io.systemd.Resolve.Hook.ResolveRecord", "parameters": {"question": [{"key": {"class": 1, "type": t, "name": n}} for n in nombres for t in (1, 28)]}}).encode() + b"\0")
        return self.leer(s)["parameters"].get("rcode")

    def pedir(self, que, **datos):
        s = self.conectar("corre/ventanilla")
        s.sendall(json.dumps({"pide": que, **datos}).encode() + b"\n")
        return self.leer(s, b"\n")

    def test_una_tarde_entera(self):
        filtro = self.conectar("gancho")
        filtro.sendall(b'{"method": "io.systemd.Resolve.Hook.QueryFilter", "more": true}\0')
        self.assertEqual(self.leer(filtro), {"parameters": {"filterLabelsMin": 2}, "continues": True})
        s = self.conectar("gancho")
        self.assertEqual([self.preguntar(s, n) for n in ("www.anuncios.com", "ejemplo.com", "estafa.top", agujero.CANARIO, "redsocial.com")], [3, None, 3, 3, None])
        e = self.pedir("estado")
        self.assertEqual((e["tragadas"], e["preguntas"], e["por"], e["listas"]["version"]), (2, 5, {"anuncios": 1, "malware": 1}, "2026.1"))
        self.assertEqual([d[1:] for d in e["semana"][-2:]], [[12, 40], [2, 5]])                 # la semana recuerda ayer, sin lo que no entiende

        # Quien mira ve los nombres al momento; nadie más, y no quedan escritos.
        ojo = self.conectar("corre/ventanilla")
        ojo.sendall(b'{"pide": "mirar"}\n')
        self.assertTrue(self.leer(ojo, b"\n")["listo"])
        self.preguntar(s, "sigue.mide.red")
        visto = self.leer(ojo, b"\n")
        self.assertEqual((visto["nombre"], visto["cual"]), ("sigue.mide.red", "anuncios"))

        # Permitir, cambiar de intensidad, categorías.
        self.assertEqual(self.pedir("permitir", nombre="https://mide.red/x")["permitidos"], ["mide.red"])
        self.assertIsNone(self.preguntar(s, "sigue.mide.red"))
        self.assertEqual(self.leer(filtro)["continues"], True)
        self.pedir("nivel", valor="suave")
        self.assertIsNone(self.preguntar(s, "pesado.net"))
        self.pedir("categoria", cual="social", valor=True)
        self.assertEqual(self.preguntar(s, "redsocial.com"), 3)
        self.assertEqual([self.pedir(*p)["error"] if len(p) == 1 else self.pedir(p[0], **p[1])["error"] for p in (("nada",), ("nivel", {"valor": "bestial"}), ("permitir", {"nombre": "hola"}), ("pausar", {"minutos": -1}))],
                         ["pedido", "pedido", "nombre", "pedido"])

        # En pausa, resolved deja de preguntar; al terminar, vuelve.
        for _ in range(2):
            self.leer(filtro)
        self.pedir("pausar", minutos=1 / 60)
        self.assertEqual(self.leer(filtro)["parameters"], {"filterDomains": []})
        self.assertIsNone(self.preguntar(s, "www.anuncios.com"))
        self.assertGreater(self.pedir("estado")["pausa_hasta"], 0)
        self.assertEqual(self.leer(filtro)["parameters"], {"filterLabelsMin": 2})
        self.assertEqual(self.preguntar(s, "www.anuncios.com"), 3)

        # Todo quedó escrito, y ningún nombre de los que se preguntaron.
        self.assertEqual(json.loads((self.c / "etc/agujero.json").read_text())["nivel"], "suave")
        time.sleep(1.2)
        senal, = (self.c / "senal").iterdir()    # siempre una sola
        _, tragadas, preguntas, pausa = senal.name.split(".")
        self.assertEqual((int(tragadas), int(preguntas), int(pausa)), (5, 10, 0))
        self.proceso.terminate()
        self.assertEqual(self.proceso.wait(5), 0)
        guardado = (self.c / "cuenta.json").read_text()
        self.assertNotRegex(guardado, r"\.(com|top|red|net)")
        self.assertFalse((self.c / "gancho").exists() or (self.c / "corre/ventanilla").exists() or list((self.c / "senal").iterdir()))

    def test_aguanta_basura(self):
        for basura in (b"hola\0", b"[]\0", b'{"method": 7}\0', b"x" * 70000):
            s = self.conectar("gancho")
            with contextlib.suppress(OSError):
                s.sendall(basura)
            s.close()
        s = self.conectar("gancho")
        s.sendall(b'{"method": "org.varlink.service.GetInfo"}\0')
        self.assertEqual(self.leer(s)["error"], "org.varlink.service.MethodNotFound")
        self.assertEqual(self.preguntar(s, "anuncios.com"), 3)

    def test_la_orden(self):
        def decir(*partes):
            with mock.patch.object(agujero, "VENTANILLA", self.c / "corre/ventanilla"), mock.patch.object(orden, "POLITICAS", self.c / "no-hay"), mock.patch.object(sys, "argv", ["andromeda-agujero", *partes]), \
                    contextlib.redirect_stdout(io.StringIO()) as dicho, contextlib.suppress(SystemExit):
                orden.main()
            return dicho.getvalue()
        self.assertIn("encendido en todo el equipo", decir())
        self.assertEqual(json.loads(decir("probar", "https://x.anuncios.com/a", "--json"))["cual"], "anuncios")
        self.assertIn("Deja pasar ejemplo.com.", decir("probar", "ejemplo.com"))
        self.assertGreater(json.loads(decir("pausa", "--json"))["pausa_hasta"], time.time() + 200)
        self.assertEqual(json.loads(decir("seguir", "--json"))["pausa_hasta"], 0)
        self.assertEqual(json.loads(decir("adultos", "on", "--json"))["categorias"]["adultos"], True)
        self.assertEqual(json.loads(decir("nivel", "strict", "--json"))["nivel"], "estricta")
        self.assertEqual(json.loads(decir("permitir", "???", "--json"))["error"], "nombre")


class QuienPuede(unittest.TestCase):
    def test_solo_quien_esta_en_la_pantalla(self):
        with tempfile.TemporaryDirectory() as c, mock.patch.object(servicio, "ASIENTOS", Path(c)):
            self.assertFalse(servicio.frente_al_equipo(1000))
            (Path(c) / "seat0").write_text("IS_SEAT0=1\nACTIVE=2\nACTIVE_UID=1000\nSESSIONS=2 7\n")
            self.assertEqual([servicio.frente_al_equipo(u) for u in (1000, 100, 1001)], [True, False, False])

    def test_apagado_lo_dice(self):
        with mock.patch.object(agujero, "VENTANILLA", Path("/no/hay")), mock.patch.object(orden, "POLITICAS", Path("/no/hay")), mock.patch.object(sys, "argv", ["x", "pausa", "--json"]), \
                contextlib.redirect_stdout(io.StringIO()) as dicho:
            orden.main()
        self.assertEqual(json.loads(dicho.getvalue())["error"], "apagado")


class Firefox(unittest.TestCase):
    def test_no_toca_lo_demas(self):
        with tempfile.TemporaryDirectory() as c, mock.patch.object(interruptor, "FIREFOX", Path(c) / "a/b/policies.json"):
            ruta = interruptor.FIREFOX
            interruptor.navegador(True)
            self.assertEqual(json.loads(ruta.read_text())["policies"]["ExtensionSettings"][interruptor.UBLOCK]["installation_mode"], "normal_installed")
            with mock.patch.object(orden, "POLITICAS", ruta):
                self.assertTrue(orden.navegador())
            interruptor.navegador(False)
            self.assertFalse(ruta.exists())
            ruta.write_text('{"policies": {"DisableTelemetry": true, "ExtensionSettings": {"otra@x": {}}}}')
            interruptor.navegador(True)
            interruptor.navegador(False)
            self.assertEqual(json.loads(ruta.read_text()), {"policies": {"DisableTelemetry": True, "ExtensionSettings": {"otra@x": {}}}})


if __name__ == "__main__":
    unittest.main()
