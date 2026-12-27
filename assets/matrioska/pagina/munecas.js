/* munecas.js — las muñecas de Sudo: torneadas, laqueadas y pintadas con código.

   Sudo © Andromeda Phantom / Andromeda Linux, CC BY-NC 4.0. Aquí está tallado en madera, como matrioska.

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */

import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { TINTAS as T, css, mezcla, azar, lienzo, hoja, flor, estrella, colibri, conejo, engrane, guia, raspa, rayados, alo, nube, Piel } from './pintura.js';
import { icono } from './iconos.js';

const TAU = Math.PI * 2, V2 = THREE.Vector2, FINO = { alto: [2048, 1024, 128], medio: [1536, 768, 96], bajo: [1024, 512, 64] };
export const CHICA = .635;                                     // cuánto mide cada una contra la que la guarda

// ── Los perfiles: radio y altura, de abajo hacia arriba ────────────────────────────────────────
const PINGUINO = [[0, 0], [.46, 0], [.57, .010], [.64, .05], [.705, .19], [.765, .40], [.785, .60], [.775, .78], [.735, .97], [.665, 1.14], [.585, 1.275], [.548, 1.385], [.552, 1.50], [.572, 1.62], [.556, 1.76], [.495, 1.885], [.38, 1.985], [.21, 2.045], [0, 2.065]];
const HUEVO = [[0, 0], [.20, .004], [.36, .045], [.52, .17], [.635, .38], [.68, .62], [.655, .88], [.575, 1.13], [.44, 1.34], [.27, 1.47], [.12, 1.52], [0, 1.53]];
const FAJA = [.565, .745], CORTE = .80;                        // la faja que gira, y por dónde se abre

/** Puntos a distancias iguales sobre la curva que pasa por todos. */
function perfil(puntos, n) { const c = new THREE.CatmullRomCurve3(puntos.map(([r, y]) => new THREE.Vector3(r, y, 0)), false, 'centripetal'); c.arcLengthDivisions = 600; return c.getSpacedPoints(n).map(p => ({ r: Math.max(0, p.x), y: p.y })); }

/** Gira un perfil. «v» dice a qué altura de la piel va cada punto; el frente queda en medio de la piel. */
function torno(puntos, lados, v) {
  const g = new THREE.LatheGeometry(puntos.map(p => new V2(p.r, p.y)), lados, Math.PI, TAU);
  if (v) { const uv = g.attributes.uv, n = puntos.length; for (let i = 0; i <= lados; i++) for (let j = 0; j < n; j++) uv.setY(i * n + j, v(puntos[j].y, j)); }
  return g;
}
const tramo = (p, a, b) => { const en = y => { let i = 1; while (i < p.length - 1 && p[i].y < y) i++; const q = p[i - 1], z = p[i], t = (y - q.y) / (z.y - q.y || 1); return { r: q.r + (z.r - q.r) * t, y }; }; return [...(a == null ? [] : [en(a)]), ...p.filter(q => (a == null || q.y > a + 1e-4) && (b == null || q.y < b - 1e-4)), ...(b == null ? [] : [en(b)])]; };

const textura = (c, color, repite) => { const t = new THREE.CanvasTexture(c); if (color) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.wrapS = THREE.RepeatWrapping; if (repite) t.wrapT = THREE.RepeatWrapping; return t; };
export function laqueado({ color, brillo, normal }, mas = {}) {
  const b = textura(brillo);
  return new THREE.MeshPhysicalMaterial({ map: textura(color, true), roughnessMap: b, metalnessMap: b, clearcoatMap: b, normalMap: textura(normal), roughness: 1, metalness: 1, clearcoat: 1, clearcoatRoughness: .17, ...mas });
}

// ── Materiales que comparten todas ─────────────────────────────────────────────────────────────
export function materiales() {
  // Madera torneada: vetas a lo largo y las huellas de la gubia dando la vuelta
  const w = 512, c = lienzo(w, w), n = lienzo(w, w), x = c.getContext('2d'), y = n.getContext('2d'), dc = x.createImageData(w, w), dn = y.createImageData(w, w), m = nube(w, w, 7), d = azar(4), H = new Float32Array(w * w), giro = new Float32Array(w);
  for (let i = 0, a = 0; i < w; i++) { a = a * .6 + (d() - .5); giro[i] = a; }
  for (let i = 0; i < w; i++) for (let j = 0; j < w; j++) {
    const k = i * w + j, veta = Math.sin((j / w * TAU * 9) + m[k] * 16 + Math.sin(i / w * TAU) * .8), poro = Math.max(0, Math.sin(j * 1.7 + m[k] * 40) * d() - .72) * 1.6, q = 1 + veta * .055 + m[k] * .24 + giro[i] * .05 - poro * .5 + (d() - .5) * .05;
    dc.data[k * 4] = 214 * q; dc.data[k * 4 + 1] = 164 * q * (1 - veta * .012); dc.data[k * 4 + 2] = 110 * q * (1 - veta * .03); dc.data[k * 4 + 3] = 255; H[k] = giro[i] * .55 + veta * .12 - poro * 1.2 + (d() - .5) * .25;
  }
  for (let i = 0; i < w; i++) for (let j = 0; j < w; j++) { const k = i * w + j, a = (H[i * w + (j + w - 1) % w] - H[i * w + (j + 1) % w]) * .55, b = (H[((i + 1) % w) * w + j] - H[((i + w - 1) % w) * w + j]) * .55, z = 127.5 / Math.hypot(a, b, 1); dn.data[k * 4] = 127.5 + a * z; dn.data[k * 4 + 1] = 127.5 + b * z; dn.data[k * 4 + 2] = 127.5 + z; dn.data[k * 4 + 3] = 255; }
  x.putImageData(dc, 0, 0); y.putImageData(dn, 0, 0);
  const madera = new THREE.MeshStandardMaterial({ map: textura(c, true, true), normalMap: textura(n, false, true), roughness: .72, metalness: 0 });
  madera.map.repeat.set(3, 2); madera.normalMap.repeat.set(3, 2);
  // Laca de un color para las piezas talladas: manchitas del pincel y su relieve
  const lc = lienzo(256, 256), lx = lc.getContext('2d'), li = lx.createImageData(256, 256), lm = nube(256, 256, 21); for (let i = 0; i < 65536; i++) { const q = 232 + lm[i] * 60 + (d() - .5) * 16; li.data[i * 4] = li.data[i * 4 + 1] = li.data[i * 4 + 2] = q; li.data[i * 4 + 3] = 255; } lx.putImageData(li, 0, 0);
  const grano = textura(lc, true, true), hechas = {};
  const laca = (nombre, mas = {}) => hechas[nombre + JSON.stringify(mas)] ||= new THREE.MeshPhysicalMaterial({ color: new THREE.Color().setRGB(...T[nombre].map(v => v / 255), THREE.SRGBColorSpace), map: grano, normalMap: madera.normalMap, normalScale: new V2(.35, .35), roughness: .42, clearcoat: .8, clearcoatRoughness: .2, ...mas });
  return { madera, laca, oro: laca('oro', { metalness: 1, roughness: .30, clearcoat: .3 }), todas: () => [madera, ...Object.values(hechas)] };
}

const pon = (g, { x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, e = 1 } = {}) => { const m = new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz, 'YXZ')), Array.isArray(e) ? new THREE.Vector3(...e) : new THREE.Vector3(e, e, e)); return (g.index ? g.toNonIndexed() : g).applyMatrix4(m); };
const bola = (n = 20) => new THREE.SphereGeometry(1, n, Math.round(n * .7));

// ── Lo que tienen en común: cara, panza, collar y aletas ───────────────────────────────────────
const CARA = [[[0, -.105], [.03, -.25], [.15, -.295], [.245, -.245]], [[.245, -.245], [.375, -.18], [.405, .01], [.355, .125]], [[.355, .125], [.30, .235], [.15, .262], [0, .262]]];
const PANZA = [[[0, -.545], [.30, -.545], [.50, -.38], [.565, -.10]], [[.565, -.10], [.62, .18], [.50, .46], [.34, .575]], [[.34, .575], [.18, .625], [.08, .612], [0, .612]]];
/** Traza una figura que es igual de los dos lados. */
function ambos(c, curvas) { const n = curvas.length; c.moveTo(...curvas[0][0]); for (const [, a, b, d] of curvas) c.bezierCurveTo(...a, ...b, ...d); for (let i = n - 1; i >= 0; i--) { const [a, b, d] = curvas[i], m = ([x, y]) => [-x, y]; c.bezierCurveTo(...m(d), ...m(b), ...m(a)); } }
const pinceladas = (c, d, u, n, w, h, f, luz, sombra) => { for (let i = 0; i < n; i++) { const x = (d() - .5) * w, y = (d() - .5) * h, a = f(x, y) + (d() - .5) * .7, l = .012 + d() * .03, k = d(); c.strokeStyle = d() < .5 ? `rgba(255,255,255,${luz * k})` : `rgba(116,92,132,${sombra * k})`; c.lineWidth = u * (.8 + d() * 1.6); c.beginPath(); c.moveTo(x, y); c.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); c.stroke(); } };

