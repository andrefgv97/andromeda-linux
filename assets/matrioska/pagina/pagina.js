/* pagina.js — junta todo: las muñecas, el sonido y lo que se toca.

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */

import { Ayudante, Sonido } from './sonido.js';
import { TEXTOS } from './textos.js';
import { TINTAS as T, azar, css, hoja, flor, lienzo, nube } from './pintura.js';
import { queToca } from './iconos.js';
import { prepara } from './hacer.js';

export const $ = id => document.getElementById(id), hora = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
export const pesa = b => b < 1e6 ? `${Math.max(1, Math.round(b / 1e3))}\u00a0KB` : `${(b / 1e6).toLocaleString(idioma === 'es' ? 'es-MX' : 'en', { maximumFractionDigits: b < 1e7 ? 1 : 0 })}\u00a0MB`;
const recuerda = { lee(k, si) { try { return JSON.parse(localStorage.getItem('matrioska-' + k)) ?? si; } catch { return si; } }, pon(k, v) { try { localStorage.setItem('matrioska-' + k, JSON.stringify(v)); } catch { /* sin memoria también funciona */ } } };
const COLORES = [T.turquesa, T.cempa, [196, 74, 40], T.rosa, [106, 80, 180], [60, 120, 190], [96, 138, 62], T.grana, [40, 150, 170], [150, 60, 110], [214, 120, 40], [132, 110, 96]];
export const colorDe = i => COLORES[i % COLORES.length], hex = c => '#' + c.map(x => Math.round(x).toString(16).padStart(2, '0')).join(''), deHex = h => /^#[0-9a-f]{6}/i.test(h || '') ? [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)) : null;

// ── Idioma ─────────────────────────────────────────────────────────────────────────────────────
let idioma = recuerda.lee('idioma', (navigator.languages || [navigator.language || 'es']).map(x => x.slice(0, 2).toLowerCase()).find(x => TEXTOS[x]) || 'en');
export const t = (k, ...a) => (TEXTOS[idioma][k] ?? k).replace(/\{(\d)\}/g, (_, i) => a[i]);
export const nombreDe = m => t(['cancion', 'pistas', 'taller', 'semilla'].includes(m) ? m : 'cancion');
function traduce() {
  document.documentElement.lang = idioma; document.title = t('nombre'); for (const e of document.querySelectorAll('[data-t]')) e.textContent = t(e.dataset.t); for (const e of document.querySelectorAll('[data-l]')) e.setAttribute('aria-label', t(e.dataset.l));
  $('cTexto').replaceChildren(...[1, 2, 3, 4, 5, 6, 7, 8].map(i => { const p = document.createElement('p'); for (const [j, x] of t('c' + i).split(/<\/?b>/).entries()) { const n = j % 2 ? document.createElement('b') : document.createTextNode(x); if (j % 2) n.textContent = x; p.append(n); } return p; })); if (munecas.length) { armaRepisa(); muestra(); }
}

// ── Estado ─────────────────────────────────────────────────────────────────────────────────────
const quieto = matchMedia('(prefers-reduced-motion: reduce)'), tactil = matchMedia('(pointer: coarse)').matches, ayuda = new Ayudante(import.meta.url), hacedor = new Ayudante(import.meta.url), sonido = new Sonido(ayuda), nucleos = navigator.hardwareConcurrency || 4;
let munecas = [], k = 0, llegadas = 0, espera = false, escena = null, muestraPuesta = true, enCancion = 0, listaAbierta = !tactil && innerWidth > 860, tanda = 0, oyendo = false;
export const figuras = {}; let retratosMunecas = [], retratosPistas = [];
const descargas = self.claude?.use ? Promise.race([Promise.resolve(self.claude.use('downloads')).catch(() => null), new Promise(o => setTimeout(o, 20000, null))]) : Promise.resolve(null);

export function avisa(texto, boton, hace, segundos = 7) { const o = $('ojo'), b = o.lastElementChild; o.firstElementChild.textContent = texto; b.hidden = !boton; b.textContent = boton || ''; b.onclick = () => { o.hidden = true; hace?.(); }; o.hidden = false; clearTimeout(avisa.reloj); avisa.reloj = setTimeout(() => { o.hidden = true; }, segundos * 1000); }
const dice = x => { const e = $('dice'); if (e.textContent !== x) e.textContent = x; };

/** Las pistas que se oyen por separado: si la primera es la mezcla, esa no cuenta. */
const sueltas = m => m.muneca === 'pistas' && m.pistas.length > 1 ? m.pistas.slice(1) : m.pistas.slice(0, 1);
const tieneAudio = m => !!m && m.pistas.length > 0 && m.pistas[0].codec === 'A_FLAC' && !/^toc, toc$/i.test(m.pistas[0].nombre);
const fuente = i => { const m = munecas[i]; return m && i < llegadas && tieneAudio(m) ? { i, largo: m.largo, racimos: m.racimos, pistas: sueltas(m).map(p => ({ numero: p.numero, hz: p.hz })) } : null; };
const esCancion = i => ['cancion', 'pistas'].includes(munecas[i]?.muneca);
const leeOnda = s => { try { return Uint8Array.from(atob(s), c => c.charCodeAt(0)); } catch { return null; } };
function paraEscena(m) {
  const cual = ['cancion', 'pistas', 'taller', 'semilla'].includes(m.muneca) ? m.muneca : 'cancion'; m.onda = m.carta?.onda ? leeOnda(m.carta.onda) : null; const p = cual === 'pistas' && m.pistas.length > 1 ? sueltas(m) : [];
  m.suyas = p.map((x, i) => { const c = m.carta?.pistas?.[i], nombre = c?.nombre || x.nombre || `${t('nombrePista')} ${i + 1}`; return { nombre, que: c?.que || queToca(nombre, x.etiquetas?.STEM_TYPE), tinta: deHex(c?.color) || deHex(x.etiquetas?.STEM_COLOR) || colorDe(i) }; }); return { cual, onda: cual === 'semilla' ? null : tieneAudio(m) ? m.onda || new Uint8Array(1) : null, pistas: m.suyas };
}

