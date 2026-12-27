/* flac.cjs — lo que escribe pagina/flac.js, leído por ffmpeg; y al revés. Hace falta ffmpeg.
   node pruebas/flac.cjs

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */
const { execFileSync } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path');
const Flac = require('../pagina/flac.js');
const d = fs.mkdtempSync(path.join(os.tmpdir(), 'flac-'));
const crudo = (c, bits) => { const b = Buffer.alloc(c[0].length * c.length * bits / 8); let p = 0; for (let i = 0; i < c[0].length; i++) for (const x of c) { b.writeIntLE(x[i], p, bits / 8); p += bits / 8; } return b; };
let malos = 0;
function caso(nombre, canales, hz, bits) {
  const t0 = performance.now(), f = Flac.escribe(canales, hz, bits), t1 = performance.now(), a = path.join(d, nombre + '.flac');
  const todo = Buffer.concat([Flac.principio(f.ficha), ...f.cuadros]); fs.writeFileSync(a, todo);
  const suyo = execFileSync('ffmpeg', ['-v', 'error', '-i', a, '-f', bits === 16 ? 's16le' : 's24le', '-'], { maxBuffer: 1 << 30 }), mio = crudo(canales, bits);
  const t2 = performance.now(), v = Flac.leeArchivo(new Uint8Array(todo)), t3 = performance.now();
  const bien = suyo.equals(mio), vuelve = v.canales.every((x, k) => Buffer.from(x.buffer).equals(Buffer.from(canales[k].buffer, canales[k].byteOffset, canales[k].byteLength)));
  let ref = ''; try { fs.writeFileSync(path.join(d, 'x.raw'), mio); const r = path.join(d, 'ref.flac'); execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', bits === 16 ? 's16le' : 's24le', '-ar', hz, '-ac', canales.length, '-i', path.join(d, 'x.raw'), '-compression_level', '5', ...(bits === 24 ? ['-sample_fmt', 's32'] : []), r]); ref = (fs.statSync(r).size / todo.length).toFixed(3); } catch (e) { ref = '?'; }
  if (!bien || !vuelve) malos++;
  console.log(`${bien && vuelve ? 'bien' : 'MAL '} ${nombre.padEnd(16)} ffmpeg=${bien} vuelta=${vuelve} pesa ${(100 * todo.length / mio.length).toFixed(1)} % (ffmpeg/mío ${ref}) escribe ${(canales[0].length / hz / (t1 - t0) * 1000).toFixed(0)}x lee ${(canales[0].length / hz / (t3 - t2) * 1000).toFixed(0)}x`);
}
const n = 48000 * 3 + 777, r = (f) => Int32Array.from({ length: n }, (_, i) => Math.round(f(i)));
let s = 7; const azar = () => (s = (s * 1103515245 + 12345) % 2147483648) / 2147483648 * 2 - 1;
caso('seno-16', [r(i => 9000 * Math.sin(i / 20)), r(i => 8000 * Math.sin(i / 21))], 48000, 16);
caso('ruido-16', [r(() => 32767 * azar()), r(() => 32767 * azar())], 44100, 16);
caso('silencio', [r(() => 0), r(() => 0)], 44100, 16);
caso('mono-24', [r(i => 6e6 * Math.sin(i / 33) + 9e5 * azar())], 96000, 24);
caso('tope-24', [r(i => i % 97 < 48 ? 8388607 : -8388608), r(i => i % 89 < 44 ? -8388608 : 8388607)], 48000, 24);
caso('chispas', [r(i => i % 5000 ? 0 : 30000 * azar()), r(i => i > 60000 ? 200 * azar() : 0)], 48000, 16);
caso('acordes', [r(i => [261.6, 329.6, 392].reduce((q, h, k) => q + 5000 * Math.sin(i * h * .000131 + k) * Math.exp(-(i % 24000) / 9000), 40 * azar())), r(i => [130.8, 392, 523.3].reduce((q, h, k) => q + 5000 * Math.sin(i * h * .000131 + k) * Math.exp(-(i % 24000) / 7000), 40 * azar()))], 44100, 16);
// 24 bits y cuadros hechos por otro programa: que también se lean
execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'lavfi', '-i', 'anoisesrc=d=2:c=pink:r=44100:a=0.4', '-ac', '2', '-sample_fmt', 's32', '-c:a', 'flac', '-compression_level', '12', path.join(d, 'otro.flac')]);
const o = Flac.leeArchivo(new Uint8Array(fs.readFileSync(path.join(d, 'otro.flac')))), oo = execFileSync('ffmpeg', ['-v', 'error', '-i', path.join(d, 'otro.flac'), '-f', 's24le', '-'], { maxBuffer: 1 << 30 });
const igual = crudo(o.canales, 24).equals(oo); if (!igual) malos++; console.log(igual ? 'bien' : 'MAL ', 'el de ffmpeg, a 24 bits', o.bits, o.hz);
fs.rmSync(d, { recursive: true }); process.exit(malos ? 1 : 0);
