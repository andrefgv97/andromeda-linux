"""Radeon 780M sin hardware. El árbol sysfs, D-Bus y los procesos son simulados.

SPDX-License-Identifier: GPL-2.0-or-later
"""

import contextlib
import fcntl
import io
import json
import subprocess
import sys
import unittest
from unittest import mock

from apoyo import CasaDePrueba, cargar
from andromeda import comun, radeon as r

programa = cargar("usr/bin/andromeda-gpu")
CPU = "AMD Ryzen 7 H 255 w/ Radeon 780M Graphics"
PCI = "0000:c3:00.0"
OTRA = "0000:b4:01.0"
MUESTRA = {"ok": True, "verificado": True, "gpu": "AMD Radeon 780M Graphics (RADV PHOENIX)",
           "pci_bus": PCI, "tflops": 3.125, "mediana_ms": 43.98}


def escribir(carpeta, **archivos):
    for nombre, dato in archivos.items():
        ruta = carpeta / nombre
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(str(dato) + "\n")


class Equipo(unittest.TestCase):
    def setUp(self):
        self.casa = self.enterContext(CasaDePrueba())
        self.enterContext(mock.patch.multiple(r, DRM=self.casa / "drm", FUENTES=self.casa / "energia",
                                              IDS=self.casa / "amdgpu.ids", CPU=self.casa / "cpuinfo"))
        self.modo = self.enterContext(mock.patch.object(r.modo, "actual", return_value="normal"))
        r.CPU.write_text(f"processor : 0\nmodel name\t: {CPU}\n")
        r.IDS.write_text("15BF,\tDD,\tAMD Radeon 780M\n15BF,\tD2,\tAMD Radeon 760M\n15BF,\tCA,\tAMD Radeon 740M\n")
        self.dev = self.tarjeta("card1", PCI)
        self.hw = self.dev / "hwmon/hwmon4"
        escribir(self.hw, name="amdgpu", temp1_input=51000, temp2_input=56600, freq1_input=1980000000)
        self.resultado = comun.carpeta_estado() / "radeon-prueba.json"

    @staticmethod
    def tarjeta(card, pci):
        dev = r.DRM / card / "device"
        escribir(dev, vendor="0x1002", device="0x15bf", revision="0xdd", uevent=f"DRIVER=amdgpu\nPCI_SLOT_NAME={pci}",
                 gpu_busy_percent=12, mem_info_gtt_used=2**30, mem_info_gtt_total=8 * 2**30)
        return dev


class Deteccion(Equipo):
    def test_seleccion_por_revision_o_procesador(self):
        self.assertEqual(r.procesador(), CPU)
        self.assertEqual(r.detectar("otro procesador"), (self.dev, PCI))
        escribir(self.dev, revision="0xff")
        self.assertEqual(r.detectar("otro procesador"), (None, ""))
        self.assertEqual(r.detectar(CPU), (self.dev, PCI))
        escribir(self.dev, device="0x1234")
        self.assertEqual(r.detectar(CPU), (None, ""))

    def test_una_revision_distinta_gana_al_id_compartido(self):
        for rev in ("0xd2", "0xca"):
            escribir(self.dev, revision=rev)
            self.assertEqual(r.detectar(CPU), (None, ""))
        for nombre in ("AMD Radeon 890M", "AMD Radeon 880M"):
            escribir(self.dev, revision="0xff", product_name=nombre)
            self.assertEqual(r.detectar(CPU), (None, ""))

    def test_driver_vendor_y_pci_validos(self):
        for pci in ("", "0000:af:00.8", "0000:aa:20.0", "0000:11:00.0;foo"):
            escribir(self.dev, uevent=f"DRIVER=amdgpu\nPCI_SLOT_NAME={pci}")
            self.assertFalse(r.estado()["compatible"])
        escribir(self.dev, uevent=f"DRIVER=virtio_gpu\nPCI_SLOT_NAME={PCI}")
        self.assertFalse(r.estado()["compatible"])
        escribir(self.dev, uevent=f"DRIVER=amdgpu\nPCI_SLOT_NAME={PCI}", vendor="0x10de")
        self.assertFalse(r.estado()["compatible"])

    def test_no_confunde_un_conector_ni_elige_entre_dos_tarjetas(self):
        self.tarjeta("card1-DP-1", OTRA)
        self.assertEqual(r.detectar(CPU), (self.dev, PCI))
        self.tarjeta("card12", OTRA)
        self.assertEqual(r.detectar(CPU), (None, ""))
        self.assertFalse(r.estado()["automatico"])

    def test_picos_del_255_no_son_una_medicion(self):
        for modelo in (CPU, "AMD Ryzen 7 H255", "AMD Ryzen 7 255 w/ Radeon 780M Graphics"):
            self.assertEqual(r.limites(modelo), (3.994, 7.987))
        for modelo in ("AMD Ryzen 7 7840U", "AMD Ryzen 7 H2550", "AMD Ryzen 5 H 255", ""):
            self.assertEqual(r.limites(modelo), (None, None))
        self.assertIsNone(r.estado()["prueba"])

    def test_sensores_unidades_y_limites(self):
        escribir(self.dev / "hwmon/hwmon0", name="otro", temp1_input=99000)
        self.assertEqual(r.sensores(self.dev), {"uso": 12, "mhz": 1980, "temperatura": 56.6,
                                                "gtt_usada": 2**30, "gtt_total": 8 * 2**30})
        escribir(self.hw, temp1_input="?", temp2_input=160000, freq1_input=0)
        escribir(self.dev, gpu_busy_percent=101, pp_dpm_sclk="0: 400 MHz\n1: 1925Mhz *\n2: 2600 MHz",
                 mem_info_gtt_used=-1, mem_info_gtt_total="9" * 35)
        self.assertEqual(r.sensores(self.dev), {"uso": None, "mhz": 1925, "temperatura": None,
                                                "gtt_usada": None, "gtt_total": None})

    def test_overdrive_solo_lectura(self):
        escribir(self.dev, pp_od_clk_voltage="OD_RANGE:\nGFXCLK: 400Mhz 2600Mhz", power_dpm_force_performance_level="auto")
        antes = {p: p.read_bytes() for p in self.dev.rglob("*") if p.is_file()}
        self.assertEqual(r.estado()["controles"], {"dpm": "auto", "overdrive_visible": True,
                                                   "rango_mhz": [400, 2600], "escrituras": False})
        self.assertEqual(antes, {p: p.read_bytes() for p in self.dev.rglob("*") if p.is_file()})


