"""La Cuarentena con instaladores: que lea bien un .rpm, un .deb, un .flatpak y un programa de
Windows (y que uno torcido no la tumbe), que juzgue lo que dejan y que encuentre el Wine que sirve.
Los paquetes los hace fabrica.py. Instalarlos de verdad se prueba en test_cuarentena.Maquina."""

import io
import json
import lzma
import os
import platform
import random
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import fabrica
from apoyo import CasaDePrueba, cargar

from andromeda import cuarentena, instaladores, paquetes
from andromeda import cuarentena_reglas as reglas

programa = cargar("usr/bin/andromeda-cuarentena")
CASA = "/home/ana"
ARQ = platform.machine()


class Lectores(unittest.TestCase):
    """Lo que un instalador dice de sí mismo, leído sin ejecutarlo."""

    def test_rpm(self):
        datos = fabrica.sinte_rpm("x86_64")
        ficha = paquetes.leer_rpm(datos, completo=True)
        self.assertEqual((ficha["nombre"], ficha["version"], ficha["procesador"], ficha["fuente"]), ("sinte", "1.0-1", "x86_64", False))
        self.assertEqual([(g["cuando"], g["con"]) for g in ficha["guiones"]], [("despues", "/bin/sh")])
        self.assertIn(("/usr/bin/sinte", 0o100755), ficha["archivos"])
        self.assertNotIn("guiones", paquetes.leer_rpm(datos))
        if shutil.which("rpm"):                   # y que rpm lo lea igual
            with tempfile.NamedTemporaryFile(suffix=".rpm") as f:
                f.write(datos)
                f.flush()
                dice = subprocess.run(["rpm", "-qp", "--nosignature", "--qf", "%{NAME} %{VERSION}-%{RELEASE} %{ARCH} %{SUMMARY}\n[%{FILENAMES}\n]", f.name], capture_output=True, text=True, check=False)
            self.assertEqual(dice.stdout.splitlines(), [f"sinte 1.0-1 x86_64 {ficha['resumen']}", *sorted(r for r, _ in ficha["archivos"])], dice.stderr)

    def test_deb(self):
        datos = fabrica.afinador_deb("amd64")
        ficha = paquetes.leer_deb(datos)
        self.assertEqual((ficha["nombre"], ficha["version"], ficha["procesador"], ficha["resumen"], ficha["ocupa"]), ("afinador", "1.0", "x86_64", "Un paquete de juguete", 12288))
        self.assertEqual([g["cuando"] for g in ficha["guiones"]], ["despues"])
        piezas = {n: (d, largo) for n, d, largo in paquetes._miembros_ar(datos)}
        self.assertEqual(sorted(piezas), ["control.tar.gz", "data.tar.gz", "debian-binary"])
        desde, largo = piezas["data.tar.gz"]
        with tarfile.open(fileobj=io.BytesIO(datos[desde:desde + largo])) as tar:
            self.assertIn("./usr/bin/afinador", tar.getnames())
        self.assertEqual(paquetes.descomprimir(lzma.compress(b"hola"), "control.tar.xz"), b"hola")

    def test_windows(self):
        ficha = paquetes.leer_pe(fabrica.exe(extra=fabrica.ficha_de_exe(ProductName="Sinte Gratis", ProductVersion="2.1", CompanyName="Premios S.A.") + b"Nullsoft.NSIS.exehead"))
        self.assertEqual((ficha["nombre"], ficha["version"], ficha["de"], ficha["instalador"], ficha["procesador"], ficha["es_programa"]), ("Sinte Gratis", "2.1", "Premios S.A.", "nsis", "x86_64", True))
        self.assertFalse(paquetes.leer_pe(fabrica.exe(senas=0x2022))["es_programa"])          # una biblioteca (.dll)
        self.assertTrue(paquetes.leer_pe(fabrica.exe_que_corre(["cmd.exe /c exit"]))["es_programa"])
        self.assertEqual(paquetes.leer_pe(b"MZ" + bytes(200))["tipo"], "dos")

    def test_flatpak(self):
        permisos = "[Application]\nname=io.example.Sinte\nruntime=org.example.Platform/x86_64/1\ncommand=sinte\n[Context]\nshared=network;ipc;\nfilesystems=home;xdg-config/autostart:create;!~/privado;\n" \
                   "[Session Bus Policy]\norg.freedesktop.Flatpak=talk\n"
        datos = b"flatpak\0\1\0\x89\xe5" + bytes(20) + b"ref\0app/io.example.Sinte/x86_64/stable\0metadata\0\0" + permisos.encode() + b"\0" + bytes(40)
        ficha = paquetes.leer_flatpak(datos)
        self.assertEqual((ficha["nombre"], ficha["version"], ficha["motor"], ficha["es_programa"]), ("io.example.Sinte", "stable", "org.example.Platform/x86_64/1", True))
        normales, fuertes = reglas.permisos_de(ficha["permisos"])
        self.assertEqual(len(fuertes), 2, fuertes)                                              # autostart y correr órdenes afuera
        self.assertEqual(len(normales), 2, normales)                                            # la casa e internet
        with mock.patch.object(cuarentena, "_de_flatpak", return_value=[]):
            clase, motivo, _, _ = cuarentena._examinar_paquete(datos[:64], datos.replace(b"x86_64", ARQ.encode()), "x.flatpak")
        self.assertEqual(clase, "ajeno")
        self.assertIn("flatpak install flathub org.example.Platform//1", motivo)
        self.assertEqual(paquetes.leer_flatpakref("[Flatpak Ref]\nName=x.y\nUrl=https://malo.example/repo\n")["de"], "https://malo.example/repo")

    def test_lo_torcido_no_la_tumba(self):
        """Un paquete cortado o cambiado al azar es «ilegible», y nada más."""
        azar = random.Random(7)
        for nombre, datos in (("a.rpm", fabrica.sinte_rpm(ARQ)), ("a.deb", fabrica.afinador_deb()), ("a.exe", fabrica.exe_que_corre(["cmd.exe"])),
                              ("a.flatpak", b"flatpak\0\1\0\x89\xe5metadata\0\0[Application]\nname=a\nruntime=b\n\0"), ("a.msi", paquetes.OLE + bytes(600) + b"Installation Database")):
            for vuelta in range(400):
                roto = bytearray(datos[:azar.randrange(8, len(datos))] if vuelta % 2 else datos)
                for _ in range(azar.randrange(1, 9)):
                    roto[azar.randrange(4, len(roto))] = azar.randrange(256)
                hallado = cuarentena._examinar_paquete(bytes(roto[:64]), bytes(roto), nombre)
                self.assertTrue(hallado is None or hallado[0] in ("rpm", "deb", "flatpak", "windows", "msi", "ajeno"))
                if nombre == "a.deb":
                    try:
                        paquetes.leer_deb(bytes(roto))
                    except (paquetes.Ilegible, ValueError):
                        pass


