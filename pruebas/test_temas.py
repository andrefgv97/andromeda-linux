"""Los temas: que cada uno traiga todas sus piezas, que se lean bien y que cambiar de tema no toque
lo que cada quien puso a su gusto."""

import gzip
import json
import re
import unittest
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

from PIL import Image

from apoyo import RAIZ, CasaDePrueba, cargar

from andromeda import comun, fondos, temas

COMPARTIDO = RAIZ / "usr/share"
FORROS = COMPARTIDO / "andromeda/forros"
COMPLEMENTO = RAIZ / "usr/lib64/qt6/plugins/kf6/overlayicon/andromeda_forro.so"
PLASMA = Path("/usr/share/plasma/desktoptheme/default")         # el estilo de fábrica, si está


def ajustes(ruta):
    """Un archivo de ajustes de KDE → {«[grupo]»: {clave: valor}}."""
    grupos, actual = {}, {}
    for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
        if linea.startswith("["):
            actual = grupos.setdefault(linea.strip(), {})
        elif "=" in linea and not linea.startswith("#"):
            clave, valor = linea.split("=", 1)
            actual[clave.strip()] = valor.strip()
    return grupos


def dibujo(ruta):
    datos = Path(ruta).read_bytes()
    return ElementTree.fromstring(gzip.decompress(datos) if datos[:2] == b"\x1f\x8b" else datos)


def luminancia(color):
    v = [int(x) / 255 for x in color.split(",")[:3]]
    v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contraste(a, b):
    a, b = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (a + 0.05) / (b + 0.05)


