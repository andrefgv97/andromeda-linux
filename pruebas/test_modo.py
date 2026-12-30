"""Los modos: la perilla está siempre en una sola posición, cada modo pide lo suyo y al salir vuelve todo, aunque el
servicio se muera de golpe o se apague el equipo. Y las cuentas del modo IA: qué cabe, qué hay cargado y cómo sale.

Los servicios corren de verdad, en un bus propio, contra un Plasma de mentira y un systemd de juguete que cumple lo que
las unidades prometen: un modo a la vez, su carpeta en la sesión y «soltar» siempre al final.
"""

import http.server
import json
import os
import re
import signal
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from apoyo import RAIZ, CasaDePrueba, cargar
from escritorio import Escritorio, dbus, espera

import test_estudio
from andromeda import ambiente, comun, estudio, fusible, ia, modo, ocupado, pantallas

programa = cargar("usr/bin/andromeda-modo")

# ── El systemd de juguete ────────────────────────────────────────────────────
SYSTEMCTL = f"#!{sys.executable} -B\nRAIZ = {str(RAIZ)!r}\n" + '''
import os, shutil, signal, subprocess, sys, time
from pathlib import Path
F, S = Path(os.environ["FINGIDO"]), Path(os.environ["XDG_RUNTIME_DIR"])
MIOS = {"andromeda-modo.service": ("andromeda-modo", "org.andromedalinux.Modo"), "andromeda-estudio.service": ("andromeda-estudio", "org.andromedalinux.Estudio")}
with open(F / "ordenes", "a") as f: f.write(" ".join(sys.argv[1:]) + "\\n")
orden, *unidades = [a for a in sys.argv[1:] if not a.startswith("--")]
def activas(): return set((F / "activas").read_text().split())
def corre(unidad): return (F / unidad).exists()
def programa(unidad, que):
    nombre = MIOS[unidad][0]
    return [sys.executable, "-B", f"{RAIZ}/usr/bin/{nombre}", que], {**os.environ, "RUNTIME_DIRECTORY": str(S / nombre)}
def para(unidad):
    if not corre(unidad): return
    pid = int((F / unidad).read_text())
    try:
        os.kill(pid, signal.SIGTERM)
        for _ in range(300):
            if "Z" in Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1][:3]: break
            time.sleep(0.05)
    except (OSError, IndexError): pass
    que, entorno = programa(unidad, "soltar")
    subprocess.run(que, env=entorno, stderr=subprocess.DEVNULL)
    shutil.rmtree(S / MIOS[unidad][0], ignore_errors=True)
    (F / unidad).unlink()
def arranca(unidad):
    if corre(unidad): return
    for otra in MIOS: otra != unidad and para(otra)
    que, entorno = programa(unidad, "servir")
    (S / MIOS[unidad][0]).mkdir(mode=0o700, exist_ok=True)
    p = subprocess.Popen(que, env=entorno, start_new_session=True, stdout=subprocess.DEVNULL, stderr=open(F / "errores", "a"))
    (F / unidad).write_text(str(p.pid))
    import dbus
    bus = dbus.SessionBus()
    for _ in range(300):
        if bus.name_has_owner(MIOS[unidad][1]): return
        if p.poll() is not None: break
        time.sleep(0.05)
    para(unidad)
    sys.exit("no arrancó")
for u in unidades:
    if orden == "is-active": print((F / "actualizador").read_text().strip() if u == "uupd.service" else "active" if u in activas() or corre(u) else "inactive")
    elif u in MIOS: {"start": arranca, "stop": para, "restart": lambda x: (para(x), arranca(x))}.get(orden, lambda x: None)(u)
    elif orden in ("start", "stop"): (F / "activas").write_text(" ".join(sorted(activas() | {u} if orden == "start" else activas() - {u})))
'''

# Las pantallas son un archivo, y las órdenes son las de kscreen-doctor.
DOCTOR = f"#!{sys.executable} -B\n" + '''
import json, os, sys
ruta = os.environ["FINGIDO"] + "/pantallas"
d = json.load(open(ruta))
if sys.argv[1:] == ["-j"]: print(json.dumps({"outputs": d})); sys.exit(0)
for orden in sys.argv[1:]:
    _, nombre, que, valor = orden.split(".", 3)
    s = next(x for x in d if x["name"] == nombre)
    if que == "mode":
        assert any(m["id"] == valor for m in s["modes"]), valor
        s["currentModeId"] = valor
    elif que == "vrrpolicy": s["vrrPolicy"] = {"never": 0, "always": 1, "automatic": 2}[valor]
    else: sys.exit("no conozco " + que)
json.dump(d, open(ruta, "w"))
open(os.environ["FINGIDO"] + "/doctor", "a").write(" ".join(sys.argv[1:]) + "\\n")
'''


def pantalla(nombre, *hercios, va=0, ancho=1920, alto=1080, **mas):
    return {"name": nombre, "enabled": True, "connected": True, "currentModeId": str(va + 1),
            "modes": [{"id": str(i), "name": f"{ancho}x{alto}@{round(h)}", "refreshRate": h, "size": {"width": ancho, "height": alto}} for i, h in enumerate(hercios, 1)], **mas}


TODOS = (*modo.SERVICIOS, *modo.AMBIENTE)