/** Pone una canción nueva sobre la mesa. */
async function carga(lista, cuantas) {
  const mia = ++tanda; sonido.pon(null); munecas = lista; llegadas = cuantas; k = 0; enCancion = 0; espera = oyendo = false; $('titulo').textContent = lista[0].titulo || t('nombre'); $('artista').textContent = lista[0].artista || ''; const l = lista.map(paraEscena); $('bMuestra').hidden = muestraPuesta;
  retratosMunecas = []; retratosPistas = []; armaRepisa(); sonido.pon(fuente(0)); muestra(); mideLibre();
  if (escena) {
    dice(t('tallando')); const lista = await escena.pon(l, i => {        // conforme sale cada una, su retrato va a la repisa
      const x = escena.lista[i]; if (mia !== tanda) return; retratosMunecas[i] = escena.retratos([x.g], 176)[0]; figuras[x.cual] ||= retratosMunecas[i]; if (x.chicas.length) retratosPistas = escena.retratos(x.chicas, 104); ponRetrato(i); prepara.figuras(); if (!i || i === k) { $('mezcla').dataset.de = ''; muestra(); mideLibre(); if (!i) escena.encuadra(true); }
    }); if (!lista || mia !== tanda) return;
  } else { listaAbierta = true; muestra(); }
  for (const [i, m] of lista.entries()) if (!m.onda && tieneAudio(m) && i < cuantas) ayuda.pide('perfil', { i, pista: 0 }).then(o => { if (mia !== tanda) return; m.onda = leeOnda(o); escena?.lista[i]?.g.userData.partes.faja && escena.raya(i, m.onda); pintaOla(true); }).catch(() => {});
}

// ── La repisa: las muñecas paradas en el filo de la charola ────────────────────────────────────
const copia = c => { const q = lienzo(c.width, c.height); q.getContext('2d').drawImage(c, 0, 0); return q; };
function armaRepisa() {
  $('repisa').replaceChildren(...munecas.map((m, i) => { const b = document.createElement('button'), s = document.createElement('span'); b.id = 'muneca' + i; b.setAttribute('role', 'tab'); b.setAttribute('aria-controls', 'cuerpo'); s.textContent = nombreDe(m.muneca); b.append(s); b.onclick = () => va(i); return b; })); munecas.forEach((_, i) => ponRetrato(i));
}
function ponRetrato(i) { const b = $('muneca' + i), r = retratosMunecas[i]; if (!b || !r || b.querySelector('canvas')) return; const c = copia(r); c.style.setProperty('--alto', [76, 68, 58, 48][Math.min(3, i)]); c.setAttribute('aria-hidden', 'true'); b.prepend(c); }
$('repisa').addEventListener('keydown', e => { const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (!d) return; e.preventDefault(); e.stopPropagation(); const i = Math.min(munecas.length - 1, Math.max(0, k + d)); va(i); $('muneca' + i)?.focus(); });

/** Va a la muñeca i. La canción no se corta: solo cambia de entera a en partes. */
export function va(i) {
  if (i === k || !munecas[i]) return; const antes = k; if (sonido.sonando || espera) oyendo = true; if (esCancion(antes)) enCancion = sonido.ahora; k = i; sonido.despierta(munecas[0].pistas[0]?.hz); const f = fuente(i), sigue = esCancion(i) && esCancion(antes) && Math.abs(munecas[i].largo - munecas[antes].largo) < 2;
  if (f || !esCancion(i) || !sonido.m || !esCancion(antes)) sonido.pon(f, { sigue, en: esCancion(i) ? enCancion : 0 });          // si sus pistas no han llegado, sigue sonando la de afuera
  if (f && oyendo && !(sigue && sonido.sonando)) { const mia = tanda; setTimeout(() => { if (k === i && mia === tanda && oyendo && !sonido.sonando) sonido.toca(); }, quieto.matches ? 200 : 1500 * Math.abs(i - antes)); }          // en el taller hay silencio; al salir, sigue la música
  muestra(); escena?.ve(i, (chica, fuerza) => sonido.toc(chica, fuerza)).then(() => { if (escena && k === i) aplicaCalladas(); }); if (!escena) sonido.toc(i, 1);
}

