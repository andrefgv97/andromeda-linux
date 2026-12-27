/* pintura.js — la laca: dos colores, uno encima del otro, y una espina que raya el de arriba para que se vea el de abajo.
   Está inspirada en el rayado, la técnica de los laqueros de Olinalá, Guerrero.

   Todo se dibuja en el momento, sobre la piel desenrollada de cada muñeca: de izquierda a derecha es la vuelta completa
   (el frente queda en medio) y de abajo hacia arriba, su perfil.

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */

export const TINTAS = {
  noche: [20, 14, 13], añil: [27, 28, 92], grana: [168, 28, 40], cempa: [232, 154, 30], turquesa: [30, 124, 118], crema: [243, 230, 206],
  madera: [206, 154, 99], oro: [240, 190, 88], rosa: [232, 104, 122], tinta: [24, 18, 48], hueso: [250, 243, 228], morado: [84, 66, 120], cuero: [92, 50, 28],
};
export const css = (c, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
export const mezcla = (a, b, t) => a.map((x, i) => x + (b[i] - x) * t);

const TAU = Math.PI * 2;
export const azar = s => () => { s |= 0; s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
export const lienzo = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };

// ── La espina: motivos que se quedan en laca (blanco) sobre un fondo rayado (negro) ────────────

let B = '#fff', N = '#000';
/** Los mismos motivos, pero rayados sobre la laca entera. */
export const rayados = f => { [B, N] = [N, B]; try { f(); } finally { [B, N] = [N, B]; } };

/** Una hoja con sus venas, desde su pie hacia donde apunta. */
export function hoja(c, x, y, ang, l, a = .42, venas = 4) {
  c.save(); c.translate(x, y); c.rotate(ang);
  c.fillStyle = c.strokeStyle = B; c.beginPath(); c.moveTo(0, 0); c.bezierCurveTo(l * .25, -l * a, l * .72, -l * a * .82, l, 0); c.bezierCurveTo(l * .72, l * a * .62, l * .25, l * a * .82, 0, 0); c.fill();
  c.strokeStyle = N; c.lineCap = 'round'; c.lineWidth = l * .045; c.beginPath(); c.moveTo(l * .06, 0); c.quadraticCurveTo(l * .5, -l * .04, l * .9, 0); c.stroke();
  c.lineWidth = l * .032;
  for (let i = 1; i <= venas; i++) { const p = i / (venas + 1) * .8 + .06, q = l * a * .58 * Math.sin(Math.PI * Math.min(1, p + .12)); c.beginPath(); c.moveTo(l * p, 0); c.lineTo(l * (p + .13), -q); c.moveTo(l * p, 0); c.lineTo(l * (p + .13), q * .8); c.stroke(); }
  c.restore();
}

/** Una flor de n pétalos, con su corazón punteado. */
export function flor(c, x, y, r, n = 8, giro = 0, doble = true) {
  c.save(); c.translate(x, y); c.rotate(giro);
  const petalo = (l, a) => { c.beginPath(); c.moveTo(0, 0); c.bezierCurveTo(-a, -l * .45, -a * .9, -l * .98, 0, -l); c.bezierCurveTo(a * .9, -l * .98, a, -l * .45, 0, 0); };
  for (let i = 0; i < n; i++) {
    c.save(); c.rotate(i * TAU / n); petalo(r, r * 2.5 / n); c.fillStyle = B; c.fill(); c.strokeStyle = N; c.lineWidth = r * .055; c.stroke();
    c.lineWidth = r * .032; c.lineCap = 'round'; c.beginPath(); for (const k of [-.32, 0, .32]) { c.moveTo(k * r * .5 / n * 4, -r * .62); c.lineTo(k * r * .75 / n * 4, -r * .86); } c.stroke(); c.restore();
  }
  if (doble) for (let i = 0; i < n; i++) { c.save(); c.rotate((i + .5) * TAU / n); petalo(r * .58, r * 1.5 / n); c.fillStyle = B; c.fill(); c.strokeStyle = N; c.lineWidth = r * .05; c.stroke(); c.restore(); }
  c.fillStyle = N; c.beginPath(); c.arc(0, 0, r * .25, 0, TAU); c.fill(); c.fillStyle = B; c.beginPath(); c.arc(0, 0, r * .19, 0, TAU); c.fill();
  c.fillStyle = N; for (let i = 0; i < 7; i++) { const a = i * TAU / 6, d = i === 6 ? 0 : r * .11; c.beginPath(); c.arc(Math.cos(a) * d, Math.sin(a) * d, r * .028, 0, TAU); c.fill(); }
  c.restore();
}

/** Una estrella de cuatro picos largos y cuatro cortos. */
export function estrella(c, x, y, r, giro = 0) {
  c.save(); c.translate(x, y); c.rotate(giro); c.beginPath();
  for (let i = 0; i < 16; i++) { const a = i * TAU / 16, d = i % 2 ? r * .2 : i % 4 ? r * .52 : r; c.lineTo(Math.sin(a) * d, -Math.cos(a) * d); }
  c.closePath(); c.fill(); c.restore();
}

/** Un colibrí que se acerca a la flor: el pico va hacia la derecha (con lado = −1, hacia la izquierda). */
export function colibri(c, x, y, s, lado = 1, ang = 0) {
  c.save(); c.translate(x, y); c.rotate(ang); c.scale(s * lado, s); c.lineJoin = c.lineCap = 'round';
  c.fillStyle = B; c.strokeStyle = N;
  // Ala de atrás, cola, cuerpo con su cabeza y ala de adelante
  c.lineWidth = .035;
  c.beginPath(); c.moveTo(.02, -.10); c.bezierCurveTo(.10, -.45, .02, -.82, -.10, -1.02); c.bezierCurveTo(-.22, -.80, -.28, -.42, -.18, -.06); c.closePath(); c.fill(); c.stroke();
  c.beginPath(); c.moveTo(-.42, .22); c.bezierCurveTo(-.62, .34, -.80, .50, -.98, .72); c.lineTo(-.78, .66); c.lineTo(-.80, .86); c.bezierCurveTo(-.62, .70, -.44, .52, -.30, .34); c.closePath(); c.fill(); c.stroke();
  c.beginPath(); c.moveTo(-.46, .26); c.bezierCurveTo(-.34, .02, -.10, -.18, .14, -.22); c.bezierCurveTo(.20, -.40, .44, -.42, .50, -.24); c.bezierCurveTo(.53, -.13, .46, -.05, .38, -.02); c.bezierCurveTo(.30, .20, .02, .38, -.26, .38); c.bezierCurveTo(-.36, .38, -.44, .34, -.46, .26); c.closePath(); c.fill(); c.stroke();
  c.beginPath(); c.moveTo(.47, -.27); c.lineTo(1.08, -.30); c.lineTo(.49, -.19); c.closePath(); c.fill();
  c.beginPath(); c.moveTo(.12, -.10); c.bezierCurveTo(-.06, -.42, -.42, -.72, -.80, -.80); c.bezierCurveTo(-.72, -.48, -.48, -.10, -.14, .12); c.bezierCurveTo(-.02, .14, .12, .04, .12, -.10); c.closePath(); c.fill(); c.stroke();
  c.lineWidth = .03; c.beginPath(); for (const [a, b, d, e] of [[-.02, .02, -.40, -.36], [-.10, .04, -.52, -.50], [.04, -.06, -.36, -.52], [-.06, -.10, -.56, -.64]]) { c.moveTo(a, b); c.lineTo(d, e); } c.stroke();
  for (let i = 0; i < 5; i++) { c.beginPath(); c.arc(.02 - i * .085, .16 + i * .022, .045, .2, 2.6); c.stroke(); }          // plumitas del pecho
  c.fillStyle = N; c.beginPath(); c.arc(.36, -.26, .038, 0, TAU); c.fill();
  c.restore();
}

/** Una guía que serpentea de izquierda a derecha, con hojas a los lados y flores en sus vueltas. */
export function guia(c, x0, x1, y, alto, vueltas, r, dado, { flores = 1, hojas = 1, zarcillos = true } = {}) {
  const yo = x => y + Math.sin((x - x0) / (x1 - x0) * TAU * vueltas) * alto, paso = (x1 - x0) / vueltas;
  c.strokeStyle = B; c.lineWidth = r * .13; c.lineCap = 'round'; c.beginPath(); for (let i = 0; i <= 200; i++) { const x = x0 + (x1 - x0) * i / 200; i ? c.lineTo(x, yo(x)) : c.moveTo(x, yo(x)); } c.stroke();
  const n = Math.round(vueltas * 9 * hojas);
  for (let i = 0; i < n; i++) {
    const x = x0 + (i + .5) * (x1 - x0) / n, d = Math.atan2(yo(x + .01 * paso) - yo(x), .01 * paso), l = r * (.75 + .3 * dado()), s = i % 2 ? 1 : -1;
    hoja(c, x, yo(x), d + s * (.85 + .25 * dado()), l, .4, 3);
  }
  if (zarcillos) for (let i = 0; i < vueltas * 2; i++) {
    const x = x0 + (i + .02) * paso / 2, s = i % 2 ? 1 : -1; c.strokeStyle = B; c.lineWidth = r * .08; c.beginPath();
    for (let k = 0; k <= 26; k++) { const t = k / 26, a = -s * (.4 + t * 5.6), d = r * .62 * (1 - t * .8); const px = x + r * .5 * t + Math.cos(a) * d - Math.cos(-s * .4) * r * .62, py = yo(x) + s * r * .95 * Math.min(1, t * 2.2) + Math.sin(a) * d; k ? c.lineTo(px, py) : c.moveTo(px, py); } c.stroke();
  }
  if (flores) for (let i = 0; i < vueltas * 2; i++) { const x = x0 + (i + .5) * paso / 2; flor(c, x, yo(x), r * (i % 2 ? .86 : 1.05) * flores, i % 2 ? 6 : 8, dado() * 3, i % 2 === 0); }
}

/** Un engrane con sus seis ventanas. */
export function engrane(c, x, y, r, n) { c.save(); c.translate(x, y); c.fillStyle = B; c.beginPath(); for (let i = 0; i < n * 4; i++) { const a = (i + .5) * TAU / (n * 4), d = i % 4 < 2 ? r : r * .80; c.lineTo(Math.cos(a) * d, Math.sin(a) * d); } c.closePath(); c.fill(); c.strokeStyle = N; c.lineWidth = r * .06; c.stroke(); c.beginPath(); c.arc(0, 0, r * .62, 0, TAU); c.stroke(); c.fillStyle = N; for (let i = 0; i < 6; i++) { const a = i * TAU / 6; c.beginPath(); c.arc(Math.cos(a) * r * .42, Math.sin(a) * r * .42, r * .10, 0, TAU); c.fill(); } c.beginPath(); c.arc(0, 0, r * .17, 0, TAU); c.fill(); c.restore(); }

/** El conejo de la luna, sentado de perfil y mirando a la derecha. */
export function conejo(c, x, y, s, lado = 1) {
  c.save(); c.translate(x, y); c.scale(s * lado, s); c.lineJoin = c.lineCap = 'round'; c.fillStyle = B; c.strokeStyle = N; c.lineWidth = .045;
  const pieza = f => { c.beginPath(); f(); c.closePath(); c.fill(); c.stroke(); };
  pieza(() => c.arc(-.66, .40, .15, 0, TAU));                  // colita
  pieza(() => { c.moveTo(.16, -.52); c.bezierCurveTo(-.02, -.80, -.16, -1.12, -.10, -1.30); c.bezierCurveTo(.06, -1.26, .24, -.92, .30, -.56); });
  pieza(() => { c.moveTo(-.58, .66); c.bezierCurveTo(-.84, .20, -.52, -.22, -.12, -.22); c.bezierCurveTo(.04, -.22, .10, -.34, .12, -.44); c.bezierCurveTo(.20, -.66, .56, -.66, .68, -.40); c.bezierCurveTo(.76, -.26, .66, -.12, .50, -.10); c.bezierCurveTo(.44, .06, .42, .20, .40, .34); c.lineTo(.46, .60); c.lineTo(.60, .66); c.lineTo(.60, .74); c.lineTo(-.50, .74); });
  pieza(() => { c.moveTo(.30, -.56); c.bezierCurveTo(.22, -.86, .22, -1.20, .34, -1.36); c.bezierCurveTo(.48, -1.24, .50, -.88, .44, -.58); });
  c.lineWidth = .04; c.beginPath(); c.moveTo(-.50, .72); c.bezierCurveTo(-.60, .20, -.10, .06, .02, .38); c.bezierCurveTo(.06, .52, -.02, .66, -.10, .72); c.moveTo(.18, .30); c.lineTo(.22, .72); c.moveTo(.35, -.70); c.lineTo(.37, -1.14); c.moveTo(.64, -.30); c.lineTo(.56, -.24); c.stroke();
  c.fillStyle = N; c.beginPath(); c.arc(.46, -.40, .05, 0, TAU); c.fill(); for (let i = 0; i < 9; i++) { c.beginPath(); c.arc(-.38 + (i % 3) * .13, -.02 + (i / 3 | 0) * .10 - (i % 3) * .02, .018, 0, TAU); c.fill(); }
  c.restore();
}

/** Reparte algo a distancias iguales a lo largo de unas curvas: f(x, y, dirección, número). */
export function alo(curvas, cada, f) {
  let falta = cada / 2, n = 0; for (const [a, b, d, e] of curvas) { let q = a; for (let i = 1; i <= 60; i++) { const t = i / 60, u = 1 - t, p = [0, 1].map(k => u * u * u * a[k] + 3 * u * u * t * b[k] + 3 * u * t * t * d[k] + t * t * t * e[k]), l = Math.hypot(p[0] - q[0], p[1] - q[1]); falta -= l; if (falta <= 0) { f(p[0], p[1], Math.atan2(p[1] - q[1], p[0] - q[0]), n++); falta += cada; } q = p; } }
}

/** Raspa una zona: quita la laca de arriba y deja las rayitas de la espina. «u» es lo que mide un pixel en las medidas del dibujo. */
export function raspa(c, camino, caja, dado, { u = 1, largo = 24, junto = 1, ang = 0 } = {}) {
  c.save(); c.beginPath(); camino(c); c.clip(); c.fillStyle = '#050505'; c.fillRect(...caja);
  c.lineCap = 'round'; const n = caja[2] * caja[3] / (u * u) / 46 * junto;
  for (let i = 0; i < n; i++) {
    const x = caja[0] + dado() * caja[2], y = caja[1] + dado() * caja[3], a = ang + (dado() - .5) * .35, l = largo * u * (.4 + dado() * .6);
    c.strokeStyle = `rgba(255,255,255,${.05 + .20 * dado() ** 2})`; c.lineWidth = (.7 + dado() * .9) * u; c.beginPath(); c.moveTo(x, y); c.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); c.stroke();
  }
  c.restore();
}

