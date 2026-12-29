#!/usr/bin/python3
"""Cuánta memoria usa este equipo en este momento y quién la usa, también en la tarjeta gráfica.

    sudo python3 memoria-beelink.py

Solo lee: no cambia nada, no instala nada y no usa internet. Escribe lo mismo en la pantalla y en
memoria-beelink.txt, en la carpeta donde lo corras. No anota tus archivos, tu red ni tus cuentas:
solo nombres de programas y cuánto ocupan.
"""
import glob
import os
import re
import sys
import time
from pathlib import Path

GB = 1024 * 1024                     # todo se cuenta en KB
renglones = []


def di(texto=""):
    print(texto)
    renglones.append(texto)


def lee(ruta, falta=""):
    try:
        return Path(ruta).read_text(errors="replace").strip()
    except OSError:
        return falta


def campos(texto):
    return {m[1]: int(m[2]) for m in re.finditer(r"(?m)^([\w()]+):\s+(\d+) kB", texto)}


def tamano(kb):
    return f"{kb / GB:.2f} GB" if kb >= GB else f"{kb / 1024:.0f} MB"


# ── El equipo ────────────────────────────────────────────────────────────────
def equipo():
    version = re.search(r'(?m)^VERSION="?([^"\n]*)', lee("/etc/os-release"))
    nucleos = os.cpu_count()
    procesador = re.search(r"model name\s*: (.*)", lee("/proc/cpuinfo"))
    di(f"Equipo       {lee('/sys/class/dmi/id/sys_vendor')} {lee('/sys/class/dmi/id/product_name')} · BIOS {lee('/sys/class/dmi/id/bios_version')} ({lee('/sys/class/dmi/id/bios_date')})")
    di(f"Procesador   {procesador[1] if procesador else '?'} · {nucleos} hilos")
    di(f"Sistema      Andromeda {version[1] if version else '?'} · núcleo {os.uname().release}")
    di(f"Arranque     {lee('/proc/cmdline')}".replace("root=UUID=", "raíz=")[:400])
    pantallas = []
    for f in sorted(glob.glob("/sys/class/drm/card*-*/status")):
        if lee(f) == "connected":
            modos = lee(f[:-6] + "modes").splitlines()
            pantallas.append(f"{os.path.basename(f[:-7]).split('-', 1)[1]} {modos[0] if modos else '?'}")
    di(f"Pantallas    {', '.join(pantallas) or 'ninguna'}")
    di(f"Encendido    hace {float(lee('/proc/uptime', '0').split()[0]) / 60:.0f} minutos")


