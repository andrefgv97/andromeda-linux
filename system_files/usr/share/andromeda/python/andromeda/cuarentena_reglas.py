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
SECRETAS = {"contrasenas", "llaves", "navegador", "cartera", "historial"}
CLASES = {"contrasenas": ("tus contraseñas", "your passwords"), "llaves": ("tus llaves de acceso", "your access keys"),
          "navegador": ("las sesiones y contraseñas de tu navegador", "your browser's sessions and passwords"),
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
INSTALA_ARRANQUE = {"crontab", "at", "systemctl", "systemd-run"}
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


def juzgar(caso):
    """Del registro de una cuarentena a un veredicto con sus razones.

    caso: {"programa", "casa", "trampas": [{ruta, clase}], "eventos": […], "final": {"trampas": [{ruta, estado, entropia}], "nuevos": [ruta…]},
           "arranco": bool, "texto_para_ia": bool, "segundos"}
    Devuelve {"veredicto", "hallazgos": [{"regla", "nivel", "texto", "pruebas"}], "contactos": […], "resumen": {…}}.
    """
    casa = caso["casa"].rstrip("/")
    clase_de = {tr["ruta"]: tr["clase"] for tr in caso["trampas"]}
    propio = os.path.normpath(caso["programa"])
    eventos = caso["eventos"]
    hallazgos, contactos, orden_contactos = [], {}, []

    def corta(ruta):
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
    envios_tras_leer, bajadas, conchas = 0, [], []
    for e in eventos:
        que, ruta = e.get("que"), e.get("ruta", "")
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
            if nombre in PODERES:
                poderes.append(" ".join(args)[:200] or nombre)
            if nombre in ANTIVIGILANCIA:
                vigila.append(nombre)
            if nombre in ("curl", "wget"):
                bajadas.append((e.get("ppid"), e["hora"]))
            elif nombre in ("sh", "bash", "zsh", "dash") and (len(args) == 1 or args[1:] in (["-s"], ["-"])):
                conchas.append((e.get("ppid"), e["hora"]))         # sin guion: obedece lo que le llegue
            if nombre in FOTOGRAFIA:
                pantalla.append(" ".join(args)[:200] or nombre)
            if e.get("raiz") and nombre not in PODERES:
                de_raiz.append(" ".join(args)[:200] or ruta)
            if nombre in INSTALA_ARRANQUE and not (nombre == "systemctl" and not {"enable", "link", "start"} & set(args)):
                para_arrancar.append(" ".join(args)[:200])
            if ruta in creados and ruta != propio and ".mount_" not in ruta and "squashfs-root" not in ruta:
                ejecutados_propios.append(corta(ruta))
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
        hallar("robo", PELIGROSO, t(f"Leyó {nombres(clases)} y lo mandó a {quienes}.", f"It read {nombres(clases)} and sent it to {quienes}."),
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
    # 4. Se instaló para volver.
    if para_arrancar:
        hallar("arranque", SOSPECHOSO, t("Se instaló para arrancar solo cada vez que entres.", "It set itself up to start every time you log in."), para_arrancar)
    # 5. Pidió más poderes, o se los tomó.
    if de_raiz:
        hallar("administrador", PELIGROSO, t("Consiguió permisos de administrador por una puerta trasera.", "It got administrator permissions through a back door."), de_raiz)
    if poderes:
        hallar("poderes", SOSPECHOSO, t("Intentó conseguir permisos de administrador.", "It tried to get administrator permissions."), poderes)
    # 6. Trajo otro programa y lo ejecutó.
    if ejecutados_propios:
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
    # 10. Para saber, no para juzgar.
    otras = [c for c in ("documentos", "musica", "fotos") if c in leidas]
    if otras and not robado:
        hallar("leyo", "dato", t(f"Abrió {nombres(otras)}.", f"It opened {nombres(otras)}."), [corta(r) for c in otras for r in leidas[c]])
    if orden_contactos:
        ilegibles = [n for n in orden_contactos if any(e.get("que") == "manda" and e.get("a") == n and e.get("ilegible") for e in eventos)]
        detalle = t(" Parte iba cifrada y no se pudo leer.", " Some of it was encrypted and could not be read.") if ilegibles else ""
        hallar("contactos", "dato", t(f"Quiso conectarse a {cuantos(len(orden_contactos), 'lugar', 'lugares')} de internet.{detalle}",
                                      f"It tried to connect to {cuantos(len(orden_contactos), 'place', 'places')} on the internet.{detalle}"), orden_contactos)

    # Varias sospechas fuertes juntas pesan como una certeza.
    fuertes = {h["regla"] for h in hallazgos if h["nivel"] == SOSPECHOSO} & {"secretos", "arranque", "poderes", "otro-programa", "se-borra", "engana-ia", "baja-y-ejecuta"}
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