class Piezas(unittest.TestCase):
    """Los archivos de cada tema."""

    def test_el_de_fabrica_va_primero_y_estan_los_demas(self):
        ids = [x["id"] for x in temas.lista()]
        self.assertEqual(ids[0], temas.DE_FABRICA)
        self.assertIn("lino", ids)
        self.assertEqual(len(ids), len(set(ids)))

    def test_cada_tema_trae_todo_lo_que_dice(self):
        for tema in temas.lista():
            with self.subTest(tema["id"]):
                paquete = COMPARTIDO / "plasma/look-and-feel" / tema["global"]
                self.assertEqual(json.loads((paquete / "metadata.json").read_text())["KPlugin"]["Id"], tema["global"])
                for vista in ("preview.png", "fullscreenpreview.jpg"):
                    self.assertGreater((paquete / "contents/previews" / vista).stat().st_size, 10_000)
                d = ajustes(paquete / "contents/defaults")
                self.assertEqual(d["[kdeglobals][General]"]["ColorScheme"], tema["colores"])
                self.assertEqual(d["[kdeglobals][Icons]"]["Theme"], tema["iconos"])
                self.assertEqual(d["[plasmarc][Theme]"]["name"], tema["estilo"])
                self.assertEqual(d["[kdeglobals][KDE]"]["widgetStyle"], "kvantum" if tema["kvantum"] else "Breeze")
                marco = d["[kwinrc][org.kde.kdecoration2]"]
                for clave, valor in tema["marco"].items():
                    self.assertEqual(marco[clave], valor)
                # Si un tema no dice su letra o su borde, se quedan los del tema anterior.
                self.assertIn("BorderSize", marco)
                for clave in ("font", "menuFont", "toolBarFont", "smallestReadableFont"):
                    self.assertTrue(d["[kdeglobals][General]"][clave].startswith(tema["letras"]["texto"] + ","))
                self.assertTrue(d["[kdeglobals][WM]"]["activeFont"].startswith(tema["letras"]["ventana"] + ","))
                self.assertTrue((COMPARTIDO / "color-schemes" / f"{tema['colores']}.colors").is_file())
                self.assertTrue((COMPARTIDO / "sounds" / tema["sonidos"] / "index.theme").is_file())
                fondo = tema["fondo"]
                self.assertTrue((COMPARTIDO / "plasma/wallpapers" / fondo["plugin"] / "contents/ui/main.qml").is_file())
                self.assertTrue((COMPARTIDO / "wallpapers" / fondo["fijo"] / "contents/images/3840x2160.jpg").is_file())
                if tema["kvantum"]:
                    carpeta = COMPARTIDO / "Kvantum" / tema["kvantum"]
                    self.assertTrue((carpeta / f"{tema['kvantum']}.kvconfig").is_file())
                    self.assertTrue((carpeta / f"{tema['kvantum']}.svg").is_file())
                    self.assertTrue((COMPARTIDO / "plasma/desktoptheme" / tema["estilo"] / "widgets/panel-background.svgz").is_file())
                if tema["marco"]["theme"].startswith("__aurorae__svg__"):
                    nombre = tema["marco"]["theme"].removeprefix("__aurorae__svg__")
                    self.assertTrue((COMPARTIDO / "aurorae/themes" / nombre / "decoration.svg").is_file())
                if tema["terminal"]:
                    perfil = ajustes(COMPARTIDO / "konsole" / f"{tema['terminal']}.profile")
                    self.assertTrue((COMPARTIDO / "konsole" / f"{perfil['[Appearance]']['ColorScheme']}.colorscheme").is_file())
                    self.assertEqual(perfil["[General]"]["Name"], temas.nombre_perfil(tema["terminal"]))

    def test_las_letras_vienen_con_su_licencia(self):
        letras = {f.name.split("-")[0] for f in (COMPARTIDO / "fonts/andromeda").iterdir()}
        licencias = {f.name.split("-")[0] for f in (COMPARTIDO / "licenses/andromeda-fonts").iterdir()}
        self.assertEqual(letras, letras & licencias)
        for tema in temas.lista():
            for letra in tema["letras"].values():
                self.assertTrue(letra == "Noto Sans" or letra.replace(" ", "") in letras, letra)

    def test_todo_se_lee_sobre_su_fondo(self):
        for tema in temas.lista():
            colores = ajustes(COMPARTIDO / "color-schemes" / f"{tema['colores']}.colors")
            for grupo in ("Button", "Complementary", "Header", "Selection", "Tooltip", "View", "Window"):
                c = colores[f"[Colors:{grupo}]"]
                with self.subTest(f"{tema['id']}: {grupo}"):
                    self.assertGreaterEqual(contraste(c["ForegroundNormal"], c["BackgroundNormal"]), 4.5)
                    self.assertGreaterEqual(contraste(c["ForegroundInactive"], c["BackgroundNormal"]), 3)

    def test_las_carpetas_se_leen_sobre_su_forro(self):
        """Cada forro lleva por nombre el fondo de las listas de su tema: así lo encuentra Archivos."""
        de = {}
        for tema in temas.lista():
            colores = ajustes(COMPARTIDO / "color-schemes" / f"{tema['colores']}.colors")["[Colors:View]"]
            de["".join(f"{int(x):02x}" for x in colores["BackgroundNormal"].split(","))] = (tema["id"], colores)
        hechos = sorted(x.name for x in FORROS.iterdir())
        self.assertIn("lino", [de[x][0] for x in hechos])
        for nombre in hechos:
            tema, colores = de[nombre]
            with self.subTest(tema):
                forro = ajustes(FORROS / nombre / "forro.ini")
                with Image.open(FORROS / nombre / forro["[Vista]"]["Material"]) as imagen:
                    self.assertGreaterEqual(min(imagen.size), 512)
                    # Del tamaño de una letra: lo que importa es lo claro o lo oscuro de lo que tiene detrás.
                    puntos = imagen.convert("RGB").resize([x // 16 for x in imagen.size], Image.Resampling.BOX).tobytes()
                manchas = list(zip(puntos[::3], puntos[1::3], puntos[2::3], strict=True))
                for clave, minimo in (("ForegroundNormal", 4.5), ("ForegroundInactive", 3)):
                    self.assertGreaterEqual(min(contraste(colores[clave], ",".join(map(str, x))) for x in manchas), minimo, clave)
                with Image.open(FORROS / nombre / forro["[Etiqueta]"]["Material"]) as imagen:
                    self.assertGreaterEqual(min(imagen.size), 256)

    @unittest.skipUnless(COMPLEMENTO.is_file(), "sin el complemento de Archivos, que se compila con la imagen")
    def test_el_forro_abre_con_el_qt_de_la_imagen(self):
        """Un complemento lleva escrito con qué Qt se hizo, y uno más viejo se niega a abrirlo."""
        mayor, menor = COMPLEMENTO.read_bytes().split(b"qt-project!\0", 1)[1][1:3]
        aqui = re.search(r"\.so\.(\d+)\.(\d+)", str((RAIZ / "usr/lib64/libQt6Core.so.6").resolve()))
        self.assertEqual(mayor, int(aqui[1]))
        self.assertLessEqual(menor, int(aqui[2]))

    def test_los_dibujos_estan_bien_hechos(self):
        """Sin nombres repetidos: Qt se queda con uno de los dos y avisa por cada uno."""
        for tema in temas.lista():
            carpetas = [COMPARTIDO / "plasma/desktoptheme" / tema["estilo"]]
            if tema["kvantum"]:
                carpetas += [COMPARTIDO / "Kvantum" / tema["kvantum"], COMPARTIDO / "aurorae/themes" / tema["colores"]]
            for ruta in (f for c in carpetas if RAIZ in c.parents or c.is_dir() for f in c.rglob("*.svg*")):
                if not ruta.is_relative_to(RAIZ) or tema["estilo"] == "default":
                    continue
                with self.subTest(str(ruta.relative_to(COMPARTIDO))):
                    ids = [e.get("id") for e in dibujo(ruta).iter() if e.get("id")]
                    self.assertEqual(len(ids), len(set(ids)))
                    # Los márgenes de tamaño cero no cuentan para Plasma: sería como no ponerlos.
                    for e in dibujo(ruta).iter():
                        if re.search(r"hint-\w+-margin$", e.get("id") or ""):
                            self.assertGreater(float(e.get("width")) * float(e.get("height")), 0, e.get("id"))

    def test_los_iconos_se_recortan_como_qt_sabe(self):
        """Qt no hace caso de «clip-path», y lo que debía quedar adentro se sale. Con «mask» sí."""
        iconos = sorted((COMPARTIDO / "icons/hicolor/scalable/apps").glob("andromeda-*.svg"))
        self.assertGreater(len(iconos), 10)
        for ruta in iconos:
            self.assertNotIn("clip-path", ruta.read_text(encoding="utf-8"), ruta.name)

    @unittest.skipUnless(PLASMA.is_dir(), "sin el estilo de fábrica de Plasma")
    def test_las_hojas_miden_lo_mismo_que_las_de_fabrica(self):
        """Si no, la barra crece al cambiar de tema. Aquí solo se avisa: que Plasma cambie un dibujo no
        es motivo para dejar a nadie sin sus actualizaciones."""
        def medida(ruta):
            s = dibujo(ruta)
            caja = (s.get("viewBox") or "0 0 0 0").split()[2:]
            return [round(float(re.sub(r"[a-z]+$", "", s.get(k) or v))) for k, v in zip(("width", "height"), caja)]
        for tema in (x for x in temas.lista() if x["kvantum"]):
            base = COMPARTIDO / "plasma/desktoptheme" / tema["estilo"]
            for ruta in base.rglob("*.svgz"):
                suyo = PLASMA / ruta.relative_to(base)
                if suyo.is_file() and any(abs(a - b) > 1 for a, b in zip(medida(ruta), medida(suyo))):
                    print(f"\n::warning title=Temas::{ruta.relative_to(base)} mide {medida(ruta)} en {tema['id']} y {medida(suyo)} en Plasma "
                          "(ver HOJAS en assets/temas/tema.py)")


class Ajustes(unittest.TestCase):
    """Quitar un ajuste de verdad, sin «kwriteconfig6 --delete»."""

    def setUp(self):
        self.casa = CasaDePrueba()
        self.ruta = self.casa.__enter__()
        self.addCleanup(self.casa.__exit__)
        self.corridas = []
        parche = mock.patch.object(temas, "_corre", side_effect=lambda *o, **_: self.corridas.append([str(x) for x in o]))
        parche.start()
        self.addCleanup(parche.stop)
        self.archivo = temas.config() / "kdeglobals"
        self.archivo.parent.mkdir(parents=True)

    def test_quita_solo_esa_clave_de_ese_grupo(self):
        self.archivo.write_text("[General]\nfont=Noto Sans,10\nfontes=otra\n\n[General][Mas]\nfont=esta no\n\n[WM]\nfont=ni esta\n")
        self.assertTrue(temas.quitar("kdeglobals", "General", "font"))
        self.assertEqual(self.archivo.read_text(), "[General]\nfontes=otra\n\n[General][Mas]\nfont=esta no\n\n[WM]\nfont=ni esta\n")
        self.assertTrue(temas.quitar("kdeglobals", ["General", "Mas"], "font"))
        self.assertNotIn("esta no", self.archivo.read_text())

    def test_avisa_como_kconfig(self):
        self.archivo.write_text("[Sounds]\nTheme=ocean\n")
        temas.quitar("kdeglobals", "Sounds", "Theme")
        self.assertEqual(self.corridas, [["busctl", "--user", "--no-pager", "emit", "/kdeglobals", "org.kde.kconfig.notify", "ConfigChanged", "a{saay}",
                                          "1", "Sounds", "1", "5", "84", "104", "101", "109", "101"]])

    def test_sin_nada_que_quitar_no_escribe_ni_avisa(self):
        self.assertFalse(temas.quitar("kdeglobals", "General", "font"))
        self.archivo.write_text("[General]\notra=1\n")
        antes = self.archivo.stat().st_mtime_ns
        self.assertFalse(temas.quitar("kdeglobals", "General", "font"))
        self.assertEqual(self.archivo.stat().st_mtime_ns, antes)
        self.assertEqual(self.corridas, [])

    def test_sana_las_cuentas_que_venian_de_bazzite(self):
        self.archivo.write_text("[General]\nAccentColor[$d]\nfont[$d]\nmenuFont=Comic Neue,11\n\n[Sounds]\nTheme[$d]\n\n[WM]\nactiveFont[$d]\n")
        temas.sanar()
        self.assertEqual(self.archivo.read_text(), "[General]\nmenuFont=Comic Neue,11\n\n[Sounds]\n\n[WM]\n")


class Cambiar(unittest.TestCase):
    """Lo que Plasma no cambia por su cuenta, con unos ajustes de mentira."""

    def setUp(self):
        self.casa = CasaDePrueba()
        self.casa.__enter__()
        self.addCleanup(self.casa.__exit__)
        self.puestos, self.ordenes = {}, []
        for nombre, falso in {"_leer": lambda a, g, c: str(self.puestos.get((a, c), "")), "_corre": self.corre, "_escribir": self.escribe}.items():
            parche = mock.patch.object(temas, nombre, side_effect=falso)
            parche.start()
            self.addCleanup(parche.stop)
        self.tenia = ""             # la escena que Plasma dice que había
        parche = mock.patch.object(fondos, "plasma", side_effect=lambda guion: (self.ordenes.append(["evaluateScript", guion]), self.tenia)[1])
        parche.start()
        self.addCleanup(parche.stop)

    def corre(self, *orden, **_):
        self.ordenes.append([str(x) for x in orden])
        if orden[0] == "plasma-apply-lookandfeel":
            carpeta = temas.config() / "kdedefaults"
            carpeta.mkdir(parents=True, exist_ok=True)
            (carpeta / "package").write_text(orden[2])
        return mock.Mock(returncode=0, stdout="")

    def escribe(self, archivo, grupo, clave, valor, avisa=True):
        if valor is None:
            self.puestos.pop((archivo, clave), None)
        else:
            self.puestos[archivo, clave] = valor

    def guion(self):
        """Lo que se le pidió a Plasma la última vez."""
        return next(o[-1] for o in reversed(self.ordenes) if "evaluateScript" in o)

    def test_ida_y_vuelta(self):
        self.assertTrue(temas.poner(temas.buscar("lino")))
        self.assertEqual(temas.puesto(), "lino")
        self.assertEqual(self.puestos["kdeglobals", "Theme"], "andromeda-lino")
        self.assertEqual(self.puestos["konsolerc", "DefaultProfile"], "AndromedaLino.profile")
        self.assertIs(self.puestos["kwinrc", "BorderSizeAuto"], False)
        self.assertEqual((self.puestos["kscreenlockerrc", "WallpaperPlugin"], self.puestos["kscreenlockerrc", "Escena"]), ("org.andromeda.vivos", "lino"))
        self.assertEqual((temas.config() / "Kvantum/kvantum.kvconfig").read_text(), "[General]\ntheme=AndromedaLino\n")
        self.assertIn('{"Escena": "lino"}', self.guion())
        self.assertTrue(temas.poner(temas.buscar("cosmico")))
        self.assertIn('{"Escena": "galaxia"}', self.guion())
        self.assertEqual((temas.config() / "Kvantum/kvantum.kvconfig").read_text(), "[General]\ntheme=AndromedaCosmico\n")
        self.puestos.pop(("kdeglobals", "widgetStyle"))         # con este se les pide a las apps que se vistan otra vez
        self.puestos.pop(("kscreenlockerrc", "Escena"))         # el ajuste de un fondo que ya no está
        self.assertEqual(self.puestos, {})

    def test_seguir_no_repite_el_trabajo(self):
        temas.poner(temas.buscar("lino"))
        antes = len(self.ordenes)
        temas.seguir()
        self.assertEqual(len(self.ordenes), antes)

    def test_seguir_se_entera_de_lo_que_se_elige_en_ajustes(self):
        self.corre("plasma-apply-lookandfeel", "--apply", "org.andromeda.lino.desktop")
        temas.seguir()
        self.assertEqual(self.puestos["kdeglobals", "Theme"], "andromeda-lino")

    def test_lo_de_cada_quien_no_se_toca(self):
        propios = {("kdeglobals", "Theme"): "ocean", ("konsolerc", "DefaultProfile"): "El mío.profile", ("kscreenlockerrc", "Image"): "/home/andre/foto.jpg"}
        self.puestos.update(propios)
        temas.poner(temas.buscar("lino"))
        for clave, valor in propios.items():
            self.assertEqual(self.puestos[clave], valor)
        self.assertNotIn(("kscreenlockerrc", "WallpaperPlugin"), self.puestos)

    def test_el_bloqueo_que_dejo_una_version_anterior_se_pone_al_dia(self):
        self.puestos["kscreenlockerrc", "Image"] = "file:///usr/share/wallpapers/AndromedaLino/"
        temas.poner(temas.buscar("papel"))
        self.assertNotIn(("kscreenlockerrc", "Image"), self.puestos)
        self.assertEqual((self.puestos["kscreenlockerrc", "WallpaperPlugin"], self.puestos["kscreenlockerrc", "Escena"]), ("org.andromeda.vivos", "papel"))

    def test_cada_tema_se_acuerda_de_su_fondo(self):
        temas.poner(temas.buscar("consola"))
        self.assertIn('{"Escena": "anillos"}', self.guion())
        # Lo eligió en los ajustes de Plasma: el tema se entera al irse.
        self.tenia = "oido"
        temas.poner(temas.buscar("lino"))
        self.assertEqual(fondos.elegidos(), {"consola": "oido"})
        self.tenia = "lino"
        temas.poner(temas.buscar("consola"))
        self.assertIn('{"Escena": "oido"}', self.guion())
        self.assertEqual(self.puestos["kscreenlockerrc", "Escena"], "oido", "y la pantalla de bloqueo, también")
        # De vuelta al de fábrica no queda nada anotado.
        self.tenia = "anillos"
        temas.poner(temas.buscar("cosmico"))
        self.assertEqual(fondos.elegidos(), {})

    def test_elegir_un_fondo(self):
        temas.poner(temas.buscar("cosmico"))
        self.assertNotIn(("kscreenlockerrc", "WallpaperPlugin"), self.puestos)
        self.assertTrue(temas.poner_fondo("lluvia"))
        self.assertEqual(fondos.elegidos(), {"cosmico": "lluvia"})
        self.assertEqual((self.puestos["kscreenlockerrc", "WallpaperPlugin"], self.puestos["kscreenlockerrc", "Escena"]), ("org.andromeda.vivos", "lluvia"))
        self.assertFalse(temas.poner_fondo("no existe"))
        temas.poner_fondo("galaxia")
        self.assertEqual(fondos.elegidos(), {})
        self.assertNotIn(("kscreenlockerrc", "WallpaperPlugin"), self.puestos)

    def test_a_un_tema_ajeno_se_le_deja_en_paz(self):
        self.corre("plasma-apply-lookandfeel", "--apply", "org.kde.breeze.desktop")
        temas.seguir()
        self.assertFalse(any("evaluateScript" in o for o in self.ordenes) or self.puestos)
        # Y al salir de uno nuestro hacia uno ajeno, se lleva lo nuestro pero no cambia el fondo.
        temas.poner(temas.buscar("lino"))
        self.ordenes.clear()
        self.corre("plasma-apply-lookandfeel", "--apply", "org.kde.breeze.desktop")
        temas.seguir()
        self.assertFalse(any("evaluateScript" in o for o in self.ordenes))
        self.assertNotIn(("kdeglobals", "Theme"), self.puestos)
        self.assertNotIn(("konsolerc", "DefaultProfile"), self.puestos)
        self.assertNotIn(("kwinrc", "BorderSizeAuto"), self.puestos)

    def test_el_cristal_lo_estrena_quien_tiene_el_cosmico_de_antes(self):
        antes = {("kdeglobals", "widgetStyle"): "Breeze", ("kdeglobals", "ColorScheme"): "AndromedaCosmico", ("kdeglobals", "Theme"): "breeze-dark", ("plasmarc", "name"): "default", ("kwinrc", "theme"): "Breeze"}
        se_puso = lambda: [o for o in self.ordenes if o[0] == "plasma-apply-lookandfeel"]
        self.corre("plasma-apply-lookandfeel", "--apply", "org.andromeda.cosmico.desktop")
        self.ordenes.clear()
        for cambio in ({("kdeglobals", "Theme"): "Papirus"}, {("kwinrc", "theme"): "__aurorae__svg__Otro"}, {("kdeglobals", "ColorScheme"): "BreezeDark"}):
            self.puestos.clear()
            self.puestos.update(antes | cambio)
            self.assertFalse(temas.estrenar())
        self.assertEqual(se_puso(), [])
        self.puestos.clear()
        self.puestos.update(antes)
        self.assertTrue(temas.estrenar())
        self.assertEqual(se_puso(), [["plasma-apply-lookandfeel", "--apply", "org.andromeda.cosmico.desktop"]])
        # Con otro tema puesto no hay nada que estrenar.
        self.corre("plasma-apply-lookandfeel", "--apply", "org.andromeda.lino.desktop")
        self.assertFalse(temas.estrenar())

    def test_el_motor_de_las_apps_cambia_de_nombre_para_que_se_vuelvan_a_vestir(self):
        temas.poner(temas.buscar("lino"))
        primero = self.puestos["kdeglobals", "widgetStyle"]
        temas.poner(temas.buscar("lino"))
        self.assertEqual({primero, self.puestos["kdeglobals", "widgetStyle"]}, {"kvantum", "kvantum-dark"})

    def test_kvantum_conserva_lo_demas_de_su_archivo(self):
        ruta = temas.config() / "Kvantum/kvantum.kvconfig"
        ruta.parent.mkdir(parents=True)
        ruta.write_text("[General]\ntheme=KvGnome\n\n[Applications]\nKvFlat=vlc\n")
        temas.poner(temas.buscar("lino"))
        self.assertEqual(ruta.read_text(), "[General]\ntheme=AndromedaLino\n\n[Applications]\nKvFlat=vlc\n")

    def test_si_plasma_no_puede_no_se_cambia_nada_mas(self):
        with mock.patch.object(temas, "_corre", return_value=mock.Mock(returncode=1, stdout="", stderr="qt: sin pantalla\nNo hay sesión.\n")):
            self.assertFalse(temas.poner(temas.buscar("lino")))
        self.assertEqual(self.puestos, {})
        self.assertEqual(temas.motivo[-1], "No hay sesión.")


class Nombres(unittest.TestCase):
    def test_se_piden_como_se_dicen(self):
        for dicho, ident in {"lino": "lino", "Lino y cuero": "lino", "linen": "lino", "Linen & Leather": "lino", "cuero": "lino", "cosmico": "cosmico", "Cósmico": "cosmico",
                             "Andromeda cósmico": "cosmico", "cosmic": "cosmico", "org.andromeda.lino.desktop": "lino", "metal": "metal", "Metal y tela": "metal",
                             "Metal & Fabric": "metal", "papel": "papel", "Cuero y papel": "papel", "paper": "papel", "Leather & Paper": "papel",
                             "cristal": "cristal", "Cristal brillante": "cristal", "crystal": "cristal", "consola": "consola", "Consola luminosa": "consola", "console": "consola", "Glowing Console": "consola",
                             "mercury": "mercury", "Mercury": "mercury", "Mercury oscuro": "mercury", "mercury dark": "mercury", "mercury claro": "mercuryclaro", "Mercury Light": "mercuryclaro", "mercuryclaro": "mercuryclaro"}.items():
            with self.subTest(dicho):
                self.assertEqual(temas.buscar(dicho)["id"], ident)
        for dicho in ("", "   ", "terciopelo"):
            self.assertIsNone(temas.buscar(dicho))

    def test_el_resumen_alcanza_para_despegue(self):
        with CasaDePrueba():
            r = temas.resumen()
        for x in r["temas"]:
            self.assertLessEqual({"id", "nombre", "descripcion", "global", "letras", "puesto"}, set(x))
            for textos in (x["nombre"], x["descripcion"], x["corto"]):
                self.assertEqual(set(textos), {"es", "en"})

    def test_el_comando_dice_que_no_conoce_uno(self):
        programa = cargar("usr/libexec/andromeda-tema")
        with CasaDePrueba(), mock.patch("sys.argv", ["andromeda-tema", "poner", "terciopelo"]), mock.patch.object(comun, "salir", side_effect=SystemExit(2)) as salir:
            with self.assertRaises(SystemExit):
                programa.main()
        self.assertIn("terciopelo", salir.call_args[0][0])
        self.assertIn("lino", salir.call_args[0][0])
        self.assertIn("linen", salir.call_args[0][1])


if __name__ == "__main__":
    unittest.main()
