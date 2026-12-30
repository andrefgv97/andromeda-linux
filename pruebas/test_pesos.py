"""Equilibrio en una sesión simulada: ni systemd ni los procesos del escritorio real reciben peticiones."""

import os
import unittest
from unittest import mock

from apoyo import CasaDePrueba
from andromeda import comun, pesos

try:
    import dbus
except ImportError:
    dbus = None

BLENDER = "app-andromeda-blender-42.scope"


class Aplicaciones(unittest.TestCase):
    def setUp(self):
        casa = self.enterContext(CasaDePrueba())
        self.enterContext(mock.patch.multiple(pesos, PROC=casa / "proc", GRUPOS=casa / "grupos"))
        self.apps = pesos.GRUPOS / pesos._base().lstrip("/")
        self.pid = 10

    def proceso(self, nombre="blender", unidad=BLENDER, uid=None, padre=1):
        self.pid += 1
        grupo = self.apps / unidad
        grupo.mkdir(parents=True, exist_ok=True)
        with (grupo / "cgroup.procs").open("a") as archivo:
            print(self.pid, file=archivo)
        ruta = pesos.PROC / str(self.pid)
        ruta.mkdir(parents=True)
        ids = "\t".join([str(os.getuid() if uid is None else uid)] * 4)
        (ruta / "status").write_text(f"Name:\t{nombre}\nUid:\t{ids}\nPPid:\t{padre}\n")
        (ruta / "cgroup").write_text(f"0::{pesos._base()}/{unidad}\n")
        (ruta / "exe").symlink_to("/usr/bin/" + nombre)
        return ruta

    def test_solo_scopes_privados_y_ejecutables_exactos(self):
        self.proceso()
        self.proceso("llama-server", "app-llama-2.scope")
        self.proceso("ardour9", "app-ardour-3.scope")
        self.proceso("gamescope", "app-gamescope-4.scope")
        self.proceso("ollama", "app-org.kde.konsole-1.scope")
        self.proceso("steam", "app-steam-otro.scope", uid=os.getuid() + 1)
        self.proceso("blender", "app-blender.service")
        self.proceso("blender", "session-3.scope")
        self.proceso("blender", "app.slice")
        self.proceso("blender-extra", "app-blender-otro.scope")
        self.proceso("blender", "app-blender-5.scope").joinpath("cgroup").write_text("0::/otra/sesion\n")
        self.proceso("ollama", "app-ia.scope").joinpath("exe").unlink()
        self.assertEqual(pesos._objetivos({"3d": 145, "ia": 45, "musica": 200, "juegos": 75}),
                         {BLENDER: 145, "app-llama-2.scope": 45, "app-ardour-3.scope": 200, "app-gamescope-4.scope": 75})

    def test_editores_con_version_en_el_ejecutable(self):
        self.proceso("ardour-9.1.0", "app-ardour-123.scope")
        self.proceso("Godot_v4.8-stable_linux.x86_64", "app-godot-43.scope")
        self.proceso("ardour-9.1.otro", "app-prueba-9.scope")
        self.assertEqual(pesos._objetivos({"musica": 125, "3d": 120}),
                         {"app-ardour-123.scope": 125, "app-godot-43.scope": 120})

    def test_andromeda_agentes_y_portatiles(self):
        self.proceso("andromeda-prisma", "app-prisma-3.scope")
        self.proceso("andromeda-engine", "app-engine-3.scope")
        self.proceso("andromeda-prisma-agent", "app-a-3.scope")
        self.proceso("andromeda-engine-agent", "app-b-4.scope")
        self.proceso("prisma-mio", "app-andromeda-prisma-7.scope")
        self.proceso("mi-motor", "app-andromeda-engine-12.scope")
        self.proceso("mi-motor", "app-andromeda-engine-otro.scope")
        self.proceso("andromeda-engine", "app-mezclada-3.scope")
        self.proceso("andromeda-engine-agent", "app-mezclada-3.scope", padre=self.pid)
        self.proceso("andromeda-prisma", "app-mezclada-4.scope")
        self.proceso("llama-server", "app-mezclada-4.scope", padre=self.pid)
        self.assertEqual(pesos._objetivos({"ia": 88, "3d": 100}),
                         {"app-prisma-3.scope": 100, "app-engine-3.scope": 100,
                          "app-a-3.scope": 88, "app-b-4.scope": 88,
                          "app-andromeda-prisma-7.scope": 100, "app-andromeda-engine-12.scope": 100})

    def test_guardar_nombres_y_pid_del_juego_separados_del_editor(self):
        for nombre in ("Godot_v4.8-stable_linux.x86_64", "andromeda-engine", "mi-motor"):
            unidad = f"app-andromeda-engine-{self.pid}.scope"
            editor = self.proceso(nombre, unidad)
            (editor / "cmdline").write_bytes(b"editor\0--editor\0")
            hijo = self.proceso(nombre, unidad, padre=editor.name)
            (hijo / "cmdline").write_bytes(b"editor\0--path\0res://\0--editor-pid\0" + editor.name.encode() + b"\0")
            (hijo / "stat").write_text(hijo.name + " (motor ) juego) S " + "0 " * 18 + "1999 0 0")
            self.assertEqual(pesos.partidas()[unidad], {int(hijo.name): 1999})
            self.assertEqual(pesos._objetivos({"3d": 125, "juegos": 160})[unidad], 160)
            self.assertEqual(pesos._objetivos({"3d": 125})[unidad], 125)
            with mock.patch.object(pesos.Pesos, "_aplicar") as aplicar:
                pesos.Pesos().jugar({unidad: {int(hijo.name): 1999}})
                aplicar.assert_called_once_with({unidad: 180})
            (hijo / "cmdline").write_bytes(b"editor\0--editor\0")
            self.assertNotIn(unidad, pesos.partidas())
            self.assertNotIn(unidad, pesos._objetivos({"juegos": 160}))

    def test_un_hijo_sin_relacion_no_es_un_juego(self):
        unidad = "app-andromeda-engine-123.scope"
        editor = self.proceso("andromeda-engine", unidad)
        (editor / "cmdline").write_bytes(b"editor\0-e\0")
        hijo = self.proceso("otro", unidad, padre=editor.name)
        (hijo / "cmdline").write_bytes(b"otro\0--path\0.\0--editor-pid\0" + editor.name.encode() + b"\0")
        self.assertFalse(pesos.partidas())

    def test_no_mover_shells_otras_apps_o_grupos_mixtos(self):
        for unidad, proceso in enumerate(("bash", "konsole", "ollama", "otro")):
            nombre = f"app-lanzador-{unidad}.scope"
            self.proceso("blender", nombre)
            self.proceso(proceso, nombre)
        self.proceso()
        (self.apps / BLENDER / "subgrupo").mkdir()
        self.assertFalse(pesos._objetivos({"3d": 80, "ia": 65}))

    def test_los_ayudantes_de_una_aplicacion_no_cuentan_dos_veces(self):
        self.proceso("bwrap")
        self.proceso(padre=self.pid)
        self.proceso("ayudante", padre=self.pid)
        self.assertEqual(pesos._objetivos({"3d": 180}), {BLENDER: 180})
        for valor in (-1, 0, 10001, 4.0, "5", True):
            self.assertFalse(pesos._objetivos({"3d": valor}))


