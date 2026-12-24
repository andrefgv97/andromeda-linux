"""Los cubos que agregas y los escritorios que pones en ellos: qué se guarda, qué no se acepta, y que pasar de
uno a otro te devuelva siempre a donde estabas, con tu tema y tus ventanas."""

import contextlib
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

from apoyo import RAIZ, CasaDePrueba
from escritorio import Escritorio, dbus, espera

from andromeda import comun, cubo, cubos, fondos, propias, temas

if dbus:
    from andromeda import mudanza, ventanas
    from andromeda.constelaciones import Menu

A = "aaaaaaaa-0000-4000-8000-%012d"

# Como lo anota Plasma: un escritorio con foto, uno con el fondo animado del tema, uno con la lluvia, y la barra.
APPLETSRC = f"""[ActionPlugins][0]
RightButton;NoModifier=org.kde.contextmenu

[Containments][1]
activityId={A % 1}
lastScreen=0
plugin=org.kde.plasma.folder
wallpaperplugin=org.kde.image

[Containments][1][Wallpaper][org.kde.image][General]
Image=file://%s

[Containments][2]
activityId={A % 2}
lastScreen=0
wallpaperplugin=org.andromeda.mesa

[Containments][2][Wallpaper][org.andromeda.mesa][General]
Material=papel

[Containments][3]
activityId=
lastScreen=0
plugin=org.kde.panel
wallpaperplugin=org.kde.image

[Containments][4]
activityId={A % 3}
lastScreen=0
wallpaperplugin=org.andromeda.lluvia

[Containments][5]
activityId={A % 1}
lastScreen=1
wallpaperplugin=org.andromeda.lluvia

[Containments][6]
activityId={A % 4}
lastScreen=0
wallpaperplugin=org.andromeda.vivos

[Containments][6][Wallpaper][org.andromeda.vivos][General]
Escena=oido
"""


class ConCasa(unittest.TestCase):
    def setUp(self):
        casa = CasaDePrueba()
        self.casa = casa.__enter__()
        self.addCleanup(casa.__exit__)