class Perilla(Escritorio):
    PROGRAMA = "usr/bin/andromeda-modo"
    CARPETA = "andromeda-modo"
    FINGIDOS = {**test_estudio.FINGIDOS, "systemctl": SYSTEMCTL, "kscreen-doctor": DOCTOR}
    ARCHIVOS = {"cuadro": "0", "aguanta": "64", "activas": " ".join(TODOS),
                "pantallas": json.dumps([pantalla("eDP-1", 60.0, 143.88, 120.0, va=1, vrrPolicy=0), pantalla("HDMI-A-1", 59.94, 60.0, va=0)]),
                "brillos": json.dumps({"display0": {"Label": "Built-in Screen", "Brightness": 8000, "MaxBrightness": 10000}, "display1": {"Label": "Dell", "Brightness": 2600, "MaxBrightness": 10000}})}

    def setUp(self):
        super().setUp()
        self.addCleanup(self.apagar)
        # Hay sitios en los que el núcleo no deja vigilar la falta de memoria (donde se compila la imagen, por ejemplo): ahí
        # el fusible lo dice.
        try:
            with open(fusible.PRESION, "r+b", buffering=0) as presion:
                presion.write(fusible.AVISO.encode() + b"\0")
            self.fusible = "puesto"
        except OSError:
            self.fusible = "falla"
        for que, valor in ((ocupado, {"grabando": lambda: False}), (ia, {"_de_ollama_encendido": lambda: "http://127.0.0.1:9"})):
            parche = mock.patch.multiple(que, **valor)
            parche.start()
            self.addCleanup(parche.stop)

    def apagar(self):
        for archivo in self.fingido.glob("andromeda-*.service"):
            try:
                os.kill(int(archivo.read_text()), signal.SIGKILL)
            except (OSError, ValueError):
                pass

    def lee(self, nombre):
        return (self.fingido / nombre).read_text()

    def activas(self):
        return set(self.lee("activas").split())

    def hercios(self, nombre="eDP-1"):
        s = next(x for x in json.loads(self.lee("pantallas")) if x["name"] == nombre)
        return pantallas.modo_de(s)["refreshRate"]

    def ritmo(self, nombre="eDP-1"):
        return next(x for x in json.loads(self.lee("pantallas")) if x["name"] == nombre)["vrrPolicy"]

    def brillo(self, cual="display0"):
        return json.loads(self.lee("brillos"))[cual]["Brightness"]

    def como(self, estado):
        return {x["clave"]: x["como"] for x in estado["luces"]}

    def duenos(self):
        bus = dbus.bus.BusConnection(os.environ["DBUS_SESSION_BUS_ADDRESS"])
        return sorted(str(n) for n in bus.list_names() if str(n).startswith("org.andromedalinux."))

    def test_ia_pide_lo_suyo_y_lo_devuelve_todo(self):
        e = modo.cambiar("ia")
        self.assertNotIn("error", e, self.lee("errores"))
        self.assertEqual((e["modo"], modo.actual()), ("ia", "ia"))
        self.assertEqual(self.como(e), {"energia": "puesto", "imagen": "no", "pantalla": "no", "dormir": "puesto", "avisos": "no", "fondo": "puesto",
                                        "ambiente": "puesto", "actualizar": "puesto", "servicios": "puesto", "fusible": self.fusible})
        self.assertEqual((self.diarios("pide"), self.diarios("perfil")), (["energia", "suspension"], ["performance"]), "ni los avisos ni la pantalla")
        self.assertEqual(self.duenos(), ["org.andromedalinux.Modo", "org.andromedalinux.Modo.IA"])
        self.assertEqual(self.activas(), set(), "todo lo prescindible, en pausa")
        self.assertTrue((self.marca / "activo").exists(), "las actualizaciones esperan")
        self.assertEqual((self.hercios(), self.brillo()), (143.88, 8000), "la pantalla no se toca")

        e = modo.cambiar("normal")
        self.assertEqual((e["modo"], set(self.como(e).values())), ("normal", {"no"}))
        self.assertTrue(modo.ruta_solto().exists(), "al volver a Normal se sueltan los modelos")
        espera(lambda: self.diarios("suelta") == ["energia", "suspension"])
        self.assertEqual(self.activas(), set(TODOS))
        self.assertFalse(self.marca.exists() or modo.ruta_estado().exists())
        self.assertEqual(self.duenos(), [])

    def test_uno_a_la_vez(self):
        """De IA a Estudio y de Estudio a Juegos: el que se va devuelve lo suyo antes de que el otro pida."""
        modo.cambiar("ia")
        e = modo.cambiar("estudio")
        self.assertNotIn("error", e, self.lee("errores"))
        self.assertEqual((e["modo"], self.lee("cuadro").strip()), ("estudio", "128"))
        self.assertEqual(self.activas(), set(TODOS), "lo que pausó el modo IA ya volvió")
        diario = [x.split()[0] for x in self.diario.read_text().splitlines() if x.endswith(" energia")]
        self.assertEqual(diario, ["pide", "suelta", "pide"])
        e = modo.cambiar("juegos")
        self.assertEqual((e["modo"], self.lee("cuadro").strip()), ("juegos", "0"), "el buffer volvió a como estaba")
        self.assertEqual(self.duenos(), ["org.andromedalinux.Modo", "org.andromedalinux.Modo.Juegos"])
        self.assertFalse(estudio.ruta_estado().exists())
        e = modo.cambiar("eco")                               # del mismo servicio a sí mismo
        self.assertEqual((e["modo"], self.duenos()), ("eco", ["org.andromedalinux.Modo", "org.andromedalinux.Modo.Eco"]))
        self.assertEqual(self.diarios("perfil"), ["performance", "performance", "performance", "power-saver"])

    def test_creacion_y_render_conservan_la_pantalla_los_avisos_y_las_copias(self):
        copias = "andromeda-ecos.service"
        (self.fingido / "activas").write_text(" ".join((*TODOS, copias, "uupd.service")))
        (self.fingido / "actualizador").write_text("active\n")
        antes = self.activas()
        pantallas_antes = self.lee("pantallas"), self.lee("brillos")
        for cual, apellido in (("creacion", "Creacion"), ("render", "Render")):
            with self.subTest(cual=cual):
                e = modo.cambiar(cual)
                self.assertNotIn("error", e, self.lee("errores"))
                self.assertEqual(modo.actual(), cual)
                self.assertEqual(self.duenos(), [modo.NOMBRE_BUS, f"{modo.NOMBRE_BUS}.{apellido}"])
                luces = {"energia", "fondo", "servicios"}
                if cual == "render":
                    luces.update(("dormir", "actualizar"))
                self.assertEqual(self.como(e), {k: "puesto" if k in luces else "no" for k in modo.LUCES})
                pausadas = {"kde-baloo.service", "uupd.service"} if cual == "render" else {"kde-baloo.service"}
                self.assertEqual(self.activas(), antes - pausadas)
                self.assertEqual((self.lee("pantallas"), self.lee("brillos")), pantallas_antes)
                self.assertEqual((self.marca / "activo").exists(), cual == "render")
                self.assertEqual("stop --no-block uupd.service" in self.lee("ordenes"), cual == "render")
        self.assertEqual(self.diarios("pide"), ["energia", "energia", "suspension"])
        self.assertEqual(self.diarios("perfil"), ["performance", "performance"])
        self.assertEqual(modo.cambiar("normal")["modo"], "normal")
        espera(lambda: self.diarios("suelta") == ["energia", "energia", "suspension"])
        self.assertEqual(self.activas(), antes)
        self.assertFalse((self.fingido / "doctor").exists())
        self.assertIn("start --no-block uupd.service", self.lee("ordenes"))

    def test_edicion_y_render_con_bateria(self):
        (self.fingido / "bateria").write_text("si\n")
        for cual in modo.CREACION:
            self.assertEqual(self.como(modo.cambiar(cual))["energia"], "bateria")
        self.assertEqual(self.diarios("perfil"), [])
        self.assertEqual(self.diarios("pide"), ["suspension"])

    def test_de_ia_a_equilibrio_conserva_los_modelos(self):
        from andromeda import equilibrio
        self.assertEqual(modo.cambiar("ia")["modo"], "ia")
        e = modo.cambiar("balanced")
        self.assertNotIn("error", e, self.lee("errores"))
        self.assertEqual(modo.actual(), "equilibrio")
        self.assertFalse(modo.ruta_solto().exists())
        self.assertNotIn("solto", e)
        self.assertEqual(self.duenos(), [modo.NOMBRE_BUS, f"{modo.NOMBRE_BUS}.Equilibrio"])
        encendidas = {"dormir", "actualizar", "fondo", "ambiente", "servicios"}
        self.assertEqual(self.como(e), {k: "puesto" if k in encendidas else "no" for k in modo.LUCES})
        self.assertEqual(self.activas(), set(modo.SERVICIOS) - {"kde-baloo.service"})
        self.assertTrue((self.marca / "activo").exists())
        espera(lambda: equilibrio.registro().exists())
        self.assertEqual(comun.leer_json(equilibrio.registro())["modo"], "equilibrio")
        self.assertNotIn("balanced", self.diarios("perfil"))
        self.assertEqual(modo.cambiar("normal")["modo"], "normal")
        self.assertFalse(equilibrio.registro().exists(), "el controlador cerró su informe")
        self.assertEqual(self.activas(), set(TODOS))
        self.assertFalse(self.marca.exists())

    def test_equilibrio_restauracion_si_no_alcanzo_a_cerrar(self):
        from andromeda import equilibrio, modo_servicio, pesos
        self.marca.mkdir()
        (self.marca / "modo").write_text("equilibrio")
        comun.escribir_json(equilibrio.registro(), {"decision": "carga"})
        with mock.patch.object(pesos, "restaurar") as restaurar, mock.patch.object(ia, "soltar") as soltar:
            modo_servicio.soltar()
            restaurar.assert_called_once_with()
            soltar.assert_not_called()
        self.assertFalse(equilibrio.registro().exists())

    def test_render_devuelve_solo_lo_que_pauso_si_se_cierra_de_golpe(self):
        antes = {*TODOS, "uupd.service"} - {"kde-baloo.service"}
        (self.fingido / "activas").write_text(" ".join(sorted(antes)))
        (self.fingido / "actualizador").write_text("active\n")
        self.assertEqual(self.como(modo.cambiar("render"))["servicios"], "nada")
        os.kill(int(self.lee(modo.UNIDAD)), signal.SIGKILL)
        espera(lambda: self.diarios("suelta") == ["energia", "suspension"])
        self.soltar()
        self.assertEqual(modo.actual(), "normal")
        self.assertEqual(self.activas(), antes)
        self.assertFalse((self.marca / "activo").exists())
        self.assertIn("start --no-block uupd.service", self.lee("ordenes"))

    def test_perfiles_desde_la_terminal(self):
        for orden, modo_esperado in ((("3D", "edición"), "creacion"), (("creation", "render"), "render"),
                                     (("next",), "equilibrio"), (("siguiente",), "normal")):
            hecho = subprocess.run([sys.executable, "-B", str(RAIZ / self.PROGRAMA), *orden, "--json"], text=True, capture_output=True)
            self.assertEqual(hecho.returncode, 0, hecho.stderr)
            self.assertEqual(json.loads(hecho.stdout)["modo"], modo_esperado)

    def test_eco_baja_la_pantalla_y_la_devuelve(self):
        e = modo.cambiar("eco")
        self.assertEqual((self.como(e)["imagen"], self.diarios("pide")), ("puesto", ["energia"]))
        self.assertEqual(next(x["dice"] for x in e["luces"] if x["clave"] == "imagen"), "La pantalla, a 60 Hz y con menos brillo")
        self.assertEqual((self.hercios(), self.hercios("HDMI-A-1")), (60.0, 59.94), "la que ya iba a 60 se queda")
        self.assertEqual((self.brillo(), self.brillo("display1")), (5600, 2500), "nunca por debajo de un cuarto")
        self.assertEqual(self.activas(), set(TODOS) - {"kde-baloo.service"})
        self.assertFalse((self.marca / "activo").exists())
        modo.cambiar("normal")
        self.assertEqual((self.hercios(), self.brillo(), self.brillo("display1")), (143.88, 8000, 2600))
        self.assertFalse(pantallas.ruta().exists())

    def test_lo_que_la_persona_mueve_se_respeta(self):
        modo.cambiar("eco")
        d = json.loads(self.lee("pantallas"))
        d[0]["currentModeId"] = "3"                          # la puso ella a 120
        (self.fingido / "pantallas").write_text(json.dumps(d))
        b = json.loads(self.lee("brillos"))
        b["display0"]["Brightness"] = 9000
        (self.fingido / "brillos").write_text(json.dumps(b))
        modo.cambiar("normal")
        self.assertEqual((self.hercios(), self.brillo(), self.brillo("display1")), (120.0, 9000, 2600))
        self.assertFalse(pantallas.ruta().exists())

    def test_juegos_sigue_el_ritmo_y_calla_todo(self):
        e = modo.cambiar("juegos")
        como = self.como(e)
        self.assertEqual((como.pop("fusible"), set(como.values())), ("no", {"puesto"}), e)
        self.assertEqual(self.diarios("pide"), ["avisos", "bloqueo", "energia", "suspension"])
        self.assertEqual((self.ritmo(), self.hercios(), self.brillo()), (2, 143.88, 8000))
        self.assertEqual(self.activas(), set(TODOS) - {"kde-baloo.service", *modo.AMBIENTE})
        modo.cambiar("normal")
        self.assertEqual(self.ritmo(), 0)

    def test_una_pantalla_que_no_puede_lo_dice(self):
        (self.fingido / "pantallas").write_text(json.dumps([pantalla("HDMI-A-1", 60.0)]))
        self.assertEqual(self.como(modo.cambiar("juegos"))["imagen"], "nada")
        (self.fingido / "brillos").write_text("{}")
        e = modo.cambiar("eco")
        self.assertEqual(self.como(e)["imagen"], "nada")
        self.assertFalse(pantallas.ruta().exists())
        self.assertNotIn("doctor", os.listdir(self.fingido), "sin nada que cambiar no se toca la pantalla")

    def test_lo_que_se_fundio_se_queda_dicho(self):
        modo.cambiar("ia")
        ruta = modo.ruta_estado()
        dato = {**json.loads(ruta.read_text()), "fundido": {"cuando": 1798600000, "modelos": [{"nombre": "qwen3:30b"}]}}
        with mock.patch.object(comun, "leer_json", lambda x, *a, **k: dato if x == ruta else None):
            luz = next(x for x in modo.estado()["luces"] if x["clave"] == "fusible")
        self.assertEqual(luz["como"], "fundido")
        self.assertIn("qwen3:30b", luz["dice"])

    def test_si_se_muere_de_golpe_tambien_lo_devuelve(self):
        modo.cambiar("eco")
        os.kill(int(self.lee(modo.UNIDAD)), signal.SIGKILL)
        espera(lambda: self.diarios("suelta") == ["energia"])
        self.soltar()                                        # lo que systemd corre siempre
        self.assertEqual((self.hercios(), self.brillo(), modo.actual()), (143.88, 8000, "normal"))
        self.assertEqual(self.activas(), set(TODOS))

    def test_si_se_va_la_luz_la_pantalla_vuelve_al_iniciar_sesion(self):
        modo.cambiar("eco")
        os.kill(int(self.lee(modo.UNIDAD)), signal.SIGKILL)
        self.assertEqual(self.hercios(), 60.0, "Plasma lo guarda en el disco")
        subprocess.run([sys.executable, "-B", str(RAIZ / self.PROGRAMA), "soltar", "pantalla"], check=True)
        self.assertEqual((self.hercios(), self.brillo()), (143.88, 8000))
        self.assertFalse(pantallas.ruta().exists())
        unidad = (RAIZ / "usr/lib/systemd/user/andromeda-modo-pendiente.service").read_text()
        self.assertIn("ConditionPathExists=%S/andromeda/" + pantallas.ruta().name, unidad)
        self.assertTrue((RAIZ / "usr/lib/systemd/user/graphical-session.target.wants/andromeda-modo-pendiente.service").is_symlink())

    def test_una_pantalla_desconectada_se_espera(self):
        modo.cambiar("eco")
        todas = json.loads(self.lee("pantallas"))
        (self.fingido / "pantallas").write_text(json.dumps(todas[1:]))
        b = json.loads(self.lee("brillos"))
        (self.fingido / "brillos").write_text(json.dumps({"display1": b["display1"]}))
        modo.cambiar("normal")
        self.assertEqual(self.brillo("display1"), 2600)
        self.assertEqual([x["pantalla"] for x in comun.leer_json(pantallas.ruta())["hercios"]], ["eDP-1"])
        (self.fingido / "pantallas").write_text(json.dumps(todas))
        (self.fingido / "brillos").write_text(json.dumps({**json.loads(self.lee("brillos")), "display0": b["display0"]}))
        pantallas.devolver()
        self.assertEqual((self.hercios(), self.brillo()), (143.88, 8000))
        self.assertFalse(pantallas.ruta().exists())

    def test_con_bateria(self):
        (self.fingido / "bateria").write_text("si\n")
        e = modo.cambiar("ia")
        self.assertEqual((self.como(e)["energia"], self.diarios("perfil")), ("bateria", []), "un trabajo largo prefiere que alcance")
        conexion, _ = self.llamar("org.freedesktop.UPower", "/org/freedesktop/UPower")
        cable = dbus.Interface(conexion.get_object("org.freedesktop.UPower", "/org/freedesktop/UPower"), "andromeda.Prueba")
        cable.Conectar(True)
        espera(lambda: self.como(modo.estado())["energia"] == "puesto")
        cable.Conectar(False)
        espera(lambda: self.como(modo.estado())["energia"] == "bateria")
        self.assertEqual((self.diarios("perfil"), self.diarios("devuelve")), (["performance"], ["perfil"]))
        self.assertEqual(self.como(modo.cambiar("juegos"))["energia"], "puesto", "una partida, no")

    def test_la_actualizacion_que_detuvo_la_retoma(self):
        (self.fingido / "actualizador").write_text("active\n")
        modo.cambiar("juegos")
        self.assertIn("stop --no-block uupd.service", self.lee("ordenes"))
        self.assertNotIn("start --no-block uupd.service", self.lee("ordenes"))
        modo.cambiar("normal")
        self.assertIn("start --no-block uupd.service", self.lee("ordenes"))

    def test_grabando_o_en_escena_no_se_mueve(self):
        with mock.patch.object(ocupado, "grabando", lambda: True):
            for cual in ("ia", "creacion", "render", "equilibrio"):
                e = modo.cambiar(cual)
                self.assertEqual((e["error"], modo.actual()), ("grabando", "normal"))
            self.assertEqual(modo.cambiar("ia", aunque_grabe=True)["modo"], "ia", "si la persona insiste, sí")
        comun.escribir_json(modo.escenario.ruta_estado(), {})
        for cual in ("normal", "creacion", "render", "equilibrio"):
            e = modo.cambiar(cual, aunque_grabe=True)
            self.assertEqual((e["error"], modo.actual()), ("escenario", "ia"))

    def test_el_boton_da_la_vuelta(self):
        self.assertEqual([modo.siguiente(m) for m in modo.VUELTA], ["eco", "ia", "juegos", "estudio", "creacion", "equilibrio", "normal"])
        self.assertEqual(modo.siguiente("render"), "equilibrio")
        # Dos toques seguidos: solo se pone el último, sin pasar por el de en medio.
        toque = [sys.executable, "-B", str(RAIZ / self.PROGRAMA), "siguiente", "--aviso"]
        with mock.patch.dict(os.environ, {"PATH": f"{self.fingido}:{os.environ['PATH']}"}):
            (self.fingido / "busctl").write_text("#!/bin/sh\necho \"$*\" >> \"$FINGIDO/letreros\"\n")
            (self.fingido / "busctl").chmod(0o755)
            uno = subprocess.Popen(toque)
            espera(lambda: (self.fingido / "letreros").exists())
            dos = subprocess.Popen(toque)
            self.assertEqual((uno.wait(30), dos.wait(30)), (0, 0))
        self.assertEqual(modo.actual(), "ia")
        self.assertEqual([x.split("showText ss ")[1] for x in self.lee("letreros").splitlines()], ["andromeda-modos Modo Eco", "andromeda-modos Modo IA"])
        self.assertEqual(self.diarios("perfil"), ["performance"], "Eco nunca se encendió")

    def test_una_cara_del_cubo_la_devuelve_a_su_lugar(self):
        """El Estudio del Cubo enciende el Modo Estudio; al salir de esa cara, la perilla vuelve a donde estaba."""
        from andromeda import cubo_servicio
        modo.cambiar("eco")
        self.assertTrue(cubo_servicio.encender_estudio())
        self.assertEqual(modo.actual(), "estudio")
        cubo_servicio.apagar_estudio()
        self.assertEqual((modo.actual(), self.hercios()), ("eco", 60.0))
        cubo_servicio.apagar_estudio()                       # ya no es suyo: no hace nada
        self.assertEqual(modo.actual(), "eco")
        modo.cambiar("normal")
        cubo_servicio.encender_estudio()
        cubo_servicio.apagar_estudio()
        self.assertEqual(modo.actual(), "normal")
        self.assertEqual((self.hercios(), self.brillo()), (143.88, 8000))

    def test_nadie_giro_la_perilla(self):
        self.marca.mkdir()
        self.assertEqual(self.servir().wait(15), 2)
        self.assertEqual(modo.actual(), "normal")

    def test_el_ambiente_no_se_despierta(self):
        ambiente.guardar({**ambiente.ajustes(), "musica": {**ambiente.ajustes()["musica"], "encendido": True}})
        modo.cambiar("ia")
        dicho = json.loads(subprocess.run([sys.executable, "-B", str(RAIZ / "usr/bin/andromeda-ambiente"), "musica", "40", "--json"], capture_output=True, text=True, check=True).stdout)
        self.assertEqual((dicho["callado"]["por"], dicho["musica"]["volumen"]), ("ia", 40))
        self.assertNotIn("org.andromedalinux.Ambiente", self.duenos())


