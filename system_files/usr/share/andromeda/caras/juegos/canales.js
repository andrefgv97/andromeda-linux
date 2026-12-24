/*
    Los canales que ya vienen en la pared de Juegos: siete jueguitos de Andromeda Phantom, en 320 × 240.

    Cada uno se crea con crea(N), donde N hace sonar las notas, y entrega:

        paso(dt, e, solo)     avanza. «solo» es la vista previa de la pared, que se juega sola
        pinta(x, solo)        dibuja en el lienzo
        cierra()              si hay que apagar algo al salir

    Lo que se aprieta llega en «e»: x, y, ab (apretado), toca (recién apretado), a (el botón A) y dir.
    «manejo» dice cómo se juegan: «boton», «cruz» o «punta» (con el ratón, o un puntero que se mueve
    con las flechas o el control).

    SPDX-FileCopyrightText: 2026 Andromeda Phantom
    SPDX-License-Identifier: GPL-2.0-or-later
*/

.pragma library

const W = 320, H = 240, TAU = Math.PI * 2;

/* Lo pone la ventana: el idioma, los récords, a quién avisarle de uno nuevo y dónde está el trineo de Sudo. */
let ingles = false, records = {}, alRecord = null, TRINEO = "", otraVez = "";

const dos = (es, en) => (ingles ? en : es);

function preparar(enIngles, guardados, avisar, trineo) {
    ingles = enIngles;
    records = guardados;
    alRecord = avisar;
    TRINEO = trineo;
    otraVez = dos("A para otra vuelta", "A to go again");
}

const cl = (v, a, b) => Math.max(a, Math.min(b, v));
const al = (a = 1, b) => (b === undefined ? Math.random() * a : a + Math.random() * (b - a));

function mejor(cual, cuanto) {
    if (cuanto > (records[cual] || 0)) {
        records[cual] = cuanto;
        if (alRecord) alRecord(cual, cuanto);
    }
}

/* Un letrero de los que ponen las teles, y el cartel del final. */
function osd(x, texto, X, Y, o = {}) {
    x.font = `${o.s || 20}px VT323`;
    x.textAlign = o.a || "left";
    x.fillStyle = o.b || "rgba(0,0,0,.55)";
    x.fillText(texto, X + 1.2, Y + 1.2);
    x.fillStyle = o.c || "#d8ffe4";
    x.fillText(texto, X, Y);
    x.textAlign = "left";
}

function cartel(x, arriba, abajo) {
    x.fillStyle = "rgba(4,3,12,.72)";
    x.fillRect(0, 84, W, 76);
    osd(x, arriba, W / 2, 118, { s: 32, a: "center", c: "#fff" });
    osd(x, abajo, W / 2, 144, { s: 20, a: "center" });
}

function brillo(x, X, Y, r, c, a = 1) {
    const g = x.createRadialGradient(X, Y, 0, X, Y, r);
    g.addColorStop(0, `rgba(${c},${a})`);
    g.addColorStop(1, `rgba(${c},0)`);
    x.fillStyle = g;
    x.fillRect(X - r, Y - r, 2 * r, 2 * r);
}

/* El lienzo de QML pide estas dos de otra forma que el de una página. */
const redondo = (x, X, Y, w, h, r) => x.roundedRect(X, Y, w, h, r, r);
function ovalo(x, X, Y, rx, ry, giro) {
    if (giro) {
        x.save();
        x.translate(X, Y);
        x.rotate(giro);
        x.ellipse(-rx, -ry, 2 * rx, 2 * ry);
        x.restore();
    } else x.ellipse(X - rx, Y - ry, 2 * rx, 2 * ry);
}

