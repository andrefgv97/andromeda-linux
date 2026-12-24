"""La pared de Juegos: de dónde salen los canales, cómo se abren y los controles que la mueven."""

import json
import os
import sqlite3
import struct
import unittest
from pathlib import Path

from apoyo import RAIZ, CasaDePrueba
from escritorio import Escritorio, dbus, espera

from andromeda import constelaciones, cubo, juegos

CARA = RAIZ / "usr/share/andromeda/caras/juegos"
EVENTO = struct.Struct("llHHi")

KSTART = '''#!/bin/sh
echo "$*" >> "$FINGIDO/abiertos"
'''


def acf(ident, nombre, jugado=0, estado=4):
    return f'"AppState"\n{{\n\t"appid"\t\t"{ident}"\n\t"name"\t\t"{nombre}"\n\t"StateFlags"\t\t"{estado}"\n\t"LastPlayed"\t\t"{jugado}"\n\t"UserConfig"\n\t{{\n\t\t"language"\t\t"latam"\n\t}}\n}}\n'


def atajos(*cuales):
    """Un shortcuts.vdf como los de Steam."""
    def campo(clave, valor):
        return b"\x01" + clave.encode() + b"\0" + valor.encode() + b"\0" if isinstance(valor, str) else b"\x02" + clave.encode() + b"\0" + struct.pack("<I", valor)
    sale = b"\0shortcuts\0"
    for n, juego in enumerate(cuales):
        sale += b"\0" + str(n).encode() + b"\0" + b"".join(campo(k, v) for k, v in juego.items()) + b"\0tags\0\x01" + b"0\0favorite\0\x08\x08"
    return sale + b"\x08\x08"


def escribir(ruta, datos=b"\xff\xd8"):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(datos.encode() if isinstance(datos, str) else datos)
    return str(ruta)


def acceso(carpeta, ident, **datos):
    datos = {"Type": "Application", "Name": ident, "Exec": ident, "Categories": "Game;", **datos}
    escribir(Path(carpeta) / f"{ident}.desktop", "[Desktop Entry]\n" + "".join(f"{k}={v}\n" for k, v in datos.items()))


class ConCasa(unittest.TestCase):
    def setUp(self):
        casa = CasaDePrueba()
        self.casa = casa.__enter__()
        self.addCleanup(casa.__exit__)
        self.steam = self.casa / ".local/share/Steam"
        self.vacio = constelaciones.Menu([])

    def lista(self, menu=None, **ajustes):
        return juegos.lista({**cubo.DE_FABRICA["juegos"], **ajustes}, menu or self.vacio)

    def nombres(self, *a, **k):
        return [j["nombre"] for j in self.lista(*a, **k)]


