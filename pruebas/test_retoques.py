"""Lo que la persona le cambia a mano a su tema (colores, letra, íconos, cursor, marcos) sigue ahí cuando el Cubo
la lleva a un escritorio con otro tema y la trae de regreso. Lo que ponemos nosotros no cuenta como suyo."""

import unittest
from types import SimpleNamespace
from unittest import mock

from apoyo import CasaDePrueba

from andromeda import comun, retoques, temas

COSMICO, LINO = "org.andromeda.cosmico.desktop", "org.andromeda.lino.desktop"
HOJA = """[ColorEffects:Disabled]
Color=1,2,3

[Colors:Header]
BackgroundNormal=36,28,90

[Colors:Header][Inactive]
BackgroundNormal=36,28,90

[Colors:Window]
BackgroundNormal=11,11,30
ForegroundNormal=232,230,255

[General]
ColorScheme=AndromedaCosmico
Name=Andromeda

[WM]
activeBackground=36,28,90
"""
# Como lo deja Plasma recién puesto el tema, con algo más de la persona que no tiene nada que ver.
# Los encabezados inactivos no los toma de la hoja: les pone los colores de la ventana.
LIMPIO = """[ColorEffects:Disabled]
ChangeSelectionColor=
Color=1,2,3

[Colors:Header]
BackgroundNormal=36,28,90

[Colors:Header][Inactive]
BackgroundNormal=11,11,30
ForegroundNormal=232,230,255

[Colors:Window]
BackgroundNormal=11,11,30
ForegroundNormal=232,230,255

[General]
ColorSchemeHash=aaaa

[KDE]
LookAndFeelPackage=org.andromeda.cosmico.desktop
widgetStyle=kvantum-dark

[KFileDialog Settings]
Show hidden files=true

[WM]
activeBackground=36,28,90
"""
SUYO = LIMPIO.replace("11,11,30", "20,22,24").replace("36,28,90", "39,44,49").replace("ColorSchemeHash=aaaa", "ColorScheme=BreezeDark\nColorSchemeHash=bbbb\nfont=Noto Serif,12\nmenuFont[$d]")


