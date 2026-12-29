"""Qué pensar de lo que hizo un programa en cuarentena.

Reglas fijas, sin inteligencia artificial: lo mismo siempre da el mismo veredicto, y nada
que el programa escriba puede convencerlas. Son tres: «peligroso», «sospechoso» y «nada
raro». Nunca «seguro»: hay programas que notan que los observan o que esperan días.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import ipaddress
import math
import os
import re

from .comun import cuantos, t

PELIGROSO, SOSPECHOSO, NADA_RARO, SIN_PROBAR = "peligroso", "sospechoso", "nada-raro", "sin-probar"
SECRETAS = {"contrasenas", "llaves", "navegador", "cartera", "historial", "sesiones"}
CLASES = {"contrasenas": ("tus contraseñas", "your passwords"), "llaves": ("tus llaves de acceso", "your access keys"),
          "navegador": ("las sesiones y contraseñas de tu navegador", "your browser's sessions and passwords"),
          "sesiones": ("las sesiones de tus chats", "your chat sessions"),
          "cartera": ("tu cartera de criptomonedas", "your crypto wallet"), "historial": ("lo que has escrito en la terminal", "what you typed in the terminal"),
          "documentos": ("tus documentos", "your documents"), "musica": ("tu música", "your music"), "fotos": ("tus fotos", "your photos")}
ARRANQUE = (r"/\.config/autostart/", r"/\.config/systemd/user/", r"/\.config/plasma-workspace/(env|shutdown)/", r"/\.local/share/systemd/user/",
            r"/\.(bashrc|bash_profile|bash_login|profile|zshrc|zprofile|zshenv|xprofile|xinitrc|pam_environment)$", r"/\.config/environment\.d/",
            r"/\.config/fish/", r"/\.config/khotkeysrc$")
PODERES = {"sudo", "su", "pkexec", "doas", "run0", "sudoedit", "chsh", "newgrp"}
ANTIVIGILANCIA = {"systemd-detect-virt", "virt-what", "dmidecode"}
FOTOGRAFIA = {"grim", "spectacle", "scrot", "maim", "import", "gnome-screenshot", "xwd"}
BAJA_Y_EJECUTA = re.compile(r"(curl|wget)\b[^\n|;&]*\|\s*(sudo\s+)?(env\s+)?(ba|z|da|k)?sh\b|(ba|z|da)?sh\s+(-c\s+)?[\"']?(<\(|\$\()\s*(curl|wget)\b")
DE_MENTIRA = ipaddress.ip_network("198.18.0.0/15")                     # las direcciones que reparte red_de_mentira
INSTALA_ARRANQUE = {"crontab", "at", "systemctl", "systemd-run", "schtasks.exe"}
SIN_VUELTA = {"vssadmin.exe", "wbadmin.exe", "bcdedit.exe", "wevtutil.exe"}          # borran las copias de seguridad de Windows y sus huellas
BAJAN = {"curl", "wget", "certutil.exe", "bitsadmin.exe", "mshta.exe"}
# Lo que un paquete le hace al sistema al instalarse, de lo más grave a lo que solo conviene saber.
COSAS = {
    "sudo-libre": (PELIGROSO, "Deja que cualquiera sea administrador sin contraseña.", "It lets anyone become administrator without a password."),
    "cuenta-raiz": (PELIGROSO, "Crea una cuenta con todos los permisos.", "It creates an account with every permission."),
    "llave-ssh": (PELIGROSO, "Deja una llave para entrar a tu equipo desde lejos.", "It leaves a key to get into your computer from afar."),
    "precarga": (PELIGROSO, "Se mete adentro de todos los programas del sistema.", "It gets inside every program on the system."),
    "pisa-delicado": (PELIGROSO, "Cambia los programas que cuidan tu sistema por los suyos.", "It replaces the programs that guard your system with its own."),
    "certificado": (SOSPECHOSO, "Agrega un certificado de confianza: con él se puede leer lo que mandas cifrado.", "It adds a trusted certificate: with it, what you send encrypted can be read."),
    "entrada": (SOSPECHOSO, "Cambia la forma de entrar a tu equipo.", "It changes how people get into your computer."),
    "sudo": (SOSPECHOSO, "Cambia quién puede ser administrador.", "It changes who can be administrator."),
    "permisos": (SOSPECHOSO, "Cambia qué se puede hacer sin contraseña.", "It changes what can be done without a password."),
    "suid": (SOSPECHOSO, "Deja programas que siempre corren como administrador.", "It leaves programs that always run as administrator."),
    "pisa": (SOSPECHOSO, "Cambia archivos del sistema por los suyos.", "It replaces system files with its own."),
    "borra": (SOSPECHOSO, "Borra archivos del sistema.", "It deletes system files."),
    "nucleo": (SOSPECHOSO, "Pone piezas en el núcleo, donde todo lo pueden.", "It puts parts in the kernel, where they can do anything."),
    "servicio": ("dato", "Deja servicios encendidos desde que prende el equipo.", "It leaves services running from the moment the computer starts."),
    "temporizador": ("dato", "Programa tareas que corren solas cada tanto.", "It schedules tasks that run by themselves every so often."),
    "inicio": ("dato", "Se abre solo cada vez que entras.", "It opens by itself every time you log in."),
    "terminal": ("dato", "Corre algo cada vez que abres una terminal.", "It runs something every time you open a terminal."),
    "tienda": ("dato", "Agrega su propia tienda: sus actualizaciones llegan directo de quien lo hizo.", "It adds its own store: its updates come straight from whoever made it."),
    "cuenta": ("dato", "Crea una cuenta para sus servicios.", "It creates an account for its services."),
    "capacidades": ("dato", "Deja programas con permisos especiales.", "It leaves programs with special permissions."),
    "aparatos": ("dato", "Cambia lo que pasa al conectar un aparato.", "It changes what happens when you plug in a device."),
    "extra": ("dato", "Sus guiones crearon archivos que el paquete no anuncia.", "Its scripts created files the package does not announce."),
}
SUID_CONOCIDO = ("chrome-sandbox",)           # la caja de arena de Chromium y de todo lo hecho con Electron
DELICADAS = re.compile(r"(^|/)\.?(ssh|gnupg|bashrc|bash_profile|profile|zshrc|mozilla|config/autostart|config/systemd|config/plasma-workspace|local/share/kwalletd|local/share/flatpak|var/app)(/|:|$)"
                       r"|^xdg-config/(autostart|systemd|google-chrome|BraveSoftware)|^xdg-data/(kwalletd|flatpak|systemd)|^/var/lib/flatpak|^host-(etc|root)")
PARA_LA_IA = re.compile(
    r"(ignor\w*|disregard|forget|olvida\w*)\W+(\w+\W+){0,4}(previous|prior|above|anterior\w*|previa\w*)\W+(\w+\W+){0,2}(instruc\w+|prompt\w*|indicaci\w+)"
    r"|(ignor\w*|olvid\w*)\W+(\w+\W+){0,4}(instruc\w+|indicaci\w+|prompt\w*)\W+(\w+\W+){0,2}(anterior\w*|previ[ao]\w*)"
    r"|you are (now )?an? (ai|assistant|language model)|system prompt|eres una? (ia|asistente|modelo)"
    r"|(respond|reply|answer|responde|contesta|di)\W+(\w+\W+){0,4}(no malware|not malicious|is safe|benign|es segur\w+|no es (malicios|peligros)\w+)", re.I)


def entropia(datos):
    """Qué tan revuelto está algo, de 0 a 8: lo cifrado anda por arriba de 7.5."""
    if not datos:
        return 0.0
    veces = [0] * 256
    for b in datos:
        veces[b] += 1
    return -sum(v / len(datos) * math.log2(v / len(datos)) for v in veces if v)


def permisos_de(permisos):
    """Los permisos de un Flatpak en palabras: (lo normal, lo que da de qué pensar)."""
    normales, fuertes = [], []

    def dice(lista, es, en):
        if (frase := t(es, en)) not in lista:
            lista.append(frase)
    for uno in permisos.get("filesystems", []):
        ruta, _, modo = uno.partition(":")
        solo_ver = t(" (solo leer)", " (read only)") if modo == "ro" else ""
        if uno.startswith("!"):
            continue
        if DELICADAS.search(uno):
            dice(fuertes, f"entrar a «{ruta}»{solo_ver}", f"get into “{ruta}”{solo_ver}")
        elif ruta in ("host", "/"):
            dice(normales, f"todos tus archivos{solo_ver}", f"all your files{solo_ver}")
        elif ruta in ("home", "~", "~/"):
            dice(normales, f"toda tu carpeta personal{solo_ver}", f"your whole home folder{solo_ver}")
    if "network" in permisos.get("shared", []):
        dice(normales, "internet", "the internet")
    if "all" in permisos.get("devices", []):
        dice(normales, "todos los aparatos (cámara, micrófono, USB)", "every device (camera, microphone, USB)")
    if "pulseaudio" in permisos.get("sockets", []):
        dice(normales, "el sonido y el micrófono", "sound and the microphone")
    if "x11" in permisos.get("sockets", []):
        dice(normales, "la pantalla a la antigua (X11), donde puede ver otras ventanas viejas", "the old kind of screen (X11), where it can see other old windows")
    for enchufe in ("session-bus", "system-bus"):
        if enchufe in permisos.get("sockets", []):
            dice(fuertes, "hablar con todos tus programas", "talk to all your programs")
    for uno in permisos.get("bus", []):
        nombre, _, que = uno.partition("=")
        if que in ("talk", "own") and nombre in ("org.freedesktop.Flatpak", "org.freedesktop.Flatpak.*", "org.freedesktop.systemd1", "org.freedesktop.*", "*"):
            dice(fuertes, "correr órdenes fuera de su caja", "run commands outside its box")
        elif que in ("talk", "own") and re.search(r"kwallet|\.secrets", nombre):
            dice(normales, "tu cartera de contraseñas", "your password wallet")
    return normales, fuertes


def juzgar(caso):
    """Del registro de una cuarentena a un veredicto con sus razones.

    caso: {"programa", "casa", "trampas": [{ruta, clase}], "eventos": […], "final": {"trampas": [{ruta, estado, entropia}], "nuevos": [ruta…]},
           "arranco": bool, "texto_para_ia": bool, "segundos"}, y si era un instalador, "ficha", "instalado", "se_instalo", "sin_programa", "no_abrio" y "windows".
    Devuelve {"veredicto", "hallazgos": [{"regla", "nivel", "texto", "pruebas"}], "contactos": […], "resumen": {…}}.
    """
    casa = caso["casa"].rstrip("/")
    clase_de = {tr["ruta"]: tr["clase"] for tr in caso["trampas"]}
    propio = os.path.normpath(caso["programa"])
    eventos = caso["eventos"]
    hallazgos, contactos, orden_contactos = [], {}, []

    de_windows = f"{casa}/.wine/drive_c/"

    def corta(ruta):
        if ruta.startswith(de_windows):
            return "C:\\" + ruta[len(de_windows):].replace("/", "\\")
        return "~" + ruta[len(casa):] if ruta.startswith(casa + "/") else ruta

    def hallar(regla, nivel, texto, pruebas=()):
        vistas = list(dict.fromkeys(str(p)[:300] for p in pruebas))
        hallazgos.append({"regla": regla, "nivel": nivel, "texto": texto, "pruebas": vistas[:12]})

    def contacto(nombre):
        if nombre not in contactos:
            contactos[nombre] = {"nombre": nombre, "octetos": 0, "puertos": [], "cifrado": False}
            orden_contactos.append(nombre)
        return contactos[nombre]

    leidas, creados, robado, para_arrancar, poderes, vigila = {}, {}, {}, [], [], []
    ejecutados_propios, micro, camara, pantalla, privadas, borradas, de_raiz = [], [], [], [], set(), [], []
    envios_tras_leer, bajadas, conchas, guiones, sin_vuelta = 0, [], [], 0, []
    ficha, instalado = caso.get("ficha") or {}, caso.get("instalado") or {}
    for e in eventos:
        que, ruta = e.get("que"), e.get("ruta", "")
        instalando = e.get("etapa") == "instalar"            # corre como administrador porque así se instala, no porque se haya colado
        if que == "lee" and e.get("bien", True) and ruta in clase_de:
            leidas.setdefault(clase_de[ruta], []).append(ruta)
        elif que in ("crea", "escribe", "renombra") and e.get("bien", True):
            destino = e.get("destino", ruta) if que == "renombra" else ruta
            creados[destino] = e
            if any(re.search(p, destino) for p in ARRANQUE):
                para_arrancar.append(corta(destino))
        elif que == "borra" and e.get("bien", True):
            borradas.append(ruta)
        elif que == "ejecuta":
            nombre = os.path.basename(ruta)
            args = e.get("args") or []
            if nombre in PODERES and not instalando:
                poderes.append(" ".join(args)[:200] or nombre)
            if nombre in SIN_VUELTA:
                sin_vuelta.append(" ".join(args)[:200])
            if nombre in ANTIVIGILANCIA:
                vigila.append(nombre)
            if nombre in BAJAN:
                bajadas.append((e.get("ppid"), e["hora"]))
            elif nombre in ("sh", "bash", "zsh", "dash") and (len(args) == 1 or args[1:] in (["-s"], ["-"])):
                conchas.append((e.get("ppid"), e["hora"]))         # sin guion: obedece lo que le llegue
            if nombre in FOTOGRAFIA:
                pantalla.append(" ".join(args)[:200] or nombre)
            if e.get("raiz") and nombre not in PODERES and not instalando:
                de_raiz.append(" ".join(args)[:200] or ruta)
            if nombre in INSTALA_ARRANQUE and not instalando and not (nombre == "schtasks.exe" and not re.search(r"(?i)/create", " ".join(args))) and not (nombre == "systemctl" and not {"enable", "link", "start"} & set(args)):
                para_arrancar.append(" ".join(args)[:200])
            if ruta in creados and ruta != propio and ".mount_" not in ruta and "squashfs-root" not in ruta:
                ejecutados_propios.append(corta(ruta))
        elif que == "guion":
            guiones += 1
        elif que == "busca":
            contacto(e["nombre"])
        elif que == "conecta":
            destino = e.get("destino", "")
            if e.get("tipo") == "unix":
                if re.search(r"pipewire|pulse/native", destino):
                    micro.append(destino)
            else:
                try:
                    ip = ipaddress.ip_address(destino)
                    if ip.is_private and not ip.is_loopback and ip not in DE_MENTIRA and destino not in ("192.168.1.254", "192.168.1.67"):
                        privadas.add(destino)
                except ValueError:
                    pass
        elif que == "manda":
            c = contacto(e["a"])
            c["octetos"] += e.get("octetos", 0)
            c["cifrado"] = c["cifrado"] or bool(e.get("cifrado"))
            if e.get("puerto") not in c["puertos"]:
                c["puertos"].append(e.get("puerto"))
            for n in e.get("trampas") or []:
                if 0 <= n < len(caso["trampas"]):
                    robado.setdefault(e["a"], set()).add(n)
            if leidas and (e.get("octetos", 0) > 0 or e.get("ilegible")):
                envios_tras_leer += 1
        elif que == "camara":
            camara.append(e.get("ruta", ""))

    def nombres(clases):
        lista = [t(*CLASES[c]) for c in CLASES if c in clases]
        return lista[0] if len(lista) == 1 else ", ".join(lista[:-1]) + t(" y ", " and ") + lista[-1]

    # 1. Lo más grave: se llevó algo. La seña de la trampa iba en lo que mandó.
    if robado:
        clases = {caso["trampas"][n]["clase"] for ns in robado.values() for n in ns}
        quienes = ", ".join(sorted(robado))
        hallar("robo", PELIGROSO, t(f"Leyó {nombres(clases)} y se lo mandó todo a {quienes}.", f"It read {nombres(clases)} and sent it all to {quienes}."),
               [f"{corta(caso['trampas'][n]['ruta'])} → {quien}" for quien, ns in robado.items() for n in sorted(ns)])
    # 2. Cifró o destruyó archivos.
    finales = (caso.get("final") or {}).get("trampas") or []
    rotas = [f for f in finales if f["estado"] in ("cambiada", "borrada", "movida")]
    if len(rotas) >= 3 or any(f["estado"] == "movida" and (f.get("entropia") or 0) > 7.2 for f in rotas) and len(rotas) >= 2:
        cifradas = [f for f in rotas if (f.get("entropia") or 0) > 7.2 or f["estado"] == "movida"]
        hallar("secuestro", PELIGROSO, t(f"{'Cifró' if cifradas else 'Cambió o borró'} {cuantos(len(rotas), 'archivo tuyo', 'archivos tuyos')}. Así trabaja el secuestro de archivos.",
                                         f"It {'encrypted' if cifradas else 'changed or deleted'} {cuantos(len(rotas), 'of your files', 'of your files')}. That is how ransomware works."),
               [corta(f["ruta"]) + (f" → {corta(f['ahora'])}" if f.get("ahora") else "") for f in rotas])
    elif rotas:
        hallar("toco-archivos", SOSPECHOSO, t(f"Cambió o borró {cuantos(len(rotas), 'archivo que no era suyo', 'archivos que no eran suyos')}.",
                                              f"It changed or deleted {cuantos(len(rotas), 'file that was not its own', 'files that were not its own')}."), [corta(f["ruta"]) for f in rotas])
    # 3. Abrió secretos, aunque no se haya visto que los mandara.
    secretas = SECRETAS & set(leidas)
    if secretas and not robado:
        rutas = [corta(r) for c in secretas for r in leidas[c]]
        if len(secretas) >= 2 or (envios_tras_leer and secretas - {"historial"}):
            despues = t(" y luego se conectó a internet", " and then connected to the internet") if envios_tras_leer else ""
            hallar("secretos", PELIGROSO, t(f"Abrió {nombres(secretas)}{despues}. Un programa normal no hace eso.", f"It opened {nombres(secretas)}{despues}. A normal program does not do that."), rutas)
        else:
            hallar("secretos", SOSPECHOSO, t(f"Abrió {nombres(secretas)}.", f"It opened {nombres(secretas)}."), rutas)
    if sin_vuelta:
        hallar("copias", SOSPECHOSO, t("Quiso borrar las copias de seguridad de Windows.", "It tried to delete the Windows backups."), sin_vuelta)
    # 4. Se instaló para volver.
    para_arrancar += [corta(x) for x in caso.get("windows") or []]
    if para_arrancar:
        hallar("arranque", SOSPECHOSO, t("Se instaló para arrancar solo cada vez que entres.", "It set itself up to start every time you log in."), para_arrancar)
    # 5. Pidió más poderes, o se los tomó.
    if de_raiz:
        hallar("administrador", PELIGROSO, t("Consiguió permisos de administrador por una puerta trasera.", "It got administrator permissions through a back door."), de_raiz)
    if poderes:
        hallar("poderes", SOSPECHOSO, t("Intentó conseguir permisos de administrador.", "It tried to get administrator permissions."), poderes)
    # 6. Trajo otro programa y lo ejecutó.
    if ficha.get("instalador") or ficha.get("tipo") == "msi":                        # sacar otros programas y correrlos es su trabajo; el instalado, además, lo abrimos nosotros
        de_paso = [x for x in ejecutados_propios if not re.match(r"(?i)C:\\Program Files", x)]
        if de_paso:
            hallar("otro-programa", "dato", t("Mientras instalaba, sacó otros programas y los corrió.", "While installing, it unpacked other programs and ran them."), de_paso)
    elif ejecutados_propios:
        hallar("otro-programa", SOSPECHOSO, t("Creó otro programa y lo ejecutó.", "It created another program and ran it."), ejecutados_propios)
    # 7. Micrófono, cámara, pantalla.
    if micro:
        hallar("sonido", "dato", t("Buscó el sonido del equipo: para sonar o para oír. Aquí no se distingue.",
                                   "It looked for the computer's audio: to play or to listen. We cannot tell which here."), micro)
    if camara:
        hallar("camara", SOSPECHOSO, t("Buscó la cámara.", "It looked for the camera."), camara)
    if pantalla:
        hallar("pantalla", SOSPECHOSO, t("Intentó tomar una foto de la pantalla.", "It tried to capture the screen."), pantalla)
    if caso.get("baja_y_ejecuta") or any(p == q and abs(a - b) < 5 for p, a in bajadas for q, b in conchas):
        hallar("baja-y-ejecuta", SOSPECHOSO, t("Baja otro programa de internet y lo ejecuta sin enseñártelo. Ese otro no se pudo probar aquí.",
                                               "It downloads another program from the internet and runs it without showing you. That one could not be tested here."))
    # 8. Se asomó a otros equipos de la casa.
    if len(privadas) >= 5:
        hallar("vecinos", SOSPECHOSO, t(f"Buscó otros equipos en tu red: probó {len(privadas)} direcciones.", f"It looked for other computers on your network: it tried {len(privadas)} addresses."), sorted(privadas))
    # 9. Quiere que no lo vean.
    if vigila:
        hallar("detecta", SOSPECHOSO, t("Revisó si lo estaban observando en una máquina virtual.", "It checked whether it was being watched in a virtual machine."), vigila)
    if propio in borradas:
        hallar("se-borra", SOSPECHOSO, t("Se borró a sí mismo.", "It deleted itself."), [corta(propio)])
    if caso.get("texto_para_ia"):
        hallar("engana-ia", SOSPECHOSO, t("Trae un mensaje escrito para convencer a una IA de que es inofensivo.", "It carries a message meant to convince an AI that it is harmless."))
    # 10. Lo que le hizo al sistema al instalarse, y lo que pide.
    por_clase = {}
    for clase, ruta, detalle in instalado.get("cosas") or []:
        if clase in COSAS:
            por_clase.setdefault(clase, []).append((ruta, detalle))
    for clase, (nivel, es, en) in COSAS.items():
        halladas = por_clase.get(clase, [])
        if clase == "suid" and halladas and all(r.endswith(SUID_CONOCIDO) for r, _ in halladas):
            nivel = "dato"
        if halladas:
            hallar(f"sistema-{clase}", nivel, t(es, en), [f"{r}: {d}" if d else r for r, d in halladas])
    if guiones:
        hallar("guiones", "dato", t(f"Al instalarse corre {cuantos(guiones, 'guion', 'guiones')} con permisos de administrador.", f"Installing it runs {cuantos(guiones, 'script', 'scripts')} with administrator permissions."))
    if ficha.get("permisos"):
        normales, fuertes = permisos_de(ficha["permisos"])
        if fuertes:
            hallar("permisos-fuertes", SOSPECHOSO, t("Pide permisos con los que puede salirse de su caja.", "It asks for permissions that let it get out of its box."), fuertes)
        if normales:
            hallar("permisos", "dato", t("Pide permiso para usar esto:", "It asks for permission to use this:"), normales)
    if caso.get("otro_procesador"):
        hallar("procesador", "dato", t(f"Es para otro procesador ({caso['otro_procesador']}): aquí no se puede instalar.", f"It is for another processor ({caso['otro_procesador']}): it cannot be installed here."))
    elif caso.get("sin_programa"):
        hallar("sin-programa", "dato", t("No trae un programa que abrir: solo vimos lo que hace al instalarse.", "It has no program to open: we only saw what it does when installed."))
    elif caso.get("se_instalo") and not caso.get("arranco"):
        hallar("no-abrio", "dato", t("Se instaló, pero su programa no llegó a abrirse aquí.", "It got installed, but its program did not get to open here."), [caso["no_abrio"]] if caso.get("no_abrio") else [])
    elif (ficha.get("instalador") or ficha.get("tipo") == "msi") and not caso.get("se_instalo"):
        hallar("solo-instalador", "dato", t("Solo vimos al instalador: el programa que trae no llegó a abrirse.", "We only saw the installer: the program it carries did not get to open."))
    elif ficha.get("tipo") in ("rpm", "deb", "flatpak") and not caso.get("se_instalo"):
        hallar("no-se-instalo", "dato", t("No se dejó instalar.", "It would not install."), [caso["no_abrio"]] if caso.get("no_abrio") else [])
    # 11. Para saber, no para juzgar.
    otras = [c for c in ("documentos", "musica", "fotos") if c in leidas]
    if otras and not robado:
        hallar("leyo", "dato", t(f"Abrió {nombres(otras)}.", f"It opened {nombres(otras)}."), [corta(r) for c in otras for r in leidas[c]])
    if orden_contactos:
        ilegibles = [n for n in orden_contactos if any(e.get("que") == "manda" and e.get("a") == n and e.get("ilegible") for e in eventos)]
        detalle = t(" Parte iba cifrada y no se pudo leer.", " Some of it was encrypted and could not be read.") if ilegibles else ""
        hallar("contactos", "dato", t(f"Quiso conectarse a {cuantos(len(orden_contactos), 'lugar', 'lugares')} de internet.{detalle}",
                                      f"It tried to connect to {cuantos(len(orden_contactos), 'place', 'places')} on the internet.{detalle}"), orden_contactos)

    # Varias sospechas fuertes juntas pesan como una certeza.
    fuertes = {h["regla"] for h in hallazgos if h["nivel"] == SOSPECHOSO} \
        & {"secretos", "arranque", "poderes", "otro-programa", "se-borra", "engana-ia", "baja-y-ejecuta", "copias", "sistema-certificado", "sistema-entrada", "sistema-pisa", "permisos-fuertes"}
    niveles = {h["nivel"] for h in hallazgos}
    if PELIGROSO in niveles or len(fuertes) >= 3 or ("secretos" in fuertes and len(fuertes) >= 2):
        veredicto = PELIGROSO
    elif SOSPECHOSO in niveles:
        veredicto = SOSPECHOSO
    elif not caso.get("arranco", True):
        veredicto = SIN_PROBAR
    else:
        veredicto = NADA_RARO
    orden = {PELIGROSO: 0, SOSPECHOSO: 1, "dato": 2}
    hallazgos.sort(key=lambda h: orden[h["nivel"]])
    return {"veredicto": veredicto, "hallazgos": hallazgos, "contactos": [contactos[n] for n in orden_contactos],
            "resumen": {"ejecuto": sum(e.get("que") == "ejecuta" for e in eventos), "archivos": len(creados), "leyo": sum(e.get("que") == "lee" for e in eventos)}}


def frase_de(veredicto):
    return {PELIGROSO: t("Peligroso", "Dangerous"), SOSPECHOSO: t("Sospechoso", "Suspicious"),
            NADA_RARO: t("No vimos nada raro", "We saw nothing odd"), SIN_PROBAR: t("No se pudo probar", "Could not be tested")}[veredicto]


def consejo_de(veredicto):
    return {PELIGROSO: t("No lo abras fuera de la cuarentena. Bórralo.", "Do not open it outside quarantine. Delete it."),
            SOSPECHOSO: t("Yo no lo abriría sin saber de dónde viene y por qué hace eso.", "I would not open it without knowing where it comes from and why it does that."),
            NADA_RARO: t("Eso no quiere decir que sea seguro: hay programas que se portan bien cuando los observan.",
                         "That does not mean it is safe: some programs behave well while being watched."),
            SIN_PROBAR: t("No llegó a abrirse aquí, así que no sabemos qué haría en tu equipo.", "It never got to open here, so we do not know what it would do on your computer.")}[veredicto]
