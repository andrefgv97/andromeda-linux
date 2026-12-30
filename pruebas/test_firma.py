"""Contrato del verificador de Andromeda. El registro, Cosign y el estado de
rpm-ostree son simulados. El análisis de la política, la selección de la clave,
la sustitución atómica y las rutas de fallo se ejecutan con el código instalado.
No se necesita red, una sesión en GitHub ni acceso a la política del anfitrión.

SPDX-License-Identifier: GPL-2.0-or-later
"""

import base64
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from apoyo import cargar

firma = cargar("usr/libexec/andromeda-firma")
actualizador = cargar("usr/libexec/andromeda-actualizar", "actualizador_con_firma")

REPO = "ghcr.io/andrefgv97/andromeda"
DIGEST = "sha256:" + "a" * 64
REF = f"{REPO}@{DIGEST}"
IDENTIDAD = "https://github.com/andrefgv97/andromeda-linux/.github/workflows/build.yml@refs/heads/main"
EMISOR = "https://token.actions.githubusercontent.com"


def publica(letra):
    """Identificadores de prueba para distinguir dos claves en el doble de Cosign."""
    return b"-----BEGIN PUBLIC KEY-----\n" + letra * 64 + b"\n-----END PUBLIC KEY-----\n"


PUBLICA, OTRA = publica(b"A"), publica(b"B")


def mensaje(clave=PUBLICA, repo=REPO, digest=DIGEST):
    # JSON de «cosign verify --output=json», no de «cosign download».
    return {"critical": {"image": {"docker-manifest-digest": digest}},
            "optional": {"andromeda.repo": repo, "andromeda.pub": base64.b64encode(clave).decode("ascii")}}