// ── Lo que se ve de cada muñeca ────────────────────────────────────────────────────────────────
function muestra() {
  const m = munecas[k]; if (!m) return; const ultima = k === munecas.length - 1, audio = tieneAudio(m), varias = m.suyas?.length > 0; [...$('repisa').children].forEach((b, i) => { b.setAttribute('aria-selected', i === k); b.tabIndex = i === k ? 0 : -1; }); $('cuerpo').setAttribute('aria-labelledby', 'muneca' + k);
  $('tocador').hidden = !audio; $('bCierra').hidden = k === 0; $('bAbre').hidden = ultima; $('bAbre').disabled = false; $('bGuarda').disabled = llegadas < munecas.length; $('bLista').hidden = !varias; $('mezcla').hidden = !varias || !listaAbierta; $('bLista').textContent = t(listaAbierta ? 'sinLista' : 'lista'); $('bLista').setAttribute('aria-expanded', listaAbierta); document.body.classList.toggle('lista', varias && listaAbierta);
  if (varias) armaMezcla(m); armaPapel(m); $('dura').textContent = hora(m.largo || 0); refresca(); pintaOla(true); if (llegadas >= munecas.length || k < llegadas) dice(t({ cancion: ultima ? 'dCancionSola' : 'dCancion', pistas: 'dPistas', taller: 'dTaller', semilla: 'dSemilla' }[m.muneca] || 'dCancionSola'));
}
function refresca() { const b = $('bToca'), s = sonido.sonando || espera; b.toggleAttribute('data-si', s); b.toggleAttribute('data-espera', espera); b.setAttribute('aria-label', t(s ? 'pausar' : 'tocar')); b.disabled = !tieneAudio(munecas[k]); if (escena) { escena.suena = sonido.sonando; escena.pide = true; } }
sonido.cambia = () => { refresca(); pintaOla(); };
sonido.falla = x => avisa(t('eAlgo', x.message));

function tocaPausa() { const m = munecas[k]; if (!tieneAudio(m)) return; sonido.despierta(m.pistas[0].hz); if (espera) { espera = oyendo = false; return refresca(); } if (!sonido.m) { if (k >= llegadas) { espera = true; dice(t('yaVa')); return refresca(); } sonido.pon(fuente(k)); } sonido.sonando ? sonido.pausa() : sonido.toca(); oyendo = sonido.sonando; }
sonido.acaba = () => { oyendo = false; };
$('bToca').onclick = tocaPausa; $('bAbre').onclick = () => { va(k + 1); if ($('bAbre').hidden) $('bCierra').focus({ focusVisible: false }); }; $('bCierra').onclick = () => { va(k - 1); if ($('bCierra').hidden) $('bAbre').focus({ focusVisible: false }); }; $('bLista').onclick = () => { listaAbierta = !listaAbierta; muestra(); };

function armaMezcla(m) {
  if ($('mezcla').dataset.de === tanda + '-' + k + idioma) return; $('mezcla').dataset.de = tanda + '-' + k + idioma;
  $('mezcla').replaceChildren(...m.suyas.map((p, i) => {
    const li = document.createElement('li'), b = document.createElement('button'), s = document.createElement('span'), v = document.createElement('input'), o = document.createElement('button'); b.className = 'quien'; b.setAttribute('aria-label', t('callar', p.nombre)); s.textContent = p.nombre; const c = retratosPistas[i] && copia(retratosPistas[i]); if (c) { c.setAttribute('aria-hidden', 'true'); b.append(c); } b.append(s); b.onclick = () => calla(i);
    v.type = 'range'; v.id = 'vol' + i; v.min = 0; v.max = 100; v.value = (sonido.pistas[i]?.vol ?? 1) * 100; v.setAttribute('aria-label', t('volumen', p.nombre)); v.oninput = () => { if (sonido.pistas[i]) { sonido.pistas[i].vol = (v.value / 100) ** 1.6; sonido.ajusta(); } }; o.className = 'sola'; o.textContent = t('sola'); o.setAttribute('aria-label', t('oirSola', p.nombre)); o.onclick = () => sola(i); li.append(b, v, o); return li;
  })); aplicaCalladas();
}
function calla(i) { const p = sonido.pistas[i]; if (!p || !mias()) return; sonido.despierta(); if (sonido.pistas.some(q => q.sola)) { p.sola = !p.sola; } else p.callada = !p.callada; sonido.ajusta(); sonido.toc(5 + i % 4, .35); aplicaCalladas(); }
function sola(i) { const p = sonido.pistas[i]; if (!p || !mias()) return; sonido.despierta(); const ya = p.sola && sonido.pistas.filter(q => q.sola).length === 1; sonido.pistas.forEach((q, j) => { q.sola = !ya && j === i; }); sonido.ajusta(); sonido.toc(5 + i % 4, .5); aplicaCalladas(); }
const mias = () => sonido.m?.i === k; function aplicaCalladas() { if (mias()) sonido.pistas.forEach((p, i) => { const s = sonido.suenaPista(i) || (p.vol === 0 && !p.callada), li = $('mezcla').children[i]; if (munecas[k]?.suyas?.length) { escena?.voltea(i, !s); li?.querySelector('.quien').setAttribute('aria-pressed', s); li?.querySelector('.sola').setAttribute('aria-pressed', p.sola); } }); }