class Escritorios(ConCasa):
    def test_uno_nuevo_trae_todo(self):
        cara = propias.crear(nombre="Órbita lenta", tema="lino", luz="#22d3ee", marco="cuero")
        self.assertEqual(cara, "mia-1")
        suya = propias.leer(cara)
        self.assertEqual((suya["nombre"], suya["tema"], suya["luz"], suya["marco"], suya["fondo"], suya["recuerda"], suya["internet"]), ("Órbita lenta", "lino", "#22d3ee", "cuero", "", True, "normal"))
        self.assertTrue(cubo.existe(cara))
        self.assertEqual(cubo.nombre(cara), "Órbita lenta")

    def test_su_numero_no_se_vuelve_a_usar(self):
        """Así ninguna hereda las ventanas de otra."""
        propias.crear()
        segunda = propias.crear()
        propias.borrar("mia-1")
        self.assertEqual((segunda, propias.crear()), ("mia-2", "mia-3"))
        self.assertFalse(propias.ruta_ventanas("mia-1").exists())

    def test_lo_que_no_vale_no_entra(self):
        cara = propias.crear(nombre="Uno")
        antes = propias.leer(cara)
        for cambios in ({"luz": "azul"}, {"marco": "oro"}, {"tema": "../../x"}, {"fondo": "/etc/passwd"}, {"fondo": "foto.jpg"}, {"nombre": "  "}, {"avisos": "si"}, {"internet": "aveces"},
                        {"recuerda": 1}, {"actividad": "; rm"}, {"otra": 1}, {"nombre": "\n\t"}):
            propias.cambiar(cara, cambios)
            self.assertEqual(propias.leer(cara), antes, cambios)
        self.assertEqual(propias.cambiar(cara, {"nombre": "  Un   nombre muy muy largo "})["nombre"], "Un nombre muy muy")
        self.assertIsNone(propias.cambiar("mia-9", {"luz": "#000000"}))
        for raro in ("mia-0", "mia-", "mia-1/../x", "papel", "", None):
            self.assertFalse(propias.es(raro), raro)

    def test_un_archivo_raro_no_lo_descompone(self):
        for raro in ([], "x", {"mia-1": 3, "papel": {}, "mia-01": {}}):
            comun.escribir_json(propias.ruta(), raro)
            self.assertEqual(propias.todas(), {}, raro)
        comun.escribir_json(propias.ruta(), {"mia-4": {"nombre": 7, "luz": "rojo", "tema": "nada", "marco": "nogal"}})
        suya = propias.leer("mia-4")
        self.assertEqual((suya["marco"], suya["luz"], suya["tema"]), ("nogal", propias.DE_FABRICA["luz"], temas.DE_FABRICA))
        self.assertTrue(suya["nombre"])

    def test_los_fondos(self):
        self.assertEqual(propias.fondo("", "lino"), propias.fondo("tema:lino"))
        self.assertIsNone(propias.fondo("tema:nada"))
        self.assertEqual(propias.fondo("tema:lino"), {"plugin": "org.andromeda.vivos", "ajustes": {"Escena": "lino"}})
        self.assertEqual(propias.fondo("oido"), {"plugin": "org.andromeda.vivos", "ajustes": {"Escena": "oido"}})
        # «El de su tema» es el que le hayas elegido a ese tema.
        fondos.elegir("consola", "oido")
        self.assertEqual(propias.fondo("", "consola"), propias.fondo("oido"))
        foto = self.casa / "Mi foto.png"
        self.assertIsNone(propias.fondo(str(foto)), "todavía no existe")
        foto.write_bytes(b"x")
        self.assertEqual(propias.fondo(str(foto)), {"plugin": "org.kde.image", "ajustes": {"Image": foto.as_uri()}})
        _, los_fondos = propias.para_escoger()
        self.assertTrue(all(f["id"] == "" or propias.fondo(f["id"]) for f in los_fondos))
        ids = [f["id"] for f in los_fondos]
        self.assertEqual(sorted(ids), sorted({"", *(x["id"] for x in fondos.lista()), *propias.OTROS_FONDOS}))
        for otro in propias.OTROS_FONDOS.values():
            self.assertTrue((RAIZ / "usr/share/wallpapers" / otro["fijo"] / "contents/screenshot.png").is_file(), otro["fijo"])

    def test_lo_que_se_guardo_antes_de_la_galeria(self):
        comun.escribir_json(propias.ruta(), {"mia-1": {"fondo": "tema:papel", "puesto": "tema:papel"}, "mia-2": {"tema": "lino", "fondo": "", "puesto": "tema:lino"}})
        una, otra = propias.leer("mia-1"), propias.leer("mia-2")
        self.assertEqual((una["fondo"], una["puesto"]), ("papel", "papel"), "es el mismo: no se le vuelve a poner")
        self.assertEqual((otra["fondo"], otra["puesto"]), ("", "tema:lino"))

    def test_que_fondo_tiene_puesto_cada_uno(self):
        foto = self.casa / "playa.jpg"
        foto.write_bytes(b"x")
        temas.config().mkdir(parents=True, exist_ok=True)
        (temas.config() / "plasma-org.kde.plasma.desktop-appletsrc").write_text(APPLETSRC % foto, encoding="utf-8")
        with mock.patch.object(fondos, "foto", lambda ident, chica=True: f"foto de {ident}"):
            puestos = propias.fondos_puestos()
        self.assertEqual(puestos, {A % 1: f"file://{foto}", A % 2: "foto de papel", A % 3: "foto de lluvia", A % 4: "foto de oido"}, "del primero, el de la primera pantalla")


