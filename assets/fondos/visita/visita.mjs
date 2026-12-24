/* La visita de Sudo a la lluvia de código, escrita con los mismos huesos que todos sus movimientos
   (assets/sudo3d/poses.js): respira, parpadea y ladea la cabeza; saluda con la aleta, y atrapa una nota
   que cae. Los tramos salen del reposo y vuelven a él, así que se cosen sin brincos.

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */
import { MOV, Pose, mezcla, tramo } from '../../sudo3d/vivo/poses.js';

const X = [1, 0, 0], Y = [0, 1, 0], Z = [0, 0, 1], P2 = 2 * Math.PI, S = Math.sin, mix = (a, b, k) => a + (b - a) * k;
const LADOS = [['L', 1], ['R', -1]], campana = (t, a, d) => Math.max(0, 1 - Math.abs((t - a) / d));
const brinco = (t, a, d) => t > a && t < a + d ? S(Math.PI * (t - a) / d) : 0;
export const CICLO = 4.8;

/* Respira, voltea a los lados, ladea la cabeza con curiosidad y parpadea (la segunda vez, dos seguidas). */
export function reposo(t) {
  t %= CICLO;
  const p = MOV.reposo.f(t), b = Math.max(campana(t, 1.75, .15), campana(t, 4.00, .15), campana(t, 4.36, .14)), ladea = tramo(t, 2.0, 2.5) * (1 - tramo(t, 3.45, 4.0));
  p.c.cierra = [b, b]; p.c.sonrie = [.3, .3]; p.c.ceja = -.25 * ladea;
  p.gira('cabeza', Z, 9 * S(P2 * t / CICLO)).gira('cabeza', Y, 11 * ladea).gira('cresta', Y, -10 * ladea);
  return p;
}

export const saluda = { dura: 3.0, f(t) {
  const n = saluda.dura, de = .34, a = n - .56, sube = tramo(t, 0, .42) * (1 - tramo(t, a, n - .04)), va = t > de && t < a, w = P2 * 3.5 * (t - de) / (a - de), ola = va ? S(w) : 0, atras = va ? S(w - .9) * tramo(t, de, de + .2) : 0;
  const p = new Pose(), e = tramo(t, 0, .25) * (1 - tramo(t, n - .3, n));
  p.aleta('L', 58, { punta: 12, adelante: 4 });
  p.aleta('R', mix(62, -11, sube) - 16 * ola * sube, { adelante: mix(4, 22, sube), punta: mix(9, -12, sube) - 28 * atras * sube, giro: -25 * sube });
  p.gira('cuerpo', Y, -5 * sube + 1.5 * ola * sube).gira('cabeza', Y, -9 * sube + 3 * ola * sube).gira('cabeza', Z, -6 * sube).gira('cabeza', X, 3 * sube);
  p.gira('cresta', X, -12 * S(w + .5) * sube).gira('cola', Z, 16 * S(w * 1.4) * sube).mueve('raiz', [0, 0, .035 * campana(t, .30, .20)]);
  p.c.abre = .6 * sube * (.55 + .45 * Math.abs(ola)); p.c.sonrie = [mix(.3, .6, sube), mix(.3, .6, sube)];
  return mezcla(reposo(t), p, e);
} };

/* La ve venir, abre las aletas, la atrapa (cae), brinca de gusto y la avienta (suelta). */
export const atrapa = { dura: 3.6, cae: 1.5, suelta: 2.75, f(t) {
  const n = atrapa.dura, ve = tramo(t, 0, .45) * (1 - tramo(t, 1.25, 1.6)), abre = tramo(t, .45, 1.15) * (1 - tramo(t, 3.0, n - .06)), junta = tramo(t, 1.38, 1.56) * (1 - tramo(t, 2.62, 2.86)), avienta = tramo(t, 2.58, 2.84) * (1 - tramo(t, 3.0, 3.4));
  const p = new Pose(), e = tramo(t, 0, .25) * (1 - tramo(t, n - .3, n)), golpe = campana(t, 1.58, .16), brinca = brinco(t, 1.78, .36) + .7 * brinco(t, 2.18, .34), gusto = tramo(t, 1.6, 1.85) * (1 - tramo(t, 3.0, 3.4)), baja = tramo(t, 1.45, 1.7) * (1 - tramo(t, 2.0, 2.3)), vaiven = S(P2 * (t - 1.6) / .72);
  for (const [l] of LADOS) p.aleta(l, mix(mix(mix(62, 14, abre), 24, junta), -20, avienta), { adelante: mix(mix(4, 58, abre), 70, junta), punta: mix(9, -14, abre) - 14 * avienta, mano: 26 * abre + 14 * junta - 20 * avienta, giro: -10 * abre }).gira('pie.' + l, X, 20 * brinca);
  p.gira('cabeza', X, -17 * ve + 13 * baja - 3 * gusto - 13 * avienta).gira('cabeza', Y, 7 * gusto * vaiven).gira('cuerpo', Y, 3.5 * gusto * vaiven).gira('pecho', X, -5 * ve);
  p.mueve('raiz', [0, 0, .05 * brinca - .018 * golpe]).estira('cuerpo', 1 - .05 * golpe + .03 * brinca);
  p.gira('cresta', X, -16 * S(P2 * t / .36) * gusto - 14 * golpe).gira('cola', Z, 18 * S(P2 * t / .3) * gusto);
  p.c.mira = [0, .95 * ve - .8 * baja + .8 * avienta]; p.c.pupila = 1 + .28 * ve; p.c.ceja = -.35 * ve; p.c.abre = Math.max(.42 * ve, .75 * gusto);
  const f = mix(.3, .6, gusto); p.c.sonrie = [f, f];
  return mezcla(reposo(t), p, e);
} };
