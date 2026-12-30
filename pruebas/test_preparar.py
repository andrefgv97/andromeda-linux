"""Guía del estudio. Sin interfaz, sin red y sin cargar código de ningún plugin."""

import json
import os
import subprocess
import sys
import unittest
from unittest import mock

from apoyo import RAIZ, CasaDePrueba
from andromeda import preparar as p


class Audio(unittest.TestCase):
    def test_monitor_no_es_microfono(self):
        muestra = [{"name": "salida.monitor"}, {"name": "monitor", "monitor_of_sink": 4},
                   {"name": "interfaz", "description": "USB", "monitor_of_sink": None, "mute": True}]
        with mock.patch.object(p, "consultar", side_effect=[json.dumps(muestra), "interfaz"]):
            self.assertEqual(p.dispositivos("entrada"), [
                {"nombre": "interfaz", "texto": "USB", "actual": True, "silencio": True, "formato": ""}])

    def test_sin_servidor_no_es_lo_mismo_que_sin_dispositivos(self):
        for salida in (None, "roto", "{}"):
            with mock.patch.object(p, "consultar", return_value=salida):
                self.assertIsNone(p.dispositivos("salida"))
        with mock.patch.object(p, "consultar", return_value="[]"):
            self.assertEqual(p.dispositivos("salida"), [])

    def test_comando_en_ingles(self):
        with mock.patch.object(p, "seleccionar", return_value="ok") as elegir:
            self.assertEqual(p.ejecutar(["choose", "input", "usb"]), {"aviso": "ok"})
            elegir.assert_called_once_with("entrada", "usb")

    def test_desconexion(self):
        with mock.patch.object(p, "dispositivos", return_value=[]), mock.patch.object(p, "consultar") as cambio:
            with self.assertRaises(p.Fallo):
                p.ejecutar(["elegir", "salida", "equipo"])
            cambio.assert_not_called()

    def test_verifica_el_cambio_y_no_toca_el_volumen(self):
        with CasaDePrueba(), mock.patch.object(p, "dispositivos", return_value=[{"nombre": "usb"}]), \
                mock.patch.object(p.ocupado, "grabando", return_value=False):
            for real in ("usb", "anterior", None):
                with mock.patch.object(p, "consultar", side_effect=["", real]) as cambio:
                    if real == "usb":
                        self.assertTrue(p.seleccionar("entrada", "usb"))
                    else:
                        with self.assertRaises(p.Fallo):
                            p.seleccionar("entrada", "usb")
                    self.assertEqual(cambio.call_args_list, [mock.call("pactl", "set-default-source", "usb"),
                                                            mock.call("pactl", "get-default-source")])

    def test_no_cambia_a_media_toma(self):
        with CasaDePrueba(), mock.patch.object(p, "dispositivos", return_value=[{"nombre": "usb"}]), \
                mock.patch.object(p, "consultar") as cambio:
            for escenario, grabando in ((True, False), (False, True), (False, False)):
                with mock.patch.object(p.escenario, "estado", return_value={"activo": escenario}), \
                        mock.patch.object(p.ocupado, "grabando", return_value=grabando):
                    if not escenario and not grabando:
                        p.estudio.ruta_prueba().touch()
                    with self.assertRaises(p.Fallo):
                        p.seleccionar("entrada", "usb")
            cambio.assert_not_called()


class Midi(unittest.TestCase):
    def test_solo_origenes(self):
        lista = "Port   Client name         Port name\n  0:1 System    Anuncio\n 14:0 Midi Through    Puerto\n 22:0 Keylab    1"
        with mock.patch.object(p, "consultar", return_value=lista):
            self.assertEqual(p.puertos(), [{"id": "22:0", "nombre": "Keylab · 1"}])

    def test_distingue_una_tecla_de_un_reloj(self):
        with CasaDePrueba() as casa, mock.patch.dict(os.environ, {"PATH": str(casa)}):
            # El proceso sustituye también a stdbuf. No necesita paquetes ALSA para probarlo.
            fingido = casa / "stdbuf"
            for evento, sirve in (("22:0  Note on  1, note 60, velocity 90", True),
                                  ("22:0  Control change   2, controller 7, value 30", True),
                                  ("22:0  Clock", False), ("23:0  Note on 1, note 49", False)):
                fingido.write_text(f"#!/bin/sh\necho '{evento}'\n")
                fingido.chmod(0o700)
                with mock.patch.object(p, "puertos", return_value=[{"id": "22:0"}]):
                    if sirve:
                        self.assertIn("22:0", p.probar_midi("22:0", 2))
                    else:
                        with self.assertRaises(p.Fallo):
                            p.probar_midi("22:0", 2)

    def test_no_abre_un_puerto_ausente(self):
        with mock.patch.object(p, "puertos", return_value=[]), mock.patch.object(p.subprocess, "Popen") as abrir:
            with self.assertRaises(p.Fallo):
                p.probar_midi("21:0")
            abrir.assert_not_called()


def elf(maquina):
    return b"\x7fELF\x02\x01" + bytes(10) + b"\x03\x00" + maquina.to_bytes(2, "little")


