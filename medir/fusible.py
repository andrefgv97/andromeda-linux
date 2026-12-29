#!/usr/bin/env python3
"""Instala una imagen en una máquina de 8 GB y le acaba la memoria a propósito, con un modelo de mentira en la gráfica:
¿quién cae, y cuánto se atora todo antes? Con el fusible y sin él (ver fusible_invitado.py).

    fusible.py IMAGEN CARPETA CASO [CASO…]

Es una medición de una sola vez: no forma parte de Andromeda ni publica nada.
"""
import subprocess
import sys
from pathlib import Path

import memoria

AQUI = Path(__file__).resolve().parent
EQUIPO = {"hilos": 4, "ram": 8192, "pantalla": (1920, 1080)}
CASOS = {
    "asentar": {"antes": ["sin-steam"], "durante": ["asentar"], "sin_internet": True},
    "hoy-1": {"antes": ["sin-steam"], "durante": ["inventario", "lleno"]},
    "hoy-2": {"antes": ["sin-steam"], "durante": ["lleno"], "crece": "muestras"},
    "fusible-1": {"antes": ["sin-steam"], "durante": ["lleno"], "fusible": True},
    "fusible-2": {"antes": ["sin-steam"], "durante": ["lleno"], "fusible": True, "crece": "muestras"},
    # Con lo que se entrega: los servicios de verdad (andromeda-estudio y andromeda-modo), sus puntajes y una 780M de mentira.
    "estudio-1": {"antes": ["sin-steam"], "durante": ["lleno"], "modo": "estudio"},
    "estudio-2": {"antes": ["sin-steam"], "durante": ["lleno"], "modo": "estudio", "crece": "muestras"},
    "ia-1": {"antes": ["sin-steam"], "durante": ["lleno"], "modo": "ia"},
    "ia-2": {"antes": ["sin-steam"], "durante": ["lleno"], "modo": "ia", "crece": "muestras"},
    # Sin ningún modo, y el modelo en un Ollama que corre como servicio.
    "normal-1": {"antes": ["sin-steam"], "durante": ["lleno"], "servicio": "ollama"},
    "normal-2": {"antes": ["sin-steam"], "durante": ["lleno"], "servicio": "ollama", "crece": "muestras"},
    # El mismo apretón, alternando en la misma máquina: de cuántas en cuántas páginas vuelve lo que se fue al zram.
    "de8-a": {"antes": ["sin-steam"], "durante": ["apretado"], "sysctl": {"page-cluster": 3}},
    "de1-a": {"antes": ["sin-steam"], "durante": ["apretado"], "sysctl": {"page-cluster": 0}},
    "de8-b": {"antes": ["sin-steam"], "durante": ["apretado"], "sysctl": {"page-cluster": 3}},
    "de1-b": {"antes": ["sin-steam"], "durante": ["apretado"], "sysctl": {"page-cluster": 0}},
    "de8-c": {"antes": ["sin-steam"], "durante": ["apretado"], "sysctl": {"page-cluster": 3}},
    "de1-c": {"antes": ["sin-steam"], "durante": ["apretado"], "sysctl": {"page-cluster": 0}},
    "swap-10": {"antes": ["sin-steam"], "durante": ["apretado"], "sysctl": {"swappiness": 10}},
    "swap-60": {"antes": ["sin-steam"], "durante": ["apretado"], "sysctl": {"swappiness": 60}},
    "swap-150": {"antes": ["sin-steam"], "durante": ["apretado"], "sysctl": {"swappiness": 150}},
    "swap-150-0": {"antes": ["sin-steam"], "durante": ["apretado"], "sysctl": {"swappiness": 150, "page-cluster": 0}},
    "swap-60-0": {"antes": ["sin-steam"], "durante": ["apretado"], "sysctl": {"swappiness": 60, "page-cluster": 0}},
}


def principal():
    imagen, carpeta, nombres = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
    carpeta.mkdir(parents=True, exist_ok=True)
    memoria.AQUI = AQUI
    disco = memoria.instalar(imagen, carpeta)
    for clave in ("ANTES", "DURANTE"):
        setattr(memoria, clave, getattr(memoria, clave).replace("/var/lib/medir/invitado.py", "/var/lib/medir/fusible_invitado.py"))
    memoria.preparar(disco)
    actores = carpeta / "actores"
    memoria.corre("gcc", "-O2", "-static", "-o", actores, AQUI / "actores.c")
    with memoria.abierto(disco) as raiz:
        aqui = raiz / "ostree/deploy/default/var/lib/medir"
        memoria.escribir(aqui / "fusible_invitado.py", (AQUI / "fusible_invitado.py").read_text(), "bin_t", 0o755)
        subprocess.run(["install", "-m", "755", actores, aqui / "actores"], check=True)
        memoria.etiquetar(aqui / "actores", "bin_t")
        for archivo in sorted((AQUI / "python/andromeda").glob("*.py")):
            memoria.escribir(aqui / "python/andromeda" / archivo.name, archivo.read_text(), "usr_t")
        for archivo in sorted((AQUI / "bin").iterdir()):
            memoria.escribir(aqui / "bin" / archivo.name, archivo.read_text(), "bin_t", 0o755)
        tarjeta = aqui / "drm/card1/device"
        for nombre, valor in (("mem_info_vram_total", 512 << 20), ("mem_info_vram_used", 300 << 20), ("mem_info_gtt_total", 6 << 30), ("mem_info_gtt_used", 4300 << 20), ("hwmon/hwmon3/in1_label", "vddnb")):
            memoria.escribir(tarjeta / nombre, f"{valor}\n", "usr_t")
        for d in ("python", "python/andromeda", "bin", "drm", "drm/card1", "drm/card1/device", "drm/card1/device/hwmon", "drm/card1/device/hwmon/hwmon3"):
            (aqui / d).chmod(0o755)
        # Las unidades de la entrega, donde sí se puede escribir. /usr es de solo lectura y va firmado.
        etc = next((raiz / "ostree/deploy/default/deploy").glob("*.0/etc")) / "systemd/user"
        for archivo in sorted((AQUI / "unidades").iterdir()):
            texto = archivo.read_text()
            if archivo.suffix == ".conf":
                memoria.escribir(etc / f"{archivo.stem}.service.d/10-andromeda.conf", texto, "systemd_unit_file_t")
                (etc / f"{archivo.stem}.service.d").chmod(0o755)
            else:
                texto = texto.replace("/usr/bin/andromeda-", "/var/lib/medir/bin/andromeda-").replace("[Service]\n", "[Service]\nEnvironment=ANDROMEDA_PYTHON=/var/lib/medir/python ANDROMEDA_DRM=/var/lib/medir/drm\n")
                memoria.escribir(etc / archivo.name, texto, "systemd_unit_file_t")
    for nombre in ["asentar", *nombres]:
        caso = {"nombre": nombre, **EQUIPO, **CASOS[nombre]}
        suelto = nombre == "asentar"
        print(f"\n######## {nombre}", flush=True)
        maquina = memoria.Maquina(disco, carpeta, caso, suelto)
        try:
            bien = maquina.seguir(1900 if suelto else 1500)
        finally:
            maquina.apagar()
        print("terminó bien" if bien else "NO terminó: " + (carpeta / "qemu.log").read_text(errors="replace")[-600:], flush=True)
        if suelto and not bien:
            sys.exit(1)


if __name__ == "__main__":
    principal()
