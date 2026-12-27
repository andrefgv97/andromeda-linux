/* matrioska.cjs — el formato: muñecas ligeras (adjuntas) y pesadas (en su propio elemento), leídas de vuelta y con ffmpeg.
   node pruebas/matrioska.cjs

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */
const { execFileSync } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path'), assert = require('assert');
const Flac = require('../pagina/flac.js'), M = require('../pagina/matrioska.js'), d = fs.mkdtempSync(path.join(os.tmpdir(), 'mtr-'));
const sh = (...a) => execFileSync(a[0], a.slice(1), { maxBuffer: 1 << 30, stdio: ['ignore', 'pipe', 'ignore'] }), hz = 48000, n = hz * 12;
const toca = (f, l = 1) => { const c = [0, 1].map(k => Int32Array.from({ length: Math.round(n * l) }, (_, i) => Math.round(7000 * Math.sin(i * f * .000131 + k) * Math.exp(-(i % 24000) / 9000)))); return { ...Flac.escribe(c, hz, 16), crudo: c }; };
(async () => {
  const pistas = [['Batería', 90, 'percusion'], ['Bajo', 65, 'bajo'], ['Guitarra', 196, 'melodia'], ['Voz', 330, 'voz']].map(([nombre, f, tipo], i) => ({ ...toca(f), nombre, tipo, color: '#e3a72' + i })), suma = [0, 1].map(k => pistas[0].crudo[k].map((x, i) => pistas.reduce((s, p) => s + p.crudo[k][i], 0))), mezcla = { ...Flac.escribe(suma, hz, 16), crudo: suma, nombre: 'Mezcla' };
  const comun = { titulo: 'Señal de ñandú', artista: 'Andrómeda', hecha: '2026-12-27', datos: { tempo: 92, tono: 'Do menor' } }, semilla = await M.escribe({ ...comun, muneca: 'semilla', pistas: [{ ...toca(440, .3), nombre: 'La idea' }], letra: 'Nació en un camión.' });
  const taller = peso => M.escribe({ ...comun, muneca: 'taller', pistas: [M.toctoc(2)], adjuntos: [{ nombre: 'proyecto.zip', mime: 'application/zip', datos: new Blob([new Uint8Array(peso).map((_, i) => i * 7)]) }] }, { blob: semilla, muneca: 'semilla' });
  for (const [nombre, peso] of [['ligera', 5e4], ['pesada', 6e7]]) {
    const p = await M.escribe({ ...comun, muneca: 'pistas', pistas: [mezcla, ...pistas] }, { blob: await taller(peso), muneca: 'taller' }), todo = await M.escribe({ ...comun, muneca: 'cancion', pistas: [mezcla], onda: M.perfil(mezcla.crudo) }, { blob: p, muneca: 'pistas' }), f = path.join(d, nombre + '.mka'); fs.writeFileSync(f, Buffer.from(await todo.arrayBuffer()));
    const lista = await M.todas(todo); assert.deepEqual(lista.map(x => x.muneca), ['cancion', 'pistas', 'taller', 'semilla']); assert.equal(lista[0].titulo, comun.titulo); assert.equal(lista[1].pistas.length, 5); assert.equal(lista[1].pistas[2].etiquetas.STEM_COLOR, '#e3a721'); assert.equal(lista[1].pistas[1].etiquetas.STEM_TYPE, 5); assert.ok(Math.abs(lista[0].largo - 12) < .01); assert.equal(M.leePerfil(lista[0].carta.onda).length, 360);
    for (const [k, quien] of [mezcla, ...pistas].entries()) { const pi = lista[1].pistas[k]; let i = 0; for (let r = 0; r < lista[1].racimos.length; r++) for (const q of (await M.racimo(lista[1], r))[pi.numero] || []) { const v = Flac.leeCuadro(q.b, 0, pi); assert.equal(v.numero * Flac.BLOQUE, i); v.canales.forEach((x, c) => { for (let j = 0; j < v.n; j++) if (x[j] !== quien.crudo[c][i + j]) throw new Error('distinto'); }); i += v.n; } assert.equal(i, quien.crudo[0].length); }
    // Para los demás programas es un .mka normal, y la carta dice bien cómo sacar a la de adentro a mano
    const oye = a => sh('ffmpeg', '-v', 'error', '-i', a, '-map', '0:a:0', '-f', 's16le', '-'), crudo = Buffer.alloc(n * 4); for (let i = 0; i < n; i++) for (const c of [0, 1]) crudo.writeInt16LE(suma[c][i], i * 4 + c * 2); assert.ok(oye(f).equals(crudo), 'ffmpeg oye otra cosa');
    const [, donde, cuanto] = (await M.saca(lista[0], lista[0].adjuntos.find(x => x.nombre === 'LEEME.txt')).text()).match(/byte (\d+) y mide (\d+)/).map(Number); assert.ok(fs.readFileSync(f).subarray(donde, donde + cuanto).equals(Buffer.from(await p.arrayBuffer())), 'la carta dice mal dónde empieza');
    const corta = await M.hasta(lista, 2), dos = await M.todas(corta); assert.deepEqual(dos.map(x => x.muneca), ['cancion', 'pistas']); assert.equal(dos[1].carta.dentro, null); assert.equal((await M.todas(await M.hasta(lista, 1))).length, 1); console.log(`bien, ${nombre}: ${(todo.size / 1e6).toFixed(1)} MB; hasta las pistas, ${(corta.size / 1e6).toFixed(1)} MB`);
  }
  fs.writeFileSync(path.join(d, 'x.raw'), Buffer.alloc(n * 4)); sh('ffmpeg', '-v', 'error', '-f', 's16le', '-ar', '48000', '-ac', '2', '-i', path.join(d, 'x.raw'), '-c:a', 'flac', path.join(d, 'ajena.mka')); const a = await M.abre(new Blob([fs.readFileSync(path.join(d, 'ajena.mka'))])); assert.equal(a.muneca, 'cancion'); assert.equal(a.pistas[0].codec, 'A_FLAC'); assert.equal(Object.keys(await M.racimo(a, 0)).length, 1);
  await assert.rejects(M.abre(new Blob(['hola, no soy una canción'.repeat(9)])), /no-es-mka/); console.log('bien, las de otros programas'); fs.rmSync(d, { recursive: true });
})().catch(e => { console.error(e); process.exit(1); });