function cara(P, parpado = .17) {
  P.en(P.raya, 0, 1.565, c => { for (const s of [-1, 1]) { c.save(); c.scale(s * 1.12, 1.13); c.fillStyle = '#000'; alo(CARA.slice(0, 2), .052, (x, y, a, i) => { if (i) { c.beginPath(); c.arc(x, y, i % 2 ? .0085 : .0135, 0, TAU); c.fill(); } }); c.restore(); } });
  P.en(P.pinta, 0, 1.565, (c, d, u) => {
    // La cara blanca, con su pico de viuda
    const g = c.createLinearGradient(0, -.3, 0, .26); g.addColorStop(0, css(T.hueso)); g.addColorStop(.7, css(T.crema)); g.addColorStop(1, css(mezcla(T.crema, T.morado, .16)));
    c.fillStyle = g; c.beginPath(); ambos(c, CARA); c.fill(); c.save(); c.clip(); pinceladas(c, d, u, 900, .84, .6, (x, y) => Math.atan2(y, x) + 1.57, .16, .10);
    for (const s of [-1, 1]) { const g = c.createRadialGradient(s * .262, .075, 0, s * .262, .075, .10); g.addColorStop(0, css(T.rosa, .72)); g.addColorStop(.55, css(T.rosa, .34)); g.addColorStop(1, css(T.rosa, 0)); c.fillStyle = g; c.fillRect(-.5, -.3, 1, .7); }
    c.restore();
    for (const s of [-1, 1]) ojo(c, s * .168, -.055, .098, s, d, parpado);
  }, 3);
}

function ojo(c, x, y, r, s, d, parpado) {
  c.save(); c.translate(x, y); c.scale(1, 1.16);
  c.fillStyle = css(T.tinta); c.beginPath(); c.ellipse(0, 0, r, r, 0, 0, TAU); c.fill();
  let g = c.createRadialGradient(0, r * .30, r * .05, 0, 0, r * .92); g.addColorStop(0, '#d9fbff'); g.addColorStop(.34, '#7fd8f2'); g.addColorStop(.62, '#3a86d8'); g.addColorStop(.86, '#233a9c'); g.addColorStop(1, '#141748'); c.fillStyle = g; c.beginPath(); c.ellipse(0, r * .04, r * .88, r * .88, 0, 0, TAU); c.fill();
  c.strokeStyle = 'rgba(230,250,255,.30)'; c.lineWidth = r * .022; for (let i = 0; i < 40; i++) { const a = i * TAU / 40 + d() * .1, p = r * (.46 + d() * .06), q = r * (.62 + d() * .16); c.beginPath(); c.moveTo(Math.cos(a) * p, Math.sin(a) * p); c.lineTo(Math.cos(a) * q, Math.sin(a) * q); c.stroke(); }
  g = c.createRadialGradient(0, 0, 0, 0, 0, r * .5); g.addColorStop(0, '#0b0a26'); g.addColorStop(.85, '#0f1036'); g.addColorStop(1, 'rgba(15,16,54,0)'); c.fillStyle = g; c.beginPath(); c.ellipse(0, r * .02, r * .5, r * .5, 0, 0, TAU); c.fill();
  c.fillStyle = 'rgba(190,220,255,.9)'; for (let i = 0; i < 12; i++) { const a = d() * TAU, p = r * .42 * Math.sqrt(d()); c.beginPath(); c.arc(Math.cos(a) * p, Math.sin(a) * p, r * (.012 + .016 * d()), 0, TAU); c.fill(); }          // la galaxia que trae adentro
  c.fillStyle = '#fff'; c.beginPath(); c.ellipse(-r * .30, -r * .36, r * .25, r * .21, -.5, 0, TAU); c.fill(); c.globalAlpha = .85; c.beginPath(); c.ellipse(r * .30, r * .40, r * .13, r * .10, -.5, 0, TAU); c.fill(); c.globalAlpha = 1;
  c.strokeStyle = css(T.tinta); c.lineCap = 'round'; c.lineWidth = r * parpado; c.beginPath(); c.ellipse(0, r * .02, r * .98, r * .98, 0, Math.PI * 1.10, Math.PI * 1.90); c.stroke();
  c.lineWidth = r * .10; c.beginPath(); c.moveTo(s * r * .90, -r * .42); c.lineTo(s * r * 1.16, -r * .60); c.moveTo(s * r * .97, -r * .22); c.lineTo(s * r * 1.22, -r * .32); c.stroke();
  c.restore();
}

function panza(P, adorno) {
  // Alrededor, una guía de hojitas rayadas que sigue la orilla
  P.en(P.raya, 0, .64, c => rayados(() => { for (const s of [-1, 1]) { c.save(); c.scale(s, 1); alo(PANZA.slice(0, 2), .070, (x, y, a, i) => { const n = Math.hypot(x, y * .9) || 1, q = [x / n * .075, y / n * .075]; if (i % 5 === 2) flor(c, x + q[0] * 1.15, y + q[1] * 1.15, .048, 6, i, false); else hoja(c, x + q[0] * .55, y + q[1] * .55, a + (i % 2 ? -.95 : -.25), .082, .36, 2); }); c.restore(); } }));
  P.en(P.pinta, 0, .64, (c, d, u) => {
    const g = c.createLinearGradient(0, -.52, 0, .60); g.addColorStop(0, css(T.hueso)); g.addColorStop(.6, css(T.crema)); g.addColorStop(1, css(mezcla(T.crema, T.morado, .34))); c.fillStyle = g;
    c.beginPath(); ambos(c, PANZA); c.fill(); c.save(); c.clip(); pinceladas(c, d, u, 2600, 1.3, 1.3, () => 1.57, .15, .09); adorno?.(c, d, u); c.restore();
  }, 5);
}

/** Una flor pintada a pincel: pétalos con su luz y su contorno. */
function florPintada(c, x, y, r, n, tinta, giro = 0) {
  c.save(); c.translate(x, y); c.rotate(giro);
  for (const [k, l, a] of [[0, r, 2.7], [.5, r * .62, 1.9]]) for (let i = 0; i < n; i++) {
    c.save(); c.rotate((i + k) * TAU / n); const w = r * a / n, g = c.createLinearGradient(0, 0, 0, -l); g.addColorStop(0, css(mezcla(tinta, T.noche, .35))); g.addColorStop(.6, css(tinta)); g.addColorStop(1, css(mezcla(tinta, T.hueso, .42)));
    c.fillStyle = g; c.beginPath(); c.moveTo(0, 0); c.bezierCurveTo(-w, -l * .45, -w * .9, -l, 0, -l); c.bezierCurveTo(w * .9, -l, w, -l * .45, 0, 0); c.fill(); c.strokeStyle = css(mezcla(tinta, T.noche, .6), .8); c.lineWidth = r * .028; c.stroke(); c.beginPath(); c.moveTo(0, -l * .25); c.lineTo(0, -l * .8); c.stroke(); c.restore();
  }
  c.fillStyle = css(T.cempa); c.beginPath(); c.arc(0, 0, r * .19, 0, TAU); c.fill(); c.fillStyle = css(T.noche); for (let i = 0; i < 8; i++) { const a = i * TAU / 8; c.beginPath(); c.arc(Math.cos(a) * r * .12, Math.sin(a) * r * .12, r * .022, 0, TAU); c.fill(); } c.restore();
}
function hojaPintada(c, x, y, ang, l, tinta) {
  c.save(); c.translate(x, y); c.rotate(ang); const g = c.createLinearGradient(0, -l * .3, 0, l * .3); g.addColorStop(0, css(mezcla(tinta, T.hueso, .35))); g.addColorStop(.5, css(tinta)); g.addColorStop(1, css(mezcla(tinta, T.noche, .4))); c.fillStyle = g;
  c.beginPath(); c.moveTo(0, 0); c.bezierCurveTo(l * .25, -l * .4, l * .75, -l * .32, l, 0); c.bezierCurveTo(l * .75, l * .28, l * .25, l * .34, 0, 0); c.fill(); c.strokeStyle = css(mezcla(tinta, T.noche, .6), .8); c.lineWidth = l * .03; c.stroke(); c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(l * .5, -l * .05, l * .92, 0); c.stroke(); c.restore();
}