# ── La gráfica ───────────────────────────────────────────────────────────────
def grafica():
    di()
    di("── Memoria de la gráfica ──")
    alguna = False
    for tarjeta in sorted(glob.glob("/sys/class/drm/card[0-9]")):
        aparato = tarjeta + "/device/"
        if not Path(aparato + "mem_info_vram_total").exists():
            continue
        alguna = True
        dato = {k: int(lee(aparato + k, "0") or 0) // 1024 for k in ("mem_info_vram_total", "mem_info_vram_used", "mem_info_gtt_total", "mem_info_gtt_used")}
        di(f"{os.path.basename(tarjeta)} {lee(aparato + 'vendor')}:{lee(aparato + 'device')}")
        di(f"  Apartada por la BIOS       {tamano(dato['mem_info_vram_total'])} (usa {tamano(dato['mem_info_vram_used'])}). Linux no cuenta esta memoria.")
        di(f"  Prestada de la RAM (GTT)   {tamano(dato['mem_info_gtt_used'])} de {tamano(dato['mem_info_gtt_total'])} que puede pedir")
        for f in sorted(glob.glob(aparato + "uma/*")):
            di(f"  {os.path.basename(f)}: {lee(f)}")
    if not alguna:
        di("  No hay una gráfica AMD.")
    limite = lee("/sys/module/ttm/parameters/pages_limit")
    if limite:
        di(f"  Límite de hoy (ttm.pages_limit)   {tamano(int(limite) * 4)}")


def de_la_grafica():
    """Lo que cada programa tiene en la gráfica, según el núcleo (cada cliente se cuenta una vez)."""
    vistos, suma = set(), {}
    for f in glob.glob("/proc/[0-9]*/fdinfo/*"):
        texto = lee(f)
        cliente = re.search(r"(?m)^drm-client-id:\s*(\d+)", texto)
        if not cliente:
            continue
        aparato = re.search(r"(?m)^drm-pdev:\s*(\S+)", texto)
        clave = (aparato[1] if aparato else "", cliente[1])
        if clave in vistos:
            continue
        vistos.add(clave)
        nombre = lee(f"/proc/{f.split('/')[2]}/comm", "?")
        for lugar in ("vram", "gtt"):
            m = re.search(rf"(?m)^drm-(?:resident|memory)-{lugar}:\s*(\d+)(?: (KiB|MiB))?", texto)
            if m:
                suma.setdefault(nombre, {"vram": 0, "gtt": 0})[lugar] += int(m[1]) * (1024 if m[2] == "MiB" else 1) // (1 if m[2] else 1024)
    return suma


# ── La RAM ───────────────────────────────────────────────────────────────────
def programas():
    lista, negados = {}, 0
    for carpeta in glob.glob("/proc/[0-9]*"):
        try:
            s = campos(Path(carpeta, "smaps_rollup").read_text())
        except PermissionError:
            negados += 1
            continue
        except OSError:
            continue
        if s.get("Pss"):
            g = lista.setdefault(lee(carpeta + "/comm", "?"), {"n": 0, "pss": 0, "propia": 0, "cambio": 0})
            g["n"] += 1
            g["pss"] += s["Pss"]
            g["propia"] += s.get("Pss_Anon", 0) + s.get("Pss_Shmem", 0)
            g["cambio"] += s.get("SwapPss", 0)
    return lista, negados


def ram():
    m = campos(lee("/proc/meminfo"))
    tomas = []
    for _ in range(5):
        x = campos(lee("/proc/meminfo"))
        tomas.append(x["MemTotal"] - x["MemAvailable"])
        time.sleep(1)
    usada = sorted(tomas)[2]
    di()
    di("── Memoria RAM ──")
    di(f"  Total que ve Linux   {tamano(m['MemTotal'])}")
    di(f"  Ocupada              {tamano(usada)}     (total menos disponible)")
    di(f"  Disponible           {tamano(m['MemTotal'] - usada)}")
    di(f"  Intercambio          usa {tamano(m['SwapTotal'] - m['SwapFree'])} de {tamano(m['SwapTotal'])}")
    di("  " + " · ".join(f"{k} {m.get(k, 0) // 1024}" for k in ("AnonPages", "Shmem", "Slab", "KernelStack", "PageTables", "VmallocUsed", "Percpu", "MemFree", "Cached")) + "  (MB)")
    lista, negados = programas()
    en_grafica = de_la_grafica()
    di()
    di("── Quién la usa (MB; lo compartido se reparte entre quienes lo comparten) ──")
    di(f"  {'':18s}{'total':>7s}{'propia':>8s}{'gráfica':>9s}   procesos")
    for nombre, g in sorted(lista.items(), key=lambda x: -x[1]["pss"])[:45]:
        en = en_grafica.get(nombre, {})
        di(f"  {nombre:18s}{g['pss'] / 1024:7.0f}{g['propia'] / 1024:8.0f}{(en.get('vram', 0) + en.get('gtt', 0)) / 1024:9.0f}   {g['n']}" + (f"   (en el intercambio {g['cambio'] / 1024:.0f})" if g["cambio"] > 1024 else ""))
    resto = sorted(lista.items(), key=lambda x: -x[1]["pss"])[45:]
    di(f"  {'los demás':18s}{sum(g['pss'] for _, g in resto) / 1024:7.0f}{sum(g['propia'] for _, g in resto) / 1024:8.0f}{'':9s}   {sum(g['n'] for _, g in resto)}")
    di(f"  {'suma':18s}{sum(g['pss'] for g in lista.values()) / 1024:7.0f}{sum(g['propia'] for g in lista.values()) / 1024:8.0f}{sum(e['vram'] + e['gtt'] for e in en_grafica.values()) / 1024:9.0f}   {sum(g['n'] for g in lista.values())}")
    if negados:
        di(f"  Faltan {negados} procesos del sistema: córrelo con sudo para verlos todos.")


def servicios():
    di()
    di("── Servicios encendidos ──")
    nombres = []
    for base in ("/sys/fs/cgroup/system.slice", *glob.glob("/sys/fs/cgroup/user.slice/user-*.slice/user@*.service/*.slice")):
        for f in glob.glob(base + "/*.service/memory.current") + glob.glob(base + "/*.scope/memory.current"):
            nombres.append((int(lee(f, "0") or 0) // 1024, re.sub(r"\\x2d", "-", f.split("/")[-2])))
    di("  " + ", ".join(f"{re.sub(r'[.]service$', '', n)} {kb // 1024}" for kb, n in sorted(nombres, reverse=True) if kb >= 1024))


if __name__ == "__main__":
    di(time.strftime("Memoria de este equipo · %d/%m/%Y %H:%M"))
    equipo()
    grafica()
    ram()
    servicios()
    destino = Path("memoria-beelink.txt")
    try:
        destino.write_text("\n".join(renglones) + "\n")
        if (quien := os.environ.get("SUDO_UID")):
            os.chown(destino, int(quien), int(os.environ.get("SUDO_GID", quien)))
        print(f"\nQuedó guardado en {destino.resolve()}")
    except OSError as e:
        print(f"\nNo se pudo guardar una copia ({e.strerror}); copia lo de arriba.", file=sys.stderr)
