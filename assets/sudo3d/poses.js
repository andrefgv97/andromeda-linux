/* Los movimientos de Sudo, escritos como funciones del tiempo.
   Las usa la página (Sudo vivo) y también Blender: volcar.mjs las guarda cuadro por cuadro
   para los retratos y para Sudo.glb. Así los dos se mueven igual.

   Los giros van en grados alrededor de los ejes del mundo con Sudo en su posición de fábrica
   (aletas abiertas, viendo hacia -Y; su izquierda es +X; arriba, +Z). */

export const HUESOS = [
  // nombre, papá, dónde empieza, dónde acaba
  ['raiz', null, [0, 0, 0], [0, .12, 0]],
  ['cuerpo', 'raiz', [0, .03, .08], [0, .03, .30]],
  ['torso', 'cuerpo', [0, .03, .30], [0, .01, .46]],
  ['pecho', 'torso', [0, .01, .46], [0, 0, .58]],
  ['cabeza', 'pecho', [0, 0, .58], [0, -.02, .86]],
  ['cresta', 'cabeza', [0, -.045, .880], [0, -.060, .950]],
  ['pico', 'cabeza', [0, -.165, .641], [0, -.270, .613]],
  ['cola', 'cuerpo', [0, .205, .150], [0, .290, .100]],
  ['aleta.L', 'pecho', [.20, .012, .50], [.36, .012, .50]],
  ['punta.L', 'aleta.L', [.36, .012, .50], [.50, .010, .492]],
  ['pierna.L', 'cuerpo', [.128, .036, .15], [.137, .034, .055]],
  ['pie.L', 'pierna.L', [.137, .034, .055], [.150, -.10, .012]],
  ['aleta.R', 'pecho', [-.20, .012, .50], [-.36, .012, .50]],
  ['punta.R', 'aleta.R', [-.36, .012, .50], [-.50, .010, .492]],
  ['pierna.R', 'cuerpo', [-.128, .036, .15], [-.137, .034, .055]],
  ['pie.R', 'pierna.R', [-.137, .034, .055], [-.150, -.10, .012]],
];

const X = [1, 0, 0], Y = [0, 1, 0], Z = [0, 0, 1], P2 = 2 * Math.PI, S = Math.sin, C = Math.cos;
export const suave = t => { t = Math.min(1, Math.max(0, t)); return t * t * (3 - 2 * t); };
export const tramo = (f, a, b) => b > a ? suave((f - a) / (b - a)) : +(f >= b);
const mix = (a, b, t) => a + (b - a) * t;
const LADOS = [['L', 1], ['R', -1]];

const porEje = (e, g) => { const h = g * Math.PI / 360, s = S(h); return [e[0] * s, e[1] * s, e[2] * s, C(h)]; };
export const mult = (a, b) => [
  a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1],
  a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
  a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3],
  a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];

export class Pose {
  constructor() { this.q = {}; this.t = {}; this.s = {}; this.c = { abre: 0, cierra: [0, 0], sonrie: [0, 0], ceja: 0, mira: [0, 0], pupila: 1 }; }
  gira(h, eje, g) { this.q[h] = mult(porEje(eje, g), this.q[h] || [0, 0, 0, 1]); return this; }
  /* abajo: grados bajo la horizontal (negativo, arriba); adelante: hacia la cara; punta: cuánto se
     dobla hacia abajo; giro: torcer la aleta sobre su eje; mano: doblar la punta hacia adelante. */
  aleta(l, abajo, { adelante = 0, punta = 0, giro = 0, mano = 0 } = {}) {
    const s = l === 'L' ? 1 : -1, a = 'aleta.' + l, p = 'punta.' + l; if (abajo < -Pose.tope) { adelante = Math.max(adelante * .3, -4); abajo = -Pose.tope - (-Pose.tope - abajo) * .12; }
    this.gira(a, [s, 0, 0], giro); this.gira(a, Y, s * abajo); this.gira(a, Z, -s * adelante);
    this.gira(p, Y, s * punta); if (mano) this.gira(p, Z, -s * mano); return this;
  }
  mueve(h, d) { const a = this.t[h] || [0, 0, 0]; this.t[h] = [a[0] + d[0], a[1] + d[1], a[2] + d[2]]; return this; }
  /* Estira a lo largo y adelgaza a lo ancho, para conservar el volumen. */
  estira(h, alto, ancho = 1 / Math.sqrt(alto)) { this.s[h] = [ancho, ancho, alto]; return this; }
}