class Steam(ConCasa):
    def setUp(self):
        super().setUp()
        escribir(self.steam / "steamapps/appmanifest_10.acf", acf(10, "Uno", 100))

    def test_los_instalados_de_todos_los_discos(self):
        otro = self.casa / "Juegos aparte"
        escribir(self.steam / "steamapps/libraryfolders.vdf", f'"libraryfolders"\n{{\n\t"0"\n\t{{\n\t\t"path"\t\t"{self.steam}"\n\t}}\n\t"1"\n\t{{\n\t\t"path"\t\t"{otro}"\n\t\t"apps"\n\t\t{{\n\t\t\t"20"\t\t"5"\n\t\t}}\n\t}}\n\t"2"\n\t{{\n\t\t"path"\t\t"/no/conectado"\n\t}}\n}}\n')
        escribir(otro / "steamapps/appmanifest_20.acf", acf(20, 'El \\"Dos\\"', 200))
        # Uno a medio bajar, y lo que Steam instala para que otros corran.
        escribir(self.steam / "steamapps/appmanifest_30.acf", acf(30, "A medias", 300, 1026))
        for n, nombre in enumerate(("Proton 11.0", "Proton Experimental", "Steam Linux Runtime 4.0", "Steamworks Common Redistributables")):
            escribir(self.steam / f"steamapps/appmanifest_4{n}.acf", acf(40 + n, nombre, 900))
        self.assertEqual([(j["id"], j["nombre"], j["jugado"]) for j in self.lista()], [("steam:20", 'El "Dos"', 200), ("steam:10", "Uno", 100)])

    def test_una_misma_biblioteca_con_dos_nombres_sale_una_vez(self):
        (self.casa / ".steam").mkdir()
        (self.casa / ".steam/steam").symlink_to(self.steam)
        self.assertEqual(self.nombres(), ["Uno"])

    def test_las_imagenes_que_steam_ya_bajo(self):
        cache = self.steam / "appcache/librarycache"
        # El acomodo de antes, todo junto; y el de ahora, una carpeta por juego y otra adentro.
        vieja = escribir(cache / "10_library_hero.jpg")
        self.assertEqual(self.lista()[0]["arte"], {"heroe": vieja})
        nuevas = {"heroe": escribir(cache / "10/a1b2c3/library_hero.jpg"), "logo": escribir(cache / "10/logo.png"), "cartel": escribir(cache / "10/d4/library_600x900.jpg"), "cabeza": escribir(cache / "10/library_header.jpg")}
        escribir(cache / "10/logo.json", "{}")
        self.assertEqual(self.lista()[0]["arte"], nuevas)
        # La que tú le pusiste va primero.
        suya = escribir(self.steam / "userdata/77/config/grid/10_hero.png")
        self.assertEqual(self.lista()[0]["arte"], {**nuevas, "heroe": suya})

    def test_los_que_anadiste_a_mano(self):
        ident = 0xF1E2D3C4
        escribir(self.steam / "userdata/77/config/shortcuts.vdf", atajos({"appid": ident, "AppName": "Mi emulador", "Exe": '"/usr/bin/emu"', "LastPlayTime": 500, "IsHidden": 0}, {"appid": 7, "AppName": "Escondido", "Exe": "x", "IsHidden": 1}))
        cartel = escribir(self.steam / f"userdata/77/config/grid/{ident}p.png")
        primero = self.lista()[0]
        self.assertEqual((primero["nombre"], primero["jugado"], primero["arte"]), ("Mi emulador", 500, {"cartel": cartel}))
        self.assertEqual(juegos.orden_para(primero["id"], self.vacio), ["kstart", "--application", "steam", "--url", f"steam://rungameid/{ident << 32 | 0x02000000}"])
        self.assertNotIn("Escondido", self.nombres())

    def test_archivos_rotos_no_estorban(self):
        for n, roto in enumerate((b"", b"{{{{", b'"AppState" { "appid" "', b'"AppState" "x" }}}', b"\xff\xfe\0\x01" * 40, b'"AppState"\n{\n"appid" "../../x"\n"name" "Malo"\n"StateFlags" "4"\n}')):
            escribir(self.steam / f"steamapps/appmanifest_9{n}.acf", roto)
        bueno = atajos({"appid": 5, "AppName": "Bueno"})
        for corte in (0, 1, 12, len(bueno) // 2, len(bueno) - 3):
            escribir(self.steam / "userdata/77/config/shortcuts.vdf", bueno[:corte])
            self.assertIn("Uno", self.nombres(), corte)
        escribir(self.steam / "userdata/77/config/shortcuts.vdf", b"\0a\0" * 5000)
        self.assertEqual(self.nombres(), ["Uno"])
        escribir(self.steam / "steamapps/libraryfolders.vdf", '"libraryfolders" "nada"')
        self.assertIsInstance(self.lista(), list)


class Lutris(ConCasa):
    def base(self, *filas, columnas="id INTEGER PRIMARY KEY, name TEXT, slug TEXT, runner TEXT, installed INTEGER, lastplayed INTEGER, hidden INTEGER"):
        raiz = self.casa / ".local/share/lutris"
        raiz.mkdir(parents=True)
        with sqlite3.connect(raiz / "pga.db") as base:
            base.execute(f"CREATE TABLE games ({columnas})")
            base.executemany(f"INSERT INTO games VALUES ({','.join('?' * len(filas[0]))})", filas)
        base.close()
        return raiz

    def test_los_instalados(self):
        raiz = self.base((1, "Isla", "isla", "wine", 1, 50, 0), (2, "Sin instalar", "sin", "wine", 0, 0, 0), (3, "Oculto", "oculto", "linux", 1, 0, 1), (4, "De Steam", "steam", "steam", 1, 0, 0), (5, "Otro", "otro", "linux", 1, None, None))
        portada = escribir(raiz / "coverart/isla.jpg")
        todos = self.lista()
        self.assertEqual([(j["id"], j["nombre"], j["jugado"]) for j in todos], [("lutris:1", "Isla", 50), ("lutris:5", "Otro", 0)])
        self.assertEqual(todos[0]["arte"], {"cartel": portada})
        self.assertEqual(juegos.orden_para("lutris:1", self.vacio), ["kstart", "--application", "net.lutris.Lutris", "--url", "lutris:rungameid/1"])

    def test_una_base_de_otra_version_o_rota(self):
        raiz = self.base((1, "Vieja", "vieja", 1), columnas="id INTEGER PRIMARY KEY, name TEXT, slug TEXT, installed INTEGER")
        self.assertEqual(self.nombres(), ["Vieja"])
        (raiz / "pga.db").write_bytes(b"no soy una base" * 99)
        self.assertEqual(self.nombres(), [])


class DelMenu(ConCasa):
    def setUp(self):
        super().setUp()
        self.menu = self.casa / "menu"

    def leido(self):
        return constelaciones.Menu([self.menu])

    def test_solo_los_juegos_y_las_tiendas_al_final(self):
        acceso(self.menu, "steam", Name="Steam", Categories="Network;FileTransfer;Game;")
        acceso(self.menu, "zorro", Name="Zorro")
        acceso(self.menu, "abeja", **{"Name": "Bee", "Name[es]": "Abeja", "Icon": "abeja"})
        acceso(self.menu, "editor", Categories="Audio;")
        acceso(self.menu, "ayudante", NoDisplay="true")
        # Esta misma pared, y la otra entrada de Steam que trae Bazzite.
        acceso(self.menu, "andromeda-juegos", Name="Juegos")
        acceso(self.menu, "bazzite-steam-bpm", Name="Steam Big Picture Mode")
        todos = self.lista(self.leido())
        self.assertEqual([(j["id"], j["nombre"], j["icono"], j["tienda"]) for j in todos], [("app:abeja", "Abeja", "abeja", False), ("app:zorro", "Zorro", "", False), ("app:steam", "Steam", "", True)])

    def test_un_acceso_que_solo_abre_uno_de_steam_no_se_repite(self):
        escribir(self.steam / "steamapps/appmanifest_10.acf", acf(10, "Uno", 100))
        acceso(self.menu, "Uno", Exec="steam steam://rungameid/10")
        acceso(self.menu, "Dos", Exec="steam steam://rungameid/99")
        self.assertEqual(self.nombres(self.leido()), ["Uno", "Dos"])

    def test_solo_abre_lo_que_esta_en_la_lista(self):
        acceso(self.menu, "zorro")
        acceso(self.menu, "editor", Categories="Audio;")
        menu = self.leido()
        self.assertEqual(juegos.orden_para("app:zorro", menu), ["kstart", "--application", "zorro"])
        for malo in ("app:editor", "app:nada", "zorro", "steam:1", "steam:10; reboot", "", "app:../../x"):
            self.assertIsNone(juegos.orden_para(malo, menu), malo)

    def test_el_orden(self):
        for nombre in ("aguila", "Árbol", "beta", "casa"):
            acceso(self.menu, nombre, Name=nombre.capitalize())
        menu = self.leido()
        self.assertEqual(self.nombres(menu), ["Aguila", "Árbol", "Beta", "Casa"], "sin haber jugado, por su nombre; los acentos no los mandan al final")
        self.assertEqual(self.nombres(menu, jugados={"app:casa": 5, "app:beta": 9}), ["Beta", "Casa", "Aguila", "Árbol"])
        self.assertEqual(self.nombres(menu, jugados={"app:casa": 5}, grande="app:aguila"), ["Aguila", "Casa", "Árbol", "Beta"])


class Mandos(unittest.TestCase):
    """Con un control de mentira: un archivo por el que pasan los mismos bytes que manda el kernel."""

    def setUp(self):
        try:
            from andromeda import mando
        except ImportError as falta:
            self.skipTest(str(falta))
        casa = CasaDePrueba()
        self.raiz = casa.__enter__()
        self.addCleanup(casa.__exit__)
        escribir(self.raiz / "proc/bus/input/devices", """\
N: Name="Teclado"
H: Handlers=sysrq kbd event0 leds
B: KEY=402000000 3803078f800d001 feffffdfffefffff fffffffffffffffe

N: Name="Control"
H: Handlers=event7 js0
B: KEY=7cdb000000000000 0 0 0 0
B: ABS=3003f

N: Name="Mouse"
H: Handlers=mouse0 event1
B: KEY=1f0000 0 0 0 0

""")
        self.ruta = self.raiz / "dev/input/event7"
        self.ruta.parent.mkdir(parents=True)
        os.mkfifo(self.ruta)
        self.oido = []
        self.mandos = mando.Mandos(lambda *que: self.oido.append(que), self.raiz)
        self.addCleanup(self.mandos.parar)
        self.assertEqual(mando.conectados(self.raiz), [self.ruta])
        self.mandos.empezar()
        self.control = os.open(self.ruta, os.O_WRONLY)

    def manda(self, *eventos):
        from gi.repository import GLib
        os.write(self.control, b"".join(EVENTO.pack(0, 0, *e) for e in eventos))
        while GLib.MainContext.default().iteration(False):
            pass
        oido, self.oido[:] = list(self.oido), []
        return oido

    def test_los_botones(self):
        self.addCleanup(os.close, self.control)
        # A se aprieta, se repite y se suelta; entre medio, lo que no es un botón.
        self.assertEqual(self.manda((1, 0x130, 1), (0, 0, 0), (1, 0x130, 2), (1, 0x130, 0), (1, 30, 1)), [("a", True), ("a", False)])

    def test_la_palanca_y_la_cruceta(self):
        self.addCleanup(os.close, self.control)
        self.assertEqual(self.manda((3, 0, 9000)), [], "un empujoncito no cuenta")
        self.assertEqual(self.manda((3, 0, 30000)), [("derecha", True)])
        self.assertEqual(self.manda((3, 0, 14000), (3, 0, 25000)), [], "y no tiembla en la orilla")
        self.assertEqual(self.manda((3, 0, -32000)), [("derecha", False), ("izquierda", True)])
        self.assertEqual(self.manda((3, 0, 0), (3, 0x11, -1), (3, 0x11, 0)), [("izquierda", False), ("arriba", True), ("arriba", False)])

    def test_si_se_desconecta_empujando(self):
        self.manda((3, 1, 32767))
        os.close(self.control)
        from gi.repository import GLib
        while GLib.MainContext.default().iteration(False):
            pass
        self.assertEqual((self.oido, self.mandos.abiertos), ([("abajo", False)], {}))

    def test_los_que_no_son_controles(self):
        self.addCleanup(os.close, self.control)
        from andromeda import mando
        escribir(self.raiz / "proc/bus/input/devices", "")
        self.assertEqual(mando.conectados(self.raiz), [])
        self.assertEqual(mando.conectados(self.raiz / "nada"), [])


class DelCubo(Escritorio):
    PROGRAMA = "usr/bin/andromeda-cubo"
    CARPETA = "andromeda-cubo"
    FINGIDOS = {"kstart": KSTART}

    def setUp(self):
        super().setUp()
        escribir(self.casa.ruta / ".local/share/Steam/steamapps/appmanifest_10.acf", acf(10, "Uno", 100))
        self.servir()
        bus = dbus.bus.BusConnection(os.environ["DBUS_SESSION_BUS_ADDRESS"])
        espera(lambda: bus.name_has_owner(cubo.NOMBRE_BUS))
        bus.close()
        self.conexion, self.remoto = self.llamar(cubo.NOMBRE_BUS, cubo.OBJETO)
        self.pared = dbus.Interface(self.remoto.proxy_object, f"{cubo.NOMBRE_BUS}.Juegos")

    def abiertos(self):
        archivo = self.fingido / "abiertos"
        return archivo.read_text().splitlines() if archivo.exists() else []

    def test_entrar_pide_silencio_y_todo_el_rendimiento(self):
        self.remoto.Entrar("juegos")
        espera(lambda: (e := cubo.estado())["cara"] == "juegos" and not e["esperando"])
        self.assertEqual((self.diarios("pide"), self.diarios("perfil")), (["avisos", "energia"], ["performance"]))
        self.conexion.close()
        espera(lambda: self.diarios("suelta") == ["avisos", "energia"])

    def test_la_lista_y_abrir_uno(self):
        self.assertIn(("steam:10", "Uno", 100), [(j["id"], j["nombre"], j["jugado"]) for j in json.loads(self.pared.Lista())])
        self.assertFalse(self.pared.Lanzar("steam:11"))
        self.assertTrue(self.pared.Lanzar("steam:10"))
        espera(lambda: self.abiertos() == ["--application steam --url steam://rungameid/10"])
        # Queda como el último que jugaste, aunque Steam todavía no lo anote.
        self.assertGreater(next(j for j in json.loads(self.pared.Lista()) if j["id"] == "steam:10")["jugado"], 100)

    def test_quitar_y_poner_en_la_grande(self):
        ajustes = json.loads(self.remoto.Ajustar("juegos", json.dumps({"quitados": ["steam:10"], "grande": "noche", "tapiz": "vino", "records": {"selenite": 12}})))
        self.assertEqual((ajustes["quitados"], ajustes["grande"], ajustes["tapiz"], ajustes["records"]), (["steam:10"], "noche", "vino", {"selenite": 12}))
        self.assertEqual(json.loads(self.remoto.Ajustar("juegos", json.dumps({"tapiz": "liso"})))["tapiz"], "vino")
        # La ventana es quien los esconde: así, al regresarlos, ahí están.
        self.assertIn("steam:10", [j["id"] for j in json.loads(self.pared.Lista())])


@unittest.skipUnless(CARA.is_dir(), "esta imagen salió sin caras")
class LaPared(unittest.TestCase):
    def test_estan_todas_sus_piezas(self):
        import re
        texto = "\n".join(p.read_text(encoding="utf-8") for p in sorted(CARA.glob("*.qml")))
        for ruta in set(re.findall(r'"((?:imagenes|sonidos|sombras)/[\w.-]+\.\w+)"', texto)):
            self.assertTrue((CARA / ruta).is_file(), ruta)
        pared = (CARA / "main.qml").read_text(encoding="utf-8")
        muebles = re.findall(r'"(\w+)"', "".join(re.findall(r"(?:arriba|otras): (\[.*?\])", pared)))
        self.assertGreater(len(muebles), 8)
        for mueble in [*muebles, "grande"]:
            self.assertTrue((CARA / f"imagenes/tele-{mueble}.webp").is_file(), mueble)
        for tapiz in cubo.OPCIONES["juegos"]["tapiz"]:
            self.assertTrue((CARA / f"imagenes/tapiz-{tapiz}.webp").is_file(), tapiz)
        for sombra in CARA.glob("sombras/*.qsb"):
            self.assertIn(b"\x78", sombra.read_bytes()[:12], f"{sombra.name} no parece un shader de Qt")

    def test_los_jueguitos_del_comando_existen(self):
        import re
        canales = set(re.findall(r"^    (\w+): \{\n        nombre:", (CARA / "canales.js").read_text(encoding="utf-8"), re.MULTILINE))
        dichos = (RAIZ / "usr/bin/andromeda-cubo").read_text(encoding="utf-8").split("jueguitos que ya vienen:", 1)[1].split(".", 1)[0]
        self.assertEqual(set(re.findall(r"\w+", dichos)) - {"y"}, canales)


if __name__ == "__main__":
    unittest.main()
