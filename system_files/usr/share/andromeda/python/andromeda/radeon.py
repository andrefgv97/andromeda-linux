"""Radeon 780M. Telemetría de amdgpu y solicitud reversible de rendimiento.

No escribe en sysfs. El controlador y el firmware siguen decidiendo los
relojes. Los picos FP32 son aritméticos y nunca se presentan como mediciones.

SPDX-License-Identifier: GPL-2.0-or-later
"""
import contextlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

from . import comun, modo, ocupado
from .comun import t

DRM = Path("/sys/class/drm")
FUENTES = Path("/sys/class/power_supply")
IDS = Path("/usr/share/libdrm/amdgpu.ids")
CPU = Path("/proc/cpuinfo")
H255 = re.compile(r"\bRyzen\s+7\s+(?:H\s*)?255\b", re.I)
SERVICIO = "andromeda-radeon.service"
ENERGIA = "org.freedesktop.UPower.PowerProfiles"
OBJETO = "/org/freedesktop/UPower/PowerProfiles"
BENCH = "/usr/libexec/andromeda-fp32"
MOTIVOS = {
    "ausente": ("No se detectó una Radeon 780M con amdgpu", "No Radeon 780M detected with amdgpu"),
    "equilibrio": ("El modo Equilibrio gestiona la energía", "Balance mode manages power"),
    "apagado": ("Perfil automático desactivado", "Automatic profile off"),
    "espera": ("En espera de carga gráfica sostenida", "Waiting for sustained GPU load"),
    "activo": ("Perfil de rendimiento activo", "Performance profile active"),
    "audio": ("Prioridad para grabación y escenario", "Recording and stage take priority"),
    "eco": ("Se respeta el modo de ahorro", "Power saving takes priority"),
    "bateria": ("En batería", "On battery"),
    "calor": ("Pausa por temperatura", "Cooling down"),
    "datos": ("Falta telemetría de carga o temperatura", "Load or temperature data unavailable"),
    "perfil": ("El sistema no concedió el perfil de rendimiento", "Performance profile unavailable"),
    "manual": ("Se respeta el cambio manual de perfil", "Keeping your manual choice"),
    "sesion": ("Monitor de sesión inactivo", "Session monitor is inactive"),
    "ocupada": ("Cierra otras cargas gráficas antes de medir", "Stop other GPU workloads before measuring"),
}


def leer(archivo):
    try:
        return archivo.read_text(errors="replace").strip()
    except OSError:
        return ""


def numero(archivo, maximo=2**63):
    valor = leer(archivo)
    if valor.isdecimal() and len(valor) < 21 and int(valor) <= maximo:
        return int(valor)
    return None


def procesador():
    m = re.search(r"^model name\s*:\s*(.+)$", leer(CPU), re.M)
    return m[1] if m else ""


def detectar(cpu):
    """El mismo PCI ID puede ser una 740M. Se contrasta con CPU o revisión."""
    candidatas = []
    for dev in DRM.glob("card[0-9]*/device"):
        if not re.fullmatch("card[0-9]+", dev.parent.name) or leer(dev / "vendor").lower() != "0x1002":
            continue
        parametros = dict(l.split("=", 1) for l in leer(dev / "uevent").splitlines() if "=" in l)
        if parametros.get("DRIVER") != "amdgpu":
            continue
        pci = parametros.get("PCI_SLOT_NAME", "")
        if not re.fullmatch(r"[0-9a-f]{4}:[0-9a-f]{2}:[01][0-9a-f]\.[0-7]", pci):
            continue
        ident = leer(dev / "device").lower().removeprefix("0x")
        rev = leer(dev / "revision").lower().removeprefix("0x")
        if not re.fullmatch(r"[0-9a-f]{4}", ident) or not re.fullmatch(r"[0-9a-f]{2}", rev):
            continue
        nombre = re.search(rf"^{ident},\s*{rev},\s*(.+)$", leer(IDS), re.M | re.I)
        marca = nombre[1] if nombre else leer(dev / "product_name")
        if re.search(r"\b(?:740M|760M|880M|890M)\b", marca, re.I):
            continue
        if re.search(r"\b780M\b", marca, re.I) or (ident == "15bf" and H255.search(cpu)):
            candidatas.append((dev, pci))
    return candidatas[0] if len(candidatas) == 1 else (None, "")


def limites(cpu):
    # 12 CU × 128 FLOP por ciclo con FMA. VOPD puede duplicarlo si el
    # compilador y el trabajo permiten emparejar instrucciones independientes.
    if not H255.search(cpu):
        return None, None
    return tuple(round(12 * 2600 * factor / 1_000_000, 3) for factor in (128, 256))