class Retoques(unittest.TestCase):
    def setUp(self):
        self.casa = CasaDePrueba()
        self.casa.__enter__()
        self.addCleanup(self.casa.__exit__, None, None, None)
        self.config, self.ordenes = temas.config(), []
        (self.config / "kdedefaults").mkdir(parents=True)
        (self.config / "kdedefaults/kdeglobals").write_text("[General]\nColorScheme=AndromedaCosmico\nfont=Tomorrow,10\n")
        hojas = comun.carpeta_datos().parent / "color-schemes"
        hojas.mkdir(parents=True)
        (hojas / "AndromedaCosmico.colors").write_text(HOJA)
        self.contesta = 0
        parche = mock.patch.object(temas, "_corre", self.corre)
        parche.start()
        self.addCleanup(parche.stop)

    def corre(self, *orden, **_):
        self.ordenes.append([str(x) for x in orden])
        return SimpleNamespace(returncode=self.contesta, stdout="")

    def poner(self, **archivos):
        for nombre, texto in archivos.items():
            (self.config / nombre).write_text(texto)

    def test_un_tema_tal_como_viene_no_tiene_retoques(self):
        self.poner(kdeglobals=LIMPIO, kwinrc="[org.kde.kdecoration2]\nButtonsOnLeft=XIA\n")
        self.assertEqual(retoques.mirar(COSMICO), {"ajustes": [], "colores": {}, "fabrica": {}})
        retoques.guardar(COSMICO)
        self.assertFalse(retoques.ruta().exists())
        self.assertFalse(retoques.devolver(COSMICO))
        self.assertEqual(self.ordenes, [], "a quien no cambió nada no se le mueve nada")

    def test_ida_y_vuelta(self):
        self.poner(kdeglobals=SUYO + "\n[Icons]\nTheme=breeze-dark\n", kcminputrc="[Mouse]\ncursorTheme=Breeze_Light\ncursorSize=32\n", kwinrc="[org.kde.kdecoration2]\nBorderSize=Huge\nBorderSizeAuto=false\n")
        retoques.guardar(COSMICO)
        # Pasó por otro tema: al regresar, Plasma lo deja como viene.
        self.poner(kdeglobals=LIMPIO, kcminputrc="[Mouse]\ncursorSize=32\n", kwinrc="")
        self.assertTrue(retoques.devolver(COSMICO))
        self.assertEqual(retoques._grupos(self.config / "kdeglobals")["[Colors:Window]"], ["BackgroundNormal=20,22,24", "ForegroundNormal=232,230,255"])
        self.assertEqual(retoques._grupos(self.config / "kdeglobals")["[WM]"], ["activeBackground=39,44,49"])
        self.assertEqual(retoques._grupos(self.config / "kdeglobals")["[KFileDialog Settings]"], ["Show hidden files=true"], "lo demás no se toca")
        puestos = {(o[2], o[4], o[6]): o[-1] for o in self.ordenes if o[0] == "kwriteconfig6"}
        self.assertEqual(puestos, {("kdeglobals", "General", "ColorScheme"): "BreezeDark", ("kdeglobals", "General", "ColorSchemeHash"): "bbbb", ("kdeglobals", "General", "font"): "Noto Serif,12",
                                   ("kwinrc", "org.kde.kdecoration2", "BorderSize"): "Huge", ("kwinrc", "org.kde.kdecoration2", "BorderSizeAuto"): "false"})
        self.assertIn(["plasma-apply-cursortheme", "Breeze_Light"], self.ordenes)
        self.assertIn(["/usr/libexec/plasma-changeicons", "breeze-dark"], self.ordenes)
        self.assertTrue(any("refreshFonts" in o for o in self.ordenes))

    def test_si_la_herramienta_no_puede_no_se_pierde(self):
        """Las de KDE necesitan la pantalla: si una se cae, el ajuste se escribe tal cual."""
        self.poner(kdeglobals=LIMPIO + "\n[Icons]\nTheme=breeze-dark\n", kcminputrc="[Mouse]\ncursorTheme=Breeze_Light\n")
        retoques.guardar(COSMICO)
        self.contesta = -6
        self.assertTrue(retoques.devolver(COSMICO))
        puestos = {(o[2], o[4], o[6]): o[-1] for o in self.ordenes if o[0] == "kwriteconfig6"}
        self.assertEqual(puestos, {("kdeglobals", "Icons", "Theme"): "breeze-dark", ("kcminputrc", "Mouse", "cursorTheme"): "Breeze_Light"})

    def test_cada_tema_los_suyos_y_se_olvidan_si_ya_no_estan(self):
        self.poner(kdeglobals=SUYO)
        retoques.guardar(COSMICO)
        self.assertFalse(retoques.devolver(LINO))
        self.poner(kdeglobals=LIMPIO)                    # volvió a poner su tema tal como viene
        retoques.guardar(COSMICO)
        self.assertFalse(retoques.devolver(COSMICO))

    def test_el_marco_que_pide_el_tema_no_es_de_la_persona(self):
        lino = next(x for x in temas.lista() if x["global"] == LINO)
        self.poner(kwinrc="[org.kde.kdecoration2]\nBorderSizeAuto=false\n")
        self.assertEqual(retoques.mirar(LINO)["ajustes"], [], lino["marco"])
        self.poner(kwinrc=f"[org.kde.kdecoration2]\nBorderSizeAuto=false\nBorderSize={lino['marco']['BorderSize']}\n")
        self.assertEqual(retoques.mirar(LINO)["ajustes"], [])
        self.poner(kwinrc="[org.kde.kdecoration2]\nBorderSizeAuto=false\nBorderSize=Tiny\n")
        self.assertEqual([x[2] for x in retoques.mirar(LINO)["ajustes"]], ["BorderSizeAuto", "BorderSize"])

    def test_un_color_de_acento(self):
        """El esquema es el mismo; lo que cambió son los colores."""
        self.poner(kdeglobals=LIMPIO.replace("232,230,255", "255,136,0"))
        hay = retoques.mirar(COSMICO)
        self.assertIn("[Colors:Window]", hay["colores"])
        self.assertEqual([x[2] for x in hay["ajustes"]], ["ColorSchemeHash"])

    def test_un_tema_ajeno_recupera_lo_que_no_dice(self):
        """Los de KDE no piden letra: sin esto, se quedaría la del último tema de Andromeda."""
        self.poner(kdeglobals=LIMPIO)
        ajeno, suya = "org.kde.breezedark.desktop", self.config / "kdedefaults/kdeglobals"
        suya.write_text("[General]\nColorScheme=BreezeDark\n")
        retoques.guardar(ajeno)
        suya.write_text("[General]\nColorScheme=BreezeDark\nfont=Red Hat Text,10\n")
        self.assertTrue(retoques.devolver(ajeno))
        self.assertEqual(suya.read_text(), "[General]\nColorScheme=BreezeDark\n")
        self.assertTrue(any("refreshFonts" in o for o in self.ordenes))

    def test_archivos_rotos(self):
        retoques.ruta().parent.mkdir(parents=True, exist_ok=True)
        for raro in ("no es json", "[]", '{"a": null}'):
            retoques.ruta().write_text(raro)
            self.assertFalse(retoques.devolver(COSMICO), raro)
            self.poner(kdeglobals=SUYO)
            retoques.guardar(COSMICO)
            self.assertIn(COSMICO, comun.leer_json(retoques.ruta()), raro)
            retoques.ruta().unlink()


if __name__ == "__main__":
    unittest.main()
