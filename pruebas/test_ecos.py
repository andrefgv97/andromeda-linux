"""Ecos de punta a punta, con una carpeta que hace de disco externo: preparar, copiar,
ver versiones, recuperar, simulacro, clave nueva y abrir las copias en otra computadora."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from apoyo import RAIZ, CasaDePrueba, cargar

os.environ["ANDROMEDA_ECOS_EXCLUIR"] = str(RAIZ / "usr/share/andromeda/ecos/excluir.txt")
ecos = cargar("usr/bin/andromeda-ecos")
ecos.automatico = lambda encender: None              # sin tocar los servicios de quien prueba
ecos.comun.avisar = lambda *a, **k: None


class Claves(unittest.TestCase):
    def test_se_entiende_como_la_escriban(self):
        clave = ecos.clave_nueva()
        self.assertRegex(clave, r"^([0-9A-HJKMNP-TV-Z]{5}-){5}[0-9A-HJKMNP-TV-Z]{5}$")
        for escrita in (clave.lower(), clave.replace("-", ""), clave.replace("-", " "), clave.replace("0", "o").replace("1", "l"), f"  {clave}\n"):
            self.assertEqual(ecos.clave_limpia(escrita), clave)
        self.assertEqual(ecos.clave_limpia("otra cosa"), "otra cosa")

    def test_no_se_repiten(self):
        self.assertEqual(len({ecos.clave_nueva() for _ in range(200)}), 200)


class CadaHora(unittest.TestCase):
    """Las de este mismo disco, sin btrfs: para Ecos son carpetas de solo lectura con su fecha."""

    def setUp(self):
        self._casa = CasaDePrueba()
        self.casa = Path(os.path.realpath(self._casa.__enter__()))
        self.addCleanup(self._casa.__exit__)
        self.casas = self.casa.parent / f"casas-{self.casa.name}"
        self.addCleanup(shutil.rmtree, self.casas, True)
        adentro = os.path.relpath(self.casa, self.casa.parent)
        horas = self.casas / "horas"
        horas.parent.mkdir()
        horas.write_text("#!/bin/sh\necho si\n")
        horas.chmod(0o755)
        self.enterContext(mock.patch.object(ecos, "HORAS", str(horas)))
        self.enterContext(mock.patch.object(ecos, "CASAS", self.casa.parent))
        self.enterContext(mock.patch.object(ecos, "carpeta_horas", lambda: self.casas / ".ecos"))
        self.letra = self.casa / "Letras" / "faro [demo].txt"
        # Tres horas: la primera sin la letra, y luego dos versiones suyas.
        for hora, texto in (("2026-12-22T150000Z", None), ("2026-12-22T160000Z", "prende la luz"), ("2026-12-22T170000Z", "prende la luz del faro")):
            base = self.casas / ".ecos" / hora / adentro
            (base / "Letras").mkdir(parents=True)
            if texto:
                DePuntaAPunta.escribir(base / "Letras" / self.letra.name, texto.encode(), f"2026-12-22 {int(hora[11:13]) - 1}:30")
        shutil.copytree(self.casas / ".ecos/2026-12-22T170000Z" / adentro, self.casas / ".ecos/2026-12-22T180000Z" / adentro)
        DePuntaAPunta.escribir(self.letra, b"lo borre todo", "2026-12-22 18:40")

    def decir(self, *orden):
        with mock.patch.object(sys, "argv", ["andromeda-ecos", *map(str, orden), "--json"]), mock.patch.object(ecos.os, "getuid", lambda: 1000), \
                contextlib.redirect_stdout(io.StringIO()) as dicho, contextlib.suppress(SystemExit):
            ecos.main()
        return json.loads(dicho.getvalue())

    def test_sirven_sin_disco_externo(self):
        e = self.decir("estado")
        self.assertEqual((e["configurado"], e["horas"]["encendido"], e["horas"]["puede"], e["horas"]["copias"]), (False, True, "si", 4))
        fechas = self.decir("fechas")["copias"]
        self.assertEqual([(c["id"], c["donde"]) for c in fechas], [(f"aqui-2026-12-22T{h}0000Z", "aqui") for h in (18, 17, 16, 15)])
        self.assertGreater(fechas[0]["cuando"], fechas[1]["cuando"])

    def test_versiones_y_de_vuelta(self):
        lista = self.decir("fechas", self.letra)["versiones"]
        self.assertEqual([v["tamano"] for v in lista], [22, 13])                 # la que se repite sale una vez
        traida = self.decir("recuperar", self.letra, "2")
        self.assertEqual(Path(traida["ruta"]).read_text(), "prende la luz")
        self.assertRegex(Path(traida["ruta"]).name, r"^faro \[demo\] \(eco 22 dic 2026, 15\.30\)\.txt$")
        self.assertEqual(self.letra.read_text(), "lo borre todo")                # la de hoy no se toca
        self.letra.unlink()
        self.assertEqual(self.decir("recuperar", self.letra, "aqui-2026-12-22T180000Z")["ruta"], str(self.letra))
        self.assertEqual(self.letra.read_text(), "prende la luz del faro")

    def test_asomarse_y_traer_una_carpeta(self):
        a = self.decir("asomarse", self.casa / "Letras", "aqui-2026-12-22T160000Z")
        self.assertEqual((a["estaba"], [(x["nombre"], x["estado"]) for x in a["entradas"]]), (True, [(self.letra.name, "cambio")]))
        self.assertFalse(self.decir("asomarse", self.casa / "Otra", "aqui-2026-12-22T160000Z")["estaba"])
        self.assertFalse(self.decir("asomarse", "/etc", "aqui-2026-12-22T160000Z")["estaba"])
        self.assertEqual(self.decir("asomarse", self.casa, "aqui-2020-01-01T000000Z")["error"], "nada")
        traida = Path(self.decir("recuperar", self.casa / "Letras", "aqui-2026-12-22T160000Z")["ruta"])
        self.assertEqual((traida / self.letra.name).read_text(), "prende la luz")

    def test_encender_y_apagar(self):
        with mock.patch.object(ecos.subprocess, "run", side_effect=lambda orden, **k: subprocess.CompletedProcess(orden, 126 if orden[0] == "pkexec" else 0, "si\n", "")):
            self.assertEqual(self.decir("horas", "off")["error"], "permiso")
        with mock.patch.object(ecos, "HORAS", str(self.casas / "no-hay")):
            self.assertEqual(self.decir("horas", "on")["error"], "no-puede")
        shutil.rmtree(self.casas / ".ecos")
        self.assertEqual(self.decir("fechas")["error"], "sin-disco")
        self.assertFalse(self.decir("horas")["horas"]["encendido"])


@unittest.skipUnless(shutil.which("restic"), "sin restic")
class DePuntaAPunta(unittest.TestCase):
    def setUp(self):
        self._casa = CasaDePrueba()
        self.casa = Path(os.path.realpath(self._casa.__enter__()))
        self.disco = Path(tempfile.mkdtemp(prefix="andromeda-disco-"))
        (self.disco / "fotos de antes").mkdir()
        (self.disco / "fotos de antes" / "playa.jpg").write_bytes(b"lo que ya tenia el disco")
        musica = self.casa / "Música"
        musica.mkdir()
        self.cancion = musica / "canción [final] *.flac"
        self.escribir(self.cancion, b"primera toma", "2026-10-03 12:00")
        (self.casa / ".cache" / "x").mkdir(parents=True)
        (self.casa / ".cache" / "x" / "basura").write_bytes(b"no se copia")
        juegos = self.casa / ".local/share/Steam/steamapps"
        (juegos / "common" / "Juego").mkdir(parents=True)
        (juegos / "common" / "Juego" / "datos.bin").write_bytes(b"pesado")
        (juegos / "compatdata" / "1" / "pfx").mkdir(parents=True)
        (juegos / "compatdata" / "1" / "pfx" / "partida.sav").write_bytes(b"mi partida")

    def tearDown(self):
        ecos.desmontar_copias()
        self._casa.__exit__()
        shutil.rmtree(self.disco, ignore_errors=True)

    @staticmethod
    def escribir(ruta, datos, cuando):
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(datos)
        s = time.mktime(time.strptime(cuando, "%Y-%m-%d %H:%M"))
        os.utime(ruta, (s, s))

    def test_ida_y_vuelta(self):
        conf, clave = ecos.preparar(self.disco)
        repo = ecos.repositorio(conf)
        self.assertTrue((repo / "config").is_file())
        self.assertEqual(repo.parent, self.disco / "Andromeda Ecos")
        self.assertEqual(os.stat(ecos.ruta_llave()).st_mode & 0o777, 0o600)
        self.assertEqual((self.disco / "fotos de antes" / "playa.jpg").read_bytes(), b"lo que ya tenia el disco")

        una = ecos.copiar()
        self.assertGreater(una["cambiados"], 1)
        self.escribir(self.cancion, b"segunda toma, mas larga", "2026-11-20 18:30")
        self.escribir(self.casa / "Documentos/letra.txt", "adiós".encode(), "2026-11-20 18:31")
        ecos.copiar()
        (self.casa / "Documentos/letra.txt").unlink()
        self.escribir(self.cancion, b"la de hoy", "2026-12-14 09:00")
        ecos.copiar()

        # Versiones: las tres distintas, de la más nueva a la más vieja.
        lista = ecos.versiones(repo, conf, self.cancion)
        self.assertEqual([v["tamano"] for v in lista], [9, 23, 12])
        # Lo borrado también tiene eco.
        self.assertEqual(len(ecos.versiones(repo, conf, self.casa / "Documentos/letra.txt")), 1)
        # Lo que no se copia, no está; la partida guardada, sí.
        dentro = subprocess.run(["restic", "ls", "latest"], env=ecos.entorno(repo), capture_output=True, text=True).stdout
        self.assertNotIn("basura", dentro)
        self.assertNotIn("datos.bin", dentro)
        self.assertIn("partida.sav", dentro)

        # Recuperar no pisa el archivo de hoy y conserva la fecha del eco.
        destino = ecos.nombre_de_eco(self.cancion, lista[2]["cambio"])
        ecos.traer(repo, lista[2], destino)
        self.assertEqual(destino.name, "canción [final] * (eco 3 oct 2026, 12.00).flac")
        self.assertEqual(destino.read_bytes(), b"primera toma")
        self.assertEqual(self.cancion.read_bytes(), b"la de hoy")
        self.assertAlmostEqual(destino.stat().st_mtime, lista[2]["cambio"], delta=0.01)
        self.assertEqual([a.name for a in self.cancion.parent.iterdir() if a.name.startswith(".eco")], [])

        # Simulacro: los archivos que no han cambiado se recuperan idénticos.
        r = ecos.revisar(repo, conf)
        self.assertGreater(r["probados"], 0)
        self.assertEqual(r["probados"], r["iguales"])

        # Otra clave: la nueva abre y la anterior ya no.
        nueva = ecos.agregar_clave(repo, conf)
        for valor, abre in ((nueva, True), (clave, False)):
            hecho = subprocess.run(["restic", "cat", "config", "--no-lock"], env=dict(ecos.entorno(repo), RESTIC_PASSWORD=valor, RESTIC_PASSWORD_FILE=""),
                                   capture_output=True)
            self.assertEqual(hecho.returncode == 0, abre)

        # Se pierde la computadora: otra cuenta, otra carpeta personal, solo el disco y la clave.
        self._casa.__exit__()
        self._casa = CasaDePrueba()
        otra = Path(os.path.realpath(self._casa.__enter__()))
        self.assertIsNone(ecos.config())
        with self.assertRaises(ecos.Fallo) as fallo:
            ecos.abrir(repo, clave)
        self.assertEqual(fallo.exception.clave, "clave")
        self.assertIsNone(ecos.config())
        conf2, cuantas = ecos.abrir(repo, nueva.lower().replace("-", " "))
        self.assertEqual(cuantas, 3)
        ayer = ecos.versiones(repo, conf2, otra / "Música" / self.cancion.name)
        self.assertEqual(len(ayer), 3)
        (otra / "Música").mkdir()
        ecos.traer(repo, ayer[1], otra / "Música" / "segunda.flac")
        self.assertEqual((otra / "Música" / "segunda.flac").read_bytes(), b"segunda toma, mas larga")

    @unittest.skipUnless(os.access("/dev/fuse", os.R_OK | os.W_OK), "sin /dev/fuse")
    def test_asomarse_a_una_fecha(self):
        conf, _ = ecos.preparar(self.disco)
        repo = ecos.repositorio(conf)
        musica = self.cancion.parent
        self.escribir(musica / "se va.txt", b"letra", "2026-10-03 12:00")
        self.escribir(musica / "se queda.txt", b"igual", "2026-10-03 12:00")
        (musica / "Demos").mkdir()
        ecos.copiar()
        vieja = ecos.copias(repo, conf)[0]["id"]
        self.escribir(self.cancion, b"segunda toma, mejor", "2026-10-09 12:00")
        (musica / "se va.txt").unlink()
        self.escribir(musica / "recien.txt", b"nueva", "2026-10-09 12:00")
        ecos.copiar()
        self.assertEqual(len(ecos.copias(repo, conf)), 2)           # la lista guardada se entera de la copia nueva
        entonces = ecos.asomarse(repo, conf, musica, vieja)
        self.assertEqual([(e["nombre"], e["estado"]) for e in entonces["entradas"]],
                         [("Demos", "igual"), (self.cancion.name, "cambio"), ("recien.txt", "nuevo"), ("se queda.txt", "igual"), ("se va.txt", "falta")])
        self.assertEqual((Path(entonces["dentro"]) / "se va.txt").read_bytes(), b"letra")
        self.assertEqual((Path(entonces["dentro"]) / self.cancion.name).read_bytes(), b"primera toma")
        self.assertNotIn(".cache", [e["nombre"] for e in ecos.asomarse(repo, conf, self.casa, vieja)["entradas"]])
        self.assertEqual({e["estado"] for e in ecos.asomarse(None, conf, musica)["entradas"]}, {"igual"})
        with self.assertRaises(ecos.Fallo):
            ecos.asomarse(repo, conf, musica, "ffffffffffff")

    def test_espera_mientras_grabas(self):
        conf, _ = ecos.preparar(self.disco)
        (self.casa / "grande.bin").write_bytes(os.urandom(60_000_000))
        motivo = Path(os.environ["XDG_RUNTIME_DIR"]) / "motivo"
        motivo.write_text("grabando")
        os.environ["ANDROMEDA_ECOS_ESTORBA"] = str(motivo)
        antes, ecos.MIRAR_CADA = ecos.MIRAR_CADA, 0.1
        try:
            vistos = []
            terminado = threading.Event()

            def mirar():
                while not terminado.wait(0.1):
                    a = ecos.avance_actual()
                    if a and a["fase"] == "pausa" and "pausa" not in vistos:
                        vistos.append("pausa")
                        motivo.write_text("")          # dejó de grabar
            hilo = threading.Thread(target=mirar)
            hilo.start()
            hecha = ecos.copiar(automatica=True)
            terminado.set()
            hilo.join()
            self.assertEqual(vistos, ["pausa"])
            self.assertGreater(hecha["pausa"], 0)
            self.assertGreater(hecha["nuevo"], 50_000_000)
            self.assertIsNone(ecos.avance_actual())
        finally:
            os.environ.pop("ANDROMEDA_ECOS_ESTORBA")
            ecos.MIRAR_CADA = antes

    def test_no_acepta_una_carpeta_de_la_casa(self):
        with self.assertRaises(ecos.Fallo):
            ecos.preparar(self.casa / "Música")

    def test_nunca_sobre_copias_que_ya_estan(self):
        uno, _ = ecos.preparar(self.disco)
        dos, _ = ecos.preparar(self.disco)
        self.assertNotEqual(uno["carpeta"], dos["carpeta"])
        self.assertTrue((Path(uno["carpeta"]) / "config").is_file())

    def test_disco_desconectado(self):
        conf, _ = ecos.preparar(self.disco)
        shutil.move(self.disco / "Andromeda Ecos", self.disco / "otro lado")
        with self.assertRaises(ecos.Fallo) as fallo:
            ecos.copiar()
        self.assertEqual(fallo.exception.clave, "desconectado")
        self.assertIsNone(ecos.avance_actual())


if __name__ == "__main__":
    unittest.main()