// ── La piel de una muñeca ──────────────────────────────────────────────────────────────────────

/** De la vuelta y la altura de una muñeca a los pixeles de su piel, sin que nada se aplaste. */
export class Piel {
  constructor(perfil, w, h) {                                  // perfil: puntos {r, y} a distancias iguales, de abajo hacia arriba
    this.p = perfil; this.w = w; this.h = h; this.L = 0; for (let i = 1; i < perfil.length; i++) this.L += Math.hypot(perfil[i].r - perfil[i - 1].r, perfil[i].y - perfil[i - 1].y);
    const papel = () => lienzo(w, h).getContext('2d', { willReadFrequently: true }); this.raya = papel(); this.raya.fillStyle = '#fff'; this.raya.fillRect(0, 0, w, h);
    this.pinta = papel(); this.oro = papel();
  }
  v(y) { const p = this.p; let i = 1; while (i < p.length - 1 && p[i].y < y) i++; const a = p[i - 1], b = p[i]; return (i - 1 + Math.min(1, Math.max(0, (y - a.y) / (b.y - a.y || 1)))) / (p.length - 1); }
  r(v) { const p = this.p, k = Math.min(p.length - 1.001, Math.max(0, v * (p.length - 1))), i = k | 0; return p[i].r + (p[i + 1].r - p[i].r) * (k - i); }
  px(ang) { return (ang / TAU + .5) * this.w; }
  py(y) { return (1 - this.v(y)) * this.h; }
  /** Dibuja con medidas de verdad alrededor de un punto: x hacia la derecha, y hacia abajo. Repite del otro lado de la costura. */
  en(c, ang, y, f, semilla = 1) {
    const v = this.v(y), sx = this.w / (TAU * Math.max(.08, this.r(v))), sy = this.h / this.L;
    for (const k of [0, -1, 1]) { const x = this.px(ang) + k * this.w; if (x < -this.w * .3 || x > this.w * 1.3) continue; c.save(); c.translate(x, (1 - v) * this.h); c.scale(sx, sy); f(c, azar(semilla), this.L / this.h); c.restore(); }
  }
  /** Una franja que da toda la vuelta, entre dos alturas. */
  franja(c, y0, y1, estilo) { c.fillStyle = estilo; c.fillRect(0, this.py(y1), this.w, this.py(y0) - this.py(y1)); }

