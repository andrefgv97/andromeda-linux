"""Actualizar ahora: encuentra la versión nueva, dice qué trae y cuánto pesa, cuenta bien el
avance, insiste si se va el internet y explica por qué no pudo.

El registro de versiones es uno de mentira, por HTTP; bootc y rpm-ostree, guiones que hacen lo
mismo que los de verdad: los renglones de su avance están copiados de bootc 1.17.
"""

import contextlib
import http.server
import io
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import threading
import unittest
from pathlib import Path
from unittest import mock

from apoyo import RAIZ, CasaDePrueba, cargar

from andromeda import actualizar, comun

orden = cargar("usr/bin/andromeda-actualizar")
servicio = cargar("usr/libexec/andromeda-actualizar", "andromeda_actualizar_servicio")

ENTRAR = actualizar.Registro.entrar
NOVEDADES = [{"id": "c", "es": "Tercera", "en": "Third"}, {"id": "b", "es": "Segunda", "en": "Second"}, {"id": "a", "es": "Primera", "en": "First"}]


def capa(letra, peso):
    return {"mediaType": "application/vnd.oci.image.layer.v1.tar+gzip", "digest": f"sha256:{letra * 64}", "size": peso}


class RegistroFingido:
    """Un registro de imágenes con dos versiones, que pide un pase antes de contestar."""

    def __init__(self):
        config = json.dumps({"config": {"Labels": {"org.opencontainers.image.version": "45.2", "org.opencontainers.image.created": "2026-12-23T17:34:59.123456789Z",
                                                   "org.andromedalinux.novedades": json.dumps(NOVEDADES)}}}).encode()
        vieja = json.dumps({"config": {"digest": "sha256:cv"}, "layers": [capa("a", 1000), capa("b", 20)]}).encode()
        nueva = json.dumps({"config": {"digest": "sha256:cn"}, "layers": [capa("a", 1000), capa("c", 30), capa("d", 5)]}).encode()
        self.pedidos = []
        yo = self

        class Atiende(http.server.BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                yo.pedidos.append(self.path)
                cuerpos = {"/v2/yo/andromeda/manifests/testing": (nueva, "sha256:nueva"), "/v2/yo/andromeda/manifests/sha256:vieja": (vieja, "sha256:vieja"),
                           "/v2/yo/andromeda/blobs/sha256:cn": (config, "")}
                if self.headers.get("Authorization") != "Bearer pase":
                    self.send_response(401)
                    self.send_header("WWW-Authenticate", 'Bearer realm="https://pases/token",service="ghcr",scope="repository:yo/andromeda:pull"')
                    self.end_headers()
                    return
                cuerpo, huella = cuerpos.get(self.path, (b"", ""))
                self.send_response(200 if cuerpo else 404)
                if huella:
                    self.send_header("Docker-Content-Digest", huella)
                self.end_headers()
                self.wfile.write(cuerpo)

            def log_message(self, *_):
                pass
        self.servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Atiende)
        self.lugar = f"127.0.0.1:{self.servidor.server_port}"
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()

    def cerrar(self):
        self.servidor.shutdown()
        self.servidor.server_close()


def despliegue(huella, version="45.1", capas=(), **mas):
    meta = {"base-commit-meta": {"ostree.manifest": json.dumps({"layers": list(capas)})}} if capas else {}
    return {"version": version, "container-image-reference": mas.pop("imagen", "ostree-image-signed:docker://ghcr.io/yo/andromeda:testing"),
            "container-image-reference-digest": huella, "timestamp": 1798000000, **meta, **mas}


