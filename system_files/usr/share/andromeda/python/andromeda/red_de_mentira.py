"""Un internet de mentira, dentro de la máquina de cuarentena.

Contesta a cualquier nombre y acepta cualquier conexión, para que el programa crea que
logró lo que quería. Anota a quién buscó y qué mandó. No hay tarjeta de red de verdad:
nada de esto sale de la máquina desechable, y la máquina no tiene por dónde salir.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import ipaddress
import re
import socket
import ssl
import struct
import tempfile
import threading
import time

TOPE = 1 << 20                   # de cada conexión se guarda hasta 1 MB
SO_ORIGINAL_DST = 80
RESOLUTOR = "127.0.0.53"                                    # donde pregunta un Fedora normal
AUTORIDAD, HUELLA = "Raiz de confianza", "05f02c1c"        # el nombre de la autoridad y la huella con que OpenSSL la busca


def nombre_dns(paquete, lugar=12):
    """El nombre por el que pregunta un paquete DNS y dónde termina."""
    partes = []
    while lugar < len(paquete) and paquete[lugar]:
        largo = paquete[lugar]
        if largo & 0xC0:
            return "", lugar + 2
        partes.append(paquete[lugar + 1:lugar + 1 + largo].decode("ascii", "replace"))
        lugar += 1 + largo
    return ".".join(partes).lower(), lugar + 1


def sni(saludo):
    """El nombre del servidor dentro de un saludo de TLS (ClientHello); vacío si no viene."""
    try:
        if saludo[0] != 0x16:
            return ""
        i = 5 + 4 + 2 + 32
        i += 1 + saludo[i]
        i += 2 + struct.unpack_from(">H", saludo, i)[0]
        i += 1 + saludo[i]
        fin = i + 2 + struct.unpack_from(">H", saludo, i)[0]
        i += 2
        while i + 4 <= min(fin, len(saludo)):
            tipo, largo = struct.unpack_from(">HH", saludo, i)
            if tipo == 0:
                cuanto = struct.unpack_from(">H", saludo, i + 7)[0]
                return saludo[i + 9:i + 9 + cuanto].decode("ascii", "replace").lower()
            i += 4 + largo
    except (IndexError, struct.error):
        pass
    return ""


class Autoridad:
    """Certificados al vuelo para poder leer lo que el programa manda cifrado. La autoridad se
    crea en cada cuarentena, vive en la memoria de la máquina y muere con ella."""

    def __init__(self):
        import datetime
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.x509.oid import NameOID
        self._x509, self._hashes, self._serial, self._ec = x509, hashes, serialization, ec
        self._ahora = datetime.datetime.now(datetime.timezone.utc)
        self._dia = datetime.timedelta(days=1)
        self._oid = NameOID
        self.llave = ec.generate_private_key(ec.SECP256R1())
        quien = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, AUTORIDAD)])
        self.certificado = (x509.CertificateBuilder().subject_name(quien).issuer_name(quien).public_key(self.llave.public_key())
                            .serial_number(x509.random_serial_number()).not_valid_before(self._ahora - self._dia).not_valid_after(self._ahora + 30 * self._dia)
                            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
                            .add_extension(x509.SubjectKeyIdentifier.from_public_key(self.llave.public_key()), critical=False)
                            .add_extension(x509.KeyUsage(True, False, False, False, False, True, True, False, False), critical=True)
                            .sign(self.llave, hashes.SHA256()))
        self._listos = {}
        self._candado = threading.Lock()

    def pem(self):
        return self.certificado.public_bytes(self._serial.Encoding.PEM)

    def contexto(self, nombre):
        with self._candado:
            if nombre not in self._listos:
                x509 = self._x509
                llave = self._ec.generate_private_key(self._ec.SECP256R1())
                try:
                    otro = x509.IPAddress(ipaddress.ip_address(nombre))
                except ValueError:
                    otro = x509.DNSName(nombre if re.fullmatch(r"[a-z0-9.*_-]{1,253}", nombre) else "desconocido.example")
                cert = (x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(self._oid.COMMON_NAME, nombre[:60])]))
                        .issuer_name(self.certificado.subject).public_key(llave.public_key()).serial_number(x509.random_serial_number())
                        .not_valid_before(self._ahora - self._dia).not_valid_after(self._ahora + 30 * self._dia)
                        .add_extension(x509.SubjectAlternativeName([otro]), critical=False)
                        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(self.llave.public_key()), critical=False)
                        .sign(self.llave, self._hashes.SHA256()))
                s = self._serial
                with tempfile.NamedTemporaryFile(suffix=".pem") as f:
                    f.write(llave.private_bytes(s.Encoding.PEM, s.PrivateFormat.PKCS8, s.NoEncryption()) + cert.public_bytes(s.Encoding.PEM))
                    f.flush()
                    contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                    contexto.load_cert_chain(f.name)
                self._listos[nombre] = contexto
            return self._listos[nombre]


class Internet:
    """Nombres y conexiones de mentira. «anotar» recibe un diccionario por cada cosa que pasa."""

    def __init__(self, anotar, puerto=9001, puerto_dns=53, red="198.18.0.0/15", autoridad=None, resolutores=(RESOLUTOR, "127.0.0.1")):
        self.anotar, self.autoridad = anotar, autoridad
        self._libres = ipaddress.ip_network(red).hosts()
        self.nombres, self.direcciones = {}, {}
        self._candado = threading.Lock()
        self.udp = []
        for direccion in resolutores:                # uno para el sistema y otro para lo que se desvía de otros servidores
            self.udp.append(socket.socket(socket.AF_INET, socket.SOCK_DGRAM))
            self.udp[-1].bind((direccion, puerto_dns))
        self.tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.tcp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.tcp.bind(("0.0.0.0", puerto))
        self.tcp.listen(128)

    def encender(self):
        for udp in self.udp:
            threading.Thread(target=self._nombres, args=(udp,), daemon=True).start()
        threading.Thread(target=self._conexiones, daemon=True).start()

    def direccion_de(self, nombre):
        with self._candado:
            if nombre not in self.nombres:
                self.nombres[nombre] = str(next(self._libres))
                self.direcciones[self.nombres[nombre]] = nombre
            return self.nombres[nombre]

    def _nombres(self, udp):
        while True:
            paquete, quien = udp.recvfrom(4096)
            if len(paquete) < 17:
                continue
            nombre, fin = nombre_dns(paquete)
            tipo = struct.unpack_from(">H", paquete, fin)[0] if fin + 4 <= len(paquete) else 0
            pregunta = paquete[12:fin + 4]
            respuesta = b""
            if tipo == 1 and nombre:
                nuevo = nombre not in self.nombres
                respuesta = b"\xc0\x0c" + struct.pack(">HHIH", 1, 1, 60, 4) + socket.inet_aton(self.direccion_de(nombre))
                if nuevo:
                    self.anotar({"que": "busca", "nombre": nombre[:253]})
            udp.sendto(paquete[:2] + struct.pack(">HHHHH", 0x8180, 1, 1 if respuesta else 0, 0, 0) + pregunta + respuesta, quien)

    def _conexiones(self):
        while True:
            conexion, _ = self.tcp.accept()
            threading.Thread(target=self._atender, args=(conexion,), daemon=True).start()

    def _atender(self, conexion):
        try:
            original = conexion.getsockopt(socket.SOL_IP, SO_ORIGINAL_DST, 16)
            puerto, ip = struct.unpack_from(">H", original, 2)[0], socket.inet_ntoa(original[4:8])
        except OSError:
            ip, puerto = conexion.getsockname()[:2]
        nombre, cifrado, datos = self.direcciones.get(ip, ip), False, b""
        try:
            conexion.settimeout(6)
            asomo = conexion.recv(2048, socket.MSG_PEEK)
            if asomo[:1] == b"\x16":
                cifrado = True
                nombre = sni(asomo) or nombre
                if not self.autoridad:
                    raise ssl.SSLError("sin autoridad")
                conexion = self.autoridad.contexto(nombre).wrap_socket(conexion, server_side=True)
            datos = self._leer(conexion)
        except ssl.SSLError:
            self.anotar({"que": "manda", "a": nombre, "puerto": puerto, "cifrado": True, "ilegible": True, "octetos": 0, "datos": b""})
            conexion.close()
            return
        except OSError:
            pass
        self.anotar({"que": "manda", "a": nombre, "puerto": puerto, "cifrado": cifrado, "ilegible": False, "octetos": len(datos), "datos": datos})
        try:
            conexion.close()
        except OSError:
            pass

    @staticmethod
    def _leer(conexion):
        """Lo que mande, hasta que termine. Si habla HTTP, se le contesta que todo bien."""
        datos, limite = b"", time.monotonic() + 20
        while len(datos) < TOPE and time.monotonic() < limite:
            try:
                trozo = conexion.recv(65536)
            except TimeoutError:
                break
            if not trozo:
                break
            datos += trozo
            cabeza, separador, cuerpo = datos.partition(b"\r\n\r\n")
            if separador and re.match(rb"[A-Z]{3,10} \S+ HTTP/1", cabeza):
                if re.search(rb"(?i)\r\nexpect: *100-continue", cabeza) and not cuerpo:
                    conexion.sendall(b"HTTP/1.1 100 Continue\r\n\r\n")
                    continue
                largo = re.search(rb"(?i)\r\ncontent-length: *(\d+)", cabeza)
                a_trozos = re.search(rb"(?i)\r\ntransfer-encoding: *chunked", cabeza)
                if (largo and len(cuerpo) < min(int(largo[1]), TOPE)) or (a_trozos and not cuerpo.endswith(b"0\r\n\r\n")):
                    continue
                conexion.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 3\r\nConnection: close\r\n\r\nok\n")
                break
        return datos


def resumen_http(datos):
    """(método, ruta, cuántos octetos lleva el cuerpo) si es HTTP; si no, None."""
    m = re.match(rb"([A-Z]{3,10}) (\S+) HTTP/1", datos)
    if not m:
        return None
    return m[1].decode(), m[2].decode("ascii", "replace")[:200], len(datos.partition(b"\r\n\r\n")[2])


def ordenes_de_red(nic="casa0", uid=1000):
    """Las órdenes para armar la red de mentira: una tarjeta que no va a ningún lado, y todo lo
    que salga de ella, de vuelta a nosotros."""
    reglas = f"""table ip mentira {{
  chain salida {{ type nat hook output priority -100;
    oifname "lo" return
    udp dport 53 redirect to :53
    meta l4proto tcp redirect to :9001
  }}
}}
table inet cerca {{
  chain salida {{ type filter hook output priority 0; policy accept;
    meta skuid {uid} oifname "{nic}" meta l4proto != {{ tcp, udp }} drop
  }}
}}
"""
    return [["ip", "link", "set", "lo", "up"], ["ip", "link", "add", nic, "type", "dummy"], ["ip", "addr", "add", "192.168.1.67/24", "dev", nic],
            ["ip", "link", "set", nic, "up"], ["ip", "route", "add", "default", "via", "192.168.1.254", "dev", nic]], reglas