class Politica(Equipo):
    def test_histeresis_y_vuelta_a_empezar(self):
        p = r.Demanda()
        self.assertEqual([p.paso(x) for x in (70, 85, 69, 70, 80, 70)], [False] * 5 + [True])
        self.assertTrue(all(p.paso(x) for x in (36, 35, 35, 35, 35, 36, 10, 0, 35, 35)))
        self.assertFalse(p.paso(35))
        for freno in ("audio", "eco", "calor", "bateria", "datos"):
            self.assertEqual([p.paso(90) for _ in range(3)], [False, False, True])
            self.assertFalse(p.paso(99, freno))
            self.assertEqual((p.arriba, p.abajo), (0, 0))
        self.assertFalse(p.paso(None))

    def test_calor_se_reanuda_por_debajo_de_75(self):
        p = r.Demanda()
        for temp, razon in ((84.9, ""), (85, "calor"), (80, "calor"), (75, "calor"), (74.9, "")):
            impedimento = r.impedimento({"temperatura": temp, "uso": 99}, p.caliente)
            self.assertEqual(impedimento, razon)
            p.paso(99, impedimento)
        for temp, uso in ((None, 55), (64, None)):
            self.assertEqual(r.impedimento({"temperatura": temp, "uso": uso}), "datos")

    def test_grabacion_escenario_eco_y_bateria(self):
        d = r.estado()
        bateria = r.FUENTES / "BAT0"
        escribir(bateria, type="Battery", scope="Device", status="Discharging")
        self.assertFalse(r.bateria())
        escribir(bateria, scope="System")
        self.assertEqual(r.impedimento(d), "bateria")
        self.modo.return_value = "eco"
        self.assertEqual(r.impedimento(d), "eco")
        self.modo.return_value = "estudio"
        self.assertEqual(r.impedimento(d), "audio")
        self.modo.return_value = "normal"
        for marca in ("escenario.json", "../andromeda-escenario/activo", "../andromeda-estudio/activo"):
            ruta = comun.carpeta_sesion() / marca
            ruta.parent.mkdir(exist_ok=True)
            ruta.touch()
            self.assertEqual(r.impedimento(d), "audio")
            ruta.unlink()

    def test_si_no_hay_datos_de_pipewire_se_protege_el_audio(self):
        entrada = [{"info": {"state": "running", "props": {"media.class": "Stream/Input/Audio"}}}]
        with mock.patch.object(r.subprocess, "run") as orden:
            for salida, esperado in (("[]", False), (json.dumps(entrada), True), ("{", True), ("{}", True)):
                orden.return_value.stdout = salida
                self.assertEqual(r.grabando(), esperado)
            for error in (FileNotFoundError(), subprocess.TimeoutExpired("pw-dump", 2)):
                orden.side_effect = error
                self.assertTrue(r.grabando())

    def test_entorno_del_hijo_y_preferencias_existentes(self):
        d, base = r.estado(), {"LANG": "es_MX.UTF-8"}
        with mock.patch.object(r.shutil, "disk_usage") as disco:
            disco.return_value.free = 17 * 2**30
            for tipo, cache in (("ia", None), ("prueba", None), ("juegos", "4G"), ("3d", "2G")):
                hijo = r.entorno(d, tipo, base)
                self.assertEqual(hijo["DRI_PRIME"], "pci-0000_c3_00_0")
                self.assertEqual(hijo.get("MESA_SHADER_CACHE_MAX_SIZE"), cache)
            self.assertEqual(base, {"LANG": "es_MX.UTF-8"})
            elegido = {"DRI_PRIME": "1", "MESA_SHADER_CACHE_MAX_SIZE": "1G"}
            self.assertEqual(r.entorno(d, "3d", elegido), elegido)
            disco.return_value.free = 16 * 2**30
            self.assertNotIn("MESA_SHADER_CACHE_MAX_SIZE", r.entorno(d, "juegos", base))
            self.assertEqual(r.entorno({"compatible": False}, "juegos", base), base)

    def test_monitor_suelta_al_grabar_y_borra_el_estado_al_salir(self):
        escribir(self.dev, gpu_busy_percent=91)
        motivos = []
        with mock.patch.object(r, "Perfil") as perfil, mock.patch.object(r, "automatico", side_effect=[True] * 4 + [False]), \
                mock.patch.object(r, "grabando", side_effect=[False, True]), \
                mock.patch.object(r.time, "sleep", lambda _: motivos.append(comun.leer_json(r.registro())["motivo"])):
            perfil.return_value.poner.return_value = "activo"
            r.vigilar()
            perfil.return_value.poner.assert_called_once()
            self.assertGreaterEqual(perfil.return_value.soltar.call_count, 2)
        self.assertEqual(motivos, ["espera", "espera", "activo", "audio"])
        self.assertFalse(r.registro().exists())

    def test_rechaza_estado_de_otra_sesion_y_respeta_desactivacion(self):
        with mock.patch.object(r.time, "monotonic", return_value=100):
            for cuando, activo in ((101, False), (88, False), (89, True)):
                comun.escribir_json(r.registro(), {"motivo": "activo", "cuando": cuando})
                self.assertEqual(r.estado()["activo"], activo)
            comun.escribir_json(r.ajustes(), {"auto": False})
            self.assertFalse(r.estado()["activo"] or r.estado()["automatico"])