class Buscar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registro = RegistroFingido()
        cls.addClassCleanup(cls.registro.cerrar)

    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        locales = Path(carpeta.name) / "novedades.json"
        locales.write_text(json.dumps(NOVEDADES[2:]))
        # Como en un equipo con su propio servidor: el nombre de siempre, pero en otro lugar.
        ajustes = Path(carpeta.name) / "registries.conf.d"
        ajustes.mkdir()
        (ajustes / "99-prueba.conf").write_text(f'[[registry]]\nprefix = "ghcr.io/yo"\nlocation = "{self.registro.lugar}/yo"\ninsecure = true\n')
        for parche in (mock.patch.object(actualizar, "NOVEDADES", locales), mock.patch.object(actualizar, "REGISTROS", Path(carpeta.name)), mock.patch.object(actualizar.Registro, "entrar", staticmethod(lambda pide: "pase"))):
            parche.start()
            self.addCleanup(parche.stop)

    def con(self, *despliegues):
        imagen = "ostree-unverified-registry:ghcr.io/yo/andromeda:testing"
        datos = json.dumps({"deployments": [{**d, "container-image-reference": imagen} for d in despliegues]})
        return mock.patch.object(actualizar.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, datos, ""))

    def test_hay_una_nueva(self):
        with self.con(despliegue("sha256:vieja", capas=[capa("a", 1000), capa("b", 20)], booted=True)):
            b = actualizar.buscar()
        self.assertEqual((b["hay"], b["lista"], b["version"], b["baja"], b["actual"]), (True, False, "45.2", 35, "45.1"))
        self.assertEqual(b["novedades"], ["Tercera", "Segunda"])              # la primera ya la tenía
        self.assertEqual(int(b["cuando"]), 1798047299)

    def test_si_el_equipo_no_dice_sus_capas_se_le_pregunta_al_registro(self):
        with self.con(despliegue("sha256:vieja", booted=True)):
            self.assertEqual(actualizar.buscar()["baja"], 35)
        with self.con(despliegue("sha256:otra", booted=True)):               # ya no está publicada: no se inventa un número
            self.assertIsNone(actualizar.buscar()["baja"])

    def test_al_dia(self):
        self.registro.pedidos.clear()
        with self.con(despliegue("sha256:nueva", booted=True)):
            b = actualizar.buscar()
        self.assertEqual((b["hay"], b["baja"], b["novedades"]), (False, 0, []))
        self.assertFalse([p for p in self.registro.pedidos if "blobs" in p])   # con la huella basta

    def test_ya_espera_al_reinicio(self):
        with self.con(despliegue("sha256:nueva", "45.2", staged=True), despliegue("sha256:vieja", booted=True)):
            b = actualizar.buscar()
        self.assertEqual((b["hay"], b["lista"]), (True, True))

    def test_sin_internet_y_sin_version_publicada(self):
        with self.con(despliegue("sha256:vieja", booted=True)), mock.patch.object(actualizar.urllib.request, "urlopen", side_effect=actualizar.urllib.error.URLError("no")), \
                self.assertRaises(actualizar.Fallo) as f:
            actualizar.buscar()
        self.assertEqual(f.exception.clave, "sin-internet")
        with self.con(), self.assertRaises(actualizar.Fallo) as f:
            actualizar.buscar()
        self.assertEqual(f.exception.clave, "sin-imagen")

    def test_el_pase_solo_se_pide_por_https(self):
        with self.assertRaises(actualizar.Fallo):
            ENTRAR('Bearer realm="http://pases/token"')


