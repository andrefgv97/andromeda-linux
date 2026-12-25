"""¿Por qué no suena? Sigue el sonido desde quien lo hace hasta las bocinas y dice dónde se corta.

Aquí están las reglas: reciben el grafo de PipeWire (lo que imprime pw-dump) y los niveles
medidos, y contestan con el camino, el punto donde se apaga y el arreglo. No tocan nada, así
que se prueban con grafos de mentira (pruebas/test_suena.py). Quien mide y arregla es
suena_servicio.py.

El camino de un programa:       PROGRAMA → SU VOLUMEN → EQUIPO → SALIDA
El camino de un instrumento:    ENTRADA → PROGRAMA → EQUIPO → SALIDA

Dos cosas de PipeWire que mandan en las reglas:
  · lo que sale de un programa ya pasó por su volumen: si está en cero, ahí se mide silencio;
  · lo que se mide en una salida todavía no pasa por el suyo: eso se calcula.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import math
import re
from pathlib import Path

from .comun import t

NOMBRE_BUS = "org.andromedalinux.Suena"
OBJETO = "/org/andromedalinux/Suena"
MARCA = "andromeda-suena"                # así se llaman los nodos con que se mide
PRUEBA = "andromeda-suena-prueba"        # y así, el que toca el sonido de prueba

HAY_SENAL = -60.0                        # dB: por debajo de esto, para el oído es silencio
CERO = 0.05                              # un volumen de menos de 5 % es como tenerlo en cero
BAJO = 0.15
SUBIR_EQUIPO = 0.40                      # el volumen con que PipeWire estrena una salida
SUBIR_PROGRAMA = 1.0

# Nodos que no son «un programa que suena» aunque lo parezcan.
IGNORADOS = re.compile(r"^(sd_dummy|speech-dispatcher-dummy|plasmashell|kwin_wayland|xdg-desktop-portal.*|"
                       + MARCA + r"(?!-prueba).*|andromeda-(semefue|afinador|estudio|ambiente).*)$", re.IGNORECASE)
CALLADO = "auto_null"                    # la salida de mentira que se pone cuando no hay ninguna


# ── El grafo ─────────────────────────────────────────────────────────────────
class Nodo:
    """Un nodo de PipeWire: un programa, una entrada o una salida."""

    def __init__(self, objeto):
        info = objeto.get("info") or {}
        self.id = objeto["id"]
        self.props = info.get("props") or {}
        self.serie = self.props.get("object.serial", self.id)
        self.clase = str(self.props.get("media.class") or "")
        self.nombre = str(self.props.get("node.name") or "")
        self.estado = info.get("state") or ""
        self.error = info.get("error") or ""
        ajustes = ((info.get("params") or {}).get("Props") or [{}])[0] or {}
        self.mudo = bool(ajustes.get("mute"))
        volumenes = [v for v in ajustes.get("channelVolumes") or [] if isinstance(v, (int, float))]
        self.lineal = max(volumenes) if volumenes else 1.0

    @property
    def volumen(self):
        """Como lo enseña la barra: 1.0 es el 100 %."""
        return max(0.0, self.lineal) ** (1 / 3)

    @property
    def ganancia(self):
        """Lo que su volumen le quita al sonido, en dB."""
        return -math.inf if self.mudo or self.lineal <= 0 else 20 * math.log10(self.lineal)

    @property
    def titulo(self):
        return str(self.props.get("node.description") or self.props.get("node.nick") or self.nombre)

    @property
    def salida(self):
        return self.clase.startswith(("Audio/Sink", "Audio/Duplex")) and self.nombre != CALLADO

    @property
    def entrada(self):
        return self.clase.startswith(("Audio/Source", "Audio/Duplex"))

    @property
    def de_verdad(self):
        """Es un aparato, no una salida o entrada que inventó otro programa."""
        return self.props.get("device.id") is not None or bool(self.props.get("device.api"))

    @property
    def en_pausa(self):
        corcho = self.props.get("pulse.corked")
        return corcho is True or str(corcho).lower() == "true"


class Grafo:
    def __init__(self, lista):
        self.vivo = bool(lista)
        self.nodos, self.puertos, self.aparatos, self.clientes, self.ajustes = {}, {}, {}, {}, {}
        self.enlaces = []
        for objeto in lista:
            tipo = str(objeto.get("type", "")).rsplit(":", 1)[-1].split("/")[0]
            info = objeto.get("info") or {}
            if tipo == "Node":
                self.nodos[objeto["id"]] = Nodo(objeto)
            elif tipo == "Port":
                p = info.get("props") or {}
                self.puertos[objeto["id"]] = {
                    "id": objeto["id"], "nodo": p.get("node.id"), "sale": info.get("direction") == "output",
                    "nombre": str(p.get("port.name") or ""), "canal": str(p.get("audio.channel") or ""),
                    "numero": p.get("port.id", 0), "monitor": str(p.get("port.monitor")).lower() == "true",
                    "audio": "audio" in str(p.get("format.dsp") or "audio")}
            elif tipo == "Link":
                self.enlaces.append((info.get("output-node-id"), info.get("output-port-id"),
                                     info.get("input-node-id"), info.get("input-port-id"), objeto["id"]))
            elif tipo == "Device":
                self.aparatos[objeto["id"]] = info
            elif tipo == "Client":
                self.clientes[objeto["id"]] = info.get("props") or {}
            elif tipo == "Metadata":
                nombre = (objeto.get("props") or {}).get("metadata.name")
                for dato in objeto.get("metadata") or []:
                    self.ajustes[(nombre, dato.get("subject"), dato.get("key"))] = dato.get("value")

    # ── Puertos y cables ──
    def puertos_de(self, nodo, sale, monitor=False):
        """Los puertos de audio de un nodo, en orden."""
        return sorted((p for p in self.puertos.values()
                       if p["nodo"] == nodo.id and p["sale"] == sale and p["audio"] and p["monitor"] == monitor),
                      key=lambda p: (p["numero"], p["id"]))

    def bocas(self, entrada):
        """Los puertos por donde una entrada entrega el sonido (las virtuales los marcan como monitor)."""
        return self.puertos_de(entrada, True) or self.puertos_de(entrada, True, monitor=True)

    def siguientes(self, nodo):
        """A quién le llega lo que sale de un nodo."""
        vistos = []
        for sale, _, entra, _, _ in self.enlaces:
            if sale == nodo.id and entra in self.nodos and self.nodos[entra] not in vistos:
                vistos.append(self.nodos[entra])
        # Las salidas virtuales (un ecualizador, por ejemplo) son dos mitades del mismo grupo.
        grupo = nodo.props.get("node.link-group")
        if grupo and nodo.clase.startswith("Audio/Sink"):
            vistos += [n for n in self.nodos.values() if n is not nodo and n.props.get("node.link-group") == grupo and n not in vistos]
        return vistos

    def camino(self, nodo):
        """Por dónde pasa el sonido de un nodo hasta un aparato: [en medio…, salida], o []."""
        fila, vistos = [(nodo, [])], {nodo.id}
        while fila:
            actual, antes = fila.pop(0)
            for otro in self.siguientes(actual):
                if otro.id in vistos or IGNORADOS.match(otro.nombre):
                    continue
                vistos.add(otro.id)
                if otro.salida and otro.de_verdad:
                    return [*antes, otro]
                if not otro.clase.startswith("Stream/Input"):      # a ese solo lo están grabando
                    fila.append((otro, [*antes, otro]))
        return []

    # ── Lo que hay ──
    def salidas(self):
        """Las salidas de verdad; si todas son virtuales, esas."""
        todas = [n for n in self.nodos.values() if n.salida]
        reales = [n for n in todas if n.de_verdad] or todas
        return sorted(reales, key=lambda n: (-_numero(n.props.get("priority.session")), n.id))

    def entradas(self):
        reales = [n for n in self.nodos.values() if n.entrada and n.de_verdad and not IGNORADOS.match(n.nombre)]
        return sorted(reales, key=lambda n: (n.props.get("device.bus") != "usb", -_numero(n.props.get("priority.session")), n.id))

    def elegida(self, cual="sink"):
        """La salida (o la entrada, con «source») que está puesta como predeterminada."""
        dato = self.ajustes.get(("default", 0, f"default.audio.{cual}"))
        if isinstance(dato, str):
            try:
                dato = json.loads(dato)
            except ValueError:
                dato = {"name": dato}
        nombre = dato.get("name") if isinstance(dato, dict) else None
        for n in self.nodos.values():
            if n.nombre == nombre and (n.salida if cual == "sink" else n.entrada):
                return n
        return None

    def ruta(self, nodo):
        """El conector que usa un aparato (audífonos, bocinas, HDMI): su dato en la tarjeta, o {}."""
        info = self.aparatos.get(nodo.props.get("device.id")) or {}
        sentido = "Output" if nodo.salida else "Input"
        rutas = [r for r in (info.get("params") or {}).get("Route") or [] if r.get("direction") == sentido]
        for r in rutas:
            if r.get("device") == nodo.props.get("card.profile.device"):
                return r
        return {}

    def disponible(self, nodo):
        """Falso solo si la tarjeta está segura de que ahí no hay nada conectado."""
        return self.ruta(nodo).get("available") != "no"

    def tarjetas_apagadas(self):
        """Tarjetas conectadas que nadie puede usar porque su perfil está en «apagado»: [(id, nombre, perfil)]."""
        apagadas = []
        for ident, info in self.aparatos.items():
            if not str((info.get("props") or {}).get("media.class", "Audio/Device")).startswith("Audio"):
                continue
            params = info.get("params") or {}
            actual = (params.get("Profile") or [{}])[0]
            if actual.get("name") != "off":
                continue
            mejor = _mejor_perfil(params.get("EnumProfile") or [], "Audio/Sink")
            if mejor is not None:
                apagadas.append((ident, _nombre_tarjeta(info), mejor))
        return apagadas

    def tarjetas_sin_entrada(self):
        """Tarjetas encendidas solo para salir, que también podrían grabar: [(id, nombre, perfil)]."""
        con_entrada = {n.props.get("device.id") for n in self.entradas()}
        candidatas = []
        for ident, info in self.aparatos.items():
            mejor = _mejor_perfil((info.get("params") or {}).get("EnumProfile") or [], "Audio/Sink", "Audio/Source") \
                or _mejor_perfil((info.get("params") or {}).get("EnumProfile") or [], "Audio/Source")
            if ident not in con_entrada and mejor is not None:
                candidatas.append((ident, _nombre_tarjeta(info), mejor))
        return candidatas

    # ── Los programas ──
    def binario(self, nodo):
        cliente = self.clientes.get(nodo.props.get("client.id")) or {}
        return str(nodo.props.get("application.process.binary") or cliente.get("application.process.binary") or "")

    def programa(self, nodo):
        """Cómo se llama, para una persona, el programa dueño de un nodo."""
        cliente = self.clientes.get(nodo.props.get("client.id")) or {}
        binario = self.binario(nodo)
        propio = str(nodo.props.get("application.name") or "")
        # Los que hablan JACK se presentan con nombres de adentro (gx_head_amp): vale más el del menú.
        if not nodo.clase or not propio:
            return del_menu(binario)[0] or propio or str(cliente.get("application.name") or "") or nodo.titulo
        return propio

    def pid(self, nodo):
        cliente = self.clientes.get(nodo.props.get("client.id")) or {}
        for dato in (nodo.props.get("application.process.id"), cliente.get("application.process.id"), cliente.get("pipewire.sec.pid")):
            if _numero(dato) > 0:
                return int(_numero(dato))
        return 0

    def de_jack(self, nodo):
        """Un programa de los que tienen sus propios conectores: Ardour, Guitarix, un ecualizador."""
        return not nodo.clase and "Driver" not in nodo.nombre and nodo.props.get("client.id") is not None \
            and (bool(self.puertos_de(nodo, True)) or bool(self.puertos_de(nodo, False)))

    def programas(self):
        """{clave: [nodos]} de lo que suena o podría sonar; cada programa, una vez."""
        juntos = {}
        for n in self.nodos.values():
            if IGNORADOS.match(n.nombre) or IGNORADOS.match(self.binario(n)):
                continue
            if str(n.props.get("media.role", "")).lower() in ("notification", "event", "notificación"):
                continue
            if n.clase == "Stream/Output/Audio":
                pass
            elif self.de_jack(n) and self.puertos_de(n, True) and not self._es_de_paso(n):
                pass
            else:
                continue
            juntos.setdefault(clave_de(self.programa(n)), []).append(n)
        return juntos

    def _es_de_paso(self, nodo):
        """Un ecualizador o un efecto que trabaja sobre lo que otros tocan no es quien suena."""
        for sale, _, entra, _, _ in self.enlaces:
            origen = self.nodos.get(sale)
            if entra == nodo.id and origen is not None and origen is not nodo \
                    and (origen.clase == "Stream/Output/Audio" or origen.clase.startswith("Audio/Sink")):
                return True
        return False


def _numero(valor):
    try:
        return float(valor)
    except (TypeError, ValueError):
        return 0.0


def _nombre_tarjeta(info):
    p = info.get("props") or {}
    return str(p.get("device.description") or p.get("device.nick") or p.get("device.name") or t("la tarjeta", "the card"))


def _mejor_perfil(perfiles, *clases):
    """El índice del mejor perfil disponible que tenga todas esas clases (Audio/Sink, Audio/Source)."""
    buenos = [p for p in perfiles if p.get("name") not in ("off", "pro-audio") and p.get("available") != "no"
              and all(c in json.dumps(p.get("classes") or []) for c in clases)]
    return max(buenos, key=lambda p: _numero(p.get("priority")))["index"] if buenos else None


def clave_de(nombre):
    return re.sub(r"\s+", "-", str(nombre).strip().lower()) or "?"


_menu = None
MENUS = ("/usr/share/applications", "/var/lib/flatpak/exports/share/applications", "~/.local/share/flatpak/exports/share/applications")


def del_menu(programa):
    """(nombre, ícono) de un programa como sale en el menú: «guitarix» → («Guitarix», «gx_head»)."""
    global _menu
    if not programa:
        return "", ""
    if _menu is None:
        _menu = {}
        for carpeta in MENUS:
            for archivo in sorted(Path(carpeta).expanduser().glob("*.desktop")):
                try:
                    texto = archivo.read_text(encoding="utf-8", errors="replace").partition("[Desktop Entry]")[2].split("\n[", 1)[0]
                except OSError:
                    continue
                dato = {c: v.strip() for c, v in re.findall(r"^(Name|Icon|Exec)=(.+)$", texto, re.MULTILINE)}
                # En los de Flatpak el programa va escondido: flatpak run … --command=firefox org.mozilla.firefox
                orden = re.search(r"--command=(\S+)", dato.get("Exec", "")) or re.search(r"^(?:env\s+(?:\S+=\S+\s+)*)?(\S+)", dato.get("Exec", ""))
                if not dato.get("Name") or not orden:
                    continue
                ficha = (dato["Name"].capitalize() if dato["Name"].islower() else dato["Name"], dato.get("Icon", ""))
                for clave in (orden.group(1).strip('"').rsplit("/", 1)[-1].lower(), archivo.stem.lower()):
                    _menu.setdefault(clave, ficha)
    limpio = programa.rsplit("/", 1)[-1].lower()
    return _menu.get(limpio) or _menu.get(re.sub(r"[-_.]?[\d.]+$", "", limpio)) or ("", "")


# ── Opciones: qué se puede seguir ────────────────────────────────────────────
def opciones(grafo, reproductores=()):
    """Lo que la persona puede elegir: cada programa y cada entrada.

    reproductores: lo que dice cada programa por su cuenta (MPRIS):
    [{"nombre", "pid", "estado": "Playing"|"Paused"|"Stopped", "titulo", "bus"}]
    """
    lista = []
    for clave, nodos in grafo.programas().items():
        principal = _principal(grafo, nodos)
        lista.append({"id": f"p:{clave}", "tipo": "programa", "nombre": grafo.programa(principal),
                      "icono": _icono(grafo, principal), "suena": principal.estado == "running" and not principal.en_pausa,
                      "serie": max(n.serie for n in nodos)})
    puestos = {o["id"] for o in lista}
    for r in reproductores:
        ident = f"p:{clave_de(r['nombre'])}"
        if r.get("estado") in ("Playing", "Paused") and ident not in puestos and not _su_programa(grafo, r):
            lista.append({"id": ident, "tipo": "programa", "nombre": r["nombre"], "icono": r.get("icono") or clave_de(r["nombre"]),
                          "suena": False, "serie": 0})
            puestos.add(ident)
    lista.sort(key=lambda o: (o["id"] != f"p:{clave_de(t('Prueba de sonido', 'Sound test'))}", not o["suena"], -o["serie"]))
    entradas = grafo.entradas()
    puesta = grafo.elegida("source")
    entradas.sort(key=lambda n: (n.props.get("device.bus") != "usb", n is not puesta))
    for n in entradas[:4]:
        lista.append({"id": f"e:{n.nombre}", "tipo": "instrumento", "nombre": corto(n.titulo),
                      "icono": "audio-input-microphone", "suena": n.estado == "running", "serie": n.serie})
    if not entradas:
        lista.append({"id": "e:", "tipo": "instrumento", "nombre": t("Mi instrumento", "My instrument"),
                      "icono": "audio-input-microphone", "suena": False, "serie": 0})
    return lista


def _principal(grafo, nodos):
    """De todo lo que tiene abierto un programa, lo que está sonando; si no, lo último que abrió."""
    return max(nodos, key=lambda n: (n.estado == "running" and not n.en_pausa, bool(grafo.camino(n)), n.serie))


def _icono(grafo, nodo):
    cliente = grafo.clientes.get(nodo.props.get("client.id")) or {}
    app = str(cliente.get("pipewire.access.portal.app_id") or "")
    return str(del_menu(app)[1] or del_menu(grafo.binario(nodo))[1] or nodo.props.get("application.icon-name")
               or app or grafo.binario(nodo) or clave_de(grafo.programa(nodo)))


def _su_programa(grafo, reproductor):
    """La clave del programa del grafo que corresponde a un reproductor de MPRIS, o ""."""
    clave = clave_de(reproductor["nombre"])
    for otra, nodos in grafo.programas().items():
        if otra == clave or clave in otra or otra in clave:
            return otra
        if reproductor.get("pid") and any(grafo.pid(n) == reproductor["pid"] for n in nodos):
            return otra
    return ""


def su_reproductor(grafo, clave, reproductores):
    for r in reproductores:
        if clave_de(r["nombre"]) == clave or _su_programa(grafo, r) == clave:
            return r
    return None


def elegir(grafo, reproductores, niveles, tomadas=()):
    """Qué mirar primero si nadie ha dicho: lo que está sonando y se corta; si nada se corta, lo que suena."""
    programas = [o for o in opciones(grafo, reproductores) if o["tipo"] == "programa"]
    # Los que tienen sus propios conectores (Guitarix) están siempre despiertos, suenen o no: van por su instrumento.
    suenan = [o["id"] for o in programas if o["suena"] and any(n.clase for n in grafo.programas().get(o["id"][2:]) or [])]
    if _de_guitarra(grafo, tambien_conectado=True):
        entrada = grafo.elegida("source") or (grafo.entradas() or [None])[0]
        suenan.append(f"e:{entrada.nombre}" if entrada else "e:")
    for ident in suenan:
        if diagnosticar(grafo, ident, niveles, reproductores, tomadas)["corte"]:
            return ident
    return [*suenan, *(o["id"] for o in programas), "p:"][0]


# ── El diagnóstico ───────────────────────────────────────────────────────────
def corto(texto):
    """«Scarlett 2i2 USB Analog Stereo» → «Scarlett 2i2 USB»: el apellido técnico estorba."""
    limpio = re.sub(r"\s*[-–]?\s*\b(analog(ue)?|digital|anal[oó]gico|est[eé]reo|stereo|mono|pro audio|multichannel|"
                    r"envolvente.*|surround.*|\(iec958\)|\(hdmi.*\))(?=\s|$)", "", str(texto), flags=re.IGNORECASE).strip(" -–,")
    if re.search(r"hdmi|displayport", str(texto), re.IGNORECASE) and "hdmi" not in limpio.lower():
        limpio = f"{limpio} (HDMI)".strip()
    return limpio or str(texto)


def porciento(valor):
    return f"{round(100 * valor)} %"


def _cuanto(nodo):
    return "" if nodo is None else t("en silencio", "muted") if nodo.mudo else porciento(nodo.volumen)


def corte(lugar, texto, boton="", arreglo=None, aviso=False):
    """Dónde se apaga la luz y qué hacer. arreglo: ("qué", datos…), para suena_servicio.arreglar()."""
    return {"lugar": lugar, "texto": texto, "boton": boton, "arreglo": list(arreglo) if arreglo else None, "aviso": aviso}


class _Camino:
    """Va juntando las estaciones y los cables; después del primer corte ya no hay luz.

    Un aviso (volumen muy bajo, otra salida) no apaga nada, y un corte de verdad más
    adelante le gana: primero hay que arreglar lo que no deja sonar.
    """

    def __init__(self):
        self.estaciones, self.cables = [], []
        self.corte = None
        self.espera = ""

    def _pieza(self, fallo):
        if fallo and (self.corte is None or (self.corte["aviso"] and not fallo["aviso"])):
            self.corte = fallo
        aqui = fallo is not None and (self.corte is fallo or fallo["aviso"])
        sigue = self.corte is None or self.corte["aviso"]
        return {"luz": sigue, "estado": ("aviso" if fallo["aviso"] else "mal") if aqui else "bien" if sigue else "apagada"}

    def estacion(self, ident, rotulo, nombre="", detalle="", nivel=None, nodo=None, perilla=False, fallo=None):
        self.estaciones.append({
            "id": ident, "rotulo": rotulo, "nombre": nombre, "detalle": detalle,
            "nivel": None if nivel is None or nivel == -math.inf else round(nivel, 1),
            "volumen": round(nodo.volumen, 3) if nodo and perilla else None,
            "mudo": nodo.mudo if nodo and perilla else None,
            "nodo": nodo.id if nodo else None, **self._pieza(fallo)})

    def cable(self, ident, puesto=True, fallo=None):
        self.cables.append({"id": ident, "puesto": puesto, **self._pieza(fallo)})


def _volumen_malo(lugar, nodo, mudo, cero, bajo, subir, datos):
    """El corte que causa el volumen de un nodo, o None."""
    if nodo.mudo:
        return corte(lugar, mudo, t("Quitar el silencio", "Unmute"), ("mudo", nodo.id, *datos))
    if nodo.volumen < CERO:
        return corte(lugar, cero, t(f"Subirlo al {porciento(subir)}", f"Raise it to {porciento(subir)}"), ("volumen", nodo.id, subir, *datos))
    if nodo.volumen < BAJO:
        return corte(lugar, bajo.format(porciento(nodo.volumen)), t(f"Subirlo al {porciento(subir)}", f"Raise it to {porciento(subir)}"),
                     ("volumen", nodo.id, subir, *datos), aviso=True)
    return None


def _final(grafo, camino, tramo, niveles, tomadas):
    """Las dos últimas estaciones, iguales para todos: el volumen del equipo y la salida."""
    salida = tramo[-1] if tramo else None
    puesta = grafo.elegida()
    if puesta is not None and not puesta.de_verdad:
        puesta = (grafo.camino(puesta) or [puesta])[-1]
    a_la_vista = salida or puesta or (grafo.salidas() or [None])[0]

    # El volumen del equipo. Si hay una salida virtual en medio, también cuenta la suya.
    fallo = None
    en_medio = [n for n in tramo if n.clase.startswith("Audio/Sink")] or ([a_la_vista] if a_la_vista else [])
    for n in en_medio:
        nombre = corto(n.titulo)
        propio = len(en_medio) > 1
        fallo = fallo or _volumen_malo(
            "equipo", n,
            t(f"{nombre} está en silencio.", f"{nombre} is muted.") if propio else t("El sonido del equipo está en silencio.", "The computer’s sound is muted."),
            t(f"El volumen de {nombre} está en cero.", f"The volume of {nombre} is at zero.") if propio
            else t("El volumen del equipo está en cero.", "The computer’s volume is at zero."),
            t("El volumen del equipo está muy bajo: {}.", "The computer’s volume is very low: {}."), SUBIR_EQUIPO, ())
    medido = niveles.get("salida")
    ganancia = sum(n.ganancia for n in en_medio) if en_medio else 0
    camino.estacion("equipo", t("EQUIPO", "SYSTEM"), _cuanto(a_la_vista), t("volumen general", "main volume"),
                    None if medido is None else medido + ganancia, en_medio[-1] if en_medio else None, True, fallo)

    # La salida.
    fallo = _salida_mala(grafo, salida, a_la_vista, tomadas)
    camino.cable("a-salida", puesto=a_la_vista is not None)
    ruta = grafo.ruta(a_la_vista) if a_la_vista else {}
    camino.estacion("salida", t("SALIDA", "OUTPUT"), corto(a_la_vista.titulo) if a_la_vista else t("ninguna", "none"),
                    str(ruta.get("description") or ""), None if medido is None else medido + ganancia, a_la_vista, False, fallo)
    return a_la_vista


def _salida_mala(grafo, salida, a_la_vista, tomadas):
    otras = [n for n in grafo.salidas() if n is not a_la_vista and grafo.disponible(n)]
    for tarjeta, programa in tomadas:
        if a_la_vista is None or tarjeta == grafo.nodos[a_la_vista.id].props.get("alsa.card") or a_la_vista.nombre == CALLADO:
            return corte("salida", t(f"{programa} tiene tomada la tarjeta de sonido para él solo, y mientras tanto nadie más puede sonar ahí. "
                                     f"Ciérralo, o elige JACK o PipeWire en su configuración de audio.",
                                     f"{programa} has the sound card all to itself, so nobody else can play there. "
                                     f"Close it, or choose JACK or PipeWire in its audio settings."))
    if a_la_vista is None:
        apagadas = grafo.tarjetas_apagadas()
        if apagadas:
            ident, nombre, perfil = apagadas[0]
            return corte("salida", t(f"{nombre} está conectada, pero apagada para el sonido.", f"{nombre} is connected, but turned off for sound."),
                         t("Encenderla", "Turn it on"), ("perfil", ident, perfil))
        return corte("salida", t("El equipo no ve ninguna bocina ni interfaz. Conéctala; si ya lo está, prueba en otro puerto.",
                                 "The computer sees no speakers or interface. Connect one; if it already is, try another port."),
                     t("Buscar otra vez", "Look again"), ("reiniciar",))
    if a_la_vista.estado == "error":
        return corte("salida", t(f"{corto(a_la_vista.titulo)} no contesta. Desconéctala y vuelve a conectarla; si no es USB, vuelve a buscarla.",
                                 f"{corto(a_la_vista.titulo)} is not answering. Unplug it and plug it back in; if it is not USB, look for it again."),
                     t("Buscar otra vez", "Look again"), ("reiniciar",))
    if not grafo.disponible(a_la_vista):
        conector = str(grafo.ruta(a_la_vista).get("description") or corto(a_la_vista.titulo))
        texto = t(f"El sonido sale por «{conector}», pero ahí no hay nada conectado.", f"The sound goes out through “{conector}”, but nothing is connected there.")
        if otras:
            return corte("salida", texto, t(f"Usar {corto(otras[0].titulo)}", f"Use {corto(otras[0].titulo)}"), ("usar", otras[0].id))
        return corte("salida", texto)
    return None


def _sin_motor():
    camino = _Camino()
    for i, (ident, rotulo) in enumerate((("programa", t("PROGRAMA", "PROGRAM")), ("suyo", t("SU VOLUMEN", "ITS VOLUME")),
                                         ("equipo", t("EQUIPO", "SYSTEM")))):
        camino.estacion(ident, rotulo, fallo=corte("programa", t("El motor de sonido (PipeWire) está apagado: por eso no suena nada.",
                                                                 "The sound engine (PipeWire) is off: that is why nothing plays."),
                                                   t("Encenderlo", "Turn it on"), ("reiniciar",)) if i == 0 else None)
        camino.cable(f"c{i}")
    camino.estacion("salida", t("SALIDA", "OUTPUT"))
    return camino


def diagnosticar(grafo, elegido, niveles=None, reproductores=(), tomadas=()):
    """El camino completo de lo elegido y dónde se corta.

    niveles: {"programa": dB, "salida": dB, "entrada": [dB por puerto]}; None = todavía no se sabe.
    tomadas: tarjetas que un programa usa sin PipeWire: [(número de tarjeta, programa)].
    """
    niveles = niveles or {}
    puesta = grafo.elegida()
    if not grafo.vivo:
        camino, salida, modo = _sin_motor(), None, "programa"
    elif elegido.startswith("e:"):
        modo = "instrumento"
        camino, salida = _de_un_instrumento(grafo, elegido[2:], niveles, tomadas)
    else:
        modo = "programa"
        camino, salida = _de_un_programa(grafo, elegido[2:], niveles, reproductores, tomadas)
    return {"modo": modo, "elegido": elegido, "estaciones": camino.estaciones, "cables": camino.cables, "corte": camino.corte,
            "espera": camino.espera, "salida": salida.id if salida else None,
            "llega": corto(salida.titulo) if salida and not camino.corte else "",
            "puesta": puesta.id if puesta else None,
            "salidas": [{"id": n.id, "nombre": corto(n.titulo), "conector": str(grafo.ruta(n).get("description") or ""),
                         "elegida": n is salida, "disponible": grafo.disponible(n)} for n in grafo.salidas()]}


def _de_un_programa(grafo, clave, niveles, reproductores, tomadas):
    camino = _Camino()
    nodos = grafo.programas().get(clave) or []
    reproductor = su_reproductor(grafo, clave, reproductores)
    nodo = _principal(grafo, nodos) if nodos else None
    nombre = grafo.programa(nodo) if nodo else reproductor["nombre"] if reproductor else ""
    titulo = str((reproductor or {}).get("titulo") or (nodo.props.get("media.name") if nodo else "") or "")
    titulo = "" if titulo.lower() in ("playback", "audio stream", "audiostream", "playback stream", nombre.lower()) else titulo
    tramo = grafo.camino(nodo) if nodo else []
    conectado = bool(tramo) or bool(nodo and grafo.siguientes(nodo))
    medido = niveles.get("programa") if nodo else None
    play = ("play", reproductor["bus"]) if reproductor and reproductor.get("estado") == "Paused" and reproductor.get("bus") else None

    # 1 · El programa.
    fallo = None
    if nodo is None and reproductor is None:
        fallo = corte("programa", t("Ningún programa está tocando ahora. Pon algo de música, o toca una prueba y mira hasta dónde llega.",
                                    "No program is playing right now. Play some music, or play a test and see how far it gets."),
                      t("Tocar una prueba", "Play a test"), ("probar", None))
    elif nodo is None and reproductor.get("estado") == "Playing":
        fallo = corte("programa", t(f"{nombre} dice que está tocando, pero no manda sonido. Revisa que la pestaña o el video no estén en silencio.",
                                    f"{nombre} says it is playing, but it sends no sound. Check that the tab or the video is not muted."))
    elif nodo is None or nodo.en_pausa or (conectado and nodo.estado in ("suspended", "idle")):
        fallo = corte("programa", t(f"{nombre} está en pausa.", f"{nombre} is paused.") if play
                      else t(f"{nombre} está en pausa. Dale play ahí y la luz avanza.", f"{nombre} is paused. Press play there and the light moves on."),
                      t("Darle play", "Press play") if play else "", play)
    elif medido is not None and medido < HAY_SENAL and not nodo.mudo and nodo.volumen >= CERO:
        fallo = corte("programa", t(f"{nombre} está abierto, pero lo que manda es silencio. Busca el volumen dentro de {nombre}: en un video, la bocina "
                                    f"del reproductor; en un programa de grabación, la pista y el máster.",
                                    f"{nombre} is running, but what it sends is silence. Look for the volume inside {nombre}: in a video, the player’s "
                                    f"speaker button; in a recording program, the track and the master."))
    antes = None if medido is None or not nodo or nodo.ganancia == -math.inf else medido - nodo.ganancia
    camino.estacion("programa", t("PROGRAMA", "PROGRAM"), nombre or t("nadie", "nobody"), titulo, antes, nodo, fallo=fallo)
    camino.cable("a-suyo", puesto=nodo is not None)

    # 2 · Su volumen en la mezcla. Los que tienen sus propios conectores (Ardour) se ajustan adentro.
    adentro = nodo is not None and not nodo.clase
    fallo = nodo and not adentro and _volumen_malo("suyo", nodo, t(f"{nombre} está en silencio en la mezcla del equipo.", f"{nombre} is muted in the system mixer."),
                                   t(f"El volumen de {nombre} está en cero.", f"The volume of {nombre} is at zero."),
                                   t(f"El volumen de {nombre} está muy bajo: {{}}.", f"The volume of {nombre} is very low: {{}}."), SUBIR_PROGRAMA, ())
    camino.estacion("suyo", t("SU VOLUMEN", "ITS VOLUME"), t("adentro", "inside") if adentro else _cuanto(nodo),
                    t(f"se ajusta en {nombre}", f"set in {nombre}") if adentro
                    else t(f"de {nombre}", f"of {nombre}") if nombre else "", medido, nodo, not adentro, fallo or None)

    # 3 · El cable hacia la salida.
    _cable_a_la_salida(grafo, camino, nodo, nombre, tramo)
    return camino, _final(grafo, camino, tramo, niveles, tomadas)


def _cable_a_la_salida(grafo, camino, nodo, nombre, tramo, en_vivo=False):
    fallo = None
    puesta = grafo.elegida()
    destino = puesta if puesta is not None and puesta.salida else (grafo.salidas() or [None])[0]
    if nodo is not None and not tramo and destino is not None:
        ojo = t(" Si es un micrófono, ponte audífonos antes: con bocinas puede chillar.", " If it is a microphone, put on headphones first: with speakers it may howl.")
        fallo = corte("cable", t(f"{nombre} no está conectado a ninguna salida.", f"{nombre} is not connected to any output.") + (ojo if en_vivo else ""),
                      t(f"Conectarlo a {corto(destino.titulo)}", f"Connect it to {corto(destino.titulo)}"), ("conectar", nodo.id, destino.id))
    elif nodo is not None and tramo and puesta is not None and nodo.nombre != PRUEBA:
        final = (grafo.camino(puesta) or [puesta])[-1] if not puesta.de_verdad else puesta
        if tramo[-1] is not final and final.salida:
            fallo = corte("cable", t(f"{nombre} no está saliendo por {corto(final.titulo)}, sino por {corto(tramo[-1].titulo)}.",
                                     f"{nombre} is not playing through {corto(final.titulo)}, but through {corto(tramo[-1].titulo)}."),
                          t(f"Pasarlo a {corto(final.titulo)}", f"Move it to {corto(final.titulo)}"), ("mover", nodo.id, puesta.id), aviso=True)
    camino.cable("a-equipo", puesto=bool(tramo), fallo=fallo)


# ── Un instrumento ───────────────────────────────────────────────────────────
def _de_un_instrumento(grafo, nombre_nodo, niveles, tomadas):
    camino = _Camino()
    entradas = grafo.entradas()
    entrada = next((n for n in entradas if n.nombre == nombre_nodo), entradas[0] if entradas else None)
    oidos = niveles.get("entrada") or []
    puertos = grafo.bocas(entrada) if entrada else []
    fuerte = max(range(len(oidos)), key=lambda i: oidos[i]) if oidos else None
    suena = fuerte is not None and oidos[fuerte] >= HAY_SENAL

    # 1 · La entrada.
    fallo = None
    if entrada is None:
        sin_entrada = grafo.tarjetas_sin_entrada()
        if sin_entrada:
            ident, tarjeta, perfil = sin_entrada[0]
            fallo = corte("entrada", t(f"{tarjeta} está encendida solo para sonar, no para escuchar.", f"{tarjeta} is set up only to play, not to listen."),
                          t("Encender su entrada", "Turn on its input"), ("perfil", ident, perfil))
        else:
            fallo = corte("entrada", t("No veo ninguna entrada de audio. Conecta tu interfaz o un micrófono.",
                                       "I see no audio input. Connect your interface or a microphone."), t("Buscar otra vez", "Look again"), ("reiniciar",))
    else:
        fallo = _volumen_malo("entrada", entrada, t(f"{corto(entrada.titulo)} está en silencio.", f"{corto(entrada.titulo)} is muted."),
                              t(f"La entrada de {corto(entrada.titulo)} está en cero.", f"The input of {corto(entrada.titulo)} is at zero."),
                              t(f"La entrada de {corto(entrada.titulo)} está muy baja: {{}}.", f"The input of {corto(entrada.titulo)} is very low: {{}}."), 1.0, ())
    numero = t(f"entrada {fuerte + 1}", f"input {fuerte + 1}") if suena and len(puertos) > 1 else ""
    camino.estacion("entrada", t("ENTRADA", "INPUT"), corto(entrada.titulo) if entrada else t("ninguna", "none"), numero,
                    oidos[fuerte] if suena else None, entrada, fallo=fallo)

    # Quién lo toma: el primero de la cadena y el último antes de la salida.
    primero, ultimo, tramo, cadena = _quien_escucha(grafo, entrada)
    nombre = " → ".join(dict.fromkeys(grafo.programa(n) for n in cadena)) if cadena else ""

    # 2 · El cable hacia el programa.
    fallo = None
    abierto = _de_guitarra(grafo) if primero is None else None
    if entrada is not None and primero is None:
        if abierto:
            fallo = corte("cable-entrada", t(f"{grafo.programa(abierto)} está abierto, pero no tiene conectado tu instrumento.",
                                             f"{grafo.programa(abierto)} is open, but your instrument is not connected to it."),
                          t("Conectarlo", "Connect it"), ("conectar-entrada", entrada.id, abierto.id, fuerte or 0))
        else:
            fallo = corte("programa", t(f"Tu instrumento llega a {corto(entrada.titulo)}, pero ningún programa lo está tomando.",
                                        f"Your instrument reaches {corto(entrada.titulo)}, but no program is picking it up.") if suena
                          else t(f"Ningún programa está escuchando lo que entra por {corto(entrada.titulo)}.",
                                 f"No program is listening to what comes in through {corto(entrada.titulo)}."),
                          t("Abrir Guitarix", "Open Guitarix"), ("abrir", "guitarix"))
    elif entrada is not None and suena:
        conectados = {puerto for sale, puerto, entra, _, _ in grafo.enlaces if sale == entrada.id and entra == primero.id}
        oye = [i for i, p in enumerate(puertos) if p["id"] in conectados]
        if oye and all(i < len(oidos) and oidos[i] < HAY_SENAL for i in oye):
            fallo = corte("cable-entrada", t(f"Tu instrumento entra por la entrada {fuerte + 1}, pero {grafo.programa(primero)} está escuchando la {oye[0] + 1}.",
                                             f"Your instrument comes in through input {fuerte + 1}, but {grafo.programa(primero)} is listening to input {oye[0] + 1}."),
                          t(f"Conectar la entrada {fuerte + 1}", f"Connect input {fuerte + 1}"), ("conectar-entrada", entrada.id, primero.id, fuerte))
    camino.cable("a-programa", puesto=primero is not None, fallo=fallo if fallo and fallo["lugar"] == "cable-entrada" else None)

    # 3 · El programa.
    fallo = fallo if fallo and fallo["lugar"] == "programa" else None
    medido = niveles.get("programa") if ultimo else None
    if primero is not None and fallo is None:
        if ultimo is None:
            fallo = corte("programa", t(f"{nombre} está tomando tu instrumento, pero no lo manda a las bocinas. Si solo quieres grabar, así está bien; "
                                        f"para oírte, enciende el monitoreo en {nombre}.",
                                        f"{nombre} is picking up your instrument, but does not send it to the speakers. If you only want to record, that is fine; "
                                        f"to hear yourself, turn on monitoring in {nombre}."))
        elif suena and medido is not None and medido < HAY_SENAL:
            fallo = corte("programa", t(f"Tu instrumento entra a {nombre}, pero de ahí no sale nada. Revisa que no esté en silencio ni con el volumen abajo.",
                                        f"Your instrument goes into {nombre}, but nothing comes out. Check that it is not muted or turned down."))
        elif _apagado(ultimo):
            fallo = _volumen_malo("programa", ultimo, t(f"{nombre} está en silencio en la mezcla del equipo.", f"{nombre} is muted in the system mixer."),
                                  t(f"El volumen de {nombre} está en cero.", f"The volume of {nombre} is at zero."), "{}", SUBIR_PROGRAMA, ())
    camino.estacion("programa", t("PROGRAMA", "PROGRAM"), nombre or (grafo.programa(abierto) if abierto else t("nadie", "nobody")), "",
                    medido, ultimo or primero, fallo=fallo)

    # 4 · El cable hacia la salida.
    _cable_a_la_salida(grafo, camino, ultimo, nombre, tramo, en_vivo=True)
    salida = _final(grafo, camino, tramo, niveles, tomadas)
    # Todo está conectado, pero todavía no entra nada: no es una falla, falta que toque.
    if camino.corte is None and entrada is not None and not suena:
        camino.espera = t(f"Si la primera luz no se enciende cuando tocas, revisa el cable, el volumen de tu instrumento y la ganancia de {corto(entrada.titulo)}.",
                          f"If the first light does not turn on when you play, check the cable, the volume of your instrument and the gain of {corto(entrada.titulo)}.")
    if not suena:
        for pieza in (*camino.estaciones, *camino.cables):
            pieza["luz"] = False
    return camino, salida


def _apagado(nodo):
    return bool(nodo.clase) and (nodo.mudo or nodo.volumen < CERO)


def _quien_escucha(grafo, entrada):
    """(primero, último, tramo, cadena): los programas por los que pasa el instrumento hasta la salida."""
    if entrada is None:
        return None, None, [], []
    oyentes = [n for n in grafo.siguientes(entrada) if not IGNORADOS.match(n.nombre) and not IGNORADOS.match(grafo.binario(n))]
    mejor = None
    for n in oyentes:
        tramo = grafo.camino(n)
        if tramo:
            medios = [m for m in tramo[:-1] if not m.clase.startswith("Audio/Sink")]
            candidato = (n, medios[-1] if medios else n, [m for m in tramo if m.clase.startswith("Audio/Sink")], [n, *medios])
            if mejor is None or len(candidato[3]) < len(mejor[3]):
                mejor = candidato
    if mejor:
        return mejor
    for n in oyentes:
        # Los programas que no hablan JACK entran por un lado y salen por otro: mismo dueño, otro nodo.
        clave = clave_de(grafo.programa(n))
        sale = [m for m in grafo.programas().get(clave, []) if m is not n]
        if sale:
            otro = _principal(grafo, sale)
            return n, otro, grafo.camino(otro), [n]
        # Con conectores propios, pero sin cable hacia la salida: sí la tiene, le falta conectarla.
        if grafo.de_jack(n) and grafo.puertos_de(n, True):
            return n, _ultimo_de_la_cadena(grafo, n), [], [n]
    return (oyentes[0], None, [], [oyentes[0]]) if oyentes else (None, None, [], [])


def _ultimo_de_la_cadena(grafo, nodo):
    vistos = {nodo.id}
    while True:
        otros = [n for n in grafo.siguientes(nodo) if n.id not in vistos and grafo.de_jack(n) and grafo.puertos_de(n, True)]
        if not otros:
            return nodo
        nodo = otros[0]
        vistos.add(nodo.id)


def _de_guitarra(grafo, tambien_conectado=False):
    """Un programa abierto que sabe recibir un instrumento. Sin conectar, salvo que se diga."""
    candidatos = [n for n in grafo.nodos.values() if grafo.de_jack(n) and grafo.puertos_de(n, False) and not IGNORADOS.match(n.nombre)
                  and not any(entra == n.id and grafo.nodos.get(sale) is not None and grafo.de_jack(grafo.nodos[sale]) for sale, _, entra, _, _ in grafo.enlaces)]
    if not tambien_conectado:
        ocupados = {entra for sale, _, entra, _, _ in grafo.enlaces if sale in grafo.nodos and grafo.nodos[sale].entrada}
        candidatos = [n for n in candidatos if n.id not in ocupados]
    return min(candidatos, key=lambda n: ("guitarix" not in grafo.binario(n).lower() and "gx_head" not in n.nombre, n.serie)) if candidatos else None


# ── Lo que hay que medir ─────────────────────────────────────────────────────
def puntos_de_medida(grafo, elegido):
    """{"programa": [[puertos]], "salida": [[puertos]], "entrada": [[puerto], [puerto]…]}: cada lista, un canal."""
    if not grafo.vivo:
        return {}
    puntos = {}
    if elegido.startswith("e:"):
        entradas = grafo.entradas()
        entrada = next((n for n in entradas if n.nombre == elegido[2:]), entradas[0] if entradas else None)
        if entrada is None:
            return {}
        puntos["entrada"] = [[p["id"]] for p in grafo.bocas(entrada)[:8]]
        _, nodo, tramo, _ = _quien_escucha(grafo, entrada)
    else:
        nodos = grafo.programas().get(elegido[2:]) or []
        nodo = _principal(grafo, nodos) if nodos else None
        tramo = grafo.camino(nodo) if nodo else []
    if nodo is not None:
        propios = grafo.puertos_de(nodo, True)
        usados = {puerto for sale, puerto, _, _, _ in grafo.enlaces if sale == nodo.id}
        puntos["programa"] = [[p["id"] for p in propios if p["id"] in usados] or [p["id"] for p in propios[:2]]]
    if tramo:
        salida = tramo[-1]
        entran = {puerto for _, _, entra, puerto, _ in grafo.enlaces if entra == salida.id}
        numeros = {grafo.puertos[p]["numero"] for p in entran if p in grafo.puertos}
        monitores = grafo.puertos_de(salida, True, monitor=True)
        puntos["salida"] = [[p["id"] for p in monitores if p["numero"] in numeros] or [p["id"] for p in monitores[:2]]]
    return {clave: canales for clave, canales in puntos.items() if canales and canales[0]}


# ── Tarjetas que alguien usa sin PipeWire ────────────────────────────────────
def tarjetas_tomadas(raiz="/proc"):
    """[(número de tarjeta, programa)] de quien abrió una salida directo por ALSA."""
    tomadas = []
    for archivo in sorted(Path(raiz).glob("asound/card*/pcm*p/sub*/status")):
        try:
            dueno = re.search(r"owner_pid\s*:\s*(\d+)", archivo.read_text())
            if not dueno:
                continue
            hilo = Path(raiz) / dueno.group(1)
            proceso = re.search(r"^Tgid:\s*(\d+)", (hilo / "status").read_text(), re.MULTILINE)
            nombre = (Path(raiz) / (proceso.group(1) if proceso else dueno.group(1)) / "comm").read_text().strip()
        except OSError:
            continue
        if nombre and not nombre.startswith(("pipewire", "wireplumber")):
            tarjeta = int(re.search(r"card(\d+)", str(archivo)).group(1))
            tomadas.append((tarjeta, del_menu(nombre)[0] or nombre))
    return tomadas