class PerfilDBus(unittest.TestCase):
    def setUp(self):
        self.dbus = mock.Mock()
        self.enterContext(mock.patch.dict(sys.modules, {"dbus": self.dbus}))
        self.bus = self.dbus.SystemBus.return_value
        self.servicio = self.dbus.Interface.return_value
        self.servicio.HoldProfile.return_value = 23
        self.perfil = r.Perfil()

    def test_una_sola_peticion_y_se_respeta_el_cambio_manual(self):
        self.servicio.Get.side_effect = ["balanced", "performance", "performance", "balanced"]
        self.assertEqual(self.perfil.poner(), "activo")
        self.assertEqual(self.perfil.ficha, 23)
        self.assertEqual(self.perfil.poner(), "activo")
        self.assertEqual(self.perfil.poner(), "manual")
        self.assertEqual(self.perfil.poner(), "manual")
        self.dbus.SystemBus.assert_called_once_with(private=True)
        self.servicio.HoldProfile.assert_called_once_with("performance", "Radeon 780M", "andromeda-radeon", timeout=3)
        self.perfil.soltar()
        self.bus.close.assert_called_once()
        self.assertIsNone(self.perfil.ficha)

    def test_respeta_perfiles_existentes(self):
        for actual, motivo in (("power-saver", "eco"), ("performance", "activo")):
            self.servicio.Get.return_value = actual
            self.assertEqual(self.perfil.poner(), motivo)
            self.perfil.soltar()
        self.servicio.HoldProfile.assert_not_called()
        self.assertEqual(self.bus.close.call_count, 2)

    def test_sin_concesion_o_con_bus_caido_no_dice_activo(self):
        self.servicio.Get.return_value = "balanced"
        self.assertEqual(self.perfil.poner(), "perfil")
        self.servicio.Get.side_effect = type("DBusException", (Exception,), {"__module__": "dbus.exceptions"})()
        self.assertEqual(self.perfil.poner(), "perfil")
        self.assertEqual(self.bus.close.call_count, 2)
        self.assertIsNone(self.perfil.bus)


