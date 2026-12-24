"""Los fondos vivos: que el catálogo esté completo, que cada uno se encuentre por su nombre y que cada tema se
acuerde del suyo."""

import json
import re
import unittest
from unittest import mock

from PIL import Image

from apoyo import RAIZ, CasaDePrueba

from andromeda import comun, fondos, temas

VIVOS = RAIZ / "usr/share/plasma/wallpapers/org.andromeda.vivos/contents"


class Catalogo(unittest.TestCase):
    def test_cada_uno_trae_todo(self):
        self.assertTrue(fondos.lista())
        ids = [x["id"] for x in fondos.lista()]
        self.assertEqual(len(ids), len(set(ids)))
        for x in fondos.lista():
            with self.subTest(x["id"]):
                self.assertRegex(x["id"], r"^[a-z]+(-[a-z]+)*$")
                self.assertIn(x["tema"], [t["id"] for t in temas.lista()])
                for textos in (x["nombre"], x["detalle"]):
                    self.assertTrue(textos["es"] and textos["en"])
                self.assertLessEqual(max(map(len, x["nombre"].values())), 27, "el nombre cabe en su tarjeta")
                self.assertRegex(x["acento"], r"^#[0-9A-F]{6}$")
                self.assertIn(x["ritmo"], range(5, 31))
                self.assertTrue((VIVOS / f"ui/escenas/{x['escena']}.qml").is_file())
                with Image.open(VIVOS / f"images/chicas/{x['id']}.jpg") as chica:
                    self.assertEqual(chica.size, (480, 270))
                # Lo hecho de luz tiene su foto, para cuando no hay tarjeta gráfica; lo demás, un fondo fijo que se le parece.
                if x["luz"]:
                    self.assertEqual(x["foto"], "")
                    with Image.open(VIVOS / f"images/fijos/{x['id']}.jpg") as foto:
                        self.assertEqual(foto.size, (2560, 1440))
                else:
                    self.assertTrue((RAIZ / "usr/share/wallpapers" / x["foto"] / "contents/images").is_dir())

    def test_los_temas(self):
        """Cada tema lleva puesto el primero de los suyos, y en la galería se llama como se llama."""
        texto = (VIVOS / "ui/fondos.js").read_text(encoding="utf-8")
        nombres = json.loads(re.sub(r"^var temas = |;$", "", re.search(r"^var temas = \{.*?^\};", texto, re.DOTALL | re.MULTILINE)[0]))
        self.assertEqual(nombres, {x["id"]: x["nombre"] for x in temas.lista()})
        for tema in temas.lista():
            suyos = fondos.del_tema(tema["id"])
            self.assertTrue(1 <= len(suyos) <= 3, tema["id"])
            self.assertEqual({k: tema["fondo"][k] for k in ("plugin", "ajustes")}, fondos.ajustes(suyos[0]["id"]))

    def test_las_escenas_encuentran_sus_dibujos(self):
        for escena in (VIVOS / "ui/escenas").glob("*.qml"):
            for ruta in re.findall(r'Qt\.resolvedUrl\("([^"]+\.(?:qsb|webp|png|jpg))"\)', escena.read_text(encoding="utf-8")):
                self.assertTrue((escena.parent / ruta).resolve().is_file(), f"{escena.name}: {ruta}")

    def test_buscar(self):
        for pedido, quiere in {"oido": "oido", "El oído de la máquina": "oido", "the machine's ear": "oido", "galaxy": "galaxia", "LLUVIA": "lluvia", "lluvia verde": "lluvia-verde", "matrix": "lluvia-verde",
                               "anillos de neón": "anillos", "sigilo-dia": "sigilo-dia"}.items():
            self.assertEqual(fondos.buscar(pedido)["id"], quiere, pedido)
        # Si varios se llaman parecido, primero el del tema puesto.
        self.assertEqual(fondos.buscar("lluvia de", "consola")["id"], "lluvia-verde")
        self.assertEqual(fondos.buscar("lluvia de", "cosmico")["id"], "lluvia")
        for nada in ("", "no existe", "../../x"):
            self.assertIsNone(fondos.buscar(nada))

    def test_los_de_antes_de_la_galeria(self):
        self.assertEqual({fondos.equivale(p, {"Material": m}) for p, m in fondos.DE_ANTES} - {x["id"] for x in fondos.lista()}, set())
        self.assertEqual(fondos.equivale("org.andromeda.capas", {"Material": "mercuryclaro"}), "sigilo-dia")
        self.assertEqual(fondos.equivale("org.andromeda.capas", {}), "laminas")
        self.assertEqual(fondos.equivale(fondos.PLUGIN, {"Escena": "oido"}), "oido")
        self.assertEqual(fondos.equivale(fondos.PLUGIN, {}), "galaxia", "el de fábrica no se anota")
        self.assertEqual(fondos.equivale("org.kde.image", {}), "")


class Elegir(unittest.TestCase):
    def setUp(self):
        casa = CasaDePrueba()
        casa.__enter__()
        self.addCleanup(casa.__exit__)

    def test_cada_tema_el_suyo(self):
        self.assertEqual(fondos.elegido("consola")["id"], "anillos")
        fondos.elegir("consola", "oido")
        self.assertEqual((fondos.elegido("consola")["id"], fondos.elegido("lino")["id"]), ("oido", "lino"))
        fondos.elegir("lino", "oido")
        self.assertEqual(fondos.elegido("lino")["id"], "oido", "también uno de otro tema")
        fondos.elegir("consola", "nada")
        self.assertEqual(fondos.elegidos(), {"consola": "oido", "lino": "oido"})
        fondos.elegir("consola", "anillos")
        self.assertEqual(fondos.elegidos(), {"lino": "oido"}, "el de fábrica no se anota")

    def test_lo_que_no_se_entiende_no_estorba(self):
        for raro in ([], {"lino": 3}, {"lino": "uno que ya no está"}, "x"):
            comun.escribir_json(comun.carpeta_config() / "fondos.json", raro)
            self.assertEqual((fondos.elegidos(), fondos.elegido("lino")["id"]), ({}, "lino"))

    def test_plasma_no_contesta(self):
        with mock.patch.object(fondos, "plasma", return_value=None):
            self.assertFalse(fondos.poner("oido"))
            self.assertEqual(fondos.puesto(), "")
            self.assertIsNone(fondos.mudar())

    def test_que_tiene_puesto(self):
        with mock.patch.object(fondos, "plasma", return_value='["org.andromeda.mesa", {"Escena": "", "Material": "papel"}]'):
            self.assertEqual(fondos.puesto(), "papel")


if __name__ == "__main__":
    unittest.main()