function aletas(P, plumas) {
  for (const s of [-1, 1]) P.en(P.raya, s * 1.38, .74, (c, d, u) => {
    c.scale(s, 1); const ala = c => { c.moveTo(-.10, -.45); c.bezierCurveTo(.20, -.42, .34, -.06, .24, .30); c.bezierCurveTo(.20, .46, .08, .60, .02, .62); c.bezierCurveTo(-.08, .52, -.20, .30, -.24, .04); c.bezierCurveTo(-.28, -.18, -.24, -.40, -.10, -.45); };
    raspa(c, ala, [-.4, -.55, .8, 1.25], d, { u, ang: 1.5 });
    c.save(); c.beginPath(); ala(c); c.clip(); plumas(c, d); c.restore();
    c.strokeStyle = '#fff'; c.lineWidth = .022; c.beginPath(); ala(c); c.stroke(); c.strokeStyle = '#000'; c.lineWidth = .010; c.save(); c.scale(1.08, 1.05); c.beginPath(); ala(c); c.stroke(); c.restore();
  }, 11 + s);
}
const plumas = (c, d) => { for (let f = 5; f >= 0; f--) for (let i = -3; i <= 3; i++) hoja(c, i * .10 + (f % 2) * .05 + .01, -.44 + f * .165, 1.45 - i * .07 + (d() - .5) * .08, .22, .30, 3); };

/** Orilla de triángulos y puntos, para cerrar abajo. */
function greca(P, y0, y1) {
  const c = P.raya, a = P.py(y1), b = P.py(y0), n = 46, w = P.w / n; raspa(c, c => c.rect(0, a, P.w, b - a), [0, a, P.w, b - a], azar(8), { ang: 0 });
  c.fillStyle = '#fff'; for (let i = 0; i < n; i++) { c.beginPath(); c.moveTo(i * w, b); c.lineTo((i + .5) * w, a + (b - a) * .22); c.lineTo((i + 1) * w, b); c.fill(); c.beginPath(); c.ellipse(i * w, a + (b - a) * .30, w * .13, (b - a) * .11, 0, 0, TAU); c.fill(); }
  c.fillStyle = '#000'; for (let i = 0; i < n; i++) { c.beginPath(); c.ellipse((i + .5) * w, b - (b - a) * .24, w * .10, (b - a) * .10, 0, 0, TAU); c.fill(); }
}
const linea = (P, c, y, g, tinta) => { c.fillStyle = tinta; c.fillRect(0, P.py(y) - g / 2, P.w, g); };
function regados(P, c, n, semilla, y0, y1, r, tinta, evita) { const d = azar(semilla); c.fillStyle = tinta; for (let i = 0; i < n; i++) { const y = y0 + (y1 - y0) * d(), a = (d() - .5) * TAU, q = r * (.35 + d() ** 3 * 1.1); if (evita?.(a, y)) continue; P.en(c, a, y, c => { c.fillStyle = tinta; q > r * .8 ? estrella(c, 0, 0, q * 2.1, d() * .3) : (c.beginPath(), c.arc(0, 0, q * .55, 0, TAU), c.fill()); }); } }
const deFrente = (a, y) => (y > 1.24 && Math.abs(a) < .80) || (y < 1.24 && Math.abs(a) < .98) || (y < 1.24 && Math.abs(Math.abs(a) - 1.38) < .40);
const detras = (a, y) => deFrente(a, y) || (Math.abs(Math.abs(a) - Math.PI) < 1.35 && y < 1.36) || (Math.abs(Math.abs(a) - Math.PI) < .55 && y < 1.95);
/** La guía de flores que da la vuelta por atrás, abajo de la faja. */
function espaldaBaja(P, vueltas, r, semilla, mas) { P.en(P.raya, Math.PI, .345, (c, d, u) => { const m = c => c.rect(-1.02, -.175, 2.04, .35); raspa(c, m, [-1.02, -.175, 2.04, .35], d, { u }); c.save(); c.beginPath(); m(c); c.clip(); guia(c, -1.06, 1.06, 0, .06, vueltas, r, d, { hojas: 1.5, ...mas }); c.restore(); }, semilla); }