class Repisa(ConCasa):
    def test_hasta_seis(self):
        self.assertEqual([cubos.agregar(n) for n in ("Canciones", "", "Clientes", "", "Un nombre larguísimo de verdad", "sobra")], ["2", "3", "4", "5", "6", ""])
        dice = cubos.mirar()
        self.assertEqual([c["nombre"] for c in dice["cubos"]], ["Andromeda", "Canciones", "Cubo 3", "Clientes", "Cubo 5", "Un nombre larguísi"])
        self.assertEqual(sum(len(c["caras"]) for c in dice["cubos"]), 36)
        self.assertTrue(all(c["vacia"] for x in dice["cubos"][1:] for c in x["caras"]))
        cubos.quitar("3")
        cubos.quitar("1")
        self.assertEqual([c["id"] for c in cubos.leer()["cubos"]], ["1", "2", "4", "5", "6"], "el primero no se quita")
        self.assertEqual(cubos.agregar(), "3")

    def test_estrenar_un_lienzo(self):
        cubos.agregar()
        cara = cubos.estrenar("2", 4, nombre="Órbita lenta", tema="papel")
        dice = cubos.mirar(cara)
        self.assertEqual((dice["cara"], dice["cubo"], dice["cubos"][1]["caras"][4]["nombre"]), (cara, 1, "Órbita lenta"))
        suya = dice["cubos"][1]["caras"][4]
        self.assertEqual((suya["propia"], suya["tema"], suya["marco"], suya["luz"]), (True, "papel", cubos.VACIAS[4][1], cubos.VACIAS[4][0]))
        self.assertEqual(cubos.MARCOS[suya["moldura"]], suya["marco"])
        for cual, lugar in (("2", 4), ("1", 0), ("9", 0), ("2", 6), ("2", -1)):
            self.assertEqual(cubos.estrenar(cual, lugar), "", (cual, lugar))
        self.assertEqual(len(propias.todas()), 1)
        # Sin decirle nada, nace con el tema que tengas puesto.
        with mock.patch.object(temas, "puesto", lambda: "lino"):
            self.assertEqual(propias.leer(cubos.estrenar("2", 0))["tema"], "lino")

    def test_vaciar_y_quitar_dicen_que_actividades_sobran(self):
        cubos.agregar()
        una, dos, tres = (cubos.estrenar("2", n) for n in range(3))
        propias.cambiar(una, {"actividad": A % 1})
        propias.cambiar(dos, {"actividad": A % 2})
        self.assertEqual(cubos.vaciar(una), [A % 1])
        self.assertEqual(cubos.vaciar(una), [])
        self.assertEqual(cubos.vaciar("papel"), [], "las hechas a mano no se tiran")
        self.assertEqual(cubos.leer()["cubos"][1]["caras"], ["", dos, tres, "", "", ""])
        self.assertEqual(cubos.quitar("2"), [A % 2])
        self.assertEqual(propias.todas(), {})
        self.assertEqual(list(propias.ruta_ventanas("x").parent.glob("*.json")), [])

    def test_se_cambia_de_lugar_con_una_vacia(self):
        cubos.agregar()
        cara = cubos.estrenar("2", 0)
        cubos.cambiar_lugar("2", 0, 5)
        self.assertEqual(cubos.leer()["cubos"][1]["caras"], ["", "", "", "", "", cara])
        cubos.vestir(cara, {"nombre": "Otra", "tema": "metal", "marco": "nada"})
        self.assertEqual((propias.leer(cara)["nombre"], propias.leer(cara)["tema"], propias.leer(cara)["marco"]), ("Otra", "metal", cubos.VACIAS[0][1]))
        cubos.bautizar("2", "  Letras\n")
        self.assertEqual(cubos.mirar()["cubos"][1]["nombre"], "Letras")

    def test_un_archivo_raro_no_repite_ni_inventa(self):
        una = propias.crear()
        comun.escribir_json(cubos.ruta_config(), {"cubos": [{"caras": list(cubo.CARAS)}, {"id": "1", "caras": [una, una, "mia-77", "papel", 4]}, {"id": "2", "caras": [una]}, "x", *[{"caras": []}] * 9]})
        datos = cubos.leer()["cubos"]
        self.assertEqual(datos[1]["caras"], [una, "", "", "", "", ""])
        self.assertEqual(datos[2]["caras"], [""] * 6)
        self.assertEqual(len(datos), cubos.CUBOS)
        self.assertEqual(len({c["id"] for c in datos}), cubos.CUBOS, "cada quien con su número")

    def test_lo_que_dice_de_cada_uno(self):
        cubos.agregar()
        cara = cubos.estrenar("2", 0, fondo="lluvia")
        self.assertIn("aquí se queda", cubos.mirar()["cubos"][1]["caras"][0]["lema"])
        propias.guardar_ventanas(cara, [{"app": "a", "nombre": "Dolphin", "geo": [0, 0, 10, 10], "min": True}, {"app": "b", "nombre": "KWrite", "icono": "kwrite", "geo": [5, 6, 70, 80], "max": 3}])
        suya = cubos.mirar()["cubos"][1]["caras"][0]
        self.assertEqual(suya["lema"], "KWrite y Dolphin, donde los dejaste.")
        self.assertEqual(suya["ventanas"], [[5, 6, 70, 80, "kwrite", 1]], "las minimizadas no se dibujan")
        cubos.vestir(cara, {"recuerda": False})
        self.assertEqual(cubos.mirar()["cubos"][1]["caras"][0]["ventanas"], [])
        # Con un solo cubo no hay nada que escoger, y no se buscan los fondos.
        self.assertTrue(cubos.mirar()["temas"] and cubos.mirar()["fondos"])
        cubos.quitar("2")
        self.assertEqual((cubos.mirar()["temas"], cubos.mirar()["fondos"]), ([], []))

    def test_lo_que_cambia_al_entrar(self):
        cubos.agregar()
        cara = cubos.estrenar("2", 0)
        self.assertTrue(cubo.vale(cara, "internet", "no"))
        cubo.guardar(cara, {"internet": "no", "avisos": False, "energia": "toda"})
        self.assertEqual([e[1] for e in cubos.mirar()["cubos"][1]["caras"][0]["efectos"]], ["Los avisos te esperan", "Sin internet", "Todo el rendimiento"])
        self.assertEqual(cubo.ajustes(cara)["internet"], "no")


