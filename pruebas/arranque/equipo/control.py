#!/usr/bin/python3
"""Un control de juego que no existe, para la prueba de arranque: el kernel lo ve como a cualquiera.

    control.py TECLA…     lo conecta, aprieta esos botones uno por uno y lo desconecta

Botones: a, b, menu, arriba, abajo, izquierda y derecha. Corre como root (usa /dev/uinput).
"""
import fcntl
import os
import struct
import sys
import time

TECLAS = {"a": 0x130, "b": 0x131, "menu": 0x13B}
CRUCETA = {"izquierda": (0x10, -1), "derecha": (0x10, 1), "arriba": (0x11, -1), "abajo": (0x11, 1)}
EJES = {0: 32767, 1: 32767, 0x10: 1, 0x11: 1}

fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
for tipo in (1, 3):
    fcntl.ioctl(fd, 0x40045564, tipo)                                    # UI_SET_EVBIT
for tecla in (*TECLAS.values(), 0x133, 0x134):
    fcntl.ioctl(fd, 0x40045565, tecla)                                   # UI_SET_KEYBIT
for eje, tope in EJES.items():
    fcntl.ioctl(fd, 0x40045567, eje)                                     # UI_SET_ABSBIT
    fcntl.ioctl(fd, 0x401C5504, struct.pack("<H2x6i", eje, 0, -tope, tope, 0, 0, 0))  # UI_ABS_SETUP
fcntl.ioctl(fd, 0x405C5503, struct.pack("<4H80sI", 3, 0x1209, 0xA0D0, 1, b"Control de prueba", 0))  # UI_DEV_SETUP
fcntl.ioctl(fd, 0x5501)                                                  # UI_DEV_CREATE


def manda(tipo, codigo, valor):
    os.write(fd, struct.pack("<qqHHi", 0, 0, tipo, codigo, valor) + struct.pack("<qqHHi", 0, 0, 0, 0, 0))


time.sleep(5)                                                            # lo que tarda en darse cuenta quien lo escucha
for boton in sys.argv[1:]:
    tipo, codigo, valor = (1, TECLAS[boton], 1) if boton in TECLAS else (3, *CRUCETA[boton])
    manda(tipo, codigo, valor)
    time.sleep(0.15)
    manda(tipo, codigo, 0)
    time.sleep(0.9)
fcntl.ioctl(fd, 0x5502)                                                  # UI_DEV_DESTROY
