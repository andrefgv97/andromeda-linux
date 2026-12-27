/* hacer.js — armar una matrioska con tus archivos, sin que salgan de tu aparato.

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */

import { $, t, hora, pesa, hex, colorDe, figuras, abreArchivo, avisa, sinGuardar } from './pagina.js';
import { queToca, paraStem } from './iconos.js';

const AUDIO = /\.(wav|wave|aif|aiff|aifc|flac|mp3|m4a|mp4|aac|ogg|oga|opus|caf|webm)$/i, TODAS = 24;
let ayuda; const obra = { cancion: null, pistas: [], proyecto: null, voz: null, foto: null };

const sinFin = n => n.replace(/^.*[\\/]/, '').replace(/\.[^.]+$/, '');
/** «03 - MiCancion_Bajo DI.wav» → «Bajo DI», si las demás también empiezan con «MiCancion». */
export function nombra(nombres) {
  const num = /^\s*\(?\d{1,3}\)?\s*[-.)]*\s+(?=\S)/, n = nombres.map(x => sinFin(x).replace(/[_]+/g, ' ').replace(/\s+/g, ' ').trim().replace(num, '')); let p = ''; if (n.length > 1) { p = n[0]; for (const x of n) while (!x.toLowerCase().startsWith(p.toLowerCase())) p = p.slice(0, -1); p = p.replace(/[^\s\-.(\[]*$/, ''); }
  return n.map(x => { let q = x.slice(p.length).replace(num, '').replace(/^[\s\-.]+|[\s\-.]+$/g, ''); q ||= x; return q[0].toLocaleUpperCase() + q.slice(1); });
}
/** A qué velocidad está grabado, sin abrirlo: para que el navegador no lo cambie al leerlo. */
function adivinaHz(b) {
  const v = new DataView(b), n = Math.min(b.byteLength, 1 << 20), u = new Uint8Array(b); if (u[0] === 0x49 && u[1] === 0x44 && u[2] === 0x33 || (u[0] === 0xff && (u[1] & 0xe0) === 0xe0)) { let p = u[0] === 0x49 ? 10 + ((u[6] & 127) << 21 | (u[7] & 127) << 14 | (u[8] & 127) << 7 | u[9] & 127) : 0; for (; p < b.byteLength - 4 && p < n * 8; p++) if (u[p] === 0xff && (u[p + 1] & 0xe0) === 0xe0 && (u[p + 1] >> 1 & 3) && (u[p + 2] >> 2 & 3) !== 3) { const h = [44100, 48000, 32000][u[p + 2] >> 2 & 3], ver = u[p + 1] >> 3 & 3; return ver === 3 ? h : ver === 2 ? h / 2 : h / 4; } }
  for (const [a, z] of [[0, n], [Math.max(0, b.byteLength - n), b.byteLength]]) for (let p = a; p < z - 36; p++) if (u[p] === 0x6d && u[p + 1] === 0x70 && u[p + 2] === 0x34 && u[p + 3] === 0x61) { const h = v.getUint16(p + 28); if (h >= 8000) return h; }
  return 48000;
}

/** Un audio cualquiera a FLAC. Si lo conocemos, queda idéntico; si no, lo abre el navegador. */
async function lee(f, va) {
  try { return await ayuda.pide('audio', { blob: f }, va); } catch (e) { if (e.message !== 'formato') console.warn(e); }
  const b = await f.arrayBuffer(), hz = adivinaHz(b), K = self.OfflineAudioContext || self.webkitOfflineAudioContext; let a; try { a = await new K(2, 1, hz).decodeAudioData(b); } catch { throw new Error(t('eFormato', f.name)); }
  const c = Array.from({ length: Math.min(2, a.numberOfChannels) }, (_, i) => a.getChannelData(i).slice()); return ayuda.pide('flotantes', { canales: c, hz: a.sampleRate }, va, c.map(x => x.buffer));
}

const dice = (x, vuelve) => { const a = $('hAviso'); a.textContent = x; if (vuelve) { const b = document.createElement('button'); b.type = 'button'; b.textContent = t('deshacer'); b.onclick = () => { vuelve(); a.textContent = ''; pinta(); }; a.append(b); } }, el = (n, c, x) => { const e = document.createElement(n); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
function puesto(que, nombre, detalle, quita) { const p = el(que === 'li' ? 'li' : 'div', 'puesto'), b = el('button', '', '×'); b.type = 'button'; b.setAttribute('aria-label', t('quitar', nombre)); b.onclick = quita; p.append(el('span', '', nombre), el('i', '', detalle), b); return p; }
function enCurso(donde, nombre) { const p = el(donde.tagName === 'UL' ? 'li' : 'div', 'puesto'), b = el('progress'); b.max = 1; b.value = 0; p.append(el('span', '', t('leyendoAudio', nombre)), b); donde.append(p); return { va: x => { b.value = x; }, fin: () => p.remove() }; }
let ocupado = 0; const cuenta = n => { ocupado += n; $('hArma').disabled = ocupado > 0; };

function pinta() {
  const P = i => $('h' + i).querySelector('.puestos'), o = obra; for (const [i, si] of [[1, o.cancion], [2, o.pistas.length], [3, o.proyecto || $('hPrograma').value], [4, o.voz || o.foto || $('hCarta').value.trim()]]) $('h' + i).classList.toggle('lleno', !!si);
  P(1).replaceChildren(...(o.cancion ? [puesto('div', o.cancion.archivo, hora(o.cancion.largo), () => { const v = o.cancion; o.cancion = null; pinta(); dice(t('quitada', v.archivo), () => { o.cancion = v; }); })] : [])); $('h1').querySelector('[data-elige]').textContent = t(o.cancion ? 'cambiar' : 'elegirAudio');
  P(2).replaceChildren(...o.pistas.map((p, i) => { const l = el('li', 'puesto'), c = el('span', 'color'), n = el('input'), b = el('button', '', '×'); c.style.background = hex(colorDe(i)); n.type = 'text'; n.value = p.nombre; n.maxLength = 40; n.setAttribute('aria-label', t('nombrePista')); n.oninput = () => { p.nombre = n.value; }; b.type = 'button'; b.setAttribute('aria-label', t('quitar', p.nombre)); b.onclick = () => { o.pistas.splice(i, 1); pinta(); dice(t('quitada', p.nombre), () => { o.pistas.splice(i, 0, p); }); }; l.append(c, n, el('i', '', hora(p.largo)), b); return l; }));
  P(3).replaceChildren(...(o.proyecto ? [puesto('div', o.proyecto.nombre, pesa(o.proyecto.blob.size), () => { const v = o.proyecto; o.proyecto = null; pinta(); dice(t('quitada', v.nombre), () => { o.proyecto = v; }); })] : []));
  P(4).replaceChildren(...(o.voz ? [puesto('div', o.voz.archivo, hora(o.voz.largo), () => { const v = o.voz; o.voz = null; pinta(); dice(t('quitada', v.archivo), () => { o.voz = v; }); })] : []), ...(o.foto ? [puesto('div', o.foto.nombre, pesa(o.foto.blob.size), () => { const v = o.foto; o.foto = null; pinta(); dice(t('quitada', v.nombre), () => { o.foto = v; }); })] : []));
}

async function ponCancion(f) { const e = enCurso($('h1').querySelector('.puestos'), f.name); cuenta(1); dice(''); try { const v = await lee(f, e.va); if (obra.cancion) ayuda.pide('olvida', { id: obra.cancion.id }); obra.cancion = { ...v, archivo: f.name }; if (!$('hNombre').value) $('hNombre').value = nombra([f.name])[0]; if (v.paso) dice(t('paso', f.name)); } catch (x) { dice(x.message); } finally { e.fin(); cuenta(-1); pinta(); } }
async function ponVoz(f) { const e = enCurso($('h4').querySelector('.puestos'), f.name); cuenta(1); dice(''); try { const v = await lee(f, e.va); obra.voz = { ...v, archivo: f.name }; } catch (x) { dice(x.message); } finally { e.fin(); cuenta(-1); pinta(); } }
async function ponPistas(fs) {
  cuenta(1); dice(''); const fallas = []; try {
    let l = []; for (const f of fs) if (/\.zip$/i.test(f.name)) l.push(...(await ayuda.pide('desempaca', { blob: f, cuales: AUDIO.source })).map(x => new File([x.blob], x.nombre.replace(/^.*\//, '')))); else l.push(f); l.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true })); const caben = TODAS - obra.pistas.length; if (l.length > caben) { l = l.slice(0, caben); fallas.push(t('muchas')); } const n = nombra(l.map(f => f.name));
    for (const [i, f] of l.entries()) { const e = enCurso($('h2').querySelector('.puestos'), f.name); try { const v = await lee(f, e.va); obra.pistas.push({ ...v, nombre: n[i] }); if (v.paso) fallas.push(t('paso', f.name)); } catch (x) { fallas.push(x.message); } finally { e.fin(); pinta(); } }
  } catch (x) { fallas.push(t('eAlgo', x.message)); } finally { cuenta(-1); dice(fallas.join('\n')); }
}
async function ponProyecto(fs) {
  if (!fs.length) return; cuenta(1); dice(t('juntando')); try { if (fs.length === 1 && /\.zip$/i.test(fs[0].name)) obra.proyecto = { nombre: fs[0].name, blob: fs[0], archivos: await ayuda.pide('mira', { blob: fs[0] }) }; else { const a = fs.map(f => ({ nombre: f.webkitRelativePath || f.name, blob: f })).filter(x => !/(^|\/)\.DS_Store$/.test(x.nombre)); obra.proyecto = { nombre: fs[0].webkitRelativePath ? fs[0].webkitRelativePath.split('/')[0] : fs.length === 1 ? fs[0].name : t('archivos', fs.length), archivos: a.map(x => x.nombre), blob: await ayuda.pide('empaca', { archivos: a }) }; } if (!$('hPrograma').value) $('hPrograma').value = programa(obra.proyecto.archivos); dice(''); } catch (x) { dice(t('eAlgo', x.message)); } finally { cuenta(-1); pinta(); }
}
/** Por la terminación de sus archivos se sabe de qué programa es. */
const programa = a => ([[/\.logicx(\/|$)/i, 'Logic Pro'], [/\.band(\/|$)/i, 'GarageBand'], [/\.als$/i, 'Ableton Live'], [/\.flp$/i, 'FL Studio'], [/\.(rpp|rpp-bak)$/i, 'REAPER'], [/\.(ptx|ptf)$/i, 'Pro Tools'], [/\.cpr$/i, 'Cubase'], [/\.bwproject$/i, 'Bitwig Studio'], [/\.ardour$/i, 'Ardour'], [/\.mmpz?$/i, 'LMMS'], [/\.song$/i, 'Studio One'], [/\.(reason|rns)$/i, 'Reason'], [/\.aup3?$/i, 'Audacity']].find(([r]) => a.some(x => r.test(x))) || [0, ''])[1];
const extDe = f => ({ 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'image/gif': 'gif' })[f.type];
/** Las fotos se achican a 1600 px: van para mirarse, no para imprimirse. */
async function ponFoto(f) { try { const i = await createImageBitmap(f), e = Math.min(1, 1600 / Math.max(i.width, i.height)), c = document.createElement('canvas'); c.width = i.width * e; c.height = i.height * e; c.getContext('2d').drawImage(i, 0, 0, c.width, c.height); const b = await new Promise(o => c.toBlob(o, 'image/jpeg', .88)); obra.foto = { nombre: f.name, blob: b, ext: 'jpg' }; dice(''); } catch { if (extDe(f)) obra.foto = { nombre: f.name, blob: f, ext: extDe(f) }; else dice(t('eAlgo', f.name)); } pinta(); }

async function arma(e) {
  e.preventDefault(); if (!obra.cancion) { dice(t('hFalta')); $('h1').querySelector('[data-elige]').focus(); return; } if (ocupado) return; const b = $('hArma'); cuenta(1); b.textContent = t('hArmando'); const o = obra, v = id => $(id).value.trim(), avisos = [];
  try {
    for (const p of o.pistas) if (o.cancion.largo - p.largo > .5) avisos.push(t('corta', p.nombre, hora(p.largo), hora(o.cancion.largo))); const datos = { programa: v('hPrograma'), tempo: v('hTempo'), tono: v('hTono') }, hayTaller = o.proyecto || Object.values(datos).some(Boolean);
    const pide = { titulo: v('hNombre') || nombra([o.cancion.archivo])[0], artista: v('hArtista'), cancion: o.cancion.id, pistas: o.pistas.map((p, i) => { const que = queToca(p.nombre); return { id: p.id, nombre: p.nombre || `${t('nombrePista')} ${i + 1}`, que, color: hex(colorDe(i)), tipo: paraStem(que) }; }), taller: hayTaller ? { datos: { ...datos, archivos: o.proyecto?.archivos.slice(0, 400) }, proyecto: o.proyecto?.blob } : null, semilla: o.voz || o.foto || v('hCarta') ? { audio: o.voz?.id, foto: o.foto, letra: v('hCarta') } : null };
    const blob = await ayuda.pide('arma', pide, x => { b.textContent = `${t('hArmando')} ${Math.round(x * 100)} %`; }); await abreArchivo(blob, true); sinGuardar(true); $('dHacer').close(); avisa([t('hLista'), ...avisos].join(' '), t('guarda'), () => $('bGuarda').click(), 14);
  } catch (x) { dice(t('eAlgo', x.message)); } finally { cuenta(-1); b.textContent = t('hArmar'); }
}

export function prepara(cosas) {
  ({ ayuda } = cosas); $('hForma').addEventListener('submit', arma); for (const b of document.querySelectorAll('[data-elige]')) b.onclick = () => $(b.dataset.elige).click(); $('bCarpeta').hidden = !('webkitdirectory' in document.createElement('input')) || matchMedia('(pointer: coarse)').matches;
  const con = (id, f) => { $(id).onchange = e => { const l = [...e.target.files]; e.target.value = ''; if (l.length) f(l); }; }; con('fCancion', l => ponCancion(l[0])); con('fPistas', ponPistas); con('fProyecto', ponProyecto); con('fCarpeta', ponProyecto); con('fVoz', l => ponVoz(l[0])); con('fFoto', l => ponFoto(l[0])); for (const i of ['hPrograma', 'hCarta']) $(i).addEventListener('input', () => { const h = i === 'hCarta' ? 'h4' : 'h3'; $(h).classList.toggle('lleno', !!$(i).value.trim() || (h === 'h3' ? !!obra.proyecto : !!(obra.voz || obra.foto))); });
}
/** Los retratos de las cuatro, para ver cuál se va llenando. */
prepara.figuras = () => { ['cancion', 'pistas', 'taller', 'semilla'].forEach((q, i) => { const c = $('h' + (i + 1)).querySelector('.figura'), f = figuras[q]; if (!f || c.width === f.width) return; c.width = f.width; c.height = f.height; c.getContext('2d').drawImage(f, 0, 0); }); };
/** Archivos que soltaron encima: donde caigan, y si no, por lo que son. */
prepara.suelta = (l, en) => { const h = en?.closest?.('.hueco4')?.id, au = l.filter(f => AUDIO.test(f.name) || /^audio\//.test(f.type)), im = l.filter(f => /^image\//.test(f.type)); if (h === 'h3') return ponProyecto(l); if (h === 'h4') { if (au[0]) ponVoz(au[0]); if (im[0]) ponFoto(im[0]); return; } if (h === 'h2') return ponPistas(l); if (h === 'h1' || (au.length === 1 && !obra.cancion)) { if (au[0]) ponCancion(au[0]); return; } if (au.length) ponPistas(au); if (im[0]) ponFoto(im[0]); };