class Plasma:
    """Las Actividades y lo que Plasma pone en cada una, en la memoria."""

    def __init__(self):
        self.hay, self.senas, self.cierra = {A % 1: ["Por omisión", ""]}, {}, False
        self.aqui, self.tema, self.fondos, self.ventanas, self.pasos, self.tarda, self.sesion = A % 1, "lino", {}, [], [], 0, "running"

    # Lo que usa mudanza.py de org.kde.ActivityManager.
    def CurrentActivity(self, **_): return self.aqui                                     # noqa: N802
    def ListActivities(self, **_): return list(self.hay)                                 # noqa: N802
    def ActivityName(self, a, **_): return self.hay[a][0]                                # noqa: N802
    def ActivityDescription(self, a, **_): return self.senas.get(a, "")                   # noqa: N802
    def SetActivityName(self, a, nombre, **_): self.hay[a][0] = nombre                   # noqa: N802
    def SetActivityIcon(self, a, icono, **_): self.hay[a][1] = icono                     # noqa: N802
    def SetActivityDescription(self, a, texto, **_): self.senas[a] = texto               # noqa: N802
    def SetCurrentActivity(self, a, **_): self.aqui = a if a in self.hay else self.aqui  # noqa: N802

    def AddActivity(self, nombre, **_):                                                  # noqa: N802
        a = A % (len(self.hay) + 10)
        self.hay[a] = [nombre, ""]
        return a

    def RemoveActivity(self, a, **_):                                                    # noqa: N802
        del self.hay[a]
        for v in self.ventanas:
            v["actividades"] = [x for x in v["actividades"] if x != a] or list(self.hay)

    # Y de las ventanas.
    def lista(self): return [dict(v) for v in self.ventanas]
    def acomodar(self, lugares): self.pasos += [("acomoda", x["id"]) for x in lugares]
    def subir(self, cuales): self.pasos.append(("sube", *cuales))

    def traer(self, cuales, actividad):
        self.pasos.append(("trae", *cuales))
        for v in self.ventanas:
            if v["id"] in cuales:
                v["actividades"] = [actividad]


