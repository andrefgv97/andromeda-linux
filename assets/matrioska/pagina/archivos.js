/* archivos.js — lo que traen las personas: WAV, AIFF, FLAC, carpetas y cajas .zip.

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */
(function (raiz) {
'use strict';
const Flac = raiz.Flac || require('./flac.js');
const letras = (b, p, n) => String.fromCharCode(...b.subarray(p, p + n));

// ── Audio sin comprimir ────────────────────────────────────────────────────────────────────────
/** Muestras intercaladas a un Int32Array por canal. Los de 32 bits bajan a 24, que es lo que guarda FLAC. */
function separa(b, p, n, canales, bits, flotante, grande) {
  const bytes = bits >> 3, salen = flotante || bits > 24 ? 24 : bits <= 8 ? 8 : bits <= 16 ? 16 : 24, total = Math.floor(n / (bytes * canales)), v = new DataView(b.buffer, b.byteOffset, b.byteLength);
  const s = Array.from({ length: canales }, () => new Int32Array(total)), le = !grande; let tope = 0;
  const lee = flotante ? (bytes === 8 ? q => v.getFloat64(q, le) : q => v.getFloat32(q, le)) : bytes === 1 ? (grande ? q => v.getInt8(q) : q => v.getUint8(q) - 128) : bytes === 2 ? q => v.getInt16(q, le)
    : bytes === 3 ? (grande ? q => (v.getInt8(q) << 16) | (b[q + 1] << 8) | b[q + 2] : q => (v.getInt8(q + 2) << 16) | (b[q + 1] << 8) | b[q]) : q => v.getInt32(q, le) >> 8;
  for (let i = 0; i < total; i++) for (let c = 0; c < canales; c++, p += bytes) {
    let x = lee(p); if (flotante) { tope = Math.max(tope, Math.abs(x)); x = Math.max(-8388608, Math.min(8388607, Math.round(x * 8388608))); } s[c][i] = x;
  }
  return { canales: s, bits: salen, paso: tope > 1 };          // paso: traía picos por encima de lo que cabe
}

function wav(b) {
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength); let p = 12, f = null, datos = null, largo64 = 0;
  while (p + 8 <= b.length && !(f && datos)) {
    const id = letras(b, p, 4); let n = v.getUint32(p + 4, true); const a = p + 8;
    if (id === 'ds64') largo64 = Number(v.getBigUint64(a + 8, true));
    if (id === 'fmt ') { let tipo = v.getUint16(a, true); if (tipo === 0xfffe) tipo = v.getUint16(a + 24, true); f = { tipo, canales: v.getUint16(a + 2, true), hz: v.getUint32(a + 4, true), bits: v.getUint16(a + 14, true) }; }
    if (id === 'data') { if (n === 0xffffffff) n = largo64 || b.length - a; datos = [a, Math.min(n, b.length - a)]; }
    p = a + n + (n & 1);
  }
  if (!f || !datos || (f.tipo !== 1 && f.tipo !== 3)) throw new Error('formato');
  return { hz: f.hz, ...separa(b, datos[0], datos[1], f.canales, f.bits, f.tipo === 3, false) };
}

function aiff(b) {
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength); let p = 12, f = null, datos = null;
  while (p + 8 <= b.length) {
    const id = letras(b, p, 4), n = v.getUint32(p + 4), a = p + 8;
    if (id === 'COMM') f = { canales: v.getUint16(a), bits: v.getUint16(a + 6), hz: Math.round((v.getUint32(a + 10) + v.getUint32(a + 14) / 2 ** 32) * 2 ** ((v.getUint16(a + 8) & 0x7fff) - 16383 - 31)), modo: n >= 22 ? letras(b, a + 18, 4) : 'NONE' };
    if (id === 'SSND') datos = [a + 8 + v.getUint32(a), Math.min(n - 8, b.length - a - 8)];
    p = a + n + (n & 1);
  }
  if (!f || !datos || !/^(NONE|twos|sowt|fl32|FL32|fl64|FL64|in24|in32)$/.test(f.modo)) throw new Error('formato');
  return { hz: f.hz, ...separa(b, datos[0], datos[1], f.canales, (f.bits + 7) & ~7, /^fl/i.test(f.modo), f.modo !== 'sowt') };
}

/** Un archivo de audio a sus muestras. Si no lo conocemos, avisa «formato» y lo intenta el navegador. */
function audio(b, avisa) {
  const a = letras(b, 0, 4), c = letras(b, 8, 4);
  if ((a === 'RIFF' || a === 'RF64') && c === 'WAVE') return wav(b);
  if (a === 'FORM' && /^AIF[FC]$/.test(c)) return aiff(b);
  if (a === 'fLaC') return Flac.leeArchivo(b, avisa);
  throw new Error('formato');
}

