#!/usr/bin/env python3
"""mando.py SEGUNDOS — un control DualSense de mentira, conectado por USB ese rato.

Linux deja que un programa haga de aparato (uhid). El controlador de verdad, hid-playstation, lo reconoce por su
número de fábrica y le pregunta quién es: aquí se le contesta lo justo. Sirve para ver que ds-inhibit despierta al
conectar uno y se va al quitarlo.
"""
import os
import select
import struct
import sys
import time

QUITA, PREGUNTA, CONTESTA, CREA, FIJA, FIJADO = 1, 9, 10, 11, 13, 14
# Lo mínimo que Linux acepta como un mando: dos palancas, en el informe 1. Los botones los sabe el controlador.
FORMA = bytes.fromhex("0501 0905 a101 8501 0930 0931 1500 26ff00 7508 9502 8102 c0")


def calibracion():
    ejes = [0, 0, 0] + [10000, -10000] * 3 + [540, 540] + [8192, -8192] * 3
    return struct.pack("<B17h", 5, *ejes).ljust(41, b"\0")


RESPUESTAS = {5: calibracion(), 9: (b"\x09" + bytes.fromhex("0a0b0c0d0e0f")).ljust(20, b"\0"), 0x20: b"\x20".ljust(64, b"\0")}

aparato = os.open("/dev/uhid", os.O_RDWR | os.O_CLOEXEC)
os.write(aparato, struct.pack("<I128s64s64sHHIIII", CREA, b"DualSense de mentira", b"prueba", b"", len(FORMA), 3, 0x054C, 0x0CE6, 0x100, 0) + FORMA)
fin = time.monotonic() + float(sys.argv[1])
while (queda := fin - time.monotonic()) > 0:
    if not select.select([aparato], [], [], queda)[0]:
        break
    evento = os.read(aparato, 4380)
    que, cual, informe = struct.unpack_from("<IIB", evento.ljust(9, b"\0"))
    if que == PREGUNTA:
        dice = RESPUESTAS.get(informe, b"")
        print(f"informe {informe}", flush=True)
        os.write(aparato, struct.pack("<IIHH", CONTESTA, cual, 0 if dice else 5, len(dice)) + dice)
    elif que == FIJA:
        os.write(aparato, struct.pack("<IIH", FIJADO, cual, 0))
os.write(aparato, struct.pack("<I", QUITA))
os.close(aparato)