/* Hasta dónde puede levantar las aletas: con el casco puesto, menos, para no atravesar el cristal. */
Pose.tope = 90;

/* ---------- Los movimientos ----------
   Cada uno recibe t en segundos y devuelve una Pose. `dura` es lo que tarda; `ciclo`, si se repite. */
export const MOV = {
  reposo: { dura: 4.8, ciclo: true, f(t) {
    const p = new Pose(), w = P2 * t / 2.4, r = S(w);
    p.estira('torso', 1 + .02 * r, 1 - .008 * r).gira('pecho', X, -2 * r).gira('cuerpo', Y, 1.6 * S(w / 2 + .5));
    p.gira('cabeza', Y, 2.6 * S(w / 2 + 1.2)).gira('cabeza', Z, 5 * S(w / 2 + .3)).gira('cabeza', X, 1.6 * S(w));
    p.gira('cresta', X, -7 * S(w + .2)).gira('cresta', Y, 5 * S(w + 1.7)).gira('cola', Z, 7 * S(w * 1.5));
    for (const [l, s] of LADOS) p.aleta(l, 62 + 3.5 * S(w + (s > 0 ? 0 : .9)), { punta: 9 + 4 * S(w + .7), adelante: 4 });
    p.c.abre = .17 + .03 * r; return p; } },

  caminar: { dura: 32 / 30, ciclo: true, f(t) {
    const p = new Pose(), w = P2 * t / (32 / 30), s = S(w), lean = 9 * s;
    p.gira('cuerpo', Y, lean).gira('cuerpo', Z, 5 * C(w)).mueve('raiz', [0, 0, .14 * S(Math.abs(lean) * Math.PI / 180)]);
    p.gira('cabeza', Y, -6 * s).gira('cabeza', X, 2.5 * C(2 * w)).gira('cresta', X, -8 * S(2 * w + .6)).gira('cola', Z, 12 * s);
    for (const [l, g] of LADOS) {
      const alto = Math.max(0, -g * s);
      p.gira('pierna.' + l, Y, -lean * .4).gira('pierna.' + l, X, -16 * alto).gira('pie.' + l, Y, -lean * .6).gira('pie.' + l, X, 10 * alto);
      p.aleta(l, 42 - g * 10 * s, { adelante: 6 * C(w) * g, punta: 12 });
    }
    return p; } },

  saludo: { dura: 2.6, ciclo: false, f(t) {
    const p = new Pose(), f = t * 30, n = 78, sube = tramo(f, 0, 12) * (1 - tramo(f, n - 16, n - 2)), ola = f >= 12 && f <= n - 16 ? S(P2 * (f - 12) / 14) : 0;
    p.aleta('L', 62, { punta: 9, adelante: 4 });
    p.aleta('R', mix(62, -52, sube) + 16 * ola * sube, { adelante: mix(4, 26, sube), punta: mix(9, 14, sube) + 20 * ola * sube, giro: -25 * sube });
    p.gira('cuerpo', Y, -4 * sube).gira('cabeza', Y, -7 * sube + 2 * ola * sube).gira('cabeza', Z, -8 * sube).gira('cabeza', X, 4 * sube);
    p.gira('cresta', X, -10 * S(P2 * f / 14 + .5) * sube).gira('cola', Z, 14 * S(P2 * f / 10) * sube);
    if (f >= 4 && f <= 14) p.mueve('raiz', [0, 0, .035 * S(Math.PI * (f - 4) / 10)]);
    p.c.abre = .55 * sube * (.6 + .4 * Math.abs(ola)); p.c.sonrie = [.5 * sube, .5 * sube]; return p; } },

  saltar: { dura: 1.6, ciclo: false, f(t) {
    const p = new Pose(), f = t * 30, agacha = tramo(f, 0, 9) * (1 - tramo(f, 9, 13)), u = (f - 12) / 20;
    const alto = f >= 12 && f <= 32 ? 4 * u * (1 - u) * .3 : 0, cae = tramo(f, 31, 34) * (1 - tramo(f, 34, 42));
    p.mueve('raiz', [0, 0, alto - .045 * agacha - .035 * cae]);
    p.estira('cuerpo', 1 - .12 * agacha + .12 * tramo(f, 11, 14) * (1 - tramo(f, 16, 24)) - .10 * cae);
    const arriba = tramo(f, 11, 15) * (1 - tramo(f, 30, 38)), ale = f >= 15 && f <= 30 ? S(P2 * (f - 15) / 6) : 0, aire = tramo(f, 13, 18) * (1 - tramo(f, 28, 32));
    for (const [l] of LADOS) {
      p.aleta(l, mix(mix(62, 78, agacha), -55 + 12 * ale, arriba), { adelante: 4 - 14 * agacha, punta: 9 + 10 * arriba });
      p.gira('pie.' + l, X, 22 * aire).gira('pierna.' + l, X, 8 * aire);
    }
    p.gira('cabeza', X, 10 * arriba - 8 * cae).gira('cresta', X, -18 * S(P2 * f / 12) * (arriba + cae)).gira('cola', X, 16 * arriba);
    p.c.abre = .8 * arriba; p.c.sonrie = [.42 * arriba, .42 * arriba]; return p; } },

  /* Cae, se aplasta un poquito y se recompone. */
  aterriza: { dura: .55, ciclo: false, f(t) {
    const p = new Pose(), k = Math.exp(-t * 9) * C(t * 17), a = Math.max(0, 1 - t / .4);
    p.estira('cuerpo', 1 - .17 * k).mueve('raiz', [0, 0, -.030 * Math.max(0, k)]).gira('cabeza', X, 11 * k).gira('cresta', X, -22 * k).gira('cola', X, 14 * k);
    for (const [l] of LADOS) p.aleta(l, 62 - 78 * a * a, { adelante: 4, punta: 9 + 12 * k }).gira('pierna.' + l, X, -6 * Math.max(0, k));
    return p; } },

  bailar: { dura: 2, ciclo: true, f(t) {
    // Dos segundos son cuatro tiempos a 120 por minuto; la página lo acelera al tempo de la canción.
    const p = new Pose(), g = P2 * t * 2, m = P2 * t, reb = (1 - C(g)) / 2;
    p.mueve('raiz', [0, 0, -.028 * reb]).estira('cuerpo', 1 - .06 * reb).gira('cuerpo', Y, 8 * S(m)).gira('cuerpo', Z, 7 * S(m + .8));
    p.gira('cabeza', X, 7 * S(g)).gira('cabeza', Y, -5 * S(m)).gira('cresta', X, -14 * S(g + .9)).gira('cola', Z, 22 * S(m * 2));
    for (const [l, s] of LADOS) {
      const sube = Math.max(0, s * S(m)), pisa = Math.max(0, -s * S(m));
      p.aleta(l, 58 - 95 * sube, { adelante: 4 + 10 * sube, punta: 9 + 25 * sube * (.5 + .5 * S(g * 2)) });
      p.gira('pierna.' + l, X, -10 * pisa).gira('pie.' + l, X, 8 * pisa);
    }
    p.c.sonrie = [.4, .4]; p.c.abre = .25 * reb; return p; } },

  volar: { dura: 32 / 30, ciclo: true, f(t) {
    const p = new Pose(), f = t * 30, ale = S(P2 * f / 8);
    p.mueve('raiz', [0, 0, .35 + .03 * S(P2 * f / 16)]).gira('cuerpo', X, 8).gira('cabeza', X, -6);
    for (const [l] of LADOS) p.aleta(l, -10 + 45 * ale, { adelante: 6, punta: 10 - 25 * ale }).gira('pie.' + l, X, 30).gira('pierna.' + l, X, 12);
    p.gira('cresta', X, -12 * S(P2 * f / 8 + 1.2)).gira('cola', X, 10); return p; } },

  /* Aletear sin subir: cuando lo cargas o va cayendo, quien lo mueve es la página. */
  aletear: { dura: 16 / 30, ciclo: true, f(t) {
    const p = new Pose(), f = t * 30, w = P2 * f / 8, ale = S(w);
    p.mueve('raiz', [0, 0, .012 * S(w + 1.5)]).gira('cuerpo', X, 6).gira('cuerpo', Y, 2.5 * S(w / 2)).gira('cabeza', X, -7);
    for (const [l, s] of LADOS) p.aleta(l, -14 + 46 * ale, { adelante: 6, punta: 10 - 25 * ale }).gira('pie.' + l, X, 30 + 14 * S(w + s)).gira('pierna.' + l, X, 12 + 9 * S(w / 2 * 2 + s * 1.5));
    p.gira('cresta', X, -12 * S(w + 1.2)).gira('cola', X, 10); p.c.abre = .45; p.c.pupila = .8; return p; } },

  despegue: { dura: 3, ciclo: false, f(t, { sube: cuanto = 1 } = {}) {
    const p = new Pose(), f = t * 30, n = 90, agacha = tramo(f, 0, 12) * (1 - tramo(f, 12, 16)), sube = Math.max(0, (f - 14) / (n - 14));
    p.mueve('raiz', [0, 0, cuanto * (1.8 * sube ** 1.6 + .1 * tramo(f, 14, 22)) - .05 * agacha]); // con `sube: 0`, quien lo sube es la página
    p.estira('cuerpo', 1 - .12 * agacha + .08 * tramo(f, 14, 18) * (1 - tramo(f, 18, 26)));
    const ale = f >= 16 ? S(P2 * (f - 16) / 7) : 0, v = tramo(f, 14, 20);
    for (const [l] of LADOS) p.aleta(l, mix(mix(62, 80, agacha), -10 + 45 * ale, v), { adelante: 4 + 2 * v, punta: mix(9, 10 - 25 * ale, v) }).gira('pie.' + l, X, 30 * v).gira('pierna.' + l, X, 12 * v);
    p.gira('cuerpo', X, 8 * v).gira('cabeza', X, -10 * v + 6 * agacha).gira('cresta', X, -14 * S(P2 * f / 7 + 1.2) * v);
    p.c.abre = .7 * v; p.c.sonrie = [.6 * v, .6 * v]; return p; } },

  /* Con la mochila cohete: sube derecho, con las aletas pegadas y los pies colgando. */
  cohete: { dura: 2, ciclo: true, f(t) {
    const p = new Pose(), w = P2 * t / 2, v = S(P2 * t * 9) * .6;
    p.mueve('raiz', [.004 * S(w * 7), 0, .10 + .025 * S(w)]).gira('cuerpo', X, 5 + 2 * S(w + .6)).gira('cuerpo', Y, 2.5 * S(w)).gira('cabeza', X, -5 + 1.5 * S(w));
    for (const [l, s] of LADOS) p.aleta(l, 40 + 5 * S(w + s) + v, { adelante: -8, punta: -8 + 6 * S(w + 1.4) + v }).gira('pie.' + l, X, 26 + 4 * S(w + s)).gira('pierna.' + l, X, 10);
    p.gira('cresta', X, 16 + 5 * S(P2 * t * 5)).gira('cola', X, 12); p.c.sonrie = [.5, .5]; p.c.abre = .3; return p; } },

  /* Se tapa los ojos mientras escribes la contraseña. Con `asoma` de 0 a 1 espía por un ladito. */
  tapaojos: { dura: 4, ciclo: true, f(t, { asoma = 0 } = {}) {
    const p = new Pose(), w = P2 * t / 4;
    for (const [l, s] of LADOS) p.mueve('aleta.' + l, [-.030 * s * (1 - (s > 0 ? asoma : 0)), -.030, .034]).aleta(l, -36 + 1.2 * S(w) + (s > 0 ? 26 * asoma : 0), { adelante: 90, punta: -30 + (s > 0 ? 14 * asoma : 0), mano: 66 - (s > 0 ? 20 * asoma : 0) });
    p.gira('cabeza', X, 13 + 1.2 * S(w)).gira('cabeza', Z, -5 * asoma).gira('cuerpo', X, 2).gira('cresta', X, -8 * S(w)).gira('cola', Z, 6 * S(w * 2));
    p.c.cierra = [1 - asoma, 1]; p.c.sonrie = [.2, .4]; return p; } },

  /* Guardián: pecho inflado, aletas en la cintura. */
  heroe: { dura: 4.8, ciclo: true, f(t) {
    const p = new Pose(), w = P2 * t / 2.4, r = S(w);
    p.estira('torso', 1.03 + .015 * r, 1.03).gira('pecho', X, -7 - 1.6 * r).gira('cabeza', X, 4 + 1.2 * r).gira('cabeza', Z, 5 * S(w / 2));
    for (const [l] of LADOS) p.aleta(l, 38 + 1.5 * r, { adelante: -10, punta: 74, mano: 34, giro: 10 });
    p.gira('cresta', X, 6 + 6 * S(w * 1.5)); p.c.ceja = .8; return p; } },

  /* DJ: una aleta sobre el disco, rayando; la otra en el audífono. */
  mezclar: { dura: 2, ciclo: true, f(t) {
    const p = new Pose(), g = P2 * t * 2, m = P2 * t, reb = (1 - C(g)) / 2, raya = S(g * 2) * (S(m) > 0 ? 1 : .25);
    p.mueve('raiz', [0, 0, -.018 * reb]).estira('cuerpo', 1 - .035 * reb).gira('cuerpo', Y, 4 * S(m)).gira('cabeza', X, 5 + 7 * S(g)).gira('cabeza', Y, 8 + 3 * S(m)).gira('cabeza', Z, 8);
    p.aleta('R', 26 + 3 * raya, { adelante: 58 + 9 * raya, punta: 10, mano: 16 }).aleta('L', -44 + 2 * S(g), { adelante: 34, punta: -26, mano: 60 });
    p.gira('cresta', X, -12 * S(g + .9)).gira('cola', Z, 16 * S(g)); p.c.sonrie = [.55, .85]; p.c.abre = .15 * reb; return p; } },

  /* Presume: hace girar el disco en la punta de la aleta, como un balón. */
  presumir: { dura: 2, ciclo: true, f(t) {
    const p = new Pose(), g = P2 * t * 2, m = P2 * t, reb = (1 - C(g)) / 2;
    p.mueve('raiz', [0, 0, -.014 * reb]).estira('cuerpo', 1 - .03 * reb).gira('cuerpo', Y, 5 + 2 * S(m)).gira('cabeza', Y, -9 + 2 * S(m)).gira('cabeza', Z, -7).gira('cabeza', X, 3 * S(g));
    p.aleta('R', -34 + 3 * S(g), { adelante: 30, punta: -16, giro: -20 }).aleta('L', 40 + 4 * S(m), { adelante: -8, punta: 60, mano: 26 });
    p.gira('cresta', X, -10 * S(g + .9)).gira('cola', Z, 14 * S(g)); p.c.sonrie = [.5, .5]; p.c.abre = .35; p.c.mira = [-.45, .25]; return p; } },

  dormir: { dura: 6, ciclo: true, f(t) {
    const p = new Pose(), w = P2 * t / 6, r = S(w);
    p.estira('torso', 1 + .035 * r, 1 + .012 * r).gira('pecho', X, 7 - 2.5 * r).gira('cuerpo', X, 3).gira('cabeza', X, 15 - 2 * r).gira('cabeza', Y, 12 + 1.5 * r).mueve('raiz', [0, 0, -.012]);
    for (const [l] of LADOS) p.aleta(l, 68 + 1.5 * r, { adelante: 10, punta: 14 });
    p.gira('cresta', X, -10 + 5 * r); p.c.cierra = [1, 1]; p.c.abre = .10 * Math.max(0, r); return p; } },

  pensar: { dura: 4, ciclo: true, f(t) {
    const p = new Pose(), w = P2 * t / 4;
    p.gira('cabeza', Y, 11 + 2 * S(w)).gira('cabeza', Z, 8).gira('cabeza', X, -5).gira('cuerpo', Y, -2);
    p.aleta('R', 6 + 2 * S(w * 2), { adelante: 74, punta: -34, mano: 34, giro: -10 }).aleta('L', 56, { adelante: 22, punta: 18, mano: 16 });
    p.gira('cresta', Y, 7 * S(w * 2)); p.c.mira = [-.5, .55]; p.c.ceja = -.3; return p; } },

  susto: { dura: 1.5, ciclo: false, f(t) {
    const p = new Pose(), f = t * 30, k = tramo(f, 0, 4) * (1 - tramo(f, 30, 44)), tiembla = S(f * 2.6) * k;
    p.mueve('raiz', [0, .03 * k, .07 * S(Math.PI * Math.min(1, f / 9))]).estira('cuerpo', 1 + .06 * k).gira('cuerpo', X, -5 * k).gira('cabeza', X, -7 * k);
    for (const [l] of LADOS) p.aleta(l, mix(62, -18, k) + 3 * tiembla, { adelante: 4 + 20 * k, punta: mix(9, -22, k) });
    p.gira('cresta', X, 20 * k + 5 * tiembla); p.c.abre = .85 * k; p.c.pupila = 1 - .38 * k; p.c.ceja = -.6 * k; return p; } },

  negar: { dura: 1.8, ciclo: false, f(t) {
    const p = new Pose(), f = t * 30, k = tramo(f, 0, 6) * (1 - tramo(f, 42, 54)), no = S(P2 * f / 15) * k;
    p.gira('cabeza', Z, 17 * no).gira('cabeza', X, 4 * k).gira('cuerpo', Z, -3 * no).gira('pecho', X, -5 * k).gira('cresta', Y, -12 * no);
    p.aleta('L', mix(62, 38, k), { adelante: 4 - 14 * k, punta: mix(9, 74, k), mano: 34 * k });
    p.aleta('R', mix(62, -46, k), { adelante: mix(4, 52, k) + 12 * no, punta: mix(9, -10, k), giro: -18 * k }); p.c.ceja = .6 * k; return p; } },

  celebrar: { dura: 2, ciclo: true, f(t) {
    const p = new Pose(), g = P2 * t * 2, b = Math.abs(S(g / 2 * 2));
    p.mueve('raiz', [0, 0, .11 * b]).estira('cuerpo', .95 + .09 * b).gira('cuerpo', Y, 5 * S(g / 2)).gira('cabeza', X, -7).gira('cabeza', Y, -5 * S(g / 2));
    for (const [l, s] of LADOS) p.aleta(l, -52 + 13 * S(g * 2 + s), { adelante: 14, punta: 12 + 16 * S(g * 2 + s) }).gira('pie.' + l, X, 20 * b);
    p.gira('cresta', X, -16 * S(g)).gira('cola', Z, 20 * S(g)); p.c.sonrie = [.38, .38]; p.c.abre = .75; return p; } }, // contento, pero con los ojos abiertos
};