class Verificacion(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.raiz = Path(carpeta.name)
        self.info = self.raiz / "image-info.json"
        self.info.write_text(json.dumps({"image": REPO}))
        self.clave = self.raiz / "run" / "andromeda-firma" / "cosign.pub"
        self.fija = self.raiz / "etc" / "pki" / "containers" / "andromeda.pub"
        self.etc = self.raiz / "etc" / "containers" / "policy.json"
        self.base = self.raiz / "usr" / "share" / "containers" / "policy.json"
        self.escribir_politica(self.base)
        self.ref_actual = "ostree-image-signed:docker://" + REPO + ":testing"
        self.firmas = [mensaje()]
        self.autorizada = PUBLICA
        self.pasos = []
        self.temporal = None
        self.canal = "testing"
        self.rechazar_identidad = False
        self.redirigir = {"/etc/containers/policy.json": self.etc, "/usr/share/containers/policy.json": self.base}
        # Las rutas del programa se resuelven en esta raíz temporal, no en el sistema de pruebas.
        reemplazo = mock.patch.multiple(firma, INFO=self.info, CLAVE=self.clave, FIJA=self.fija,
                                         Path=lambda p: self.redirigir.get(str(p), Path(p)),
                                         ejecutar=self.ejecutar)
        reemplazo.start()
        self.addCleanup(reemplazo.stop)

    def escribir_politica(self, ruta, **cambios):
        regla = {"type": "sigstoreSigned", "keyPath": str(self.clave), "signedIdentity": {"type": "matchRepository"}}
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps({"default": [{"type": "reject"}], "transports": {"docker": {REPO: [{**regla, **cambios}]}}}))

    def ejecutar(self, *args):
        if args[0] == "/usr/bin/rpm-ostree":
            self.assertEqual(args[1:], ("status", "--json"))
            self.pasos.append("origen")
            # Solo importa el sistema arrancado, aunque haya otro pendiente.
            return json.dumps({"deployments": [{"booted": False, "container-image-reference": "otra"},
                                               {"booted": True, "container-image-reference": self.ref_actual}]})
        if args[0] == "/usr/bin/skopeo":
            self.assertEqual(args[1], "inspect")
            self.assertEqual(args[-1], f"docker://{REPO}:{self.canal}")
            self.pasos.append("digest")
            return DIGEST
        self.assertIn(args[0], ("/usr/libexec/andromeda-cosign", "cosign"))
        self.assertEqual(args[1], "verify")
        self.assertEqual(args[-1], REF)
        if "--certificate-identity" in args:
            self.pasos.append("actions")
            self.assertEqual(args[args.index("--certificate-identity") + 1], IDENTIDAD)
            self.assertEqual(args[args.index("--certificate-oidc-issuer") + 1], EMISOR)
            self.assertIn("--output=json", args)
            self.assertFalse(any(a.startswith(("--insecure-", "--certificate-identity-regexp", "--certificate-oidc-issuer-regexp")) for a in args))
            if self.rechazar_identidad:
                raise subprocess.CalledProcessError(1, args, stderr="identidad no admitida")
            return json.dumps(self.firmas)
        self.pasos.append("bootc")
        self.assertIn("--new-bundle-format=false", args)
        self.temporal = Path(args[args.index("--key") + 1])
        self.assertNotEqual(self.temporal, self.clave)
        if self.temporal.read_bytes() != self.autorizada:
            raise subprocess.CalledProcessError(1, args, stderr="firma inválida")
        return "[]"

    def test_instala_la_clave_solo_tras_verificar_ambas_firmas(self):
        firma.preparar()
        self.assertEqual(self.pasos, ["origen", "digest", "actions", "bootc"])
        self.assertEqual(self.clave.read_bytes(), PUBLICA)
        self.assertEqual(self.clave.stat().st_mode & 0o777, 0o644)
        self.assertFalse(self.temporal.exists())

    def test_cambio_de_canal_tambien_verifica(self):
        self.canal = "stable"
        firma.preparar(self.canal)
        self.assertEqual(self.pasos, ["digest", "actions", "bootc"])
        self.assertEqual(self.clave.read_bytes(), PUBLICA)

    def test_candidato_e_iso_usan_el_mismo_verificador_sin_instalar_clave(self):
        firma.main(["verificar", REF])
        self.assertEqual(self.pasos, ["actions", "bootc"])
        self.assertFalse(self.clave.exists())

    def test_no_se_instala_si_cosign_rechaza_la_identidad(self):
        self.rechazar_identidad = True
        with self.assertRaises(subprocess.CalledProcessError):
            firma.preparar()
        self.assertEqual(self.pasos, ["origen", "digest", "actions"])
        self.assertFalse(self.clave.exists())

    def test_clave_incorrecta_conserva_la_anterior_y_limpia_la_temporal(self):
        self.clave.parent.mkdir(parents=True)
        self.clave.write_bytes(PUBLICA)
        self.firmas = [mensaje(OTRA)]
        with self.assertRaises(subprocess.CalledProcessError):
            firma.preparar()
        self.assertEqual(self.pasos, ["origen", "digest", "actions", "bootc"])
        self.assertFalse(self.temporal.exists())
        self.assertEqual(self.clave.read_bytes(), PUBLICA)

    def test_rechaza_anotaciones_de_otra_imagen_claves_ambiguas_o_ilegibles(self):
        mal_codificada = mensaje()
        mal_codificada["optional"]["andromeda.pub"] = "#"
        for firmas in ([], [mensaje(repo=REPO + "-arm")], [mensaje(digest="sha256:" + "b" * 64)],
                       [mensaje(), mensaje(OTRA)], [mensaje(b"no es una clave")], [mal_codificada]):
            with self.subTest(firmas=firmas):
                self.firmas = firmas
                with self.assertRaises(ValueError):
                    firma.preparar()
                self.assertNotIn("bootc", self.pasos)
                self.assertFalse(self.clave.exists())

    def test_no_envia_a_cosign_etiquetas_ni_repositorios_desconocidos(self):
        for ref in (f"{REPO}:testing", f"{REPO}@sha256:123", f"{REPO}-otra@{DIGEST}",
                    "ghcr.io/otro/andromeda@" + DIGEST, REF + ":otra"):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                firma.comprobar(ref, "cosign")
        self.assertEqual(self.pasos, [])

    def test_politica_local_invalida_no_se_sustituye_por_la_del_fabricante(self):
        for cambio in ({"type": "insecureAcceptAnything"}, {"signedIdentity": {"type": "matchExact"}},
                       {"keyPath": str(self.raiz / "otra.pub")}, {"keyPath": str(self.fija)}):
            with self.subTest(cambio=cambio):
                self.escribir_politica(self.etc, **cambio)
                with self.assertRaises(ValueError):
                    firma.preparar()
                self.assertNotIn("digest", self.pasos)
                self.assertFalse(self.clave.exists())

    def test_sin_politica_se_detiene(self):
        self.base.unlink()
        with self.assertRaises(ValueError):
            firma.preparar()
        self.assertEqual(self.pasos, ["origen"])

    def test_origen_no_verificado_o_canal_desconocido_no_actualiza(self):
        for ref in ("ostree-unverified-registry:" + REPO + ":stable",
                    firma.FIRMADA + REPO + "-arm:testing", firma.FIRMADA + REPO + ":inexistente"):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                self.ref_actual = ref
                firma.preparar()
        self.assertNotIn("digest", self.pasos)

    def test_preparar_requiere_administrador(self):
        with mock.patch.object(firma.os, "geteuid", return_value=1000), self.assertRaises(ValueError):
            firma.main(["preparar"])
        self.assertEqual(self.pasos, [])


class Actualizacion(unittest.TestCase):
    def test_no_llama_a_bootc_ni_a_rpm_ostree_si_falla_la_preparacion(self):
        for bootc in (True, False):
            with self.subTest(bootc=bootc), \
                    mock.patch.object(actualizador, "en_espera", return_value=""), \
                    mock.patch.object(actualizador.shutil, "which", return_value=bootc), \
                    mock.patch.object(actualizador, "estado_bootc", return_value={}), \
                    mock.patch.object(actualizador, "correr") as correr, \
                    mock.patch.object(actualizador.subprocess, "run", side_effect=subprocess.CalledProcessError(1, "firma")) as preparar:
                avance = mock.Mock()
                self.assertIsNone(actualizador.sistema(avance))
                preparar.assert_called_once()
                self.assertEqual(preparar.call_args.args[0], ["/usr/libexec/andromeda-firma", "preparar"])
                self.assertTrue(preparar.call_args.kwargs["check"])
                correr.assert_not_called()
                avance.fase.assert_called_with("fallo", motivo="firma")


if __name__ == "__main__":
    unittest.main()