function armaPapel(m) {
  const p = $('papel'), d = m.carta?.datos || {}, partes = [], el = (n, x, c) => { const e = document.createElement(n); if (x != null) e.textContent = x; if (c) e.className = c; return e; }; const mio = tanda + '-' + k + idioma; if (p.dataset.de === mio) { p.hidden = !p.childElementCount; return; } p.dataset.de = mio;
  if (m.muneca === 'taller') {
    const dl = el('dl'); for (const [c, v] of [['programa', d.programa], ['tempo', d.tempo], ['compas', d.compas], ['tono', d.tono]]) if (v) { const g = el('div'); g.append(el('dt', t(c)), el('dd', v)); dl.append(g); } if (dl.childElementCount) partes.push(dl);
    const z = m.adjuntos?.find(x => x.nombre === 'proyecto.zip'), notas = d.notas && el('p', d.notas, 'notas'); if (notas) partes.push(notas); if (d.archivos?.length) { const e = el('details'), u = el('ul'); e.append(el('summary', d.archivos.length === 1 ? t('archivo') : t('archivos', d.archivos.length)), u); for (const a of d.archivos.slice(0, 200)) u.append(el('li', a)); e.ontoggle = mideLibre; partes.push(e); }
    if (z) { const b = el('button', `${t('sacar')} · ${pesa(z.bytes)}`, 'boton'); b.onclick = async () => { b.disabled = true; try { const blob = await ayuda.pide('adjunto', { i: k, nombre: 'proyecto.zip' }); resultado(await salva(blob, limpio(munecas[0].titulo) + ' - proyecto.zip'), 'proyectoListo'); } finally { b.disabled = false; } }; b.disabled = k >= llegadas; partes.splice(dl.childElementCount ? 1 : 0, 0, b); }
  } else if (m.muneca === 'semilla') {
    const f = m.adjuntos?.find(x => /^foto\./.test(x.nombre)); if (f && k < llegadas) { const g = el('img'); g.alt = t('foto'); partes.push(g); const i = k; ayuda.pide('adjunto', { i, nombre: f.nombre }).then(b => { g.src = URL.createObjectURL(b); g.onload = () => { URL.revokeObjectURL(g.src); mideLibre(); }; }).catch(() => g.remove()); } if (m.carta?.letra) partes.push(el('p', m.carta.letra, 'carta'));
  }
  p.replaceChildren(...partes); p.hidden = !partes.length;
}

// ── La onda, que también es la barra ───────────────────────────────────────────────────────────
let olaVista = '', olaAncho = 0; new ResizeObserver(([e]) => { olaAncho = e.contentRect.width; pintaOla(true); }).observe($('ola'));
function pintaOla(si) {
  const m = munecas[k], c = $('olaDibujo'), L = sonido.m?.largo || m?.largo || 1, p = Math.min(1, sonido.ahora / L), w = olaAncho, h = 44, e = Math.min(2, devicePixelRatio || 1); if (!w || !m) return; const clave = [k, tanda, w, Math.round(p * w * e), !!m.onda].join(); $('va').textContent = hora(sonido.ahora); if (!arrastraBarra) $('barra').value = p * 1000; $('barra').setAttribute('aria-valuetext', `${hora(sonido.ahora)} / ${hora(L)}`); if (clave === olaVista && !si) return; olaVista = clave;
  if (c.width !== Math.round(w * e)) { c.width = Math.round(w * e); c.height = Math.round(h * e); } const x = c.getContext('2d'); x.setTransform(e, 0, 0, e, 0, 0); x.clearRect(0, 0, w, h); const n = Math.floor(w / 3.4), o = m.onda, d = azar(7); for (let i = 0; i < n; i++) { let v = .06; if (o?.length > 1) { const a = i * o.length / n | 0, b = Math.max(a + 1, (i + 1) * o.length / n | 0); for (let q = a; q < b; q++) v = Math.max(v, o[q] / 255); } const y = v * h * .46 * (.92 + d() * .08), sono = (i + .5) / n <= p; x.strokeStyle = sono ? '#f2bd58' : 'rgba(205,188,162,.42)'; x.lineWidth = 2; x.lineCap = 'round'; x.beginPath(); x.moveTo((i + .5) * w / n, h / 2 - y); x.lineTo((i + .5) * w / n + (d() - .5) * .8, h / 2 + y); x.stroke(); }
  const a = p * w; x.fillStyle = '#fff1d2'; x.shadowColor = 'rgba(255,190,90,.9)'; x.shadowBlur = 7; x.beginPath(); x.moveTo(a - 5, 0); x.lineTo(a + 5, 0); x.lineTo(a + .8, h - 2); x.lineTo(a - .8, h - 2); x.fill(); x.shadowBlur = 0;
}
let arrastraBarra = false; $('barra').addEventListener('input', () => { arrastraBarra = true; const L = sonido.m?.largo || 0; if (L) sonido.salta($('barra').value / 1000 * L); }); for (const e of ['change', 'pointerup', 'blur']) $('barra').addEventListener(e, () => { arrastraBarra = false; });
$('barra').addEventListener('keydown', e => { const d = { ArrowRight: 5, ArrowUp: 5, ArrowLeft: -5, ArrowDown: -5 }[e.key]; if (d) { e.preventDefault(); e.stopPropagation(); sonido.salta(sonido.ahora + d); pintaOla(); } });