class Plugins(unittest.TestCase):
    def test_distingue_arm_mac_y_enlaces_sin_ejecutar(self):
        with CasaDePrueba() as casa, mock.patch.object(p.platform, "machine", return_value="aarch64"), \
                mock.patch.object(p, "rutas", return_value=[casa]), mock.patch.object(p.subprocess, "run") as correr:
            paquete = casa / "Fabricante" / "Synth.vst3"
            ruta = paquete / "Contents" / "aarch64-linux"
            ruta.mkdir(parents=True)
            (ruta / "Synth.so").write_bytes(elf(183))
            (casa / "Alias.vst3").symlink_to(paquete)
            (casa / "Mac.vst3" / "Contents" / "MacOS").mkdir(parents=True)
            (casa / "PC.vst3").write_bytes(elf(62))
            (casa / "bucle").symlink_to(casa)
            r = p.inventario("VST3")
            self.assertEqual((r["nativos"], r["otros"], r["parcial"]), (1, 2, False))
            self.assertEqual(sorted(r["revisar"]), ["Mac.vst3", "PC.vst3"])
            correr.assert_not_called()

    def test_lv2_clap_vst2_y_rutas_propias(self):
        with CasaDePrueba() as casa, mock.patch.object(p.platform, "machine", return_value="x86_64"):
            with mock.patch.dict(os.environ, {"VST_PATH": "/opt/dsp:relativa:/otra"}):
                self.assertEqual(list(map(str, p.rutas("VST2")[-2:])), ["/opt/dsp", "/otra"])
            with mock.patch.object(p, "rutas", return_value=[casa]):
                (casa / "delay.clap").write_bytes(elf(62))
                (casa / "echo.lv2").mkdir()
                (casa / "echo.lv2/manifest.ttl").touch()
                (casa / "echo.lv2/echo.so").write_bytes(elf(62))
                (casa / "windows.clap").write_bytes(b"MZ")
                self.assertEqual(p.inventario("LV2")["nativos"], 1)
                self.assertEqual(p.inventario("VST2")["nativos"], 1)
                self.assertEqual(p.inventario("CLAP")["nativos"], 1)
                self.assertEqual(p.inventario("CLAP")["otros"], 1)


class Herramientas(unittest.TestCase):
    def test_vincula_sin_abrir_y_olvida_sin_borrar(self):
        with CasaDePrueba() as casa, mock.patch.object(p, "consultar", return_value="") as abrir:
            for app in p.APPS:
                fichero = casa / (app + " ' à #.html")
                fichero.touch()
                eleccion = subprocess.CompletedProcess([], 0, str(fichero) + "\n")
                with mock.patch.object(p.subprocess, "run", return_value=eleccion):
                    p.ejecutar(["vincular", app])
                self.assertEqual(p.archivos()[app], str(fichero))
                self.assertEqual(p.configuracion().stat().st_mode & 0o777, 0o600)
                abrir.assert_not_called()
                p.ejecutar(["abrir", app])
                abrir.assert_called_once_with("xdg-open", fichero.as_uri())
                abrir.reset_mock()
                p.ejecutar(["olvidar", app])
                self.assertNotIn(app, p.archivos())
                self.assertTrue(fichero.is_file())
                with self.assertRaises(p.Fallo):
                    p.abrir(app)

    def test_solo_destinos_conocidos(self):
        with CasaDePrueba() as casa, mock.patch.object(p, "consultar", return_value="") as abrir:
            ruta = casa / "otro.desktop"
            ruta.touch()
            p.comun.escribir_json(p.configuracion(), {"fx": str(ruta)})
            for destino in ("fx", "https://ejemplo.invalid", "orquesta"):
                with self.assertRaises(p.Fallo):
                    p.ejecutar(["abrir", destino])
            enlace = casa / "otra.html"
            enlace.symlink_to(ruta)
            p.comun.escribir_json(p.configuracion(), {"fx": str(enlace)})
            with self.assertRaises(p.Fallo):
                p.ejecutar(["open", "fx"])
            abrir.assert_not_called()
            p.abrir("lite")
            abrir.assert_called_once_with("xdg-open", "https://andromedaphantom.com/fx-lite/")

    def test_latencia_solo_da_instrucciones(self):
        with mock.patch.object(p.shutil, "which", return_value="konsole"), mock.patch.object(p.subprocess, "Popen") as lanzar:
            p.abrir("latencia")
            self.assertEqual(lanzar.call_args.args[0], ["konsole", "--hold", "-e", "andromeda", "estudio", "latencia"])

    def test_estado_sin_red_ni_sesion(self):
        with CasaDePrueba() as casa:
            salida = subprocess.run([sys.executable, "-B", str(RAIZ / "usr/bin/andromeda-preparar"), "--json"],
                                    capture_output=True, text=True, check=True, env={**os.environ, "PATH": str(casa)})
            datos = json.loads(salida.stdout)
            self.assertEqual([datos[k] for k in ("salida", "entrada", "midi")], [None] * 3)
            self.assertEqual(len(datos["apps"]), 2)
            self.assertFalse((casa / ".config").exists())


if __name__ == "__main__":
    unittest.main()