class Medicion(Equipo):
    def setUp(self):
        super().setUp()
        self.perfil = self.enterContext(mock.patch.object(r, "Perfil")).return_value
        self.perfil.poner.return_value = "activo"
        self.audio = self.enterContext(mock.patch.object(r, "grabando", return_value=False))
        self.iniciar = self.enterContext(mock.patch.object(r.subprocess, "Popen"))
        self.proceso = self.iniciar.return_value.__enter__.return_value
        self.proceso.returncode = 0
        self.proceso.communicate.return_value = (json.dumps(MUESTRA), None)

    def test_validacion_y_registro_vinculado_al_equipo(self):
        resultado = r.probar(r.estado())
        self.assertTrue(resultado["ok"])
        self.assertEqual(self.iniciar.call_args.args[0], [r.BENCH, "--json"])
        self.assertEqual(self.iniciar.call_args.kwargs["env"]["ANDROMEDA_PCI"], PCI)
        self.assertEqual((resultado["cpu"], resultado["pci"], resultado["perfil"]), (CPU, PCI, "activo"))
        self.assertEqual(comun.leer_json(self.resultado), resultado)
        self.assertEqual(r.estado()["prueba"], resultado)
        self.perfil.soltar.assert_called_once()
        for cambios in ({"pci": OTRA}, {"cpu": "otro"}, {"pci_bus": OTRA}, {"verificado": False}, {"tflops": True}):
            comun.escribir_json(self.resultado, {**resultado, **cambios})
            self.assertIsNone(r.estado()["prueba"], cambios)

    def test_rechaza_respuestas_invalidas_y_no_sobrescribe_la_ultima_medicion(self):
        comun.escribir_json(self.resultado, {"anterior": True})
        cambios = [{"ok": False}, {"verificado": False}, {"pci_bus": OTRA}, {"pci_bus": None}]
        cambios += [{campo: valor} for campo in ("tflops", "mediana_ms")
                    for valor in (None, False, True, "2", float("nan"), float("inf"), -1, 0)]
        for salida in ["mal", "[]", "null", *(json.dumps({**MUESTRA, **c}) for c in cambios)]:
            self.proceso.communicate.return_value = (salida, None)
            self.assertFalse(r.probar(r.estado())["ok"], salida)
        self.proceso.returncode = 2
        self.proceso.communicate.return_value = (json.dumps(MUESTRA), None)
        self.assertFalse(r.probar(r.estado())["ok"])
        self.assertEqual(comun.leer_json(self.resultado), {"anterior": True})

    def test_ninguna_carga_con_audio_calor_o_falta_de_datos(self):
        d = r.estado()
        for cambios in ({"compatible": False}, {"temperatura": None}, {"temperatura": 85}, {"uso": None}, {"uso": 36}):
            self.assertFalse(r.probar({**d, **cambios})["ok"])
        self.audio.return_value = True
        self.assertFalse(r.probar(d)["ok"])
        self.iniciar.assert_not_called()
        self.perfil.poner.assert_not_called()

    def test_si_empieza_a_grabar_durante_la_prueba_la_detiene_y_suelta_perfil(self):
        self.audio.side_effect = [False, True]
        self.proceso.communicate.side_effect = subprocess.TimeoutExpired("fp32", 0.5)
        self.assertFalse(r.probar(r.estado())["ok"])
        self.proceso.kill.assert_called_once()
        self.proceso.wait.assert_called_once()
        self.perfil.soltar.assert_called_once()
        self.assertFalse(self.resultado.exists())

    def test_perdida_de_gpu_temperatura_y_tiempo_maximo(self):
        for causa in ("ausente", "calor", "tiempo"):
            d = r.estado()
            self.proceso.communicate.side_effect = subprocess.TimeoutExpired("fp32", 0.5)
            dev = (None, "") if causa == "ausente" else (self.dev, PCI)
            with mock.patch.object(r, "detectar", return_value=dev), \
                    mock.patch.object(r, "sensores", return_value={"uso": 90, "temperatura": 86 if causa == "calor" else 55}), \
                    mock.patch.object(r.time, "monotonic", side_effect=[1, 50]):
                self.assertFalse(r.probar(d)["ok"])
        self.assertEqual(self.proceso.kill.call_count, 3)
        self.assertEqual(self.perfil.soltar.call_count, 3)
        self.assertFalse(self.resultado.exists())

    def test_sin_auto_puede_medir_sin_pedir_rendimiento(self):
        comun.escribir_json(r.ajustes(), {"auto": False})
        self.assertEqual(r.probar(r.estado())["perfil"], "apagado")
        self.perfil.poner.assert_not_called()

    def test_cli_impide_pruebas_simultaneas(self):
        with (comun.carpeta_sesion() / "radeon.lock").open("a") as bloqueo, contextlib.redirect_stdout(io.StringIO()) as salida:
            fcntl.flock(bloqueo, fcntl.LOCK_EX)
            self.assertEqual(programa.main(["test", "--json"]), 1)
        self.assertFalse(json.loads(salida.getvalue())["prueba"]["ok"])
        self.iniciar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
