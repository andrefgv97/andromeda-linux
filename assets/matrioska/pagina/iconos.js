/* iconos.js — lo que cada pista lleva pintado en la panza, según lo que toca.

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */

import { TINTAS as T, css, mezcla } from './pintura.js';

const TAU = Math.PI * 2;

/** Por el nombre de la pista se adivina qué toca. */
export function queToca(nombre, tipo) {
  const n = String(nombre || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  for (const [que, r] of [
    ['cajita', /caji|music ?box|celest|campan|bell|glock|marimba|vibr|xilo/], ['percusion', /bater|drum|perc|tambor|kick|bombo|snare|tarola|redobl|hat|platill|cymb|tom\b|toms|overhead|\boh\b|conga|bongo|shaker|clap|palma|beat|loop|madera|cajon/],
    ['bajo', /baj[oa]|bass|contrab|\b808\b|sub\b/], ['electrica', /electri|e-?gtr|elec|lead g|dist|strat|riff|solo g/], ['guitarra', /guit|gtr|acoust|acust|nylon|ukul|requint|jaran|vihuel/],
    ['coro', /coro|choir|harmon|armon|back|bgv|gang/], ['voz', /vo[zc]|vox|cant|rap|speech|habl|narr/], ['piano', /pian|key|tecl|rhodes|wurli|organ|orga|clavi|epiano/], ['cuerdas', /cuerd|string|viol|chelo|cello|arpa|harp/],
    ['aliento', /flaut|flute|sax|tromp|trump|brass|metal|trombon|clarin|horn|wind/], ['sintetizador', /synth|sint|pad|lead|arp|pluck|fx|efect|noise|ruido|ambien|textur|drone/],
  ]) if (r.test(n)) return que;
  return { 1: 'voz', 2: 'voz', 3: 'guitarra', 4: 'bajo', 5: 'percusion', 6: 'sintetizador', 7: 'piano' }[tipo] || 'otra';
}
/** El tipo que pide el borrador «MKA Stem» para cada una. */
export const paraStem = que => ({ voz: 'voz', coro: 'voz', bajo: 'bajo', percusion: 'percusion', sintetizador: 'sintetizador', piano: 'piano', otra: 'otra' })[que] || 'melodia';

const nota = (c, x, y, r) => { c.beginPath(); c.ellipse(x, y, r, r * .74, -.4, 0, TAU); c.fill(); };

/** Lo dibuja centrado, de más o menos un cuarto de alto, con el color de la muñeca. */
export function icono(c, que, tinta) {
  const oscuro = css(mezcla(tinta, T.tinta, .72)), claro = css(mezcla(tinta, T.hueso, .45)), color = css(tinta), papel = css(T.hueso);
  c.save(); c.lineCap = c.lineJoin = 'round'; c.strokeStyle = oscuro; c.fillStyle = color; c.lineWidth = .016;
  ({
    percusion() {
      for (const s of [-1, 1]) { c.save(); c.scale(s, 1); c.lineWidth = .022; c.beginPath(); c.moveTo(.05, -.05); c.lineTo(.21, -.21); c.stroke(); c.fillStyle = oscuro; c.beginPath(); c.arc(.215, -.215, .026, 0, TAU); c.fill(); c.restore(); }
      c.beginPath(); c.moveTo(-.19, -.04); c.lineTo(-.17, .16); c.quadraticCurveTo(0, .235, .17, .16); c.lineTo(.19, -.04); c.closePath(); c.fill(); c.stroke(); c.strokeStyle = claro; c.beginPath(); for (let i = 0; i <= 6; i++) c.lineTo(-.175 + i * .0585, i % 2 ? .175 - .0 : .035); c.stroke(); c.strokeStyle = oscuro;
      c.fillStyle = papel; c.beginPath(); c.ellipse(0, -.04, .19, .068, 0, 0, TAU); c.fill(); c.stroke();
    },
    bajo() { c.translate(-.02, .0); c.fillStyle = oscuro; c.lineWidth = .040; c.beginPath(); c.moveTo(-.115, -.055); c.bezierCurveTo(-.115, -.20, .115, -.21, .115, -.02); c.bezierCurveTo(.115, .11, .0, .18, -.13, .235); c.stroke(); c.beginPath(); c.arc(-.095, -.052, .048, 0, TAU); c.fill(); c.fillStyle = color; for (const y of [-.095, .025]) { c.beginPath(); c.arc(.195, y, .027, 0, TAU); c.fill(); } },
    guitarra() { c.rotate(.62); c.translate(0, .055); c.lineWidth = .030; c.beginPath(); c.moveTo(0, -.06); c.lineTo(0, -.265); c.stroke(); c.fillStyle = oscuro; c.fillRect(-.032, -.325, .064, .075); c.fillStyle = color; c.lineWidth = .016; c.beginPath(); c.moveTo(0, -.105); c.bezierCurveTo(.125, -.115, .11, .0, .078, .020); c.bezierCurveTo(.175, .075, .15, .215, 0, .215); c.bezierCurveTo(-.15, .215, -.175, .075, -.078, .020); c.bezierCurveTo(-.11, 0, -.125, -.115, 0, -.105); c.fill(); c.stroke(); c.fillStyle = oscuro; c.beginPath(); c.arc(0, .045, .037, 0, TAU); c.fill(); c.fillRect(-.052, .128, .104, .020); c.strokeStyle = claro; c.lineWidth = .006; for (const x of [-.012, 0, .012]) { c.beginPath(); c.moveTo(x, -.24); c.lineTo(x, .130); c.stroke(); } },
    electrica() { c.rotate(.62); c.translate(0, .055); c.lineWidth = .028; c.beginPath(); c.moveTo(0, -.02); c.lineTo(0, -.28); c.stroke(); c.fillStyle = oscuro; c.beginPath(); c.moveTo(-.022, -.262); c.lineTo(-.045, -.345); c.lineTo(.030, -.335); c.lineTo(.022, -.262); c.fill(); c.fillStyle = color; c.lineWidth = .016; c.beginPath(); c.moveTo(-.022, -.03); c.bezierCurveTo(-.05, -.10, -.125, -.135, -.135, -.055); c.bezierCurveTo(-.10, .02, -.165, .06, -.155, .135); c.bezierCurveTo(-.135, .235, .115, .235, .150, .135); c.bezierCurveTo(.165, .05, .09, .01, .118, -.045); c.bezierCurveTo(.115, -.105, .05, -.075, .022, -.03); c.closePath(); c.fill(); c.stroke(); c.fillStyle = papel; for (const y of [.015, .060, .105]) c.fillRect(-.046, y, .092, .017); c.fillStyle = oscuro; c.fillRect(-.05, .150, .10, .018); for (const [x, y] of [[.082, .120], [.066, .160]]) { c.beginPath(); c.arc(x, y, .012, 0, TAU); c.fill(); } },
    voz() { c.rotate(.45); c.lineWidth = .016; c.beginPath(); c.moveTo(-.045, -.02); c.lineTo(-.026, .245); c.lineTo(.026, .245); c.lineTo(.045, -.02); c.closePath(); c.fillStyle = oscuro; c.fill(); c.fillStyle = claro; c.beginPath(); c.arc(0, -.105, .098, 0, TAU); c.fill(); c.stroke(); c.lineWidth = .007; for (let i = -3; i <= 3; i++) { c.save(); c.beginPath(); c.arc(0, -.105, .092, 0, TAU); c.clip(); c.beginPath(); c.moveTo(-.1, -.105 + i * .028 - .03); c.lineTo(.1, -.105 + i * .028 + .03); c.moveTo(-.1, -.105 + i * .028 + .03); c.lineTo(.1, -.105 + i * .028 - .03); c.stroke(); c.restore(); } c.fillStyle = color; c.fillRect(-.052, -.030, .104, .034); },
    coro() { for (const [x, y, r] of [[-.115, .055, .088], [.115, .055, .088], [0, -.055, .105]]) { c.fillStyle = x ? claro : color; c.beginPath(); c.arc(x, y, r, 0, TAU); c.fill(); c.stroke(); c.fillStyle = oscuro; for (const s of [-1, 1]) { c.beginPath(); c.arc(x + s * r * .38, y - r * .22, r * .12, 0, TAU); c.fill(); } c.beginPath(); c.ellipse(x, y + r * .36, r * .20, r * .30, 0, 0, TAU); c.fill(); } },
    piano() { c.fillStyle = oscuro; c.fillRect(-.20, -.155, .40, .06); c.fillStyle = papel; c.strokeStyle = oscuro; c.lineWidth = .011; for (let i = 0; i < 5; i++) { c.beginPath(); c.rect(-.20 + i * .08, -.10, .08, .24); c.fill(); c.stroke(); } c.fillStyle = oscuro; for (const i of [1, 2, 4]) c.fillRect(-.20 + i * .08 - .025, -.10, .05, .145); c.fillStyle = color; c.fillRect(-.20, -.112, .40, .020); },
    sintetizador() { c.lineWidth = .030; c.strokeStyle = color; c.beginPath(); for (let i = 0; i <= 60; i++) { const x = -.22 + i * .44 / 60; c.lineTo(x, -.075 + Math.sin(i / 60 * TAU * 1.5) * .095); } c.stroke(); for (const [x, a] of [[-.14, -.9], [0, .3], [.14, 1.1]]) { c.fillStyle = oscuro; c.beginPath(); c.arc(x, .145, .050, 0, TAU); c.fill(); c.strokeStyle = claro; c.lineWidth = .014; c.beginPath(); c.moveTo(x, .145); c.lineTo(x + Math.sin(a) * .038, .145 - Math.cos(a) * .038); c.stroke(); } },
    cuerdas() { c.rotate(.5); c.translate(0, .05); c.lineWidth = .022; c.beginPath(); c.moveTo(0, -.08); c.lineTo(0, -.30); c.stroke(); c.beginPath(); c.arc(.018, -.302, .022, 0, TAU); c.stroke(); c.lineWidth = .015; c.beginPath(); c.moveTo(0, -.11); c.bezierCurveTo(.10, -.12, .11, -.04, .070, -.010); c.bezierCurveTo(.045, .010, .045, .040, .075, .058); c.bezierCurveTo(.145, .10, .115, .205, 0, .205); c.bezierCurveTo(-.115, .205, -.145, .10, -.075, .058); c.bezierCurveTo(-.045, .040, -.045, .010, -.070, -.010); c.bezierCurveTo(-.11, -.04, -.10, -.12, 0, -.11); c.fill(); c.stroke(); c.strokeStyle = oscuro; c.lineWidth = .010; for (const s of [-1, 1]) { c.beginPath(); c.moveTo(s * .044, .045); c.quadraticCurveTo(s * .030, .075, s * .048, .105); c.stroke(); } c.fillStyle = oscuro; c.fillRect(-.030, .082, .060, .012); c.beginPath(); c.moveTo(-.018, -.10); c.lineTo(.018, -.10); c.lineTo(.012, .06); c.lineTo(-.012, .06); c.fill(); c.lineWidth = .013; c.beginPath(); c.moveTo(-.20, .02); c.lineTo(.20, .13); c.stroke(); },
    aliento() { c.rotate(-.28); c.lineWidth = .016; c.beginPath(); c.moveTo(-.22, -.018); c.lineTo(.07, -.030); c.bezierCurveTo(.13, -.035, .17, -.075, .205, -.115); c.lineTo(.205, .115); c.bezierCurveTo(.17, .075, .13, .035, .07, .030); c.lineTo(-.22, .018); c.closePath(); c.fill(); c.stroke(); c.lineWidth = .024; c.beginPath(); c.roundRect(-.115, .0, .17, .115, .05); c.stroke(); c.fillStyle = oscuro; for (const x of [-.075, -.03, .015]) { c.fillRect(x - .011, -.10, .022, .10); c.beginPath(); c.arc(x, -.105, .018, 0, TAU); c.fill(); } },
    cajita() { c.fillStyle = oscuro; nota(c, -.075, -.115, .036); nota(c, .065, -.140, .036); c.lineWidth = .015; c.beginPath(); c.moveTo(-.043, -.125); c.lineTo(-.043, -.235); c.lineTo(.097, -.260); c.lineTo(.097, -.150); c.stroke(); c.fillStyle = color; c.beginPath(); c.roundRect(-.185, .0, .34, .19, .022); c.fill(); c.stroke(); c.fillStyle = claro; c.beginPath(); c.roundRect(-.200, -.035, .37, .055, .016); c.fill(); c.stroke(); c.strokeStyle = claro; c.lineWidth = .010; for (let i = 0; i < 4; i++) { c.beginPath(); c.arc(-.115 + i * .066, .105, .022, 0, TAU); c.stroke(); } c.strokeStyle = oscuro; c.lineWidth = .018; c.beginPath(); c.moveTo(.155, .095); c.lineTo(.215, .095); c.lineTo(.215, .020); c.stroke(); c.fillStyle = oscuro; c.beginPath(); c.arc(.215, .010, .024, 0, TAU); c.fill(); },
    otra() { c.fillStyle = oscuro; nota(c, -.105, .115, .062); nota(c, .115, .075, .062); c.lineWidth = .024; c.beginPath(); c.moveTo(-.050, .098); c.lineTo(-.050, -.135); c.moveTo(.170, .058); c.lineTo(.170, -.175); c.stroke(); c.fillStyle = color; c.beginPath(); c.moveTo(-.062, -.155); c.lineTo(.182, -.195); c.lineTo(.182, -.115); c.lineTo(-.062, -.075); c.closePath(); c.fill(); c.stroke(); },
  })[que]();
  c.restore();
}
