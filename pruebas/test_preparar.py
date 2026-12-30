"""Guía del estudio. Sin interfaz, sin red y sin cargar código de ningún plugin."""

import json
import os
import subprocess
import sys
import unittest
import wave
from pathlib import Path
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

    def test_identifica_la_marca_sin_ejecutar_plugins(self):
        with CasaDePrueba() as casa, mock.patch.object(p.platform, "machine", return_value="x86_64"), \
                mock.patch.object(p, "rutas", return_value=[casa]), mock.patch.object(p.subprocess, "run") as correr:
            for nombre, meta in [("Sintetizador", b'{"Factory Info":{"Vendor":"Andromeda Phantom"}}'),
                                 ("Otro", b'{"Factory Info":{"Vendor":"Independiente"}}'),
                                 ("Incompleto", b'mal formado')]:
                contenido = casa / (nombre + ".vst3") / "Contents"
                (contenido / "x86_64-linux").mkdir(parents=True)
                (contenido / "x86_64-linux/plug.so").write_bytes(elf(62))
                (contenido / "Resources").mkdir()
                (contenido / "Resources/moduleinfo.json").write_bytes(meta)
            (casa / "Andrómeda").mkdir()
            (casa / "Andrómeda/Delay.clap").write_bytes(elf(62))
            (casa / "PhantomFX.clap").write_bytes(elf(62))
            (casa / "Orquesta Fantasma.clap").write_bytes(elf(183))
            (casa / "Andromeda Desktop.clap").write_bytes(b"MZ")
            self.assertEqual(p.inventario("VST3")["andromeda"], ["Sintetizador.vst3"])
            self.assertEqual(sorted(p.inventario("CLAP")["andromeda"]), ["Delay.clap", "PhantomFX.clap"])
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


class Pistas(unittest.TestCase):
    def setUp(self):
        self.casa = self.enterContext(CasaDePrueba())
        self.juego = self.casa / "Mi juego"
        self.juego.mkdir()
        self.proyecto = self.juego / "project.godot"
        self.proyecto.write_text("config_version=5\n")
        self.pista = self.casa / "Música de prueba.wav"
        with wave.open(str(self.pista), "wb") as wav:
            wav.setparams((2, 3, 48000, 0, "NONE", ""))
            wav.writeframes(bytes(6 * 100))

    def test_comparte_el_destino_y_conserva_la_mezcla(self):
        with mock.patch.object(p, "elegir_archivo", side_effect=[self.proyecto, self.pista]), \
                mock.patch.object(p.subprocess, "run") as iniciar:
            p.ejecutar(["proyecto"])
            self.assertEqual(p.traspaso.estado()["proyecto"], str(self.juego))
            una = p.ejecutar(["elegir-audio", str(self.juego)])
            otra = p.ejecutar(["send-audio", str(self.pista)])
            self.assertEqual(una["recurso"], "res://Musica/Música de prueba.wav")
            self.assertNotEqual(una["archivo"], otra["archivo"])
            for copia in (una, otra):
                self.assertEqual(Path(copia["archivo"]).read_bytes(), self.pista.read_bytes())
                self.assertEqual((copia["hz"], copia["canales"]), (48000, 2))
            iniciar.assert_not_called()

    def test_cli_en_un_proyecto_existente(self):
        p.traspaso.configurar(self.juego)
        resultado = subprocess.run([sys.executable, "-B", str(RAIZ / "usr/bin/andromeda-preparar"),
                                    "enviar-audio", str(self.pista)], text=True, capture_output=True, check=True)
        dato = json.loads(resultado.stdout)
        self.assertEqual(Path(dato["archivo"]).read_bytes(), self.pista.read_bytes())

    def test_cabecera_vorbis_no_opus(self):
        p.traspaso.configurar(self.juego)
        tema = self.casa / "ambiente.ogg"
        # Sólo se comprueban las cabeceras de contenedor y códec. Nunca se reproduce la pista.
        inicio = b"OggS\x00\x02" + bytes(20) + b"\x01\x1e\x01vorbis" + bytes(4)
        inicio += b"\x01" + (44100).to_bytes(4, "little") + bytes(13) + b"\x01"
        final = b"OggS\x00\x04" + bytes(20) + b"\x01\x02\x00\x00"
        tema.write_bytes(inicio + final)
        dato = p.enviar_audio(tema)
        self.assertEqual((dato["formato"], dato["canales"], dato["hz"]), ("OGG Vorbis", 1, 44100))
        for invalido in [inicio.replace(b"\x01vorbis", b"OpusHead") + final, inicio + final[:-1]]:
            tema.write_bytes(invalido)
            with self.assertRaises(p.Fallo):
                p.enviar_audio(tema)

    def test_seleccion_cancelada_y_destino_cambiado(self):
        p.traspaso.configurar(self.juego)
        with mock.patch.object(p, "elegir_archivo", return_value=None):
            self.assertIn("aviso", p.ejecutar(["project"]))
            self.assertIn("aviso", p.ejecutar(["elegir-audio", str(self.juego)]))
        with self.assertRaises(p.Fallo):
            p.enviar_audio(self.pista, esperado="otro proyecto")
        with mock.patch.object(p.traspaso, "estado",
                               side_effect=[{"proyecto": str(self.juego), "valido": True}, {"proyecto": "otro"}]):
            with self.assertRaises(p.Fallo):
                p.enviar_audio(self.pista)
        self.assertFalse((self.juego / "Musica").exists())

    def test_detecta_wav_extensible_antes_de_entregarlo_al_editor(self):
        p.traspaso.configurar(self.juego)
        wav = bytearray(self.pista.read_bytes())
        wav[20:22] = b"\xfe\xff"
        self.pista.write_bytes(wav)
        with self.assertRaisesRegex(p.Fallo, "Extensible"):
            p.enviar_audio(self.pista)
        self.assertFalse((self.juego / "Musica" / self.pista.name).exists())

    def test_rechaza_archivos_incompatibles_y_wav_incompleto(self):
        p.traspaso.configurar(self.juego)
        for nombre, datos in [("a.wav", b"RIFF"), ("b.ogg", b"MZ"), ("c.wav", self.pista.read_bytes()[:-1]),
                              ("d.desktop", self.pista.read_bytes())]:
            archivo = self.casa / nombre
            archivo.write_bytes(datos)
            with self.assertRaises(p.Fallo):
                p.enviar_audio(archivo)
        self.assertEqual(list((self.juego / "Musica").glob("*")), [])

    def test_en_vivo_en_prueba_o_sin_destino(self):
        with self.assertRaises(p.Fallo):
            p.enviar_audio(self.pista)
        p.traspaso.configurar(self.juego)
        with mock.patch.object(p.escenario, "estado", return_value={"activo": True}):
            with self.assertRaises(p.Fallo):
                p.enviar_audio(self.pista)
        p.estudio.ruta_prueba().touch()
        with self.assertRaises(p.Fallo):
            p.enviar_audio(self.pista)
        self.assertFalse((self.juego / "Musica").exists())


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