// ── Con el dedo, sobre las muñecas ─────────────────────────────────────────────────────────────
const lona = $('lona'); let dedo = null;
lona.addEventListener('pointerdown', e => {
  if (!escena || dedo) return; const r = lona.getBoundingClientRect(), h = escena.toca(e.clientX - r.left, e.clientY - r.top); dedo = { id: e.pointerId, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, h, corre: 0, t: performance.now(), nace: e.timeStamp, v: 0 }; lona.setPointerCapture(e.pointerId); $('menu').hidden = true; $('bMenu').setAttribute('aria-expanded', 'false');
  if (h?.que === 'faja' && sonido.m) { dedo.iba = sonido.sonando; sonido.pausa(); escena.arrastra = 'faja'; } else if (h?.que === 'chica') dedo.reloj = setTimeout(() => { if (dedo && dedo.corre < 9) { dedo.larga = true; sola(h.i); navigator.vibrate?.(12); } }, 430); else escena.arrastra = 'gira'; escena.empuje = 0; escena.pide = true;
});
lona.addEventListener('pointermove', e => {
  if (!dedo || e.pointerId !== dedo.id) { if (!tactil && escena && !dedo) { const a = performance.now(); if (a - (lona.vista || 0) > 60) { lona.vista = a; const r = lona.getBoundingClientRect(), h = escena.toca(e.clientX - r.left, e.clientY - r.top); lona.style.cursor = !h ? '' : h.que === 'faja' ? 'ew-resize' : h.que === 'chica' || h.que === 'atras' ? 'pointer' : 'grab'; } } return; }
  const dx = e.clientX - dedo.x, R = escena.radio, a = performance.now(); dedo.corre = Math.max(dedo.corre, Math.hypot(e.clientX - dedo.x0, e.clientY - dedo.y0)); dedo.x = e.clientX; dedo.y = e.clientY;
  if (escena.arrastra === 'faja') { const L = sonido.m.largo; sonido.en = Math.max(0, Math.min(L - .02, sonido.en - dx / R / (Math.PI * 2) * L)); pintaOla(); }
  else if (escena.arrastra === 'gira') { escena.gira += dx / R; dedo.v = dedo.v * .6 + dx / R / Math.max(.004, (a - dedo.t) / 1000) * .4; if (dedo.h?.que === 'cabeza' && dedo.y0 - e.clientY > 64 && Math.abs(e.clientX - dedo.x0) < 50 && k < munecas.length - 1) { sueltaDedo(); va(k + 1); return; } } dedo.t = a; escena.pide = true;
});
function sueltaDedo() { if (!dedo) return; clearTimeout(dedo.reloj); escena.arrastra = null; escena.vaDe = 0; dedo = null; }
for (const n of ['pointerup', 'pointercancel']) lona.addEventListener(n, e => {
  if (!dedo || e.pointerId !== dedo.id) return; const d = dedo; if (escena.arrastra === 'gira' && performance.now() - d.t < 90) escena.empuje = Math.max(-9, Math.min(9, d.v)); sueltaDedo(); if (n === 'pointercancel') return; const toque = d.corre < 9;
  if (d.h?.que === 'faja' && sonido.m) { if (d.iba) sonido.toca(); else pintaOla(); if (toque && !d.iba) tocaPausa(); } else if (d.h?.que === 'chica' && toque && !d.larga) (e.timeStamp - d.nace > 430 ? sola : calla)(d.h.i); else if (d.h?.que === 'atras' && toque) va(d.h.i); else if (toque && (d.h?.que === 'cuerpo' || d.h?.que === 'cabeza')) { sonido.despierta(munecas[0].pistas[0]?.hz); sonido.toc(k, .8); if (munecas[k].muneca === 'semilla') escena.velo = (escena.velo || 0) + 1.5 * (d.x0 > escena.w / 2 ? -1 : 1); else if (munecas[k].muneca === 'taller') escena.empuje = 4; tocaPausa(); }
});
addEventListener('keydown', e => { if (e.target.closest('input,textarea,select,dialog') || e.metaKey || e.ctrlKey || e.altKey) return; if (e.key === ' ' && !e.target.closest('button,summary')) { e.preventDefault(); tocaPausa(); } else if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { sonido.salta(sonido.ahora + (e.key === 'ArrowRight' ? 5 : -5)); pintaOla(); } });

// ── Guardar ────────────────────────────────────────────────────────────────────────────────────
export const limpio = s => String(s || '').normalize('NFC').replace(/[^\p{L}\p{N} ._-]+/gu, ' ').replace(/\s+/g, ' ').trim().slice(0, 80) || 'Cancion';
/** Ofrece el archivo. Dice qué pasó: si, no, nose (aquí no se puede) o falla. */
export async function salva(blob, nombre) {
  const d = await descargas; if (d) try { await d.save({ filename: nombre, data: blob }); return 'si'; } catch (e) { return e?.code === 'declined' || e?.code === 'rate_limited' ? 'no' : /unavail|grant|disab|remov/.test(e?.code) ? 'nose' : 'falla'; }
  if (self.claude) return 'nose'; const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = nombre; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); return 'si';
}
const resultado = (r, bien = 'gListo') => avisa(t({ si: bien, no: 'gNo', nose: 'gNoSePuede', falla: 'gNo' }[r]));
let hasta = 1;
$('bGuarda').onclick = async () => {
  hasta = k + 1; const zip = !!(await descargas) || !!self.claude; $('gNota').textContent = t(zip ? 'gZip' : 'gMka'); const n = munecas.length, cuanto = i => pesa(munecas[0].bytes - (munecas[i]?.bytes || 0));
  $('gCuales').replaceChildren(...munecas.map((m, j) => { const i = j + 1, l = document.createElement('label'), r = document.createElement('input'), q = document.createElement('span'), b = document.createElement('b'), x = document.createElement('i'); r.type = 'radio'; r.name = 'hasta'; r.checked = i === hasta; r.onchange = () => { hasta = i; ponBoton(); }; q.className = 'quienes'; for (let c = 0; c < i; c++) if (retratosMunecas[c]) { const f = copia(retratosMunecas[c]); f.style.height = 50 * .86 ** c + 'px'; f.style.alignSelf = 'end'; q.append(f); } b.textContent = i === 1 ? t('gSolo') : t(i === n ? 'gTodo' : 'gHasta', nombreDe(m.muneca).toLocaleLowerCase(idioma)); x.textContent = cuanto(i); l.append(r, q, b, x); return l; }));
  const ponBoton = () => { $('gVa').textContent = t('gBoton', cuanto(hasta)); }; ponBoton(); abreVentana('dGuarda');
};
$('gVa').onclick = async () => {
  const b = $('gVa'), nombre = limpio(munecas[0].titulo) + '.matrioska'; b.disabled = true; b.textContent = t('gArmando');
  try { let x = await ayuda.pide('hasta', { n: hasta }); const zip = !!(await descargas) || !!self.claude; if (zip) x = await ayuda.pide('empaca', { archivos: [{ nombre: nombre + '.mka', blob: x }] }); const r = await salva(x, nombre + (zip ? '.zip' : '.mka')); $('dGuarda').close(); resultado(r); if (r === 'si' && hasta === munecas.length) porGuardar = false; } catch (e) { avisa(t('eAlgo', e.message)); } finally { b.disabled = false; }
};