def sensores(dev):
    hw = next((p for p in (dev / "hwmon").glob("hwmon*") if leer(p / "name") == "amdgpu"), None)
    temp, mhz = None, None
    if hw:
        valores = [numero(p, 150000) for p in hw.glob("temp*_input")]
        temp = max((x for x in valores if x), default=0) / 1000 or None
        hz = numero(hw / "freq1_input", 6_000_000_000)
        if hz:
            mhz = round(hz / 1e6)
    if not mhz:
        reloj = re.search(r"^\s*\d+:\s*(\d+)\s*MHz\s+\*", leer(dev / "pp_dpm_sclk"), re.I | re.M)
        mhz = int(reloj[1]) if reloj else None
    return {"uso": numero(dev / "gpu_busy_percent", 100), "mhz": mhz, "temperatura": temp,
            "gtt_usada": numero(dev / "mem_info_gtt_used"), "gtt_total": numero(dev / "mem_info_gtt_total")}


def controles(dev):
    # La presencia de estos datos no garantiza permiso de escritura ni OC.
    campos = leer(dev / "pp_od_clk_voltage")
    rango = re.search(r"^\s*(?:SCLK|GFXCLK):\s*(\d+)\s*Mhz\s+(\d+)\s*Mhz", campos, re.M | re.I)
    return {"dpm": leer(dev / "power_dpm_force_performance_level") or None,
            "overdrive_visible": bool(campos), "rango_mhz": [int(x) for x in rango.groups()] if rango else None,
            "escrituras": False}


def bateria():
    for f in FUENTES.glob("*"):
        if leer(f / "type") == "Battery" and leer(f / "scope") != "Device" and leer(f / "status") == "Discharging":
            return True
    return False


def protegido():
    sesion = comun.carpeta_sesion()
    return (modo.actual() == "estudio" or (sesion / "escenario.json").exists() or
            any((sesion.parent / f"andromeda-{m}" / "activo").exists() for m in ("escenario", "estudio")))


def grabando():
    # Si el servidor no contesta, tampoco se inicia una prueba intensiva.
    try:
        nodos = json.loads(subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=2, check=True).stdout)
        return not isinstance(nodos, list) or ocupado.grabando(nodos)
    except (OSError, ValueError, subprocess.SubprocessError):
        return True


def impedimento(d, caliente=False):
    if protegido():
        return "audio"
    if modo.actual() == "equilibrio":
        return "equilibrio"
    if modo.actual() == "eco":
        return "eco"
    if bateria():
        return "bateria"
    if d["temperatura"] is None or d["uso"] is None:
        return "datos"
    if d["temperatura"] >= (75 if caliente else 85):
        return "calor"
    return ""


class Demanda:
    """Tres lecturas altas para pedir potencia, cinco bajas para devolverla."""
    def __init__(self):
        self.arriba = self.abajo = 0
        self.quiere = False
        self.caliente = False

    def paso(self, uso, bloqueo=""):
        self.caliente = bloqueo == "calor"
        if bloqueo or uso is None:
            self.arriba = self.abajo = 0
            self.quiere = False
            return False
        self.arriba = self.arriba + 1 if uso >= 70 else 0
        self.abajo = self.abajo + 1 if uso <= 35 else 0
        if self.arriba >= 3:
            self.quiere = True
        elif self.abajo >= 5:
            self.quiere = False
        return self.quiere


class Perfil:
    """Préstamo por D-Bus. La conexión privada se cierra incluso si se mata el proceso."""
    def __init__(self, motivo="Radeon 780M", app="andromeda-radeon"):
        self.motivo, self.app = motivo, app
        self.bus = None
        self.ficha = None
        self.manual = False

    def soltar(self):
        if self.bus is not None:
            with contextlib.suppress(Exception):
                self.bus.close()
        self.bus = self.ficha = None

    def poner(self):
        if self.manual:
            return "manual"
        try:
            import dbus
            if not self.bus:
                self.bus = dbus.SystemBus(private=True)
            obj = self.bus.get_object(ENERGIA, OBJETO, introspect=False)
            props = dbus.Interface(obj, "org.freedesktop.DBus.Properties")
            perfil = str(props.Get(ENERGIA, "ActiveProfile", timeout=2))
            if perfil == "performance":
                return "activo"
            if self.ficha is not None:
                self.soltar()
                self.manual = True
                return "manual"
            if perfil == "power-saver":
                return "eco"
            servicio = dbus.Interface(obj, ENERGIA)
            self.ficha = servicio.HoldProfile("performance", self.motivo, self.app, timeout=3)
            if str(props.Get(ENERGIA, "ActiveProfile", timeout=2)) == "performance":
                return "activo"
        except (ImportError, OSError, RuntimeError):
            pass
        except Exception as error:
            if not type(error).__module__.startswith("dbus"):
                raise
        self.soltar()
        return "perfil"


def ajustes():
    return comun.carpeta_config() / "radeon.json"


def automatico():
    a = comun.leer_json(ajustes())
    return not isinstance(a, dict) or a.get("auto") is not False


def registro():
    return comun.carpeta_sesion() / "radeon.json"