class Examen(unittest.TestCase):
    """Qué se hace con cada cosa antes de encender la máquina."""

    def setUp(self):
        casa = CasaDePrueba()
        self.casa = casa.__enter__()
        self.addCleanup(casa.__exit__)
        self.flatpak = self.casa / "flatpak"
        for clave, valor in {"FLATPAK_SYSTEM_DIR": str(self.flatpak), "FLATPAK_USER_DIR": str(self.casa / "nada")}.items():
            parche = mock.patch.dict(os.environ, {clave: valor})
            parche.start()
            self.addCleanup(parche.stop)

    def examinar(self, nombre, datos):
        (self.casa / nombre).write_bytes(datos)
        return cuarentena.examinar(self.casa / nombre)

    def poner_wine(self, rama, motor, viejo=False):
        app = self.flatpak / "app/org.winehq.Wine/x86_64" / rama / "active"
        (app / "files/lib/wine/i386-windows").mkdir(parents=True)
        (app / "metadata").write_text(f"[Application]\nname=org.winehq.Wine\nruntime=org.freedesktop.Platform/x86_64/{motor}\n" + ("[Extension org.freedesktop.Platform.Compat.i386]\n" if viejo else ""))
        (self.flatpak / f"runtime/org.freedesktop.Platform/x86_64/{motor}/active/files").mkdir(parents=True, exist_ok=True)

    def test_cada_cual(self):
        for nombre, datos, clase in (("sinte.rpm", fabrica.sinte_rpm(ARQ), "rpm"), ("sinte.rpm", fabrica.sinte_rpm("s390x"), "ajeno"), ("a.deb", fabrica.afinador_deb(), "deb"),
                                     ("falso.rpm", b"hola, no soy un paquete", "ajeno"), ("a.dmg", bytes(80), "ajeno"), ("sin-apellido", fabrica.afinador_deb(), "deb")):
            self.assertEqual(self.examinar(nombre, datos)["clase"], clase, nombre)

    @unittest.skipUnless(ARQ == "x86_64", "Wine solo corre en x86_64")
    def test_windows_pide_wine(self):
        juguete = fabrica.exe_que_corre(["cmd.exe"])
        dato = self.examinar("a.exe", juguete)
        self.assertEqual((dato["clase"], dato["falta"]), ("ajeno", "wine"))
        with self.assertRaises(cuarentena.Fallo) as fallo:
            cuarentena.Cuarentena(self.casa / "a.exe").correr()
        self.assertEqual(fallo.exception.falta, "wine")
        self.poner_wine("stable-25.08", "25.08", viejo=True)             # sin sus bibliotecas de 32 bits no sirve
        self.assertIsNone(cuarentena.wine())
        self.poner_wine("wow64-25.08", "25.08")
        self.assertEqual(cuarentena.wine()["rama"], "wow64-25.08")
        self.poner_wine("stable", "26.08")
        self.assertEqual((cuarentena.wine()["rama"], cuarentena.wine()["motor"]), ("stable", "org.freedesktop.Platform/x86_64/26.08"))
        self.assertEqual(self.examinar("a.exe", juguete)["clase"], "windows")
        self.assertEqual(self.examinar("a.exe", fabrica.exe(maquina=0xAA64))["clase"], "ajeno")

    def test_doble_clic(self):
        """Wine se ofrece para abrir los .exe: al ponerlo, se quedan con la cuarentena, salvo que ya hubieras elegido otra cosa."""
        elegido, hechos = {"application/x-msi": "com.usebottles.bottles.desktop"}, []

        def corre(orden, **_):
            hechos.append(orden)
            if orden[1] == "default":
                elegido[orden[3]] = orden[2]
            return mock.Mock(returncode=0, stdout=elegido.get(orden[-1], "org.winehq.Wine.desktop"))
        with mock.patch.object(programa.platform, "machine", return_value="x86_64"), mock.patch.object(cuarentena, "wine", return_value={"rama": "stable"}), \
                mock.patch.object(programa.subprocess, "run", side_effect=corre):
            self.assertTrue(programa.poner_wine(True))
            self.assertFalse(programa.poner_wine(True))
        self.assertEqual(elegido["application/x-msi"], "com.usebottles.bottles.desktop")
        self.assertEqual(elegido["application/x-msdownload"], "andromeda-cuarentena.desktop")
        self.assertFalse([o for o in hechos if o[0] == "flatpak"])