/* Mezcla dos poses (k de 0 a 1). */
const nada = [0, 0, 0, 1];
export function slerp(a, b, k) {
  let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3], g = 1; if (d < 0) { d = -d; g = -1; }
  let p = 1 - k, q = k; if (d < .9995) { const o = Math.acos(d), s = S(o); p = S(o * (1 - k)) / s; q = S(o * k) / s; }
  const r = [0, 1, 2, 3].map(i => a[i] * p + b[i] * q * g), n = Math.hypot(...r); return r.map(x => x / n);
}
export function mezcla(a, b, k) {
  const p = new Pose(), l = (x, y) => x + (y - x) * k;
  for (const [h] of HUESOS) {
    if (a.q[h] || b.q[h]) p.q[h] = slerp(a.q[h] || nada, b.q[h] || nada, k);
    if (a.t[h] || b.t[h]) { const x = a.t[h] || [0, 0, 0], y = b.t[h] || [0, 0, 0]; p.t[h] = x.map((v, i) => l(v, y[i])); }
    if (a.s[h] || b.s[h]) { const x = a.s[h] || [1, 1, 1], y = b.s[h] || [1, 1, 1]; p.s[h] = x.map((v, i) => l(v, y[i])); }
  }
  for (const c of ['abre', 'ceja', 'pupila']) p.c[c] = l(a.c[c], b.c[c]);
  for (const c of ['cierra', 'sonrie', 'mira']) p.c[c] = a.c[c].map((v, i) => l(v, b.c[c][i]));
  return p;
}
