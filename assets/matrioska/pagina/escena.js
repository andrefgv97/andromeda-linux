/* escena.js — la caja de laca donde viven las muñecas: luz, cámara, y cómo se abren.

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */

import * as THREE from 'three';
import { TINTAS as T, mezcla, azar, lienzo, estrella, flor, hoja, colibri, conejo, guia, raspa, rayados, Piel } from './pintura.js';
import { talla, chiquita, aguja, materiales, rayaFaja, textura, laqueado, CHICA, TOCA } from './munecas.js';

const TAU = Math.PI * 2, tope = (x, a, b) => Math.min(b, Math.max(a, x)), va = (a, b, t) => a + (b - a) * t;
export const curvas = { suave: t => t * t * (3 - 2 * t), sale: t => 1 - (1 - t) ** 3, entra: t => t * t * t, brinca: t => { const c = 1.35; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2; } };
const TOPE = { cancion: 2.22, pistas: 2.62, taller: 2.10, semilla: 1.90 };

export class Escena {
  constructor(lona, { calidad = 'medio', quieto = false, movimiento = true } = {}) {
    this.lona = lona; this.quieto = quieto; this.movimiento = movimiento; this.vuelos = new Set(); this.lista = []; this.activa = 0; this.reloj = 0; this.libre = null; this.gira = 0; this.empuje = 0; this.vaDe = 0; this.avance = 0; this.nivel = 0; this.niveles = []; this.ocupada = false; this.pide = true;
    const r = this.r = new THREE.WebGLRenderer({ canvas: lona, antialias: true, alpha: true, powerPreference: 'high-performance' }); r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.06; r.shadowMap.type = THREE.PCFShadowMap; r.setClearColor(0x0b0706, 1);
    const s = this.s = new THREE.Scene(); s.fog = new THREE.Fog(0x0b0706, 7, 15); this.camara = new THREE.PerspectiveCamera(24, 1, .1, 40); this.mira = { d: 9, x: 0, y: 1, z: 0, sube: .17, lado: 0 }; this.meta = { ...this.mira };
    this.fino = calidad; this.calidad(calidad); this.m = materiales();
    s.environment = this.cuarto(); s.environmentIntensity = .80;
    this.sol = new THREE.DirectionalLight(0xffe0b8, 2.3); this.sol.shadow.mapSize.set(1024, 1024); this.sol.shadow.bias = -.0005; this.sol.shadow.normalBias = .02; this.vela = new THREE.PointLight(0xff9a48, 9, 9, 1.8); this.filo = new THREE.DirectionalLight(0x86a8ff, .75); s.add(this.sol, this.sol.target, this.vela, this.filo);
    this.mundo = new THREE.Group(); this.espejo = new THREE.Group(); this.espejo.scale.y = -1; s.add(this.mundo, this.espejo); this.pares = [];
    this.caja(); this.polvo(); this.aguja = aguja(this.m); this.aguja.visible = false; this.mundo.add(this.aguja); this.refleja(this.aguja); this.alza = 1; this.rayo = new THREE.Raycaster();
    lona.addEventListener('webglcontextlost', e => { e.preventDefault(); this.perdida = true; this.alPerder?.(); }); lona.addEventListener('webglcontextrestored', () => { this.perdida = false; this.alVolver?.(); });
  }

  // ── Calidad y tamaño ─────────────────────────────────────────────────────────────────────────
  calidad(c) { this.c = c; this.r.shadowMap.enabled = c !== 'bajo'; if (this.sol) { this.sol.castShadow = c !== 'bajo'; this.s?.traverse(x => { if (x.material) for (const m of [x.material].flat()) m.needsUpdate = true; }); } if (this.espejo) this.espejo.visible = c !== 'bajo'; this.mide(true); }
  mide(si) {
    const w = this.lona.clientWidth || innerWidth, h = this.lona.clientHeight || innerHeight, p = Math.min(devicePixelRatio || 1, { alto: 2, medio: 1.75, bajo: 1 }[this.c]); if (!si && w === this.w && h === this.h) return;
    this.w = w; this.h = h; this.r.setPixelRatio(p); this.r.setSize(w, h, false); if (this.camara) { this.camara.aspect = w / h; this.encuadra(); } this.pide = true;
  }