/* ── Los canales ───────────────────────────────────────────────────────────── */
const CANALES = {
    nochebuena: {
        nombre: ["Nochebuena Exprés", "Christmas Eve Express"],
        dice: ["Suelta cada regalo justo en su chimenea.", "Drop each gift right into its chimney."],
        manejo: "boton",
        luz: "#ffd282",
        crea(N) {
            let t = 0,
                X = 0,
                v = 62,
                C = [],
                R = [],
                P = [],
                pt = 0,
                vi = 3,
                fin = 0;
            const nieve = Array.from({ length: 70 }, () => [al(W), al(H), al(0.5, 1.7)]),
                est = Array.from({ length: 46 }, () => [al(W), al(130), al(0.6, 1.5)]);
            let ux = 150;
            const casa = () => {
                const w = al(66, 104);
                C.push({ x: ux, w, h: al(48, 86), ch: al(0.2, 0.72), c: (Math.random() * 4) | 0, ok: 0, v: [al() < 0.7, al() < 0.6, al() < 0.5] });
                ux += w + al(8, 40);
            };
            while (ux < W + 240) casa();
            const Y = () => 58 + Math.sin(t * 1.5) * 6;
            return {
                paso(dt, e, solo) {
                    t += dt;
                    if (fin) {
                        fin += dt;
                        if (!solo && fin > 1.2 && (e.toca || e.a)) {
                            pt = 0;
                            vi = 3;
                            fin = 0;
                            v = 62;
                            R = [];
                        }
                        return;
                    }
                    X += v * dt;
                    v = Math.min(150, v + dt * (solo ? 0 : 1.7));
                    while (ux < X + W + 240) casa();
                    if (C[0].x + C[0].w < X - 30) {
                        C.shift();                       /* pasó de largo: no resta, solo no suma */
                    }
                    let tira = e.toca || e.a;
                    if (solo)
                        for (const c of C) {
                            const q = c.x + c.ch * c.w - X;
                            if (!c.ti && Math.abs(q - 96) < v * dt * 1.1) {
                                c.ti = 1;
                                tira = 1;
                            }
                        }
                    if (tira && R.length < 3) {
                        R.push({ x: X + 96, y: Y() + 14, v: 0, c: (Math.random() * 3) | 0 });
                        if (!solo) N.nota(740, { v: 0.07, d: 0.25 });
                    }
                    for (const r of R) {
                        r.v += 210 * dt;
                        r.y += r.v * dt;
                        for (const c of C) {
                            const cx = c.x + c.ch * c.w,
                                cy = H - 26 - c.h - 14;
                            if (!r.f && Math.abs(r.x - cx) < 11 && r.y > cy - 6 && r.y < cy + 14) {
                                r.f = 1;
                                c.ok = 1;
                                pt++;
                                for (let i = 0; i < 14; i++) P.push([r.x, cy, al(-40, 40), al(-90, -20), 0.8]);
                                if (!solo) {
                                    [784, 988, 1175].forEach((f, i) => N.nota(f, { v: 0.08, en: i * 0.06, d: 0.6 }));
                                    mejor("nochebuena", pt);
                                }
                            } else if (!r.f && r.x > c.x && r.x < c.x + c.w && r.y > H - 28 - c.h) {
                                r.f = 2;
                                if (!solo) {
                                    vi--;
                                    N.nota(147, { v: 0.13, d: 0.4 });
                                    if (vi <= 0) fin = 0.01;
                                }
                            }
                        }
                        if (!r.f && r.y > H - 22) {
                            r.f = 2;
                            if (!solo) {
                                vi--;
                                N.nota(147, { v: 0.13, d: 0.4 });
                                if (vi <= 0) fin = 0.01;
                            }
                        }
                    }
                    R = R.filter((r) => !r.f);
                    P = P.filter((p) => {
                        p[0] += p[2] * dt;
                        p[1] += p[3] * dt;
                        p[3] += 160 * dt;
                        return (p[4] -= dt) > 0;
                    });
                    for (const s of nieve) {
                        s[1] += s[2] * 22 * dt;
                        s[0] -= v * dt * 0.12 * s[2];
                        if (s[1] > H) s[1] = -3;
                        if (s[0] < 0) s[0] += W;
                    }
                },
                pinta(x, solo) {
                    const g = x.createLinearGradient(0, 0, 0, H);
                    g.addColorStop(0, "#070b2a");
                    g.addColorStop(0.7, "#26346e");
                    g.addColorStop(1, "#5b5a94");
                    x.fillStyle = g;
                    x.fillRect(0, 0, W, H);
                    for (const s of est) {
                        x.fillStyle = `rgba(255,255,255,${0.4 + 0.5 * Math.sin(t * 2 + s[0]) ** 2})`;
                        x.fillRect(s[0], s[1], s[2], s[2]);
                    }
                    brillo(x, 262, 42, 60, "255,244,214", 0.32);
                    x.fillStyle = "#fdf3d5";
                    x.beginPath();
                    x.arc(262, 42, 17, 0, 7);
                    x.fill();
                    x.fillStyle = "rgba(214,196,160,.5)";
                    for (const [a, b, r] of [
                        [257, 38, 4],
                        [267, 47, 3],
                        [265, 36, 2],
                    ]) {
                        x.beginPath();
                        x.arc(a, b, r, 0, 7);
                        x.fill();
                    }
                    for (let k = 0; k < 2; k++) {
                        x.fillStyle = ["#1b2656", "#141c42"][k];
                        x.beginPath();
                        x.moveTo(0, H);
                        for (let a = 0; a <= W; a += 8)
                            x.lineTo(
                                a,
                                (k ? 178 : 160) -
                                    Math.sin((a + X * (0.12 + 0.14 * k)) * 0.021 + k) * 15 -
                                    Math.sin((a + X * (0.12 + 0.14 * k)) * 0.052) * 6,
                            );
                        x.lineTo(W, H);
                        x.fill();
                    }
                    for (const c of C) {
                        const a = c.x - X,
                            y = H - 26 - c.h,
                            F = [
                                ["#8c3b34", "#5f2521"],
                                ["#3f5a86", "#2a3d5f"],
                                ["#8a6a3c", "#5e4626"],
                                ["#4f7461", "#344e41"],
                            ][c.c],
                            cx = a + c.ch * c.w;
                        x.fillStyle = "#4a3630";
                        x.fillRect(cx - 8, y - 13, 16, 30);
                        x.fillStyle = "#6a4d42";
                        x.fillRect(cx - 8, y - 13, 6, 30);
                        x.fillStyle = "#fff";
                        x.beginPath();
                        redondo(x, cx - 11, y - 17, 22, 6, 3);
                        x.fill();
                        if (c.ok) {
                            brillo(x, cx, y - 16, 22, "255,190,90", 0.7);
                        }
                        x.fillStyle = F[1];
                        x.beginPath();
                        x.moveTo(a - 7, y + 20);
                        x.lineTo(a + c.w / 2, y - 6);
                        x.lineTo(a + c.w + 7, y + 20);
                        x.fill();
                        x.strokeStyle = "#f6f9ff";
                        x.lineWidth = 6;
                        x.lineJoin = "round";
                        x.lineCap = "round";
                        x.beginPath();
                        x.moveTo(a - 6, y + 19);
                        x.lineTo(a + c.w / 2, y - 7);
                        x.lineTo(a + c.w + 6, y + 19);
                        x.stroke();
                        x.fillStyle = "#4a3630";
                        x.fillRect(cx - 8, y - 11, 16, 13);
                        x.fillStyle = "#fff";
                        x.beginPath();
                        redondo(x, cx - 11, y - 17, 22, 6, 3);
                        x.fill();
                        const q = x.createLinearGradient(a, 0, a + c.w, 0);
                        q.addColorStop(0, F[0]);
                        q.addColorStop(1, F[1]);
                        x.fillStyle = q;
                        x.fillRect(a, y + 20, c.w, c.h + 10);
                        for (let i = 0; i < 3; i++) {
                            const wx = a + c.w * (0.13 + i * 0.3);
                            x.fillStyle = c.v[i] || c.ok ? "#ffd98a" : "#1d2340";
                            x.fillRect(wx, y + 29, c.w * 0.15, 13);
                            if (c.v[i] || c.ok) brillo(x, wx + c.w * 0.07, y + 35, 17, "255,205,120", 0.34);
                            x.strokeStyle = "rgba(0,0,0,.4)";
                            x.lineWidth = 1;
                            x.strokeRect(wx, y + 29, c.w * 0.15, 13);
                        }
                    }
                    x.fillStyle = "#e9f0ff";
                    x.beginPath();
                    x.moveTo(0, H);
                    for (let a = 0; a <= W; a += 10) x.lineTo(a, H - 23 - Math.sin((a + X) * 0.045) * 3);
                    x.lineTo(W, H);
                    x.fill();
                    /* el trineo de Sudo, jalado por una estrella */
                    const y = Y(),
                        sx = 96;
                    x.strokeStyle = "rgba(255,230,170,.8)";
                    x.lineWidth = 1.2;
                    x.beginPath();
                    x.moveTo(sx + 22, y + 6);
                    x.quadraticCurveTo(sx + 44, y + 9, sx + 62, y - 3);
                    x.stroke();
                    brillo(x, sx + 68, y - 5, 26, "255,226,140", 0.7);
                    x.save();
                    x.translate(sx + 68, y - 5);
                    x.rotate(t * 0.8);
                    x.fillStyle = "#fff3c4";
                    x.beginPath();
                    for (let i = 0; i < 10; i++) {
                        const r = i % 2 ? 4.2 : 9.5,
                            b = (i * TAU) / 10;
                        x.lineTo(Math.cos(b) * r, Math.sin(b) * r);
                    }
                    x.fill();
                    x.restore();
                    for (let i = 0; i < 9; i++) {
                        x.fillStyle = `rgba(255,226,150,${0.5 - i * 0.05})`;
                        x.fillRect(sx - 28 - i * 9 + Math.sin(t * 9 + i) * 2, y + 8 + Math.sin(t * 7 + i * 1.8) * 4, 2, 2);
                    }
                    x.save();
                    x.translate(sx - 2, y - 4);
                    x.rotate(Math.sin(t * 2.1) * 0.035);
                    x.drawImage(TRINEO, -40, -39, 82, 69);
                    x.restore();
                    for (const r of R) {
                        const a = r.x - X,
                            c = ["#29a36a", "#e0b03a", "#3f7fe0"][r.c];
                        x.fillStyle = c;
                        x.fillRect(a - 6, r.y - 6, 12, 11);
                        x.fillStyle = "rgba(0,0,0,.2)";
                        x.fillRect(a + 1, r.y - 6, 5, 11);
                        x.fillStyle = "#fff2d0";
                        x.fillRect(a - 1.3, r.y - 6, 2.6, 11);
                        x.fillRect(a - 6, r.y - 2, 12, 2.2);
                    }
                    for (const p of P) {
                        x.fillStyle = `rgba(255,225,140,${p[4]})`;
                        x.fillRect(p[0] - X, p[1], 2.4, 2.4);
                    }
                    for (const s of nieve) {
                        x.fillStyle = `rgba(255,255,255,${0.35 + s[2] * 0.35})`;
                        x.beginPath();
                        x.arc(s[0], s[1], s[2] * 1.05, 0, 7);
                        x.fill();
                    }
                    if (!solo) {
                        osd(x, dos("REGALOS ", "GIFTS ") + pt, 10, 20);
                        osd(x, "♥".repeat(Math.max(0, vi)), W - 10, 20, { a: "right", c: "#ff8a8a" });
                        if (fin) cartel(x, pt + dos(" REGALOS", " GIFTS"), otraVez + (records.nochebuena ? dos(" · récord ", " · best ") + records.nochebuena : ""));
                    } else if (solo === 2) osd(x, dos("NOCHEBUENA EXPRÉS", "CHRISTMAS EVE EXPRESS"), W / 2, H - 6, { a: "center", c: "#7a1f1c", b: "rgba(255,255,255,.5)" });
                },
            };
        },
    },

    orbitas: {
        nombre: ["Órbitas", "Orbits"],
        dice: ["Jala y suelta para lanzar un planeta. Que no se caiga a la estrella.", "Pull and let go to launch a planet. Do not let it fall into the star."],
        manejo: "punta",
        luz: "#96beff",
        crea(N) {
            const G = 5.2e5,
                CX = 160,
                CY = 120,
                TO = ["#7fd6ff", "#ffb37a", "#b79bff", "#8ff0b0", "#ff8fb4", "#ffe08a"];
            let P = [],
                t = 0,
                vu = 0,
                tiro = null,
                k = 0,
                sig = 1.5;
            const est = Array.from({ length: 70 }, () => [al(W), al(H), al(0.5, 1.4)]);
            const pon = (X, Y, vx, vy) => {
                    if (P.length > 8) P.shift();
                    P.push({ x: X, y: Y, vx, vy, c: TO[k++ % 6], r: al(3.2, 5.6), h: [], a: Math.atan2(Y - CY, X - CX), s: 0 });
                },
                cir = (r, a, e = 1) => {
                    const v = Math.sqrt(G / r) * e;
                    pon(CX + Math.cos(a) * r, CY + Math.sin(a) * r, -Math.sin(a) * v, Math.cos(a) * v);
                };
            cir(52, 0.4);
            cir(82, 2.6, 0.93);
            return {
                paso(dt, e, solo) {
                    t += dt;
                    if (solo) {
                        sig -= dt;
                        if (sig < 0) {
                            sig = 4;
                            if (P.length < 5) cir(al(42, 104), al(TAU), al(0.82, 1.12));
                        }
                    } else {
                        if (e.toca) tiro = { x: e.x, y: e.y, X: e.x, Y: e.y };
                        if (tiro && e.ab) {
                            tiro.X = e.x;
                            tiro.Y = e.y;
                        }
                        if (tiro && !e.ab) {
                            const dx = tiro.x - tiro.X,
                                dy = tiro.y - tiro.Y;
                            if (Math.hypot(dx, dy) < 6) {
                                const a = Math.atan2(tiro.y - CY, tiro.x - CX),
                                    r = Math.max(26, Math.hypot(tiro.x - CX, tiro.y - CY)),
                                    v = Math.sqrt(G / r);
                                pon(tiro.x, tiro.y, -Math.sin(a) * v, Math.cos(a) * v);
                            } else pon(tiro.x, tiro.y, dx * 2.1, dy * 2.1);
                            N.nota(330 + ((k * 37) % 400), { v: 0.09, d: 0.9 });
                            tiro = null;
                        }
                    }
                    for (const p of P) {
                        for (let i = 0; i < 4; i++) {
                            const h = dt / 4,
                                dx = CX - p.x,
                                dy = CY - p.y,
                                r2 = dx * dx + dy * dy + 30,
                                f = G / (r2 * Math.sqrt(r2));
                            p.vx += dx * f * h;
                            p.vy += dy * f * h;
                            p.x += p.vx * h;
                            p.y += p.vy * h;
                        }
                        const a = Math.atan2(p.y - CY, p.x - CX);
                        let d = a - p.a;
                        if (d > Math.PI) d -= TAU;
                        if (d < -Math.PI) d += TAU;
                        p.a = a;
                        p.s += d;
                        if (Math.abs(p.s) >= TAU) {
                            p.s -= Math.sign(p.s) * TAU;
                            p.v = (p.v || 0) + 1;
                            if (!solo) {
                                vu++;
                                mejor("orbitas", vu);
                                N.nota([262, 330, 392, 494, 587, 659][TO.indexOf(p.c)], { v: 0.08, d: 1.1 });
                            }
                        }
                        p.h.push([p.x, p.y]);
                        if (p.h.length > 70) p.h.shift();
                        const R = Math.hypot(p.x - CX, p.y - CY);
                        if (R < 15) {
                            p.m = 1;
                            if (!solo) N.nota(110, { v: 0.12, d: 0.5 });
                        } else if (R > 420) p.m = 1;
                    }
                    P = P.filter((p) => !p.m);
                },
                pinta(x, solo) {
                    x.fillStyle = "#060714";
                    x.fillRect(0, 0, W, H);
                    brillo(x, 60, 190, 130, "70,40,150", 0.34);
                    brillo(x, 280, 40, 120, "20,90,130", 0.3);
                    for (const s of est) {
                        x.fillStyle = `rgba(255,255,255,${0.3 + 0.4 * Math.sin(t + s[1]) ** 2})`;
                        x.fillRect(s[0], s[1], s[2], s[2]);
                    }
                    for (const p of P) {
                        x.lineCap = "round";
                        for (let i = 1; i < p.h.length; i += 2) {
                            x.globalAlpha = (i / p.h.length) * 0.65;
                            x.strokeStyle = p.c;
                            x.lineWidth = 1.7;
                            x.beginPath();
                            x.moveTo(...p.h[i - 1]);
                            x.lineTo(...(p.h[i + 1] || p.h[i]));
                            x.stroke();
                        }
                        x.globalAlpha = 1;
                    }
                    brillo(x, CX, CY, 62 + Math.sin(t * 3) * 3, "255,190,90", 0.75);
                    const g = x.createRadialGradient(CX - 4, CY - 5, 1, CX, CY, 13);
                    g.addColorStop(0, "#fff");
                    g.addColorStop(0.5, "#ffe08a");
                    g.addColorStop(1, "#ff9a3d");
                    x.fillStyle = g;
                    x.beginPath();
                    x.arc(CX, CY, 13, 0, 7);
                    x.fill();
                    for (const p of P) {
                        const a = Math.atan2(CY - p.y, CX - p.x),
                            q = x.createRadialGradient(p.x + Math.cos(a) * p.r * 0.5, p.y + Math.sin(a) * p.r * 0.5, 0.5, p.x, p.y, p.r);
                        q.addColorStop(0, "#fff");
                        q.addColorStop(0.35, p.c);
                        q.addColorStop(1, "#120d2a");
                        x.fillStyle = q;
                        x.beginPath();
                        x.arc(p.x, p.y, p.r, 0, 7);
                        x.fill();
                    }
                    if (tiro) {
                        x.strokeStyle = "#fff";
                        x.setLineDash([3, 4]);
                        x.lineWidth = 1.4;
                        x.beginPath();
                        x.moveTo(tiro.x, tiro.y);
                        x.lineTo(tiro.X, tiro.Y);
                        x.stroke();
                        x.setLineDash([]);
                        x.fillStyle = "#fff";
                        x.beginPath();
                        x.arc(tiro.x, tiro.y, 4, 0, 7);
                        x.fill();
                    }
                    if (!solo) {
                        osd(x, dos("VUELTAS ", "LAPS ") + vu, 10, 20);
                        osd(x, P.length + (P.length === 1 ? dos(" PLANETA", " PLANET") : dos(" PLANETAS", " PLANETS")), W - 10, 20, { a: "right" });
                    }
                },
            };
        },
    },

    serpiente: {
        nombre: ["MusicalSnake", "MusicalSnake"],
        dice: ["Avanza al ritmo. Cada nota que comes se suma a tu melodía.", "It moves to the beat. Every note you eat joins your melody."],
        manejo: "cruz",
        luz: "#78ffbe",
        crea(N) {
            const GX = 16,
                GY = 12,
                Q = 20,
                ES = [262, 294, 330, 392, 440, 523, 587, 659],
                CO = ["#ff6b6b", "#ffa94d", "#ffe066", "#8ce99a", "#66d9e8", "#74a9ff", "#b197fc", "#f783ac"];
            let S,
                d,
                nd,
                f,
                L,
                t = 0,
                ac = 0,
                b = 0,
                pt,
                fin;
            const nueva = () => {
                    let c;
                    do c = { x: (Math.random() * GX) | 0, y: (1 + Math.random() * (GY - 1)) | 0, n: (Math.random() * 8) | 0 };
                    while (S.some((s) => s.x === c.x && s.y === c.y));
                    return c;
                },
                ini = () => {
                    S = [
                        { x: 5, y: 6 },
                        { x: 4, y: 6 },
                        { x: 3, y: 6 },
                    ];
                    d = nd = [1, 0];
                    L = [];
                    pt = 0;
                    fin = 0;
                    f = nueva();
                };
            ini();
            const choca = (X, Y) => X < 0 || Y < 1 || X >= GX || Y >= GY || S.slice(0, -1).some((s) => s.x === X && s.y === Y);
            return {
                paso(dt, e, solo) {
                    t += dt;
                    if (fin) {
                        fin += dt;
                        if ((solo && fin > 1) || (!solo && fin > 0.8 && (e.toca || e.a || e.dir))) ini();
                        return;
                    }
                    if (!solo && e.dir && (e.dir[0] !== -d[0] || e.dir[1] !== -d[1])) nd = e.dir;
                    ac += dt;
                    const p = solo ? 0.17 : Math.max(0.125, 0.21 - pt * 0.004);
                    if (ac < p) return;
                    ac -= p;
                    b++;
                    if (solo) {
                        const h = S[0],
                            op = [
                                [1, 0],
                                [-1, 0],
                                [0, 1],
                                [0, -1],
                            ]
                                .filter((o) => (o[0] !== -d[0] || o[1] !== -d[1]) && !choca(h.x + o[0], h.y + o[1]))
                                .sort(
                                    (a, c) =>
                                        Math.abs(h.x + a[0] - f.x) +
                                        Math.abs(h.y + a[1] - f.y) -
                                        Math.abs(h.x + c[0] - f.x) -
                                        Math.abs(h.y + c[1] - f.y),
                                );
                        nd = op[0] || d;
                    }
                    d = nd;
                    const h = { x: S[0].x + d[0], y: S[0].y + d[1], b };
                    if (choca(h.x, h.y)) {
                        fin = 0.01;
                        if (!solo) {
                            mejor("serpiente", pt);
                            [220, 185, 147].forEach((q, i) => N.nota(q, { v: 0.12, en: i * 0.12, d: 0.5 }));
                        }
                        return;
                    }
                    S.unshift(h);
                    if (h.x === f.x && h.y === f.y) {
                        h.c = CO[f.n];
                        pt++;
                        L.push(f.n);
                        if (L.length > 8) L.shift();
                        if (!solo) N.nota(ES[f.n] * 2, { v: 0.12, d: 0.7 });
                        f = nueva();
                    } else S.pop();
                    if (!solo && L.length) N.nota(ES[L[b % L.length]] * (b % 8 === 0 ? 0.5 : 1), { v: 0.065, d: 0.34, br: 2200 });
                    if (!solo && b % 4 === 0) N.golpe(0.13, 58);
                },
                pinta(x, solo) {
                    x.fillStyle = "#081a1b";
                    x.fillRect(0, 0, W, H);
                    for (let j = 1; j < GY; j++)
                        for (let i = 0; i < GX; i++) {
                            x.fillStyle = (i + j) % 2 ? "#0c2526" : "#0f2b2b";
                            x.fillRect(i * Q, j * Q, Q - 1, Q - 1);
                        }
                    const pu = 1 - Math.min(1, ac * 6);
                    brillo(x, f.x * Q + 10, f.y * Q + 10, 22 + pu * 9, "255,255,255", 0.34);
                    x.fillStyle = CO[f.n];
                    x.beginPath();
                    ovalo(x, f.x * Q + 7, f.y * Q + 14, 4.6, 3.5, -0.35);
                    x.fill();
                    x.fillRect(f.x * Q + 10.2, f.y * Q + 3, 1.9, 11.5);
                    x.beginPath();
                    x.moveTo(f.x * Q + 11, f.y * Q + 3);
                    x.quadraticCurveTo(f.x * Q + 18, f.y * Q + 5, f.x * Q + 15, f.y * Q + 11);
                    x.quadraticCurveTo(f.x * Q + 16, f.y * Q + 7, f.x * Q + 11, f.y * Q + 7);
                    x.fill();
                    S.forEach((s, i) => {
                        const a = s.x * Q + 1.5,
                            c = s.y * Q + 1.5,
                            g = x.createLinearGradient(a, c, a + Q, c + Q),
                            k = s.c || (i ? "#35c98a" : "#7dffb8");
                        g.addColorStop(0, "#fff");
                        g.addColorStop(0.28, k);
                        g.addColorStop(1, "#0b4a3a");
                        x.fillStyle = g;
                        x.beginPath();
                        redondo(x, a, c, Q - 4, Q - 4, i ? 5 : 7);
                        x.fill();
                        if (!i) {
                            x.fillStyle = "#06201b";
                            const [p, q] = d;
                            for (const o of [-1, 1]) {
                                x.beginPath();
                                x.arc(a + 8 + p * 3.6 + (q ? o * 3.6 : 0), c + 8 + q * 3.6 + (p ? o * 3.6 : 0), 2, 0, 7);
                                x.fill();
                            }
                        }
                    });
                    x.fillStyle = "#061112";
                    x.fillRect(0, 0, W, Q - 1);
                    for (let i = 0; i < 8; i++) {
                        x.fillStyle = L[i] != null ? CO[L[i]] : "#17302f";
                        x.globalAlpha = L.length && b % L.length === i ? 1 : 0.6;
                        x.fillRect(W / 2 - 62 + i * 16, 6, 12, 8);
                        x.globalAlpha = 1;
                    }
                    if (!solo) {
                        osd(x, dos("NOTAS ", "NOTES ") + pt, 8, 15, { s: 18 });
                        osd(x, dos("RÉCORD ", "BEST ") + (records.serpiente || 0), W - 8, 15, { a: "right", s: 18 });
                        if (fin) cartel(x, dos("SE ACABÓ EL COMPÁS", "THE BAR IS OVER"), pt + dos(" notas", " notes") + " · " + otraVez);
                    }
                },
            };
        },
    },

    laberinto: {
        nombre: ["Laberinto Fantasma", "Ghost Maze"],
        dice: ["Limpia los puntos antes de que te encuentren.", "Clear the dots before they find you."],
        manejo: "cruz",
        luz: "#8c82ff",
        crea(N) {
            const n = 11,
                D = [
                    [1, 0],
                    [0, 1],
                    [-1, 0],
                    [0, -1],
                ];
            let M,
                P,
                a,
                d,
                k,
                q,
                F,
                pt,
                tot,
                pz,
                t = 0,
                fin,
                msg;
            const libre = (x, y) => M[y] && M[y][x] === 0;
            const ini = () => {
                M = Array.from({ length: n }, () => Array(n).fill(1));
                const c = [[1, 1]];
                M[1][1] = 0;
                while (c.length) {
                    const [x, y] = c[c.length - 1],
                        o = D.filter(([p, r]) => {
                            const X = x + 2 * p,
                                Y = y + 2 * r;
                            return X > 0 && Y > 0 && X < n - 1 && Y < n - 1 && M[Y][X];
                        });
                    if (!o.length) {
                        c.pop();
                        continue;
                    }
                    const [p, r] = o[(Math.random() * o.length) | 0];
                    M[y + r][x + p] = 0;
                    M[y + 2 * r][x + 2 * p] = 0;
                    c.push([x + 2 * p, y + 2 * r]);
                }
                for (let i = 0; i < 16; i++) {
                    const x = (1 + Math.random() * (n - 2)) | 0,
                        y = (1 + Math.random() * (n - 2)) | 0;
                    if (M[y][x] && ((libre(x - 1, y) && libre(x + 1, y)) || (libre(x, y - 1) && libre(x, y + 1)))) M[y][x] = 0;
                }
                P = { x: 1.5, y: 1.5 };
                d = libre(2, 1) ? 0 : 1;
                a = (d * Math.PI) / 2;
                k = 0;
                q = null;
                F = [
                    [n - 2, n - 2],
                    [n - 2, 1],
                    [1, n - 2],
                ].map(([x, y], i) => ({ x: x + 0.5, y: y + 0.5, d: 0, k: 0, X: x, Y: y, i }));
                pz = new Set();
                for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (!M[y][x] && (x > 1 || y > 1)) pz.add(y * n + x);
                tot = pz.size;
                pt = 0;
                fin = 0;
                P.X = 1;
                P.Y = 1;
            };
            ini();
            const Z = new Float32Array(160);
            return {
                paso(dt, e, solo) {
                    t += dt;
                    if (fin) {
                        fin += dt;
                        if (fin > 1.5) ini();
                        return;
                    }
                    if (!solo && e.dir) {
                        const [p, r] = e.dir;
                        q = p ? (d + (p > 0 ? 1 : 3)) % 4 : r > 0 ? (d + 2) % 4 : null;
                        if (q != null && (k === 0 || q === (d + 2) % 4)) {
                            if (q === (d + 2) % 4 && k > 0) {
                                P.X += D[d][0];
                                P.Y += D[d][1];
                                k = 1 - k;
                                d = q;
                                q = null;
                            }
                        }
                    }
                    const mueve = (o, v, di) => {
                        o.k += v * dt;
                        while (o.k >= 1) {
                            o.X += D[o.d][0];
                            o.Y += D[o.d][1];
                            o.k -= 1;
                            di(o);
                        }
                        o.x = o.X + 0.5 + D[o.d][0] * o.k;
                        o.y = o.Y + 0.5 + D[o.d][1] * o.k;
                    };
                    /* el jugador: avanza solo, dobla en la siguiente esquina */
                    const cen = () => {
                        const id = P.Y * n + P.X;
                        if (pz.delete(id)) {
                            pt++;
                            if (!solo) N.nota(pt % 2 ? 523 : 587, { v: 0.045, d: 0.16 });
                            if (!pz.size) {
                                fin = 0.01;
                                msg = dos("¡LABERINTO LIMPIO!", "MAZE CLEARED!");
                                if (!solo) [523, 659, 784, 1047].forEach((f, i) => N.nota(f, { v: 0.1, en: i * 0.1, d: 0.8 }));
                            }
                        }
                        if (solo) {
                            const o = [0, 1, 2, 3].filter((i) => i !== (d + 2) % 4 && libre(P.X + D[i][0], P.Y + D[i][1]));
                            d = o.length ? o[(Math.random() * o.length) | 0] : (d + 2) % 4;
                        } else if (q != null && libre(P.X + D[q][0], P.Y + D[q][1])) {
                            d = q;
                            q = null;
                        } else if (!libre(P.X + D[d][0], P.Y + D[d][1])) {
                            /* si el pasillo solo dobla para un lado, sigue la curva */
                            const o = [(d + 1) % 4, (d + 3) % 4].filter((i) =>
                                libre(P.X + D[i][0], P.Y + D[i][1]),
                            );
                            if (o.length === 1) d = o[0];
                        }
                    };
                    if (k === 0) {
                        if (!solo && q != null && libre(P.X + D[q][0], P.Y + D[q][1])) {
                            d = q;
                            q = null;
                        }
                        if (libre(P.X + D[d][0], P.Y + D[d][1])) k = 1e-4;
                        else if (solo) cen();
                    }
                    if (k > 0) {
                        k += (solo ? 1.5 : 1.9) * dt;
                        if (k >= 1) {
                            P.X += D[d][0];
                            P.Y += D[d][1];
                            k = 0;
                            cen();
                            if (libre(P.X + D[d][0], P.Y + D[d][1])) k = 1e-4;
                        }
                    }
                    P.x = P.X + 0.5 + D[d][0] * k;
                    P.y = P.Y + 0.5 + D[d][1] * k;
                    let da = (d * Math.PI) / 2 - a;
                    da = ((((da + Math.PI) % TAU) + TAU) % TAU) - Math.PI;
                    a += da * Math.min(1, dt * 8.5);
                    for (const g of F) {
                        mueve(g, solo ? 0.9 : 1.05 + 0.12 * g.i, (o) => {
                            const op = [0, 1, 2, 3].filter((i) => i !== (o.d + 2) % 4 && libre(o.X + D[i][0], o.Y + D[i][1]));
                            if (!op.length) o.d = (o.d + 2) % 4;
                            else {
                                op.sort(
                                    (u, v) =>
                                        Math.hypot(o.X + D[u][0] - P.X, o.Y + D[u][1] - P.Y) - Math.hypot(o.X + D[v][0] - P.X, o.Y + D[v][1] - P.Y),
                                );
                                o.d = al() < 0.62 ? op[0] : op[(Math.random() * op.length) | 0];
                            }
                        });
                        if (!libre(g.X + D[g.d][0], g.Y + D[g.d][1]) && g.k < 0.02) {
                            const op = [0, 1, 2, 3].filter((i) => libre(g.X + D[i][0], g.Y + D[i][1]));
                            g.d = op[(Math.random() * op.length) | 0];
                            g.k = 0;
                        }
                        if (!solo && Math.hypot(g.x - P.x, g.y - P.y) < 0.5) {
                            fin = 0.01;
                            msg = dos("¡TE ENCONTRARON!", "THEY FOUND YOU!");
                            mejor("laberinto", pt);
                            [330, 247, 165].forEach((f, i) => N.nota(f, { v: 0.13, en: i * 0.13, d: 0.6 }));
                        }
                    }
                },
                pinta(x, solo) {
                    const g = x.createLinearGradient(0, 0, 0, H);
                    g.addColorStop(0, "#05030f");
                    g.addColorStop(0.5, "#140d33");
                    g.addColorStop(0.5, "#0b0820");
                    g.addColorStop(1, "#241a56");
                    x.fillStyle = g;
                    x.fillRect(0, 0, W, H);
                    const cx = Math.cos(a),
                        sy = Math.sin(a),
                        fx = -sy * 0.66,
                        fy = cx * 0.66;
                    for (let c = 0; c < 160; c++) {
                        const u = c / 80 - 1,
                            rx = cx + fx * u,
                            ry = sy + fy * u;
                        let X = P.x | 0,
                            Y = P.y | 0;
                        const dx = Math.abs(1 / rx),
                            dy = Math.abs(1 / ry),
                            sx = rx < 0 ? -1 : 1,
                            sz = ry < 0 ? -1 : 1;
                        let mx = (rx < 0 ? P.x - X : X + 1 - P.x) * dx,
                            my = (ry < 0 ? P.y - Y : Y + 1 - P.y) * dy,
                            l = 0,
                            i = 0;
                        while (i++ < 40) {
                            if (mx < my) {
                                mx += dx;
                                X += sx;
                                l = 0;
                            } else {
                                my += dy;
                                Y += sz;
                                l = 1;
                            }
                            if (M[Y]?.[X] !== 0) break;
                        }
                        const z = Math.max(0.05, l ? my - dy : mx - dx);
                        Z[c] = z;
                        const h = Math.min(900, (H * 0.92) / z),
                            y0 = H / 2 - h / 2;
                        let w = l ? P.x + z * rx : P.y + z * ry;
                        w -= Math.floor(w);
                        const s = Math.exp(-z * 0.26) * (l ? 0.78 : 1);
                        x.fillStyle = `rgb(${(36 * s + 6) | 0},${(26 * s + 5) | 0},${(92 * s + 14) | 0})`;
                        x.fillRect(c * 2, y0, 2, h);
                        const bo = w < 0.035 || w > 0.965,
                            e1 = Math.max(1, h * 0.022);
                        x.fillStyle = `rgba(${(120 + 80 * s) | 0},${(110 + 110 * s) | 0},255,${0.95 * s})`;
                        if (bo) x.fillRect(c * 2, y0, 2, h);
                        x.fillRect(c * 2, y0, 2, e1);
                        x.fillRect(c * 2, y0 + h - e1, 2, e1);
                        const m = (w * 4) % 1 < 0.06;
                        if (!bo) {
                            /* ladrillos y un símbolo de neón por muro */
                            x.globalAlpha = 0.2 * s + 0.05;
                            for (let f = 1; f < 6; f++) {
                                x.fillRect(c * 2, y0 + (h * f) / 6, 2, Math.max(1, h * 0.007));
                                if ((w * 3 + (f % 2) * 0.5) % 1 < 0.045) x.fillRect(c * 2, y0 + (h * (f - 1)) / 6, 2, h / 6);
                            }
                            x.globalAlpha = 1;
                            const S = (X * 7 + Y * 13) % 4,
                                p = (w - 0.5) / 0.24;
                            if (Math.abs(p) < 1 && S < 3) {
                                const q = Math.sqrt(1 - p * p),
                                    C = ["255,120,190", "90,235,255", "255,214,110"][S],
                                    al = (0.55 + 0.35 * Math.sin(t * 2 + X + Y)) * s;
                                x.fillStyle = `rgba(${C},${al})`;
                                const T = Math.max(1.5, h * 0.018);
                                if (S === 0) {
                                    x.fillRect(c * 2, H / 2 - h * 0.16 * q - h * 0.06, 2, T);
                                    x.fillRect(c * 2, H / 2 + h * 0.16 * q - h * 0.06, 2, T);
                                    if (Math.abs(Math.abs(p) - 0.9) < 0.1) x.fillRect(c * 2, H / 2 - h * 0.06 - h * 0.16 * q, 2, h * 0.32 * q);
                                } else if (S === 1) {
                                    x.fillRect(c * 2, H / 2 - h * 0.06 - h * 0.15 * (1 - Math.abs(p)), 2, T);
                                    x.fillRect(c * 2, H / 2 - h * 0.06 + h * 0.15 * (1 - Math.abs(p)), 2, T);
                                } else {
                                    x.fillRect(c * 2, H / 2 - h * 0.06 + h * 0.09 * Math.sin(p * 7 + t), 2, T * 1.2);
                                }
                            }
                        }
                    }
                    const S = [];
                    for (const id of pz) {
                        const X = (id % n) + 0.5,
                            Y = ((id / n) | 0) + 0.5;
                        S.push([X, Y, 0]);
                    }
                    for (const f of F) S.push([f.x, f.y, 1, f.i]);
                    const de = 1 / (fx * sy - cx * fy);
                    for (const s of S) {
                        const rx = s[0] - P.x,
                            ry = s[1] - P.y;
                        s.z = de * (-fy * rx + fx * ry);
                        s.u = de * (sy * rx - cx * ry);
                    }
                    S.sort((p, r) => r.z - p.z);
                    for (const s of S) {
                        if (s.z < 0.22 || s.z > 9) continue;
                        const X = (W / 2) * (1 + s.u / s.z),
                            c = (X / 2) | 0;
                        if (c < -12 || c > 172) continue;
                        const h = (H * 0.92) / s.z;
                        if (!s[2]) {
                            if (c < 0 || c > 159 || Z[c] < s.z) continue;
                            const r = Math.max(1, h * 0.034),
                                Y = H / 2 + h * 0.2;
                            x.globalAlpha = Math.exp(-s.z * 0.2);
                            x.fillStyle = "rgba(255,214,120,.35)";
                            x.beginPath();
                            x.arc(X, Y, r * 2.3, 0, 7);
                            x.fill();
                            x.fillStyle = "#fff1c4";
                            x.beginPath();
                            x.arc(X, Y, r, 0, 7);
                            x.fill();
                            x.globalAlpha = 1;
                        } else {
                            const o = c >= 0 && c < 160 ? Z[c] > s.z - 0.2 : Z[cl(c, 0, 159)] > s.z - 0.2;
                            if (!o) continue;
                            const w = h * 0.3,
                                Y = H / 2 + h * 0.05 + Math.sin(t * 3 + s[3]) * h * 0.03;
                            x.globalAlpha = cl(1.25 - s.z * 0.13, 0.15, 0.93);
                            const q = x.createLinearGradient(X, Y - w, X, Y + w * 1.25);
                            q.addColorStop(0, "#fff");
                            q.addColorStop(0.55, ["#bfe9ff", "#ffd0e6", "#d8ffc9"][s[3]]);
                            q.addColorStop(1, "rgba(150,130,255,0)");
                            x.fillStyle = q;
                            x.beginPath();
                            x.moveTo(X - w * 0.62, Y + w * 1.2);
                            x.bezierCurveTo(X - w * 0.95, Y - w * 0.2, X - w * 0.6, Y - w, X + w * 0.06, Y - w);
                            x.bezierCurveTo(X + w * 0.7, Y - w, X + w * 0.85, Y - w * 0.1, X + w * 0.5, Y + w * 1.25);
                            x.quadraticCurveTo(X + w * 0.3, Y + w * 0.8, X + w * 0.1, Y + w * 1.3);
                            x.quadraticCurveTo(X - w * 0.18, Y + w * 0.75, X - w * 0.62, Y + w * 1.2);
                            x.fill();
                            x.fillStyle = "#120a2c";
                            x.beginPath();
                            ovalo(x, X - w * 0.23, Y - w * 0.32, w * 0.13, w * 0.22, 0.15);
                            ovalo(x, X + w * 0.28, Y - w * 0.32, w * 0.13, w * 0.22, -0.15);
                            ovalo(x, X + w * 0.03, Y + w * 0.14, w * 0.13, w * 0.2, 0);
                            x.fill();
                            x.globalAlpha = 1;
                        }
                    }
                    if (!solo) {
                        osd(x, dos("PUNTOS ", "DOTS ") + pt + "/" + tot, 10, 20);
                        const c = 5,
                            o = W - n * c - 9,
                            p = 9;
                        x.fillStyle = "rgba(4,3,14,.6)";
                        x.fillRect(o - 3, p - 3, n * c + 6, n * c + 6);
                        for (let j = 0; j < n; j++)
                            for (let i = 0; i < n; i++)
                                if (M[j][i]) {
                                    x.fillStyle = "rgba(140,125,255,.55)";
                                    x.fillRect(o + i * c, p + j * c, c - 1, c - 1);
                                }
                        x.fillStyle = "#ffe08a";
                        x.beginPath();
                        x.arc(o + P.x * c - 0.5, p + P.y * c - 0.5, 2.3, 0, 7);
                        x.fill();
                        x.fillStyle = "#ff8fb4";
                        for (const f of F) x.fillRect(o + f.x * c - 2, p + f.y * c - 2, 3.4, 3.4);
                        if (fin) cartel(x, msg, dos("Otro laberinto en camino", "Another maze on its way"));
                    }
                },
            };
        },
    },

    selenite: {
        nombre: ["Selenite", "Selenite"],
        dice: ["Mantén apretado y sube o baja, como si cantaras: enciende cada cristal con su nota.", "Hold and move up or down, as if you were singing: light each crystal with its note."],
        manejo: "punta",
        luz: "#82f0ff",
        crea(N) {
            const n = 8,
                y = (i) => 200 - i * 21,
                HZ = [220, 247, 262, 294, 330, 349, 392, 440];
            let C = [],
                t = 0,
                ux = 190,
                pt = 0,
                ra = 0,
                Y = 130,
                vo = false,
                LI = [],
                P = [];
            const pon = () => {
                const u = C.length ? C[C.length - 1].i : 3,
                    i = cl(u + [-2, -1, 1, 2, 0][(Math.random() * 5) | 0], 0, 7);
                C.push({ x: ux, i, w: al(46, 82), l: 0, s: al() });
                ux += al(76, 112);
            };
            while (ux < 620) pon();
            const roca = [0, 1].map(() => Array.from({ length: 44 }, () => al(0.3, 1)));
            return {
                cierra() {
                    if (vo) N.voz(220, 0);
                },
                paso(dt, e, solo) {
                    t += dt;
                    const v = solo ? 46 : 52;
                    for (const c of C) c.x -= v * dt;
                    ux -= v * dt;
                    if (C[0].x + C[0].w < -30) C.shift();
                    while (ux < 620) pon();
                    const f = C.find((c) => c.x + c.w > 70),
                        canta = solo || e.ab;
                    const m = solo ? y(f && f.x < 120 ? f.i : (f || C[0]).i) + Math.sin(t * 5) * 2 : cl(e.y, 40, 212);
                    if (canta) Y += (m - Y) * Math.min(1, dt * (solo ? 5 : 16));
                    LI.push([70, Y, canta]);
                    for (const l of LI) l[0] -= v * dt;
                    while (LI.length && LI[0][0] < -4) LI.shift();
                    let to = null;
                    for (const c of C)
                        if (c.x < 70 && c.x + c.w > 70) {
                            if (canta && Math.abs(Y - y(c.i)) < 12) {
                                c.l = Math.min(1, c.l + dt * 1.9);
                                to = c;
                                if (al() < dt * 26) P.push([70 + al(-6, 8), Y, al(-26, 26), al(-60, -10), 0.9]);
                            }
                        }
                    for (const c of C)
                        if (!c.f && c.x + c.w < 70) {
                            c.f = 1;
                            if (!solo) {
                                if (c.l > 0.55) {
                                    pt++;
                                    ra++;
                                    mejor("selenite", pt);
                                    N.nota(HZ[c.i] * 2, { v: 0.07, d: 1.4 });
                                } else ra = 0;
                            }
                        }
                    P = P.filter((p) => {
                        p[0] += p[2] * dt - v * dt * 0.4;
                        p[1] += p[3] * dt;
                        return (p[4] -= dt) > 0;
                    });
                    /* la voz: la canta la consola del Estudio, y hay que sostenerla */
                    if (!solo) {
                        if (canta) {
                            const h = (200 - Y) / 21,
                                i = cl(Math.floor(h), 0, 6),
                                q = cl(h - i, 0, 1);
                            N.voz((to ? HZ[to.i] : HZ[i] * Math.pow(HZ[i + 1] / HZ[i], q)) * (1 + 0.006 * Math.sin(t * 34)), 0.1);
                        } else if (vo) N.voz(220, 0);
                        vo = canta;
                    }
                },
                pinta(x, solo) {
                    const g = x.createRadialGradient(150, 120, 20, 160, 120, 230);
                    g.addColorStop(0, "#1c3a5a");
                    g.addColorStop(0.6, "#0d1730");
                    g.addColorStop(1, "#05060f");
                    x.fillStyle = g;
                    x.fillRect(0, 0, W, H);
                    for (let k = 0; k < 2; k++) {
                        x.fillStyle = k ? "#0a0c1a" : "#121a33";
                        for (const s of [0, 1]) {
                            x.beginPath();
                            x.moveTo(-20, s ? H : 0);
                            for (let i = 0; i < 44; i++) {
                                const X = ((((i * 22 - t * (k ? 46 : 22)) % 968) + 968) % 968) - 40;
                                const h = (k ? 14 : 26) + roca[k][i] * (k ? 26 : 38);
                                x.moveTo(X - 16, s ? H : 0);
                                x.lineTo(X, s ? H - h : h);
                                x.lineTo(X + 16, s ? H : 0);
                            }
                            x.fill();
                        }
                    }
                    for (let i = 0; i < n; i++) {
                        x.fillStyle = "rgba(170,220,255,.07)";
                        x.fillRect(0, y(i), W, 1);
                    }
                    for (const c of C) {
                        const X = c.x,
                            Yc = y(c.i),
                            h = 11,
                            l = c.l;
                        brillo(x, X + c.w / 2, Yc, c.w * 0.7 + 20, "120,240,255", 0.1 + l * 0.5);
                        const q = x.createLinearGradient(X, Yc - h, X, Yc + h);
                        q.addColorStop(0, `rgba(${(190 + 65 * l) | 0},${(230 + 25 * l) | 0},255,${0.55 + 0.45 * l})`);
                        q.addColorStop(0.5, `rgba(${(70 + 150 * l) | 0},${(150 + 90 * l) | 0},${(210 + 45 * l) | 0},${0.5 + 0.45 * l})`);
                        q.addColorStop(1, `rgba(${(40 + 80 * l) | 0},${(70 + 120 * l) | 0},${(150 + 80 * l) | 0},.75)`);
                        x.fillStyle = q;
                        x.beginPath();
                        x.moveTo(X, Yc);
                        x.lineTo(X + 12, Yc - h);
                        x.lineTo(X + c.w - 15, Yc - h + 2);
                        x.lineTo(X + c.w, Yc + 1);
                        x.lineTo(X + c.w - 11, Yc + h);
                        x.lineTo(X + 14, Yc + h - 2);
                        x.closePath();
                        x.fill();
                        x.strokeStyle = `rgba(230,250,255,${0.4 + 0.6 * l})`;
                        x.lineWidth = 1;
                        x.stroke();
                        x.beginPath();
                        x.moveTo(X + 12, Yc - h);
                        x.lineTo(X + 22, Yc);
                        x.lineTo(X + 14, Yc + h - 2);
                        x.moveTo(X + 22, Yc);
                        x.lineTo(X + c.w - 22, Yc + 1);
                        x.lineTo(X + c.w - 15, Yc - h + 2);
                        x.moveTo(X + c.w - 22, Yc + 1);
                        x.lineTo(X + c.w - 11, Yc + h);
                        x.stroke();
                    }
                    x.lineCap = "round";
                    x.lineJoin = "round";
                    for (const [w, c] of [
                        [7, "rgba(255,190,240,.22)"],
                        [2.4, "#ffe3f6"],
                    ]) {
                        x.strokeStyle = c;
                        x.lineWidth = w;
                        x.beginPath();
                        let on = 0;
                        for (const l of LI) {
                            if (!l[2]) {
                                on = 0;
                                continue;
                            }
                            on ? x.lineTo(l[0], l[1]) : x.moveTo(l[0], l[1]);
                            on = 1;
                        }
                        x.stroke();
                    }
                    brillo(x, 70, Y, 24, "255,200,245", 0.8);
                    x.fillStyle = "#fff";
                    x.beginPath();
                    x.arc(70, Y, 4.4, 0, 7);
                    x.fill();
                    for (const p of P) {
                        x.fillStyle = `rgba(190,250,255,${p[4]})`;
                        x.fillRect(p[0], p[1], 2, 2);
                    }
                    if (!solo) {
                        osd(x, dos("CRISTALES ", "CRYSTALS ") + pt, 10, 20);
                        if (ra > 2) osd(x, dos("RACHA ", "STREAK ") + ra, W - 10, 20, { a: "right", c: "#ffd0f0" });
                    }
                },
            };
        },
    },

    automata: {
        nombre: ["Autómata", "Automaton"],
        dice: ["Pinta células. El botón A cambia la regla del mundo.", "Paint cells. The A button changes the rule of the world."],
        manejo: "punta",
        luz: "#be8cff",
        crea(N) {
            const w = 64,
                h = 48,
                R = [
                    [dos("VIDA", "LIFE"), "3", "23"],
                    [dos("ALTA VIDA", "HIGHLIFE"), "36", "23"],
                    [dos("DÍA Y NOCHE", "DAY AND NIGHT"), "3678", "34678"],
                    [dos("SEMILLAS", "SEEDS"), "2", ""],
                ];
            let r = 0,
                G = new Uint8Array(w * h),
                B = new Uint8Array(w * h),
                t = 0,
                ac = 0,
                ge = 0,
                q = 0,
                po = 0;
            const siembra = () => {
                for (let i = 0; i < G.length; i++) {
                    const X = (i % w) - w / 2,
                        Y = ((i / w) | 0) - h / 2;
                    G[i] = Math.abs(X) < 17 && Math.abs(Y) < 13 && al() < (r === 2 ? 0.5 : 0.36) ? 1 : 0;
                }
                ge = 0;
            };
            siembra();
            const punto = (X, Y) => {
                for (let j = -1; j <= 1; j++)
                    for (let i = -1; i <= 1; i++)
                        if (al() < 0.72) {
                            const a = (((X / 5) | 0) + i + w) % w,
                                b = (((Y / 5) | 0) + j + h) % h;
                            G[b * w + a] = 1;
                        }
            };
            return {
                paso(dt, e, solo) {
                    t += dt;
                    if (!solo) {
                        if (e.a) {
                            r = (r + 1) % 4;
                            siembra();
                            N.nota([330, 392, 440, 523][r], { v: 0.1, d: 0.7 });
                        }
                        if (e.ab) punto(e.x, e.y);
                    }
                    ac += dt;
                    if (ac < 0.075) return;
                    ac = 0;
                    ge++;
                    const [, b, s] = R[r],
                        nb = b.split("").reduce((a, c) => a | (1 << c), 0),
                        ns = s.split("").reduce((a, c) => a | (1 << c), 0);
                    let p = 0;
                    for (let y = 0; y < h; y++) {
                        const u = ((y + h - 1) % h) * w,
                            d = ((y + 1) % h) * w,
                            m = y * w;
                        for (let x = 0; x < w; x++) {
                            const l = (x + w - 1) % w,
                                k = (x + 1) % w,
                                c = !!G[u + l] + !!G[u + x] + !!G[u + k] + !!G[m + l] + !!G[m + k] + !!G[d + l] + !!G[d + x] + !!G[d + k],
                                v = G[m + x];
                            B[m + x] = v ? ((ns >> c) & 1 ? Math.min(250, v + 1) : 0) : (nb >> c) & 1 ? 1 : 0;
                            if (B[m + x]) p++;
                        }
                    }
                    [G, B] = [B, G];
                    q = Math.abs(p - po) < 3 ? q + 1 : 0;
                    po = p;
                    if (p < 8 || q > 46) {
                        if (solo) r = (r + 1) % 3;
                        if (solo || p < 1) siembra();
                        q = 0;
                    }
                },
                pinta(x, solo) {
                    x.fillStyle = "#0a0618";
                    x.fillRect(0, 0, W, H);
                    for (let y = 0; y < h; y++)
                        for (let i = 0; i < w; i++) {
                            const v = G[y * w + i];
                            if (!v) continue;
                            x.fillStyle = v < 2 ? "#fff" : v < 5 ? "#ffd8a8" : v < 12 ? "#f783ac" : v < 40 ? "#9775fa" : "#4c6ef5";
                            x.fillRect(i * 5 + 0.4, y * 5 + 0.4, 4.2, 4.2);
                        }
                    if (!solo) {
                        osd(x, dos("REGLA: ", "RULE: ") + R[r][0], 10, 20);
                        osd(x, "GEN " + ge, W - 10, 20, { a: "right" });
                    }
                },
            };
        },
    },

    marea: {
        nombre: ["Marea", "Tide"],
        dice: ["Un barquito de papel, del charco al mar. Salta lo que venga.", "A little paper boat, from the puddle to the sea. Jump over whatever comes."],
        manejo: "boton",
        luz: "#78c8ff",
        crea(N) {
            let t = 0,
                X = 0,
                v = 70,
                y = 0,
                vy = 0,
                air = false,
                O = [],
                uo = 300,
                fin = 0,
                go = [];
            const ola = (a, k = 0) => Math.sin(a * 0.021 + t * 1.1 + k) * 9 + Math.sin(a * 0.047 - t * 0.7 + k * 2) * 4;
            const ini = () => {
                X = 0;
                v = 70;
                O = [];
                uo = 300;
                fin = 0;
                y = 0;
                vy = 0;
            };
            return {
                paso(dt, e, solo) {
                    t += dt;
                    if (fin) {
                        fin += dt;
                        if (solo ? fin > 1 : fin > 1 && (e.toca || e.a)) ini();
                        return;
                    }
                    X += v * dt;
                    v = Math.min(150, v + dt * 1.5);
                    while (uo < X + W + 60) {
                        O.push({ x: uo, k: (Math.random() * 3) | 0 });
                        uo += al(130, 230);
                    }
                    if (O.length && O[0].x < X - 40) O.shift();
                    let s = (e.toca || e.a) && !solo;
                    if (solo) for (const o of O) if (o.x - X - 84 > 8 && o.x - X - 84 < v * 0.34) s = true;
                    if (s && !air) {
                        air = true;
                        vy = -150;
                        if (!solo) N.nota(587, { v: 0.08, d: 0.3 });
                    }
                    if (air) {
                        vy += 360 * dt;
                        y += vy * dt;
                        if (y > 0) {
                            y = 0;
                            air = false;
                            for (let i = 0; i < 10; i++) go.push([84 + al(-12, 12), 0, al(-40, 40), al(-90, -30), 0.7]);
                        }
                    }
                    go = go.filter((g) => {
                        g[0] += g[2] * dt;
                        g[1] += g[3] * dt;
                        g[3] += 220 * dt;
                        return (g[4] -= dt) > 0;
                    });
                    if (!solo)
                        for (const o of O)
                            if (Math.abs(o.x - X - 84) < 15 && y > -13) {
                                fin = 0.01;
                                mejor("marea", (X / 10) | 0);
                                [262, 220, 175].forEach((f, i) => N.nota(f, { v: 0.11, en: i * 0.12, d: 0.6 }));
                            }
                },
                pinta(x, solo) {
                    const m = cl(X / 6000, 0, 1),
                        g = x.createLinearGradient(0, 0, 0, H);
                    g.addColorStop(0, "#f7e3c8");
                    g.addColorStop(0.5, "#f3c3b0");
                    g.addColorStop(1, "#8fb6c9");
                    x.fillStyle = g;
                    x.fillRect(0, 0, W, H);
                    for (let i = 0; i < 7; i++) {
                        x.globalAlpha = 0.16;
                        x.fillStyle = ["#e88f7a", "#f0b27a", "#b79ac9"][i % 3];
                        x.beginPath();
                        ovalo(x, ((i * 71 - X * 0.05) % 420) + 30, 40 + (i % 3) * 22, 58, 17 + (i % 2) * 9, 0);
                        x.fill();
                    }
                    x.globalAlpha = 0.8;
                    x.fillStyle = "#fff3d8";
                    x.beginPath();
                    x.arc(238, 58, 22, 0, 7);
                    x.fill();
                    x.globalAlpha = 1;
                    const capa = (b, k, c, p) => {
                        x.globalAlpha = 0.55;
                        for (let j = 0; j < 2; j++) {
                            x.fillStyle = c;
                            x.beginPath();
                            x.moveTo(0, H);
                            for (let a = 0; a <= W; a += 6) x.lineTo(a, b + j * 5 + ola(a + X * p, k + j * 0.3));
                            x.lineTo(W, H);
                            x.fill();
                        }
                        x.globalAlpha = 1;
                    };
                    capa(136, 2, "#7fb3c4", 0.5);
                    capa(152, 1, "#4f93b0", 0.75);
                    const yb = 166 + ola(84 + X) + y,
                        an = air ? -0.16 : (ola(92 + X) - ola(76 + X)) / 18;
                    x.save();
                    x.translate(84, yb);
                    x.rotate(an);
                    x.fillStyle = "#fdfaf2";
                    x.beginPath();
                    x.moveTo(-27, -9);
                    x.lineTo(27, -9);
                    x.lineTo(16, 8);
                    x.lineTo(-16, 8);
                    x.fill();
                    x.fillStyle = "#e4dccb";
                    x.beginPath();
                    x.moveTo(0, -9);
                    x.lineTo(27, -9);
                    x.lineTo(16, 8);
                    x.lineTo(0, 8);
                    x.fill();
                    x.fillStyle = "#fffdf6";
                    x.beginPath();
                    x.moveTo(-14, -9);
                    x.lineTo(0, -31);
                    x.lineTo(0, -9);
                    x.fill();
                    x.fillStyle = "#d9cfba";
                    x.beginPath();
                    x.moveTo(14, -9);
                    x.lineTo(0, -31);
                    x.lineTo(0, -9);
                    x.fill();
                    x.strokeStyle = "rgba(90,70,50,.35)";
                    x.lineWidth = 0.9;
                    x.beginPath();
                    x.moveTo(-27, -9);
                    x.lineTo(0, 8);
                    x.lineTo(27, -9);
                    x.moveTo(0, -31);
                    x.lineTo(0, 8);
                    x.stroke();
                    x.strokeStyle = "#5f7ea8";
                    x.globalAlpha = 0.4;
                    for (let i = 0; i < 3; i++) {
                        x.beginPath();
                        x.moveTo(-20 + i * 2, -5 + i * 4);
                        x.lineTo(-5, -5 + i * 4);
                        x.stroke();
                    }
                    x.globalAlpha = 1;
                    x.restore();
                    for (const o of O) {
                        const a = o.x - X,
                            b = 166 + ola(a + X);
                        x.save();
                        x.translate(a, b);
                        x.rotate(Math.sin(t * 2 + o.x) * 0.14);
                        if (o.k === 0) {
                            x.fillStyle = "#c0522f";
                            x.beginPath();
                            x.moveTo(-15, 2);
                            x.quadraticCurveTo(-5, -13, 15, -3);
                            x.quadraticCurveTo(5, 7, -15, 2);
                            x.fill();
                            x.strokeStyle = "#7c2f18";
                            x.lineWidth = 1.2;
                            x.beginPath();
                            x.moveTo(-19, 4);
                            x.quadraticCurveTo(-2, -4, 13, -3);
                            x.stroke();
                        } else if (o.k === 1) {
                            x.fillStyle = "#8c1f2d";
                            x.beginPath();
                            ovalo(x, 0, 0, 13, 6, 0);
                            x.fill();
                            x.fillStyle = "#d2404f";
                            x.beginPath();
                            ovalo(x, 0, -2.5, 13, 6, 0);
                            x.fill();
                            x.fillStyle = "#ef8a94";
                            x.beginPath();
                            ovalo(x, -3, -4, 5.5, 2, 0);
                            x.fill();
                        } else {
                            x.fillStyle = "#6b7a70";
                            x.beginPath();
                            x.moveTo(-15, 8);
                            x.quadraticCurveTo(-13, -11, 1, -12);
                            x.quadraticCurveTo(15, -9, 16, 8);
                            x.fill();
                            x.fillStyle = "#8fa094";
                            x.beginPath();
                            x.moveTo(-11, 3);
                            x.quadraticCurveTo(-9, -8, 1, -9);
                            x.quadraticCurveTo(-3, -2, -11, 3);
                            x.fill();
                        }
                        x.restore();
                    }
                    capa(172, 0, "#2f7399", 1);
                    for (const q of go) {
                        x.fillStyle = `rgba(255,255,255,${q[4]})`;
                        x.beginPath();
                        x.arc(q[0], 168 + q[1], 2, 0, 7);
                        x.fill();
                    }
                    capa(196, 3, "#1f5377", 1.4);
                    if (!solo) {
                        osd(x, ((X / 10) | 0) + dos(" METROS", " METRES"), 10, 20, { c: "#1c4a68", b: "rgba(255,255,255,.6)" });
                        osd(x, dos("RÉCORD ", "BEST ") + (records.marea || 0), W - 10, 20, { a: "right", c: "#1c4a68", b: "rgba(255,255,255,.6)" });
                        if (fin) cartel(x, dos("SE HIZO SOPA", "IT TURNED TO SOUP"), ((X / 10) | 0) + dos(" metros", " metres") + " · " + otraVez);
                    }
                },
            };
        },
    },

};