  /** De las capas a los mapas del material: color, relieve y brillo. */
  hornea({ arriba, abajo, semilla = 1, hondo = .006, desgaste = 1 }) {
    const { w, h } = this, lee = c => c.getImageData(0, 0, w, h).data, color = lienzo(w, h), brillo = lienzo(w, h), normal = lienzo(w, h), cc = color.getContext('2d'), cb = brillo.getContext('2d'), cn = normal.getContext('2d'), dc = cc.createImageData(w, h), db = cb.createImageData(w, h), dn = cn.createImageData(w, h), H = new Float32Array(w * h), d = azar(semilla), R = new Float32Array(4096); for (let i = 0; i < 4096; i++) R[i] = d() - .5;
    const col = new Uint16Array(w), torno = new Float32Array(h); for (let x = 0; x < w; x++) col[x] = x * 256 / w | 0; for (let y = 0, a = 0; y < h; y++) { a = a * .72 + (d() - .5) * .6; torno[y] = a; }
    const o = { w, M: lee(this.raya), P: lee(this.pinta), O: lee(this.oro), C: new Uint32Array(dc.data.buffer), B: new Uint32Array(db.data.buffer), N: new Uint32Array(dn.data.buffer), H, R, col, manchas: nube(256, 128, semilla), arriba, abajo, hondo, desgaste };
    for (let y = 0; y < h; y++) filaDeColor(o, y * w, (y * 128 / h | 0) * 256, torno[y]);
    for (let y = 0; y < h; y++) filaDeRelieve(o, y * w, y ? -w : 0, y < h - 1 ? w : 0, .5 * w / (TAU * Math.max(.05, this.r(1 - (y + .5) / h))), .5 * h / this.L);
    cc.putImageData(dc, 0, 0); cb.putImageData(db, 0, 0); cn.putImageData(dn, 0, 0); this.raya = this.pinta = this.oro = null;
    return { color, brillo, normal };
  }
}

