/* trabajador.js — lo pesado se hace aparte, para que la pantalla no se trabe: abrir, descomprimir, comprimir y armar.

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */
'use strict';
if (typeof importScripts === 'function' && !self.Matrioska) importScripts('flac.js', 'matrioska.js', 'archivos.js');

(function (raiz) {
if (!raiz.Matrioska) { require('./matrioska.js'); require('./archivos.js'); }
const { Flac, Matrioska: M, Archivos: A } = raiz;
let lista = [], hechas = new Map(), folio = 0;

const cuenta = (m, i) => ({ i, muneca: m.muneca, titulo: m.titulo, artista: m.artista, largo: m.largo, bytes: m.blob.size, carta: m.carta, cortado: !!m.cortado, racimos: m.racimos.map(r => r.t * m.escala / 1e9),
  pistas: m.pistas.map(p => ({ numero: p.numero, nombre: p.nombre, codec: p.codec, hz: p.hz, bits: p.bits, canales: p.canales, etiquetas: p.etiquetas || {} })), adjuntos: m.adjuntos.filter(x => x !== m.dentro).map(x => ({ nombre: x.nombre, mime: x.mime, bytes: x.n })) });

function flotantes(p, trozos) {                                // los cuadros de una pista, a números que entiende el navegador
  const partes = trozos.map(q => Flac.leeCuadro(q.b, 0, p)), n = partes.reduce((s, x) => s + x.n, 0), k = 1 / 2 ** (p.bits - 1), s = Array.from({ length: p.canales }, () => new Float32Array(n)); let o = 0;
  for (const x of partes) { x.canales.forEach((c, i) => { const d = s[i]; for (let j = 0; j < x.n; j++) d[o + j] = c[j] * k; }); o += x.n; }
  // La hora que trae el archivo viene redondeada a décimas de milésimo. El cuadro sabe en qué muestra exacta empieza: con esa no quedan costuras
  const x = partes[0], justo = [x.numero * (p.bloque || Flac.BLOQUE), x.numero].find(m => Math.abs(m / p.hz - trozos[0].t) < .0011); return { t: justo == null ? trozos[0].t : justo / p.hz, canales: s };
}
async function perfilDe(m, pista) { const c = []; for (let r = 0; r < m.racimos.length; r++) for (const q of (await M.racimo(m, r))[pista.numero] || []) c.push(Flac.leeCuadro(q.b, 0, pista)); const n = c.reduce((s, x) => s + x.n, 0), t = new Int32Array(n); let o = 0; for (const x of c) { t.set(x.canales[0].subarray(0, x.n), o); o += x.n; } return M.perfil([t]); }

/** Lo que se comprimió se guarda aquí con un folio; a la página solo le toca saber qué es. */
function guarda(v, onda) { const id = ++folio; hechas.set(id, { ...v, cuadros: [new Blob(v.cuadros)], indices: v.cuadros.map(q => q.length), onda }); const largo = v.muestras / v.hz; return { id, hz: v.hz, bits: v.bits, canales: v.canales, muestras: v.muestras, largo, onda, bytes: v.cuadros.reduce((s, q) => s + q.length, 0) }; }
const trae = id => { const v = hechas.get(id); return { ...v, cuadros: null, blob: v.cuadros[0] }; };          // el audio se queda en su archivo: solo se lee al escribirlo

/** Le pone silencio al final a la que quedó corta, para que todas midan lo mismo. */
async function empareja(v, muestras) { if (v.muestras >= muestras) return v; const b = new Uint8Array(await new Blob([Flac.principio(v.ficha), v.blob]).arrayBuffer()), c = Flac.leeArchivo(b).canales.map(x => { const n = new Int32Array(muestras); n.set(x); return n; }), f = Flac.escribe(c, v.hz, v.bits); return { ...f, cuadros: null, blob: new Blob(f.cuadros), indices: f.cuadros.map(q => q.length), onda: v.onda }; }

const HACE = {
  /** Abre una matrioska (o una caja .zip que la trae) y dice qué hay en cada muñeca. */
  async abre({ blob, parcial }) {
    if (parcial) { lista = [await M.abre(blob)]; return { munecas: lista.map(cuenta) }; }   // va llegando: por lo pronto, la de afuera
    let b = blob; const uno = new Uint8Array(await blob.slice(0, 4).arrayBuffer());
    if (uno[0] === 0x50 && uno[1] === 0x4b) { const d = (await A.desempaca(blob)).filter(x => /\.mka$/i.test(x.nombre) && !/__MACOSX/.test(x.nombre)); if (!d.length) throw new Error('zip-sin-cancion'); b = await d[0].saca(); }
    const l = await M.todas(b); if (!l[0].racimos.length || !l[0].pistas.length) throw new Error('sin-audio'); if (l[0].pistas[0].codec !== 'A_FLAC') throw new Error('codec:' + l[0].pistas[0].codec.replace(/^A_/, '')); lista = l; return { munecas: lista.map(cuenta), blob: b };
  },
  async racimo({ i, k, pistas }, pasa) { const m = lista[i], r = await M.racimo(m, k), s = {}; for (const n of pistas) { const p = m.pistas.find(p => p.numero === n); if (r[n]?.length) { s[n] = flotantes(p, r[n]); pasa.push(...s[n].canales.map(c => c.buffer)); } } return s; },
  async perfil({ i, pista }) { const m = lista[i]; return perfilDe(m, m.pistas[pista]); },
  async adjunto({ i, nombre }) { const m = lista[i], x = m.adjuntos.find(x => x.nombre === nombre); return x ? M.saca(m, x) : null; },
  async hasta({ n }) { return M.hasta(lista, n); },
  async empaca({ archivos }, _, avisa) { return A.empaca(archivos, avisa); },
  async mira({ blob }) { return (await A.desempaca(blob)).filter(x => !/\/$|__MACOSX|\.DS_Store/.test(x.nombre)).map(x => x.nombre); },
  async desempaca({ blob, cuales }) { const r = new RegExp(cuales, 'i'), s = []; for (const x of await A.desempaca(blob)) if (r.test(x.nombre) && !/__MACOSX/.test(x.nombre)) s.push({ nombre: x.nombre, blob: await x.saca() }); return s; },
  /** Lee un audio de los que sabemos abrir y lo comprime sin perder nada. */
  async audio({ blob }, _, avisa) { const v = A.audio(new Uint8Array(await blob.arrayBuffer()), x => avisa?.(x * .4)); return { ...guarda(Flac.escribe(v.canales, v.hz, v.bits, x => avisa?.(.4 + x * .6)), M.perfil(v.canales)), paso: v.paso }; },
  /** Los que abrió el navegador llegan como números con punto: se guardan en 16 bits, que es más de lo que traían. */
  async flotantes({ canales, hz }, _, avisa) { const c = canales.map(x => Int32Array.from(x, v => Math.max(-32768, Math.min(32767, Math.round(v * 32767))))); return guarda(Flac.escribe(c, hz, 16, avisa), M.perfil(c)); },
  async enteros({ canales, hz }, _, avisa) { const c = canales.map(x => x instanceof Int32Array ? x.map(v => Math.max(-32768, Math.min(32767, v))) : Int32Array.from(x)); return guarda(Flac.escribe(c, hz, 16, avisa), M.perfil(c)); },
  olvida({ id }) { hechas.delete(id); },
  /** Arma la matrioska de adentro hacia afuera. */
  async arma({ titulo, artista, cancion, pistas, taller, semilla, portada, datos }, _, avisa) {
    // Con qué se hizo y cómo se llaman sus archivos solo va en el taller: si se comparte sin él, no se queda dicho afuera
    const { tempo, compas, tono } = taller?.datos || datos || {}, afuera = { tempo, compas, tono }, comun = { titulo, artista, hecha: new Date().toLocaleDateString('sv') }, mezcla = trae(cancion); let dentro = null; const pasos = 1 + !!semilla + !!taller + (pistas?.length ? 1 : 0); let van = 0; const paso = () => avisa?.(++van / pasos);
    if (semilla) { const v = semilla.audio ? trae(semilla.audio) : null, adj = semilla.foto ? [{ nombre: 'foto.' + semilla.foto.ext, mime: semilla.foto.blob.type, datos: semilla.foto.blob }] : []; dentro = { muneca: 'semilla', blob: await M.escribe({ ...comun, muneca: 'semilla', pistas: [v ? { ...v, nombre: 'Así empezó' } : M.toctoc(3)], onda: v?.onda, letra: semilla.letra, adjuntos: adj }) }; paso(); }
    if (taller) { const adj = taller.proyecto ? [{ nombre: 'proyecto.zip', mime: 'application/zip', datos: taller.proyecto }] : []; dentro = { muneca: 'taller', blob: await M.escribe({ ...comun, muneca: 'taller', pistas: [M.toctoc(2)], datos: taller.datos, adjuntos: adj }, dentro) }; paso(); }
    if (pistas?.length) {
      const v = []; for (const p of pistas) v.push({ ...trae(p.id), nombre: p.nombre, que: p.que, color: p.color, tipo: p.tipo }); const largo = Math.max(mezcla.muestras / mezcla.hz, ...v.map(x => x.muestras / x.hz)), iguales = []; for (const x of [{ ...mezcla, nombre: 'Mezcla' }, ...v]) iguales.push({ ...x, ...await empareja(x, Math.round(largo * x.hz)) });
      dentro = { muneca: 'pistas', blob: await M.escribe({ ...comun, muneca: 'pistas', datos: afuera, onda: mezcla.onda, pistas: iguales, lista: v.map(({ nombre, que, color, onda }) => ({ nombre, que, color, onda })) }, dentro) }; paso();
    }
    const adj = portada ? [{ nombre: 'cover.' + portada.ext, mime: portada.blob.type, datos: portada.blob }] : [], b = await M.escribe({ ...comun, muneca: 'cancion', datos: afuera, onda: mezcla.onda, pistas: [{ ...mezcla, nombre: 'Mezcla' }], adjuntos: adj }, dentro); paso(); return b;
  },
};

raiz.TrabajoMatrioska = async (que, datos, avisa) => { const pasa = [], r = await HACE[que](datos, pasa, avisa); return [r, pasa]; };
if (typeof importScripts === 'function') onmessage = async e => { const { id, que, datos } = e.data; let ultimo = 0; const avisa = x => { const t = performance.now(); if (t - ultimo > 60) { ultimo = t; postMessage({ id, va: x }); } }; try { const [r, pasa] = await raiz.TrabajoMatrioska(que, datos, avisa); postMessage({ id, r }, pasa); } catch (x) { postMessage({ id, falla: x.message || String(x) }); } };
if (typeof module !== 'undefined') module.exports = HACE;
})(typeof self !== 'undefined' ? self : globalThis);