let porGuardar = false; export const sinGuardar = x => { porGuardar = x; }; addEventListener('beforeunload', e => { if (porGuardar) e.preventDefault(); });          // recién hecha y sin guardar

// ── Abrir otra ─────────────────────────────────────────────────────────────────────────────────
export async function abreArchivo(f, nueva = false) {
  dice(t('leyendo')); sonido.despierta(); try { const r = await ayuda.pide('abre', { blob: f }); muestraPuesta = false; porGuardar = false; await carga(r.munecas, r.munecas.length); if (r.munecas[0].cortado) avisa(t('eCortado')); return true; }
  catch (e) { if (nueva) throw e; muestra(); const n = f.name || ''; avisa(e.message === 'no-es-mka' || e.message === 'no-es-zip' ? t('eNoEs', n) : e.message === 'zip-sin-cancion' ? t('eZip') : e.message === 'sin-audio' ? t('eSinAudio') : e.message.startsWith('codec:') ? t('eCodec', e.message.slice(6)) : t('eAlgo', e.message), null, null, 10); return false; }
}
$('bEspalda').onclick = () => { cierraMenu(); escena?.daVuelta(); }; $('bAbrir').onclick = () => { cierraMenu(); $('fAbrir').click(); }; $('fAbrir').onchange = e => { const f = e.target.files[0]; e.target.value = ''; if (f) abreArchivo(f); }; $('bMuestra').onclick = () => { cierraMenu(); muestraPuesta = true; traeMuestra(); };
for (const n of ['dragenter', 'dragover']) addEventListener(n, e => { if (e.dataTransfer?.types.includes('Files')) { e.preventDefault(); document.body.classList.add('suelta'); } }); for (const n of ['dragleave', 'drop']) addEventListener(n, e => { if (n === 'drop' || !e.relatedTarget) document.body.classList.remove('suelta'); });
addEventListener('drop', e => { const f = [...(e.dataTransfer?.files || [])]; if (!f.length) return; e.preventDefault(); if (!$('dHacer').open && f.length === 1 && /\.(mka|mkv|zip)$/i.test(f[0].name)) abreArchivo(f[0]); else { if (!$('dHacer').open) abreVentana('dHacer'); prepara.suelta(f, e.target); } });

// ── Menú, ventanas y ajustes ───────────────────────────────────────────────────────────────────
const cierraMenu = () => { $('menu').hidden = true; $('bMenu').setAttribute('aria-expanded', 'false'); }; $('bMenu').onclick = e => { e.stopPropagation(); const m = $('menu'); m.hidden = !m.hidden; $('bMenu').setAttribute('aria-expanded', !m.hidden); if (!m.hidden) m.querySelector('button').focus({ focusVisible: false }); }; addEventListener('click', e => { if (!e.target.closest('#menu')) cierraMenu(); }); $('menu').addEventListener('keydown', e => { if (e.key === 'Escape') { cierraMenu(); $('bMenu').focus(); } });
export function abreVentana(id) { cierraMenu(); const d = $(id); if (!d.open) d.showModal(); d.querySelector('h2').focus({ focusVisible: false }); d.scrollTop = 0; } for (const b of document.querySelectorAll('[data-cierra]')) b.onclick = () => b.closest('dialog').close(); for (const d of document.querySelectorAll('dialog')) d.addEventListener('pointerdown', e => { if (e.target !== d) return; const r = d.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) d.close(); });
$('bAjustes').onclick = () => abreVentana('dAjustes'); $('bComo').onclick = () => abreVentana('dComo'); $('bHacer').onclick = () => { abreVentana('dHacer'); prepara.figuras(); };
const ponVelo = v => document.documentElement.style.setProperty('--velo', (100 - v) / 100); $('aVelo').value = recuerda.lee('velo', 22); ponVelo($('aVelo').value); $('aVelo').oninput = e => { ponVelo(e.target.value); recuerda.pon('velo', +e.target.value); };
$('aFondo').checked = recuerda.lee('fondo', !quieto.matches); $('aFondo').onchange = e => { recuerda.pon('fondo', e.target.checked); if (escena) { escena.movimiento = e.target.checked; escena.pide = true; } }; $('aIdioma').value = idioma; $('aIdioma').onchange = e => { idioma = e.target.value; recuerda.pon('idioma', idioma); traduce(); };
$('aCalidad').value = recuerda.lee('calidad', 'auto'); $('aCalidad').onchange = e => { recuerda.pon('calidad', e.target.value); lentos = 0; escena?.calidad(e.target.value === 'auto' ? deEntrada : e.target.value); }; quieto.addEventListener?.('change', e => { if (escena) escena.quieto = e.matches; });