class Piezas(unittest.TestCase):
    def test_referencias(self):
        for texto in ("ostree-image-signed:docker://ghcr.io/a/b:testing", "ostree-unverified-registry:ghcr.io/a/b:testing", "docker://ghcr.io/a/b:testing",
                      "ostree-unverified-image:docker://ghcr.io/a/b:testing", "ghcr.io/a/b:testing"):
            self.assertEqual(actualizar.referencia(texto), "ghcr.io/a/b:testing")

    def test_de_donde_se_baja(self):
        with tempfile.TemporaryDirectory() as c:
            carpeta = Path(c)
            (carpeta / "registries.conf.d").mkdir()
            (carpeta / "registries.conf").write_text('unqualified-search-registries = ["docker.io"]\n[[registry]]\nlocation = "ghcr.io"\n')
            (carpeta / "registries.conf.d/50-a.conf").write_text('[[registry]]\nprefix = "ghcr.io/yo"\nlocation = "espejo.casa:5000/copias"\ninsecure = true\n')
            (carpeta / "registries.conf.d/60-roto.conf").write_text("esto no es TOML [[")
            with mock.patch.object(actualizar, "REGISTROS", carpeta):
                self.assertEqual(actualizar.donde("ghcr.io/yo/andromeda:testing"), ("espejo.casa:5000/copias/andromeda:testing", "http"))
                self.assertEqual(actualizar.donde("ghcr.io/yotra/andromeda:testing"), ("ghcr.io/yotra/andromeda:testing", "https"))
                self.assertEqual(actualizar.donde("quay.io/yo/andromeda:testing"), ("quay.io/yo/andromeda:testing", "https"))

    def test_las_etiquetas_salen_del_despliegue(self):
        config = {"ostree.container.image-config": json.dumps({"config": {"Labels": {"org.andromedalinux.novedades": "[]"}}}), "ostree.manifest": "esto no es JSON"}
        d = actualizar._despliegue({"version": "45.2", "base-commit-meta": config})
        self.assertEqual((d["etiquetas"], d["capas"]), ({"org.andromedalinux.novedades": "[]"}, []))

    def test_que_despliegue_es_cual(self):
        def con(*ds):
            with mock.patch.object(actualizar.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, json.dumps({"deployments": ds}), "")):
                return {k: v and v["huella"] for k, v in actualizar.despliegues().items()}
        self.assertEqual(con(despliegue("n", staged=True), despliegue("a", booted=True), despliegue("v")), {"actual": "a", "espera": "n", "anterior": "v"})
        self.assertEqual(con(despliegue("a", booted=True), despliegue("v")), {"actual": "a", "espera": None, "anterior": "v"})
        self.assertEqual(con(despliegue("v"), despliegue("a", booted=True)), {"actual": "a", "espera": "v", "anterior": None})      # se pidió volver atrás
        self.assertEqual(con(), {"actual": None, "espera": None, "anterior": None})

    def test_el_archivo_de_novedades(self):
        lista = json.loads((RAIZ / "usr/share/andromeda/novedades.json").read_text(encoding="utf-8"))
        self.assertEqual(actualizar.lista_novedades(json.dumps(lista)), lista)
        self.assertEqual(len({n["id"] for n in lista}), len(lista))
        for n in lista:
            for texto in (n["es"], n["en"]):         # en el papel caben tres renglones de 41 letras (Correo.qml)
                self.assertLessEqual(len(textwrap.wrap(texto, 41, break_on_hyphens=False)), 3, f"sale cortada: {texto}")
        self.assertEqual(actualizar.lista_novedades("roto{"), [])
        self.assertEqual(actualizar.lista_novedades('[{"id": 3}, "x"]'), [])

    def test_de_que_fue(self):
        for texto, motivo in (("error: Fetching manifest: error sending request for url: dns error", "sin-internet"), ("Unencapsulating base: unexpected EOF", "sin-internet"),
                              ("error: writing: No space left on device", "lleno"), ("A signature was required, but no signature exists", "firma"), ("otra cosa", "otro")):
            self.assertEqual(servicio.de_que_fue(texto), motivo)
        self.assertEqual(set(orden.FASES), set(actualizar.EN_MARCHA))


BOOTC = '''#!/usr/bin/python3
"""bootc de mentira: cuenta su avance por el canal que le dan y deja la versión nueva en espera."""
import json, os, sys, time
F = os.environ["FINGIDO"]
if sys.argv[1] == "status":
    print(json.dumps({"status": {"booted": {"incompatible": os.path.exists(F + "/incompatible")}}})); sys.exit()
fallas = int(open(F + "/fallas").read() or 0)
canal = os.fdopen(int(sys.argv[sys.argv.index("--progress-fd") + 1]), "w")
def di(**d): canal.write(json.dumps(d) + "\\n"); canal.flush(); time.sleep(0.02)
di(type="Start", version="0.1.0")
total = 400_000
for i in range(5):
    di(type="ProgressBytes", task="pulling", description="Pulling Image: x", id="x", bytesCached=900, bytes=i * total // 4, bytesTotal=total, stepsCached=60, steps=i, stepsTotal=4, subtasks=[])
    if i == 2 and fallas:
        open(F + "/fallas", "w").write(str(fallas - 1))
        print("layers already present: 60; layers needed: 4 (400 kB)"); print("error: Upgrading: Pulling: " + open(F + "/error").read()); sys.exit(1)
di(type="ProgressSteps", task="importing", description="Importing Image", id="x", stepsCached=0, steps=0, stepsTotal=1, subtasks=[])
for i in range(4):
    di(type="ProgressSteps", task="staging", description="Deploying Image", id="x", stepsCached=0, steps=i, stepsTotal=3, subtasks=[])
if os.path.exists(F + "/hay"):
    open(F + "/estado", "w").write(open(F + "/hay").read())
print("Queued for next boot")
'''
OSTREE = '''#!/bin/sh
if [ "$1" = upgrade ]; then
  echo "Pulling manifest"; echo "Receiving objects: 45% (10/20) 3.1 MB/s"; cp "$FINGIDO/hay" "$FINGIDO/estado"; exit 0
fi
cat "$FINGIDO/estado"
'''


