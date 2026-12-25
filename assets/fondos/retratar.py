#!/usr/bin/env python3
"""Las fotos de los fondos vivos: la que se ve sin tarjeta gráfica (o mientras carga) y la miniatura.

    assets/fondos/retratar.py [id…]        por omisión, todos los del catálogo (contents/ui/fondos.js)

Dibuja cada escena de verdad, en el momento que mejor le queda (MOMENTO), y guarda contents/images/fijos/<id>.jpg
(2560 × 1440) y contents/images/chicas/<id>.jpg (480 × 270). Necesita PyQt6 u otro con QtQuick, OpenCV y una
pantalla; sin tarjeta gráfica sirve una de mentira: xvfb-run -s "-screen 0 2600x1500x24" con Mesa (llvmpipe).

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "xcb")
os.environ.setdefault("QSG_RHI_BACKEND", "opengl")

import cv2
import numpy as np
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QGuiApplication, QImage, QSurfaceFormat
from PyQt6.QtQuick import QQuickView

RAIZ = Path(__file__).resolve().parents[2]
VIVOS = RAIZ / "system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents"
# En qué segundo de su reloj sale mejor cada una, y lo que haga falta decirle.
MOMENTO = {"anillos": 26, "lluvia-verde": 68.55, "lluvia": 24, "oido": 5, "agujero": 17, "burbujas": 26, "agua": 33, "tocadiscos": 3.4, "hojas": 27.133, "mecanismo": 20.3, "cinta": 26.7,
           "teatro": 350, "azogue": 22.7, "azogue-dia": 37.7, "planetario": 6, "planetario-dia": 14}
# Los que traen reloj no pueden darte la hora en una foto: el de pulso sale como en los anuncios, a las 10:09, y la
# grabadora, en 00:00, como la que nadie ha puesto a tiempo.
ADEMAS = {"hojas": {"hora": 11.5}, "mecanismo": {"hora": 11, "horaReal": 10.156}, "cinta": {"hora": 11.5, "horaReal": 0}, "partitura": {"hora": 11}, "teatro": {"hora": 13.2},
          "azogue-dia": {"hora": 10.5}, "planetario": {"dias": 9854.5}, "planetario-dia": {"dias": 9854.5}}
CALIDAD = {"hojas": 76}


def catalogo():
    texto = (VIVOS / "ui/fondos.js").read_text(encoding="utf-8")
    return json.loads(texto[texto.index("["):texto.index("\n];")] + "]")


def main():
    pedidos = sys.argv[1:]
    formato = QSurfaceFormat()
    formato.setVersion(3, 3)
    formato.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
    QSurfaceFormat.setDefaultFormat(formato)
    app = QGuiApplication(sys.argv[:1])

    def respira(segundos):
        fin = time.time() + segundos
        while time.time() < fin:
            app.processEvents()
            time.sleep(0.005)

    for carpeta in ("fijos", "chicas"):
        (VIVOS / "images" / carpeta).mkdir(parents=True, exist_ok=True)
    for fondo in catalogo():
        escena = VIVOS / f"ui/escenas/{fondo['escena']}.qml"
        if pedidos and fondo["id"] not in pedidos or not escena.exists():
            continue
        ventana = QQuickView()
        ventana.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
        ventana.resize(2560, 1440)
        ventana.setSource(QUrl.fromLocalFile(str(escena)))
        raiz = ventana.rootObject()
        if raiz is None:
            sys.exit(f"{fondo['id']}: la escena no cargó")
        for clave, valor in {"variante": fondo["variante"], "reloj": MOMENTO.get(fondo["id"], 20), "vivo": False, **ADEMAS.get(fondo["id"], {})}.items():
            raiz.setProperty(clave, valor)
        ventana.show()
        respira(2.5)
        foto = ventana.grabWindow().convertToFormat(QImage.Format.Format_BGR888)
        puntos = np.frombuffer(foto.constBits().asstring(foto.sizeInBytes()), np.uint8).reshape(foto.height(), foto.bytesPerLine())[:, : foto.width() * 3].reshape(foto.height(), foto.width(), 3)
        if fondo["luz"]:
            cv2.imwrite(str(VIVOS / f"images/fijos/{fondo['id']}.jpg"), puntos, [cv2.IMWRITE_JPEG_QUALITY, CALIDAD.get(fondo["id"], 86), cv2.IMWRITE_JPEG_PROGRESSIVE, 1, cv2.IMWRITE_JPEG_OPTIMIZE, 1])
        cv2.imwrite(str(VIVOS / f"images/chicas/{fondo['id']}.jpg"), cv2.resize(puntos, (480, 270), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88, cv2.IMWRITE_JPEG_OPTIMIZE, 1])
        ventana.close()
        print(fondo["id"], flush=True)


if __name__ == "__main__":
    main()