// ── Cajas .zip ─────────────────────────────────────────────────────────────────────────────────
const CRC = new Uint32Array(256); for (let i = 0; i < 256; i++) { let c = i; for (let k = 0; k < 8; k++) c = c & 1 ? (c >>> 1) ^ 0xedb88320 : c >>> 1; CRC[i] = c; }
async function crc(blob, avisa) {
  let c = ~0;
  for (let p = 0; p < blob.size; p += 1 << 22) { const b = new Uint8Array(await blob.slice(p, p + (1 << 22)).arrayBuffer()); for (let i = 0; i < b.length; i++) c = (c >>> 8) ^ CRC[(c ^ b[i]) & 255]; avisa?.(Math.min(blob.size, p + (1 << 22))); }
  return ~c >>> 0;
}

/** Guarda archivos juntos, tal cual, sin apretarlos: el audio no se deja apretar y así no hay que cargarlo. */
async function empaca(archivos, avisa) {
  const total = archivos.reduce((s, x) => s + x.blob.size, 0), partes = [], indice = []; let p = 0, van = 0;
  if (total > 4e9 || archivos.length > 65000) throw new Error('muy-grande');
  const f = new Date(), fecha = ((f.getFullYear() - 1980) << 9) | ((f.getMonth() + 1) << 5) | f.getDate(), hora = (f.getHours() << 11) | (f.getMinutes() << 5) | (f.getSeconds() >> 1);
  for (const x of archivos) {
    const nombre = new TextEncoder().encode(x.nombre), suma = await crc(x.blob, n => avisa?.((van + n) / Math.max(1, total))); van += x.blob.size;
    const comun = v => { v.setUint16(2, 0x0800, true); v.setUint16(4, 0, true); v.setUint16(6, hora, true); v.setUint16(8, fecha, true); v.setUint32(10, suma, true); v.setUint32(14, x.blob.size, true); v.setUint32(18, x.blob.size, true); v.setUint16(22, nombre.length, true); };
    const c = new Uint8Array(30), v = new DataView(c.buffer); v.setUint32(0, 0x04034b50, true); comun(new DataView(c.buffer, 4)); v.setUint16(4, 20, true); partes.push(c, nombre, x.blob);
    const d = new Uint8Array(46), w = new DataView(d.buffer); w.setUint32(0, 0x02014b50, true); w.setUint16(4, 20, true); comun(new DataView(d.buffer, 6)); w.setUint16(6, 20, true); w.setUint32(42, p, true); indice.push(d, nombre);
    p += 30 + nombre.length + x.blob.size;
  }
  const largo = indice.reduce((s, x) => s + x.length, 0), z = new Uint8Array(22), v = new DataView(z.buffer);
  v.setUint32(0, 0x06054b50, true); v.setUint16(8, archivos.length, true); v.setUint16(10, archivos.length, true); v.setUint32(12, largo, true); v.setUint32(16, p, true);
  return new Blob([...partes, ...indice, z], { type: 'application/zip' });
}

/** Qué hay en una caja .zip y cómo sacarlo. */
async function desempaca(blob) {
  const cola = new Uint8Array(await blob.slice(Math.max(0, blob.size - 66000)).arrayBuffer()); let e = cola.length - 22; const v = new DataView(cola.buffer);
  while (e >= 0 && v.getUint32(e, true) !== 0x06054b50) e--; if (e < 0) throw new Error('no-es-zip');
  const n = v.getUint16(e + 10, true), d = new Uint8Array(await blob.slice(v.getUint32(e + 16, true), v.getUint32(e + 16, true) + v.getUint32(e + 12, true)).arrayBuffer()), w = new DataView(d.buffer), s = [];
  for (let i = 0, p = 0; i < n && p + 46 <= d.length; i++) {
    const ln = w.getUint16(p + 28, true), nombre = new TextDecoder().decode(d.subarray(p + 46, p + 46 + ln)), modo = w.getUint16(p + 10, true), pesa = w.getUint32(p + 20, true), donde = w.getUint32(p + 42, true);
    s.push({ nombre, async saca() {
      const c = new DataView(await blob.slice(donde, donde + 30).arrayBuffer()), a = donde + 30 + c.getUint16(26, true) + c.getUint16(28, true), t = blob.slice(a, a + pesa);
      if (modo === 0) return t; if (modo !== 8) throw new Error('formato'); return new Response(t.stream().pipeThrough(new DecompressionStream('deflate-raw'))).blob();
    } });
    p += 46 + ln + w.getUint16(p + 30, true) + w.getUint16(p + 32, true);
  }
  return s;
}

raiz.Archivos = { audio, empaca, desempaca, crc };
if (typeof module !== 'undefined') module.exports = raiz.Archivos;
})(typeof self !== 'undefined' ? self : globalThis);
