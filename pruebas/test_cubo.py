"""El Cubo: las hojas de Papel, lo que cambia cada cara y que todo regrese al salir."""

import json
import os
import socket
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from apoyo import RAIZ, CasaDePrueba
from escritorio import Escritorio, dbus, espera

from andromeda import comun, cubo, hojas

CARAS = RAIZ / "usr/share/andromeda/caras"


class SistemaDeMentira(threading.Thread):
    """andromeda-cerrojos.service, visto desde afuera: anota lo que le piden y sabe cuántos siguen en la línea."""

    def __init__(self, ruta):
        super().__init__(daemon=True)
        self.enchufe = socket.socket(socket.AF_UNIX)
        self.enchufe.bind(str(ruta))
        self.enchufe.listen()
        self.pedidos, self.vivos, self.puede = [], [], True
        self.camino = {"tor": True, "avance": 100, "paises": ["IS", "RO", "CH"]}

    def run(self):
        while True:
            try:
                s, _ = self.enchufe.accept()
            except OSError:
                return
            threading.Thread(target=self.atender, args=(s,), daemon=True).start()

    def atender(self, s):
        self.vivos.append(s)
        with s, s.makefile("r") as lector:
            for renglon in lector:
                orden, *cuales = renglon.split()
                self.pedidos.append(renglon.strip())
                s.sendall((json.dumps({"cerrado": {c: self.puede for c in cuales}} if orden == "cerrar" else self.camino) + "\n").encode())
        self.vivos.remove(s)


class Hojas(unittest.TestCase):
    def setUp(self):
        casa = CasaDePrueba()
        self.casa = casa.__enter__()
        self.addCleanup(casa.__exit__)

    def test_son_archivos_de_texto_en_documentos(self):
        hoja = hojas.guardar("Órbita lenta", "La noche es un vinilo\nque da vueltas")
        archivo = self.casa / "Documentos/Hojas/Órbita lenta.txt"
        self.assertEqual(archivo.read_text(encoding="utf-8"), "La noche es un vinilo\nque da vueltas\n")
        self.assertEqual(hojas.leer(hoja["nombre"])["texto"], "La noche es un vinilo\nque da vueltas")
        self.assertEqual([p.name for p in archivo.parent.iterdir()], [archivo.name], "sin archivos a medias")

    def test_sin_titulo_se_numeran(self):
        self.assertEqual([hojas.guardar("", str(n))["nombre"] for n in range(3)], ["Hoja", "Hoja 2", "Hoja 3"])

    def test_un_titulo_no_se_sale_de_la_carpeta(self):
        for malo in ("../../.bashrc", "/etc/passwd", "..", "a\0b", ". .", "x/../../y"):
            ruta = hojas.ruta(malo)
            if ruta is not None:
                self.assertEqual(ruta.parent, hojas.carpeta(), malo)
                self.assertFalse(ruta.name.startswith("."), malo)
        self.assertIsNone(hojas.ruta(".."))
        self.assertLessEqual(len(hojas.limpio("ñ" * 500)), hojas.LARGO)

    def test_no_pisa_lo_que_cambio_otro_programa(self):
        hoja = hojas.guardar("Coro", "uno")
        archivo = hojas.ruta("Coro")
        archivo.write_text("lo escribí en otro lado\n")
        os.utime(archivo, (time.time() + 5,) * 2)
        otra = hojas.guardar("Coro", "dos", hoja["cuando"])
        self.assertEqual(otra["nombre"], "Coro (la tuya)")
        self.assertEqual(hojas.leer("Coro")["texto"], "lo escribí en otro lado")
        self.assertEqual(hojas.leer(otra["nombre"])["texto"], "dos")
        # Si las dos dicen lo mismo, no hace falta apartar nada.
        self.assertEqual(hojas.guardar("Coro", "lo escribí en otro lado", hoja["cuando"])["nombre"], "Coro")

    def test_cambiar_el_titulo(self):
        hojas.guardar("Uno", "1")
        hojas.guardar("Dos", "2")
        self.assertEqual(hojas.renombrar("Uno", "Dos")["nombre"], "Dos 2")
        self.assertEqual(hojas.renombrar("Dos 2", "¿Y si…? / otra: vez")["nombre"], "¿Y si… otra vez")
        self.assertEqual(hojas.leer("¿Y si… otra vez")["texto"], "1")
        self.assertEqual(hojas.renombrar("Dos", "dos")["nombre"], "dos")
        self.assertEqual(hojas.renombrar("no existe", "x")["nombre"], "no existe")

    def test_la_pila_va_de_la_mas_reciente_a_la_mas_vieja(self):
        for n, nombre in enumerate(("vieja", "media", "nueva")):
            hojas.guardar(nombre, nombre * 2)
            os.utime(hojas.ruta(nombre), (1000 + n,) * 2)
        (hojas.carpeta() / "foto.jpg").write_bytes(b"\xff\xd8")
        (hojas.carpeta() / ".oculta.txt").write_text("x")
        self.assertEqual([h["nombre"] for h in hojas.lista()], ["nueva", "media", "vieja"])
        self.assertEqual(hojas.lista()[0]["asoma"], "nuevanueva")

    def test_al_cambiar_de_idioma_sigue_la_misma_carpeta(self):
        (self.casa / "Documentos/Sheets").mkdir(parents=True)
        self.assertEqual(hojas.carpeta().name, "Sheets")

    def test_sin_carpeta_no_hay_hojas(self):
        self.assertEqual(hojas.lista(), [])
        self.assertEqual(hojas.leer("nada"), {"nombre": "", "texto": "", "cuando": 0})
        self.assertEqual(hojas.tirar("nada"), {"tirada": False})

    def test_mandarla_a_mis_letras_no_pierde_la_anterior(self):
        hojas.guardar("Coro", "uno")
        self.assertTrue(hojas.a_letras("Coro")["copiada"])
        carpeta = self.casa / "Música/Letras"
        hojas.guardar("Coro", "dos")
        hojas.a_letras("Coro")
        self.assertEqual((carpeta / "Coro.txt").read_text(), "dos\n")
        self.assertEqual(sorted(p.read_text() for p in carpeta.iterdir()), ["dos\n", "uno\n"])

    def test_texto_raro(self):
        for texto in ("", "\n\n", "🎸" * 50, "a\r\nb", "\u202e", "x" * (hojas.TOPE + 5)):
            nombre = hojas.guardar("", texto)["nombre"]
            self.assertEqual(hojas.leer(nombre)["texto"], texto[:hojas.TOPE].replace("\r\n", "\n").removesuffix("\n"), repr(texto[:9]))