@unittest.skipUnless(dbus, "hace falta python3-dbus")
class Mudanza(ConCasa):
    def setUp(self):
        super().setUp()
        self.plasma = plasma = Plasma()

        class Actividades(mudanza.Actividades):
            def __init__(self):
                self.di = plasma

        def guion(orden, **_):
            if orden[0] == "systemctl":
                return subprocess.CompletedProcess(orden, 0, plasma.sesion + "\n", "")
            if orden[0] == "plasma-apply-lookandfeel":
                plasma.tema = orden[2]
                return subprocess.CompletedProcess(orden, 0, "", "")
            if plasma.tarda:
                plasma.tarda -= 1
                return subprocess.CompletedProcess(orden, 0, 's "0"\n', "")
            actividad, fondo = json.loads("[" + orden[-1].split("desktopsForActivity(")[1].split(";\n")[0].replace("), f = ", ", ") + "]")
            plasma.fondos[actividad] = fondo["ajustes"].get("Escena") or fondo["ajustes"].get("Image") or fondo["plugin"]
            return subprocess.CompletedProcess(orden, 0, 's "1"\n', "")

        def poner(tema, fondo=None):
            plasma.tema = tema["id"]
            return True

        def abre(orden, **_):
            cual = next(x for x in ("notas", "radio") if any(x in y for y in orden))
            plasma.ventanas.append(self.ventana(f"v{len(plasma.ventanas) + 1}", cual, plasma.aqui))

        self.cambios = contextlib.ExitStack()
        self.addCleanup(self.cambios.close)
        for donde, que, por in ((mudanza, "Actividades", Actividades), (mudanza.subprocess, "run", guion), (mudanza.subprocess, "Popen", abre), (temas, "poner", poner), (temas, "seguir", lambda *_: True),
                                (temas, "puesto", lambda: plasma.tema if any(x["id"] == plasma.tema for x in temas.lista()) else None), (temas, "paquete", lambda: f"global.{plasma.tema}"),
                                (ventanas, "Ventanas", lambda *_: plasma), (mudanza, "PASO", 0), (mudanza, "UNA_Y_OTRA", 0), (mudanza.time, "sleep", lambda s: None),
                                (mudanza.constelaciones, "Menu", self.menu), (mudanza, "ESPERA", 2), (mudanza, "se_cierra", lambda: plasma.cierra)):
            self.cambios.enter_context(mock.patch.object(donde, que, por))
        cubos.agregar()
        self.una = cubos.estrenar("2", 0, nombre="Una", tema="papel")
        self.dos = cubos.estrenar("2", 1, nombre="Dos", tema="metal", fondo="mirador")

    @staticmethod
    def ventana(ident, app, *actividades):
        return {"id": ident, "app": app, "clase": app, "titulo": app, "pid": 0, "geo": [10, 20, 300, 200], "max": 0, "entera": False, "min": False, "escritorio": 1, "salida": "uno", "arriba": 1,
                "actividades": list(actividades)}

    @staticmethod
    def menu():
        carpeta = comun.casa() / "menu"
        carpeta.mkdir(exist_ok=True)
        (carpeta / "notas.desktop").write_text("[Desktop Entry]\nType=Application\nName=Notas\nExec=notas\nIcon=notas\n")
        (carpeta / "radio.desktop").write_text("[Desktop Entry]\nType=Application\nName=Radio\nExec=radio\nSingleMainWindow=true\n")
        return Menu([carpeta])

    def ir(self, cara):
        avisos = []
        self.assertTrue(mudanza.mudar(cara, lambda: avisos.append((self.plasma.aqui, self.plasma.tema))))
        self.assertEqual(len(avisos), 1, "avisa una vez, cuando ya se puede ver")
        return avisos[0]

    def test_ir_y_volver(self):
        self.plasma.tarda = 3                    # Plasma se toma su tiempo en hacer un escritorio nuevo
        donde, tema = self.ir(self.una)
        self.assertEqual((self.plasma.hay[donde], tema), (["Una", mudanza.ICONO], "papel"))
        self.assertEqual(self.plasma.fondos, {donde: "papel"}, "solo el suyo")
        self.assertEqual(propias.leer(self.una)["actividad"], donde)
        self.assertEqual(self.ir("escritorio"), (A % 1, "lino"))
        self.assertFalse(mudanza.ruta_base().exists())
        # La segunda vez es la misma, y si ahí adentro le cambiaron el fondo, se respeta.
        self.plasma.fondos[donde] = "mi foto"
        propias.cambiar(self.una, {"nombre": "Otro nombre"})
        self.assertEqual(self.ir(self.una), (donde, "papel"))
        self.assertEqual((self.plasma.fondos[donde], self.plasma.hay[donde][0], len(self.plasma.hay)), ("mi foto", "Otro nombre", 2))

    def test_de_uno_a_otro_no_se_olvida_de_donde_venias(self):
        self.ir(self.una)
        self.ir(self.dos)
        self.assertEqual((mudanza.base()["actividad"], mudanza.base()["tema"]), (A % 1, "lino"))
        self.assertIn("AndromedaMirador", self.plasma.fondos[self.plasma.aqui])
        self.assertEqual(self.ir("escritorio"), (A % 1, "lino"))

    def test_un_tema_ajeno_regresa(self):
        self.plasma.tema = "org.kde.breezedark.desktop"
        self.ir(self.una)
        self.ir("escritorio")
        self.assertEqual(self.plasma.tema, "global.org.kde.breezedark.desktop")

    def test_lo_que_le_cambiaste_a_tu_tema_se_guarda_al_irte_y_se_devuelve_al_volver(self):
        pasos = []
        with mock.patch.object(mudanza.retoques, "guardar", lambda paquete: pasos.append(("guarda", paquete, self.plasma.tema))), \
                mock.patch.object(mudanza.retoques, "devolver", lambda paquete: pasos.append(("devuelve", paquete, self.plasma.tema))):
            self.ir(self.una)
            self.ir("escritorio")
            self.assertEqual(pasos, [("guarda", "global.lino", "lino"), ("devuelve", "global.papel", "papel"), ("guarda", "global.papel", "papel"), ("devuelve", "global.lino", "lino")])
            # Con el mismo tema no hay nada que mover.
            propias.cambiar(self.dos, {"tema": "lino"})
            self.ir(self.dos)
            self.ir("escritorio")
        self.assertEqual(len(pasos), 4)

    def test_el_tema_que_le_pongas_adentro_se_le_queda(self):
        self.ir(self.una)
        self.plasma.tema = "consola"
        self.assertEqual(self.ir("escritorio")[1], "lino")
        self.assertEqual(propias.leer(self.una)["tema"], "consola")

    def test_vaciarla_estando_adentro(self):
        """Para cuando toca salir, su cara ya no está en la lista: de todos modos hay que regresar."""
        suya, _ = self.ir(self.una)
        sobran = cubos.vaciar(self.una)
        self.plasma.ventanas = [self.ventana("v1", "notas", suya)]
        self.assertEqual(self.ir("escritorio"), (A % 1, "lino"))
        self.assertTrue(mudanza.quitar(sobran))
        self.assertEqual(list(self.plasma.hay), [A % 1])
        self.assertEqual(self.plasma.ventanas[0]["actividades"], [A % 1], "lo que tuviera abierto no se pierde")

    def test_quitar_no_toca_las_ajenas(self):
        self.plasma.hay[A % 5] = ["Trabajo", "folder"]
        suya, _ = self.ir(self.una)
        self.ir("escritorio")
        mudanza.quitar([])
        self.assertEqual(set(self.plasma.hay), {A % 1, A % 5, suya})
        # Y una que se quedó sin cara porque algo se cerró a medias, se va con la siguiente.
        cubos.vaciar(self.una)
        mudanza.quitar([])
        self.assertEqual(set(self.plasma.hay), {A % 1, A % 5})

    def test_una_tuya_con_el_icono_del_cubo_sigue_siendo_tuya(self):
        self.plasma.hay[A % 1][1] = self.plasma.hay.setdefault(A % 5, ["Trabajo", ""])[1] = mudanza.ICONO
        self.ir(self.una)
        self.assertEqual(self.ir("escritorio"), (A % 1, "lino"), "si no la reconociera, te dejaría adentro")
        mudanza.quitar(cubos.vaciar(self.una))
        self.assertEqual(set(self.plasma.hay), {A % 1, A % 5}, "y no la quita")

    def test_cambiarse_por_fuera(self):
        """Con Meta + Tab, cuando esto corre ya estás del otro lado."""
        suya, _ = self.ir(self.una)
        self.ir("escritorio")
        self.plasma.aqui = suya
        self.assertEqual(self.ir(self.una), (suya, "papel"))
        self.plasma.ventanas = [self.ventana("v1", "notas", suya)]
        self.plasma.aqui = A % 1
        self.assertEqual(self.ir("escritorio"), (A % 1, "lino"))
        self.assertEqual([v["app"] for v in propias.ventanas(self.una)], ["notas"])
        # A otra Actividad que no es de nadie: ahí te quedas, con tu tema.
        self.plasma.hay[A % 5] = ["Trabajo", "folder"]
        self.ir(self.una)
        self.plasma.aqui = A % 5
        self.assertEqual(self.ir("escritorio"), (A % 5, "lino"))

    def test_si_ya_no_esta_la_de_siempre(self):
        self.plasma.hay[A % 5] = ["Trabajo", "folder"]
        self.ir(self.una)
        del self.plasma.hay[A % 1]
        self.assertEqual(self.ir("escritorio"), (A % 5, "lino"))

    def test_recuerda_sus_ventanas(self):
        suya, _ = self.ir(self.una)
        self.plasma.ventanas = [self.ventana("v1", "notas", suya), self.ventana("v2", "radio", suya), self.ventana("v3", "notas", A % 1)]
        self.ir("escritorio")
        self.assertEqual(sorted(v["app"] for v in propias.ventanas(self.una)), ["notas", "radio"])
        # Siguen abiertas: al volver no se abre nada.
        self.ir(self.una)
        self.assertEqual((len(self.plasma.ventanas), self.plasma.pasos), (3, []))
        self.ir("escritorio")
        # Se apagó el equipo; la radio solo admite una ventana y ya está abierta en el escritorio.
        self.plasma.ventanas = [self.ventana("v9", "radio", A % 1)]
        self.ir(self.una)
        self.assertIn(("trae", "v9"), self.plasma.pasos)
        self.assertEqual(sorted((v["app"], v["actividades"]) for v in self.plasma.ventanas), [("notas", [suya]), ("radio", [suya])])
        self.assertEqual({p[1] for p in self.plasma.pasos if p[0] == "acomoda"}, {"v9", "v2"})
        # Y si no quieres que recuerde, no.
        propias.cambiar(self.una, {"recuerda": False})
        self.ir("escritorio")
        self.plasma.ventanas = []
        self.ir(self.una)
        self.assertEqual(self.plasma.ventanas, [])

    def test_si_se_cierra_de_golpe(self):
        self.assertTrue(mudanza.regresar())
        self.assertEqual(self.plasma.aqui, A % 1)
        self.ir(self.dos)
        self.assertTrue(mudanza.regresar())
        self.assertEqual((self.plasma.aqui, self.plasma.tema, mudanza.base()), (A % 1, "lino", {}))

    def apuntadas(self):
        return sorted(v["app"] for v in propias.ventanas(self.una))

    def test_se_apaga_el_equipo_estando_adentro(self):
        suya, _ = self.ir(self.una)
        memoria = mudanza.Memoria(self.una, self.plasma)
        self.plasma.ventanas = [self.ventana("v1", "notas", suya), self.ventana("v2", "radio", suya), self.ventana("v3", "notas", suya)]
        memoria.apuntar()
        self.assertEqual(self.apuntadas(), ["notas", "notas", "radio"])
        # Al apagar se cierran todas antes que nadie: eso no se apunta, y ya no hay a quién mudar.
        self.plasma.ventanas, self.plasma.sesion = [], "stopping"
        memoria.apuntar()
        self.assertTrue(mudanza.regresar())
        self.assertEqual((self.plasma.aqui, mudanza.base()["tema"]), (suya, "lino"))
        # Al volver a entrar se regresa al de siempre, sin olvidar lo que tenía.
        self.plasma.sesion = "running"
        self.assertTrue(mudanza.regresar())
        self.assertEqual((self.plasma.aqui, self.plasma.tema, mudanza.base()), (A % 1, "lino", {}))
        self.assertEqual(self.apuntadas(), ["notas", "notas", "radio"])

    def test_apuntar_lo_justo(self):
        suya, _ = self.ir(self.una)
        memoria = mudanza.Memoria(self.una, self.plasma)
        self.plasma.ventanas = [self.ventana("v1", "notas", suya), self.ventana("v2", "radio", suya), self.ventana("v3", "notas", suya)]
        with mock.patch.object(propias, "guardar_ventanas", wraps=propias.guardar_ventanas) as guarda:
            memoria.apuntar()
            memoria.apuntar()
            self.assertEqual(guarda.call_count, 1, "sin cambios no se escribe nada")
            self.plasma.ventanas = self.plasma.ventanas[:2]
            self.plasma.cierra = True               # se está cerrando la sesión: la que falta no la cerraste tú
            memoria.apuntar()
            self.assertEqual((guarda.call_count, len(self.apuntadas())), (1, 3))
            self.plasma.cierra = False
            memoria.apuntar()
            self.assertEqual((guarda.call_count, self.apuntadas()), (2, ["notas", "radio"]))
            # Las cerró todas: a la segunda se le cree.
            self.plasma.ventanas = []
            memoria.apuntar()
            self.assertEqual(self.apuntadas(), ["notas", "radio"])
            memoria.apuntar()
            self.assertEqual(self.apuntadas(), [])
            propias.cambiar(self.una, {"recuerda": False})
            self.plasma.ventanas = [self.ventana("v1", "notas", suya)]
            memoria.apuntar()
            self.assertEqual(self.apuntadas(), [])