// ── La laca de los paneles, hecha con la misma pintura ─────────────────────────────────────────
function texturas() {
  const pon = (n, c) => c.toBlob(b => document.documentElement.style.setProperty(n, `url(${URL.createObjectURL(b)})`)); let c = lienzo(256, 256), x = c.getContext('2d'), d = x.createImageData(256, 256), m = nube(256, 256, 41), z = azar(6), a = 0; for (let i = 0; i < 65536; i++) { if (i % 256 === 0) a = a * .5 + (z() - .5); const q = m[i] * .9 + (z() - .5) * .36 + a * .07; d.data[i * 4] = q > 0 ? 255 : 0; d.data[i * 4 + 1] = q > 0 ? 226 : 0; d.data[i * 4 + 2] = q > 0 ? 190 : 0; d.data[i * 4 + 3] = Math.abs(q) * (q > 0 ? 46 : 110); } x.putImageData(d, 0, 0); pon('--grano', c);
  c = lienzo(720, 68); x = c.getContext('2d'); x.translate(0, 34); const o = lienzo(720, 68), y = o.getContext('2d'); y.fillStyle = '#000'; y.fillRect(0, 0, 720, 68); y.translate(0, 34); y.strokeStyle = '#fff'; y.lineWidth = 3; y.beginPath(); for (let i = 0; i <= 720; i += 6) y.lineTo(i, Math.sin(i / 120 * Math.PI) * 8); y.stroke(); for (let i = 0; i < 12; i++) { const u = i * 60 + 30; if (i % 3 === 1) flor(y, u, Math.sin(u / 120 * Math.PI) * 8, 25, 8, .2); else for (const s of [-1, 1]) hoja(y, u - 12, Math.sin((u - 12) / 120 * Math.PI) * 8, s * .62, 36, .4, 3); } const s = y.getImageData(0, 0, 720, 68), r = [111, 199, 189]; for (let i = 0; i < 720 * 68; i++) { const v = s.data[i * 4]; s.data[i * 4] = r[0]; s.data[i * 4 + 1] = r[1]; s.data[i * 4 + 2] = r[2]; s.data[i * 4 + 3] = v * .85; } x.putImageData(s, 0, 0); pon('--orilla', c);
}

// ── Lo que deja libre la interfaz, para que ahí quepa la muñeca ────────────────────────────────
function mideLibre() {
  if (!escena) return; const c = $('charola').getBoundingClientRect(), l = $('letrero').getBoundingClientRect(), W = innerWidth, H = innerHeight, a = c.left > 40; escena.libre = a ? { x: 24, y: Math.min(l.bottom * .72, 150), w: c.left - 48, h: H - Math.min(l.bottom * .72, 150) - 34 } : { x: 8, y: l.bottom + 4, w: W - 16, h: Math.max(120, c.top - 52 - l.bottom) }; escena.mide(); escena.encuadra();
}
new ResizeObserver(mideLibre).observe($('charola')); new ResizeObserver(mideLibre).observe($('letrero')); addEventListener('resize', () => { mideLibre(); pintaOla(true); });