const en255 = v => v < 0 ? 0 : v > 255 ? 255 : v | 0;
/** Un renglón de color y brillo: la laca de arriba donde no se rayó, la de abajo donde sí, y encima la pintura y el oro. */
function filaDeColor({ w, M, P, O, C, B, H, R, col, manchas, arriba, abajo, hondo, desgaste }, i0, m0, torno) {
  const a0 = arriba[0], a1 = arriba[1], a2 = arriba[2], b0 = abajo[0], b1 = abajo[1], b2 = abajo[2], k = .0039215686;
  for (let x = 0; x < w; x++) {
    const i = i0 + x, j = i << 2, m = M[j] * k, p = P[j + 3] * k, o = O[j + 3] * k, g = R[(i * 7 + (i >> 9) * 31) & 4095], mancha = manchas[m0 + col[x]], luz = (1 + mancha * .16 + g * .05 + torno * .022) * m, baja = (m < .5 ? .80 + .26 * m + mancha * .30 + g * .12 : 1) * (1 - m);           // la de abajo se ve más áspera
    let r = b0 * baja + a0 * luz, v = b1 * baja + a1 * luz, b = b2 * baja + a2 * luz, metal = 0, aspero = .62 - .20 * m, capa = .10 + .90 * m * m;
    if (p > 0) { const q = 1 + mancha * .07 + g * .035 + torno * .02; r += (P[j] * q - r) * p; v += (P[j + 1] * q - v) * p; b += (P[j + 2] * q - b) * p; aspero += (.40 - aspero) * p; capa += (.85 - capa) * p; }
    if (o > 0) { const q = .86 + mancha * .5 + g * .22; r += (O[j] * q - r) * o; v += (O[j + 1] * q - v) * o; b += (O[j + 2] * q - b) * o; metal = o; aspero += (.34 + g * .16 - aspero) * o; capa += (.45 - capa) * o; }
    C[i] = 0xff000000 | en255(b) << 16 | en255(v) << 8 | en255(r); B[i] = 0xff000000 | en255(metal * 255) << 16 | en255((aspero + g * .06) * 255) << 8 | en255(capa * 255); H[i] = hondo * (m + (1 - m) * p + p * .35 + o * .45 + (g * .08 + torno * .022 + mancha * .06) * desgaste);
  }
}
/** Un renglón de relieve: hacia dónde mira la superficie, según lo que sube y baja junto a cada punto. */
function filaDeRelieve({ w, H, N }, i0, arr, aba, sx, sy) {
  for (let x = 0; x < w; x++) { const i = i0 + x, nx = (H[x ? i - 1 : i + w - 1] - H[x < w - 1 ? i + 1 : i - w + 1]) * sx, ny = (H[i + aba] - H[i + arr]) * sy, k = 127.5 / Math.sqrt(nx * nx + ny * ny + 1); N[i] = 0xff000000 | (127.5 + k) << 16 | (127.5 + ny * k) << 8 | (127.5 + nx * k); }
}

