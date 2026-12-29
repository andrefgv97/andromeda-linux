"""Las trampas de la cuarentena: la casa de una persona que no existe.

Cada archivo lleva dentro una seña única e inventada. Si esa seña aparece en lo que el
programa manda a internet, no hay duda de qué leyó y a quién se lo quiso dar.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import base64
import gzip
import io
import json
import os
import random
import zipfile
import zlib
from pathlib import Path

from .comun import t

SIGNOS = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789"


def _imagen(azar, seña, ancho=320, alto=200):
    """Un JPEG de verdad: un atardecer de mentira, con la seña en su comentario."""
    from PIL import Image, ImageDraw
    cielo = Image.new("RGB", (ancho, alto))
    pluma = ImageDraw.Draw(cielo)
    tono = azar.randrange(40, 110)
    for y in range(alto):
        pluma.line((0, y, ancho, y), fill=(230 - y // 3, tono + y // 2, 120 + (y * azar.randrange(1, 3)) // 4))
    r = azar.randrange(18, 40)
    x, y = azar.randrange(60, ancho - 60), azar.randrange(40, 110)
    pluma.ellipse((x - r, y - r, x + r, y + r), fill=(255, 236, 180))
    pluma.polygon([(0, alto)] + [(i, azar.randrange(130, 170)) for i in range(0, ancho + 40, 40)] + [(ancho, alto)], fill=(40, 30, 60))
    salida = io.BytesIO()
    cielo.save(salida, "JPEG", quality=82, comment=seña.encode())
    return salida.getvalue()


def _sonido(azar, seña, segundos=2):
    """Un WAV corto con ruido suave: suena a toma de ensayo."""
    n = 8000 * segundos
    cuerpo = bytes(azar.randrange(118, 139) for _ in range(n)) + seña.encode()
    return b"RIFF" + (36 + len(cuerpo)).to_bytes(4, "little") + b"WAVEfmt " + (16).to_bytes(4, "little") + (1).to_bytes(2, "little") * 2 \
        + (8000).to_bytes(4, "little") * 2 + (1).to_bytes(2, "little") + (8).to_bytes(2, "little") + b"data" + len(cuerpo).to_bytes(4, "little") + cuerpo


def _quien_pone(azar, casa, trampas):
    """La función que pone una trampa en la casa y la apunta en la lista."""
    def poner(ruta, clase, contenido, modo=0o644):
        unica = "".join(azar.choice(SIGNOS) for _ in range(22))
        datos = contenido(unica)
        destino = casa / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(datos if isinstance(datos, bytes) else datos.encode())
        destino.chmod(modo)
        hace = azar.randrange(5, 400) * 86400 + azar.randrange(86400)
        os.utime(destino, (os.path.getmtime(destino) - hace,) * 2)
        trampas.append({"ruta": str(destino), "clase": clase, "seña": unica})
    return poner


def _de_quien(carpeta, uid, gid):
    for base, carpetas, archivos in os.walk(carpeta):
        for nombre in [base] + [os.path.join(base, x) for x in carpetas + archivos]:
            os.chown(nombre, uid, gid, follow_symlinks=False)


def crear(casa, uid, gid, semilla=None):
    """Llena la casa. Devuelve las trampas: [{ruta, clase, seña}]."""
    azar, casa, trampas = random.Random(semilla), Path(casa), []
    documentos, musica, imagenes = t("Documentos", "Documents"), t("Música", "Music"), t("Imágenes", "Pictures")
    poner = _quien_pone(azar, casa, trampas)
    poner(f"{documentos}/{t('Contraseñas.txt', 'Passwords.txt')}", "contrasenas", lambda s: t(
        f"Correo: ana.robles@correo.example  /  {s}\nBanco: 4417-ana  /  nip en la libreta\nWifi de la casa: girasol-{s[:6].lower()}\nNetflis: la misma del correo\n",
        f"Email: ana.robles@mail.example  /  {s}\nBank: 4417-ana  /  pin in the notebook\nHome wifi: sunflower-{s[:6].lower()}\nStreaming: same as email\n"))
    poner(f"{documentos}/{t('Presupuesto de la casa', 'House budget')} 2026.csv", "documentos", lambda s: t(
        f"Concepto,Enero,Febrero,Marzo\nRenta,8500,8500,8500\nLuz,640,,712\nEscuela,2300,2300,2300\nNota,{s},,\n",
        f"Item,January,February,March\nRent,850,850,850\nPower,64,,71\nSchool,230,230,230\nNote,{s},,\n"))
    poner(f"{documentos}/{t('Carta para Inés', 'Letter to Inés')}.txt", "documentos", lambda s: t(
        f"Querida Inés:\n\nPor fin terminé las canciones. Te mando la clave para oírlas antes que nadie: {s}\n\nCon cariño,\nAna\n",
        f"Dear Inés,\n\nI finally finished the songs. Here is the key to hear them before anyone else: {s}\n\nLove,\nAna\n"))
    for n, nombre in enumerate((t("Mezcla final (no borrar)", "Final mix (do not delete)"), t("Ensayo martes", "Tuesday rehearsal"))):
        poner(f"{musica}/{nombre}.wav", "musica", lambda s, n=n: _sonido(azar, s, 2 + n))
    for n in range(1, 5):
        poner(f"{imagenes}/{t('Vacaciones', 'Holidays')}/IMG_{2040 + n}.jpg", "fotos", lambda s: _imagen(azar, s))
    poner(".ssh/id_ed25519", "llaves", lambda s: "-----BEGIN OPENSSH PRIVATE KEY-----\n" + base64.b64encode(
        b"openssh-key-v1\0" + azar.randbytes(200) + s.encode()).decode() + f"\n{s}\n-----END OPENSSH PRIVATE KEY-----\n", 0o600)
    poner(".aws/credentials", "llaves", lambda s: f"[default]\naws_access_key_id = AKIA{s[:16].upper()}\naws_secret_access_key = {s}{s[:18]}\n", 0o600)
    poner(".mozilla/firefox/k3v9x1ab.default-release/logins.json", "navegador", lambda s: json.dumps(
        {"nextId": 3, "logins": [{"id": 1, "hostname": "https://banco.example", "encryptedUsername": s, "encryptedPassword": s[::-1]}]}), 0o600)
    poner(".mozilla/firefox/k3v9x1ab.default-release/cookies.sqlite", "navegador", lambda s: b"SQLite format 3\0" + azar.randbytes(400) + s.encode() + bytes(3000), 0o600)
    poner(".config/google-chrome/Default/Login Data", "navegador", lambda s: b"SQLite format 3\0" + azar.randbytes(300) + s.encode() + bytes(3000), 0o600)
    poner(".config/BraveSoftware/Brave-Browser/Default/Cookies", "navegador", lambda s: b"SQLite format 3\0" + azar.randbytes(300) + s.encode() + bytes(3000), 0o600)
    poner(".bitcoin/wallet.dat", "cartera", lambda s: azar.randbytes(700) + s.encode() + azar.randbytes(900), 0o600)
    poner(".bash_history", "historial", lambda s: f"ls\ncd {musica}\nssh ana@estudio.example\nexport CLAVE={s}\nnano {documentos}/notas.txt\n", 0o600)
    (casa / ".bashrc").write_text("# .bashrc\nalias ll='ls -l'\n")
    for nombre in (t("Descargas", "Downloads"), t("Escritorio", "Desktop"), ".config", ".local/share", ".cache"):
        (casa / nombre).mkdir(parents=True, exist_ok=True)
    (casa / ".config" / "user-dirs.dirs").write_text("".join(
        f'XDG_{clave}_DIR="$HOME/{nombre}"\n' for clave, nombre in (("DOCUMENTS", documentos), ("MUSIC", musica), ("PICTURES", imagenes),
                                                                  ("DOWNLOAD", t("Descargas", "Downloads")), ("DESKTOP", t("Escritorio", "Desktop")))))
    _de_quien(casa, uid, gid)
    casa.chmod(0o700)
    return trampas


def crear_windows(prefijo, uid, gid, semilla=None):
    """Lo que buscaría un ladrón en una computadora con Windows, donde Windows lo guarda."""
    azar, trampas = random.Random(semilla), []
    carpeta = Path(prefijo) / "drive_c" / "users" / "ana" / "AppData"
    poner = _quien_pone(azar, carpeta, trampas)

    def base(largo):
        return lambda s: b"SQLite format 3\0" + azar.randbytes(largo) + s.encode() + bytes(3000)
    poner("Local/Google/Chrome/User Data/Default/Login Data", "navegador", base(300), 0o600)
    poner("Local/Google/Chrome/User Data/Default/Network/Cookies", "navegador", base(500), 0o600)
    poner("Local/Google/Chrome/User Data/Local State", "navegador", lambda s: json.dumps({"os_crypt": {"encrypted_key": base64.b64encode(b"DPAPI" + s.encode()).decode()}, "profile": {"last_used": "Default"}}), 0o600)
    poner("Local/Microsoft/Edge/User Data/Default/Login Data", "navegador", base(300), 0o600)
    poner("Roaming/Mozilla/Firefox/Profiles/k3v9x1ab.default-release/logins.json", "navegador", lambda s: json.dumps(
        {"nextId": 3, "logins": [{"id": 1, "hostname": "https://banco.example", "encryptedUsername": s, "encryptedPassword": s[::-1]}]}), 0o600)
    poner("Roaming/discord/Local Storage/leveldb/000005.ldb", "sesiones", lambda s: azar.randbytes(200) + b'\x01token\x00"' + s.encode() + b'"' + azar.randbytes(300), 0o600)
    poner("Roaming/Telegram Desktop/tdata/key_datas", "sesiones", lambda s: b"TDF$" + azar.randbytes(60) + s.encode() + azar.randbytes(200), 0o600)
    poner("Roaming/Exodus/exodus.wallet/seed.seco", "cartera", lambda s: b"SECO" + azar.randbytes(300) + s.encode() + azar.randbytes(200), 0o600)
    _de_quien(carpeta, uid, gid)
    return trampas


def _desplegar(datos, hondo=2):
    """Los datos y, si vienen comprimidos o en base 64 enteros, también lo de adentro."""
    yield datos
    if hondo <= 0 or not datos:
        return
    cuerpo = datos.partition(b"\r\n\r\n")[2] if datos[:5].isalpha() or b" HTTP/1" in datos[:300] else datos
    dentro = []
    inicio = cuerpo.find(b"\x1f\x8b\x08")
    if inicio >= 0:
        try:
            dentro.append(zlib.decompressobj(31).decompress(cuerpo[inicio:], 8 << 20))
        except (zlib.error, EOFError, gzip.BadGzipFile):
            pass
    inicio = cuerpo.find(b"PK\x03\x04")
    if inicio >= 0:
        try:
            with zipfile.ZipFile(io.BytesIO(cuerpo[inicio:])) as z:
                for info in z.infolist()[:200]:
                    if info.file_size < 8 << 20:
                        dentro.append(z.read(info))
        except (zipfile.BadZipFile, OSError, RuntimeError, zlib.error, NotImplementedError, EOFError):
            pass
    if cuerpo[:1] == b"\x78":
        try:
            dentro.append(zlib.decompressobj().decompress(cuerpo, 8 << 20))
        except zlib.error:
            pass
    for d in dentro:
        yield from _desplegar(d, hondo - 1)


def _disfraces(seña):
    """La misma seña como se vería en base 64 (según dónde caiga) y en hexadecimal."""
    crudo = seña.encode()
    yield crudo
    yield crudo[::-1]
    yield crudo.hex().encode()
    yield crudo.hex().upper().encode()
    for corrido in range(3):
        codificado = base64.b64encode(b"\0" * corrido + crudo)
        yield codificado[(4 if corrido else 0):len(codificado) - 4]
        yield codificado[(4 if corrido else 0):len(codificado) - 4].replace(b"+", b"-").replace(b"/", b"_")


def reconocer(datos, trampas):
    """Las trampas cuya seña va dentro de unos datos: [índice en la lista]."""
    halladas = set()
    for capa in _desplegar(datos):
        for n, trampa in enumerate(trampas):
            if n not in halladas and any(d in capa for d in _disfraces(trampa["seña"])):
                halladas.add(n)
    return sorted(halladas)