@unittest.skipUnless(dbus, "hace falta python3-dbus")
class Prestamos(unittest.TestCase):
    def setUp(self):
        casa = self.enterContext(CasaDePrueba())
        self.enterContext(mock.patch.object(pesos, "GRUPOS", casa / "grupos"))
        self.grupo = pesos.GRUPOS / pesos._base().lstrip("/") / BLENDER
        self.grupo.mkdir(parents=True)
        self.peso = self.grupo / "cpu.weight"
        self.peso.write_text("100")
        self.ruta = comun.carpeta_sesion() / "pesos.json"
        self.datos = {"Id": BLENDER, "InvocationID": bytes(range(16)), "ActiveState": "active",
                      "ControlGroup": f"{pesos._base()}/{BLENDER}", "CPUWeight": pesos.SIN_PESO}
        self.bus = self.enterContext(mock.patch.object(dbus, "SessionBus"))
        self.gestor = mock.Mock()
        self.gestor.GetUnit.return_value = "/unidad"
        self.gestor.Get.side_effect = self.leer
        self.gestor.SetUnitProperties.side_effect = self.poner
        self.enterContext(mock.patch.object(dbus, "Interface", return_value=self.gestor))
        self.enterContext(mock.patch.object(pesos, "_objetivos", side_effect=lambda p: {BLENDER: p["3d"]} if "3d" in p else {}))
        self.control = pesos.Pesos()
        self.cambios = []

    def leer(self, interfaz, clave, timeout):
        self.assertEqual(interfaz, pesos.SISTEMA + (".Scope" if clave in ("ControlGroup", "CPUWeight") else ".Unit"))
        return self.datos[clave]

    def poner(self, unidad, temporal, opciones, timeout):
        self.assertEqual(unidad, BLENDER)
        self.assertIs(temporal, True)
        self.assertEqual(opciones.signature, "(sv)")
        [(clave, valor)] = opciones
        self.assertEqual(clave, "CPUWeight")
        self.assertIsInstance(valor, dbus.UInt64)
        self.assertIn(unidad, comun.leer_json(self.ruta))
        self.cambios.append(int(valor))
        self.datos["CPUWeight"] = valor
        self.peso.write_text(str(valor if valor != pesos.SIN_PESO else 100))

    def test_peso_temporal_se_ajusta_solo_al_cambiar_y_se_devuelve(self):
        for peso in (125, 125, 65):
            self.assertEqual(self.control.aplicar({"3d": peso}), 1)
        self.assertEqual(self.control.aplicar({"ia": 40}), 0)
        self.control.cerrar()
        self.assertEqual(self.cambios, [125, 65, pesos.SIN_PESO])
        self.assertFalse(comun.leer_json(self.ruta))

    def test_respeta_el_peso_anterior_y_no_reclama_un_ajuste_identico(self):
        self.datos["CPUWeight"] = 115
        self.peso.write_text("115")
        self.assertEqual(self.control.aplicar({"3d": 115}), 0)
        self.control.aplicar({"3d": 150})
        pesos.restaurar()
        self.assertEqual(self.cambios, [150, 115])

    def test_no_toca_lo_que_cambio_la_persona(self):
        self.control.aplicar({"3d": 160})
        self.datos["CPUWeight"] = 121
        self.assertEqual(self.control.aplicar({"3d": 190}), 0)
        self.assertEqual(self.control.aplicar({"3d": 160}), 0)
        self.control.cerrar()
        pesos.restaurar()
        self.assertEqual(self.cambios, [160])

    def test_respeta_un_cambio_directo_en_el_grupo(self):
        self.control.aplicar({"3d": 130})
        self.peso.write_text("145")
        self.control.cerrar()
        self.assertEqual(self.cambios, [130])

    def test_mismo_nombre_otra_invocacion(self):
        self.control.aplicar({"3d": 110})
        self.datos["InvocationID"] = bytes(range(2, 18))
        pesos.restaurar()
        self.assertEqual(self.cambios, [110])
        self.assertFalse(comun.leer_json(self.ruta))

    def test_sin_bus_sin_permiso_o_sin_registro_no_hay_ajuste(self):
        self.bus.side_effect = dbus.DBusException()
        self.assertEqual(self.control.aplicar({"3d": 90}), 0)
        self.bus.side_effect = None
        with mock.patch.object(comun, "escribir_json", side_effect=OSError):
            self.assertEqual(self.control.aplicar({"3d": 90}), 0)
        self.assertFalse(self.gestor.SetUnitProperties.called)
        self.gestor.SetUnitProperties.side_effect = dbus.DBusException()
        self.assertEqual(self.control.aplicar({"3d": 90}), 0)
        self.gestor.SetUnitProperties.side_effect = self.poner
        self.assertEqual(self.control.aplicar({"3d": 90}), 1)

    def test_sin_controlador_de_cpu_no_cuenta(self):
        def sin_cpu(*args, **kwargs):
            self.poner(*args, **kwargs)
            self.peso.unlink()

        self.gestor.SetUnitProperties.side_effect = sin_cpu
        self.assertEqual(self.control.aplicar({"3d": 200}), 0)
        self.control.cerrar()
        self.assertEqual(self.cambios, [200, pesos.SIN_PESO])

    def test_salida_inesperada_antes_y_despues_del_segundo_ajuste(self):
        def cae(*args, **kwargs):
            if ya_puesto:
                self.poner(*args, **kwargs)
            raise SystemExit()

        for ya_puesto in (False, True):
            self.control.aplicar({"3d": 110})
            self.gestor.SetUnitProperties.side_effect = cae
            with self.assertRaises(SystemExit):
                self.control.aplicar({"3d": 140})
            self.gestor.SetUnitProperties.side_effect = self.poner
            pesos.restaurar()
            self.assertEqual(self.datos["CPUWeight"], pesos.SIN_PESO)
            self.assertFalse(comun.leer_json(self.ruta))

    def test_rechaza_unidades_ajenas_y_registro_danado(self):
        self.datos["ControlGroup"] = "/system.slice/" + BLENDER
        self.assertEqual(self.control.aplicar({"3d": 110}), 0)
        comun.escribir_json(self.ruta, {"app.slice": {"id": "0" * 32, "original": 100, "puesto": 90}, BLENDER: {"original": True}})
        self.gestor.GetUnit.reset_mock()
        pesos.restaurar()
        self.gestor.GetUnit.assert_not_called()
        self.assertFalse(self.cambios)


if __name__ == "__main__":
    unittest.main()
