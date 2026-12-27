"""sonido.py CARPETA_DE_WAV CANCION.mka — graba lo que suena y lo compara, muestra por muestra, con la canción original.

La carpeta la hace cancion/cancion.py y el .mka, cancion/arma.cjs. Toca, abre las pistas a media canción y salta: nada se debe notar.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""

import base64
import re
import sys
import wave
from pathlib import Path

import numpy as np
from playwright.sync_api import sync_playwright
from ver import navegador, sirve

w = wave.open(str(Path(sys.argv[1]) / "cancion.wav")); C = np.frombuffer(w.readframes(10**9), "<i2").reshape(-1, 2) / 32768
with sync_playwright() as p:
    b, g = navegador(p, 400, 300); g.set_default_timeout(90000)
    g.route(re.compile(r"/prueba\.mka$"), lambda r: r.fulfill(status=200, body=Path(sys.argv[2]).read_bytes()))
    g.goto(f"http://127.0.0.1:{sirve()}/pruebas/sonido.html"); g.wait_for_function("window.listo")
    print("el tope sube", round(g.evaluate("tope()"), 3), "dB")
    r = g.evaluate("""() => graba(async ({ s, f, espera }) => { const m = []; await espera(5); m.push(['antes de abrir', s.ahora]); await s.pon(f(1), { sigue: true }); await espera(5); m.push(['en pistas', s.ahora]); s.salta(30); await espera(4); m.push(['tras saltar', s.ahora]); s.pistas[2].callada = true; s.ajusta(); await espera(1.5); s.pistas[2].callada = false; s.ajusta(); await espera(2); return m; })""")
    b.close()
x = np.frombuffer(base64.b64decode(r["pcm"]), "<f4").reshape(-1, 2).astype(float)
print("marcas", r["marcas"], "· huecos del grabador:", r["huecos"], "· segundos", round(len(x) / 48000, 2))
# Por tramos: con qué desfase cuadra, y qué tanto se parece en cada medio segundo
def cuadra(a, z, cerca):
    n, y = int((z - a) * 48000), x[int(a * 48000):int(z * 48000)].mean(1); c = C.mean(1); mejor = None
    for d in range(int((cerca - .25) * 48000), int((cerca + .25) * 48000)):
        o = c[int(a * 48000) + d: int(a * 48000) + d + n] if int(a * 48000) + d >= 0 else None
        if o is None or len(o) < n: continue
        e = float(((y[::97] - o[::97]) ** 2).sum()); mejor = min(mejor or (9e9, 0), (e, d))
    return mejor[1]
for nombre, a, z, cerca in (("canción", 1.0, 4.5, -.1), ("pistas", 6.0, 9.5, -.1), ("tras saltar a 0:30", 11.0, 13.5, 19.9)):
    d = cuadra(a, z, cerca); print(f"{nombre}: desfase {d / 48000:.5f} s", end=" · diferencia por medio segundo (dB):")
    for i in range(int(a * 48000), int(z * 48000), 24000): o, y = C[i + d:i + d + 24000], x[i:i + 24000]; print(f" {20 * np.log10(np.sqrt(((y - o) ** 2).mean()) / np.sqrt((o ** 2).mean()) + 1e-9):.0f}", end="")
    print()
# Y en los cambios: ¿hay silencio o un salto brusco?
for t in (r["marcas"][0][1] + .1, r["marcas"][1][1] + .1): i = int(t * 48000); y = x[i - 4800:i + 14400].mean(1); e = [round(20 * np.log10(np.sqrt((y[k:k + 480] ** 2).mean()) + 1e-9)) for k in range(0, len(y) - 480, 960)]; print(f"alrededor de {t:.2f} s, volumen cada 20 ms: {e} · mayor salto entre muestras {abs(np.diff(y)).max():.3f}")