// ── Las tres pintadas ──────────────────────────────────────────────────────────────────────────
const PINTADAS = {
  cancion(P) {                                                 // añil sobre grana: la noche, con sus colibríes
    aletas(P, plumas); greca(P, .055, .135);
    espaldaBaja(P, 2, .125, 21);
    P.en(P.raya, Math.PI, 1.035, (c, d, u) => {                // dos colibríes y una flor
      const m = c => { c.moveTo(-.86, .20); c.bezierCurveTo(-.84, -.12, -.44, -.27, 0, -.27); c.bezierCurveTo(.44, -.27, .84, -.12, .86, .20); c.closePath(); }; raspa(c, m, [-.9, -.3, 1.8, .55], d, { u }); c.save(); c.beginPath(); m(c); c.clip();
      for (const s of [-1, 1]) {
        for (const [x, y, a, l] of [[.10, .16, .12, .23], [.30, .185, -.16, .22], [.52, .19, -.10, .20], [.14, -.15, -.62, .15], [.10, -.19, -1.0, .12], [.66, .08, -.75, .15], [.74, .14, -.3, .13], [.47, -.13, -.35, .13]]) hoja(c, s * x, y, s > 0 ? a : Math.PI - a, l, .38, 4);
        colibri(c, s * .375, -.02, .200, -s, s * -.04); flor(c, s * .66, .115, .072, 7, .4, false); flor(c, s * .24, -.205, .040, 6, 0, false);
        c.fillStyle = '#fff'; for (let i = 0; i < 7; i++) { c.beginPath(); c.arc(s * (.62 + .035 * i), -.055 + .022 * i + .012 * (i % 2), .009, 0, TAU); c.fill(); }
      }
      flor(c, 0, -.005, .175, 10, .2); c.restore();
    }, 22);
    P.en(P.raya, Math.PI, 1.655, (c, d, u) => { raspa(c, c => c.arc(0, 0, .205, 0, TAU), [-.21, -.21, .42, .42], d, { u }); conejo(c, .0, .035, .145); c.strokeStyle = '#000'; c.lineWidth = .010; c.beginPath(); c.arc(0, 0, .232, 0, TAU); c.stroke(); c.fillStyle = '#000'; for (let i = 0; i < 28; i++) { const a = i * TAU / 28; c.beginPath(); c.arc(Math.cos(a) * .258, Math.sin(a) * .258, i % 2 ? .007 : .012, 0, TAU); c.fill(); } }, 27);          // el conejo de la luna
    regados(P, P.raya, 210, 31, .16, 2.0, .020, '#000', detras);
    regados(P, P.oro, 120, 32, .16, 2.03, .021, css(T.oro), (a, y) => detras(a, y) || (y > .52 && y < .82));
    panza(P, c => {
      for (const [x, y, a, l] of [[-.10, .30, 2.75, .26], [.10, .30, .39, .26], [-.12, .22, -2.65, .20], [.12, .22, -.49, .20], [-.03, .38, 2.0, .16], [.03, .38, 1.14, .16]]) hojaPintada(c, x, y, a, l, T.turquesa);
      for (let i = -3; i <= 3; i++) { const x = i * .098, y = -.255 - .0115 * i * i; for (const k of [-1, 1]) if (i * k < 3) hojaPintada(c, x + k * .030, y - .010, k > 0 ? .30 + i * .09 : Math.PI - .30 + i * .09, .055, T.turquesa); florPintada(c, x, y, i % 2 ? .030 : .040, i % 2 ? 6 : 7, [T.grana, T.cempa, T.añil][(i + 3) % 3], i); }
      florPintada(c, 0, .28, .135, 9, T.grana); florPintada(c, -.27, .20, .066, 7, T.añil, .3); florPintada(c, .27, .20, .066, 7, T.añil, .1); florPintada(c, -.25, .40, .05, 6, T.cempa); florPintada(c, .25, .40, .05, 6, T.cempa);
    });
    cara(P); collar(P, T.noche, T.oro);
    P.en(P.oro, .13, 1.90, c => { c.fillStyle = css(T.hueso); estrella(c, 0, 0, .055); });
  },
  pistas(P) {                                                  // grana sobre cempasúchil: casaca de banda, con sus galones
    aletas(P, plumas); greca(P, .055, .135);
    espaldaBaja(P, 3, .100, 23);
    P.en(P.raya, Math.PI, 1.03, (c, d, u) => {                 // una roseta con sus palmas
      const m = c => { c.moveTo(-.86, .205); c.bezierCurveTo(-.84, -.12, -.44, -.265, 0, -.265); c.bezierCurveTo(.44, -.265, .84, -.12, .86, .205); c.closePath(); }; raspa(c, m, [-.9, -.3, 1.8, .55], d, { u }); c.save(); c.beginPath(); m(c); c.clip();
      for (const s of [-1, 1]) { for (const [x, y, a, l] of [[.19, .05, -.30, .27], [.20, .11, .04, .28], [.17, -.06, -.66, .22], [.16, .16, .26, .24], [.48, .12, -.12, .24], [.56, .05, -.55, .20], [.42, -.12, -.2, .17]]) hoja(c, s * x, y, s > 0 ? a : Math.PI - a, l, .36, 5); flor(c, s * .50, .02, .092, 8, .2); flor(c, s * .74, .15, .055, 6, .2, false); }
      flor(c, 0, -.02, .205, 12, .1); c.restore();
    }, 24);
    P.en(P.raya, Math.PI, 1.62, c => rayados(() => { flor(c, 0, 0, .15, 8, 0); for (let i = 0; i < 8; i++) { const a = (i + .5) * TAU / 8; hoja(c, Math.cos(a) * .135, Math.sin(a) * .135, a, .10, .36, 3); } }));
    regados(P, P.raya, 160, 41, .16, 2.0, .017, '#000', detras);
    panza(P, (c, d) => { for (const y of [-.36, -.25, .20, .31, .42]) { const l = .34 - Math.abs(y - .02) * .28; c.lineCap = 'round'; for (const [g, t] of [[.048, css(mezcla(T.grana, T.noche, .45))], [.036, css(T.grana)], [.010, css(mezcla(T.cempa, T.hueso, .3))]]) { c.strokeStyle = t; c.lineWidth = g; for (const s of [-1, 1]) { c.beginPath(); c.moveTo(0, y); c.quadraticCurveTo(s * l * .6, y - .022, s * l, y); c.stroke(); c.beginPath(); c.arc(s * l, y - .030, .030, 0, TAU); c.stroke(); } } } });
    P.en(P.oro, 0, .64, c => { for (const y of [-.36, -.25, .20, .31, .42]) { const g = c.createRadialGradient(-.012, y - .012, 0, 0, y, .034); g.addColorStop(0, css(mezcla(T.oro, T.hueso, .5))); g.addColorStop(.7, css(T.oro)); g.addColorStop(1, css(mezcla(T.oro, T.noche, .5))); c.fillStyle = g; c.beginPath(); c.arc(0, y, .034, 0, TAU); c.fill(); } });
    cara(P); collar(P, T.añil, T.oro);
  },
  taller(P) {                                                  // cempasúchil sobre la madera: mandil y herramientas
    aletas(P, plumas); greca(P, .055, .135);
    espaldaBaja(P, 2, .120, 25, { flores: .9 });
    P.en(P.raya, Math.PI, 1.03, (c, d, u) => {                 // engranes que florean
      const m = c => { c.moveTo(-.86, .205); c.bezierCurveTo(-.84, -.12, -.44, -.265, 0, -.265); c.bezierCurveTo(.44, -.265, .84, -.12, .86, .205); c.closePath(); }; raspa(c, m, [-.9, -.3, 1.8, .55], d, { u }); c.save(); c.beginPath(); m(c); c.clip();
      for (const s of [-1, 1]) { for (const [x, y, a, l] of [[.18, .10, .10, .24], [.18, -.08, -.55, .20], [.52, .14, -.1, .24], [.55, -.03, -.5, .20], [.70, .14, -.2, .18]]) hoja(c, s * x, y, s > 0 ? a : Math.PI - a, l, .36, 5); engrane(c, s * .42, .015, .125, 10); engrane(c, s * .295, .140, .070, 7); }
      engrane(c, 0, -.02, .205, 14); flor(c, 0, -.02, .115, 8, .1); c.restore();
    }, 26);
    P.en(P.raya, Math.PI, 1.62, c => rayados(() => { engrane(c, 0, 0, .165, 12); for (let i = 0; i < 12; i++) { const a = i * TAU / 12; c.fillStyle = '#000'; c.beginPath(); c.arc(Math.cos(a) * .205, Math.sin(a) * .205, .010, 0, TAU); c.fill(); } }));
    regados(P, P.raya, 130, 51, .16, 2.0, .016, '#000', detras);
    panza(P);
    P.en(P.pinta, 0, .64, (c, d, u) => {                       // el mandil de mezclilla, con su bolsa y su #
      const m = c => { c.moveTo(-.25, -.40); c.lineTo(.25, -.40); c.bezierCurveTo(.27, -.22, .36, -.14, .48, -.10); c.bezierCurveTo(.50, .16, .44, .36, .34, .50); c.lineTo(-.34, .50); c.bezierCurveTo(-.44, .36, -.50, .16, -.48, -.10); c.bezierCurveTo(-.36, -.14, -.27, -.22, -.25, -.40); c.closePath(); };
      c.fillStyle = css(mezcla(T.añil, T.turquesa, .28)); c.beginPath(); m(c); c.fill(); c.save(); c.clip(); for (let i = 0; i < 1700; i++) { const x = (d() - .5) * 1.1, y = (d() - .5) * 1.1, l = .012 + d() * .03; c.strokeStyle = d() < .5 ? `rgba(200,220,255,${.13 * d()})` : `rgba(6,8,40,${.22 * d()})`; c.lineWidth = u * 1.4; c.beginPath(); c.moveTo(x, y); c.lineTo(x + l, y + l); c.stroke(); } c.restore();
      c.setLineDash([.022, .014]); c.strokeStyle = css(T.cempa, .95); c.lineWidth = .0075; c.save(); c.scale(.95, .955); c.beginPath(); m(c); c.stroke(); c.restore();
      c.beginPath(); c.moveTo(-.20, .19); c.lineTo(-.20, .36); c.quadraticCurveTo(-.20, .43, -.12, .43); c.lineTo(.12, .43); c.quadraticCurveTo(.20, .43, .20, .36); c.lineTo(.20, .19); c.closePath(); c.fillStyle = css(mezcla(T.añil, T.turquesa, .16)); c.fill(); c.stroke(); c.setLineDash([]);
      c.strokeStyle = css(T.hueso); c.lineWidth = .026; c.lineCap = 'round'; c.beginPath(); for (const k of [-.045, .045]) { c.moveTo(k + .022, .235); c.lineTo(k - .022, .395); c.moveTo(-.10, .315 + k * .8); c.lineTo(.10, .315 + k * .8); } c.stroke();
    }, 6);
    cara(P); collar(P, T.grana, T.oro);
  },
};

function collar(P, tinta, metal) {
  const y0 = 1.265, y1 = 1.335, a = P.py(y1), b = P.py(y0), c = P.pinta; c.fillStyle = css(tinta); c.fillRect(0, a, P.w, b - a);
  const o = P.oro; o.fillStyle = css(metal); o.fillRect(0, a - 3, P.w, 3.5); o.fillRect(0, b - .5, P.w, 3.5);
  for (let i = 0; i < 26; i++) { const x = (i + .5) * P.w / 26; o.fillRect(x - P.w * .0055, a + (b - a) * .24, P.w * .011, (b - a) * .52); }
}

