/* sonido.js — toca una muñeca sin cargarla toda: pide el audio de dos en dos segundos y lo va acomodando.

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */

const ADELANTO = 7, MECHA = .05;                               // segundos listos por delante de lo que se oye, y lo que tarda en arrancar

/** El que hace lo pesado: un Worker, o la misma página si el navegador no lo deja. */
export class Ayudante {
  constructor(base) { this.base = base; this.espera = new Map(); this.n = 0; try { this.w = new Worker(new URL('trabajador.js', base)); this.w.onmessage = e => { const { id, r, va, falla } = e.data, p = this.espera.get(id); if (!p) return; if (va != null) return p.avisa?.(va); this.espera.delete(id); falla ? p.no(new Error(falla)) : p.ok(r); }; this.w.onerror = e => { e.preventDefault?.(); this.enCasa(); }; } catch { this.enCasa(); } }
  enCasa() { if (this.casa) return; this.w = null; this.casa = (async () => { for (const f of ['flac.js', 'matrioska.js', 'archivos.js', 'trabajador.js']) await new Promise((ok, no) => { const s = document.createElement('script'); s.src = new URL(f, this.base); s.onload = ok; s.onerror = no; document.head.append(s); }); })(); for (const [id, p] of this.espera) { this.espera.delete(id); this.pide(p.que, p.datos, p.avisa).then(p.ok, p.no); } }
  pide(que, datos = {}, avisa, pasa = []) { if (this.casa) return this.casa.then(() => self.TrabajoMatrioska(que, datos, avisa)).then(([r]) => r); return new Promise((ok, no) => { const id = ++this.n; this.espera.set(id, { ok, no, avisa, que, datos }); this.w.postMessage({ id, que, datos }, pasa); }); }
}

export class Sonido {
  constructor(ayudante) { this.a = ayudante; this.sonando = false; this.en = 0; this.volumen = 1; this.pistas = []; this.nodos = new Set(); this.turno = 0; this.cambia = () => {}; this.acaba = () => {}; }

  /** El navegador solo deja hacer ruido después de un toque: esto se llama desde ahí. */
  despierta(hz) {
    if (!this.c || (hz && this.c.sampleRate !== hz && !this.sonando)) { this.c?.close?.(); const K = self.AudioContext || self.webkitAudioContext; try { this.c = new K({ sampleRate: hz || 48000, latencyHint: 'playback' }); } catch { this.c = new K(); } this.salida = this.c.createGain(); this.salida.gain.value = this.volumen; 
      // La canción sale tal cual. Las pistas sueltas pueden sumar más de lo que cabe: esas pasan por un tope, que además sube .86 dB y hay que quitárselos
      const l = this.tope = this.c.createDynamicsCompressor(), q = this.c.createGain(); l.threshold.value = -1.5; l.knee.value = 0; l.ratio.value = 20; l.attack.value = .002; l.release.value = .08; q.gain.value = 10 ** (-.855 / 20); l.connect(q).connect(this.c.destination); this.oye = this.mide(this.salida); try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch { /* solo existe en Safari */ } this.canales(); }
    if (this.c.state !== 'running') this.c.resume(); return this.c;
  }
  mide(nodo) { const a = this.c.createAnalyser(); a.fftSize = 1024; a.smoothingTimeConstant = 0; nodo.connect(a); return { a, b: new Float32Array(a.fftSize) }; }

  /** Pone en la aguja una muñeca: { i, largo, racimos, pistas: [{ numero, hz }] }. Si es la misma canción, sigue donde iba, sin cortarse. */
  async pon(m, { sigue = false, en = 0 } = {}) {
    const vez = this.vez = (this.vez || 0) + 1; if (this.sonando && sigue && m) { m = { ...m, listos: new Map() }; for (const t of [.15, .75]) { const k = this.racimoEn(m, this.ahora + t); if (!m.listos.has(k)) m.listos.set(k, await this.trae(m, k)); if (vez !== this.vez) return; } }
    const iba = this.sonando && !!m && sigue, t = sigue ? this.ahora : en; this.turno++; iba ? this.calla(.015, MECHA) : this.calla(.08); this.m = m; this.sonando = false; this.en = m ? Math.max(0, Math.min(t + (iba ? MECHA : 0), m.largo - .02)) : 0; this.pistas = (m?.pistas || []).map(p => ({ ...p, callada: false, sola: false, vol: 1 })); this.canales(); this.deCorrido = iba; iba ? this.toca() : this.cambia();
  }
  /** En qué racimo cae ese segundo. Si apenas empezó, lo primero que suena todavía viene en el de antes. */
  racimoEn(m, t) { let k = 0; while (k + 1 < m.racimos.length && m.racimos[k + 1] <= t + 1e-6) k++; return k && t - m.racimos[k] < .1 ? k - 1 : k; }
  trae(m, k) { const r = m.listos?.get(k); if (r) { m.listos.delete(k); return r; } return this.a.pide('racimo', { i: m.i, k, pistas: m.pistas.map(p => p.numero) }).catch(x => { this.falla?.(x); return null; }); }
  canales() { if (!this.c) return; this.salida.disconnect(); this.salida.connect(this.oye.a); this.salida.connect(this.pistas.length > 1 ? this.tope : this.c.destination); for (const p of this.pistas) { p.g = this.c.createGain(); p.g.gain.value = this.deja(p); p.g.connect(this.salida); p.oye = this.mide(p.g); } }
  deja(p) { const solas = this.pistas.some(q => q.sola); return (solas ? p.sola : !p.callada) ? p.vol : 0; }
  suenaPista(i) { const p = this.pistas[i]; return !!p && this.deja(p) > 0; }
  ajusta() { if (this.c) for (const p of this.pistas) { p.g.gain.cancelScheduledValues(0); p.g.gain.setTargetAtTime(this.deja(p), this.c.currentTime, .018); } }

