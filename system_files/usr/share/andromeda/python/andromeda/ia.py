"""El modo IA: cuánta memoria queda, qué modelo cabe, qué la ocupa y cómo devolverla.

Andromeda no trae modelos ni motores. Esto trabaja con los que instale cada quien (Ollama, llama.cpp y RamaLama), y
siempre en este equipo: solo se habla con 127.0.0.1.

  memoria     lo que el núcleo puede entregar ya (MemAvailable), sin tocar lo que necesita el escritorio
  cabe        el modelo más grande que entra, dejando lugar para el contexto
  modelos     los que ya tienes en el disco, y si caben
  cargados    los que están ocupando memoria en este momento
  pesadas     las apps abiertas que más ocupan; cerrarlas lo decide la persona, una por una
  soltar      saca los modelos de la memoria sin cerrar el programa que los usa

El peso de un modelo se dice como en las tiendas (1 GB = mil millones de bytes) y la memoria del equipo como la anuncia
quien la vende (1 GB = 2³⁰). Las cuentas se hacen en bytes.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import contextlib
import glob
import json
import os
import re
import signal
import struct
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

from . import comun
from .comun import t

GIB = 1 << 30
CONTEXTOS = (2048, 4096, 8192, 16384, 32768, 65536, 131072)
CONTEXTO = 8192                  # tokens: unas 25 páginas entre lo que le dices y lo que contesta
APARTE = GIB // 2                # las cuentas intermedias del motor, además del modelo y su contexto
POR_PARAMETROS = 0.61e9          # lo que pesan mil millones de parámetros en 4 bits (Q4_K_M)
PESADA = 200 << 20               # por debajo de esto no vale la pena ofrecer cerrarla


# ── La memoria ───────────────────────────────────────────────────────────────
def memoria(texto=None):
    """{"total", "libre", "usada", "intercambio", "intercambio_libre"} en bytes."""
    if texto is None:
        try:
            texto = Path("/proc/meminfo").read_text()
        except OSError:
            texto = ""
    dato = {m[1]: int(m[2]) * 1024 for m in re.finditer(r"(?m)^(\w+):\s+(\d+) kB", texto)}
    # Lo que una gráfica integrada acaba de soltar se lo guarda el núcleo por si se vuelve a pedir, y lo devuelve en cuanto
    # hace falta. No lo cuenta en MemAvailable: sin sumarlo, un modelo que ya salió de la memoria parecería seguir ahí.
    total, libre = dato.get("MemTotal", 0), dato.get("MemAvailable", 0) + dato.get("GPUReclaim", 0)
    return {"total": total, "libre": libre, "usada": max(0, total - libre), "intercambio": dato.get("SwapTotal", 0), "intercambio_libre": dato.get("SwapFree", 0)}


def reserva(total):
    """Lo que no se le ofrece al modelo: el escritorio también crece (otra ventana, una página con video)."""
    return int(min(4 * GIB, max(GIB, total * 0.07)))


def por_token(peso):
    """Lo que ocupa cada token del contexto en un modelo de ese peso, por arriba. En los que se midieron (de 5 a 43 GB en
    4 bits, con el contexto en 16 bits) va de 128 a 320 KiB; esto da de 163 a 426."""
    return 128 * 1024 + 7 * 1024 * peso / 1e9


def cabe(espacio, tokens=CONTEXTO):
    """El peso del modelo más grande que entra en ese espacio junto con su contexto."""
    fijo = APARTE + tokens * por_token(0)
    return max(0, int((espacio - fijo) / (1 + tokens * 7 * 1024 / 1e9)))


def pide(modelo, tokens=CONTEXTO):
    """Lo que ocupa un modelo ya cargado, con ese contexto. No se cuenta más contexto del que el modelo entiende."""
    tokens = min(tokens, modelo.get("tokens") or tokens)
    return int(modelo["peso"] + APARTE + tokens * (modelo.get("por_token") or por_token(modelo["peso"])))


def como_cabe(modelo, espacio, tokens=CONTEXTO):
    """«si», «justo» (con menos contexto) o «no»."""
    return "si" if pide(modelo, tokens) <= espacio else "justo" if pide(modelo, CONTEXTOS[0]) <= espacio else "no"


def equivale(peso):
    """«36B»: a qué tamaño de modelo, de los que se nombran por sus parámetros, corresponde ese peso en 4 bits."""
    miles = peso / POR_PARAMETROS
    return f"{miles:.0f}B" if miles >= 2 else f"{miles:.1f}B"


def en_gigas(octetos):
    """La memoria del equipo: «26.4 GB»."""
    return f"{octetos / GIB:.1f} GB"


# ── La gráfica ───────────────────────────────────────────────────────────────
def _entero(ruta):
    try:
        return int(Path(ruta).read_text().strip())
    except (OSError, ValueError):
        return 0


def _texto(ruta):
    try:
        return Path(ruta).read_text(errors="replace").strip()
    except OSError:
        return ""


DRM = "/sys/class/drm"


def tarjetas(raiz=None):
    """Las gráficas de AMD, por su carpeta en /sys. (Las de NVIDIA y las de Intel no dicen ahí su memoria.)"""
    return [Path(x).parent for x in sorted(glob.glob(f"{raiz or os.environ.get('ANDROMEDA_DRM') or DRM}/card[0-9]*/device/mem_info_vram_total"))]


def comparte(aparato):
    """¿Es la gráfica que vive dentro del procesador? Su memoria es la misma RAM, y el núcleo le deja tomar solo una parte.
    Se reconoce porque mide el voltaje del puente (vddnb), que las tarjetas no tienen."""
    return any(_texto(x) == "vddnb" for x in aparato.glob("hwmon/hwmon*/in*_label"))


def prestada(aparato):
    """La memoria del equipo que esa gráfica tiene tomada en este momento."""
    return _entero(aparato / "mem_info_gtt_used")


def grafica(raiz=None):
    """La tarjeta con más memoria para un modelo: {"tope", "libre", "comparte"}, o None."""
    mejor = None
    for aparato in tarjetas(raiz):
        propia, usada = _entero(aparato / "mem_info_vram_total"), _entero(aparato / "mem_info_vram_used")
        prestada, tomada = _entero(aparato / "mem_info_gtt_total"), _entero(aparato / "mem_info_gtt_used")
        suya = comparte(aparato)
        tope, libre = (propia + prestada, propia - usada + prestada - tomada) if suya else (propia, propia - usada)
        if mejor is None or tope > mejor["tope"]:
            mejor = {"tope": tope, "libre": max(0, libre), "comparte": suya}
    if raiz is None and Path("/proc/driver/nvidia/version").exists():
        with contextlib.suppress(OSError, ValueError, subprocess.TimeoutExpired, IndexError):
            hecho = subprocess.run(["nvidia-smi", "--query-gpu=memory.total,memory.free", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5)
            tope, libre = (int(x) << 20 for x in hecho.stdout.splitlines()[0].split(","))
            if mejor is None or tope > mejor["tope"]:
                mejor = {"tope": tope, "libre": libre, "comparte": False}
    return mejor


# ── Los modelos del disco ────────────────────────────────────────────────────
class _Corto(Exception):
    """El archivo se acabó antes de tiempo, o no es lo que dice ser."""


NUMEROS = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}


def _lee(f, formato):
    trozo = f.read(struct.calcsize("<" + formato))
    try:
        return struct.unpack("<" + formato, trozo)
    except struct.error as error:
        raise _Corto from error


def _cadena(f, tope=1 << 16):
    largo, = _lee(f, "Q")
    if largo > tope:
        raise _Corto
    return f.read(largo).decode("utf-8", "replace")


def _valor(f, tipo):
    if tipo in NUMEROS:
        return _lee(f, NUMEROS[tipo])[0]
    if tipo == 8:
        return _cadena(f, 1 << 20)
    if tipo == 9:
        de, cuantos = _lee(f, "IQ")
        if cuantos > 65536 or de == 9:
            raise _Corto
        return [_valor(f, de) for _ in range(cuantos)]
    raise _Corto


def encabezado(ruta):
    """Lo que un archivo GGUF dice de sí mismo: cuánto pide cada token del contexto y cuántos entiende. {} si no se sabe.

    Solo se leen sus primeros datos, hasta donde empieza su vocabulario. Es un archivo ajeno: lo que no cuadre se deja."""
    dato = {}
    try:
        with open(ruta, "rb") as f:
            magia, version, _, cuantos = _lee(f, "4sIQQ")
            if magia != b"GGUF" or version not in (2, 3):
                return {}
            for _ in range(min(cuantos, 4096)):
                clave = _cadena(f)
                if clave.startswith("tokenizer."):
                    break
                dato[clave.split(".", 1)[-1]] = _valor(f, _lee(f, "I")[0])
    except (OSError, _Corto):
        pass
    return _del_contexto(dato)


def _del_contexto(dato):
    def numero(clave):
        x = dato.get(clave)
        return x if isinstance(x, int) and x > 0 else 0
    capas, cabezas = numero("block_count"), numero("attention.head_count")
    ancho = numero("embedding_length") // cabezas if cabezas else 0
    por_cabeza = (numero("attention.key_length") or ancho) + (numero("attention.value_length") or ancho)
    guardan = dato.get("attention.head_count_kv", cabezas)
    guardan = sum(x for x in guardan if isinstance(x, int) and x > 0) if isinstance(guardan, list) else guardan * capas if isinstance(guardan, int) else 0
    salida = {"tokens": numero("context_length")}
    if guardan and por_cabeza:
        salida["por_token"] = guardan * por_cabeza * 2                           # en 16 bits, como sale de fábrica
        salida["ventana"] = numero("attention.sliding_window") > 0
    return {k: v for k, v in salida.items() if v}


def _ficha(nombre, peso, motor, ruta=None):
    m = {"nombre": nombre, "peso": int(peso), "motor": motor}
    dato = encabezado(ruta) if ruta else {}
    if dato.get("tokens"):
        m["tokens"] = dato["tokens"]
    if dato.get("por_token"):
        # Los que solo miran una ventana de lo último (Gemma, gpt-oss) piden bastante menos de lo que sale de la cuenta.
        m["por_token"] = min(dato["por_token"], int(por_token(peso))) if dato.get("ventana") else dato["por_token"]
    return m


def _de_ollama(casa):
    """Los de Ollama, aunque esté apagado: sus listas están en el disco."""
    lugares = [os.environ.get("OLLAMA_MODELS", ""), casa / ".ollama/models", casa / ".local/share/containers/storage/volumes/ollama/_data/models",
               "/usr/share/ollama/.ollama/models", "/var/lib/ollama/models"]
    salida = []
    for base in (Path(x) for x in lugares if x):
        try:
            listas = [x for x in (base / "manifests").glob("*/*/*/*") if x.is_file()][:200]
        except OSError:
            continue
        for lista in listas:
            datos = comun.leer_json(lista)
            capa = next((c for c in (datos or {}).get("layers") or [] if str(c.get("mediaType", "")).endswith("image.model")), None) if isinstance(datos, dict) else None
            if not capa or not isinstance(capa.get("size"), int):
                continue
            _, dueno, modelo, etiqueta = lista.parts[-4:]
            nombre = f"{modelo}:{etiqueta}" if dueno == "library" else f"{dueno}/{modelo}:{etiqueta}"
            salida.append(_ficha(nombre, capa["size"], "Ollama", base / "blobs" / str(capa.get("digest", "")).replace(":", "-")))
    return salida


PARTE = re.compile(r"-(\d{5})-of-(\d{5})$")


def _de_archivos(casa):
    """Los archivos GGUF sueltos: los de llama.cpp, los de Hugging Face, los de RamaLama y los de LM Studio."""
    lugares = ((".cache/llama.cpp", "llama.cpp"), (".cache/huggingface/hub", "llama.cpp"), (".local/share/ramalama", "RamaLama"), (".lmstudio/models", "llama.cpp"),
               ("models", "llama.cpp"), ("Modelos", "llama.cpp"))
    salida, vistos = {}, set()
    for lugar, motor in lugares:
        for ruta in _ggufs(casa / lugar):
            try:
                quien = os.stat(ruta)
            except OSError:
                continue
            nombre = ruta.name[:-5]
            if (quien.st_dev, quien.st_ino) in vistos or "mmproj" in nombre.lower():     # los ojos de un modelo no son un modelo
                continue
            vistos.add((quien.st_dev, quien.st_ino))
            parte = PARTE.search(nombre)
            entero = PARTE.sub("", nombre)
            clave = (ruta.parent, entero)
            if clave in salida:                                                          # viene en varios pedazos: es uno solo
                salida[clave]["peso"] += quien.st_size
            elif not parte or parte[1] == "00001":
                salida[clave] = _ficha(entero, quien.st_size, motor, ruta)
            else:
                salida[clave] = {"nombre": entero, "peso": quien.st_size, "motor": motor}
    return list(salida.values())


def _ggufs(base, tope=400):
    """Los .gguf de una carpeta, sin perderse en ella."""
    hallados = []
    for carpeta, dentro, archivos in os.walk(base):
        if len(Path(carpeta).relative_to(base).parts) > 7:
            dentro.clear()
        dentro.sort()
        hallados += [Path(carpeta, x) for x in sorted(archivos) if x.lower().endswith(".gguf")]
        if len(hallados) >= tope:
            break
    return hallados[:tope]


def modelos(casa=None):
    """Los modelos que ya están en este equipo, del más chico al más grande."""
    casa = Path(casa) if casa else comun.casa()
    unicos = {}
    for m in _de_ollama(casa) + _de_archivos(casa):
        unicos.setdefault((m["motor"], m["nombre"]), m)
    return sorted((m for m in unicos.values() if m["peso"] > 1 << 20), key=lambda m: (m["peso"], m["nombre"]))


# ── Los motores encendidos ───────────────────────────────────────────────────
def _pedir(url, cuerpo=None, espera=2.0):
    """Le pregunta a un motor de este equipo. None si no contesta."""
    if urlsplit(url).hostname not in ("127.0.0.1", "localhost", "::1"):
        return None
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with abridor.open(urllib.request.Request(url, datos, {"Content-Type": "application/json"}), timeout=espera) as r:
            return json.loads(r.read(4 << 20) or b"{}")
    except (OSError, ValueError):
        return None


def _de_ollama_encendido():
    """La dirección de Ollama en este equipo. Si la persona le cambió el puerto, el suyo."""
    pedido = os.environ.get("OLLAMA_HOST", "")
    puerto = re.search(r":(\d+)/?$", pedido)
    return f"http://127.0.0.1:{puerto[1] if puerto else 11434}"


PUERTOS = (9931, 8080)           # llama-server: el de fábrica de ahora y el de antes


def servidores(raiz="/proc"):
    """Los llama-server abiertos, sueltos o dentro de un contenedor: [{"pid", "puertos", "contenedor", "modelo"}]"""
    salida = []
    for carpeta in Path(raiz).iterdir():
        if not carpeta.name.isdigit():
            continue
        try:
            orden = (carpeta / "cmdline").read_bytes().decode("utf-8", "replace").split("\0")
            programa = orden[0].rsplit("/", 1)[-1]
            if programa != "llama-server" and not (programa == "llama" and "serve" in orden[1:3]):
                continue
            grupo = (carpeta / "cgroup").read_text()
        except (OSError, IndexError):
            continue
        dato = {}
        for i, x in enumerate(orden):
            for clave, nombres in (("puerto", ("--port",)), ("modelo", ("--alias", "-a", "--model", "-m", "--hf-repo", "-hf"))):
                for nombre in nombres:
                    if x == nombre and i + 1 < len(orden):
                        dato.setdefault(clave, orden[i + 1])
                    elif nombre.startswith("--") and x.startswith(nombre + "="):
                        dato.setdefault(clave, x.split("=", 1)[1])
        puerto = dato.get("puerto", "")
        contenedor = re.search(r"libpod-([0-9a-f]{12,64})", grupo)
        salida.append({"pid": int(carpeta.name), "puertos": [int(puerto)] if puerto.isdigit() else list(PUERTOS),
                       "contenedor": contenedor[1] if contenedor else "", "modelo": dato.get("modelo", "").rstrip("/").rsplit("/", 1)[-1].removesuffix(".gguf")})
    return sorted(salida, key=lambda s: s["pid"])


def en_memoria(pid, raiz="/proc"):
    """Lo que devolvería un programa al cerrarse: lo suyo, y lo que tenga en la gráfica. El archivo del modelo, si solo lo
    está leyendo del disco, no cuenta: el núcleo lo suelta cuando hace falta."""
    suma = 0
    with contextlib.suppress(OSError):
        for m in re.finditer(r"(?m)^Pss_(?:Anon|Shmem):\s+(\d+) kB", Path(raiz, str(pid), "smaps_rollup").read_text()):
            suma += int(m[1]) * 1024
    return suma + sum(en_la_grafica([pid], raiz).values())


def en_la_grafica(pids, raiz="/proc", lugares=("vram", "gtt")):
    """{pid: bytes} de lo que cada programa tiene en la gráfica, según el núcleo. Cada cliente se cuenta una vez.
    «vram» es la memoria propia de la tarjeta (o la que aparta el BIOS) y «gtt», la que toma de la del equipo."""
    vistos, suma = set(), {}
    for pid in pids:
        for ruta in glob.glob(f"{raiz}/{pid}/fdinfo/*"):
            texto = _texto(ruta)
            cliente = re.search(r"(?m)^drm-client-id:\s*(\d+)", texto)
            if not cliente:
                continue
            aparato = re.search(r"(?m)^drm-pdev:\s*(\S+)", texto)
            if (clave := (aparato[1] if aparato else "", cliente[1])) in vistos:
                continue
            vistos.add(clave)
            for lugar in lugares:
                m = re.search(rf"(?m)^drm-(?:resident|memory)-{lugar}:\s*(\d+)(?: (KiB|MiB))?", texto)
                if m:
                    suma[pid] = suma.get(pid, 0) + int(m[1]) * {"MiB": 1 << 20, "KiB": 1024, None: 1}[m[2]]
    return suma


def cargados(raiz="/proc"):
    """Los modelos que están ocupando memoria: [{"nombre", "motor", "bytes", "suelta", …}].

    «suelta» es si el motor sabe sacarlo de la memoria y seguir abierto. Un llama-server de un solo modelo (y uno de
    RamaLama, que es eso en un contenedor) no sabe: hay que cerrarlo, y eso lo decide la persona."""
    salida = []
    base = _de_ollama_encendido()
    for m in (_pedir(f"{base}/api/ps") or {}).get("models") or []:
        if m.get("name"):
            salida.append({"nombre": m["name"], "motor": "Ollama", "bytes": int(m.get("size") or 0), "suelta": True, "donde": base})
    abiertos = servidores(raiz)
    pids = {s["pid"] for s in abiertos}
    for s in abiertos:
        lista = donde = None
        for puerto in s["puertos"]:
            donde = f"http://127.0.0.1:{puerto}"
            if (lista := _pedir(f"{donde}/models")) is not None:
                break
        filas = [f for f in (lista or {}).get("data") or [] if isinstance(f, dict) and f.get("id")]
        estados = [f for f in filas if isinstance(f.get("status"), dict)]
        if estados:                                                      # reparte a otros: cada modelo es un hijo suyo
            for f in estados:
                if f["status"].get("value") in ("loaded", "loading"):
                    salida.append({"nombre": f["id"], "motor": "llama.cpp", "bytes": 0, "suelta": True, "donde": donde, "pid": s["pid"]})
            continue
        if _padre(s["pid"], raiz) in pids:                               # ese hijo: ya se contó con su padre
            continue
        nombre = s["modelo"] or (filas[0]["id"].rstrip("/").rsplit("/", 1)[-1] if filas else "llama-server")
        salida.append({"nombre": nombre, "motor": "RamaLama" if s["contenedor"] else "llama.cpp", "bytes": en_memoria(s["pid"], raiz), "suelta": False, "pid": s["pid"]})
    return salida


def _padre(pid, raiz="/proc"):
    m = re.search(r"(?m)^PPid:\s+(\d+)", _texto(f"{raiz}/{pid}/status"))
    return int(m[1]) if m else 0


def soltar(lista=None):
    """Saca los modelos de la memoria sin cerrar nada. → (los que soltó, los que siguen porque habría que cerrarlos).

    A Ollama se le pide como dice su manual: el modelo, sin pregunta y con keep_alive en 0. Si está contestando algo,
    lo suelta al terminar. Un llama-server que reparte varios modelos tiene su propia orden (/models/unload)."""
    solto, quedan = [], []
    for m in cargados() if lista is None else lista:
        hecho = None
        if m["suelta"] and m["motor"] == "Ollama":
            hecho = _pedir(f"{m['donde']}/api/generate", {"model": m["nombre"], "keep_alive": 0}, 6)
        elif m["suelta"]:
            hecho = _pedir(f"{m['donde']}/models/unload", {"model": m["nombre"]}, 6)
        (solto if hecho is not None and not hecho.get("error") else quedan).append(m)
    return solto, quedan


def cerrar_servidor(pid):
    """Cierra un llama-server por las buenas (la persona ya dijo que sí). Solo si de verdad es uno de ellos y es suyo."""
    if not any(s["pid"] == int(pid) for s in servidores()):
        return False
    try:
        os.kill(int(pid), signal.SIGTERM)
    except OSError:
        return False
    return True


# ── Las apps abiertas ────────────────────────────────────────────────────────
def _grupos():
    uid = os.getuid()
    return Path(os.environ.get("ANDROMEDA_GRUPOS") or f"/sys/fs/cgroup/user.slice/user-{uid}.slice/user@{uid}.service/app.slice")


def unidad_de(pid, raiz="/proc"):
    """La unidad de systemd en que corre un programa: cada app abierta tiene la suya."""
    m = re.search(r"/app\.slice/(app-[^/\n]+)", _texto(f"{raiz}/{pid}/cgroup"))
    return m[1] if m else ""


def id_de_unidad(unidad):
    """«app-org.kde.konsole-1234.scope» → «org.kde.konsole»; «app-steam@autostart.service» → «steam»."""
    s = re.sub(r"\\x([0-9a-f]{2})", lambda m: chr(int(m[1], 16)), unidad.rsplit(".", 1)[0].removeprefix("app-"))
    s = s.split("@", 1)[0] if unidad.endswith(".service") else s.rsplit("-", 1)[0]
    return re.sub(r"^(gnome|flatpak|glib|KDE|dbus)-(?=.)", "", s)


def ocupa_unidad(unidad):
    """Lo que devolvería esa app al cerrarse, según el núcleo, con lo que tenga en la gráfica."""
    base = _grupos() / unidad
    dato = dict(re.findall(r"(?m)^(anon|shmem) (\d+)$", _texto(base / "memory.stat")))
    pids = [x for ruta in glob.glob(f"{glob.escape(str(base))}/**/cgroup.procs", recursive=True) for x in _texto(ruta).split()]
    return sum(int(x) for x in dato.values()) + sum(en_la_grafica(pids).values())


def pesadas(tope=6):
    """Las apps abiertas que más memoria ocupan: [{"clave", "nombre", "icono", "bytes", "ventanas"}], de la que más.

    Solo salen las que se pueden cerrar por las buenas: las que tienen ventanas (se les pide que las cierren, y si hay algo
    sin guardar, preguntan) y Steam, que tiene su propia orden."""
    from . import constelaciones, ventanas
    try:
        lista = ventanas.Ventanas().lista()
    except Exception as error:                               # sin escritorio a la mano (por ejemplo, desde otra terminal)
        print("sin ventanas:", error, file=sys.stderr)
        lista = []
    menu, grupos = constelaciones.Menu(), {}
    for v in lista:
        unidad = unidad_de(v["pid"])
        if not unidad or "andromeda" in unidad or str(v["app"]).startswith("org.andromeda"):
            continue
        g = grupos.setdefault(unidad, {"clave": unidad, "ventanas": [], "de": v})
        g["ventanas"].append(v["id"])
    for ruta in _grupos().glob("app-steam*"):
        grupos.setdefault(ruta.name, {"clave": ruta.name, "ventanas": [], "de": {"app": "steam"}})
    salida = []
    for unidad, g in grupos.items():
        ident = id_de_unidad(unidad)
        app = menu.apps.get(ident) or menu.de(g["de"]) or {}
        octetos = ocupa_unidad(unidad)
        if octetos >= PESADA:
            salida.append({"clave": unidad, "nombre": app.get("nombre") or ident.rsplit(".", 1)[-1].capitalize(), "icono": app.get("icono") or "application-x-executable",
                           "bytes": octetos, "ventanas": len(g["ventanas"])})
    return sorted(salida, key=lambda a: -a["bytes"])[:tope]


def cerrar_app(clave):
    """Le pide a una app que se cierre. Devuelve cuántas ventanas se lo pidieron (Steam cuenta como una)."""
    if id_de_unidad(clave) == "steam":
        with contextlib.suppress(OSError):
            subprocess.Popen(["steam", "-shutdown"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return 1
        return 0
    from . import ventanas
    ojo = ventanas.Ventanas()
    return len(ojo.cerrar([v["id"] for v in ojo.lista() if unidad_de(v["pid"]) == clave]))


# ── Todo junto ───────────────────────────────────────────────────────────────
def ruta_config():
    return comun.carpeta_config() / "modos.json"


def contexto():
    dato = comun.leer_json(ruta_config())
    tokens = dato.get("contexto") if isinstance(dato, dict) else None
    return tokens if tokens in CONTEXTOS else CONTEXTO


def guardar_contexto(tokens):
    dato = comun.leer_json(ruta_config())
    comun.escribir_json(ruta_config(), {**(dato if isinstance(dato, dict) else {}), "contexto": tokens})


def cuentas(tokens=None, *, con_apps=False):
    """Todo lo que enseña la ventana y dice la terminal."""
    tokens = tokens or contexto()
    with ThreadPoolExecutor(3) as a_la_vez:
        van = [a_la_vez.submit(x) for x in (cargados, modelos, grafica)]
        puestos, tiene, tarjeta = (x.result() for x in van)
    m = memoria()
    aparta = reserva(m["total"])
    # Lo que ya ocupa un modelo se puede cambiar por otro: también es lugar.
    espacio = max(0, m["libre"] + sum(x["bytes"] for x in puestos) - aparta)
    if tarjeta and not tarjeta["comparte"]:
        espacio += tarjeta["libre"]                              # una tarjeta con memoria propia se suma a la del equipo
    tope = cabe(espacio, tokens)
    for x in tiene:
        x["cabe"] = como_cabe(x, espacio, tokens)
        x["grafica"] = bool(tarjeta) and pide(x, tokens) <= tarjeta["tope"]
    salida = {"memoria": m, "reserva": aparta, "contexto": tokens, "espacio": espacio, "tope": tope, "equivale": equivale(tope), "grafica": tarjeta, "cargados": puestos, "modelos": tiene}
    if tarjeta and tarjeta["comparte"]:
        from . import grafica as ajuste
        salida["ajuste"] = ajuste.estado()                       # su tope se puede subir: ver grafica.py
    if con_apps:
        salida["apps"] = pesadas()
    return salida


def dice(c):
    """La frase de siempre: cuánto queda y qué cabe."""
    if c["tope"] < 0.4e9:
        return t(f"Quedan {en_gigas(c['memoria']['libre'])} libres: no alcanza para un modelo. Cierra algo.", f"{en_gigas(c['memoria']['libre'])} free: not enough for a model. Close something.")
    return t(f"Quedan {en_gigas(c['memoria']['libre'])} libres: cabe un modelo de hasta {c['tope'] / 1e9:.0f} GB (como un {c['equivale']} en 4 bits), con {c['contexto'] // 1024} mil tokens de contexto.",
             f"{en_gigas(c['memoria']['libre'])} free: a model of up to {c['tope'] / 1e9:.0f} GB fits (like a {c['equivale']} in 4 bits), with {c['contexto'] // 1024}k tokens of context.")