ACTIVIDADES = '''
import os, sys, dbus, dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
DBusGMainLoop(set_as_default=True)
bus = dbus.SessionBus()
N = "org.kde.ActivityManager.Activities"
hay, senas, aqui = {"de-siempre": ["Por omisión", ""]}, {}, ["de-siempre"]
class Actividades(dbus.service.Object):
    @dbus.service.method(N, out_signature="s")
    def CurrentActivity(self): return aqui[0]
    @dbus.service.method(N, out_signature="as")
    def ListActivities(self): return list(hay)
    @dbus.service.method(N, in_signature="s", out_signature="s")
    def ActivityName(self, a): return hay[a][0]
    @dbus.service.method(N, in_signature="s", out_signature="s")
    def ActivityDescription(self, a): return senas.get(a, "")
    @dbus.service.method(N, in_signature="ss")
    def SetActivityName(self, a, x): hay[a][0] = x
    @dbus.service.method(N, in_signature="ss")
    def SetActivityIcon(self, a, x): hay[a][1] = x
    @dbus.service.method(N, in_signature="ss")
    def SetActivityDescription(self, a, x): senas[a] = x
    @dbus.service.method(N, in_signature="s", out_signature="b")
    def SetCurrentActivity(self, a): aqui[0] = a; return True
    @dbus.service.method(N, in_signature="s", out_signature="s")
    def AddActivity(self, x):
        a = "bbbbbbbb-0000-4000-8000-%012d" % len(hay)
        hay[a] = [x, ""]
        return a
    @dbus.service.method(N, in_signature="s")
    def RemoveActivity(self, a): del hay[a]
vivo = Actividades(dbus.service.BusName("org.kde.ActivityManager", bus), "/ActivityManager/Activities")
print("listo", flush=True)
GLib.MainLoop().run()
'''


