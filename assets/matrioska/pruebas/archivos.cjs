/* archivos.cjs — WAV, AIFF, FLAC y cajas .zip, contra ffmpeg, unzip y Python.
   node pruebas/archivos.cjs

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */
const { execFileSync } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path'), assert = require('assert');
const A = require('../pagina/archivos.js'), d = fs.mkdtempSync(path.join(os.tmpdir(), 'arc-')), ff = (...a) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...a], { maxBuffer: 1 << 30 });
(async () => {
  for (const [ext, fmt, bits] of [['wav', 'pcm_s16le', 16], ['wav', 'pcm_s24le', 24], ['wav', 'pcm_s32le', 24], ['wav', 'pcm_f32le', 24], ['wav', 'pcm_u8', 8], ['aiff', 'pcm_s16be', 16], ['aiff', 'pcm_s24be', 24], ['aiff', 'pcm_f32be', 24], ['aiff', 'pcm_s16le', 16], ['flac', 'flac', 16]]) {
    const f = path.join(d, `${fmt}.${ext}`); ff('-f', 'lavfi', '-i', 'anoisesrc=d=1:c=pink:r=44100:a=0.5', '-ac', '2', '-c:a', fmt, ...(fmt === 'flac' ? ['-sample_fmt', 's16'] : []), f);
    const v = A.audio(new Uint8Array(fs.readFileSync(f))); assert.equal(v.bits, bits, fmt); assert.equal(v.hz, 44100); assert.equal(v.canales.length, 2);
    const r = ff('-i', f, '-f', 's32le', '-'), n = r.length / 8; assert.equal(v.canales[0].length, n); let dif = 0; const m = 2 ** (32 - bits); for (let i = 0; i < n; i++) dif = Math.max(dif, Math.abs(r.readInt32LE(i * 8 + 4) / m - v.canales[1][i])); assert.ok(dif <= 1, `${fmt} se aleja ${dif}`); console.log('bien', ext, fmt, bits, 'diferencia máxima', dif.toFixed(2));
  }
  const z = await A.empaca([{ nombre: 'Canción/ñandú.txt', blob: new Blob(['hola']) }, { nombre: 'Canción/grande.bin', blob: new Blob([new Uint8Array(6e6).fill(3)]) }]), f = path.join(d, 'c.zip'); fs.writeFileSync(f, Buffer.from(await z.arrayBuffer()));
  assert.ok(/No errors/.test(execFileSync('unzip', ['-t', f]).toString())); assert.ok(execFileSync('unzip', ['-l', f]).toString().includes('ñandú'));
  const l = await A.desempaca(z); assert.equal(await (await l[0].saca()).text(), 'hola'); assert.equal(l[1].nombre, 'Canción/grande.bin');
  execFileSync('python3', ['-c', `import zipfile; z=zipfile.ZipFile('${d}/a.zip','w',zipfile.ZIP_DEFLATED); z.writestr('x/apretado.txt','hola '*4000)`]); const q = await A.desempaca(new Blob([fs.readFileSync(d + '/a.zip')])); assert.equal((await (await q[0].saca()).text()).length, 20000);
  console.log('bien, las cajas'); fs.rmSync(d, { recursive: true });
})().catch(e => { console.error(e); process.exit(1); });