// ── La semilla: madera sin pintar, con Sudo apenas dibujado a lápiz ────────────────────────────
function boceto(w, h, madera) {
  const c = lienzo(w, h), x = c.getContext('2d'), d = azar(77); x.save(); x.scale(w / 2048, h / 1024); const p = x.createPattern(madera.map.image, 'repeat'); x.fillStyle = p; x.save(); x.scale(1.3, 2.2); x.fillRect(0, 0, 1600, 480); x.restore();
  x.fillStyle = 'rgba(255,240,214,.18)'; x.fillRect(0, 0, 2048, 1024);
  const lapiz = (f, g = 2.6, a = .62, veces = 3) => { for (let k = 0; k < veces; k++) { x.save(); x.translate((d() - .5) * 8, (d() - .5) * 8); x.rotate((d() - .5) * .016); x.scale(1 + (d() - .5) * .022, 1 + (d() - .5) * .022); x.strokeStyle = `rgba(52,44,52,${a * (.55 + .45 * d())})`; x.lineWidth = g * (.6 + .7 * d()); x.lineCap = 'round'; x.beginPath(); f(); x.stroke(); x.restore(); } };
  x.translate(1024, 520); x.scale(1.02, 1.0);
  lapiz(() => { x.moveTo(-330, -20); x.lineTo(330, -20); x.moveTo(0, -330); x.lineTo(0, 330); }, 1.8, .42, 3); lapiz(() => x.ellipse(0, -20, 262, 262, 0, 0, TAU), 1.8, .36, 4);          // las guías que nadie borra
  lapiz(() => { x.moveTo(0, -120); x.bezierCurveTo(26, -226, 130, -262, 206, -206); x.bezierCurveTo(300, -130, 300, 40, 226, 128); x.bezierCurveTo(150, 206, 60, 214, 0, 214); x.bezierCurveTo(-60, 214, -150, 206, -226, 128); x.bezierCurveTo(-300, 40, -300, -130, -206, -206); x.bezierCurveTo(-130, -262, -26, -226, 0, -120); }, 3.0, .60, 5);
  for (const s of [-1, 1]) { lapiz(() => x.ellipse(s * 122, -40, 66, 78, 0, 0, TAU), 3.0, .66, 5); lapiz(() => x.ellipse(s * 122, -36, 36, 42, 0, 0, TAU), 2.4, .6, 2); for (let i = 0; i < 26; i++) lapiz(() => { const q = (i - 13) * 2.7; x.moveTo(s * 122 + q - 9, -36 + Math.sqrt(Math.max(0, 1 - (q / 36) ** 2)) * -40); x.lineTo(s * 122 + q + 7, -36 + Math.sqrt(Math.max(0, 1 - (q / 36) ** 2)) * 38); }, 2.2, .5, 1); x.fillStyle = 'rgba(248,226,190,.95)'; x.beginPath(); x.ellipse(s * 122 - 16, -60, 13, 11, 0, 0, TAU); x.fill(); for (let i = 0; i < 9; i++) lapiz(() => { x.moveTo(s * 206 - 26 + i * 6, 66); x.lineTo(s * 206 - 34 + i * 6, 92); }, 1.7, .4, 1); }
  lapiz(() => { x.moveTo(-46, 22); x.bezierCurveTo(-20, -8, 20, -8, 46, 22); x.bezierCurveTo(26, 52, 8, 66, 0, 72); x.bezierCurveTo(-8, 66, -26, 52, -46, 22); x.moveTo(-40, 24); x.quadraticCurveTo(0, 48, 40, 24); }, 3, .7, 3);
  for (let i = 0; i < 90; i++) { const a = -2.7 + i * .025, r = 300 + d() * 14; lapiz(() => { x.moveTo(Math.cos(a) * r, Math.sin(a) * r - 10); x.lineTo(Math.cos(a + .05) * (r + 26 + d() * 22), Math.sin(a + .05) * (r + 26 + d() * 22) - 10); }, 1.8, .38, 1); }         // el plumaje, a rayitas
  x.restore(); return c;
}

