"""Las tomas de una cabina: que tu carpeta no se toque hasta elegir una, que lo tuyo no se pise y
que siempre se pueda dar marcha atrás."""

import json
import os
import shutil
import subprocess
import time
import unittest
from unittest import mock
from urllib.parse import unquote

from test_cabinas import ConCasa          # va primero: de paso deja a mano los módulos de Andromeda

from andromeda import cabinas, tomas


class Tomas(ConCasa):
    def setUp(self):
        super().setUp()
        self.papelera = []

        def tirar(ruta):
            self.papelera.append(os.path.relpath(ruta, self.cancion))
            shutil.rmtree(ruta) if os.path.isdir(ruta) and not os.path.islink(ruta) else os.unlink(ruta)
        parche = mock.patch.object(cabinas, "a_la_papelera", side_effect=tirar)
        parche.start()
        self.addCleanup(parche.stop)
        self.conf = cabinas.nueva("Mezcla", [(str(self.cancion), "tomas")])

    def foto(self, raiz=None):
        raiz = raiz or self.cancion
        return {r: (os.readlink(raiz / r) if os.path.islink(raiz / r) else (raiz / r).read_text() if (raiz / r).is_file() else None) for r in cabinas._arbol(raiz)}

    def toma(self, de=0):
        """Empieza una toma. Devuelve su número y la carpeta en la que trabaja el agente."""
        n = tomas.empezar(cabinas.leer("mezcla"), de)
        return n, tomas.copia("mezcla", n, "Canción")

    def cambios(self, n):
        return [(c["que"], c["ruta"]) for c in tomas.cambios("mezcla", n)]

    def test_la_tuya_no_se_toca_hasta_elegir(self):
        antes = self.foto()
        n, aqui = self.toma()
        self.assertEqual((n, self.foto(aqui), self.cambios(n)), (1, antes, []))
        (aqui / "letra.txt").write_text("verso de la toma 1")
        (aqui / "demos" / "a").mkdir(parents=True)
        (aqui / "demos" / "a" / "x").write_text("x")
        shutil.rmtree(aqui / "tomas")
        self.assertEqual(self.foto(), antes)
        self.assertEqual(self.cambios(n), [("nuevo", "demos"), ("cambiado", "letra.txt"), ("borrado", "tomas")])
        r = tomas.elegir("mezcla", n)
        self.assertEqual((r["cambios"], r["choques"], r["sin_deshacer"]), (3, [], []))
        self.assertEqual(self.foto(), self.foto(aqui))
        self.assertEqual((len(self.cambios(n)), tomas.lista("mezcla")[0]["faltan"]), (3, 0))
        (aqui / "coro.txt").write_text("sigue trabajando")                 # y la toma siguió
        self.assertEqual(tomas.lista("mezcla")[0]["faltan"], 1)
        self.assertEqual(tomas.elegir("mezcla", n)["cambios"], 1)
        self.assertEqual(self.foto(), self.foto(aqui))
        self.assertEqual(len(cabinas.cambios("mezcla")), 4)                # y se puede revisar y deshacer, como siempre
        cabinas.deshacer("mezcla")
        self.assertEqual(self.foto(), antes)
        self.assertEqual(cabinas.leer("mezcla")["elegida"], 0)

    def test_volver_a_guardar_lo_mismo_no_es_un_cambio(self):
        n, aqui = self.toma()
        (aqui / "letra.txt").write_text((self.cancion / "letra.txt").read_text())
        os.utime(aqui / "letra.txt", (1, 1))
        self.assertEqual(self.cambios(n), [])

    def test_lo_que_cambiaste_mientras_no_se_pisa(self):
        for nombre in ("coro.txt", "puente.txt", "final.txt"):
            (self.cancion / nombre).write_text("original")
        n, aqui = self.toma()
        for nombre, texto in (("letra.txt", "de la toma"), ("coro.txt", "de la toma"), ("nota.txt", "de la toma"), ("igual.txt", "llegamos a lo mismo")):
            (aqui / nombre).write_text(texto)
        os.unlink(aqui / "puente.txt")
        os.unlink(aqui / "final.txt")
        (aqui / "voces").mkdir()
        (aqui / "voces" / "1").write_text("uno")
        time.sleep(0.01)
        for nombre, texto in (("letra.txt", "mía"), ("puente.txt", "también mío"), ("nota.txt", "mía"), ("igual.txt", "llegamos a lo mismo"), ("solo mía.txt", "mía"), ("voces", "un archivo mío")):
            (self.cancion / nombre).write_text(texto)
        r = tomas.elegir("mezcla", n)
        self.assertEqual([(x["carpeta"], x["ruta"], x["junto"]) for x in r["choques"]],
                         [("Canción", "letra.txt", "letra (toma 1).txt"), ("Canción", "nota.txt", "nota (toma 1).txt"), ("Canción", "puente.txt", ""), ("Canción", "voces", "voces (toma 1)")])
        self.assertTrue(all(os.path.lexists(x["completa"]) for x in r["choques"]))
        queda = self.foto()
        self.assertEqual((queda["letra.txt"], queda["nota.txt"], queda["puente.txt"], queda["voces"], queda["solo mía.txt"]), ("mía", "mía", "también mío", "un archivo mío", "mía"))
        self.assertEqual((queda["letra (toma 1).txt"], queda["nota (toma 1).txt"], queda["voces (toma 1)/1"], queda["coro.txt"]), ("de la toma", "de la toma", "uno", "de la toma"))
        self.assertNotIn("final.txt", queda)
        self.assertNotIn("igual (toma 1).txt", queda)
        cabinas.deshacer("mezcla")
        self.assertEqual({x: self.foto().get(x) for x in ("letra.txt", "coro.txt", "final.txt", "letra (toma 1).txt", "solo mía.txt")},
                         {"letra.txt": "mía", "coro.txt": "original", "final.txt": "original", "letra (toma 1).txt": None, "solo mía.txt": "mía"})

    def test_cambiar_de_opinion(self):
        antes = self.foto()
        uno, aqui1 = self.toma()
        dos, aqui2 = self.toma()
        (aqui1 / "letra.txt").write_text("uno")
        (aqui1 / "solo-en-la-1.txt").write_text("1")
        (aqui2 / "letra.txt").write_text("dos")
        tomas.elegir("mezcla", uno)
        self.assertEqual(self.foto()["letra.txt"], "uno")
        r = tomas.elegir("mezcla", dos)
        self.assertEqual((r["choques"], self.foto()), ([], {**antes, "letra.txt": "dos"}))
        self.assertEqual([(x["numero"], x["elegida"], x["actual"]) for x in tomas.lista("mezcla")], [(1, False, False), (2, True, True)])
        tomas.elegir("mezcla", uno)                                         # y de regreso
        self.assertEqual(self.foto(), {**antes, "letra.txt": "uno", "solo-en-la-1.txt": "1"})
        cabinas.deshacer("mezcla")
        self.assertEqual(self.foto(), antes)

    def test_lo_que_retocaste_se_queda_y_lo_de_antes_no_se_pierde(self):
        uno, aqui = self.toma()
        (aqui / "letra.txt").write_text("de la toma")
        (aqui / "coro.txt").write_text("de la toma")
        tomas.elegir("mezcla", uno)
        time.sleep(0.01)
        (self.cancion / "letra.txt").write_text("de la toma, con mi verso")
        (self.cancion / "mia.txt").write_text("mía")
        hechos = cabinas.deshacer("mezcla", "tomas")
        self.assertEqual([(x["que"], x["ruta"]) for x in hechos], [("nuevo", "coro.txt"), ("tuyo", "letra.txt")])
        self.assertEqual((self.foto()["letra.txt"], self.foto()["mia.txt"], "coro.txt" in self.foto()), ("de la toma, con mi verso", "mía", False))
        self.assertEqual(self.en_la_papelera(), {"letra.txt": (str(self.cancion / "letra.txt"), "verso uno")})

    def en_la_papelera(self):
        """{nombre: (de dónde dice que era, qué dice)} de lo que mandamos nosotros a la papelera."""
        base = self.casa / ".local" / "share" / "Trash"
        return {i.stem: (unquote(i.read_text().split("Path=")[1].split("\n")[0]), (base / "files" / i.stem).read_text() if (base / "files" / i.stem).is_file() else sorted(os.listdir(base / "files" / i.stem)))
                for i in sorted((base / "info").glob("*.trashinfo"))} if base.is_dir() else {}

    def test_tirar_una_toma(self):
        uno, aqui = self.toma()
        self.toma()
        tomas.borrar("mezcla", 2)                                           # sin cambios no hay nada que guardar
        self.assertEqual(self.en_la_papelera(), {})
        (aqui / "letra.txt").write_text("de la toma")
        for _ in range(2):                                                  # dos con el mismo nombre no se pisan
            cabinas.a_la_papelera_como(shutil.copytree(aqui, self.casa / "otra"), self.cancion.with_name("Canción (toma 1)"))
        tomas.borrar("mezcla", uno)
        self.assertEqual({n: donde for n, (donde, _) in self.en_la_papelera().items()}, {n: str(self.cancion.with_name("Canción (toma 1)")) for n in ("Canción (toma 1)", "Canción (toma 1).2", "Canción (toma 1).3")})
        self.assertIn("letra.txt", self.en_la_papelera()["Canción (toma 1).3"][1])
        self.assertEqual(tomas.numeros("mezcla"), [])

    def test_seguir_sobre_la_que_elegiste(self):
        antes = self.foto()
        uno, aqui = self.toma()
        (aqui / "letra.txt").write_text("uno")
        tomas.elegir("mezcla", uno)
        self.assertEqual(tomas.puesta(cabinas.leer("mezcla")), 2)           # la siguiente sale de tu carpeta, ya con la 1
        aqui = tomas.copia("mezcla", 2, "Canción")
        self.assertEqual((aqui / "letra.txt").read_text(), "uno")
        (aqui / "coro.txt").write_text("nuevo coro")
        self.assertEqual(tomas.elegir("mezcla", 2)["choques"], [])
        self.assertEqual(self.foto(), {**antes, "letra.txt": "uno", "coro.txt": "nuevo coro"})
        cabinas.deshacer("mezcla")                                          # hasta antes de la primera
        self.assertEqual(self.foto(), antes)

    def test_una_toma_que_sale_de_otra(self):
        uno, aqui = self.toma()
        (aqui / "letra.txt").write_text("uno")
        time.sleep(0.01)
        (self.cancion / "mia.txt").write_text("escrita después de empezar la 1")
        dos, aqui2 = self.toma(de=uno)
        self.assertEqual(self.cambios(dos), [("cambiado", "letra.txt")])
        (aqui2 / "coro.txt").write_text("dos")
        r = tomas.elegir("mezcla", dos)
        self.assertEqual((r["choques"], self.foto()["letra.txt"], self.foto()["mia.txt"], self.foto()["coro.txt"]), ([], "uno", "escrita después de empezar la 1", "dos"))

    def test_sigue_en_la_misma_toma_al_volver(self):
        self.assertEqual([tomas.puesta(cabinas.leer("mezcla")) for _ in range(2)], [1, 1])
        tomas.anotar("mezcla", 1, "  Coro\nmás   lento ")
        tomas.terminar("mezcla", 1)
        self.assertEqual(self.toma()[0], 2)
        self.assertEqual([x["nota"] for x in tomas.lista("mezcla")], ["Coro más lento", ""])
        tomas.borrar("mezcla", 2)
        self.assertEqual((tomas.numeros("mezcla"), self.toma()[0]), ([1], 3))    # los números no se repiten
        with self.assertRaises(cabinas.Fallo):
            tomas.elegir("mezcla", 9)

    def test_si_falta_algo_lo_dice_y_no_deja_restos(self):
        shutil.move(self.cancion, self.casa / "otro lado")
        with self.assertRaises(cabinas.Fallo) as f:
            self.toma()
        self.assertEqual(f.exception.clave, "falta")
        shutil.move(self.casa / "otro lado", self.cancion)
        with mock.patch.object(cabinas, "TOPE_ANTES", 2), mock.patch.object(cabinas, "_copia_instantanea", return_value=False), self.assertRaises(cabinas.Fallo) as f:
            self.toma()
        self.assertEqual(f.exception.clave, "grande")
        with mock.patch.object(cabinas, "_copiar_arbol", side_effect=subprocess.CalledProcessError(1, "cp")), self.assertRaises(cabinas.Fallo) as f:
            self.toma()
        self.assertEqual(f.exception.clave, "copiar")
        self.assertEqual(os.listdir(tomas.carpeta("mezcla")), [])
        with self.assertRaises(cabinas.Fallo) as f:
            tomas.empezar(cabinas.nueva("Otra", [(str(self.cancion), "rw")]))
        self.assertEqual(f.exception.clave, "sin-tomas")

    def test_junto_con_una_carpeta_directa(self):
        """Una cabina puede tener una carpeta en tomas y otra directa: cada una lleva su propia cuenta."""
        directa = self.casa / "Música" / "Directa"
        directa.mkdir()
        (directa / "a.txt").write_text("a")
        conf = cabinas.nueva("Mixta", [(str(self.cancion), "tomas"), (str(directa), "rw")])
        cabinas.guardar_antes(conf)
        n = tomas.empezar(conf)
        (tomas.copia("mixta", n, "Canción") / "letra.txt").write_text("toma")
        (directa / "a.txt").write_text("directo")
        cabinas.guardar_cierre(conf)
        self.assertEqual([x["ruta"] for x in cabinas.cambios("mixta")], ["a.txt"])
        tomas.elegir("mixta", n)
        self.assertEqual([(x["carpeta"], x["ruta"]) for x in cabinas.cambios("mixta")], [("Canción", "letra.txt"), ("Directa", "a.txt")])
        self.assertFalse(cabinas.mal_cerrada("mixta"))
        cabinas.deshacer("mixta", "tomas")
        self.assertEqual(((self.cancion / "letra.txt").read_text(), (directa / "a.txt").read_text()), ("verso uno", "directo"))
        cabinas.deshacer("mixta")
        self.assertEqual((directa / "a.txt").read_text(), "a")
        self.assertEqual(json.loads((cabinas.carpeta("mixta") / "cabina.json").read_text())["elegida"], 0)


if __name__ == "__main__":
    unittest.main()
