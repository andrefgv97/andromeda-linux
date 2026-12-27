"""recorre.py CARPETA_DE_WAV FOTOS [movil] — todas las muñecas, las ventanas, armar una nueva y guardarla, con fotos de cada paso.

La carpeta de WAV la hace cancion/cancion.py. Hacen falta ffmpeg e ImageMagick.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import json
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright
from ver import navegador, sirve

WAV, donde, movil = Path(sys.argv[1]), Path(sys.argv[2]), "movil" in sys.argv
donde.mkdir(parents=True, exist_ok=True)
w, h, e = (390, 780, 2) if movil else (1440, 900, 1)


def foto(g, n): g.screenshot(path=str(donde / f"{n}.png"))


def quieta(g, i):
    g.wait_for_function(f"matrioska.escena.activa === {i} && !matrioska.escena.ocupada && !matrioska.escena.retira && matrioska.escena.vuelos.size === 0", timeout=120000)
    g.wait_for_timeout(2500)


with sync_playwright() as p:
    b, g = navegador(p, w, h, device_scale_factor=e, locale="es-MX", accept_downloads=True, **({"has_touch": True, "is_mobile": True} if movil else {}))
    g.set_default_timeout(90000)
    g.goto(f"http://127.0.0.1:{sirve()}/pagina/index.html")
    g.wait_for_function("matrioska.estado.llegadas === 4")
    # En esta máquina, sin tarjeta de video, cada cuadro tarda: el reloj de la escena se adelanta para no esperar
    g.evaluate("() => { const E = matrioska.escena, c = E.cuadro.bind(E); E.cuadro = dt => { for (let i = 0; i < 5; i++) { const r = E.r.render; if (i < 4) E.r.render = () => {}; c(.05); E.r.render = r; } return true; }; }")
    if "corto" not in sys.argv:
        g.click("#muneca1"); quieta(g, 1); foto(g, "a1-pistas")
        g.locator("#mezcla .quien").nth(1).evaluate("b => b.click()"); g.locator("#mezcla .quien").nth(4).evaluate("b => b.click()"); g.wait_for_timeout(1500); foto(g, "a2-calladas")
        print("calladas:", g.evaluate("matrioska.sonido.pistas.map(p => p.callada)"), g.evaluate("[...document.querySelectorAll('#mezcla .quien')].map(b => b.getAttribute('aria-pressed'))"))
        g.click("#bAbre"); quieta(g, 2); foto(g, "a3-taller")
        g.click("#bAbre"); quieta(g, 3); foto(g, "a4-semilla"); print("semilla:", g.evaluate("[matrioska.sonido.m?.largo, matrioska.sonido.sonando]"))
        g.click("#bGuarda"); g.wait_for_timeout(600); foto(g, "a5-guardar"); g.locator("#dGuarda [data-cierra]").click()
        g.click("#bMenu"); g.wait_for_timeout(200); foto(g, "a6-menu"); g.click("#bAjustes"); g.wait_for_timeout(300); foto(g, "a7-ajustes"); g.select_option("#aIdioma", "en"); g.wait_for_timeout(300); g.locator("#dAjustes [data-cierra]").click(); foto(g, "a8-ingles"); g.click("#bMenu"); g.click("#bComo"); g.wait_for_timeout(300); foto(g, "a9-como"); g.locator("#dComo [data-cierra]").click(); g.click("#bMenu"); g.click("#bAjustes"); g.select_option("#aIdioma", "es"); g.locator("#dAjustes [data-cierra]").click()
        g.click("#muneca0"); quieta(g, 0)
    # Armar una con los archivos de prueba: canción en MP3, pistas en WAV, un proyecto y una nota de voz en M4A
    t = donde / "archivos"; t.mkdir(exist_ok=True)
    if not (t / "voz.m4a").exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", WAV / "cancion.wav", "-ar", "44100", "-b:a", "192k", t / "Mi vals.mp3"], check=True); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", WAV / "semilla.wav", "-c:a", "aac", t / "voz.m4a"], check=True)
        for i, n in enumerate(("Guitarra", "Contrabajo", "Coro")): subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", WAV / f"{n}.wav", *(["-t", "30"] if n == "Coro" else []), "-c:a", "pcm_s24le" if i else "pcm_f32le", t / f"0{i + 1} MiVals_{n}.wav"], check=True)
        (t / "Mi vals.rpp").write_text("<REAPER_PROJECT 0.1>\n>\n"); subprocess.run(["convert", "-size", "900x600", "plasma:tan-brown", t / "libreta.jpg"], check=False)
    g.click("#bHacer"); g.wait_for_timeout(400); foto(g, "b1-hacer")
    g.set_input_files("#fCancion", str(t / "Mi vals.mp3")); g.wait_for_function("document.querySelector('#h1 .puesto button')")
    g.set_input_files("#fPistas", [str(x) for x in sorted(t.glob("0*.wav"))]); g.wait_for_function("document.querySelectorAll('#h2 .puesto input').length === 3")
    g.set_input_files("#fProyecto", [str(t / "Mi vals.rpp")]); g.wait_for_function("document.querySelector('#h3 .puesto button')")
    g.set_input_files("#fVoz", str(t / "voz.m4a")); g.wait_for_function("document.querySelector('#h4 .puesto button')")
    if (t / "libreta.jpg").exists(): g.set_input_files("#fFoto", str(t / "libreta.jpg")); g.wait_for_function("document.querySelectorAll('#h4 .puesto button').length === 2")
    g.fill("#hArtista", "Prueba"); g.fill("#hTempo", "108"); g.fill("#hCarta", "Salió caminando.\nLa grabé en la esquina."); g.wait_for_timeout(400); foto(g, "b2-llena"); g.locator("#h3").scroll_into_view_if_needed(); foto(g, "b3-llena")
    print("nombres:", g.evaluate("[...document.querySelectorAll('#h2 .puesto input')].map(x => x.value)"), "·", g.input_value("#hNombre"), "·", g.input_value("#hPrograma"))
    g.click("#hArma"); g.wait_for_function("!document.getElementById('dHacer').open"); g.wait_for_timeout(1500); print("aviso:", g.locator("#ojo span").inner_text()); foto(g, "b4-hecha")
    print("quedó:", json.dumps(g.evaluate("matrioska.estado.munecas.map(m => [m.muneca, m.titulo, +m.largo.toFixed(2), m.pistas.map(p => p.nombre + ' ' + p.hz + '/' + p.bits), m.adjuntos.map(a => a.nombre), m.bytes])"), ensure_ascii=False))
    g.evaluate("document.getElementById('ojo').hidden = true"); g.click("#bGuarda"); g.locator("#gCuales label").last.click()
    with g.expect_download() as d: g.click("#gVa")
    f = donde / d.value.suggested_filename; d.value.save_as(str(f)); print("bajó:", f.name, f.stat().st_size)
    print(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,nb_streams:format_tags=TITLE", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout.strip())
    g.set_input_files("#fAbrir", str(f)); g.wait_for_timeout(2500); print("vuelta a abrir:", g.evaluate("[matrioska.estado.munecas.length, document.getElementById('titulo').textContent]")); g.set_input_files("#fAbrir", str(t / "Mi vals.rpp")); g.wait_for_timeout(600); print("no es:", g.locator("#ojo span").inner_text())
    print("memoria de video:", g.evaluate("JSON.stringify(matrioska.escena.r.info.memory)")); b.close()
