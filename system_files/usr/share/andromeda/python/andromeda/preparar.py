"""Preparar el estudio. Solo cambia el dispositivo que la persona elige.

La lista de complementos es un inventario, no una prueba de sonido. Nunca se
carga una biblioteca para identificarla. El MIDI solo se abre al pedir la prueba.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import os
import platform
import re
import select
import shutil
import struct
import subprocess
import time
from pathlib import Path

from . import comun, escenario, estudio, ocupado, traspaso
from .comun import t

AUDIO = {"entrada": "source", "salida": "sink"}
FORMATOS = {"VST3": ("vst3", ".vst3", "VST3_PATH"), "LV2": ("lv2", ".lv2", "LV2_PATH"),
            "CLAP": ("clap", ".clap", "CLAP_PATH"), "VST2": ("vst", ".so", "VST_PATH")}
APPS = {"fx": "Andromeda Phantom FX", "orquesta": "Orquesta Fantasma"}
FX_LITE = "https://andromedaphantom.com/fx-lite/"


class Fallo(Exception):
    pass


def consultar(*args):
    try:
        return subprocess.run(args, stdin=subprocess.DEVNULL, text=True, capture_output=True, check=True,
                              errors="replace", timeout=3, env={**os.environ, "LC_ALL": "C.UTF-8"}).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def dispositivos(tipo):
    """El nombre persistente de pactl evita elegir otro equipo si al reconectar cambió el índice."""
    clase = AUDIO[tipo]
    try:
        elementos = json.loads(consultar("pactl", "-f", "json", "list", clase + "s") or "null")
    except ValueError:
        return None
    if not isinstance(elementos, list):
        return None
    elegido = consultar("pactl", "get-default-" + clase)
    resultado = []
    for dispositivo in elementos:
        if not isinstance(dispositivo, dict):
            continue
        nombre = dispositivo.get("name")
        if not isinstance(nombre, str) or not nombre or nombre.startswith("-") or nombre.endswith(".monitor"):
            continue
        if tipo == "entrada" and dispositivo.get("monitor_of_sink") not in (None, "n/a", 4294967295):
            continue
        resultado.append({"nombre": nombre, "texto": dispositivo.get("description") or nombre,
                          "actual": elegido == nombre, "silencio": dispositivo.get("mute") is True,
                          "formato": dispositivo.get("sample_specification", "")})
    return resultado


def seleccionar(tipo, nombre):
    if tipo not in AUDIO or not any(d["nombre"] == nombre for d in dispositivos(tipo) or []):
        raise Fallo(t("La interfaz cambió. Actualiza la lista.", "The interface changed. Refresh the list."))
    if escenario.estado()["activo"] or estudio.ruta_prueba().exists() or ocupado.grabando():
        raise Fallo(t("Termina la grabación, prueba o concierto antes de cambiar de equipo.",
                      "End recording, testing or performing before changing devices."))
    clase = AUDIO[tipo]
    if (consultar("pactl", "set-default-" + clase, nombre) is None
            or consultar("pactl", "get-default-" + clase) != nombre):
        raise Fallo(t("No se pudo confirmar el cambio. Revisa Audio en Preferencias.",
                      "Could not confirm the change. Check Audio in System Settings."))
    return t("Cambio confirmado. Las apps abiertas pueden conservar su ruta anterior.",
             "Change confirmed. Open apps may keep their previous route.")


def puertos():
    texto = consultar("aseqdump", "-l")
    if texto is None:
        return None
    lista = []
    for linea in texto.splitlines():
        m = re.fullmatch(r"\s*(\d+:\d+)\s+(.+)", linea)
        if m and not m[1].startswith("0:") and not m[2].startswith("Midi Through"):
            lista.append({"id": m[1], "nombre": " · ".join(re.split(r"\s{2,}", m[2].strip(), maxsplit=1))})
    return lista


def probar_midi(puerto, segundos=8):
    """Tocar una tecla o mover un control. Reloj, mensajes de presencia y SysEx no cuentan."""
    if not any(p["id"] == puerto for p in puertos() or []):
        raise Fallo(t("Ya no encuentro ese puerto MIDI.", "That MIDI port is no longer available."))
    with subprocess.Popen(["stdbuf", "-oL", "aseqdump", "-p", puerto], env={**os.environ, "LC_ALL": "C"},
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proceso:
        try:
            fin = time.monotonic() + segundos
            resto = b""
            while (tiempo := fin - time.monotonic()) > 0 and select.select([proceso.stdout], [], [], tiempo)[0]:
                trozo = os.read(proceso.stdout.fileno(), 4096)
                if not trozo:
                    raise Fallo(t("Se cerró el puerto MIDI.", "The MIDI port closed."))
                lineas = (resto + trozo).split(b"\n")
                resto = lineas.pop()[-512:]
                for linea in lineas:
                    m = re.match(rb"\s*(\d+:\d+)\s+(Note on|Control change|Pitch bend|Program change)\s+", linea)
                    if m and m[1].decode() == puerto:
                        return t(f"Señal MIDI recibida en {puerto}.", f"MIDI signal received on {puerto}.")
        finally:
            if proceso.poll() is None:
                proceso.kill()
    raise Fallo(t("No llegó una nota ni un control en 8 s. Revisa el cable y el puerto.",
                  "No notes or controls in 8 s. Check the cable and port."))


def rutas(formato):
    nombre, _, variable = FORMATOS[formato]
    carpetas = [comun.casa() / ("." + nombre)]
    for prefijo in ("/usr/local/lib", "/usr/local/lib64", "/usr/lib", "/usr/lib64"):
        carpetas.append(Path(prefijo) / nombre)
        if formato == "VST2":
            carpetas.append(Path(prefijo) / "lxvst")
    if formato == "VST2":
        carpetas.append(comun.casa() / ".lxvst")
    if formato == "LV2":
        carpetas.extend([Path("/usr/share/lv2"), Path("/usr/local/share/lv2")])
    carpetas.extend(Path(x) for x in os.getenv(variable, "").split(":") if x.startswith("/"))
    return list(dict.fromkeys(carpetas))


def nativo(archivo):
    """Biblioteca compartida ELF de 64 bits para la máquina local. No implica compatibilidad con el host."""
    try:
        if not archivo.is_file():
            return False
        with archivo.open("rb") as f:
            cabecera = f.read(20)
        maquina = {"aarch64": 183, "x86_64": 62}.get(platform.machine())
        return (len(cabecera) == 20 and cabecera[:6] == b"\x7fELF\x02\x01" and cabecera[16:18] == b"\x03\x00"
                and int.from_bytes(cabecera[18:20], "little") == maquina)
    except OSError:
        return False


def coincide(archivo, formato):
    if formato == "LV2":
        return (archivo / "manifest.ttl").is_file() and any(nativo(f) for f in archivo.glob("*.so"))
    if formato == "VST3" and archivo.is_dir():
        contenido = archivo / "Contents" / (platform.machine() + "-linux")
        return any(nativo(f) for f in contenido.glob("*.so"))
    return nativo(archivo)


MARCA = re.compile(r"(?:^|[^a-z0-9])(?:andr[oó]meda|phantom[\W_]*fx|orquesta[\W_]*fantasma)", re.I)


def de_andromeda(archivo, carpeta, formato):
    """Pistas por nombre o fabricante, sin cargar el plugin ni leer rutas fuera del paquete."""
    if any(MARCA.search(parte) for parte in archivo.relative_to(carpeta).parts):
        return True
    if formato == "VST3" and archivo.is_dir():
        try:
            dato = archivo / "Contents/Resources/moduleinfo.json"
            if dato.is_file() and dato.resolve().is_relative_to(archivo.resolve()):
                with dato.open("rb") as f:
                    contenido = f.read(65537)
                if len(contenido) <= 65536:
                    fabricante = json.loads(contenido)["Factory Info"]["Vendor"]
                    return isinstance(fabricante, str) and bool(MARCA.search(fabricante))
        except (OSError, RuntimeError, KeyError, ValueError, TypeError):
            pass
    return False


def inventario(formato):
    carpetas = rutas(formato)
    resultado = {"tipo": formato, "personal": str(carpetas[0]), "rutas": [], "nativos": 0, "otros": 0, "revisar": [],
                 "andromeda": [], "parcial": False}
    vistos = set()
    presupuesto = 5000
    for carpeta in carpetas:
        if not carpeta.is_dir():
            continue
        resultado["rutas"].append(str(carpeta))
        pendientes = [(carpeta, 0)]
        while pendientes:
            padre, nivel = pendientes.pop()
            try:
                with os.scandir(padre) as lista:
                    for elemento in lista:
                        presupuesto -= 1
                        if presupuesto < 0:
                            resultado["parcial"] = True
                            return resultado
                        if elemento.name.lower().endswith(FORMATOS[formato][1]):
                            archivo = Path(elemento.path)
                            resuelto = archivo.resolve()
                            if resuelto in vistos:
                                continue
                            vistos.add(resuelto)
                            if coincide(archivo, formato):
                                resultado["nativos"] += 1
                                if de_andromeda(archivo, carpeta, formato):
                                    resultado["andromeda"].append(archivo.name)
                            else:
                                resultado["otros"] += 1
                                if len(resultado["revisar"]) < 6:
                                    resultado["revisar"].append(archivo.name)
                        elif elemento.is_dir(follow_symlinks=False):
                            if nivel < 2:
                                pendientes.append((elemento.path, nivel + 1))
                            else:
                                resultado["parcial"] = True
            except (OSError, RuntimeError):
                resultado["parcial"] = True
    return resultado


def configuracion():
    return comun.carpeta_config() / "preparar.json"


def archivos():
    datos = comun.leer_json(configuracion())
    return {k: v for k, v in datos.items() if k in APPS and isinstance(v, str)} if isinstance(datos, dict) else {}


def html(ruta):
    try:
        return (ruta.is_absolute() and ruta.suffix.lower() in {".html", ".htm"}
                and ruta.is_file() and ruta.resolve() == ruta)
    except (OSError, RuntimeError, ValueError):
        return False


def elegir_archivo(titulo, filtro):
    try:
        eleccion = subprocess.run(["kdialog", "--title", titulo, "--getopenfilename", str(comun.casa()), filtro],
                                  stdin=subprocess.DEVNULL, text=True, capture_output=True, timeout=300)
    except subprocess.TimeoutExpired:
        raise Fallo(t("Se agotó el tiempo de selección.", "File selection timed out.")) from None
    if eleccion.returncode or not eleccion.stdout.strip():
        return None
    return Path(eleccion.stdout.removesuffix("\n"))


def vincular(app):
    ruta = elegir_archivo(APPS[app], "*.html *.htm")
    if not ruta:
        return t("Selección cancelada.", "Selection cancelled.")
    ruta = ruta.resolve(strict=True)
    if not html(ruta):
        raise Fallo(t("Elige el archivo HTML local.", "Choose the local HTML file."))
    with comun.json_a_solas(configuracion(), archivos) as datos:
        datos[app] = str(ruta)
    return t("Vínculo guardado. Abre la app cuando quieras.", "Link saved. Open the app when you want.")


def abrir(destino):
    if destino == "lite":
        url = FX_LITE
    elif destino in APPS:
        ruta = Path(archivos().get(destino, ""))
        if not html(ruta):
            raise Fallo(t("Vuelve a elegir la aplicación HTML.", "Select the HTML app again."))
        url = ruta.as_uri()
    elif destino in FORMATOS:
        ruta = rutas(destino)[0]
        ruta.mkdir(exist_ok=True)
        url = ruta.as_uri()
    elif destino == "latencia":
        if shutil.which("konsole"):
            orden = ["konsole", "--hold", "-e"]
        elif shutil.which("ptyxis"):
            orden = ["ptyxis", "--new-window", "--", "bash", "-c",
                     'andromeda estudio latencia; echo; read -r -p "Enter"']
        else:
            raise Fallo(t("En la terminal ejecuta andromeda estudio latencia.",
                          "Run andromeda estudio latencia in a terminal."))
        if orden[0] == "konsole":
            orden.extend(["andromeda", "estudio", "latencia"])
        subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return ""
    else:
        raise Fallo(t("Destino desconocido.", "Unknown target."))
    if consultar("xdg-open", url) is None:
        raise Fallo(t("No se pudo confirmar la apertura. Revisa tu navegador o tu gestor de archivos.",
                      "Could not confirm launch. Check your browser or file manager."))
    return ""


def proyecto():
    ruta = elegir_archivo(t("Proyecto de Andromeda Engine o Godot", "Andromeda Engine or Godot project"), "project.godot")
    if not ruta:
        return {"aviso": t("Selección cancelada.", "Selection cancelled.")}
    try:
        traspaso.configurar(ruta)
    except ValueError as error:
        raise Fallo(str(error)) from error
    return {"aviso": t("Proyecto elegido también para Creación 3D.", "Project selected for 3D Creation too.")}


def final_ogg(f, serie):
    """Buscar la página de fin del mismo flujo para no copiar una exportación truncada."""
    tamano = f.seek(0, os.SEEK_END)
    f.seek(max(58, tamano - (27 + 255 + 255 * 255)))
    cola = f.read()
    pagina = cola[cola.rfind(b"OggS\x00"):]
    if len(pagina) < 28 or not (pagina[5] & 4) or pagina[14:18] != serie:
        return False
    cabecera = 27 + pagina[26]
    return 27 < cabecera < len(pagina) and cabecera + sum(pagina[27:cabecera]) == len(pagina)


def datos_wav(f):
    """Godot requiere PCM clásico. Algunos DAW escriben PCM con cabecera Extensible."""
    limite = f.seek(0, os.SEEK_END)
    f.seek(0)
    riff = f.read(12)
    if len(riff) != 12 or riff[:4] != b"RIFF" or riff[8:] != b"WAVE":
        return None
    declarado = int.from_bytes(riff[4:8], "little") + 8
    if declarado > limite:
        return None
    canales = hz = marco = 0
    for _ in range(512):
        bloque = f.read(8)
        if len(bloque) != 8:
            break
        n = int.from_bytes(bloque[4:], "little")
        fin = f.tell() + n
        if fin > declarado:
            break
        if bloque[:4] == b"fmt ":
            if n < 16 or marco:
                break
            tipo, canales, hz, _, marco, bits = struct.unpack("<HHIIHH", f.read(16))
            if tipo == 65534:
                raise ValueError(t("El editor no admite WAV Extensible. Exporta WAV PCM estándar de 16 bits u OGG Vorbis.",
                                   "The editor cannot read Extensible WAV. Export standard 16-bit PCM WAV or Ogg Vorbis."))
            if (tipo != 1 or canales not in (1, 2) or not hz or bits not in (8, 16, 24, 32)
                    or marco * 8 != canales * bits):
                break
        elif bloque[:4] == b"data":
            if marco and n and n % marco == 0:
                return {"formato": "WAV", "canales": canales, "hz": hz}
            break
        f.seek(fin + n % 2)
    return None


def validar_pista(f, extension):
    """Comprobar la cabecera de una copia, sin reproducir, decodificar ni convertir la pista."""
    if extension == ".wav":
        if dato := datos_wav(f):
            return dato
    elif extension == ".ogg":
        # Página inicial Ogg de un flujo Vorbis. Opus en el mismo contenedor queda fuera.
        inicio = f.read(58)
        if (len(inicio) == 58 and inicio[:6] == b"OggS\x00\x02" and inicio[26:35] == b"\x01\x1e\x01vorbis"
                and inicio[35:39] == bytes(4) and inicio[57] & 1):
            canales, hz = inicio[39], int.from_bytes(inicio[40:44], "little")
            if canales in (1, 2) and hz and f.read(4) == b"OggS" and final_ogg(f, inicio[14:18]):
                return {"formato": "OGG Vorbis", "canales": canales, "hz": hz}
    raise ValueError(t("Elige una pista WAV PCM u OGG Vorbis en mono o estéreo.",
                       "Choose a mono or stereo PCM WAV or Ogg Vorbis track."))


def enviar_audio(archivo=None, esperado=None):
    destino = traspaso.estado()
    if not destino["valido"] or (esperado is not None and esperado != destino["proyecto"]):
        raise Fallo(t("Actualiza y revisa el proyecto de destino.", "Refresh and check the destination project."))
    ruta = Path(archivo) if archivo is not None else elegir_archivo(t("Elegir una pista", "Choose a track"), "*.wav *.ogg *.WAV *.OGG")
    if not ruta:
        return {"aviso": t("Selección cancelada.", "Selection cancelled.")}
    if traspaso.estado()["proyecto"] != destino["proyecto"]:
        raise Fallo(t("El proyecto cambió. Actualiza y vuelve a elegir.", "Project changed. Refresh and choose again."))
    if escenario.estado()["activo"] or estudio.ruta_prueba().exists():
        raise Fallo(t("Termina la prueba o el concierto antes de enviar la pista.",
                      "Finish the sound check or performance before sending the track."))
    extension = ruta.suffix.lower()
    if extension not in (".wav", ".ogg"):
        raise Fallo(t("Elige un archivo WAV u OGG.", "Choose a WAV or OGG file."))
    try:
        copia = traspaso.publicar(ruta, "Musica", proyecto=destino["proyecto"],
                                   validar=lambda f: validar_pista(f, extension))
    except ValueError as error:
        raise Fallo(str(error)) from error
    return {**copia, "aviso": t("Pista copiada en ", "Track copied to ") + copia["recurso"]}


def estado():
    datos = archivos()
    destino = traspaso.estado()
    return {"entrada": dispositivos("entrada"), "salida": dispositivos("salida"), "midi": puertos(),
            "engine": {"proyecto": destino["proyecto"], "valido": destino["valido"]},
            "maquina": platform.machine(), "complementos": [inventario(f) for f in FORMATOS],
            "apps": [{"id": k, "nombre": n, "archivo": datos.get(k, ""), "disponible": html(Path(datos.get(k, "")))}
                     for k, n in APPS.items()]}


def ejecutar(argumentos):
    match argumentos:
        case ["estado" | "status" | "--json"]:
            return estado()
        case ["elegir" | "choose", tipo, nombre]:
            return {"aviso": seleccionar({"input": "entrada", "output": "salida"}.get(tipo, tipo), nombre)}
        case ["proyecto" | "project"]:
            return proyecto()
        case ["enviar-audio" | "send-audio", archivo]:
            return enviar_audio(archivo)
        case ["elegir-audio", esperado]:
            return enviar_audio(esperado=esperado)
        case ["midi", puerto]:
            return {"aviso": probar_midi(puerto)}
        case ["vincular" | "link", app] if app in APPS:
            return {"aviso": vincular(app)}
        case ["olvidar" | "unlink", app] if app in APPS:
            with comun.json_a_solas(configuracion(), archivos) as datos:
                datos.pop(app, None)
            return {"aviso": t("Vínculo eliminado. El archivo sigue en su lugar.", "Link removed. The file is untouched.")}
        case ["abrir" | "open", destino]:
            return {"aviso": abrir("latencia" if destino == "latency" else destino)}
    raise Fallo(t("Opción desconocida.", "Unknown option."))