class Ajustes(unittest.TestCase):
    def setUp(self):
        casa = CasaDePrueba()
        casa.__enter__()
        self.addCleanup(casa.__exit__)

    def test_solo_acepta_lo_que_existe(self):
        antes = cubo.ajustes("papel")
        cubo.guardar("papel", {"internet": "tal vez", "avisos": "si", "hoja": 3, "cafe": "x", "nada": 1, "contar": 0})
        self.assertEqual(cubo.ajustes("papel"), antes)
        cubo.guardar("papel", {"internet": "normal", "hoja": "noche", "cafe": 12})
        self.assertEqual((cubo.ajustes("papel")["internet"], cubo.ajustes("papel")["hoja"], cubo.ajustes("papel")["cafe"]), ("normal", "noche", 12))

    def test_guarda_solo_lo_que_cambiaste(self):
        cubo.guardar("papel", {"hoja": "crema", "letra": "maquina"})
        self.assertEqual(comun.leer_json(cubo.ruta_config()), {"papel": {"hoja": "crema"}})
        cubo.guardar("papel", {"hoja": "blanca"})
        self.assertEqual(comun.leer_json(cubo.ruta_config()), {})

    def test_un_archivo_roto_no_estorba(self):
        cubo.ruta_config().parent.mkdir(parents=True)
        for roto in ("", "[1]", '{"papel": 3}', '{"papel": {"avisos": null}}'):
            cubo.ruta_config().write_text(roto)
            self.assertEqual(cubo.ajustes("papel"), cubo.DE_FABRICA["papel"])

    def test_de_fabrica_papel_es_silencio(self):
        a = cubo.ajustes("papel")
        self.assertEqual((a["avisos"], a["internet"], a["energia"]), (False, "no", "ahorro"))

    def test_en_el_escritorio_no_hay_nada_prestado(self):
        self.assertEqual(cubo.estado(), {"cara": "escritorio", "puesto": {}})