// ── Piezas talladas que van pegadas ────────────────────────────────────────────────────────────
function pico(m) {
  const g = new THREE.Group(), q = [[0, 0], [.105, 0], [.110, .02], [.096, .07], [.062, .125], [.026, .160], [0, .170]], pieza = (n, l, e, y, rx) => { const g = torno(perfil(q, n), l).rotateX(Math.PI / 2 + rx).scale(...e).translate(0, y, 0); return g; };
  const arriba = pieza(18, 28, [1.04, .84, 1], 0, 0), p = arriba.attributes.position; for (let i = 0; i < p.count; i++) { const z = p.getZ(i); p.setY(i, p.getY(i) * (p.getY(i) < 0 ? .26 : 1) - Math.max(0, z - .05) ** 2 * 3.0); } arriba.computeVertexNormals();
  g.add(new THREE.Mesh(mergeGeometries([arriba, pieza(14, 24, [.70, .30, .74], -.022, .10)]), m.laca('morado')), new THREE.Mesh(pieza(12, 24, [.80, .26, .79], -.012, .04), m.laca('grana'))); g.position.set(0, 1.520, .535); g.rotation.x = .06; return g;
}
function patas(m) {
  const t = []; for (const s of [-1, 1]) { t.push(pon(bola(18), { x: s * .235, y: .035, z: .545, e: [.105, .045, .11] })); for (const a of [-.46, 0, .46]) t.push(pon(bola(16), { x: s * .235 + Math.sin(a + s * .16) * .125, y: .030, z: .545 + Math.cos(a + s * .16) * .135, ry: a + s * .16, e: [.042, .032, .095] })); }
  return new THREE.Mesh(mergeGeometries(t), m.laca('rosa', { roughness: .5 }));
}
function mechon(m, tinta) { const t = [[-.10, -.30, .105], [.10, .34, .11], [0, .02, .15], [-.045, -.12, .12], [.05, .16, .12]].map(([x, a, l], i) => pon(bola(14), { x: x * .8, y: 2.055 + l * .52, z: .03 - i * .012, rz: -a * 1.5, rx: .22, e: [.040, l * .78, .036] })); return new THREE.Mesh(mergeGeometries(t), m.laca(tinta)); }
function medalla(m) {
  const g = new THREE.Group(), e = new THREE.Shape(); for (let i = 0; i < 8; i++) { const a = i * TAU / 8, d = i % 2 ? .017 : .062; e.lineTo(Math.sin(a) * d, Math.cos(a) * d); } e.closePath();
  g.add(new THREE.Mesh(pon(new THREE.CylinderGeometry(.088, .096, .036, 40), { rx: Math.PI / 2 }), m.oro), new THREE.Mesh(pon(new THREE.CylinderGeometry(.070, .070, .010, 36), { rx: Math.PI / 2, z: .017 }), m.laca('añil', { clearcoat: 1 })), new THREE.Mesh(new THREE.ExtrudeGeometry(e, { depth: .008, bevelSize: .004, bevelThickness: .006, bevelSegments: 2 }).translate(0, 0, .022), m.laca('hueso', { metalness: .8, roughness: .25 })));
  g.position.set(0, 1.275, .585); g.rotation.x = -.42; return g;
}
function audifonos(m) {
  const g = new THREE.Group(), arco = new THREE.TorusGeometry(1, .055, 14, 64, Math.PI), a = pon(arco, { y: 1.60, e: [.622, .515, 1.5] }), franja = pon(new THREE.TorusGeometry(1, .030, 12, 64, Math.PI * .86), { y: 1.60, rz: Math.PI * .07, e: [.655, .548, 2.0] });
  g.add(new THREE.Mesh(a, m.laca('hueso', { roughness: .3 })), new THREE.Mesh(franja, m.laca('turquesa')));
  const cuero = [], tapa = [], aro = []; for (const s of [-1, 1]) { cuero.push(pon(new THREE.TorusGeometry(.105, .044, 14, 36), { x: s * .575, y: 1.575, ry: Math.PI / 2, e: [1, 1.12, 1] })); tapa.push(pon(new THREE.CylinderGeometry(.128, .142, .075, 40), { x: s * .625, y: 1.575, rz: -s * Math.PI / 2, e: [1, 1, 1.12] })); aro.push(pon(new THREE.TorusGeometry(.090, .012, 10, 36), { x: s * .664, y: 1.575, ry: Math.PI / 2, e: [1, 1.12, 1] }), pon(bola(14), { x: s * .662, y: 1.575, e: [.020, .034, .034] })); }
  g.add(new THREE.Mesh(mergeGeometries(cuero), m.laca('noche', { roughness: .6 })), new THREE.Mesh(mergeGeometries(tapa), m.laca('turquesa')), new THREE.Mesh(mergeGeometries(aro), m.oro)); return g;
}
function chaco(m) {                                            // el gorro de la banda, con su penacho
  const g = new THREE.Group(), v = a => new V2(...a), cuerpo = new THREE.LatheGeometry([[.385, 1.90], [.372, 1.99], [.378, 2.10], [.402, 2.215], [.402, 2.215], [.412, 2.232], [.402, 2.250], [.36, 2.258], [0, 2.262]].map(v), 56);
  const visera = new THREE.CylinderGeometry(.50, .52, .022, 40, 1, false, -.85, 1.70), oros = [pon(new THREE.TorusGeometry(.380, .016, 10, 56), { y: 1.985, rx: Math.PI / 2 }), pon(new THREE.TorusGeometry(.404, .014, 10, 56), { y: 2.205, rx: Math.PI / 2 }), pon(new THREE.TorusGeometry(.072, .012, 10, 32), { y: 2.095, z: .392 })];
  const cordon = new THREE.CatmullRomCurve3([[-.37, 2.18, .10], [-.27, 2.06, .29], [0, 2.005, .395], [.27, 2.06, .29], [.37, 2.18, .10]].map(p => new THREE.Vector3(...p))); oros.push(pon(new THREE.TubeGeometry(cordon, 40, .013, 8)));
  const pluma = [], d = azar(12); for (let i = 0; i < 64; i++) {      // el penacho: muchas barbas que caen hacia afuera
    const a = d() * TAU, t = Math.sqrt(d()), l = .20 + .16 * (1 - t) + .04 * d(), x = Math.cos(a) * t, z = Math.sin(a) * t, c = new THREE.CatmullRomCurve3([[0, 0, 0], [x * .05, l * .55, z * .05], [x * .12, l * .92, z * .12], [x * .175, l * (1 - t * .16), z * .175]].map(p => new THREE.Vector3(...p))), h = new THREE.TubeGeometry(c, 7, .013, 5), q = h.attributes.position;
    for (let k = 0; k < q.count; k++) { const f = (k / 6 | 0) / 7, e = Math.sin(Math.PI * Math.min(1, .16 + f * .84)) * 1.25, o = c.getPoint(f); q.setXYZ(k, o.x + (q.getX(k) - o.x) * e, o.y + (q.getY(k) - o.y) * e, o.z + (q.getZ(k) - o.z) * e); } pluma.push(pon(h, { y: 2.215, z: .345 }));
  } oros.push(pon(new THREE.CylinderGeometry(.030, .040, .06, 16), { y: 2.225, z: .345 }));
  const e = new THREE.Shape(); for (let i = 0; i < 10; i++) { const a = i * TAU / 10, d = i % 2 ? .024 : .056; e.lineTo(Math.sin(a) * d, Math.cos(a) * d); } e.closePath(); g.add(new THREE.Mesh(pon(new THREE.CylinderGeometry(.072, .074, .03, 32), { y: 2.095, z: .384, rx: Math.PI / 2 }), m.laca('grana')), new THREE.Mesh(new THREE.ExtrudeGeometry(e, { depth: .008, bevelSize: .003, bevelThickness: .004, bevelSegments: 2 }).translate(0, 2.095, .398), m.laca('hueso', { metalness: .6, roughness: .3 })));
  g.add(new THREE.Mesh(cuerpo, m.laca('añil')), new THREE.Mesh(pon(visera, { y: 1.915, z: .02, rx: .20 }), m.laca('noche', { clearcoat: 1, roughness: .3 })), new THREE.Mesh(mergeGeometries(oros), m.oro), new THREE.Mesh(mergeGeometries(pluma), m.laca('hueso', { roughness: .6, clearcoat: .2 }))); return g;
}
function lapiz(m) {                                          // va de pie detrás de la oreja, detenido por la correa
  const g = new THREE.Group(), l = .34; g.add(new THREE.Mesh(pon(new THREE.CylinderGeometry(.034, .034, l, 6)), m.laca('grana')), new THREE.Mesh(pon(new THREE.ConeGeometry(.034, .085, 24), { y: l / 2 + .0425 }), m.madera), new THREE.Mesh(pon(new THREE.ConeGeometry(.0135, .034, 16), { y: l / 2 + .070 }), m.laca('noche')), new THREE.Mesh(pon(new THREE.CylinderGeometry(.036, .036, .05, 24), { y: -l / 2 - .02 }), m.oro), new THREE.Mesh(pon(new THREE.CylinderGeometry(.033, .031, .05, 24), { y: -l / 2 - .065 }), m.laca('rosa', { clearcoat: 0, roughness: .8 })));
  g.position.set(.548, 1.790, .165); g.rotation.set(.05, 0, -.03); return g;
}
function gafas(m) {                                            // las del taller, subidas en la frente
  const g = new THREE.Group(), y = 1.845, R = .528, correa = new THREE.TorusGeometry(R - .004, .026, 10, 72), aros = [], vidrios = [], a = .295;
  for (const s of [-1, 1]) { const o = { x: Math.sin(s * a) * R, y, z: Math.cos(s * a) * R, ry: s * a, rx: -.52 }, q = (geo, dz, rx = 0) => pon(pon(geo, { z: dz, rx }), o); aros.push(q(new THREE.CylinderGeometry(.132, .142, .075, 40, 1, true), .010, Math.PI / 2), q(new THREE.TorusGeometry(.128, .020, 12, 40), .050), q(new THREE.TorusGeometry(.142, .013, 10, 40), -.022)); for (let i = 0; i < 8; i++) aros.push(q(new THREE.SphereGeometry(.0095, 8, 6).translate(Math.cos(i * TAU / 8 + .4) * .128, Math.sin(i * TAU / 8 + .4) * .128, 0), .068)); vidrios.push(q(new THREE.SphereGeometry(.125, 28, 12, 0, TAU, 0, Math.PI / 2).scale(1, .22, 1), .040, Math.PI / 2)); }
  aros.push(pon(new THREE.CylinderGeometry(.016, .016, .085, 12), { y: y + .022, z: R + .020, rz: Math.PI / 2 }));
  g.add(new THREE.Mesh(pon(correa, { y, rx: Math.PI / 2, e: [1, 1, 1.7] }), m.laca('cuero', { clearcoat: .15, roughness: .75 })), new THREE.Mesh(mergeGeometries(aros), m.oro), new THREE.Mesh(mergeGeometries(vidrios), m.laca('turquesa', { clearcoat: 1, roughness: .12, clearcoatRoughness: .03, emissive: 0x0a2c2a }))); return g;
}
function brote(m) {
  const g = new THREE.Group(), verde = new THREE.MeshPhysicalMaterial({ color: 0x9ccf4f, emissive: 0x122406, normalMap: m.madera.normalMap, normalScale: new V2(.4, .4), roughness: .55, clearcoat: .35, side: THREE.DoubleSide });
  const tallo = new THREE.TubeGeometry(new THREE.CatmullRomCurve3([[0, 1.49, 0], [.012, 1.58, .01], [-.006, 1.67, .02], [0, 1.74, .02]].map(p => new THREE.Vector3(...p))), 20, .019, 10), hojas = [];
  for (const [s, l, a] of [[1, .27, .50], [-1, .22, .72]]) { const h = new THREE.SphereGeometry(1, 24, 16), p = h.attributes.position; for (let i = 0; i < p.count; i++) { const u = (p.getX(i) + 1) / 2, w = Math.sin(Math.PI * Math.min(1, u ** .8)) * .5; p.setXYZ(i, u * l * s, p.getY(i) * .010 + Math.sin(u * 2.3) * l * a - Math.abs(p.getZ(i)) * -.035, p.getZ(i) * w * l * .86); } h.computeVertexNormals(); hojas.push(pon(h, { y: 1.725, z: .02, ry: s * .25 })); }
  g.add(new THREE.Mesh(mergeGeometries([pon(tallo), ...hojas]), verde)); g.userData.brota = true; return g;
}

// ── La faja: el cilindro con la canción rayada ─────────────────────────────────────────────────
export function pintaFaja(P, onda, abajo, w = 2048, h = 128) {
  const F = new Piel(P, w, h), c = F.raya, d = azar(5), n = onda ? onda.length : 0; raspa(c, c => { c.rect(0, h * .055, w, h * .05); c.rect(0, h * .895, w, h * .05); }, [0, 0, w, h], d);
  if (!n) for (let i = 0; i < 40; i++) {                       // sin canción rayada, una greca
    const x = i * w / 40, q = w / 40; c.fillStyle = '#000'; for (const k of [1, -1]) { c.beginPath(); c.moveTo(x, h / 2 + k * h * .32); c.lineTo(x + q / 2, h / 2 + k * h * .05); c.lineTo(x + q, h / 2 + k * h * .32); c.lineTo(x + q * .86, h / 2 + k * h * .32); c.lineTo(x + q / 2, h / 2 + k * h * .13); c.lineTo(x + q * .14, h / 2 + k * h * .32); c.fill(); } c.beginPath(); c.arc(x, h / 2, h * .07, 0, TAU); c.fill(); c.beginPath(); c.arc(x + w, h / 2, h * .07, 0, TAU); c.fill();
  }
  for (let i = 0; i < n; i++) {                                // cada barra son dos o tres rayones, como los haría una mano
    const x = (i + .5) * w / n, a = Math.max(.018, onda[i] / 255) * h * .37; c.strokeStyle = '#000'; c.lineCap = 'round';
    for (const k of [-.24, .02, .26]) { c.lineWidth = w / n * (.20 + d() * .12); c.globalAlpha = .82 + d() * .18; const q = a * (.86 + d() * .16), z = a * (.86 + d() * .16); c.beginPath(); c.moveTo(x + k * w / n, h / 2 - q); c.lineTo(x + k * w / n + (d() - .5) * 1.2, h / 2 + z); c.stroke(); } c.globalAlpha = 1;
  }
  return F.hornea({ arriba: T.noche, abajo, semilla: 9, hondo: .005 });
}

