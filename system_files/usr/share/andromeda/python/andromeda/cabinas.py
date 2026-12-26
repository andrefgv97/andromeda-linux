"""Cabinas: lo que comparten el comando, el servicio de cada cabina y la conexión de los agentes.

Una cabina es un escritorio propio para un agente: su KWin sin pantalla, con su ratón, su
teclado y su foco; su carpeta personal; y, de tus archivos, solo las carpetas que le
compartas.

    ~/.local/share/andromeda/cabinas/NOMBRE/cabina.json   cómo es
                                           /casa          su carpeta personal
                                           /antes         tus carpetas compartidas, como estaban
                                           /tomas         las copias en las que trabaja (ver tomas.py)
                                           /comandos.jsonl  lo que se corrió en su terminal
    ~/.cache/andromeda/cabinas/NOMBRE/herramientas        los programas que se instaló el agente
                                     /tmp                 sus archivos temporales
    $XDG_RUNTIME_DIR/andromeda/cabinas/NOMBRE/            sus enchufes mientras está abierta

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import filecmp
import json
import os
import re
import shutil
import socket
import stat
import subprocess
import time
import unicodedata
from pathlib import Path
from urllib.parse import quote

from . import comun
from .comun import t

COLORES = ("violeta", "cian", "rosa", "ambar", "verde", "coral")
CASA_DENTRO = "/home/cabina"
TOPE_ANTES = 2_000_000_000       # sin copias instantáneas (btrfs), hasta aquí se guarda el «antes»


class Fallo(Exception):
    def __init__(self, es, en, clave="otro"):
        super().__init__(t(es, en))
        self.clave = clave


def carpeta(nombre=""):
    return comun.carpeta_datos() / "cabinas" / nombre


def taller(nombre):
    """Lo que se puede volver a hacer (sus herramientas y sus archivos temporales): va con los cachés, fuera de las copias."""
    return comun.carpeta_cache() / "cabinas" / nombre


def sesion(nombre):
    return comun.carpeta_sesion() / "cabinas" / nombre


def unidad(nombre):
    return f"andromeda-cabina@{nombre}.service"


def ambito(nombre):
    """El grupo de procesos de las apps: es lo que se congela al hacer pausa."""
    return f"andromeda-cabina-{nombre}-apps.scope"


def nombre_seguro(texto):
    """«Mezcla de Órbita» → «mezcla-de-orbita»: sirve para carpetas, servicios y enchufes."""
    llano = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", llano).strip("-")[:24].strip("-")


def leer(nombre):
    datos = comun.leer_json(carpeta(nombre) / "cabina.json") if nombre == nombre_seguro(nombre) and nombre else None
    return datos if isinstance(datos, dict) else None


def existe(nombre):
    conf = leer(nombre)
    if not conf:
        raise Fallo(f"No hay una cabina que se llame «{nombre}».", f"There is no booth called “{nombre}”.", "no-existe")
    return conf


def guardar(conf):
    comun.escribir_json(carpeta(conf["nombre"]) / "cabina.json", conf)


def todas():
    base = carpeta()
    return [c for c in (leer(d.name) for d in sorted(base.iterdir())) if c] if base.is_dir() else []


def puede_compartirse(ruta):
    """Solo carpetas concretas: nunca la personal entera ni donde viven llaves y ajustes."""
    real = Path(os.path.realpath(os.path.expanduser(ruta)))
    casa = Path(os.path.realpath(comun.casa()))
    if not real.is_dir():
        raise Fallo(f"No encuentro esa carpeta: {ruta}", f"I cannot find that folder: {ruta}")
    if real == casa or real in casa.parents:
        raise Fallo("Eso es toda tu carpeta personal. Comparte solo la carpeta en la que va a trabajar.",
                    "That is your whole home folder. Share only the folder it will work in.", "demasiado")
    if casa in real.parents:
        if real.relative_to(casa).parts[0].startswith("."):
            raise Fallo("Esa carpeta guarda ajustes o llaves tuyas; no se puede compartir con una cabina.",
                        "That folder holds your settings or keys; it cannot be shared with a booth.", "privada")
    elif not any(str(real).startswith(p) for p in ("/run/media/", "/media/", "/mnt/", "/var/mnt/")) and real.stat().st_uid != os.getuid():
        raise Fallo("Esa carpeta es del sistema; no se puede compartir con una cabina.",
                    "That folder belongs to the system; it cannot be shared with a booth.", "privada")
    return real


def nueva(titulo, carpetas=(), internet=True, ancho=1280, alto=800, color="", al_abrir=(), pausar_al_grabar=True):
    nombre = nombre_seguro(titulo)
    if not nombre:
        raise Fallo("Ponle un nombre con letras: andromeda cabina nueva Mezcla", "Give it a name with letters: andromeda cabina new Mixing")
    if leer(nombre):
        raise Fallo(f"Ya hay una cabina «{nombre}».", f"There is already a booth “{nombre}”.", "ya-existe")
    compartidas, vistos = [], set()
    for ruta, modo in carpetas:
        real = puede_compartirse(ruta)
        dentro = base = re.sub(r"[/\x00]", "", real.name) or "carpeta"
        n = 2
        while dentro in vistos:
            dentro, n = f"{base} {n}", n + 1
        vistos.add(dentro)
        compartidas.append({"ruta": str(real), "modo": modo, "dentro": dentro})
    usados = [c.get("color") for c in todas()]
    conf = {"nombre": nombre, "titulo": titulo.strip()[:40], "creada": time.time(), "carpetas": compartidas, "internet": bool(internet),
            "color": color if color in COLORES else min(COLORES, key=lambda c: (usados.count(c), COLORES.index(c))),
            "ancho": max(640, min(3840, int(ancho))), "alto": max(480, min(2160, int(alto))), "al_abrir": list(al_abrir),
            "pausar_al_grabar": bool(pausar_al_grabar)}
    casa = carpeta(nombre) / "casa"
    casa.mkdir(parents=True, mode=0o700)
    preparar_casa(casa)
    guardar(conf)
    return conf


def preparar_casa(casa):
    """Una carpeta personal recién hecha: sin animaciones (gastan y despistan al agente)."""
    for sub in (".config", ".local/share", ".cache", t("Documentos", "Documents"), t("Descargas", "Downloads")):
        (casa / sub).mkdir(parents=True, exist_ok=True)
    (casa / ".config" / "kdeglobals").write_text(
        "[KDE]\nAnimationDurationFactor=0\nLookAndFeelPackage=org.andromeda.cosmico.desktop\n", encoding="utf-8")
    (casa / ".config" / "user-dirs.dirs").write_text(
        f'XDG_DOCUMENTS_DIR="$HOME/{t("Documentos", "Documents")}"\nXDG_DOWNLOAD_DIR="$HOME/{t("Descargas", "Downloads")}"\n', encoding="utf-8")


# ── Hablar con una cabina abierta ────────────────────────────────────────────
def estado(nombre):
    """Lo que publica el servicio; None si la cabina no está abierta."""
    datos = comun.leer_json(sesion(nombre) / "estado.json")
    if isinstance(datos, dict):
        try:
            os.kill(int(datos["pid"]), 0)
            return datos
        except (KeyError, ValueError, OSError):
            pass
    return None


def tropiezo(nombre):
    """Por qué se cerró sola o no se pudo abrir la última vez; "" si no pasó nada de eso."""
    datos = comun.leer_json(sesion(nombre) / "fallo.json")
    return str(datos.get("mensaje") or "") if isinstance(datos, dict) else ""


def hablar(nombre, pedido, espera=60):
    """Una orden y su respuesta. Fallo si la cabina está cerrada."""
    enchufe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        enchufe.settimeout(espera)
        enchufe.connect(str(sesion(nombre) / "control.sock"))
        enchufe.sendall((json.dumps(pedido, ensure_ascii=False) + "\n").encode())
        return json.loads(enchufe.makefile("r", encoding="utf-8").readline() or "{}")
    except (OSError, ValueError) as e:
        raise Fallo(f"La cabina «{nombre}» no está abierta.", f"The booth “{nombre}” is not open.", "cerrada") from e
    finally:
        enchufe.close()


def sistema(*orden):
    return subprocess.run(["systemctl", "--user", *orden], capture_output=True, text=True)


def encender(nombre, espera=40):
    existe(nombre)
    if not estado(nombre):
        (sesion(nombre) / "fallo.json").unlink(missing_ok=True)      # el de la vez pasada ya no cuenta
        hecho = sistema("start", unidad(nombre))
        limite = time.monotonic() + espera
        while not (estado(nombre) or {}).get("lista"):
            fallo = comun.leer_json(sesion(nombre) / "fallo.json")
            if fallo or time.monotonic() > limite or sistema("is-failed", unidad(nombre)).stdout.strip() == "failed":
                detalle = (fallo or {}).get("mensaje") or hecho.stderr.strip()[-200:]
                raise Fallo(f"La cabina no se pudo abrir. {detalle}", f"The booth could not open. {detalle}", "arranque")
            time.sleep(0.15)
    return estado(nombre)


# ── Cuánto del equipo puede usar ─────────────────────────────────────────────
FUERZA_MINIMA = 5


def fuerza_de(conf):
    """De 5 a 100, como el fader de una consola. Sin tope de fábrica: usa lo que tú no uses."""
    try:
        return max(FUERZA_MINIMA, min(100, round(float(conf.get("fuerza", 100)))))
    except (TypeError, ValueError):
        return 100


def reparto(fuerza, nucleos=0):
    """Lo que dice el fader, para systemd: su turno en el procesador y el disco, y su tope."""
    nucleos = nucleos or os.cpu_count() or 1
    tope = "" if fuerza >= 100 else f"{fuerza * nucleos}%"           # 100 % es un núcleo completo
    return [f"CPUWeight={fuerza}", f"IOWeight={fuerza}", f"CPUQuota={tope}"]


def cuadros_de(fuerza):
    """Y para la tarjeta gráfica, que no se deja repartir: cuántas veces por segundo se dibuja su pantalla."""
    return max(5, round(60 * fuerza / 100))


def repartir(nombre, fuerza):
    """Aplica el fader a la cabina abierta, sin guardarlo."""
    for cual in (unidad(nombre), ambito(nombre)):
        sistema("set-property", "--runtime", cual, *reparto(fuerza))


def poner_fuerza(nombre, fuerza):
    """Mueve el fader y lo guarda para la próxima vez."""
    conf = existe(nombre)
    conf["fuerza"] = fuerza_de({"fuerza": fuerza})
    guardar(conf)
    if estado(nombre):
        hablar(nombre, {"hacer": "fuerza", "valor": conf["fuerza"]})
    return conf["fuerza"]


# ── Cuánta memoria puede usar ────────────────────────────────────────────────
# El procesador se reparte: el que sobra lo usa quien lo pida. La memoria no se devuelve, así que lleva tope de fábrica:
# al llegar a él, el núcleo cierra lo que más gasta adentro de esa cabina, y nada de afuera.
GB = 1 << 30
MEMORIA_MINIMA = 1                           # GB: con menos no abre ni un navegador


def memoria_del_equipo():
    return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")


def memoria_de(conf):
    """El tope de sus apps, en octetos. Si no lo escogiste, la mitad de la del equipo; y nunca más que el de todas juntas."""
    toda = memoria_del_equipo()
    entre_todas = toda * 3 // 4              # el de andromeda-cabinas.slice: lo demás siempre queda para ti
    try:
        suya = float(conf.get("memoria") or 0)
    except (TypeError, ValueError):
        suya = 0
    if not 0 < suya < float("inf"):          # tampoco un «nan»
        return min(entre_todas, max(2 * GB, toda // 2))
    return int(min(entre_todas, max(MEMORIA_MINIMA, suya) * GB))


def tope_de_memoria(tope):
    """Para systemd. Lo que se va a la memoria comprimida también cuenta: si no, por ahí se escaparía."""
    return [f"MemoryMax={int(tope)}", f"MemorySwapMax={GB}"]


def en_gb(octetos):
    return f"{octetos / GB:.1f}".removesuffix(".0") + " GB"


def poner_memoria(nombre, gb=0):
    """Escoge su tope, en GB (0: el de fábrica), y lo guarda. Contesta en cuánto quedó, en octetos."""
    conf = existe(nombre)
    conf.pop("memoria", None)
    if gb:
        conf["memoria"] = gb
    guardar(conf)
    if estado(nombre):
        hablar(nombre, {"hacer": "memoria"})
    return memoria_de(conf)


def solo(nombre):
    """Deja trabajar nada más a esta; si ya estaba en solo, siguen todas. Contesta si quedó en solo."""
    existe(nombre)
    abiertas = {c["nombre"]: e for c in todas() if (e := estado(c["nombre"]))}
    otras = [n for n in abiertas if n != nombre]
    if nombre not in abiertas:
        raise Fallo(f"La cabina «{nombre}» no está abierta.", f"The booth “{nombre}” is not open.", "cerrada")
    ya = bool(otras) and not abiertas[nombre]["pausa"] and all(abiertas[n]["pausa"] == "persona" for n in otras)
    hablar(nombre, {"hacer": "pausa", "valor": False})
    for n in otras:
        hablar(n, {"hacer": "pausa", "valor": not ya})
    return not ya


def cerrar(nombre):
    from . import encargos
    encargos.se_cierra(nombre)
    # Las apps congeladas no reciben la señal de cierre: primero se descongelan.
    sistema("thaw", ambito(nombre))
    sistema("stop", unidad(nombre))
    sistema("stop", ambito(nombre))


def borrar(nombre):
    existe(nombre)
    cerrar(nombre)
    quitar(carpeta(nombre))
    quitar(taller(nombre))


def quitar(ruta):
    """Una carpeta que llenó el agente, aunque la haya dejado sin permiso de escritura."""
    if ruta.is_dir():
        subprocess.run(["chmod", "-R", "u+rwX", str(ruta)], capture_output=True)
        shutil.rmtree(ruta, ignore_errors=True)


def por_dentro(conf, ruta):
    """Cómo se ve desde la cabina una ruta de una carpeta compartida; "" si no es de ninguna."""
    for c in conf["carpetas"]:
        if ruta == c["ruta"] or ruta.startswith(c["ruta"] + "/"):
            return f"{CASA_DENTRO}/{c['dentro']}{ruta[len(c['ruta']):]}"
    return ""


# ── Lo que se corrió en su terminal ──────────────────────────────────────────
# Un renglón por orden al empezar y otro al terminar («de» dice de cuál es). La pantalla de la cabina no lo enseña
# todo, así que aquí queda para quien quiera revisarlo.
SE_ACUERDA = 500


def _solo_tuyo(ruta, banderas):
    return os.open(ruta, banderas, 0o600)    # en una orden puede ir una contraseña


def apuntar_comando(nombre, **dato):
    try:
        with open(carpeta(nombre) / "comandos.jsonl", "a", encoding="utf-8", opener=_solo_tuyo) as f:
            f.write(json.dumps(dato) + "\n")
    except OSError:
        pass                                 # sin espacio en el disco, el agente puede seguir trabajando


def comandos(nombre):
    """Las órdenes, de la más vieja a la más nueva. Sin «codigo»: se quedó corriendo."""
    por_hora = {}
    try:
        renglones = (carpeta(nombre) / "comandos.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    for renglon in renglones:
        try:
            dato = json.loads(renglon)
            if "de" in dato:
                por_hora[dato.pop("de")].update(dato)
            else:
                por_hora[dato["cuando"]] = dato
        except (ValueError, TypeError, KeyError, AttributeError):
            continue
    return list(por_hora.values())


def recortar_comandos(nombre):
    """Se queda con las últimas: se llama al abrir la cabina."""
    todas = comandos(nombre)
    if len(todas) > SE_ACUERDA:
        temporal = carpeta(nombre) / ".comandos.jsonl"
        with open(temporal, "w", encoding="utf-8", opener=_solo_tuyo) as f:
            f.writelines(json.dumps(c) + "\n" for c in todas[-SE_ACUERDA:])
        os.replace(temporal, carpeta(nombre) / "comandos.jsonl")


# ── Antes y después de lo que hizo el agente ─────────────────────────────────
# «antes/» guarda cómo estaban tus carpetas al abrir la cabina y «cierre.json», cómo quedaron
# al cerrarla. Lo que cambie después de cerrarla ya es tuyo: ni se lista ni se deshace.
#
# Una carpeta que se trabaja en tomas (modo «tomas») no la toca la cabina: su «antes» y su
# «cierre» se guardan al elegir una toma, que es cuando cambia.
def _copiar_arbol(origen, destino):
    """Copia con fechas y permisos; en btrfs es instantánea y no ocupa más espacio."""
    subprocess.run(["cp", "-a", "--reflink=auto", "-T", str(origen), str(destino)], check=True, capture_output=True)


def _copia_instantanea(carpeta_):
    """¿Este disco sabe copiar sin duplicar (btrfs, xfs)?"""
    uno, dos = Path(carpeta_) / ".reflink-a", Path(carpeta_) / ".reflink-b"
    try:
        uno.write_bytes(b"x" * 8192)
        return subprocess.run(["cp", "--reflink=always", str(uno), str(dos)], capture_output=True).returncode == 0
    except OSError:
        return False
    finally:
        uno.unlink(missing_ok=True)
        dos.unlink(missing_ok=True)


def _pesa_mas_que(ruta, tope):
    total = 0
    for base, _, archivos in os.walk(ruta):
        for a in archivos:
            try:
                total += os.lstat(os.path.join(base, a)).st_size
            except OSError:
                continue
            if total > tope:
                return True
    return False


def _de_modo(conf, modo):
    return [c for c in conf["carpetas"] if c["modo"] == modo]


def guardar_antes(conf, modo="rw"):
    """Al abrir (o al elegir una toma): guarda cómo están las carpetas compartidas, salvo que queden cambios sin revisar."""
    base = carpeta(conf["nombre"]) / "antes"
    cierre = leer_cierre(conf["nombre"])
    sin_copia = []
    for c in _de_modo(conf, modo):
        lugar = base / c["dentro"]
        if lugar.exists():
            # Lo de la vez pasada sigue sin aceptarse: se conserva, con lo tuyo puesto al día.
            if any(cambios_de(c, lugar, cierre.get(c["dentro"]))) and _poner_al_dia(c, lugar, cierre.get(c["dentro"])):
                continue
            shutil.rmtree(lugar, ignore_errors=True)
        base.mkdir(parents=True, exist_ok=True)
        origen = Path(c["ruta"])
        if (origen.stat().st_dev != base.stat().st_dev or not _copia_instantanea(base)) and _pesa_mas_que(origen, TOPE_ANTES):
            sin_copia.append(c["dentro"])
            continue
        try:
            _copiar_arbol(origen, lugar)
        except (subprocess.CalledProcessError, OSError):
            shutil.rmtree(lugar, ignore_errors=True)
            sin_copia.append(c["dentro"])
    _apuntar_cierre(conf, modo, {})
    return sin_copia


def guardar_cierre(conf, modo="rw"):
    """Al cerrar (o al elegir una toma): apunta cómo quedó cada archivo, para distinguir lo que cambies tú después."""
    _apuntar_cierre(conf, modo, {c["dentro"]: {rel: _firma(s) for rel, s in _arbol(c["ruta"]).items()}
                                 for c in _de_modo(conf, modo) if (carpeta(conf["nombre"]) / "antes" / c["dentro"]).is_dir()})


def _apuntar_cierre(conf, modo, nuevo):
    """Cambia lo apuntado de las carpetas de ese modo; lo de las demás se queda."""
    suyas, archivo = {c["dentro"] for c in _de_modo(conf, modo)}, carpeta(conf["nombre"]) / "cierre.json"
    todo = {d: f for d, f in leer_cierre(conf["nombre"]).items() if d not in suyas} | nuevo
    comun.escribir_json(archivo, todo) if todo else archivo.unlink(missing_ok=True)


def leer_cierre(nombre):
    datos = comun.leer_json(carpeta(nombre) / "cierre.json")
    return datos if isinstance(datos, dict) else {}


def _firma(s):
    """Lo que delata que alguien tocó un archivo: su tipo, su tamaño y su fecha."""
    if stat.S_ISDIR(s.st_mode):
        return [stat.S_IFMT(s.st_mode), 0, 0]        # la fecha de una carpeta cambia con lo que tiene dentro
    return [stat.S_IFMT(s.st_mode), s.st_size, s.st_mtime_ns]


def _tuyas(hoy, cierre):
    """Las rutas que cambiaron después de cerrar la cabina."""
    if cierre is None:
        return set()
    return {rel for rel in hoy.keys() | cierre.keys() if rel not in hoy or rel not in cierre or _firma(hoy[rel]) != cierre[rel]}


def _poner_al_dia(c, lugar, cierre):
    """Lo que cambiaste tú desde que se cerró pasa al «antes»: no se le cuenta al agente."""
    hoy = _arbol(c["ruta"])
    try:
        for rel in sorted(_tuyas(hoy, cierre)):
            viejo, ahora = lugar / rel, hoy.get(rel)
            es_carpeta = ahora is not None and stat.S_ISDIR(ahora.st_mode)
            if viejo.is_dir() and not viejo.is_symlink():
                if not es_carpeta:
                    shutil.rmtree(viejo)
            else:
                viejo.unlink(missing_ok=True)
            if es_carpeta:
                viejo.mkdir(parents=True, exist_ok=True)
            elif ahora is not None:
                viejo.parent.mkdir(parents=True, exist_ok=True)
                _copiar_arbol(Path(c["ruta"]) / rel, viejo)
        return True
    except (subprocess.CalledProcessError, OSError):
        return False                         # en la duda, tus archivos como están son el punto de partida


def _arbol(raiz):
    """Todo lo que hay en una carpeta, sin seguir enlaces: {ruta relativa: lstat}."""
    salida = {}
    for base, carpetas_, archivos in os.walk(raiz, followlinks=False):
        for nombre in carpetas_ + archivos:
            completa = os.path.join(base, nombre)
            try:
                salida[os.path.relpath(completa, raiz)] = os.lstat(completa)
            except OSError:
                pass
    return salida


def _iguales(a, sa, b, sb):
    if stat.S_IFMT(sa.st_mode) != stat.S_IFMT(sb.st_mode):
        return False
    if stat.S_ISLNK(sa.st_mode):
        return os.readlink(a) == os.readlink(b)
    if not stat.S_ISREG(sa.st_mode):
        return True
    if sa.st_size != sb.st_size:
        return False
    return sa.st_mtime_ns == sb.st_mtime_ns or filecmp.cmp(a, b, shallow=False)


def cambios_de(c, lugar, cierre=None):
    """(qué, ruta relativa) de cada diferencia: «nuevo», «cambiado» o «borrado»."""
    hoy, antes = _arbol(c["ruta"]), _arbol(lugar)
    tuyas = _tuyas(hoy, cierre)
    con_algo_tuyo = {str(padre) for rel in tuyas for padre in Path(rel).parents}
    for rel in sorted(hoy.keys() | antes.keys()):
        if rel in tuyas:
            continue
        if rel not in antes:
            # De una carpeta nueva basta con nombrarla a ella, salvo que ya tenga algo tuyo.
            padre = os.path.dirname(rel)
            if rel not in con_algo_tuyo and (padre == "" or padre in antes or padre in con_algo_tuyo or padre not in hoy):
                yield "nuevo", rel
        elif rel not in hoy:
            if os.path.dirname(rel) == "" or os.path.dirname(rel) in hoy:
                yield "borrado", rel
        elif not _iguales(os.path.join(c["ruta"], rel), hoy[rel], os.path.join(lugar, rel), antes[rel]):
            yield "cambiado", rel


def cambios(nombre):
    """Lo que cambió en las carpetas compartidas mientras la cabina estuvo abierta (o desde lo último que aceptaste)."""
    conf, cierre, abierta, salida = existe(nombre), leer_cierre(nombre), estado(nombre), []
    for c in conf["carpetas"]:
        lugar = carpeta(nombre) / "antes" / c["dentro"]
        if c["modo"] != "ro" and lugar.is_dir() and os.path.isdir(c["ruta"]):
            hasta = None if abierta and c["modo"] == "rw" else cierre.get(c["dentro"])
            salida += [{"que": que, "carpeta": c["dentro"], "ruta": rel, "completa": os.path.join(c["ruta"], rel)} for que, rel in cambios_de(c, lugar, hasta)]
    return salida


def mal_cerrada(nombre):
    """Se apagó de golpe: no se sabe qué cambió después, así que entre los cambios puede haber tuyos."""
    conf, cierre = existe(nombre), leer_cierre(nombre)
    return not estado(nombre) and any((carpeta(nombre) / "antes" / c["dentro"]).is_dir() and c["dentro"] not in cierre for c in _de_modo(conf, "rw"))


def aceptar(nombre):
    """Da por buenos los cambios: el «antes» pasa a ser como está ahora."""
    conf = existe(nombre)
    shutil.rmtree(carpeta(nombre) / "antes", ignore_errors=True)
    (carpeta(nombre) / "cierre.json").unlink(missing_ok=True)
    if estado(nombre):
        guardar_antes(conf)


def a_la_papelera(ruta):
    if subprocess.run(["gio", "trash", "--", str(ruta)], capture_output=True).returncode != 0:
        # Discos sin papelera: se aparta junto a lo demás, sin borrarlo.
        apartado = Path(ruta).with_name(f"{Path(ruta).name} ({t('de la cabina', 'from the booth')} {int(time.time())})")
        os.rename(ruta, apartado)


def a_la_papelera_como(cosa, lugar):
    """Lleva a la papelera algo que guardábamos nosotros, apuntado como si lo hubieras tirado desde «lugar»: ahí regresa al restaurarlo."""
    base, lugar, n = comun.carpeta_datos().parent / "Trash", Path(lugar), 1
    for parte in ("files", "info"):
        (base / parte).mkdir(parents=True, mode=0o700, exist_ok=True)
    while True:
        como = lugar.name if n == 1 else f"{lugar.stem}.{n}{lugar.suffix}"
        try:
            with open(base / "info" / f"{como}.trashinfo", "x", encoding="utf-8") as f:
                f.write(f"[Trash Info]\nPath={quote(str(lugar))}\nDeletionDate={time.strftime('%Y-%m-%dT%H:%M:%S')}\n")
            break
        except FileExistsError:
            n += 1
    shutil.move(cosa, base / "files" / como)


def _retocadas(c, lugar, cierre):
    """Lo que cambió la cabina y después volviste a cambiar tú."""
    hoy, antes = _arbol(c["ruta"]), _arbol(lugar)
    return [rel for rel in sorted(hoy.keys() & antes.keys() & cierre.keys())
            if not stat.S_ISDIR(antes[rel].st_mode) and _firma(antes[rel]) != cierre[rel] != _firma(hoy[rel])]


def deshacer(nombre, modo=""):
    """Deja las carpetas como estaban (todas, o solo las de un modo). Lo nuevo va a la papelera; nada se borra de verdad.

    Lo que retocaste tú después de elegir una toma se queda como lo dejaste, y va en la lista como «tuyo»: cómo
    estaba antes de la toma queda en la papelera."""
    conf = existe(nombre)
    abierta = estado(nombre)
    if abierta:
        sistema("freeze", ambito(nombre))    # que nadie escriba mientras tanto
    try:
        por_dentro = {c["dentro"]: c for c in conf["carpetas"]}
        hechos = [x for x in cambios(nombre) if modo in ("", por_dentro[x["carpeta"]]["modo"])]
        for cambio in hechos:
            lugar = carpeta(nombre) / "antes" / cambio["carpeta"] / cambio["ruta"]
            destino = Path(por_dentro[cambio["carpeta"]]["ruta"]) / cambio["ruta"]
            if cambio["que"] in ("nuevo", "cambiado") and (destino.exists() or destino.is_symlink()):
                a_la_papelera(destino)
            if cambio["que"] in ("cambiado", "borrado"):
                destino.parent.mkdir(parents=True, exist_ok=True)
                _copiar_arbol(lugar, destino)
        if not abierta:
            guardar_cierre(conf)
        if modo != "rw" and conf.get("elegida"):                      # tu carpeta vuelve a ser la de antes de la toma
            for c in _de_modo(conf, "tomas"):
                lugar = carpeta(nombre) / "antes" / c["dentro"]
                for rel in _retocadas(c, lugar, leer_cierre(nombre).get(c["dentro"], {})) if lugar.is_dir() else []:
                    a_la_papelera_como(lugar / rel, Path(c["ruta"]) / rel)
                    hechos.append({"que": "tuyo", "carpeta": c["dentro"], "ruta": rel, "completa": os.path.join(c["ruta"], rel)})
                shutil.rmtree(lugar, ignore_errors=True)
            _apuntar_cierre(conf, "tomas", {})
            conf["elegida"] = 0
            guardar(conf)
        return hechos
    finally:
        if abierta and not abierta.get("pausa"):
            sistema("thaw", ambito(nombre))