// ── La canción de muestra ──────────────────────────────────────────────────────────────────────
/** Llegó el audio: lo que ya se veía ahora también se oye. */
function llega(r) {
  llegadas = r.munecas.length; r.munecas.forEach((m, i) => { munecas[i] = { ...munecas[i], ...m, muneca: munecas[i].muneca, onda: munecas[i].onda, carta: m.carta || munecas[i].carta }; }); const f = fuente(k); if (f && sonido.m?.i !== k) sonido.pon(f, { sigue: !!sonido.m }).then(() => { aplicaCalladas(); if (espera && k < llegadas) { espera = false; sonido.toca(); } }); $('papel').dataset.de = ''; muestra();
}
/** Baja las pistas y arma la matrioska aquí mismo, como cualquier otra. La canción es la suma exacta de sus pistas. */
async function traeMuestra() {
  const mia = tanda + 1, sigo = () => mia === tanda; try {
    const f = await (await fetch('muestra/ficha.json')).json(), s = f.semilla, { titulo, artista, hz } = f, una = (muneca, carta, pistas, largo, mas) => ({ muneca, titulo, artista, carta, largo, bytes: 0, racimos: [], adjuntos: [], pistas: pistas.map((nombre, i) => ({ numero: i + 1, nombre, codec: 'A_FLAC', hz })), ...mas }), archivos = Object.entries(f.archivos).map(([nombre, x]) => ({ nombre, blob: new Blob([x]) })), datos = { ...f.datos, archivos: archivos.map(x => x.nombre) };
    const todos = [...f.pistas, s], total = todos.reduce((a, x) => a + x.bytes, 0); let van = 0; const baja = async x => { const r = await fetch(x.archivo); if (!r.ok) throw new Error(r.status); const l = r.body.getReader(), q = []; for (;;) { const { done, value } = await l.read(); if (done) return new Blob(q).arrayBuffer(); q.push(value); van += value.length; if (sigo() && !llegadas && $('repisa').childElementCount) dice(t('bajando', Math.min(99, Math.round(van / total * 100)))); } };
    const bajadas = Promise.all(todos.map(baja)); bajadas.catch(() => {}); await conDibujo; if (mia !== tanda + 1) return;
    carga([una('cancion', { onda: f.onda }, ['Mezcla'], f.muestras / hz), una('pistas', { onda: f.onda, pistas: f.pistas }, ['Mezcla', ...f.pistas.map(p => p.nombre)], f.muestras / hz), una('taller', { datos }, ['Toc, toc'], 1), una('semilla', { onda: s.onda, letra: s.letra }, ['Así empezó'], s.muestras / hz)], 0);
    const crudos = await bajadas, K = self.OfflineAudioContext || self.webkitOfflineAudioContext, suma = [0, 1].map(() => new Int32Array(f.muestras)), listas = []; if (!sigo()) return;
    for (const [i, b] of crudos.entries()) { const a = await new K(2, 1, hz).decodeAudioData(b), n = i < f.pistas.length ? f.muestras : s.muestras; crudos[i] = null; listas.push(Array.from({ length: i < f.pistas.length ? 2 : 1 }, (_, c) => { const x = a.getChannelData(Math.min(c, a.numberOfChannels - 1)), y = new Int16Array(n), z = i < f.pistas.length ? suma[c] : null, m = Math.min(n, x.length); for (let k = 0; k < m; k++) { const v = Math.max(-32768, Math.min(32767, Math.round(x[k] * 32767))); y[k] = v; if (z) z[k] += v; } return y; })); if (!sigo()) return; }
    const guarda = c => hacedor.pide('enteros', { canales: c, hz }, null, c.map(x => x.buffer)), portada = await fetch(f.portada).then(r => r.ok ? r.blob() : null).then(blob => blob && { ext: 'jpg', blob }).catch(() => null), comun = { titulo, artista, cancion: (await guarda(suma)).id, portada, datos };
    const primera = await ayuda.pide('abre', { blob: await hacedor.pide('arma', comun), parcial: true }); if (!sigo()) return; llega(primera); const ids = []; for (const c of listas) { ids.push((await guarda(c)).id); if (!sigo()) return; }
    const blob = await hacedor.pide('arma', { ...comun, pistas: f.pistas.map((p, i) => ({ id: ids[i], nombre: p.nombre, que: p.que, color: p.color, tipo: p.tipo })), taller: { datos, proyecto: await hacedor.pide('empaca', { archivos }) }, semilla: { audio: ids.at(-1), letra: s.letra } }), r = await ayuda.pide('abre', { blob }); if (sigo()) llega(r); for (const id of [comun.cancion, ...ids]) hacedor.pide('olvida', { id });
  } catch (e) { console.warn(e); if (munecas.length && !sigo()) return; dice(t('eRed')); avisa(t('eRed'), t('otra'), traeMuestra, 60); }
}

// ── A dibujar ──────────────────────────────────────────────────────────────────────────────────
const deEntrada = tactil ? (nucleos <= 2 || (navigator.deviceMemory || 8) <= 3 ? 'bajo' : 'medio') : nucleos >= 6 ? 'alto' : 'medio'; let antes = 0, lentos = 0, cuadros = 0, suma = 0, yaDijo = false;
function cuadro(ms) {
  const dt = Math.min(.1, (ms - (antes || ms)) / 1000); antes = ms; if (document.hidden) return; if (escena) { const L = sonido.m?.largo || 1; if (!yaDijo && sonido.sonando && munecas[k]?.muneca === 'cancion' && sonido.ahora > 7) { yaDijo = true; dice(t('dGira')); } escena.avance = sonido.m ? sonido.ahora / L : (escena.avance || 0) * .94; const n = sonido.nivel(); escena.nivel = Math.max(n, escena.nivel - dt * 2.4); const c = munecas[k]?.suyas?.length || 0; for (let i = 0; i < c; i++) escena.niveles[i] = mias() && sonido.suenaPista(i) ? sonido.nivel(i) : 0; const hizo = escena.cuadro(dt); if (hizo && dt > 0 && dt < .1) { suma += dt; if (++cuadros >= 75) { const q = suma / cuadros; suma = cuadros = 0; if (q > 1 / 34 && $('aCalidad').value === 'auto' && ++lentos >= 2) { lentos = 0; const m = { alto: 'medio', medio: 'bajo' }[escena.c]; if (m) escena.calidad(m); } else if (q <= 1 / 34) lentos = 0; } } }
  if (sonido.sonando || dedo) pintaOla();
}
texturas(); prepara({ ayuda: hacedor }); traduce();
/** El dibujo se carga aparte: si algo le falla, la canción se oye igual. */
const conDibujo = (async () => {
  try { const { Escena } = await import('./escena.js'), c = $('aCalidad').value; escena = new Escena(lona, { calidad: c === 'auto' ? deEntrada : c, quieto: quieto.matches, movimiento: $('aFondo').checked }); escena.alPerder = () => avisa(t('perdida'), null, null, 20); escena.alVolver = () => { escena.pide = true; escena.mide(true); $('ojo').hidden = true; }; mideLibre(); escena.r.setAnimationLoop(cuadro); }
  catch (e) { console.warn(e); escena = null; document.body.classList.add('plano'); avisa(t('sinPeso'), null, null, 12); const g = ms => { cuadro(ms); requestAnimationFrame(g); }; requestAnimationFrame(g); }
})();
traeMuestra();
self.matrioska = { get escena() { return escena; }, sonido, ayuda, va, get estado() { return { k, llegadas, munecas, espera }; } };