FIRMA = '''#!/bin/sh
[ "$1" = preparar ] || exit 2
echo "$1" >> "$FINGIDO/verificaciones"
[ ! -e "$FINGIDO/firma-rechazada" ]
'''


class Servicio(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory(prefix="andromeda-actualizar-")
        self.addCleanup(carpeta.cleanup)
        self.f = Path(carpeta.name)
        for nombre, guion in {"bootc": BOOTC, "rpm-ostree": OSTREE, "andromeda-firma": FIRMA, "uupd": '#!/bin/sh\necho "$*" > "$FINGIDO/apps"\n'}.items():
            (self.f / nombre).write_text(guion)
            (self.f / nombre).chmod(0o755)
        (self.f / "estado").write_text(json.dumps({"deployments": [despliegue("sha256:vieja", booted=True)]}))
        (self.f / "fallas").write_text("0")
        self.entorno = {**os.environ, "FINGIDO": str(self.f), "PATH": f"{self.f}:{os.environ['PATH']}", "ANDROMEDA_ACTUALIZAR_AVANCE": str(self.f / "avance.json")}

    def correr(self, hay=True):
        if hay:
            (self.f / "hay").write_text(json.dumps({"deployments": [despliegue("sha256:nueva", "45.2", staged=True), despliegue("sha256:vieja", booted=True)]}))
        guion = ("import importlib.util, sys; from importlib.machinery import SourceFileLoader as C; c = C('s', sys.argv[1]);"
                 "m = importlib.util.module_from_spec(importlib.util.spec_from_loader('s', c)); c.exec_module(m); m.ESPERAS = (0.1,); m.FIRMA = sys.argv[2]; sys.exit(m.main())")
        hecho = subprocess.run([sys.executable, "-B", "-c", guion, str(RAIZ / "usr/libexec/andromeda-actualizar"), str(self.f / "andromeda-firma")],
                               env=self.entorno, capture_output=True, text=True, timeout=60, check=False)
        self.fases = [r.split()[1] for r in hecho.stdout.splitlines() if r.startswith("fase:")]
        self.assertFalse((self.f / "actualizando").exists())                 # la luz de la barra se apaga siempre
        return hecho.returncode, comun.leer_json(self.f / "avance.json")

    def test_la_deja_lista(self):
        codigo, a = self.correr()
        self.assertEqual((codigo, a["fase"], a["porcentaje"], a["bajado"], a["total"], a["apps"]), (0, "lista", 100, 400_000, 400_000, "listas"))
        self.assertEqual(self.fases, ["buscando", "bajando", "preparando", "lista"])
        self.assertIn("--disable-module-system", (self.f / "apps").read_text())
        self.assertEqual((self.f / "avance.json").stat().st_mode & 0o777, 0o644)      # lo leen todas las cuentas

    def test_al_dia(self):
        codigo, a = self.correr(hay=False)
        self.assertEqual((codigo, a["fase"]), (0, "al-dia"))

    def test_si_se_va_el_internet_insiste(self):
        (self.f / "fallas").write_text("2")
        (self.f / "error").write_text("error sending request: connection reset by peer")
        codigo, a = self.correr()
        self.assertEqual((codigo, a["fase"]), (0, "lista"))
        self.assertEqual(self.fases.count("esperando"), 2)
        self.assertEqual((self.f / "verificaciones").read_text().splitlines(), ["preparar"] * 3)

    def test_rechazo_de_firma_detiene_la_actualizacion(self):
        (self.f / "firma-rechazada").touch()
        antes = (self.f / "estado").read_text()
        codigo, a = self.correr()
        self.assertEqual((codigo, a["fase"], a["motivo"]), (1, "fallo", "firma"))
        self.assertEqual(self.fases, ["buscando", "fallo"])
        self.assertFalse((self.f / "apps").exists())
        self.assertEqual((self.f / "estado").read_text(), antes)

    def test_explica_por_que_no_pudo(self):
        for error, motivo in (("connection timed out", "sin-internet"), ("No space left on device", "lleno")):
            (self.f / "fallas").write_text("9")
            (self.f / "error").write_text(error)
            codigo, a = self.correr()
            self.assertEqual((codigo, a["fase"], a["motivo"]), (1, "fallo", motivo))
            self.assertNotEqual(actualizar.explicar(motivo), actualizar.explicar("otro"))

    def test_con_paquetes_anadidos_a_mano_lo_hace_rpm_ostree(self):
        (self.f / "incompatible").touch()
        codigo, a = self.correr()
        self.assertEqual((codigo, a["fase"]), (0, "lista"))
        self.assertNotIn("preparando", self.fases)

    def test_un_avance_abandonado_no_dice_que_sigue(self):
        comun.escribir_json(self.f / "avance.json", {"fase": "bajando", "pid": 2 ** 22 + 5})
        with mock.patch.object(actualizar, "AVANCE", self.f / "avance.json"):
            self.assertEqual((actualizar.avance()["fase"], actualizar.avance()["motivo"]), ("fallo", "cortado"))
            comun.escribir_json(self.f / "avance.json", {"fase": "bajando", "pid": os.getpid()})
            self.assertEqual(actualizar.avance()["fase"], "bajando")


class Orden(unittest.TestCase):
    def decir(self, *partes, **parches):
        salida = io.StringIO()
        with CasaDePrueba(), contextlib.redirect_stdout(salida), mock.patch.object(sys, "argv", ["andromeda-actualizar", *partes]), mock.patch.multiple(actualizar, **parches):
            codigo = orden.main()
        return codigo, salida.getvalue()

    def test_estado_para_la_ventana(self):
        d = {"actual": {"version": "45.1", "huella": "h", "cuando": 1, "imagen": "i", "capas": ["x"]}, "espera": None, "anterior": None}
        for espera, fase in ((None, None), ({**d["actual"], "version": "45.2"}, "lista")):
            _, texto = self.decir("estado", "--json", despliegues=lambda e=espera: {**d, "espera": e}, avance=lambda: {"fase": "lista"}, advertencia=lambda: "")
            e = json.loads(texto)
            self.assertEqual((e["avance"].get("fase"), e["actual"]), (fase, {"version": "45.1", "huella": "h", "cuando": 1}))
        # Lo que trae la que está esperando sale de su propia etiqueta, sin internet.
        nueva = {**d["actual"], "version": "45.2", "etiquetas": {actualizar.ETIQUETA_NOVEDADES: json.dumps([{"id": "x9", "es": "Una cosa", "en": "A thing"}])}}
        _, texto = self.decir("estado", "--json", despliegues=lambda: {**d, "espera": nueva}, avance=lambda: {"fase": "fallo", "motivo": "lleno"}, advertencia=lambda: "bateria")
        e = json.loads(texto)
        self.assertEqual(e["espera"]["novedades"], ["Una cosa"])
        self.assertIn("espacio", e["avance"]["mensaje"])
        self.assertIn("batería", e["advertencia_texto"])

    def test_buscar_en_palabras(self):
        b = {"hay": True, "lista": False, "version": "45.2", "cuando": 0, "baja": 22_000_000, "novedades": ["Algo"], "actual": "45.1"}
        _, texto = self.decir("buscar", buscar=lambda: b)
        for parte in ("45.2", "22.0 MB", "Algo", "andromeda actualizar"):
            self.assertIn(parte, texto)
        _, texto = self.decir("buscar", buscar=lambda: {**b, "hay": False})
        self.assertIn("la versión más reciente (45.1)", texto)

    def test_sin_permiso_lo_dice(self):
        negado = subprocess.CompletedProcess([], 1, "", "Failed to start: Access denied")
        with mock.patch.object(orden, "sistema", lambda *o: negado):
            _, texto = self.decir("ya", "--json", avance=dict)
        self.assertEqual(json.loads(texto)["motivo"], "permiso")


if __name__ == "__main__":
    unittest.main()
