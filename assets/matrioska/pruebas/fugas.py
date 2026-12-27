"""fugas.py — ¿se queda memoria de video al cambiar de canción? Pone y quita la misma ocho veces; los números no deben crecer.

SPDX-FileCopyrightText: 2026 Andromeda Linux
SPDX-License-Identifier: GPL-2.0-or-later
"""
from playwright.sync_api import sync_playwright
from ver import navegador, sirve
with sync_playwright() as p:
    b, g = navegador(p, 500, 400, locale="es-MX"); g.set_default_timeout(120000); g.goto(f"http://127.0.0.1:{sirve()}/pagina/index.html"); g.wait_for_function("matrioska.estado.llegadas === 4")
    print(g.evaluate("""async () => { const E = matrioska.escena, l = E.lista.map(x => ({ cual: x.cual, onda: x.onda, pistas: x.pistas })), s = []; E.r.setAnimationLoop(null); for (let i = 0; i < 8; i++) { await E.pon(l); for (let k = 0; k < 4; k++) { E.activa = k; E.acomoda(k); E.cuadro(.03); } s.push(JSON.stringify(E.r.info.memory) + ' espejo ' + E.espejo.children.length + ' mundo ' + E.mundo.children.length); } return s.join('\\n'); }""")); b.close()