class DePuntaAPunta(Escritorio):
    PROGRAMA = "usr/bin/andromeda-cubo"
    CARPETA = "andromeda-cubo"

    def setUp(self):
        super().setUp()
        self.sistema = SistemaDeMentira(self.fingido / "ventanilla")
        self.addCleanup(self.sistema.enchufe.close)
        self.sistema.start()
        entorno = mock.patch.dict(os.environ, {"ANDROMEDA_CERROJOS": str(self.fingido / "ventanilla")})
        entorno.start()
        self.addCleanup(entorno.stop)

    def entrar(self):
        """El servicio de verdad, con una ventana de Papel. Si se suelta la conexión, la ventana se cerró."""
        servicio, bus = self.servir(), dbus.bus.BusConnection(os.environ["DBUS_SESSION_BUS_ADDRESS"])
        self.addCleanup(bus.close)
        espera(lambda: bus.name_has_owner(cubo.NOMBRE_BUS))
        self.ventana = conexion, remoto = self.llamar(cubo.NOMBRE_BUS, cubo.OBJETO)
        self.assertEqual(json.loads(remoto.Entrar("papel"))["cara"], "papel")
        espera(lambda: (e := cubo.estado())["cara"] == "papel" and not e["esperando"])
        return servicio, conexion, remoto

    def test_calla_todo_y_lo_devuelve_al_salir(self):
        servicio, _, remoto = self.entrar()
        self.assertEqual(self.diarios("pide"), ["avisos", "energia"])
        self.assertEqual(self.diarios("perfil"), ["power-saver"])
        self.assertTrue(cubo.estado()["puesto"]["internet"])
        self.assertEqual((self.sistema.pedidos, len(self.sistema.vivos)), (["cerrar internet"], 1))
        self.assertEqual(json.loads(remoto.Salir())["cara"], "escritorio")
        espera(lambda: self.diarios("suelta") == ["avisos", "energia"] and not self.sistema.vivos)
        self.assertFalse(cubo.ruta_estado().exists())
        self.assertIsNone(servicio.poll(), "devolver lo prestado no debe tirar el servicio")

    def test_si_la_ventana_se_cierra_de_golpe_tambien(self):
        _, conexion, _ = self.entrar()
        conexion.close()
        espera(lambda: self.diarios("suelta") == ["avisos", "energia"] and not self.sistema.vivos)
        self.assertEqual(cubo.estado()["cara"], "escritorio")

    def test_si_el_servicio_se_muere_tambien(self):
        servicio, _, _ = self.entrar()
        servicio.kill()
        servicio.wait(10)
        espera(lambda: self.diarios("suelta") == ["avisos", "energia"] and not self.sistema.vivos)
        self.soltar()
        self.assertFalse(cubo.ruta_estado().exists())

    def test_si_no_se_pudo_lo_dice(self):
        self.sistema.puede = False
        self.entrar()
        self.assertFalse(cubo.estado()["puesto"]["internet"])

    def test_sin_quien_lo_cierre_tambien_lo_dice(self):
        (self.fingido / "ventanilla").unlink()
        self.entrar()
        self.assertFalse(cubo.estado()["puesto"]["internet"])

    def test_si_quien_lo_cierra_se_cae_se_le_pide_otra_vez(self):
        self.entrar()
        self.sistema.vivos[0].shutdown(socket.SHUT_RDWR)
        espera(lambda: self.sistema.pedidos == ["cerrar internet"] * 2 and len(self.sistema.vivos) == 1)
        # Y si ya no hay quien lo cierre, no se dice que está cerrado.
        self.sistema.puede = False
        self.sistema.vivos[0].shutdown(socket.SHUT_RDWR)
        espera(lambda: not cubo.estado()["puesto"]["internet"])

    def test_cambiar_de_opinion_se_aplica_al_momento(self):
        _, _, remoto = self.entrar()
        remoto.Ajustar("papel", json.dumps({"internet": "normal"}))
        espera(lambda: not self.sistema.vivos)
        espera(lambda: self.diarios("pide") == ["avisos", "avisos", "energia", "energia"] and self.diarios("suelta") == ["avisos", "energia"])
        self.assertFalse(cubo.estado()["puesto"]["internet"])
        # Lo que no se pide prestado no mueve nada.
        remoto.Ajustar("papel", json.dumps({"hoja": "noche"}))
        self.assertEqual(self.diarios("suelta"), ["avisos", "energia"])

    def test_una_cara_que_no_existe(self):
        _, _, remoto = self.entrar()
        with self.assertRaises(dbus.DBusException):
            remoto.Entrar("escritorio")

    def test_el_comando(self):
        self.entrar()
        dice = subprocess.run([sys.executable, "-B", str(RAIZ / self.PROGRAMA)], capture_output=True, text=True, check=True, env={**os.environ, "NO_COLOR": "1"}).stdout
        for algo in ("Papel", "te esperan en el escritorio", "apagado", "ahorro"):
            self.assertIn(algo, dice)
        self.assertNotIn("no se pudo", dice)
        subprocess.run([sys.executable, "-B", str(RAIZ / self.PROGRAMA), "salir"], capture_output=True, check=True)
        self.assertEqual(cubo.estado()["cara"], "escritorio")


@unittest.skipUnless(CARAS.is_dir(), "esta imagen salió sin caras")
class Caras(unittest.TestCase):
    def test_cada_ventana_esta_completa(self):
        for cara in cubo.VENTANAS:
            with self.subTest(cara):
                self.assertTrue((CARAS / cara / "main.qml").is_file())
                self.assertIn(cara, cubo.CARAS)
                self.assertIn(cara, cubo.DE_FABRICA)
                acceso = (RAIZ / f"usr/share/applications/andromeda-{cara}.desktop").read_text()
                self.assertIn(f"Exec=/usr/libexec/andromeda-cara {cara}\n", acceso)

    def test_lo_de_fabrica_es_valido(self):
        for cara, ajustes in cubo.DE_FABRICA.items():
            for clave, valor in ajustes.items():
                self.assertTrue(cubo.vale(cara, clave, valor), f"{cara}.{clave}")

    def test_la_ventana_solo_usa_ajustes_que_existen(self):
        """Un ajuste mal escrito en el QML se perdería sin avisar."""
        import re
        for cara in cubo.VENTANAS:
            texto = "\n".join(p.read_text(encoding="utf-8") for p in Path(CARAS / cara).glob("*.qml"))
            usados = set(re.findall(r"\b(?:raiz\.a|ajustes|a)\.([a-z_]+)\b", texto)) - {"text", "opacity", "error"}
            pedidos = set(re.findall(r"(?:ajustar|cambio)\(\{ ([a-z_]+):", texto))
            self.assertFalse((usados | pedidos) - set(cubo.DE_FABRICA[cara]), cara)


if __name__ == "__main__":
    unittest.main()