class Servicio(Escritorio):
    """El servicio de verdad, con Actividades de mentira."""
    PROGRAMA = "usr/bin/andromeda-cubo"
    CARPETA = "andromeda-cubo"
    FINGIDOS = {"systemd-run": "#!/bin/sh\n", "busctl": "#!/bin/sh\necho 's \"1\"'\n", "plasma-apply-lookandfeel": '#!/bin/sh\necho "tema $2" >> "$FINGIDO/temas"\n'}

    def setUp(self):
        super().setUp()
        salida = open(self.fingido / "actividades", "w")
        self.addCleanup(salida.close)
        programa = subprocess.Popen([sys.executable, "-B", "-c", ACTIVIDADES], stdout=salida)
        self.addCleanup(lambda: (programa.terminate(), programa.wait()))
        espera(lambda: "listo" in (self.fingido / "actividades").read_text())
        self.servicio = self.servir()
        bus = dbus.bus.BusConnection(os.environ["DBUS_SESSION_BUS_ADDRESS"])
        self.addCleanup(bus.close)
        espera(lambda: bus.name_has_owner(cubo.NOMBRE_BUS))
        self.cubos = dbus.Interface(self.llamar(cubo.NOMBRE_BUS, cubo.OBJETO)[1], cubo.NOMBRE_BUS + ".Cubos")
        self.actividades = dbus.Interface(bus.get_object("org.kde.ActivityManager", "/ActivityManager/Activities"), "org.kde.ActivityManager.Activities")

    def aqui(self):
        return str(self.actividades.CurrentActivity())

    def estrena(self, **como):
        if len(json.loads(self.cubos.Cubos())["cubos"]) == 1:
            self.assertEqual(json.loads(self.cubos.Agregar("Canciones"))["nuevo"], "2")
        return json.loads(self.cubos.Estrenar("2", len(propias.todas()), json.dumps(como)))["nueva"]

    def test_ir_volver_y_vaciar(self):
        cara = self.estrena(nombre="Órbita lenta", tema="lino")
        self.assertTrue(self.cubos.Abrir(cara))
        dice = json.loads(self.cubos.Cubos())
        self.assertEqual((dice["cara"], dice["base"], dice["cubo"]), (cara, cara, 1))
        suya = espera(lambda: self.aqui() != "de-siempre" and self.aqui())
        self.assertEqual(self.actividades.ActivityName(suya), "Órbita lenta")
        espera(lambda: propias.leer(cara)["puesto"])
        # Vaciarla estando adentro te regresa y quita su Actividad.
        self.cubos.Vaciar(cara)
        espera(lambda: self.aqui() == "de-siempre")
        espera(lambda: list(self.actividades.ListActivities()) == ["de-siempre"])
        self.assertEqual(json.loads(self.cubos.Cubos())["base"], "escritorio")

    def test_por_fuera_la_cara_va_contigo(self):
        cara = self.estrena(tema="metal")
        self.cubos.Abrir(cara)
        suya = espera(lambda: self.aqui() != "de-siempre" and self.aqui())
        self.cubos.Abrir("escritorio")
        espera(lambda: self.aqui() == "de-siempre" and not (comun.carpeta_estado() / "cubo-base.json").exists())
        self.actividades.SetCurrentActivity(suya)
        espera(lambda: self.cubos.Sigue(suya) or json.loads(self.cubos.Cubos())["base"] == cara)
        self.actividades.SetCurrentActivity("de-siempre")
        espera(lambda: self.cubos.Sigue("de-siempre") or json.loads(self.cubos.Cubos())["base"] == "escritorio")

    def test_si_el_servicio_se_cae_regresas(self):
        self.cubos.Abrir(self.estrena(tema="metal"))
        espera(lambda: self.aqui() != "de-siempre")
        espera(lambda: (comun.leer_json(comun.carpeta_estado() / "cubo-base.json") or {}).get("tema") is not None)
        self.servicio.kill()
        self.servicio.wait()
        self.soltar()
        self.assertEqual(self.aqui(), "de-siempre")

    def test_la_terminal(self):
        def corre(*orden, entra=None):
            return subprocess.run([sys.executable, "-B", str(RAIZ / self.PROGRAMA), *orden], capture_output=True, text=True, stdin=subprocess.DEVNULL, env={**os.environ, "NO_COLOR": "1"})
        self.assertIn("2 de 6 cubos", corre("agregar", "Canciones").stdout)
        self.assertIn("Órbita lenta", corre("estrenar", "canciones", "1", "nombre=Órbita lenta", "tema=lino", "fondo=lluvia").stdout)
        self.assertEqual(corre("estrenar", "2", "1").returncode, 1, "ese lugar ya está ocupado")
        self.assertEqual(corre("estrenar", "5", "1").returncode, 1)
        self.assertEqual(corre("estrenar", "2", "2", "tema=nada").returncode, 2)
        self.assertEqual(json.loads(corre("ajustar", "orbita lenta", "internet=no", "--json").stdout)["internet"], "no")
        self.assertEqual(corre("orbita LENTA").returncode, 0)
        espera(lambda: self.aqui() != "de-siempre")
        # Tirar algo pregunta; sin nadie que conteste, no se tira.
        for orden in (("vaciar", "Órbita lenta"), ("quitar", "2"), ("quitar", "1"), ("quitar", "9")):
            self.assertEqual(corre(*orden).returncode, 1, orden)
        self.assertEqual(len(propias.todas()), 1)
        self.assertIn("vacío", corre("vaciar", "Órbita lenta", "--si").stdout)
        self.assertIn("1 de 6 cubos", corre("quitar", "2").stdout, "vacío no hace falta preguntar")
        espera(lambda: self.aqui() == "de-siempre")


if __name__ == "__main__":
    unittest.main()