def vigilar():
    dev, _ = detectar(procesador())
    if not dev:
        return
    politica, perfil = Demanda(), Perfil()
    try:
        while automatico():
            d = sensores(dev)
            motivo = impedimento(d, politica.caliente)
            if politica.paso(d["uso"], motivo):
                if grabando():
                    politica.paso(None, "audio")
                    motivo = "audio"
                    perfil.soltar()
                else:
                    motivo = perfil.poner()
            else:
                perfil.soltar()
                if politica.abajo >= 5:
                    perfil.manual = False
            comun.escribir_json(registro(), {"motivo": motivo or "espera", "cuando": time.monotonic()})
            time.sleep(2)
    finally:
        perfil.soltar()
        registro().unlink(missing_ok=True)


def estado():
    cpu = procesador()
    dev, pci = detectar(cpu)
    auto = automatico()
    d = {"cpu": cpu, "compatible": bool(dev), "pci": pci, "modelo": "Radeon 780M" if dev else "",
         "uso": None, "mhz": None, "temperatura": None, "simple": None, "doble": None,
         "gtt_total": None, "gtt_usada": None, "automatico": bool(dev and auto), "prueba": None}
    motivo = "ausente"
    if dev:
        d.update(sensores(dev))
        d["controles"] = controles(dev)
        d["simple"], d["doble"] = limites(cpu)
        aviso = comun.leer_json(registro())
        motivo = "sesion"
        if isinstance(aviso, dict) and isinstance(aviso.get("cuando"), (float, int)) and 0 <= time.monotonic() - aviso["cuando"] < 12:
            motivo = aviso.get("motivo", "sesion")
            if not isinstance(motivo, str):
                motivo = "sesion"
        if not auto:
            motivo = "apagado"
        anterior = comun.leer_json(comun.carpeta_estado() / "radeon-prueba.json")
        if (verificar_resultado(anterior) and anterior.get("cpu") == cpu
                and anterior.get("pci") == pci and anterior.get("pci_bus") == pci):
            d["prueba"] = anterior
    return {**d, "activo": motivo == "activo", "motivo": t(*MOTIVOS.get(motivo, MOTIVOS["sesion"]))}


def entorno(d, tipo, base):
    """Cambios únicamente en el proceso hijo. Respeta las preferencias explícitas."""
    env = dict(base)
    if d["compatible"]:
        env.setdefault("DRI_PRIME", "pci-" + re.sub(r"[:.]", "_", d["pci"]))
        if tipo in ("juegos", "3d") and shutil.disk_usage(comun.casa()).free > 16 * 2**30:
            env.setdefault("MESA_SHADER_CACHE_MAX_SIZE", "4G" if tipo == "juegos" else "2G")
    return env


def verificar_resultado(r):
    return (isinstance(r, dict) and r.get("ok") is True and r.get("verificado") is True and
            all(type(r.get(k)) in (float, int) and 0 < r[k] < 1e12 and math.isfinite(r[k])
                for k in ("tflops", "mediana_ms")))


def probar(d):
    def fallo(es, en):
        return {"ok": False, "error": t(es, en)}
    if not d["compatible"]:
        return fallo(*MOTIVOS["ausente"])
    bloqueo = impedimento(d) or ("audio" if grabando() else "ocupada" if d["uso"] > 35 else "")
    if bloqueo:
        return fallo(*MOTIVOS[bloqueo])
    perfil = Perfil()
    try:
        modo_prueba = perfil.poner() if d["automatico"] else "apagado"
        with subprocess.Popen([BENCH, "--json"], stdout=subprocess.PIPE, text=True,
                              env={**entorno(d, "prueba", os.environ), "ANDROMEDA_PCI": d["pci"]}) as proceso:
            limite = time.monotonic() + 45
            while True:
                try:
                    texto, _ = proceso.communicate(timeout=0.5)
                    break
                except subprocess.TimeoutExpired:
                    dev, pci = detectar(d["cpu"])
                    motivo = impedimento(sensores(dev)) if dev and pci == d["pci"] else "ausente"
                    if motivo or time.monotonic() >= limite or grabando():
                        proceso.kill()
                        proceso.wait()
                        if motivo:
                            return fallo(*MOTIVOS[motivo])
                        return fallo("Prueba interrumpida o sin respuesta", "Test interrupted or timed out")
        r = json.loads(texto)
        if proceso.returncode or not verificar_resultado(r) or r.get("pci_bus") != d["pci"]:
            return fallo("Vulkan no pudo validar la medición", "Vulkan could not validate the measurement")
        r.update(cpu=d["cpu"], pci=d["pci"], cuando=int(time.time()), perfil=modo_prueba)
        comun.escribir_json(comun.carpeta_estado() / "radeon-prueba.json", r)
        return r
    except (OSError, ValueError, subprocess.SubprocessError):
        return fallo("Medición Vulkan no disponible", "Vulkan measurement unavailable")
    finally:
        perfil.soltar()