class DeWindows(unittest.TestCase):
    """Lo que hace un programa en Wine, contado con sus nombres."""

    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.wine = object.__new__(instaladores.Wine)
        self.wine.casa, self.wine.prefijo = temporal.name, f"{temporal.name}/.wine"
        self.c = Path(self.wine.prefijo, "drive_c")
        (self.c / "users/ana/AppData/Roaming").mkdir(parents=True)
        (self.c / "windows/system32").mkdir(parents=True)
        (Path(temporal.name) / "Documentos").mkdir()
        (self.c / "users/ana/Documents").symlink_to(Path(temporal.name) / "Documentos")

    def corre(self, *args, ruta="/app/bin/wine"):
        return self.wine.traducir({"que": "ejecuta", "ruta": ruta, "args": ["wine", *args], "bien": True})

    def test_programas(self):
        (self.c / "users/ana/AppData/Roaming/Uno.exe").touch()
        self.assertEqual(self.corre(r"C:\USERS\ana\appdata\roaming\uno.EXE", "--ya")["args"], [f"{self.c}/users/ana/AppData/Roaming/Uno.exe", "--ya"])
        self.assertEqual(self.corre(r"Z:\home\ana\x.exe", "/S")["args"], ["/home/ana/x.exe", "/S"])
        self.assertEqual(self.corre("/app/bin/wine", "/home/ana/x.exe")["ruta"], "/home/ana/x.exe")
        for suyo in ((r"C:\windows\system32\services.exe",), (r"C:\windows\system32\explorer.exe", "/desktop"), ("start", "/unix", "/x.lnk"), ("msiexec", "/i", "x.msi"), ("wineboot", "-i"), ("wineserver", "-k")):
            self.assertIsNone(self.corre(*suyo), suyo)
        self.assertEqual(os.path.basename(self.corre(r"C:\windows\system32\vssadmin.exe", "delete", "shadows")["ruta"]), "vssadmin.exe")

    def test_archivos(self):
        def lee(ruta, que="lee"):
            return self.wine.traducir({"que": que, "ruta": ruta, "bien": True})
        self.assertEqual(lee(f"{self.wine.prefijo}/dosdevices/c:/users/ana/Documents/Carta.txt")["ruta"], os.path.realpath(self.wine.casa) + "/Documentos/Carta.txt")
        self.assertEqual(lee(f"{self.wine.prefijo}/dosdevices/z:/etc/passwd")["ruta"], "/etc/passwd")
        for suyo in (f"{self.wine.prefijo}/user.reg", f"{self.wine.prefijo}/reg1a2b.tmp", f"{self.wine.prefijo}/dosdevices/c:"):
            self.assertIsNone(lee(suyo, "escribe"), suyo)

    def test_registro_y_accesos(self):
        Path(self.wine.prefijo, "user.reg").write_text('WINE REGISTRY Version 2\n\n[Software\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Run] 1700000000\n"Actualizador"="C:\\\\malo.exe --ya"\n'
                                                       '\n[Software\\\\Otra Cosa] 1700000000\n"Actualizador"="C:\\\\nada.exe"\n')
        self.assertEqual(self.wine.registro(), {r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run\Actualizador": r"C:\malo.exe --ya"})
        menu = self.c / "ProgramData/Microsoft/Windows/Start Menu/Programs"
        (menu / "Startup").mkdir(parents=True)
        (menu / "Sinte").mkdir()
        for nombre in ("Sinte/Sinte.lnk", "Sinte/Desinstalar Sinte.lnk", "Startup/Sinte.lnk"):
            (menu / nombre).touch()
        self.assertEqual([os.path.relpath(x, menu) for x in self.wine.accesos()], ["Sinte/Sinte.lnk"])
        self.assertEqual([os.path.relpath(x, menu) for x in self.wine.al_inicio()], ["Startup/Sinte.lnk"])

    def test_los_instaladores_van_solos_si_no_hay_quien_les_de_clic(self):
        self.assertEqual(self.wine.orden_para("/a.exe", "windows", {"instalador": "nsis"}, solo=True), ["wine", "/a.exe", "/S"])
        self.assertEqual(self.wine.orden_para("/a.exe", "windows", {"instalador": "nsis"}), ["wine", "/a.exe"])
        self.assertEqual(self.wine.orden_para("/a.exe", "windows", {"instalador": "nsis"}, ["--otra"], solo=True), ["wine", "/a.exe", "--otra"])
        self.assertEqual(self.wine.orden_para("/a/b.msi", "msi", {}, solo=True), ["wine", "msiexec", "/i", r"Z:\a\b.msi", "/qn"])


class Juicio(unittest.TestCase):
    """Qué pensar de lo que un paquete le hace al sistema."""

    def juzgar(self, cosas=(), eventos=(), **otros):
        caso = {"programa": f"{CASA}/Descargas/x", "casa": CASA, "trampas": [], "eventos": [{"hora": 0, "bien": True, **e} for e in eventos], "arranco": True, "se_instalo": True,
                "ficha": {"tipo": "rpm"}, "instalado": {"cosas": [list(c) for c in cosas]}}
        r = reglas.juzgar({**caso, **otros})
        return r["veredicto"], [h["regla"] for h in r["hallazgos"]]

    def test_lo_que_deja(self):
        for nombre, cosas, veredicto in (
                ("nada", [], "nada-raro"), ("un servicio", [("servicio", "a.service", "/usr/bin/a")], "nada-raro"), ("su tienda", [("tienda", "/etc/yum.repos.d/a.repo", "")], "nada-raro"),
                ("la caja de Chromium", [("suid", "/opt/a/chrome-sandbox", "")], "nada-raro"), ("un programa con permisos de más", [("suid", "/usr/bin/a", "")], "sospechoso"),
                ("un certificado", [("certificado", "/etc/pki/ca-trust/source/anchors/a.pem", "")], "sospechoso"), ("sudo sin contraseña", [("sudo-libre", "/etc/sudoers.d/a", "ana ALL=(ALL) NOPASSWD: ALL")], "peligroso"),
                ("otro root", [("cuenta-raiz", "a", "/bin/bash")], "peligroso"), ("algo que no conocemos", [("inventada", "/x", "")], "nada-raro")):
            with self.subTest(nombre):
                self.assertEqual(self.juzgar(cosas)[0], veredicto)

    def test_ser_administrador_al_instalar_es_normal(self):
        como = {"que": "ejecuta", "ruta": "/usr/sbin/useradd", "args": ["useradd"], "raiz": True}
        self.assertEqual(self.juzgar(eventos=[{**como, "etapa": "instalar"}]), ("nada-raro", []))
        self.assertEqual(self.juzgar(eventos=[como])[0], "peligroso")

    def test_el_instalador_de_windows(self):
        crea, corre = {"que": "crea", "ruta": f"{CASA}/.wine/drive_c/Program Files/A/a.exe"}, {"que": "ejecuta", "ruta": f"{CASA}/.wine/drive_c/Program Files/A/a.exe", "args": ["a"]}
        self.assertEqual(self.juzgar(eventos=[crea, corre], ficha={"tipo": "windows", "instalador": "nsis"}), ("nada-raro", []))
        self.assertEqual(self.juzgar(eventos=[crea, corre], ficha={"tipo": "windows"}), ("sospechoso", ["otro-programa"]))
        self.assertEqual(self.juzgar(ficha={"tipo": "msi"}, se_instalo=False), ("nada-raro", ["solo-instalador"]))
        self.assertEqual(self.juzgar(ficha={"tipo": "windows"}, windows=[r"HKCU\…\Run\A = C:\a.exe"]), ("sospechoso", ["arranque"]))

    def test_si_no_se_pudo(self):
        self.assertEqual(self.juzgar(se_instalo=False, arranco=False), ("sin-probar", ["no-se-instalo"]))
        self.assertEqual(self.juzgar(arranco=False, no_abrio="falta libsinte.so"), ("sin-probar", ["no-abrio"]))
        self.assertEqual(self.juzgar(sin_programa=True), ("nada-raro", ["sin-programa"]))

    def test_como_instalarlo_bien(self):
        ruta = "/home/ana/Descargas/un paquete; raro.rpm"
        self.assertIn("'/home/ana/Descargas/un paquete; raro.rpm'", cuarentena.si_lo_usas("rpm", ruta, "nada-raro")["orden"])
        self.assertEqual(cuarentena.si_lo_usas("rpm", ruta, "peligroso"), {})
        self.assertEqual(cuarentena.si_lo_usas("elf", ruta, "nada-raro"), {})

    def test_la_ficha_llega_limpia(self):
        ficha = cuarentena._limpiar_ficha({"nombre": "a\x1b[2Jb\n", "ocupa": "7", "malo": "x", "guiones": [{"cuando": "antes", "texto": "uno\ndos\x07" + "x" * 9000}, "no soy un guion"]})
        self.assertEqual((ficha["nombre"], ficha["ocupa"], len(ficha["guiones"]), "malo" in ficha), ("ab", 7, 1, False))
        self.assertTrue(ficha["guiones"][0]["texto"].startswith("uno\ndosx"))
        self.assertLessEqual(len(json.dumps(ficha)), 6000)


if __name__ == "__main__":
    unittest.main()
