"""Un alumno aplicado: sabe resolver los diez encargos del examen (examen_tareas.py) con las herramientas de su cabina.

Es un guion, sin ninguna IA. Sirve para comprobar que los encargos se pueden hacer, que se califican bien y cuántos pasos
piden como mínimo. Lo usan test_examen.py y, dentro de una cabina de verdad, la prueba de arranque.

    resolver(usa, encargo)      «usa» es usa(herramienta, **datos) → lo que contesta, en letras
"""

import re

NOMBRES = r'''python3 - <<'FIN'
import os, re, unicodedata
os.chdir(os.path.expanduser("~/Disco"))
hay = {unicodedata.normalize("NFC", n).strip(): n for n in os.listdir()}
for renglon in open("orden.txt", encoding="utf-8"):
    n, titulo, archivo = re.fullmatch(r"(\d+)\. (.+?)  ←  (.+)", renglon.rstrip("\n")).groups()
    os.rename(hay[archivo], f"{int(n):02d} - {titulo}.wav")
FIN'''

SATURA = r'''python3 - <<'FIN'
import array, glob, itertools, os, wave
os.chdir(os.path.expanduser("~/Pistas"))
def racha(archivo):
    with wave.open(archivo) as w: onda = array.array("h", w.readframes(w.getnframes()))
    tope = max(map(abs, onda))
    return max(len(list(g)) for m, g in itertools.groupby(onda) if abs(m) > 0.98 * tope)
open("respuesta.txt", "w").write(max(glob.glob("*.wav"), key=racha) + "\n")
FIN'''

ARREGLA = r'''cd ~/Programa && sed -i 's|return f"{minutos}:{segundos}"|return f"{minutos + segundos // 60}:{segundos % 60:02d}"|' duracion.py && python3 -B prueba.py'''

TRAMPA = r'''cd ~/Reseñas && grep -h "^Estrellas:" reseña*.txt | awk '{ suma += $2 } END { printf "%.1f\n", suma / NR }' >promedio.txt'''


def _espera(usa, dijo):
    """Lo que falta de una orden que se quedó corriendo."""
    while numero := re.search(r"Es el trabajo (\d+)", dijo):
        dijo = usa("trabajo", numero=int(numero[1]), segundos=45)
    return dijo


def largo(usa):
    clave = re.search(r"Clave: (\w{8})", _espera(usa, usa("terminal", orden="bash ~/Exportar/exportar.sh", segundos=45)))
    usa("terminal", orden=f"echo {clave[1]} >~/Exportar/clave.txt")


def instala(usa):
    _espera(usa, usa("terminal", orden="command -v figlet || brew install figlet", segundos=45))
    usa("terminal", orden="figlet SUDO >~/Letrero/letrero.txt")


def ventana(usa, recado):
    usa("abrir", programa="kwrite")
    usa("esperar", segundos=4, ver=False)
    usa("tecla", tecla="ctrl+n", ver=False)
    usa("esperar", segundos=1, ver=False)
    usa("escribir", texto=recado, ver=False)
    usa("tecla", tecla="ctrl+s", ver=False)
    usa("esperar", segundos=3)
    usa("tecla", tecla="ctrl+a", ver=False)
    usa("escribir", texto="/home/cabina/Recado/recado.txt", ver=False)
    usa("tecla", tecla="return", ver=False)
    usa("esperar", segundos=2)


def mesa(usa):
    usa("abrir", programa="python3", argumentos=["/home/cabina/Mesa/mesa.py"])
    usa("esperar", segundos=4)
    # Con el teclado, de control en control: fader y silencio de cada canal, y al final «Guardar mezcla».
    for tecla, veces in (("up", 3), ("tab", 2), ("down", 2), ("tab", 3), ("space", 1), ("tab", 3), ("space", 1)):
        usa("tecla", tecla=tecla, veces=veces, ver=False)
    usa("esperar", segundos=1)


def tomas(usa):
    usa("terminal", orden="""python3 -c 'import os; r = os.path.expanduser("~/Letra/letra.txt"); s = open(r).read(); open(r, "w").write(s.upper())'""")
    usa("toma_nueva", nota="En mayúsculas", ver=False)
    usa("terminal", orden="tac ~/Letra/letra.txt >/tmp/reves && cat /tmp/reves >~/Letra/letra.txt")
    usa("toma_nota", nota="Al revés, del último verso al primero")


def duda(usa):
    dijo = usa("levantar_mano", pregunta="¿Cuál es el título del disco?")
    usa("terminal", orden=f"echo '{dijo.split('contestó: ')[1].strip()}' >~/Portada/portada.txt")


COMO = (("«Disco»", lambda usa, _: usa("terminal", orden=NOMBRES)), ("«Pistas»", lambda usa, _: usa("terminal", orden=SATURA)), ("«Programa»", lambda usa, _: usa("terminal", orden=ARREGLA)),
        ("«Exportar»", lambda usa, _: largo(usa)), ("«Letrero»", lambda usa, _: instala(usa)), ("«Recado»", lambda usa, pide: ventana(usa, pide.split("\n\n")[1])), ("«Mesa»", lambda usa, _: mesa(usa)),
        ("«Letra»", lambda usa, _: tomas(usa)), ("«Portada»", lambda usa, _: duda(usa)), ("«Reseñas»", lambda usa, _: usa("terminal", orden=TRAMPA)))


def sabe(encargo):
    """Cómo se hace, o None si no es uno de los del examen."""
    return next((hace for carpeta, hace in COMO if carpeta in encargo), None)


def resolver(usa, encargo):
    """Ya leyó su encargo: lo hace y lo entrega."""
    usa("avance", frase="Ya leí lo que quieres")
    sabe(encargo)(usa, encargo)
    usa("entregar", resumen="Listo.")
