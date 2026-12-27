/* matrioska.js — lee y escribe canciones matrioska.

   Cada muñeca es un archivo Matroska (.mka) completo, que suena solo en cualquier reproductor que los lea, y lleva a la
   siguiente adentro. Si la de adentro es ligera va como adjunto, y la saca cualquier programa; si pesa, va al final, en
   un elemento propio que los demás se saltan, porque muchos reproductores cargan los adjuntos en la memoria.
   Las pistas siguen el borrador «MKA Stem» (draft-swhited-mka-stems): primero la mezcla, y después cada pista.

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */
(function (raiz) {
'use strict';
const Flac = raiz.Flac || require('./flac.js');

const VERSION = 1, ADJUNTA_HASTA = 48 * 2 ** 20, ESCALA = 100000 /* ns: una décima de milésimo */, RACIMO = 2 /* s */;
const ADENTRO = 0x1d4d5452;                                   // «MTR»: la muñeca pesada
const NOMBRES = { cancion: 'La canción', pistas: 'Las pistas', taller: 'El taller', semilla: 'La semilla' };
const TIPOS = { otra: 0, voz: 1, hablada: 2, melodia: 3, bajo: 4, percusion: 5, sintetizador: 6, piano: 7 };

// ── EBML: cada cosa lleva su nombre, su medida y su contenido ──────────────────────────────────
const utf8 = s => new TextEncoder().encode(s), texto = b => new TextDecoder().decode(b);
const mide = t => t.reduce((s, x) => s + (x.size ?? x.byteLength), 0);
const numero = (n, largo) => { const b = []; do { b.unshift(n % 256); n = Math.floor(n / 256); } while (n || b.length < (largo || 1)); return Uint8Array.from(b); };
const medida = (n, largo) => { let l = largo || 1; if (!largo) while (n >= 2 ** (7 * l) - 1) l++; const b = numero(n, l); b[0] |= 0x100 >> l; return b; };
const E = (id, ...t) => { t = t.flat(Infinity).filter(x => x && typeof x === 'object'); return [numero(id), medida(mide(t)), ...t]; };
const doble = x => { const b = new Uint8Array(8); new DataView(b.buffer).setFloat64(0, x); return b; };
const junta = t => { t = t.flat(Infinity); const b = new Uint8Array(mide(t)); let p = 0; for (const x of t) { b.set(x, p); p += x.length; } return b; };
const clave = () => numero(Math.floor(Math.random() * 2 ** 48) + 1, 8);

const etiqueta = (nombre, valor) => E(0x67c8, E(0x45a3, utf8(nombre)), valor instanceof Uint8Array ? E(0x4485, valor) : E(0x4487, utf8(String(valor))));
const etiquetas = (blanco, pares) => { pares = pares.filter(([, v]) => v !== '' && v != null); return pares.length ? E(0x7373, E(0x63c0, blanco), pares.map(([k, v]) => etiqueta(k, v))) : null; };

/** De dónde salen los cuadros de una pista: de la memoria, o de un archivo donde están uno tras otro («indices» dice cuánto mide cada uno). */
function cajon(p) {
  if (p.cuadros) return { largos: p.cuadros.map(q => q.length), da: async (a, z) => p.cuadros.slice(a, z) };
  const en = [0]; for (const n of p.indices) en.push(en[en.length - 1] + n); return { largos: p.indices, async da(a, z) { const b = new Uint8Array(await p.blob.slice(en[a], en[z]).arrayBuffer()), s = []; for (let i = a; i < z; i++) s.push(b.subarray(en[i] - en[a], en[i + 1] - en[a])); return s; } };
}

/** Un archivo con una muñeca. Nunca tiene en la memoria más de dos segundos de audio, para que en un teléfono quepan canciones largas.
    m: { muneca, titulo, artista, hecha, datos, onda, pistas: [{ nombre, cuadros o (blob, indices), ficha, hz, bits, canales, muestras, color, tipo }], adjuntos: [{ nombre, mime, datos }] }
    dentro: { blob, muneca } o nada. */
async function escribe(m, dentro) {
  const uids = m.pistas.map(clave), largo = Math.max(...m.pistas.map(p => p.muestras / p.hz)), conPistas = m.muneca === 'pistas', cajones = m.pistas.map(cajon);
  const info = junta(E(0x1549a966, E(0x2ad7b1, numero(ESCALA)), E(0x4489, doble(largo * 1e9 / ESCALA)), E(0x7ba9, utf8(m.titulo || 'Sin nombre')), E(0x4d80, utf8('Matrioska de Andromeda ' + VERSION)), E(0x5741, utf8('Matrioska de Andromeda ' + VERSION))));
  const pistas = junta(E(0x1654ae6b, m.pistas.map((p, i) => E(0xae, E(0xd7, numero(i + 1)), E(0x73c5, uids[i]), E(0x83, numero(2)), E(0xb9, numero(+!i)), E(0x88, numero(+!i)), E(0x9c, numero(0)),
    E(0x536e, utf8(corto(p.nombre, 20))), E(0x22b59c, utf8('und')), E(0x86, utf8('A_FLAC')), E(0x63a2, Flac.principio(p.ficha)), E(0x23e383, numero(Math.round(Flac.BLOQUE * 1e9 / p.hz))),
    E(0xe1, E(0xb5, doble(p.hz)), E(0x9f, numero(p.canales)), E(0x6264, numero(p.bits)))))));
  const d = m.datos || {};
  const tags = junta(E(0x1254c367, etiquetas(E(0x68ca, numero(50)), [['STEM_VERSION', conPistas ? '1.0' : ''], ['MATRIOSKA', VERSION], ['TITLE', m.titulo], ['ARTIST', m.artista], ['DATE_RECORDED', m.hecha], ['BPM', d.tempo], ['INITIAL_KEY', d.tono]]),
    conPistas ? m.pistas.slice(1).map((p, i) => etiquetas(E(0x63c5, uids[i + 1]), [['STEM_USE', Uint8Array.of(2)], ['STEM_COLOR', p.color], ['STEM_TYPE', Uint8Array.of(TIPOS[p.tipo] || 0)]])) : null));

  // Dos segundos de todas las pistas en cada racimo. Se sabe cuánto va a medir sin haberlo escrito, así que el índice va al principio
  const racimos = []; cajones.forEach((c, k) => c.largos.forEach((n, i) => { const s = i * Flac.BLOQUE / m.pistas[k].hz, r = Math.floor(s / RACIMO); (racimos[r] ||= []).push({ s, k, i, n }); }));
  const hechos = [...racimos].map((q, r) => { if (!q) return null; const t = r * RACIMO * 1e9 / ESCALA, hora = junta(E(0xe7, numero(t))), n = hora.length + q.reduce((s, x) => s + 1 + medida(x.n + 4).length + 4 + x.n, 0); q.sort((a, b) => a.s - b.s || a.k - b.k); return { t, r, q, hora, n, cabeza: junta([numero(0x1f43b675), medida(n)]) }; }).filter(Boolean);
  const guia = (a, b, c, z) => junta(E(0x114d9b74, [[0x1549a966, a], [0x1654ae6b, b], [0x1254c367, c], [0x1c53bb6b, z.cues], [0x1941a469, z.adjuntos]].map(([id, p]) => E(0x4dbb, E(0x53ab, numero(id)), E(0x53ac, numero(p, 8))))));
  const indice = base => { let p = base; return junta(E(0x1c53bb6b, hechos.map(r => { const e = E(0xbb, E(0xb3, numero(r.t)), E(0xb7, E(0xf7, numero(1)), E(0xf1, numero(p, 8)))); p += r.cabeza.length + r.n; return e; }))); };
  const lg = guia(0, 0, 0, { cues: 0, adjuntos: 0 }).length, li = indice(0).length, a = lg, b = a + info.length, c = b + pistas.length, cues = c + tags.length, uno = cues + li, fin = uno + hechos.reduce((s, r) => s + r.cabeza.length + r.n, 0), partes = [];
  for (const { r, q, hora, cabeza } of hechos) {
    const datos = await Promise.all(cajones.map(async (c, k) => { const i = q.filter(x => x.k === k).map(x => x.i); return i.length ? { de: i[0], cuadros: await c.da(i[0], i[i.length - 1] + 1) } : null; }));
    partes.push(new Blob([junta([cabeza, hora, q.map(({ s, k, i, n }) => { const t = Math.round((s - r * RACIMO) * 1e9 / ESCALA); return [numero(0xa3), medida(n + 4), Uint8Array.of(0x80 | (k + 1), t >> 8, t & 255, 0x80), datos[k].cuadros[i - datos[k].de]]; })])]));
  }
  return cierra([guia(a, b, c, { cues, adjuntos: fin }), info, pistas, tags, indice(uno), ...partes], m, dentro);
}

/** Le pone los adjuntos y lo de adentro a lo que ya está escrito, y mide el total. */
function cierra(cabeza, m, dentro) {
  const nombre = dentro && `${NOMBRES[dentro.muneca] || 'Adentro'}.mka`, ligera = dentro && dentro.blob.size <= ADJUNTA_HASTA;
  const carta = junta([utf8(JSON.stringify({ matrioska: VERSION, muneca: m.muneca, titulo: m.titulo, artista: m.artista, hecha: m.hecha, datos: m.datos, onda: m.onda, letra: m.letra, pistas: m.lista,
    dentro: dentro ? { archivo: nombre, muneca: dentro.muneca, bytes: dentro.blob.size } : null }, null, 1))]);
  const adjunta = x => E(0x61a7, E(0x466e, utf8(x.nombre)), E(0x4660, utf8(x.mime)), E(0x46ae, clave()), E(0x465c, x.datos));
  const prologo = junta(E(0x1a45dfa3, E(0x4286, numero(1)), E(0x42f7, numero(1)), E(0x42f2, numero(4)), E(0x42f3, numero(8)), E(0x4282, utf8('matroska')), E(0x4287, numero(4)), E(0x4285, numero(2))));
  const arma = leeme => E(0x1941a469, adjunta({ nombre: 'matrioska.json', mime: 'application/json', datos: carta }), leeme && adjunta({ nombre: 'LEEME.txt', mime: 'text/plain', datos: utf8(leeme) }), (m.adjuntos || []).map(adjunta), ligera && adjunta({ nombre, mime: 'audio/matroska', datos: dentro.blob }));
  let adjuntos = arma(''), donde = 0;
  if (dentro) for (let i = 0; i < 6; i++) {                    // la carta dice en qué byte empieza, y eso depende de cuánto mida la carta
    donde = prologo.length + 12 + mide(cabeza) + mide(adjuntos) + (ligera ? -dentro.blob.size : 12);
    const otra = arma(leeme(nombre, donde, dentro.blob.size)), igual = mide(otra) === mide(adjuntos); adjuntos = otra; if (igual) break;
  }
  const cola = dentro && !ligera ? [numero(ADENTRO), medida(dentro.blob.size, 8), dentro.blob] : [], cuerpo = [...cabeza, ...adjuntos, ...cola];
  return new Blob([prologo, numero(0x18538067), medida(mide(cuerpo), 8), ...cuerpo], { type: 'audio/matroska' });
}

const leeme = (nombre, donde, cuanto) => `Esta canción es una matrioska: adentro de este archivo hay otro completo, más chico.
Se llama «${nombre}», empieza en el byte ${donde} y mide ${cuanto} bytes.

Para sacarlo a mano en una terminal:
  tail -c +${donde + 1} cancion.mka | head -c ${cuanto} > "${nombre}"

This song is a matryoshka: inside this file there is another complete one, starting at byte ${donde}, ${cuanto} bytes long.
`;

const corto = (s, n) => { s = String(s || ''); while (utf8(s).length > n) s = s.slice(0, -1); return s.trim(); };

// ── Leer ───────────────────────────────────────────────────────────────────────────────────────
class Paginas {                                               // lee pedazos de un archivo sin cargarlo todo
  constructor(blob) { this.blob = blob; this.p = -1; this.b = new Uint8Array(0); }
  async da(p, n) {
    if (p < this.p || p + n > this.p + this.b.length) { this.p = p; this.b = new Uint8Array(await this.blob.slice(p, p + Math.max(n, 1 << 16)).arrayBuffer()); }
    return this.b.subarray(p - this.p, p - this.p + n);
  }
}
const vint = (b, p, conMarca) => { const x = b[p]; if (!x) return null; const l = Math.clz32(x) - 23; let v = conMarca ? x : x & (0xff >> l), unos = (x & (0xff >> l)) === 0xff >> l; for (let i = 1; i < l; i++) { v = v * 256 + b[p + i]; unos = unos && b[p + i] === 255; } return { v: unos && !conMarca ? -1 : v, l }; };
const entero = b => b.reduce((s, x) => s * 256 + x, 0);
const flotante = b => { const v = new DataView(b.buffer, b.byteOffset, b.length); return b.length === 4 ? v.getFloat32(0) : b.length === 8 ? v.getFloat64(0) : 0; };

function hijos(b) {                                           // los elementos que hay adentro de uno que ya está en memoria
  const h = []; let p = 0;
  while (p < b.length) {
    const i = vint(b, p, true); if (!i) break; const t = vint(b, p + i.l); if (!t) break;
    const a = p + i.l + t.l, z = t.v < 0 ? b.length : Math.min(b.length, a + t.v); h.push({ id: i.v, b: b.subarray(a, z), en: a }); p = z;
  }
  return h;
}
const busca = (h, id) => h.find(x => x.id === id)?.b, busca1 = (h, id, f, si) => { const b = busca(h, id); return b ? f(b) : si; };

/** Abre una muñeca. Solo lee los letreros: el audio y lo de adentro se piden después. */
async function abre(blob) {
  const lee = new Paginas(blob), uno = await lee.da(0, 64), c = vint(uno, 0, true);
  if (!c || c.v !== 0x1a45dfa3) throw new Error('no-es-mka');
  let p = c.l + vint(uno, c.l).l + vint(uno, c.l).v, s = await lee.da(p, 12), i = vint(s, 0, true);
  if (!i || i.v !== 0x18538067) throw new Error('no-es-mka');
  const t = vint(s, i.l), base = p + i.l + t.l, fin = t.v < 0 ? blob.size : Math.min(blob.size, base + t.v);
  const m = { blob, base, fin, pistas: [], racimos: [], adjuntos: [], etiquetas: {}, titulo: '', escala: 1e6, largo: 0, carta: null, dentro: null };
  if (t.v > 0 && base + t.v > blob.size) m.cortado = true;
  const porUid = {};
  for (p = base; p < fin;) {
    s = await lee.da(p, 12); i = vint(s, 0, true); const z = i && vint(s, i.l); if (!z) break;
    const a = p + i.l + z.l, n = z.v < 0 ? fin - a : z.v;
    if (i.v === 0x1f43b675) {
      const q = hijos((await lee.da(a, Math.min(64, n))).slice()), tt = q.find(x => x.id === 0xe7); m.racimos.push({ p: a, n, t: tt ? entero(tt.b) : 0 });
      if (z.v < 0) break;
    } else if (i.v === 0x1549a966) {
      const h = hijos(await lee.da(a, n)); m.escala = busca1(h, 0x2ad7b1, entero, 1e6); m.largo = busca1(h, 0x4489, flotante, 0) * m.escala / 1e9; m.titulo = busca1(h, 0x7ba9, texto, '');
    } else if (i.v === 0x1654ae6b) {
      for (const x of hijos(await lee.da(a, n))) if (x.id === 0xae) {
        const h = hijos(x.b); if (busca1(h, 0x83, entero, 0) !== 2) continue;
        const au = hijos(busca(h, 0xe1) || new Uint8Array(0)), pi = { numero: busca1(h, 0xd7, entero, 0), uid: String([...(busca(h, 0x73c5) || [])]), nombre: busca1(h, 0x536e, texto, ''), codec: busca1(h, 0x86, texto, ''), privado: (busca(h, 0x63a2) || new Uint8Array(0)).slice(), hz: busca1(au, 0xb5, flotante, 8000), canales: busca1(au, 0x9f, entero, 1), bits: busca1(au, 0x6264, entero, 16) };
        if (pi.codec === 'A_FLAC') Object.assign(pi, Flac.leeFicha(pi.privado)); porUid[Number(pi.uid) || pi.uid] = pi; porUid[pi.uid] = pi; m.pistas.push(pi);
      }
    } else if (i.v === 0x1254c367) {
      for (const x of hijos(await lee.da(a, n))) if (x.id === 0x7373) {
        const h = hijos(x.b), b = hijos(busca(h, 0x63c0) || new Uint8Array(0)), uid = busca(b, 0x63c5);
        for (const e of h) if (e.id === 0x67c8) { const g = hijos(e.b), k = texto(busca(g, 0x45a3) || new Uint8Array(0)), bin = busca(g, 0x4485), v = bin ? entero(bin) : busca1(g, 0x4487, texto, ''); if (uid && entero(uid)) (m.deUid ||= []).push([String([...uid]), k, v]); else m.etiquetas[k] = v; }
      }
    } else if (i.v === 0x1941a469) {
      for (let q = a; q < a + n;) {                            // sin leer el contenido, que puede pesar
        s = await lee.da(q, 12); const j = vint(s, 0, true), w = j && vint(s, j.l); if (!w) break; const ini = q + j.l + w.l; q = ini + w.v; if (j.v !== 0x61a7) continue;
        const x = { nombre: '', mime: '', p: 0, n: 0 };
        for (let r = ini; r < ini + w.v;) { s = await lee.da(r, 12); const k = vint(s, 0, true), y = k && vint(s, k.l); if (!y) break; const e = r + k.l + y.l; if (k.v === 0x465c) { x.p = e; x.n = y.v; } else if (k.v === 0x466e) x.nombre = texto(await lee.da(e, y.v)); else if (k.v === 0x4660) x.mime = texto(await lee.da(e, y.v)); r = e + y.v; }
        m.adjuntos.push(x);
      }
    } else if (i.v === ADENTRO) m.dentro = { p: a, n };
    p = a + n;
  }
  m.racimosEn = m.racimos.length ? m.racimos[0].p : m.fin;
  for (const [uid, k, v] of m.deUid || []) { const x = porUid[uid]; if (x) (x.etiquetas ||= {})[k] = v; }
  const carta = m.adjuntos.find(x => x.nombre === 'matrioska.json');
  if (carta && carta.n < 4e6) try { m.carta = JSON.parse(await saca(m, carta).text()); } catch { /* sin carta también se abre */ }
  m.dentro ||= m.adjuntos.find(x => x.mime === 'audio/matroska' || x.mime === 'audio/x-matroska' || /\.mka$/i.test(x.nombre)) || null;
  m.muneca = m.carta?.muneca || (m.etiquetas.STEM_VERSION || m.pistas.length > 2 ? 'pistas' : 'cancion');
  m.titulo = m.carta?.titulo || m.etiquetas.TITLE || m.titulo; m.artista = m.carta?.artista || m.etiquetas.ARTIST || '';
  if (!m.largo && m.pistas[0]?.muestras) m.largo = m.pistas[0].muestras / m.pistas[0].hz;
  return m;
}
const saca = (m, x) => m.blob.slice(x.p, x.p + x.n, x.mime || 'application/octet-stream');
const adentro = m => m.dentro ? saca(m, m.dentro) : null;

/** El audio de un racimo: por cada pista, sus cuadros tal como están. */
async function racimo(m, k) {
  const r = m.racimos[k], b = new Uint8Array(await m.blob.slice(r.p, r.p + r.n).arrayBuffer()), s = {};
  const pon = (x, extra) => {
    const n = vint(x, 0), t = (x[n.l] << 24 >> 16) | x[n.l + 1], lazo = (x[n.l + 2] >> 1) & 3; if (lazo) throw new Error('lazo');
    (s[n.v] ||= []).push({ t: (r.t + t) * m.escala / 1e9, b: x.subarray(n.l + 3) });
  };
  for (const x of hijos(b)) if (x.id === 0xa3) pon(x.b); else if (x.id === 0xa0) { const g = busca(hijos(x.b), 0xa1); if (g) pon(g); }
  return s;
}

/** La misma muñeca con otra cosa adentro, o con nada. El audio no se toca. */
async function cambia(m, dentro) {
  const suyos = m.adjuntos.filter(x => x !== m.dentro && x.nombre !== 'matrioska.json' && x.nombre !== 'LEEME.txt').map(x => ({ nombre: x.nombre, mime: x.mime, datos: saca(m, x) }));
  const primero = m.adjuntos.length ? Math.min(...m.adjuntos.map(x => x.p)) : m.fin, ultimo = m.racimos[m.racimos.length - 1], hasta = ultimo.p + ultimo.n;
  if (!m.carta || primero < hasta) throw new Error('ajena');   // solo sabemos rehacer las nuestras
  return cierra([m.blob.slice(m.base, hasta)], { ...m.carta, adjuntos: suyos }, dentro);
}

/** Todas, de la más grande a la más chica. */
async function todas(blob) { const t = []; for (let b = blob; b && t.length < 12; b = adentro(t[t.length - 1])) t.push(await abre(b)); return t; }

/** Hasta la muñeca n (1 es la de afuera): lo que sigue adentro se queda en casa. */
async function hasta(lista, n) {
  let d = null;
  for (let i = Math.min(n, lista.length) - 1; i >= 0; i--) d = { blob: await cambia(lista[i], d), muneca: lista[i].muneca };
  return d.blob;
}

// ── Piezas para armarla ────────────────────────────────────────────────────────────────────────
/** El perfil de la canción: cuánto suena en cada una de n partes, de 0 a 255, en texto. */
function perfil(canales, n = 360) {
  const total = canales[0].length, v = new Float64Array(n); let tope = 0;
  for (let i = 0; i < n; i++) {
    let s = 0, a = Math.floor(i * total / n), z = Math.max(a + 1, Math.floor((i + 1) * total / n)), paso = Math.max(1, Math.floor((z - a) / 600)), c = 0;
    for (const x of canales) for (let k = a; k < z && k < total; k += paso) { s += x[k] * x[k]; c++; }
    v[i] = Math.sqrt(s / Math.max(1, c)); tope = Math.max(tope, v[i]);
  }
  return btoa(String.fromCharCode(...Array.from(v, x => Math.round(255 * (tope ? x / tope : 0) ** 0.7))));
}
const leePerfil = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));

/** Toc, toc: lo que se oye en una muñeca que no trae audio. Entre más chica, más agudo. */
function toctoc(chica = 0) {
  const hz = 48000, n = Math.round(hz * 0.9), x = new Int32Array(n), f = 1.28 ** chica;
  for (const [t0, v] of [[0.05, 1], [0.31, 0.82]]) for (const [h, d, a] of [[196, 0.055, 1], [318, 0.04, 0.7], [571, 0.024, 0.55], [905, 0.013, 0.4], [1610, 0.006, 0.25]])
    for (let i = Math.round(t0 * hz), k = 0; i < n && k < hz * 0.4; i++, k++) x[i] += 9000 * v * a * Math.sin(2 * Math.PI * h * f * k / hz) * Math.exp(-k / hz / d) * Math.min(1, k / 20);
  return { ...Flac.escribe([x], hz, 16), nombre: 'Toc, toc' };
}

raiz.Matrioska = { escribe, abre, adentro, racimo, saca, todas, hasta, cambia, perfil, leePerfil, toctoc, NOMBRES, TIPOS, VERSION, ADJUNTA_HASTA };
if (typeof module !== 'undefined') module.exports = raiz.Matrioska;
})(typeof self !== 'undefined' ? self : globalThis);