  // ── El cuarto que se refleja en la laca: una ventana, una vela y un filo de luz fría ─────────
  cuarto() {
    const c = new THREE.Scene(); c.background = new THREE.Color(0x0a0605); const luz = (x, y, z, w, h, k, i, giro = 0) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(k).multiplyScalar(i), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); m.rotateZ(giro); c.add(m); return m; };
    const v = new THREE.Group(); for (let i = 0; i < 2; i++) for (let j = 0; j < 3; j++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(1.05, 1.05), new THREE.MeshBasicMaterial({ color: new THREE.Color(0xffdcae).multiplyScalar(17), side: THREE.DoubleSide })); m.position.set((i - .5) * 1.25, (j - 1) * 1.25, 0); v.add(m); } v.position.set(-4.2, 4.2, 4); v.lookAt(0, 0, 0); c.add(v);
    luz(5, 2.4, .6, .9, 4.4, 0x8fb0ff, 7); luz(.8, 5, -4, 5, 1, 0xffb070, 5); luz(0, -4, 2, 9, 9, 0x3a1c10, .9); luz(2.8, .4, 5, 1, 1, 0xff9040, 4);
    const g = new THREE.PMREMGenerator(this.r), t = g.fromScene(c, .025).texture; g.dispose(); c.traverse(x => { x.geometry?.dispose(); x.material?.dispose(); }); return t;
  }

  /** Las paredes y el piso: laca negra rayada hasta el turquesa. */
  caja() {
    const fino = { alto: 2048, medio: 1536, bajo: 1024 }[this.fino], R = 5.4, alto = 5.2, p = Array.from({ length: 30 }, (_, i) => ({ r: R, y: alto * i / 29 })), P = new Piel(p, fino, fino / 2), d = azar(64);
    const c = P.raya, e = (a, y, f, s) => P.en(c, a, y, f, s), hondo = mezcla(T.turquesa, T.noche, .42);
    const medallon = (x, r, d, u, f) => { raspa(c, c => c.arc(x, 0, r, 0, TAU), [x - r, -r, r * 2, r * 2], d, { u, largo: 30 }); c.save(); c.translate(x, 0); f(); c.strokeStyle = '#000'; c.lineWidth = .018; c.beginPath(); c.arc(0, 0, r * 1.10, 0, TAU); c.stroke(); c.fillStyle = '#000'; for (let i = 0; i < 36; i++) { const a = i * TAU / 36; c.beginPath(); c.arc(Math.cos(a) * r * 1.23, Math.sin(a) * r * 1.23, i % 2 ? .013 : .024, 0, TAU); c.fill(); } c.restore(); };
    e(0, 1.02, (c, d, u) => { const m = c => c.rect(-R * Math.PI - .01, -.36, R * TAU + .02, .72); raspa(c, m, [-R * Math.PI, -.36, R * TAU, .72], d, { u, largo: 30, junto: .7 }); c.save(); c.beginPath(); m(c); c.clip(); guia(c, -R * Math.PI, R * Math.PI, 0, .13, 14, .235, d, { hojas: 1.3 }); c.restore(); }, 70);
    for (let k = 0; k < 10; k++) e((k + .5) * TAU / 10 - Math.PI, 2.12, (c, d, u) => {
      if (k % 2) medallon(0, .56, d, u, () => conejo(c, -.02, .10, .40, k % 4 === 1 ? 1 : -1));
      else medallon(0, .56, d, u, () => { colibri(c, -.10, .04, .36, k % 4 ? 1 : -1); flor(c, k % 4 ? .36 : -.46, -.16, .15, 8, .3); hoja(c, k % 4 ? .30 : -.34, .10, k % 4 ? .9 : 2.2, .24, .4, 4); hoja(c, .10, .42, -2.7, .26, .4, 4); });
      for (const s of [-1, 1]) { rayados(() => { flor(c, s * 1.22, 0, .15, 8, .2); for (const [x, y, a] of [[1.05, .12, 2.5], [1.05, -.12, -2.5]]) hoja(c, s * x, y, s > 0 ? a : Math.PI - a, .26, .4, 4); }); }
    }, 71 + k);
    c.fillStyle = '#000'; for (let i = 0; i < 260; i++) { const y = 2.85 + d() * 2.2, a = (d() - .5) * TAU, q = .018 + .05 * d() ** 4; e(a, y, c => { c.fillStyle = '#000'; q > .036 ? estrella(c, 0, 0, q * 2.2) : (c.beginPath(), c.arc(0, 0, q * .6, 0, TAU), c.fill()); }); }
    for (const y of [.60, .635, 1.405, 1.44]) { c.fillStyle = '#000'; c.fillRect(0, P.py(y), fino, fino / 700); }
    const m = laqueado(P.hornea({ arriba: [26, 17, 15], abajo: hondo, semilla: 12, hondo: .010 }), { clearcoatRoughness: .30, clearcoat: .55, side: THREE.BackSide, envMapIntensity: .55 }); for (const t of [m.map, m.normalMap, m.roughnessMap]) { t.repeat.set(-1, 1); } m.normalScale.set(-1, 1);
    const g = new THREE.CylinderGeometry(R, R, alto, 72, 1, true); this.pared = new THREE.Mesh(g, m); this.pared.position.y = alto / 2; this.pared.rotation.y = Math.PI / 2; this.pared.receiveShadow = false; this.s.add(this.pared);
    // El piso: se ve lo que tiene encima, como en toda laca bien bruñida. El dibujo queda en medio; alrededor sigue la laca lisa
    const n = 1024, base = [30, 19, 17], lado = 4.6, px = n / lado, Q = new Piel(Array.from({ length: 12 }, (_, i) => ({ r: lado / TAU, y: lado * i / 11 })), n, n), x = Q.raya; x.translate(n / 2, n / 2);
    rayados(() => { for (let i = 0; i < 14; i++) { x.save(); x.rotate((i + .5) * TAU / 14); x.translate(0, -1.65 * px); if (i % 2) flor(x, 0, 0, .125 * px, 8, .2); else for (const [a, b, g] of [[-.02, .02, -.35], [-.02, .02, 2.75], [0, .05, .5], [0, .05, 3.6]]) hoja(x, a * px, b * px, g, .25 * px, .36, 4); x.restore(); } });
    x.strokeStyle = '#000'; for (const [r, g] of [[1.42, .012], [1.46, .006], [1.84, .012], [1.88, .006]]) { x.lineWidth = g * px; x.beginPath(); x.arc(0, 0, r * px, 0, TAU); x.stroke(); } const { color: pc, normal: nn } = Q.hornea({ arriba: base, abajo: hondo, semilla: 33, hondo: .008 });
    for (const [c, tono] of [[pc, base], [nn, [127, 127, 255]]]) { const y = c.getContext('2d'); for (let i = 0; i < 4; i++) { y.save(); y.translate(n / 2, n / 2); y.rotate(i * Math.PI / 2); const g = y.createLinearGradient(0, -n / 2 + 4, 0, -n / 2 + 74); g.addColorStop(0, `rgba(${tono},1)`); g.addColorStop(1, `rgba(${tono},0)`); y.fillStyle = g; y.fillRect(-n / 2, -n / 2, n, 74); y.restore(); } }
    const pi = new THREE.MeshPhysicalMaterial({ map: textura(pc, true), normalMap: textura(nn), normalScale: new THREE.Vector2(.25, .25), roughness: .46, clearcoat: .7, clearcoatRoughness: .22, transparent: true, envMapIntensity: .6 }), L = R * 2 + .2, rep = L / lado; for (const t of [pi.map, pi.normalMap]) { t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.repeat.set(rep, rep); t.offset.set((1 - rep) / 2, (1 - rep) / 2); }
    this.cerca = { value: 1 }; pi.onBeforeCompile = s => {              // el reflejo se desvanece conforme se aleja de lo que refleja
      s.uniforms.cerca = this.cerca; s.vertexShader = s.vertexShader.replace('void main() {', 'varying float haciaAca;\nvoid main() {').replace('#include <project_vertex>', '#include <project_vertex>\nhaciaAca = (modelMatrix * vec4(transformed, 1.0)).z;');
      s.fragmentShader = s.fragmentShader.replace('void main() {', 'varying float haciaAca; uniform float cerca;\nvoid main() {').replace('#include <opaque_fragment>', 'float visto = 1.0 - abs(dot(normalize(vViewPosition), normalize(vNormal))); diffuseColor.a = mix(mix(0.93, 0.66, smoothstep(0.35, 1.0, visto)), 0.985, smoothstep(0.5 * cerca, 3.4 * cerca, haciaAca));\n#include <opaque_fragment>');
    };
    this.piso = new THREE.Mesh(new THREE.PlaneGeometry(L, L), pi); this.piso.rotation.x = -Math.PI / 2; this.piso.receiveShadow = true; this.piso.renderOrder = 2; this.s.add(this.piso);
  }

  /** Polvo de oro que flota en la luz. */
  polvo() {
    const n = 130, g = new THREE.BufferGeometry(), d = azar(88), p = new Float32Array(n * 3); this.motas = Array.from({ length: n }, () => [d() - .5, d(), d() - .5, d() * TAU, .5 + d()]); g.setAttribute('position', new THREE.BufferAttribute(p, 3));
    const c = lienzo(32, 32), x = c.getContext('2d'), q = x.createRadialGradient(16, 16, 0, 16, 16, 16); q.addColorStop(0, 'rgba(255,236,190,1)'); q.addColorStop(.25, 'rgba(255,205,120,.7)'); q.addColorStop(1, 'rgba(255,190,90,0)'); x.fillStyle = q; x.fillRect(0, 0, 32, 32);
    this.puntos = new THREE.Points(g, new THREE.PointsMaterial({ map: textura(c, true), size: .026, transparent: true, opacity: .75, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); this.puntos.frustumCulled = false; this.puntos.renderOrder = 5; this.s.add(this.puntos);
  }

  // ── El reflejo: una copia de cabeza que sigue a la de verdad ─────────────────────────────────
  refleja(g) { const c = g.clone(true), a = [], b = []; g.traverse(x => a.push(x)); c.traverse(x => { x.castShadow = x.receiveShadow = false; b.push(x); }); this.espejo.add(c); const par = { g, c, a, b }; this.pares.push(par); return par; }
  copia() { for (const { a, b } of this.pares) for (let i = 0; i < a.length; i++) { const x = a[i], y = b[i]; y.position.copy(x.position); y.quaternion.copy(x.quaternion); y.scale.copy(x.scale); y.visible = x.visible; } }

  // ── Las muñecas ──────────────────────────────────────────────────────────────────────────────
  /** lista: [{ cual, onda, pistas: [{ tinta, que }] }], de la de afuera a la de adentro. La primera sale en cuanto está; las demás se tallan
      mientras tanto. «cada» avisa cuál quedó lista. */
  async pon(lista, cada = () => {}) {
    const turno = this.turno = (this.turno || 0) + 1, respira = () => new Promise(o => setTimeout(o)); this.esperan?.forEach(f => f()); this.esperan = []; this.total = lista.length;
    for (const [i, x] of lista.entries()) {
      const e = CHICA ** i, g = talla(x.cual, this.m, { fino: this.fino, onda: x.onda }), chicas = []; g.scale.setScalar(e); await respira();
      for (const p of (x.pistas || []).slice(0, 12)) { const c = chiquita(p, this.m, this.fino); c.visible = false; c.userData.vuelta = 0; chicas.push(c); await respira(); if (turno !== this.turno) break; }
      if (turno !== this.turno) { [g, ...chicas].forEach(q => this.quita(q)); return false; }
      if (!i) { for (const y of this.lista) [y.g, ...y.chicas].forEach(q => this.quita(q)); this.lista = []; this.vuelos.clear(); this.ocupada = this.retira = false; this.luego = null; this.activa = 0; this.bamb = this.velo = this.avance = 0; }
      this.lista.push({ ...x, g, chicas, e }); g.visible = !i; for (const q of [g, ...chicas]) { this.mundo.add(q); this.refleja(q); } if (!i) { this.acomoda(0); this.encuadra(true); } this.pide = true; cada(i); this.esperan.splice(0).forEach(f => f()); await respira();
    }
    return true;
  }
  /** Espera a que la muñeca i esté tallada. */
  async cuando(i) { const turno = this.turno; while (!this.lista[i] && turno === this.turno && i < this.total) await new Promise(o => this.esperan.push(o)); return turno === this.turno && !!this.lista[i]; }
  quita(g) { this.mundo.remove(g); const p = this.pares.find(p => p.g === g); if (p) { this.espejo.remove(p.c); this.pares.splice(this.pares.indexOf(p), 1); } const suyos = new Set(this.m.todas()); g.traverse(x => { if (!x.isMesh) return; if (!suyos.has(x.material)) { x.geometry.dispose(); for (const k of ['map', 'normalMap', 'roughnessMap']) x.material[k] && x.material[k] !== this.m.madera[k] && x.material[k].dispose(); x.material.dispose(); } else if (g.userData.cual !== 'chiquita') x.geometry.dispose(); }); }

  /** Dónde se para cada una cuando la activa es «a»: las que ya se abrieron miran desde atrás. */
  lugar(i, a) {
    if (i >= a) return [0, 0, 0]; const f = tope((this.w || 1) / (this.h || 1) / 1.5, .50, 1), t = { 1: [[-1.42, -1.5]], 2: [[-1.75, -2.35], [1.08, -1.05]], 3: [[-1.95, -3.1], [1.35, -1.85], [-.66, -.72]] }[Math.min(3, a)]; const [x, z] = t[Math.min(i, t.length - 1)]; return [x * f, 0, z];
  }
  acomoda(a) { this.lista.forEach((x, i) => { x.g.visible = i <= a; x.g.position.set(...this.lugar(i, a)); x.g.rotation.set(0, i < a ? (i % 2 ? -.35 : .35) : 0, 0); const p = x.g.userData.partes; p.arriba.position.set(0, 0, 0); p.arriba.rotation.set(0, 0, 0); p.adentro?.forEach(q => { q.visible = false; }); this.enfila(x, i === a); }); this.gira = this.empuje = 0; }

  /** Las chiquitas, en fila enfrente de la suya. */
  sitio(x, i) {
    const n = x.chicas.length, ancha = this.w / this.h > 1.05, fila = ancha ? (n <= 7 ? n : Math.ceil(n / 2)) : n <= 4 ? Math.min(n, 2 + (n > 4)) : n <= 6 ? 3 : 4, r = Math.floor(i / fila), hay = Math.min(fila, n - r * fila), k = i - r * fila - (hay - 1) / 2, e = this.chica(x); if (ancha && n <= 7) { const a = k * Math.min(.42, 2.3 / n); return [Math.sin(a) * 1.55 * x.e, 0, (Math.cos(a) * 1.55 - .12) * x.e]; }
    const filas = Math.ceil(n / fila), corre = filas > 1 ? (r % 2 ? .25 : -.25) : 0; return [(k + corre) * e * 2.05, 0, (1.06 + r * .74 * (e / x.e / .27)) * x.e];
  }
  chica(x) { const n = x.chicas.length; return x.e * (n <= 6 ? .29 : n <= 8 ? .25 : .225); }
  enfila(x, si) { x.chicas.forEach((c, i) => { c.visible = si; if (si) { c.scale.setScalar(this.chica(x)); c.position.set(...this.sitio(x, i)); c.userData.piso = c.position.clone(); c.rotation.y = Math.atan2(c.position.x, 5 * x.e) * .6 + c.userData.vuelta; } }); }

  // ── La cámara ────────────────────────────────────────────────────────────────────────────────
  /** Acomoda la cámara para que la muñeca activa quepa en lo que la interfaz deja libre. */
  encuadra(ya) {
    if (!this.lista.length || !this.w) return; const x = this.lista[this.activa], u = x.g.userData, e = x.e, alto = (TOPE[u.cual] || 2.1) * e, an = (u.ancho + .10) * e, pts = [[-an, .4 * e, 0], [an, .4 * e, 0], [0, 0, an], [0, alto, 0], [0, alto, .3 * e]]; if (x.onda && !x.chicas.length) pts.push([1.15 * e, 1.2 * e, .57 * e]);
    x.chicas.forEach((c, i) => { const [a, , b] = this.sitio(x, i), q = this.chica(x); pts.push([a - .80 * q, 0, b + .6 * q], [a + .80 * q, 0, b + .6 * q], [a, 2.1 * q, b]); });
    const L = this.libre || { x: 0, y: 0, w: this.w, h: this.h }, sube = this.meta.sube = x.chicas.length ? (this.w / this.h > 1.05 ? .27 : .36) : .165, c = new THREE.PerspectiveCamera(this.camara.fov, this.w / this.h, .1, 60), v = new THREE.Vector3(), t = new THREE.Vector3(0, alto * .5, 0); let d = 6 * e; c.clearViewOffset();
    for (let k = 0; k < 14; k++) {
      c.position.set(t.x, t.y + Math.sin(sube) * d, t.z + Math.cos(sube) * d); c.lookAt(t); c.updateMatrixWorld(true); let a = 9, b = -9, p = 9, q = -9; for (const w of pts) { v.set(...w).project(c); a = Math.min(a, v.x); b = Math.max(b, v.x); p = Math.min(p, v.y); q = Math.max(q, v.y); }
      const f = Math.max((b - a) / (2 * L.w / this.w * .93), (q - p) / (2 * L.h / this.h * .92)); const alt = Math.tan(c.fov * Math.PI / 360) * d; t.x += (a + b) / 2 * alt * c.aspect; t.y += (p + q) / 2 * alt; d *= va(1, f, .9);
    }
    Object.assign(this.meta, { d, x: t.x, y: t.y, z: t.z, cx: this.w / 2 - (L.x + L.w / 2), cy: this.h / 2 - (L.y + L.h / 2) }); if (ya) Object.assign(this.mira, this.meta); this.pide = true;
  }

  // ── Movimiento ───────────────────────────────────────────────────────────────────────────────
  vuela(seg, f, curva = curvas.suave) { if (this.quieto) seg = Math.min(seg, .001); return new Promise(ok => { this.vuelos.add({ t: 0, seg, f, curva, ok }); }); }
  espera(seg) { return this.vuela(seg, () => {}); }

  /** Va a la muñeca k, abriendo o guardando las que haya en medio. «suena» avisa cada golpecito de madera. */
  async ve(k, suena = () => {}) {
    k = tope(k, 0, this.total - 1); if (this.ocupada) { this.luego = k; return; } this.ocupada = true;
    while (this.activa !== k) { if (k > this.activa && !await this.cuando(this.activa + 1)) return; await (k > this.activa ? this.abre(suena) : this.guarda(suena)); } this.ocupada = false; if (this.luego != null) { const q = this.luego; this.luego = null; if (q !== this.activa) return this.ve(q, suena); }
  }

  async abre(suena) {
    const a = this.activa, x = this.lista[a], y = this.lista[a + 1], p = x.g.userData.partes, e = x.e, hondo = .09 * e, g0 = this.gira; this.enfila(x, false); this.retira = true;
    p.adentro.forEach(q => { q.visible = true; }); y.g.visible = true; y.g.position.set(0, hondo, 0); y.g.rotation.set(0, 0, 0); this.alAbrir?.(a + 1);
    await this.vuela(.22, t => { p.arriba.position.y = .035 * t; p.arriba.rotation.y = .10 * Math.sin(t * 9) * (1 - t); x.g.rotation.y = this.gira = g0 * (1 - t); }); suena(a, 1);
    this.meta.d *= 1.52; this.meta.sube = .36; this.meta.y += .60 * e;
    await this.vuela(.62, t => { p.arriba.position.set(-.28 * t, .035 + 1.62 * t, -.25 * t); p.arriba.rotation.z = .30 * t; p.arriba.rotation.x = -.18 * t; }, curvas.sale);
    const de = new THREE.Vector3(...x.g.position), A = new THREE.Vector3(...this.lugar(a, a + 1)), atras = this.lista.slice(0, a).map((q, i) => [q.g, q.g.position.clone(), new THREE.Vector3(...this.lugar(i, a + 1))]);
    this.activa = a + 1; const otra = this.vuela(1.25, t => { const r = curvas.suave(tope((t - .10) / .8, 0, 1)); x.g.position.lerpVectors(de, A, r); x.g.rotation.y = .35 * (a % 2 ? -1 : 1) * r; for (const [g, u, v] of atras) g.position.lerpVectors(u, v, r); if (t > .42) { const c = 1 - curvas.entra(tope((t - .42) / .5, 0, 1)); p.arriba.position.set(-.28 * c, 1.655 * c, -.25 * c); p.arriba.rotation.set(-.18 * c, 0, .30 * c); } }, t => t);
    this.espera(1.15).then(() => suena(a, .6)); this.espera(.32).then(() => this.encuadra());
    await this.vuela(.85, t => { y.g.position.set(0, hondo * (1 - t) + 1.02 * e * Math.sin(Math.PI * t ** .72) * (1 - t * .12), .34 * e * Math.sin(Math.PI * t)); y.g.rotation.x = .16 * Math.sin(Math.PI * t); }, t => t); y.g.position.set(0, 0, 0); suena(a + 1, 1);
    this.vuela(.42, t => { const s = Math.sin(t * Math.PI * 2.5) * (1 - t) * .07; y.g.scale.set(y.e * (1 + s * .6), y.e * (1 - s), y.e * (1 + s * .6)); }); this.brota(y, suena); await otra; p.adentro.forEach(q => { q.visible = false; }); y.g.scale.setScalar(y.e); this.retira = false; this.encuadra();
  }

  async guarda(suena) {
    const a = this.activa, y = this.lista[a], x = this.lista[a - 1], p = x.g.userData.partes, e = x.e, g0 = this.gira; this.retira = true; this.enfila(y, false); this.alAbrir?.(a - 1); p.adentro.forEach(q => { q.visible = true; });
    const de = x.g.position.clone(), giro = x.g.rotation.y, A = new THREE.Vector3(0, 0, 0), atras = this.lista.slice(0, a - 1).map((q, i) => [q.g, q.g.position.clone(), new THREE.Vector3(...this.lugar(i, a - 1))]); this.activa = a - 1; this.encuadra(); this.meta.d *= 1.50; this.meta.sube = .34; this.meta.y += .55 * e; suena(a - 1, .8);
    await Promise.all([this.vuela(.55, t => { p.arriba.position.set(-.28 * t, 1.66 * t, -.25 * t); p.arriba.rotation.set(-.18 * t, 0, .30 * t); y.g.rotation.y = this.gira = g0 * (1 - t); }, curvas.sale), this.vuela(.95, t => { x.g.position.lerpVectors(de, A, t); x.g.rotation.y = giro * (1 - t); for (const [g, u, v] of atras) g.position.lerpVectors(u, v, t); y.g.position.set(0, 1.12 * e * Math.sin(Math.PI * Math.min(1, t * 1.02) ** 1.3) + .09 * e * t, .55 * e * Math.sin(Math.PI * t)); })]); suena(a, .8);
    await this.vuela(.45, t => { const c = 1 - t; p.arriba.position.set(-.28 * c, 1.66 * c, -.25 * c); p.arriba.rotation.set(-.18 * c, 0, .30 * c); }, curvas.entra); suena(a - 1, 1); y.g.visible = false; p.adentro.forEach(q => { q.visible = false; }); this.gira = this.empuje = 0; this.retira = false; this.encuadra(); this.brota(x, suena);
  }

  /** Las chiquitas salen brincando de una en una. */
  brota(x, suena) {
    x.chicas.forEach((c, i) => { c.visible = false; this.espera(.06 + i * .075).then(() => { if (this.lista[this.activa] !== x) return; c.visible = true; const S = this.sitio(x, i), e = this.chica(x); c.userData.piso = null; this.vuela(.5, t => { c.position.set(S[0] * t, .72 * x.e * Math.sin(Math.PI * Math.min(1, .25 + t * .75)) * (1 - t * .2) * (t < 1 ? 1 : 0), S[2] * t); c.scale.setScalar(e * va(.35, 1, t)); c.rotation.y = Math.atan2(S[0], 5 * x.e) * .6 + c.userData.vuelta + (1 - t) * 3; }, t => t).then(() => { c.position.set(...S); c.userData.piso = c.position.clone(); suena(4 + i % 5, .35); }); }); });
  }
  /** Enseña la espalda; y si ya la enseñaba, vuelve de frente. */
  daVuelta() { if (this.ocupada) return; const a = this.gira, b = Math.round(a / TAU) * TAU + (Math.cos(a) > 0 ? Math.PI : 0); this.empuje = 0; this.vaDe = -6; this.vuela(1.3, t => { this.gira = va(a, b, t); }); this.pide = true; }
  /** Una pista que se calla, se voltea. */
  voltea(i, callada) { const x = this.lista[this.activa], c = x?.chicas[i]; if (!c || c.userData.callada === callada) return; c.userData.callada = callada; const a = c.userData.vuelta, b = callada ? Math.PI : 0; this.vuela(.45, t => { c.userData.vuelta = va(a, b, t); c.rotation.y = Math.atan2(c.position.x, 5 * x.e) * .6 + c.userData.vuelta; c.userData.salto = Math.sin(Math.PI * t) * .30; }, curvas.suave).then(() => { c.userData.salto = 0; }); }

  // ── Tocar con el dedo ────────────────────────────────────────────────────────────────────────
  /** Qué hay en ese punto de la pantalla. */
  toca(px, py) {
    if (this.ocupada) return null; const x = this.lista[this.activa]; if (!x) return null; this.rayo.setFromCamera(new THREE.Vector2(px / this.w * 2 - 1, 1 - py / this.h * 2), this.camara); const o = [x.g, ...x.chicas.filter(c => c.visible)], h = this.rayo.intersectObjects(o, true)[0]; if (!h) { const f = this.rayo.intersectObjects(this.lista.slice(0, this.activa).map(q => q.g), true)[0]; if (f) { let g = f.object; while (g.parent !== this.mundo) g = g.parent; return { que: 'atras', i: this.lista.findIndex(q => q.g === g) }; } return null; }
    let g = h.object; while (g.parent !== this.mundo) g = g.parent; const i = x.chicas.indexOf(g); if (i >= 0) return { que: 'chica', i }; let n = h.object, parte = 'cuerpo'; while (n !== x.g) { if (n.name === 'faja') parte = 'faja'; if (n === x.g.userData.partes.arriba) parte = 'cabeza'; n = n.parent; } return { que: parte };
  }
  /** Cuántos pixeles mide el radio de la muñeca activa: para que el dedo la gire a su paso. */
  get radio() { const x = this.lista[this.activa]; return x ? x.g.userData.ancho * x.e / (Math.tan(this.camara.fov * Math.PI / 360) * this.mira.d) * this.h / 2 : 100; }
  raya(k, onda) { const x = this.lista[k]; if (x) { x.onda = onda; rayaFaja(x.g, onda); this.pide = true; } }

  // ── Cada cuadro ──────────────────────────────────────────────────────────────────────────────
  cuadro(dt) {
    if (this.perdida || (!this.lista.length && this.vacia)) return false; this.vacia = !this.lista.length; dt = Math.min(dt, .05);          // mientras se talla la primera, basta un cuadro de la caja vacía
    const vivo = this.vuelos.size || this.suena || this.arrastra || (this.movimiento && !this.quieto) || this.pide; for (const v of [...this.vuelos]) { v.t += dt; const k = v.seg ? Math.min(1, v.t / v.seg) : 1; v.f(v.curva(k)); if (k >= 1) { this.vuelos.delete(v); v.ok(); } }
    const M = this.mira, D = this.meta, s = 1 - Math.exp(-dt * (this.quieto ? 60 : 4.2)); let falta = 0; for (const k of ['d', 'x', 'y', 'z', 'sube', 'cx', 'cy']) { if (D[k] == null) continue; M[k] = M[k] == null ? D[k] : va(M[k], D[k], s); falta = Math.max(falta, Math.abs(D[k] - M[k]) / (k[0] === 'c' ? 60 : 1)); }
    if (!vivo && falta < .0004) return false; this.pide = falta > .0004; if (this.movimiento && !this.quieto) this.reloj += dt; const t = this.reloj, x = this.lista[this.activa], cam = this.camara;
    // La muñeca: gira con el dedo y, si nadie la toca, vuelve a mirar al frente
    if (x) {
      const u = x.g.userData, p = u.partes, n = this.nivel; if (!this.ocupada) {
        if (!this.arrastra) { this.gira += this.empuje * dt; this.empuje *= Math.exp(-dt * 2.6); this.vaDe += dt; if (this.vaDe > 5) { const v = Math.round(this.gira / TAU) * TAU; this.gira = va(this.gira, v, 1 - Math.exp(-dt * 1.6)); } }
        const on = this.quieto ? 0 : 1; x.g.rotation.y = this.gira; if (u.cual === 'semilla') { this.velo = ((this.velo || 0) + (-(this.bamb || 0) * 30 + n * 5 * Math.sin(t * 2.6) * on) * dt) * Math.exp(-dt * .9); this.bamb = tope((this.bamb || 0) + this.velo * dt, -.30, .30); x.g.rotation.z = this.bamb; x.g.position.x = -this.bamb * .5 * x.e; p.brote.rotation.z = -this.bamb * .5 + Math.sin(t * 1.7) * .03 * on; } else { x.g.rotation.z = Math.sin(t * 2.1) * .012 * (.2 + n * 2) * on * (this.suena ? 1 : 0); p.arriba.scale.setScalar(1); x.g.scale.set(x.e * (1 - n * .006), x.e * (1 + n * .012), x.e * (1 - n * .006)); }
      }
      if (p.faja && x.onda) { p.faja.material.userData.va.value = this.avance; p.faja.rotation.y = -(this.avance - .5) * TAU + TOCA - x.g.rotation.y; }
      x.chicas.forEach((c, i) => { const P = c.userData.piso; if (!P || !c.visible) return; const l = this.niveles[i] || 0, e = this.chica(x); c.userData.l = Math.max(l, (c.userData.l || 0) - dt * 3.2); const h = (c.userData.salto || 0) + c.userData.l * .34; c.position.y = P.y + h * e; c.scale.set(e * (1 + h * .05), e * (1 + h * .10), e * (1 + h * .05)); c.rotation.z = Math.sin(t * 5 + i * 1.7) * .05 * c.userData.l; });
      // La aguja va con la activa, se levanta en las pausas y se quita de en medio al abrir
      const ag = this.aguja, br = ag.userData.brazo, meta = this.retira || !x.onda || x.chicas.length ? 1 : 0; this.fuera = va(this.fuera ?? 1, meta, 1 - Math.exp(-dt * (this.quieto ? 60 : 5))); this.alza = va(this.alza, this.suena || this.arrastra === 'faja' ? 0 : 1, 1 - Math.exp(-dt * (this.quieto ? 60 : 7))); ag.visible = this.fuera < .98 && !!p.faja; if (ag.visible) { ag.scale.setScalar(x.e); ag.position.set(this.fuera * 1.9 * x.e, 0, this.fuera * .4 * x.e); br.rotation.y = this.alza * .085 + this.fuera * .8; br.rotation.z = -this.alza * .030 + (this.suena ? Math.sin(t * 21) * .0010 * (1 + n * 6) : 0); br.rotation.x = Math.sin(t * 1.3) * .006; }
    }
    // Luces: la ventana casi no se mueve; la vela, siempre
    const e = x ? x.e : 1; this.sol.position.set(-2.5 * e + Math.sin(t * .22) * .25 * e, 4.3 * e, 3.4 * e); this.sol.target.position.set(0, .5 * e, 0); Object.assign(this.sol.shadow.camera, { left: -2.3 * e, right: 2.3 * e, top: 2.6 * e, bottom: -1.9 * e, near: .5 * e, far: 11 * e }); this.sol.shadow.camera.updateProjectionMatrix(); this.sol.shadow.normalBias = .02 * e;
    this.vela.position.set(3.4 * e, 2.1 * e, 1.7 * e); this.cerca.value = e; this.vela.intensity = 8.5 * e * e * (1 + .10 * Math.sin(t * 7.3) + .07 * Math.sin(t * 12.7 + 1) + .5 * this.nivel); this.vela.distance = 10 * e + 3; this.filo.position.set(3 * e, 2.2 * e, -2.2 * e); this.s.environmentRotation.y = Math.sin(t * .17) * .10;
    const q = this.puntos.geometry.attributes.position, W = Math.max(1.1, this.w / this.h) * 2.6 * e; for (let i = 0; i < this.motas.length; i++) { const [a, b, c, f, v] = this.motas[i]; q.setXYZ(i, a * W + Math.sin(t * .13 * v + f) * .25 * e, ((b + t * .012 * v) % 1) * 2.7 * e, c * 2.4 * e + .4 * e + Math.cos(t * .11 * v + f) * .2 * e); } q.needsUpdate = true; this.puntos.material.size = .030 * e; this.puntos.visible = this.movimiento && !this.quieto; this.puntos.material.opacity = .55 + .35 * this.nivel;
    // Y la cámara
    const sube = M.sube, lad = this.movimiento && !this.quieto ? Math.sin(t * .12) * .035 : 0; cam.position.set(M.x + Math.sin(lad) * M.d, M.y + Math.sin(sube) * M.d, M.z + Math.cos(sube) * Math.cos(lad) * M.d); cam.near = Math.max(.02, M.d * .12); cam.far = M.d + 14; cam.lookAt(M.x, M.y, M.z); this.s.fog.near = M.d + 1.5; this.s.fog.far = M.d + 9; cam.setViewOffset(this.w, this.h, M.cx || 0, M.cy || 0, this.w, this.h); cam.updateProjectionMatrix();
    this.copia(); this.r.render(this.s, cam); return true;
  }

  /** Un retrato de cada una, con el fondo transparente, para usarlo en la interfaz. */
  retratos(grupos, alto = 128) {
    if (!grupos.length) return []; const s = new THREE.Scene(), l = new THREE.DirectionalLight(0xfff0dc, 2.6), r = this.r, p = r.getPixelRatio(), sombra = r.shadowMap.enabled, f = []; l.position.set(-2, 3, 4); s.add(l); s.environment = this.s.environment; r.shadowMap.enabled = false; r.setPixelRatio(1);
    for (const g of grupos) {
      const u = g.userData, h = (TOPE[u.cual] || 2.1) + .05, w = u.ancho * 2 + (u.cual === 'cancion' ? .06 : .02), W = Math.round(alto * w / h), c = new THREE.PerspectiveCamera(20, W / alto, .1, 30), d = h / 2 / Math.tan(Math.PI / 18) + .8; c.position.set(0, h * .5 + d * .10, d); c.lookAt(0, h * .488, 0); c.updateProjectionMatrix(); r.setSize(W, alto, false); r.setClearColor(0, 0);
      const k = g.clone(true); k.visible = true; k.position.set(0, 0, 0); k.rotation.set(0, u.cual === 'chiquita' ? .10 : 0, 0); k.scale.setScalar(1); const a = u.partes?.arriba && k.children[1]; if (a) { a.position.set(0, 0, 0); a.rotation.set(0, 0, 0); } s.add(k); r.render(s, c); const q = lienzo(W, alto); q.getContext('2d').drawImage(r.domElement, 0, 0); f.push(q); s.remove(k);
    }
    r.setClearColor(0x0b0706, 1); r.shadowMap.enabled = sombra; r.setPixelRatio(p); r.setSize(this.w, this.h, false); this.pide = true; return f;
  }
}
