/* larga.cjs — una canción de cinco minutos con doce pistas de 24 bits, armada con lo mismo que usa la página. Tarda como un minuto.
   node pruebas/larga.cjs

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */
const T = require('../pagina/trabajador.js'), M = require('../pagina/matrioska.js'), assert = require('assert');
(async () => {
  const hz = 48000, n = hz * 300, ids = [], mb = () => Math.round(process.memoryUsage().rss / 1e6); console.log('al empezar', mb(), 'MB'); const t0 = Date.now();
  for (let k = 0; k < 13; k++) { // un WAV de 24 bits, como los que salen de cualquier programa
    const b = Buffer.alloc(44 + n * 6); b.write('RIFF', 0); b.writeUInt32LE(36 + n * 6, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(2, 22); b.writeUInt32LE(hz, 24); b.writeUInt32LE(hz * 6, 28); b.writeUInt16LE(6, 32); b.writeUInt16LE(24, 34); b.write('data', 36); b.writeUInt32LE(n * 6, 40);
    let s = k + 1, y = 0; for (let i = 0; i < n; i++) { s = (s * 1103515245 + 12345) & 0x7fffffff; y = y * .93 + (s / 0x7fffffff - .5) * 90000; const e = Math.exp(-(i % 24000) / 9000), v = Math.round(y * e + 900000 * Math.sin(i * .01 * (k + 1)) * e), p = 44 + i * 6; b[p] = v; b[p + 1] = v >> 8; b[p + 2] = v >> 16; b[p + 3] = v; b[p + 4] = v >> 8; b[p + 5] = v >> 16; }
    ids.push((await T.audio({ blob: new Blob([b]) })).id); if (k % 4 === 0) console.log(`pista ${k}: ${mb()} MB, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  }
  const t1 = Date.now(), b = await T.arma({ titulo: 'Larga', artista: 'Prueba', cancion: ids[0], pistas: ids.slice(1).map((id, i) => ({ id, nombre: 'Pista ' + (i + 1), que: 'otra', color: '#aa5533', tipo: 'otra' })), taller: { datos: { programa: 'REAPER', tempo: '120', archivos: ['secreto.rpp'] } }, semilla: { letra: 'hola' } });
  console.log(`armada: ${(b.size / 1e6).toFixed(0)} MB en ${((Date.now() - t1) / 1000).toFixed(1)} s`); const l = await M.todas(b); assert.deepEqual(l.map(x => x.muneca), ['cancion', 'pistas', 'taller', 'semilla']);
  // Al compartir sin el taller, en el archivo no queda con qué se hizo ni cómo se llaman sus archivos
  for (const n of [1, 2]) { const x = await M.hasta(l, n), q = await M.todas(x); assert.equal(q.length, n); assert.ok(!JSON.stringify(q.map(m => m.carta)).match(/REAPER|secreto|taller|hola/)); } assert.deepEqual(l[2].carta.datos.archivos, ['secreto.rpp']); assert.equal(l[1].pistas.length, 13); const r = await M.racimo(l[1], 77); assert.equal(Object.keys(r).length, 13); console.log('se abre bien ·', l[1].racimos.length, 'racimos');
})().catch(e => { console.error(e); process.exit(1); });