class Unidades(unittest.TestCase):
    """Lo que promete el código, dicho también a systemd."""

    def lee(self, ruta):
        return (RAIZ / "usr/lib/systemd" / ruta).read_text()

    def test_uno_a_la_vez(self):
        mia, estudio_, escena = (self.lee(f"user/andromeda-{x}.service") for x in ("modo", "estudio", "escenario"))
        self.assertIn("Conflicts=andromeda-estudio.service", mia)
        # Con que uno de los dos diga ir después del otro, systemd apaga al que está antes de encender al que llega.
        for otra in (estudio_, escena):
            self.assertIn("Conflicts=andromeda-modo.service", otra)
            self.assertRegex(otra, r"(?m)^After=.*andromeda-modo\.service")
        self.assertIn(f"BusName={modo.NOMBRE_BUS}\n", mia)
        self.assertIn(f"RuntimeDirectory={modo.CARPETA}\n", mia)
        self.assertRegex(mia, r"(?m)^After=.*plasma-kwin_wayland\.service", "al salir de la sesión, antes que la pantalla")

    def test_nadie_va_despues_de_si_mismo(self):
        # Dos unidades que dicen ir cada una después de la otra: systemd se niega a apagarlas juntas («Transaction
        # order is cyclic»), y así la perilla no podía volver a Normal. Solo las nuestras: entre las de un sistema
        # completo hay vueltas que nunca se encuentran (las del arranque temprano y las de después).
        for de_quien in ("user", "system"):
            sigue = {}
            for unidad in (RAIZ / "usr/lib/systemd" / de_quien).glob("andromeda-*.*"):
                if unidad.is_file():
                    for clave, cuales in re.findall(r"(?m)^(After|Before)=(.*)$", unidad.read_text()):
                        for otra in filter(lambda u: u.startswith("andromeda-"), cuales.split()):
                            quien, despues_de = (unidad.name, otra) if clave == "After" else (otra, unidad.name)
                            sigue.setdefault(quien, set()).add(despues_de)
            if de_quien == "user":
                self.assertIn("andromeda-modo.service", sigue["andromeda-estudio.service"])
            for empieza in sigue:
                pendientes, vistas = list(sigue[empieza]), set()
                while pendientes:
                    una = pendientes.pop()
                    self.assertNotEqual(una, empieza, f"{empieza} va después de sí misma, pasando por {sorted(vistas)}")
                    if una not in vistas:
                        vistas.add(una)
                        pendientes += sigue.get(una, ())

    def test_las_actualizaciones_esperan(self):
        for unidad in ("uupd", "rpm-ostreed-automatic", "bootc-fetch-apply-updates"):
            self.assertIn(f"ConditionPathExistsGlob=!/run/user/*/{modo.CARPETA}/activo", self.lee(f"system/{unidad}.service.d/20-andromeda-estudio.conf"))

    def test_cada_luz_se_explica_en_los_dos_idiomas(self):
        for es in (True, False):
            with mock.patch.object(comun, "ES", es):
                for m in modo.MODOS:
                    for como in ({}, {"hercios": 1}, {"brillo": 2}, {"hercios": 1, "brillo": 1, "ritmo": 1}, {"falla": True}):
                        for luz in modo.luces(m, {}, ("energia",), True, modo.PAUSA.get(m, ()), como):
                            self.assertRegex(luz["dice"], r"^\S.{8,90}\S$")
                            self.assertNotIn("  ", luz["dice"])

    def test_como_lo_escriba_la_persona(self):
        for texto, m in (("IA", "ia"), ("AI", "ia"), (" Games ", "juegos"), ("studio", "estudio"), ("off", "normal"), ("eco", "eco"),
                         ("3D", "creacion"), ("creación", "creacion"), ("edición", "creacion"), ("editing", "creacion"),
                         ("creation", "creacion"), ("rendering", "render"), ("BALANCE", "equilibrio"), ("balanced", "equilibrio")):
            self.assertEqual(modo.buscar(texto), m)
        self.assertIsNone(modo.buscar("nieve"))

    @unittest.skipUnless(dbus, "hace falta D-Bus en Python")
    def test_vigila_memoria_y_sigue_tras_una_lectura_fallida(self):
        from andromeda import creacion, modo_servicio
        fin = mock.Mock()
        fin.wait.side_effect = (False, False, True)
        with mock.patch.object(creacion, "vigilar_memoria", side_effect=(OSError(), None)) as vigilar:
            modo_servicio.vigilar_memoria(fin)
        self.assertEqual(fin.wait.call_args_list, [mock.call(7)] * 3)
        self.assertEqual(vigilar.call_args_list, [mock.call(), mock.call()])

    def test_los_testigos_del_tablero_son_los_mismos(self):
        ui = (RAIZ / "usr/share/plasma/plasmoids/org.andromeda.modos/contents/ui/Testigos.qml").read_text()
        self.assertEqual(re.findall(r'"(\w+)"', re.search(r"claves: \[([^\]]*)\]", ui)[1]), list(modo.LUCES))
        como = set(re.findall(r"(\w+): \d", re.search(r"renglon: \(\{([^}]*)\}", ui)[1]))
        self.assertEqual(como, {"no", "puesto", "espera", "falla", "fundido", "bateria", "nada"})
        self.assertEqual(como, set(programa.SENALES))