/** Manchas suaves que dan la vuelta sin costura, de −.5 a .5. */
export function nube(w, h, semilla) {
  const s = new Float32Array(w * h), d = azar(semilla * 97 + 5), e = t => t * t * (3 - 2 * t), x0 = new Uint16Array(w), x1 = new Uint16Array(w), tx = new Float32Array(w);
  for (const [a, peso] of [[8, .5], [16, .28], [32, .16], [64, .06]]) {
    const b = a / 2, g = Float32Array.from({ length: a * (b + 1) }, d); for (let x = 0; x < w; x++) { const f = x * a / w; x0[x] = f; x1[x] = (x0[x] + 1) % a; tx[x] = e(f - x0[x]); }
    for (let y = 0; y < h; y++) { const f = y * b / h, y0 = f | 0; filaDeNube(s, y * w, w, g, y0 * a, a, x0, x1, tx, e(f - y0), peso); }
  }
  return s;
}
function filaDeNube(s, i0, w, g, p, a, x0, x1, tx, ty, peso) { for (let x = 0; x < w; x++) { const u = x0[x], v = x1[x], t = tx[x], q = g[p + u] + (g[p + v] - g[p + u]) * t, r = g[p + a + u] + (g[p + a + v] - g[p + a + u]) * t; s[i0 + x] += peso * (q + (r - q) * ty - .5); } }
