/* flac.js — FLAC en JavaScript: escribe y lee cuadros, sin perder ni un bit.
   Sirve en la página, en un Worker y en Node.

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */
(function (raiz) {
'use strict';

const BLOQUE = 4096, ORDEN = 8, PRECISION = 13;

// ── Las dos sumas de control de cada cuadro ────────────────────────────────────────────────────
const CRC8 = new Uint8Array(256), CRC16 = new Uint16Array(256);
for (let i = 0; i < 256; i++) {
  let a = i, b = i << 8;
  for (let k = 0; k < 8; k++) { a = a & 128 ? (a << 1) ^ 0x07 : a << 1; b = b & 32768 ? (b << 1) ^ 0x8005 : b << 1; }
  CRC8[i] = a; CRC16[i] = b;
}
const crc8 = (b, i, f) => { let c = 0; for (; i < f; i++) c = CRC8[c ^ b[i]]; return c; };
const crc16 = (b, i, f) => { let c = 0; for (; i < f; i++) c = ((c << 8) & 0xffff) ^ CRC16[(c >> 8) ^ b[i]]; return c; };

// ── Escribir ───────────────────────────────────────────────────────────────────────────────────
class Pluma {                                                // junta bits sueltos en bytes
  constructor(cabe) { this.b = new Uint8Array(cabe); this.p = 0; this.v = 0; this.n = 0; }
  pon(x, n) {
    if (n > 16) { this.pon(Math.floor(x / 65536) & (n === 32 ? 0xffff : (1 << (n - 16)) - 1), n - 16); n = 16; x &= 0xffff; }
    this.v = (this.v << n) | (x & ((1 << n) - 1)); this.n += n;
    while (this.n >= 8) { this.n -= 8; this.b[this.p++] = this.v >>> this.n; }
    this.v &= (1 << this.n) - 1;
  }
  ceros(q) { while (q >= 16) { this.pon(0, 16); q -= 16; } this.pon(1, q + 1); }        // q ceros y un uno
  cierra() { if (this.n) this.pon(0, 8 - this.n); }
}

const VENTANAS = new Map();
function ventana(n) {                                        // suaviza las orillas antes de buscar el patrón
  let w = VENTANAS.get(n);
  if (!w) {
    w = new Float64Array(n); const o = Math.max(1, Math.floor(n / 4));
    for (let i = 0; i < n; i++) w[i] = i < o ? 0.5 - 0.5 * Math.cos(Math.PI * i / o) : i >= n - o ? 0.5 - 0.5 * Math.cos(Math.PI * (n - 1 - i) / o) : 1;
    VENTANAS.set(n, w);
  }
  return w;
}

const cuesta = (suma, n) => {                                // bits que tomaría guardar n restos que suman «suma»
  if (!suma) return n;
  const k = Math.max(0, Math.floor(Math.log2(2 * suma / n)));
  return n * (k + 1) + 2 * suma / 2 ** k;
};

/** El mejor modo de contar una señal: igual, con diferencias (0 a 4) o adivinando con lo anterior (LPC). */
function mira(x, n, bits) {
  let igual = true;
  for (let i = 1; i < n; i++) if (x[i] !== x[0]) { igual = false; break; }
  if (igual) return { modo: 0, bits: 8 + bits };
  let mejor = { modo: 1, bits: 8 + n * bits };
  if (n > 32) {
    let a = 0, b = 0, c = 0, d = 0, e = 0, p0 = x[3], p1 = x[3] - x[2], p2 = p1 - (x[2] - x[1]), p3 = p2 - ((x[2] - x[1]) - (x[1] - x[0]));
    for (let i = 4; i < n; i++) {
      const r0 = x[i], r1 = r0 - p0, r2 = r1 - p1, r3 = r2 - p2, r4 = r3 - p3;
      a += Math.abs(r0); b += Math.abs(r1); c += Math.abs(r2); d += Math.abs(r3); e += Math.abs(r4);
      p0 = r0; p1 = r1; p2 = r2; p3 = r3;
    }
    [a, b, c, d, e].forEach((s, o) => { const t = 8 + o * bits + 6 + cuesta(s, n - 4); if (t < mejor.bits) mejor = { modo: 2, orden: o, bits: t }; });
    const lpc = adivina(x, n, bits);
    if (lpc && lpc.bits < mejor.bits) mejor = lpc;
  }
  return mejor;
}

const pesada = new Float64Array(65536);
function adivina(x, n, bits) {
  const w = ventana(n), ac = new Float64Array(ORDEN + 1);
  for (let i = 0; i < n; i++) pesada[i] = x[i] * w[i];
  for (let l = 0; l <= ORDEN; l++) { let s = 0; for (let i = l; i < n; i++) s += pesada[i] * pesada[i - l]; ac[l] = s; }
  if (!(ac[0] > 0)) return null;
  const a = new Float64Array(ORDEN); let err = ac[0] * (1 + 1e-9);
  for (let i = 0; i < ORDEN; i++) {
    let r = -ac[i + 1];
    for (let j = 0; j < i; j++) r -= a[j] * ac[i - j];
    r /= err; a[i] = r;
    for (let j = 0; j < i >> 1; j++) { const t = a[j]; a[j] += r * a[i - 1 - j]; a[i - 1 - j] += r * t; }
    if (i & 1) a[i >> 1] += a[i >> 1] * r;
    err *= 1 - r * r;
    if (!(err > 0)) return null;
  }
  let tope = 0; for (const v of a) tope = Math.max(tope, Math.abs(v));
  if (!(tope > 0)) return null;
  const corre = Math.min(15, PRECISION - 2 - Math.floor(Math.log2(tope)));
  if (corre < 0) return null;
  const q = new Int32Array(ORDEN), max = 2 ** (PRECISION - 1) - 1; let resto = 0;
  for (let i = 0; i < ORDEN; i++) { resto += -a[i] * 2 ** corre; q[i] = Math.max(-max - 1, Math.min(max, Math.round(resto))); resto -= q[i]; }
  const r = restos(x, n, q, corre); let suma = 0;
  for (let i = ORDEN; i < n; i++) { const v = r[i]; suma += v < 0 ? -v : v; if (v > 1e9 || v < -1e9) return null; }
  return { modo: 3, q, corre, r, bits: 8 + ORDEN * bits + 9 + ORDEN * PRECISION + 6 + cuesta(suma, n - ORDEN) };
}

function restos(x, n, q, corre) {
  const r = new Int32Array(n), m = 1 / 2 ** corre, [q0, q1, q2, q3, q4, q5, q6, q7] = q;
  for (let i = ORDEN; i < n; i++)
    r[i] = x[i] - Math.floor((q0 * x[i - 1] + q1 * x[i - 2] + q2 * x[i - 3] + q3 * x[i - 4] + q4 * x[i - 5] + q5 * x[i - 6] + q6 * x[i - 7] + q7 * x[i - 8]) * m);
  return r;
}

function diferencias(x, n, orden) {
  const r = new Int32Array(n);
  for (let i = orden; i < n; i++)
    r[i] = orden === 0 ? x[i] : orden === 1 ? x[i] - x[i - 1] : orden === 2 ? x[i] - 2 * x[i - 1] + x[i - 2]
      : orden === 3 ? x[i] - 3 * x[i - 1] + 3 * x[i - 2] - x[i - 3] : x[i] - 4 * x[i - 1] + 6 * x[i - 2] - 4 * x[i - 3] + x[i - 4];
  return r;
}

function ponRestos(p, r, n, orden) {
  let maxPo = 0; while (maxPo < 6 && !((n >> maxPo) & 1) && (n >> (maxPo + 1)) > orden) maxPo++;
  const partes = 1 << maxPo, largo = n >> maxPo; let sumas = new Float64Array(partes);
  for (let k = 0; k < partes; k++) { let s = 0; for (let i = Math.max(orden, k * largo), f = (k + 1) * largo; i < f; i++) { const v = r[i]; s += v < 0 ? -v * 2 - 1 : v * 2; } sumas[k] = s; }
  let mejor = null;
  for (let po = maxPo; po >= 0; po--) {                      // de muchas partes chicas a una sola
    const l = n >> po, ks = new Uint8Array(1 << po); let bits = 0;
    for (let k = 0; k < ks.length; k++) {
      const m = k ? l : l - orden, s = sumas[k]; let c = s > m ? Math.min(29, Math.floor(Math.log2(s / m))) : 0, t = m * (c + 1) + s / 2 ** c;
      const u = m * (c + 2) + s / 2 ** (c + 1); if (u < t && c < 29) { c++; t = u; }
      ks[k] = c; bits += t + 5;
    }
    if (!mejor || bits < mejor.bits) mejor = { po, ks, bits };
    const otra = new Float64Array(sumas.length >> 1); for (let k = 0; k < otra.length; k++) otra[k] = sumas[2 * k] + sumas[2 * k + 1]; sumas = otra;
  }
  const ancho = mejor.ks.some(k => k > 14) ? 5 : 4;
  p.pon(ancho === 5 ? 1 : 0, 2); p.pon(mejor.po, 4);
  const l = n >> mejor.po;
  mejor.ks.forEach((k, j) => {
    p.pon(k, ancho); const m = 2 ** k;
    for (let i = j ? j * l : orden, f = (j + 1) * l; i < f; i++) {
      const v = r[i], z = v < 0 ? -v * 2 - 1 : v * 2;
      p.ceros(Math.floor(z / m)); if (k) p.pon(z % m, k);
    }
  });
}

function ponSenal(p, x, n, bits, como) {
  if (como.modo === 0) { p.pon(0, 8); p.pon(x[0], bits); return; }
  if (como.modo === 1) { p.pon(2, 8); for (let i = 0; i < n; i++) p.pon(x[i], bits); return; }
  const orden = como.modo === 2 ? como.orden : ORDEN;
  p.pon((como.modo === 2 ? 8 | orden : 32 | (ORDEN - 1)) << 1, 8);
  for (let i = 0; i < orden; i++) p.pon(x[i], bits);
  if (como.modo === 3) { p.pon(PRECISION - 1, 4); p.pon(como.corre, 5); for (const c of como.q) p.pon(c, PRECISION); }
  ponRestos(p, como.modo === 3 ? como.r : diferencias(x, n, orden), n, orden);
}

const HZ = { 88200: 1, 176400: 2, 192000: 3, 8000: 4, 16000: 5, 22050: 6, 24000: 7, 32000: 8, 44100: 9, 48000: 10, 96000: 11 }, BITS = { 8: 1, 12: 2, 16: 4, 20: 5, 24: 6 };

function cuadro(canales, i, n, hz, bits, numero) {
  const c = canales.length, ver = canales.map(x => x.subarray(i, i + n));
  let modo = c - 1, senales = ver.map(x => [x, bits, mira(x, n, bits)]);
  if (c === 2) {
    const [l, r] = ver, m = new Int32Array(n), s = new Int32Array(n);
    for (let k = 0; k < n; k++) { m[k] = (l[k] + r[k]) >> 1; s[k] = l[k] - r[k]; }
    const M = [m, bits, mira(m, n, bits)], S = [s, bits + 1, mira(s, n, bits + 1)], [L, R] = senales;
    const juntas = [[1, L, R], [8, L, S], [9, S, R], [10, M, S]].map(j => [j[1][2].bits + j[2][2].bits, ...j]).sort((a, b) => a[0] - b[0])[0];
    modo = juntas[1]; senales = [juntas[2], juntas[3]];
  }
  const p = new Pluma(64 + c * (n * (bits + 1) / 8 + 64) * 1.2 | 0), ultimo = n !== BLOQUE;
  p.pon(0xfff8, 16); p.pon(ultimo ? 7 : 12, 4); p.pon(HZ[hz] || 0, 4); p.pon(modo, 4); p.pon(BITS[bits] || 0, 3); p.pon(0, 1);
  if (numero < 0x80) p.pon(numero, 8);
  else {
    let resto = 1; while (numero >= 2 ** (6 * resto + 6 - resto)) resto++;
    p.pon((0xff << (7 - resto)) & 0xff | Math.floor(numero / 64 ** resto), 8);
    for (let k = resto - 1; k >= 0; k--) p.pon(0x80 | Math.floor(numero / 64 ** k) % 64, 8);
  }
  if (ultimo) p.pon(n - 1, 16);
  p.pon(crc8(p.b, 0, p.p), 8);
  for (const [x, b, como] of senales) ponSenal(p, x, n, b, como);
  p.cierra(); p.pon(crc16(p.b, 0, p.p), 16);
  return p.b.slice(0, p.p);
}

/** canales: un Int32Array por canal. Devuelve los cuadros y la ficha del audio (STREAMINFO). */
function escribe(canales, hz, bits, avisa) {
  const total = canales[0].length, cuadros = []; let chico = 1e9, grande = 0;
  for (let i = 0, k = 0; i < total; i += BLOQUE, k++) {
    const q = cuadro(canales, i, Math.min(BLOQUE, total - i), hz, bits, k);
    cuadros.push(q); chico = Math.min(chico, q.length); grande = Math.max(grande, q.length);
    if (avisa && !(k % 64)) avisa(i / total);
  }
  return { cuadros, bloque: BLOQUE, muestras: total, hz, bits, canales: canales.length, ficha: ficha({ hz, bits, canales: canales.length, muestras: total, chico, grande }) };
}

function ficha({ hz, bits, canales, muestras, chico = 0, grande = 0 }) {
  const p = new Pluma(34);
  p.pon(BLOQUE, 16); p.pon(BLOQUE, 16); p.pon(chico, 24); p.pon(grande, 24); p.pon(hz, 20); p.pon(canales - 1, 3); p.pon(bits - 1, 5);
  p.pon(Math.floor(muestras / 2 ** 32), 4); p.pon(muestras % 2 ** 32, 32); p.p = 34;
  return p.b;
}
/** Lo que va al principio de un .flac, y también lo que Matroska llama CodecPrivate. */
const principio = f => Uint8Array.from([0x66, 0x4c, 0x61, 0x43, 0x80, 0, 0, 34, ...f]);

function leeFicha(b) {                                        // de un CodecPrivate o del principio de un .flac
  let p = b[0] === 0x66 ? 4 : 0;
  if (b.length >= p + 38 && (b[p] & 127) === 0) p += 4;
  const v = new DataView(b.buffer, b.byteOffset + p, 34), x = v.getUint32(10);
  return { hz: x >>> 12, canales: ((x >>> 9) & 7) + 1, bits: ((x >>> 4) & 31) + 1, muestras: (x & 15) * 2 ** 32 + v.getUint32(14) };
}

// ── Leer ───────────────────────────────────────────────────────────────────────────────────────
class Lupa {
  constructor(b, p) { this.b = b; this.p = p; this.v = 0; this.n = 0; }
  bits(n) {
    if (n > 24) { const a = this.bits(n - 16); return a * 65536 + this.bits(16); }
    while (this.n < n) { this.v = (this.v << 8) | this.b[this.p++]; this.n += 8; }
    this.n -= n;
    return (this.v >>> this.n) & (2 ** n - 1);
  }
  signo(n) { const x = this.bits(n); return x >= 2 ** (n - 1) ? x - 2 ** n : x; }
  ceros() {
    let q = 0;
    for (;;) {
      if (this.n) {
        const z = Math.clz32(this.v << (32 - this.n));
        if (z < this.n) { this.n -= z + 1; return q + z; }
        q += this.n; this.n = 0;
      }
      if (this.p >= this.b.length) throw new Error('El audio está cortado.');
      this.v = this.b[this.p++]; this.n = 8;
    }
  }
  cierra() { this.n = 0; }
}

function leeSenal(l, n, bits) {
  if (l.bits(1)) throw new Error('El audio está dañado.');
  const tipo = l.bits(6); let sobra = 0;
  if (l.bits(1)) { sobra = l.ceros() + 1; bits -= sobra; }
  const x = new Int32Array(n);
  if (tipo === 0) x.fill(l.signo(bits));
  else if (tipo === 1) for (let i = 0; i < n; i++) x[i] = l.signo(bits);
  else if (tipo >= 8 && tipo <= 12) {
    const o = tipo - 8; for (let i = 0; i < o; i++) x[i] = l.signo(bits);
    leeRestos(l, x, n, o);
    if (o === 1) for (let i = 1; i < n; i++) x[i] += x[i - 1];
    else if (o === 2) for (let i = 2; i < n; i++) x[i] += 2 * x[i - 1] - x[i - 2];
    else if (o === 3) for (let i = 3; i < n; i++) x[i] += 3 * x[i - 1] - 3 * x[i - 2] + x[i - 3];
    else if (o === 4) for (let i = 4; i < n; i++) x[i] += 4 * x[i - 1] - 6 * x[i - 2] + 4 * x[i - 3] - x[i - 4];
  } else if (tipo >= 32) {
    const o = tipo - 31; for (let i = 0; i < o; i++) x[i] = l.signo(bits);
    const precision = l.bits(4) + 1, corre = l.signo(5), q = new Float64Array(o); for (let i = 0; i < o; i++) q[i] = l.signo(precision);
    leeRestos(l, x, n, o);
    const m = 1 / 2 ** corre;
    for (let i = o; i < n; i++) { let s = 0; for (let j = 0; j < o; j++) s += q[j] * x[i - 1 - j]; x[i] += Math.floor(s * m); }
  } else throw new Error('El audio está dañado.');
  if (sobra) for (let i = 0; i < n; i++) x[i] <<= sobra;
  return x;
}

function leeRestos(l, x, n, orden) {
  const ancho = l.bits(2) === 1 ? 5 : 4, po = l.bits(4), largo = n >> po, escape = (1 << ancho) - 1;
  for (let k = 0, i = orden; k < 1 << po; k++) {
    const c = l.bits(ancho), fin = (k + 1) * largo;
    if (c === escape) { const b = l.bits(5); for (; i < fin; i++) x[i] = b ? l.signo(b) : 0; continue; }
    const m = 2 ** c;
    for (; i < fin; i++) { const z = l.ceros() * m + (c ? l.bits(c) : 0); x[i] = z % 2 ? -(z + 1) / 2 : z / 2; }
  }
}

const N_HZ = [0, 88200, 176400, 192000, 8000, 16000, 22050, 24000, 32000, 44100, 48000, 96000], N_BITS = [0, 8, 12, 0, 16, 20, 24, 32];

/** Lee el cuadro que empieza en b[p]. Devuelve sus canales y dónde sigue el siguiente. */
function leeCuadro(b, p, info) {
  if (b[p] !== 0xff || (b[p + 1] & 0xfe) !== 0xf8) throw new Error('Aquí no empieza un cuadro de audio.');
  const l = new Lupa(b, p + 2), cb = l.bits(4), ch = l.bits(4), modo = l.bits(4), cs = l.bits(3); l.bits(1);
  let u = l.bits(8), numero = u;
  if (u >= 0xc0) { let r = Math.clz32(~(u << 24)) - 1; numero = u & (0x3f >> r); while (r--) numero = numero * 64 + (l.bits(8) & 63); }
  const n = cb === 1 ? 192 : cb <= 5 ? 576 << (cb - 2) : cb === 6 ? l.bits(8) + 1 : cb === 7 ? l.bits(16) + 1 : 256 << (cb - 8);
  const hz = ch === 12 ? l.bits(8) * 1000 : ch === 13 ? l.bits(16) : ch === 14 ? l.bits(16) * 10 : N_HZ[ch] || info.hz, bits = N_BITS[cs] || info.bits;
  if (crc8(b, p, l.p) !== l.bits(8)) throw new Error('El audio está dañado.');
  const canales = [], c = modo < 8 ? modo + 1 : 2;
  for (let k = 0; k < c; k++) canales.push(leeSenal(l, n, bits + (modo === 8 && k === 1 || modo === 9 && k === 0 || modo === 10 && k === 1 ? 1 : 0)));
  l.cierra(); const fin = l.p; if (crc16(b, p, fin) !== l.bits(16)) throw new Error('El audio está dañado.');
  const [x, y] = canales;
  if (modo === 8) for (let i = 0; i < n; i++) y[i] = x[i] - y[i];
  else if (modo === 9) for (let i = 0; i < n; i++) x[i] += y[i];
  else if (modo === 10) for (let i = 0; i < n; i++) { const s = y[i], m = 2 * x[i] + (s & 1); x[i] = (m + s) >> 1; y[i] = (m - s) >> 1; }
  return { canales, n, hz, bits, numero, sigue: l.p };
}

/** Un .flac completo, a sus muestras. */
function leeArchivo(b, avisa) {
  if (String.fromCharCode(...b.subarray(0, 4)) !== 'fLaC') throw new Error('No es un FLAC.');
  const info = leeFicha(b); let p = 4;
  for (;;) { const ultimo = b[p] & 128, l = (b[p + 1] << 16) | (b[p + 2] << 8) | b[p + 3]; p += 4 + l; if (ultimo) break; }
  const trozos = []; let total = 0;
  while (p < b.length - 2) {
    const q = leeCuadro(b, p, info); trozos.push(q); total += q.n; p = q.sigue;
    if (avisa && !(trozos.length % 64)) avisa(p / b.length);
  }
  const canales = Array.from({ length: info.canales }, () => new Int32Array(total)); let i = 0;
  for (const q of trozos) { q.canales.forEach((x, k) => canales[k].set(x, i)); i += q.n; }
  return { canales, hz: info.hz, bits: info.bits };
}

raiz.Flac = { escribe, ficha, principio, leeFicha, leeCuadro, leeArchivo, BLOQUE };
if (typeof module !== 'undefined') module.exports = raiz.Flac;
})(typeof self !== 'undefined' ? self : globalThis);