# ── Las cuentas del modo IA ──────────────────────────────────────────────────
GB = 1 << 30


def gguf(ruta, **claves):
    """Un archivo GGUF con esas claves y nada más."""
    def cadena(x):
        return struct.pack("<Q", len(x.encode())) + x.encode()
    cuerpo = b""
    for clave, valor in claves.items():
        cuerpo += cadena(clave.replace("__", "."))
        if isinstance(valor, str):
            cuerpo += struct.pack("<I", 8) + cadena(valor)
        elif isinstance(valor, list):
            cuerpo += struct.pack("<IIQ", 9, 4, len(valor)) + struct.pack(f"<{len(valor)}I", *valor)
        else:
            cuerpo += struct.pack("<II", 4, valor)
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    Path(ruta).write_bytes(struct.pack("<4sIQQ", b"GGUF", 3, 0, len(claves)) + cuerpo)


LLAMA = {"general__architecture": "llama", "llama__block_count": 32, "llama__context_length": 131072, "llama__embedding_length": 4096,
         "llama__attention__head_count": 32, "llama__attention__head_count_kv": 8, "tokenizer__ggml__model": "gpt2"}


class Cuentas(unittest.TestCase):
    def test_la_memoria_que_se_puede_pedir(self):
        m = ia.memoria("MemTotal:       32000000 kB\nMemFree:         1000000 kB\nMemAvailable:   27000000 kB\n")
        self.assertEqual((m["total"], m["libre"], m["usada"]), (32000000 << 10, 27000000 << 10, 5000000 << 10))
        self.assertEqual(ia.memoria("")["total"], 0)

    def test_siempre_se_aparta_algo_para_el_escritorio(self):
        self.assertEqual([round(ia.reserva(x * GB) / GB, 2) for x in (4, 8, 16, 32, 64, 128)], [1, 1, 1.12, 2.24, 4, 4])

    def test_lo_que_cabe_cabe_de_verdad(self):
        """El modelo más grande que se ofrece entra con su contexto, y uno un poco mayor ya no."""
        for espacio in (2 * GB, 6 * GB, 25 * GB, 58 * GB):
            for tokens in ia.CONTEXTOS:
                peso = ia.cabe(espacio, tokens)
                if peso:
                    self.assertLessEqual(ia.pide({"peso": peso}, tokens), espacio + 2)
                    self.assertGreater(ia.pide({"peso": peso * 1.01 + 1e6}, tokens), espacio)
        self.assertEqual(ia.cabe(GB // 2), 0)
        self.assertGreater(ia.cabe(25 * GB, 4096), ia.cabe(25 * GB, 65536), "más contexto, menos modelo")

    def test_que_tan_justo(self):
        m = {"peso": int(20e9)}
        self.assertEqual([ia.como_cabe(m, x * GB, 32768) for x in (40, 22, 12)], ["si", "justo", "no"])

    def test_un_modelo_se_presenta_solo(self):
        with tempfile.TemporaryDirectory() as t:
            gguf(f"{t}/a.gguf", **LLAMA)
            self.assertEqual(ia.encabezado(f"{t}/a.gguf"), {"tokens": 131072, "por_token": 131072})     # el de un Llama 3.1 8B
            gguf(f"{t}/b.gguf", **{**LLAMA, "llama__attention__head_count_kv": [8] * 16 + [4] * 16})
            self.assertEqual(ia.encabezado(f"{t}/b.gguf")["por_token"], 98304)
            for basura in (b"", b"GGUF", b"GGUF" + b"\xff" * 400, b"no soy un modelo" * 40):
                Path(t, "c.gguf").write_bytes(basura)
                self.assertEqual(ia.encabezado(f"{t}/c.gguf"), {})
        self.assertEqual(ia.encabezado("/no/existe.gguf"), {})

    def test_los_que_ya_tienes(self):
        with CasaDePrueba() as casa, mock.patch.dict(os.environ, {"OLLAMA_MODELS": ""}):
            gguf(casa / ".cache/llama.cpp/chico.gguf", **LLAMA)
            gguf(casa / "Modelos/grande-00001-of-00002.gguf", **LLAMA)
            gguf(casa / "Modelos/grande-00002-of-00002.gguf")
            gguf(casa / "Modelos/mmproj-grande.gguf")
            for ruta, peso in ((".cache/llama.cpp/chico.gguf", 5), ("Modelos/grande-00001-of-00002.gguf", 30), ("Modelos/grande-00002-of-00002.gguf", 12)):
                os.truncate(casa / ruta, peso << 20)
            base = casa / ".ollama/models"
            (base / "blobs").mkdir(parents=True)
            gguf(base / "blobs/sha256-abc", **LLAMA)
            lista = base / "manifests/registry.ollama.ai/library/qwen3/8b"
            lista.parent.mkdir(parents=True)
            lista.write_text(json.dumps({"layers": [{"mediaType": "application/vnd.ollama.image.model", "digest": "sha256:abc", "size": 20 << 20}, {"mediaType": "x", "size": 9}]}))
            (lista.parent / "roto").write_text("{")
            tiene = ia.modelos(casa)
        self.assertEqual([(m["nombre"], m["motor"], m["peso"] >> 20) for m in tiene], [("chico", "llama.cpp", 5), ("qwen3:8b", "Ollama", 20), ("grande", "llama.cpp", 42)])
        self.assertTrue(all(m["tokens"] == 131072 for m in tiene))

    def test_la_grafica(self):
        with tempfile.TemporaryDirectory() as t:
            def tarjeta(n, vram, gtt, *voltajes):
                d = Path(t, f"card{n}/device")
                (d / "hwmon/hwmon3").mkdir(parents=True)
                for nombre, valor in (("vram_total", vram), ("vram_used", GB // 4), ("gtt_total", gtt), ("gtt_used", GB // 4)):
                    (d / f"mem_info_{nombre}").write_text(str(valor))
                for i, v in enumerate(voltajes):
                    (d / f"hwmon/hwmon3/in{i}_label").write_text(v + "\n")
            self.assertIsNone(ia.grafica(t))
            tarjeta(1, 4 * GB, 14 * GB, "vddgfx", "vddnb")   # una 780M con lo que aparta su BIOS de fábrica
            self.assertEqual(ia.grafica(t), {"tope": 18 * GB, "libre": 17.5 * GB, "comparte": True})
            tarjeta(0, 24 * GB, 16 * GB, "vddgfx")           # y una tarjeta: su memoria prestada no cuenta
            self.assertEqual(ia.grafica(t), {"tope": 24 * GB, "libre": 23.75 * GB, "comparte": False})

    def test_de_quien_es_cada_unidad(self):
        for unidad, ident in (("app-org.kde.konsole-1234.scope", "org.kde.konsole"), ("app-steam@autostart.service", "steam"), (r"app-google\x2dchrome@a1b2.service", "google-chrome"),
                              ("app-flatpak-org.mozilla.firefox-12.scope", "org.mozilla.firefox")):
            self.assertEqual(ia.id_de_unidad(unidad), ident)

    def test_solo_habla_con_este_equipo(self):
        with mock.patch("urllib.request.build_opener", side_effect=AssertionError("salió a internet")):
            self.assertIsNone(ia._pedir("http://192.168.1.20:11434/api/ps"))
            self.assertIsNone(ia._pedir("http://ollama.com/api/ps"))

    def test_el_contexto_se_recuerda(self):
        with CasaDePrueba():
            self.assertEqual(ia.contexto(), 8192)
            ia.guardar_contexto(32768)
            self.assertEqual(ia.contexto(), 32768)
            comun.escribir_json(ia.ruta_config(), {"contexto": 7})
            self.assertEqual(ia.contexto(), 8192)


class Motor(http.server.BaseHTTPRequestHandler):
    """Un Ollama y un llama-server que reparte, en el mismo puerto: contestan como sus manuales."""

    def log_message(self, *_):
        pass

    def manda(self, dato, codigo=200):
        cuerpo = json.dumps(dato).encode()
        self.send_response(codigo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        s = self.server
        if self.path == "/api/ps":
            self.manda({"models": [{"name": n, "size": int(9e9), "size_vram": int(9e9)} for n in s.ollama]})
        elif self.path == "/models" and s.reparte is not None:
            self.manda({"data": [{"id": n, "status": {"value": v}} for n, v in s.reparte.items()]})
        else:
            self.manda({"data": [{"id": "/m/solo-7b.gguf"}]} if self.path == "/models" else {}, 200 if self.path == "/models" else 404)

    def do_POST(self):
        s, pide = self.server, json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        s.pedidos.append((self.path, pide))
        if self.path == "/api/generate" and pide.get("keep_alive") == 0:
            s.ollama.remove(pide["model"])
            self.manda({"done_reason": "unload"})
        elif self.path == "/models/unload" and s.reparte is not None:
            s.reparte[pide["model"]] = "unloaded"
            self.manda({"success": True})
        else:
            self.manda({"error": "no"}, 400)


class Modelos(unittest.TestCase):
    """Sacar los modelos de la memoria: a cada motor como lo pide su manual, y sin cerrar nada."""

    def setUp(self):
        self.motor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Motor)
        self.motor.ollama, self.motor.reparte, self.motor.pedidos = ["qwen3:30b"], None, []
        threading.Thread(target=self.motor.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (self.motor.shutdown(), self.motor.server_close()))
        self.puerto = self.motor.server_address[1]
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.proc = Path(carpeta.name)
        for que, valor in (("_de_ollama_encendido", lambda: f"http://127.0.0.1:{self.puerto}"),):
            parche = mock.patch.object(ia, que, valor)
            parche.start()
            self.addCleanup(parche.stop)

    def proceso(self, pid, orden, padre=1, contenedor=""):
        d = self.proc / str(pid)
        d.mkdir()
        (d / "cmdline").write_bytes("\0".join(orden).encode() + b"\0")
        (d / "cgroup").write_text(f"0::/user.slice/{'libpod-' + contenedor + '.scope' if contenedor else 'app.slice'}\n")
        (d / "status").write_text(f"Name:\tllama-server\nPPid:\t{padre}\n")
        (d / "smaps_rollup").write_text("Rss: 9 kB\nPss: 9 kB\nPss_Anon:     1024 kB\nPss_File:  4000000 kB\nPss_Shmem:     0 kB\n")

    def test_ollama(self):
        solto, quedan = ia.soltar(ia.cargados(self.proc))
        self.assertEqual(([m["nombre"] for m in solto], quedan, self.motor.ollama), (["qwen3:30b"], [], []))
        self.assertEqual(self.motor.pedidos, [("/api/generate", {"model": "qwen3:30b", "keep_alive": 0})])

    def test_llama_cpp_que_reparte(self):
        self.motor.ollama = []
        self.motor.reparte = {"gemma": "loaded", "qwen": "unloaded"}
        self.proceso(500, ["/usr/bin/llama-server", "--port", str(self.puerto)])
        self.proceso(501, ["/usr/bin/llama-server", "--port", "1", "-m", "/m/gemma.gguf"], padre=500)
        puestos = ia.cargados(self.proc)
        self.assertEqual([(m["nombre"], m["suelta"]) for m in puestos], [("gemma", True)], "el hijo que lo corre no se cuenta dos veces")
        solto, quedan = ia.soltar(puestos)
        self.assertEqual((len(solto), quedan, self.motor.reparte["gemma"]), (1, [], "unloaded"))

    def test_uno_solo_no_se_cierra_sin_preguntar(self):
        self.motor.ollama = []
        self.proceso(600, ["llama-server", f"--port={self.puerto}", "--model", "/mnt/models/solo-7b.gguf"], contenedor="ab12" * 16)
        puestos = ia.cargados(self.proc)
        self.assertEqual([(m["nombre"], m["motor"], m["suelta"], m["bytes"], m["pid"]) for m in puestos], [("solo-7b", "RamaLama", False, 1 << 20, 600)],
                         "el archivo que solo lee del disco no cuenta")
        with mock.patch("os.kill", side_effect=AssertionError("lo cerró")):
            self.assertEqual(ia.soltar(puestos), ([], puestos))
        self.assertEqual(self.motor.pedidos, [])

    def test_sin_motores(self):
        self.motor.ollama = []
        self.assertEqual(ia.cargados(self.proc), [])
        self.assertEqual(ia.soltar([]), ([], []))
        self.assertFalse(ia.cerrar_servidor(os.getpid()), "solo cierra un llama-server")


class Comando(unittest.TestCase):
    def correr(self, *partes, idioma="es_MX.UTF-8"):
        return subprocess.run([sys.executable, "-B", str(RAIZ / "usr/bin/andromeda-modo"), *partes], capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL,
                              env={**os.environ, "LANG": idioma, "LC_ALL": "", "LC_MESSAGES": "", "LANGUAGE": ""})

    def test_en_los_dos_idiomas(self):
        with CasaDePrueba():
            self.assertIn("Modo Normal", self.correr().stdout)
            self.assertIn("Normal mode", self.correr(idioma="en_US.UTF-8").stdout)
            self.assertIn("andromeda modo siguiente", self.correr("ayuda").stdout)
            self.assertIn("andromeda modo equilibrio", self.correr("ayuda").stdout)
            self.assertIn("andromeda mode render", self.correr("--help", idioma="en_US.UTF-8").stdout)
            self.assertEqual(self.correr("3d", "nieve").returncode, 2)
            self.assertEqual(self.correr("nieve").returncode, 2)
            self.assertIn("andromeda ia on", self.correr("memoria").stdout)
            self.assertIn("tokens of context", self.correr("memoria", idioma="en_US.UTF-8").stdout)
            self.assertIn("ya estaba apagado", self.correr("memoria", "off").stdout)

    def test_en_json(self):
        with CasaDePrueba():
            e = json.loads(self.correr("estado", "--json").stdout)
            self.assertEqual((e["modo"], len(e["luces"])), ("normal", len(modo.LUCES)))
            c = json.loads(self.correr("memoria", "contexto", "16000", "--json").stdout)
            self.assertEqual((c["contexto"], json.loads(self.correr("memoria", "--json").stdout)["contexto"]), (16384, 16384))
            self.assertEqual(self.correr("memoria", "contexto", "nueve").returncode, 2)


if __name__ == "__main__":
    unittest.main()