  get ahora() { if (!this.sonando || this.cero == null) return this.en; return Math.max(0, Math.min(this.m?.largo ?? 0, this.c.currentTime - this.cero)); }

  toca() {
    if (!this.m || !this.m.racimos.length) return; this.despierta(this.m.pistas[0].hz); if (this.en >= this.m.largo - .03) this.en = 0; this.sonando = true; this.cero = null; this.surte(++this.turno, this.en); this.cambia();
  }
  async surte(turno, desde) {
    const m = this.m, c = this.c, hz = c.sampleRate, n = m.racimos.length, juntos = []; let k = this.racimoEn(m, desde), lleno = desde; const fin = r => { for (const q in r) lleno = Math.max(lleno, r[q].t + r[q].canales[0].length / (m.pistas.find(p => p.numero === +q)?.hz || hz)); };
    // Hasta que hay medio segundo junto se echa a andar el reloj: así no se corta apenas empezando
    while (k < n && lleno - desde < .5) { const r = await this.trae(m, k++); if (turno !== this.turno) return; if (!r) break; juntos.push(r); fin(r); } this.cero = Math.ceil((c.currentTime + MECHA) * hz) / hz - desde; if (desde > .01 && !this.deCorrido) for (const p of this.pistas) { const t = this.cero + desde; p.g.gain.setValueAtTime(0, t); p.g.gain.linearRampToValueAtTime(this.deja(p), t + .006); } this.deCorrido = false;          // a media canción, entra suavecito
    for (const r of juntos) this.acomoda(r, desde);
    while (turno === this.turno && k < n) {
      if (lleno - this.ahora > ADELANTO) { await new Promise(o => setTimeout(o, 160)); continue; } const r = await this.trae(m, k++); if (turno !== this.turno) return; if (!r) break; const t = lleno; fin(r);
      const tarde = c.currentTime + .02 - (this.cero + t); if (tarde > 0) this.cero += Math.ceil(tarde * hz) / hz; this.acomoda(r, desde);          // teléfono lento: se corre el reloj, en vez de tronar
    }
    while (turno === this.turno && this.sonando) { if (this.ahora >= m.largo - .01) { this.calla(0); this.en = 0; this.sonando = false; this.cambia(); this.acaba(); return; } await new Promise(o => setTimeout(o, 60)); }
  }
  /** Cada pedazo, a su hora exacta. */
  acomoda(r, desde) {
    const c = this.c; for (const p of this.pistas) { const x = r[p.numero]; if (!x) continue; const n = x.canales[0].length, salta = Math.max(0, desde - x.t); if (salta >= n / p.hz) continue; const b = c.createBuffer(x.canales.length, n, p.hz), s = c.createBufferSource(); x.canales.forEach((d, i) => b.copyToChannel(d, i)); s.buffer = b; s.connect(p.g); s.start(this.cero + x.t + salta, salta); this.nodos.add(s); s.onended = () => { this.nodos.delete(s); s.disconnect(); }; }
  }
  /** Quita lo que ya estaba acomodado, bajándolo tantito antes para que no truene. «tras»: dentro de cuánto. */
  calla(baja = .03, tras = 0) { if (!this.c) return; const t = this.c.currentTime + tras; for (const p of this.pistas) if (p.g) { const g = p.g; g.gain.cancelScheduledValues(t); g.gain.setTargetAtTime(0, t, Math.max(.004, baja / 3)); setTimeout(() => g.disconnect(), 400 + (baja + tras) * 1000); } const n = [...this.nodos]; this.nodos.clear(); for (const s of n) try { s.stop(t + baja + .02); } catch { /* ya había acabado */ } }
  pausa() { if (!this.sonando) return; this.en = this.ahora; this.sonando = false; this.turno++; this.calla(.05); this.canales(); this.cambia(); }
  salta(t) { t = Math.max(0, Math.min((this.m?.largo ?? 0) - .02, t)); if (this.sonando) { this.turno++; this.calla(.03); this.canales(); this.en = t; this.sonando = false; this.toca(); } else { this.en = t; this.cambia(); } }

  /** Qué tan fuerte va, de 0 a 1: toda la canción (−1) o una pista. */
  nivel(i = -1) { const o = i < 0 ? this.oye : this.pistas[i]?.oye; if (!o || !this.sonando) return 0; o.a.getFloatTimeDomainData(o.b); let s = 0; for (let k = 0; k < o.b.length; k += 2) s += o.b[k] * o.b[k]; const db = 10 * Math.log10(s / (o.b.length / 2) + 1e-9); return Math.max(0, Math.min(1, (db + 42) / 34)); }

  /** Un golpecito de madera. Entre más chica la muñeca, más agudo. */
  toc(chica = 0, fuerza = 1) {
    if (!this.c || this.c.state !== 'running') return; const c = this.c, hz = c.sampleRate, f = 1.20 ** chica * 150, k = Math.round(f); this.tocs ||= new Map(); let b = this.tocs.get(k); if (!b) { b = c.createBuffer(1, hz * .3 | 0, hz); const x = b.getChannelData(0); for (const [h, d, a] of [[1, .050, 1], [1.62, .036, .7], [2.91, .022, .5], [4.62, .012, .35], [8.2, .006, .25]]) for (let i = 0; i < x.length; i++) x[i] += .30 * a * Math.sin(6.2832 * h * f * i / hz) * Math.exp(-i / hz / d) * Math.min(1, i / 14); this.tocs.set(k, b); }
    const s = c.createBufferSource(), g = c.createGain(); s.buffer = b; g.gain.value = .55 * fuerza; s.connect(g).connect(this.salida); s.start();
  }
}