/** La laca de la faja se vuelve oro donde ya sonó. */
function dorada(material) {
  const va = { value: 0 }; material.userData.va = va;
  material.onBeforeCompile = s => { s.uniforms.va = va; s.fragmentShader = s.fragmentShader.replace('void main() {', 'uniform float va;\nvoid main() {').replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
    float rayado = 1.0 - smoothstep(0.12, 0.75, texture2D(clearcoatMap, vClearcoatMapUv).r); float sono = rayado * (1.0 - smoothstep(va - 0.0008, va + 0.0008, vMapUv.x));
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1.0, 0.66, 0.20), sono); metalnessFactor = mix(metalnessFactor, 1.0, sono); roughnessFactor = mix(roughnessFactor, 0.34, sono); totalEmissiveRadiance += vec3(0.30, 0.15, 0.02) * sono;`); };
  return material;
}

// ── Armar una muñeca ───────────────────────────────────────────────────────────────────────────
const COLORES = { cancion: ['añil', 'grana'], pistas: ['grana', 'cempa'], taller: ['cempa', 'madera'], semilla: ['madera', 'madera'] };

/** cual: cancion, pistas, taller o semilla. Devuelve un grupo con sus partes: abajo, faja y arriba. */
export function talla(cual, m, { fino = 'alto', onda = null } = {}) {
  const [w, h, lados] = FINO[fino], g = new THREE.Group(), abajo = new THREE.Group(), arriba = new THREE.Group(); g.name = cual; g.add(abajo, arriba);
  if (cual === 'semilla') {
    const p = perfil(HUEVO, 90), mat = new THREE.MeshStandardMaterial({ map: textura(boceto(w, h, m.madera), true), normalMap: m.madera.normalMap, normalScale: new V2(.7, .7), roughness: .74 });
    const cuerpo = new THREE.Mesh(torno(p, lados), mat); cuerpo.name = 'cuerpo'; const b = brote(m); arriba.add(cuerpo, b); g.userData = { cual, alto: 1.53, ancho: .68, partes: { abajo, arriba, brote: b }, mat }; sombras(g); return g;
  }
  const [de, a] = COLORES[cual], p = perfil(PINGUINO, 110), P = new Piel(p, w, h); PINTADAS[cual](P);
  for (const y of [FAJA[0] - .012, FAJA[1] + .012]) linea(P, P.oro, y, h * .007, css(T.oro)); linea(P, P.raya, CORTE + .004, h * .004, '#000');
  const mat = laqueado(P.hornea({ arriba: T[de], abajo: T[a], semilla: cual.length * 7 })), v = y => P.v(y), con = (pts, l = lados) => torno(pts, l, v);
  const rO = tramo(p, CORTE, CORTE + .2)[0].r, base = tramo(p, null, FAJA[0]), medio = tramo(p, FAJA[1], CORTE), tapa = tramo(p, CORTE, null);
  // Por dentro es de madera: la pared, el labio donde embona y el fondo
  const pared = (y0, y1, g) => tramo(p, y0, y1).map(q => ({ r: Math.max(0, q.r - g), y: q.y })), copa = [{ r: rO, y: CORTE }, { r: rO - .030, y: CORTE }, { r: rO - .030, y: CORTE }, { r: rO - .034, y: CORTE + .070 }, { r: rO - .034, y: CORTE + .070 }, { r: rO - .058, y: CORTE + .072 }, { r: rO - .058, y: CORTE + .072 }, ...pared(.16, CORTE, .062).reverse(), { r: .50, y: .10 }, { r: .30, y: .085 }, { r: 0, y: .082 }];
  const techo = [{ r: 0, y: 1.985 }, ...tramo(p, CORTE, 1.93).map(q => ({ r: q.r - .046, y: q.y })).reverse(), { r: rO - .036, y: CORTE }, { r: rO - .036, y: CORTE }, { r: rO, y: CORTE }];
  const pza = (geo, mt, nombre) => { const x = new THREE.Mesh(geo, mt); x.name = nombre; return x; };
  const adentro = [pza(torno(copa, lados * .75 | 0), m.madera, 'copa'), pza(torno(techo, lados * .75 | 0), m.madera, 'techo')]; adentro.forEach(x => { x.visible = false; });
  abajo.add(pza(mergeGeometries([con(base), con(medio)]), mat, 'cuerpo'), adentro[0], patas(m)); arriba.add(pza(con(tapa), mat, 'cabeza'), adentro[1], pico(m), medalla(m));
  arriba.add(...({ cancion: () => [audifonos(m), mechon(m, 'añil')], pistas: () => [chaco(m)], taller: () => [gafas(m), lapiz(m)] })[cual]());
  const enFaja = mezcla(T[a], T.hueso, cual === 'cancion' ? .20 : .08);
  // La faja sobresale un pelo, para que se vea que es otra pieza
  compacta(abajo); compacta(arriba);
  const s = .013, tf = tramo(p, FAJA[0], FAJA[1]), pf = [{ r: tf[0].r - .01, y: FAJA[0] }, { r: tf[0].r + s * .6, y: FAJA[0] + .002 }, ...tf.slice(1, -1).map(q => ({ r: q.r + s, y: q.y })), { r: tf[tf.length - 1].r + s * .6, y: FAJA[1] - .002 }, { r: tf[tf.length - 1].r - .01, y: FAJA[1] }], vf = y => (y - FAJA[0]) / (FAJA[1] - FAJA[0]);
  const liso = perfilRecto(pf), faja = pza(torno(pf, lados * 2, vf), dorada(laqueado(pintaFaja(liso, onda, enFaja, fino === 'bajo' ? 1024 : 2048, fino === 'bajo' ? 64 : 128))), 'faja'); abajo.add(faja);
  g.userData = { cual, alto: 2.065, ancho: .785, partes: { abajo, arriba, faja, adentro }, mat, tinta: enFaja, perfilFaja: liso }; sombras(g); return g;
}
/** Junta en una sola pieza todo lo que comparte material y no se mueve por su cuenta. */
function compacta(g, deja = []) {
  g.updateMatrixWorld(true); const inv = g.matrixWorld.clone().invert(), por = new Map(); g.traverse(x => { if (x.isMesh && !x.name && !deja.some(d => { let y = x; while (y) { if (y === d) return true; y = y.parent; } return false; })) por.set(x.material, [...(por.get(x.material) || []), x]); });
  for (const [mat, t] of por) { const geo = mergeGeometries(t.map(x => { const q = (x.geometry.index ? x.geometry.toNonIndexed() : x.geometry.clone()).applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, x.matrixWorld)); for (const k of Object.keys(q.attributes)) if (!['position', 'normal', 'uv'].includes(k)) q.deleteAttribute(k); return q; })); t.forEach(x => { x.geometry.dispose(); x.removeFromParent(); }); g.add(new THREE.Mesh(geo, mat)); }
  for (const x of [...g.children]) if (x.isGroup && !x.children.length) x.removeFromParent();
}
const perfilRecto = p => Array.from({ length: 12 }, (_, i) => ({ r: p[1].r, y: FAJA[0] + (FAJA[1] - FAJA[0]) * i / 11 }));
const sombras = g => g.traverse(x => { if (x.isMesh) { x.castShadow = !['faja', 'copa', 'techo'].includes(x.name); x.receiveShadow = true; } });

// ── Las chiquitas: una por pista ───────────────────────────────────────────────────────────────
let piezasChicas = null;
/** Una muñequita del color de su pista, con lo que toca pintado en la panza. De espaldas, está callada. */
export function chiquita({ tinta, que }, m, fino = 'alto') {
  const p = perfil(PINGUINO, 56), w = fino === 'bajo' ? 512 : 768, P = new Piel(p, w, w / 2), c = P.raya, claro = mezcla(tinta, T.crema, .62), gris = tinta[0] * .3 + tinta[1] * .59 + tinta[2] * .11, abajo = gris > 120 ? mezcla(tinta, T.tinta, .68) : claro;
  P.en(c, Math.PI, .62, (c, d, u) => { raspa(c, c => c.arc(0, 0, .43, 0, TAU), [-.45, -.45, .9, .9], d, { u, largo: 14 }); flor(c, 0, 0, .39, 9, .1); });
  P.en(c, Math.PI, 1.62, c => rayados(() => flor(c, 0, 0, .19, 7, 0, false)));
  for (const s of [-1, 1]) P.en(c, s * 1.42, .74, c => rayados(() => { for (let i = 0; i < 3; i++) hoja(c, s * (.02 - i * .06), -.30 + i * .19, 1.5 + s * .1, .34, .34, 3); }));
  panza(P, c => { c.translate(0, .03); c.scale(1.55, 1.55); icono(c, que, tinta); }); cara(P, .06); P.franja(P.pinta, 1.262, 1.335, css(mezcla(tinta, T.tinta, .62))); linea(P, P.oro, 1.337, w * .0022, css(T.oro)); linea(P, P.oro, 1.260, w * .0022, css(T.oro));
  const g = new THREE.Group(), cuerpo = new THREE.Mesh(torno(p, 48, y => P.v(y)), laqueado(P.hornea({ arriba: tinta, abajo, semilla: que.length * 5 + (tinta[0] | 0), hondo: .010 }))); cuerpo.name = 'cuerpo';
  piezasChicas ||= (() => { const g = new THREE.Group(); g.add(pico(m), patas(m)); compacta(g); return g.children.map(x => ({ geo: x.geometry, mat: x.material })); })();
  g.add(cuerpo, ...piezasChicas.map(x => new THREE.Mesh(x.geo, x.mat))); sombras(g); g.userData = { cual: 'chiquita', alto: 2.065, ancho: .785 }; return g;
}

// ── La aguja: una espina en un cañón de pluma, como la de los laqueros ─────────────────────────
/** Se para a la derecha de la muñeca. «brazo» gira sobre su poste: en 0, la espina toca la faja. */
export const TOCA = .30;                                       // a qué ángulo del frente
export function aguja(m) {
  const g = new THREE.Group(), v = a => a.map(p => new THREE.Vector3(...p)), poste = new THREE.LatheGeometry(perfil([[0, 0], [.150, 0], [.165, .018], [.150, .045], [.085, .070], [.048, .110], [.036, .20], [.044, .34], [.034, .47], [.040, .58], [.062, .625], [.040, .665], [0, .672]], 60).map(p => new V2(p.r, p.y)), 40), eje = [.86, .70, .80];
  const oros = [pon(new THREE.TorusGeometry(.153, .010, 10, 44), { y: .030, rx: Math.PI / 2 }), pon(new THREE.TorusGeometry(.043, .010, 10, 30), { y: .345, rx: Math.PI / 2 }), pon(bola(16), { y: .690, e: .036 })]; const pie = new THREE.Group(); pie.add(new THREE.Mesh(poste, m.laca('noche', { clearcoat: 1 })), new THREE.Mesh(mergeGeometries(oros), m.oro)); pie.position.set(eje[0], 0, eje[2]);
  const r = .797, punta = [Math.sin(TOCA) * r, .655, Math.cos(TOCA) * r], n = [Math.sin(TOCA), 0, Math.cos(TOCA)], de = (d, y = 0, x = 0) => [punta[0] + n[0] * d + x, punta[1] + y, punta[2] + n[2] * d];
  const brazo = new THREE.Group(), curva = new THREE.CatmullRomCurve3(v([de(.075, .012, .012), de(.135, .035, .075), [.56, .725, .955], [eje[0], .722, eje[2]], [1.035, .86, .69], [1.105, 1.13, .57], [1.075, 1.44, .46], [.985, 1.72, .40]]));
  const cañon = new THREE.TubeGeometry(curva, 90, .019, 10), q = cañon.attributes.position, o = new THREE.Vector3(); for (let i = 0; i <= 90; i++) { curva.getPointAt(i / 90, o); const k = i < 8 ? .75 + i / 32 : 1 - Math.max(0, i - 40) / 50 * .82; for (let j = 0; j <= 10; j++) { const a = i * 11 + j; q.setXYZ(a, o.x + (q.getX(a) - o.x) * k, o.y + (q.getY(a) - o.y) * k, o.z + (q.getZ(a) - o.z) * k); } }
  const espina = new THREE.ConeGeometry(.015, .105, 14), a = new THREE.Vector3(...de(.086, .014, .014)), b = new THREE.Vector3(...punta), dir = b.clone().sub(a), l = dir.length(); espina.scale(1, l / .105, 1).translate(0, l / 2, 0).applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize())).translate(a.x, a.y, a.z);
  // Las barbas: de guajolote, a franjas cafés y claras, con unas cuantas despegadas
  const pos = [], col = [], idx = [], uv = [], d = azar(31), N = 74, t = new THREE.Vector3(), lado = new THREE.Vector3(), arriba = new THREE.Vector3(.2, .25, 1).normalize();
  for (const s of [-1, 1]) for (let i = 0; i < N; i++) {
    const f = i / (N - 1), u = .50 + f * .497, w = (s > 0 ? .150 : .115) * Math.sin(Math.PI * Math.min(1, .10 + f * .93)) ** .62 * (d() < .05 ? .80 : .97 + d() * .03), g = .0165 * (1 + .3 * d()); curva.getPointAt(u, o); curva.getTangentAt(u, t); lado.crossVectors(t, arriba).normalize().multiplyScalar(s);
    const base = pos.length / 3, sube = .85 + .5 * f; for (let k = 0; k <= 5; k++) { const e = k / 5, z = Math.sin(e * 1.9) * .030 - .010 * e; for (const h of [-1, 1]) { const an = g * h * (1 - e * .45) * .62; pos.push(o.x + lado.x * w * e + t.x * (w * e * sube + an) + arriba.x * z, o.y + lado.y * w * e + t.y * (w * e * sube + an) + arriba.y * z, o.z + lado.z * w * e + t.z * (w * e * sube + an) + arriba.z * z); const fr = Math.sin((f * 5.2 + e * .55) * TAU + (s > 0 ? .4 : 0)), cl = f > .90 ? 1 : fr > .15 ? .86 : .16, c = mezcla([58, 34, 24], [226, 200, 164], cl).map(x => (x / 255) ** 2.2 * (.86 + .2 * d())); col.push(...c); uv.push(e, f); } if (k) { const j = base + k * 2; idx.push(j - 2, j - 1, j, j - 1, j + 1, j); } }
  }
  const barbas = new THREE.BufferGeometry(); for (const [k, a, n] of [['position', pos, 3], ['color', col, 3], ['uv', uv, 2]]) barbas.setAttribute(k, new THREE.Float32BufferAttribute(a, n)); barbas.setIndex(idx); barbas.computeVertexNormals();
  const pluma = new THREE.Mesh(barbas, new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: .62 })); brazo.add(new THREE.Mesh(cañon, m.laca('crema', { roughness: .35 })), new THREE.Mesh(espina, m.laca('noche', { clearcoat: 1, roughness: .25 })), pluma, new THREE.Mesh(pon(new THREE.CylinderGeometry(.0225, .0225, .05, 16), { x: .60, y: .731, z: .945, rz: Math.PI / 2, ry: .42 }), m.oro));
  brazo.children.forEach(x => { x.geometry.translate(-eje[0], -eje[1], -eje[2]); x.castShadow = true; }); brazo.position.set(...eje); g.add(pie, brazo); sombras(pie); g.userData = { brazo }; return g;
}

/** Cambia la canción rayada en la faja. */
export function rayaFaja(g, onda) { const u = g.userData, f = u.partes.faja; if (!f) return; const n = pintaFaja(u.perfilFaja, onda, u.tinta, f.material.map.image.width, f.material.map.image.height); for (const [k, c] of [['map', n.color], ['normalMap', n.normal], ['roughnessMap', n.brillo]]) { f.material[k].image = c; f.material[k].needsUpdate = true; } }

export { PINGUINO, HUEVO, perfil, torno, textura, FAJA, CORTE, T, pon, bola };
