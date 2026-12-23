/* Guarda los movimientos de poses.js cuadro por cuadro, para Blender.
     node volcar.mjs [cuadros por segundo] > poses.json */
import { HUESOS, MOV, Pose } from './poses.js';
const fps = +(process.argv[2] || 30), r = { fps, huesos: HUESOS, mov: {} };
const TODOS = { ...MOV, saludoCasco: { ...MOV.saludo, f: t => { Pose.tope = 26; const p = MOV.saludo.f(t); Pose.tope = 90; return p; } } };
for (const [n, m] of Object.entries(TODOS)) {
  const k = Math.round(m.dura * fps), c = [];
  for (let i = 0; i <= k; i++) { const p = m.f(m.ciclo && i === k ? 0 : i / fps); c.push({ q: p.q, t: p.t, s: p.s, c: p.c }); }
  r.mov[n] = { ciclo: m.ciclo, dura: m.dura, cuadros: c };
}
process.stdout.write(JSON.stringify(r, (k, v) => typeof v === 'number' ? +v.toFixed(5) : v));
