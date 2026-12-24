/*
    andromeda-consola: el sonido del Cubo. La consola del Estudio (acordes, platillos, caja, bombo y
    bajo, con su eco) y las notas sueltas que tocan las demás caras.

        andromeda-consola [NOMBRE APLICACIÓN]          toca, con ese nombre en el mezclador de Plasma
        andromeda-consola --wav ARCHIVO COMPASES       no toca nada: arma el archivo y termina

    Es un cliente de PipeWire: el sonido se calcula en su hilo de tiempo real, justo cuando la tarjeta
    lo pide, así que entre el dedo y la bocina no hay más espera que el buffer. Lee órdenes por la
    entrada, un renglón cada una, y cuando la cierran, termina. Por la salida cuenta cómo va, unas
    treinta veces por segundo:

        c PASO COMPÁS IZQUIERDA DERECHA        el paso que suena (-1 en pausa) y las dos agujas

    Órdenes:

        p BPM ECO MONITOR V×5 MUDO×5 ACORDE×4 PLATILLOS×16 CAJA×16 BOMBO×16 BAJO×16 BATERÍA
        t 1|0                       tocar o parar
        a NIVEL                     qué tan cerca está: 1 en el Estudio, menos desde otra cara
        d PISTA [VALOR]             oír una vez: 0 acorde, 1 platillo, 2 caja, 3 bombo, 4 bajo
        n HZ VOLUMEN DURA EN BRILLO una nota de campana dentro de EN segundos
        g VOLUMEN HZ                un golpe sordo
        v HZ VOLUMEN                una voz que canta y se desliza; con 0 calla (y sola, si nadie la sostiene)

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

#include <math.h>
#include <pipewire/pipewire.h>
#include <signal.h>
#include <spa/param/audio/format-utils.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#ifdef __SSE__
#include <xmmintrin.h>
#endif

#define SR 48000
#define BLOQUE 256
#define PI2 6.283185307179586f

static inline float acota(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
static inline float hz(float midi) { return 440.f * powf(2, (midi - 69) / 12); }

/* Azar propio: el mismo archivo sale siempre igual. */
static uint32_t semilla = 20261224;
static inline float azar(void) { semilla ^= semilla << 13; semilla ^= semilla >> 17; semilla ^= semilla << 5; return (float)(semilla >> 8) / 16777216.f; }

/* ── Lo que se toca ─────────────────────────────────────────────────────────── */
enum { ACORDES, PLATILLOS, CAJA, BOMBO, BAJO, PISTAS };
enum { NEBULOSA, VINILO, REACTOR };
static struct {
    int bpm, eco, monitor, vol[PISTAS], mudo[PISTAS], acorde[4], paso[PISTAS][16], bateria;
} P = {88, 34, 82, {62, 54, 74, 90, 82}, {0}, {0, 1, 2, 3}, {{0}}, NEBULOSA};

/* Lam Fa Do Sol Rem Mim y silencio: sus notas y la del bajo */
static const struct { int n[4], bajo; } ARMONIA[7] = {
    {{57, 64, 69, 72}, 33}, {{53, 60, 65, 69}, 29}, {{55, 60, 64, 72}, 36}, {{55, 62, 67, 71}, 31}, {{57, 62, 65, 74}, 38}, {{55, 59, 64, 71}, 28}, {{0}, 0}};
static const int SALTO[4] = {0, 0, 7, 12};       /* raíz, raíz, quinta y octava */
static const float GANANCIA[PISTAS] = {1.75f, 1.9f, 1.55f, 1.f, .60f}, LUGAR[PISTAS] = {-.12f, .34f, -.06f, 0, 0};

/* ── La batería: cada golpe se calcula una vez ──────────────────────────────── */
typedef struct { float *x; int n; } Muestra;
static Muestra KIT[3][PISTAS];
static const float METAL[6] = {205.3f * 8, 304.4f * 8, 369.6f * 8, 522.7f * 8, 540.f * 8, 800.f * 8};

static float metal(float t) { float s = 0; for (int i = 0; i < 6; i++) s += fmodf(t * METAL[i], 1) < .5f ? 1 : -1; return s / 6; }
static float granos(float v, float n) { return roundf(v * n) / n; }

static Muestra golpe(int bateria, int pista) {
    static const float DURA[3][3] = {{.16f, .42f, .62f}, {.11f, .30f, .42f}, {.13f, .32f, .40f}};
    Muestra m = {0, (int)(DURA[bateria][pista - 1] * SR)};
    m.x = malloc(sizeof(float) * m.n);
    float fase = 0, lp = 0, hp = 0, antes = 0;
#define FASE(f) (fase += (f) / SR, sinf(fase * PI2))
#define LP(v, k) (lp += ((v) - lp) * (k), lp)
#define HP(v, k) (hp = (k) * (hp + (v) - antes), antes = (v), hp)
    for (int i = 0; i < m.n; i++) {
        float t = (float)i / SR, r = azar() * 2 - 1, y = 0;
        switch (bateria * 10 + pista) {
        case NEBULOSA * 10 + BOMBO: y = tanhf((FASE(44 + 108 * expf(-t * 27)) * expf(-t * 4.9f) + r * expf(-t * 620) * .22f) * 1.5f) * .92f; break;
        case NEBULOSA * 10 + CAJA: {
            /* un aplauso: tres palmadas casi juntas y el cuarto que responde */
            float e = 0;
            for (int k = 0; k < 3; k++) { float d = k * .0115f; if (t >= d) e += expf(-(t - d) * 210) * .75f; }
            if (t > .03f) e += expf(-(t - .03f) * 14) * .52f;
            float a = HP(r, .74f);
            y = tanhf(LP(a, .60f) * e * 2.1f) * .8f;
        } break;
        case NEBULOSA * 10 + PLATILLOS: { float a = r * .75f + metal(t) * .35f; y = HP(a, .70f) * expf(-t * 34) * .42f; } break;
        case VINILO * 10 + BOMBO: { float a = FASE(50 + 95 * expf(-t * 24)) * expf(-t * 7.5f) * 1.9f; y = granos(tanhf(LP(a, .32f)), 48) * .95f; } break;
        case VINILO * 10 + CAJA: { float a = r * expf(-t * 19) * .95f + sinf(t * PI2 * 182) * expf(-t * 27) * .8f; y = granos(LP(a, .30f), 40) * 1.05f; } break;
        case VINILO * 10 + PLATILLOS: { float a = HP(r, .82f); y = LP(a, .55f) * expf(-t * 52) * .62f; } break;
        case REACTOR * 10 + BOMBO: y = tanhf((FASE(49 + 235 * expf(-t * 38)) * expf(-t * 6.4f) + r * expf(-t * 520) * .5f) * 3.1f) * .80f; break;
        case REACTOR * 10 + CAJA: { float a = HP(r, .72f); y = tanhf((a * expf(-t * 15) + sinf(t * PI2 * (196 + 80 * expf(-t * 60))) * expf(-t * 20) * .9f) * 1.7f) * .72f; } break;
        case REACTOR * 10 + PLATILLOS: { float a = metal(t) * .8f + r * .3f; y = HP(a, .62f) * expf(-t * 46) * .62f; } break;
        }
        int falta = m.n - i;
        m.x[i] = falta < 200 ? y * falta / 200 : y;
    }
    return m;
}

/* ── Voces ──────────────────────────────────────────────────────────────────── */
typedef struct { float g, k, a1, a2, a3, z1, z2; } Filtro;       /* de estado variable: aguanta que lo muevan */
static void afina(Filtro *f, float frecuencia, float q) { f->g = tanf(3.14159265f * acota(frecuencia, 20, 20000) / SR); f->k = 1 / q; f->a1 = 1 / (1 + f->g * (f->g + f->k)); f->a2 = f->g * f->a1; f->a3 = f->g * f->a2; }
static inline float pasa(Filtro *f, float x) { float v3 = x - f->z2, v1 = f->a1 * f->z1 + f->a2 * v3, v2 = f->z2 + f->a2 * f->z1 + f->a3 * v3; f->z1 = 2 * v1 - f->z1; f->z2 = 2 * v2 - f->z2; return v2; }

/* sierra sin los chirridos que mete una esquina tan filosa */
static inline float sierra(float *f, float d) {
    float t = *f, y = 2 * t - 1;
    if (t < d) { t /= d; y -= t + t - t * t - 1; } else if (t > 1 - d) { t = (t - 1) / d; y -= t * t + t + t + 1; }
    *f += d;
    if (*f >= 1) *f -= 1;
    return y;
}
static inline float triangulo(float *f, float d) { float y = 4 * fabsf(*f - .5f) - 1; *f += d; if (*f >= 1) *f -= 1; return y; }
static inline float seno(float *f, float d) { float y = sinf(*f * PI2); *f += d; if (*f >= 1) *f -= 1; return y; }

enum { LIBRE, DISPARO, V_BAJO, V_ACORDE, V_NOTA, V_GOLPE };
typedef struct {
    int tipo, pista, espera, i, dura, bateria;
    float v, r, pos, f[8], d[8], brillo;
    Muestra m;
    Filtro lp;
} Voz;
#define VOCES 48
static Voz V[VOCES];

static Voz *nueva(int tipo, int pista, float en) {
    Voz *w = &V[0];
    for (int i = 0; i < VOCES; i++) { if (V[i].tipo == LIBRE) { w = &V[i]; break; } if (V[i].i > w->i) w = &V[i]; }
    memset(w, 0, sizeof *w);
    w->tipo = tipo; w->pista = pista; w->espera = (int)(en * SR); w->bateria = P.bateria;
    return w;
}
static void dispara(int pista, float en, float v, float r) { Voz *w = nueva(DISPARO, pista, en); w->m = KIT[P.bateria][pista]; w->v = v; w->r = r; w->dura = (int)(w->m.n / r); }
static void bajo(int midi, float en, float dura) { Voz *w = nueva(V_BAJO, BAJO, en); w->dura = (int)(dura * SR); w->d[0] = w->d[1] = hz(midi) / SR; w->d[2] = hz(midi + 12) / SR; w->v = 1; }
static void acorde(int cual, float en, float dura) {
    if (cual < 0 || cual > 5) return;
    Voz *w = nueva(V_ACORDE, ACORDES, en);
    w->dura = (int)(dura * SR);
    for (int i = 0; i < 4; i++) { float f = hz(ARMONIA[cual].n[i]) / SR; w->d[i * 2] = f * powf(2, (-6 + i * 2) / 1200.f); w->d[i * 2 + 1] = f * powf(2, (5 - i) / 1200.f); w->f[i * 2] = azar(); w->f[i * 2 + 1] = azar(); }
}
static void nota(float frecuencia, float v, float dura, float en, float brillo) {
    static const float PARCIAL[4] = {1, 2, 3.01f, 5.4f};
    Voz *w = nueva(V_NOTA, -1, en);
    w->v = acota(v, 0, .5f); w->dura = (int)(acota(dura, .05f, 6) * SR); w->brillo = brillo;
    for (int i = 0; i < 4; i++) w->d[i] = acota(frecuencia, 20, 6000) * PARCIAL[i] / SR;
}

/* Una muestra de una voz. Las curvas son las de la maqueta: rampas rectas y caídas exponenciales. */
static float suena(Voz *w) {
    float t = (float)w->i / SR, D = (float)w->dura / SR, y = 0;
    int fin = w->dura, cada = !(w->i & 15);
    switch (w->tipo) {
    case DISPARO: {
        int a = (int)w->pos;
        if (a >= w->m.n - 1) { w->tipo = LIBRE; return 0; }
        float k = w->pos - a;
        y = (w->m.x[a] * (1 - k) + w->m.x[a + 1] * k) * w->v;
        w->pos += w->r;
        fin = 1 << 30;
    } break;
    case V_BAJO: {
        int R = w->bateria == REACTOR;
        if (cada) afina(&w->lp, (R ? 2100 : 1250) * powf(R ? 300.f / 2100 : 240.f / 1250, fminf(1, t / fminf(D, .36f))), R ? 4.f : 2.2f);
        float o = w->bateria == VINILO ? triangulo(&w->f[0], w->d[0]) : sierra(&w->f[0], w->d[0]);
        float cuerpo = pasa(&w->lp, o * .42f) + seno(&w->f[1], w->d[1]) + triangulo(&w->f[2], w->d[2]) * .34f * powf(.07f / .34f, fminf(1, t / fminf(D, .5f)));
        y = cuerpo * .62f * fminf(1, t / .008f) * fminf(1, (D - t) / .05f);
    } break;
    case V_ACORDE: {
        float arriba = w->bateria == REACTOR ? 2400 : 1500;
        if (cada) afina(&w->lp, t < D * .45f ? 520 + (arriba - 520) * t / (D * .45f) : 600 + (arriba - 600) * fmaxf(0, 1 - (t - D * .45f) / (D * .55f)), .75f);
        for (int i = 0; i < 4; i++) y += sierra(&w->f[i * 2], w->d[i * 2]) * .30f + triangulo(&w->f[i * 2 + 1], w->d[i * 2 + 1]) * .55f;
        y = pasa(&w->lp, y) * .17f * fminf(1, t / .16f) * (t < D * .82f ? 1 : fmaxf(0, 1 - (t - D * .82f) / (D * .18f + .22f)));
        fin = w->dura + (int)(.22f * SR);
    } break;
    case V_NOTA: {
        static const float FUERZA[4] = {1, .32f, .10f, .045f}, PARCIAL[4] = {1, 2, 3.01f, 5.4f};
        if (cada) afina(&w->lp, w->brillo * powf(500 / w->brillo, fminf(1, t / D)), .7f);
        for (int i = 0; i < 4; i++) y += seno(&w->f[i], w->d[i]) * FUERZA[i] * powf(.0005f / FUERZA[i], fminf(1, t * (1 + PARCIAL[i] * .35f) / D));
        y = pasa(&w->lp, y) * w->v * fminf(1, t / .006f) * powf(.0002f / fmaxf(w->v, .0003f), t / D) * fminf(1, (D - t) / .02f);
    } break;
    case V_GOLPE:
        y = seno(&w->f[0], w->d[0] * powf(.6f / 2.1f, fminf(1, t / .12f))) * w->v * powf(.0004f / fmaxf(w->v, .0005f), t / .32f);
        break;
    }
    if (++w->i >= fin) w->tipo = LIBRE;
    return y;
}

/* La voz de Selenite: un aire de vocal que sigue al dedo. Si dejan de mandarla, se apaga sola. */
static struct { float hz, v, quiereHz, quiereV, f1, f2; int vive; Filtro lp, boca; } canto = {.hz = 220, .quiereHz = 220};
static float canta(void) {
    if (canto.vive > 0) canto.vive--; else canto.quiereV = 0;
    canto.hz += (canto.quiereHz - canto.hz) * .0007f;
    canto.v += (canto.quiereV - canto.v) * (canto.quiereV > canto.v ? .0004f : .00023f);
    if (canto.v < 1e-5f) return 0;
    float o = pasa(&canto.lp, sierra(&canto.f1, canto.hz / SR) * .55f + triangulo(&canto.f2, canto.hz * 1.0035f / SR) * .75f);
    pasa(&canto.boca, o);
    return (o + canto.boca.z1 * 1.1f) * canto.v;
}

/* ── La consola ─────────────────────────────────────────────────────────────── */
static int tocando, paso, compas, faltan, oido = -1, oidoC;
static float *eco, ecoLp, duck = 1, sube, gComp = 1, ambiente = 1, mAmbiente = 1, mMonitor, mEco, g[PISTAS], polvo, *cinta;
static int ecoI, cintaI, cintaN;
#define ECO_MAX (SR * 2)
static float vu[2];

static void siguiente(void) {
    float dura = 60.f / P.bpm / 4, atraso = paso % 2 ? dura * (P.bateria == VINILO ? .17f : P.bateria == NEBULOSA ? .07f : 0) : 0;
    int c = P.acorde[compas % 4];
    if (paso == 0) acorde(c, atraso, dura * 16);
    if (P.paso[PLATILLOS][paso]) dispara(PLATILLOS, atraso, paso % 4 == 2 ? 1 : .62f + azar() * .14f, 1 + (azar() - .5f) * .03f);
    if (P.paso[CAJA][paso]) dispara(CAJA, atraso, paso % 4 == 0 ? 1 : .42f, 1);
    if (P.paso[BOMBO][paso]) { dispara(BOMBO, atraso, 1, 1); duck = .38f; sube = .62f / (fminf(.30f, dura * 3.2f) * SR); }
    if (P.paso[BAJO][paso] && c < 6) {
        int n = 1;
        while (n < 4 && !P.paso[BAJO][(paso + n) % 16]) n++;
        bajo(ARMONIA[c].bajo + SALTO[P.paso[BAJO][paso] & 3], atraso, dura * n * .92f);
    }
    oido = paso; oidoC = compas % 4;
    faltan = (int)(dura * SR);
    paso = (paso + 1) % 16;
    if (!paso) compas++;
}

static void bloque(float *sale, int n) {
    float quieroMon = powf(P.monitor / 100.f, 1.6f) * 1.6f, quieroEco = powf(P.eco / 100.f, 1.5f) * .75f, quiero[PISTAS];
    int atras = (int)acota(60.f / P.bpm * .75f * SR, 1, ECO_MAX - 1);
    for (int i = 0; i < PISTAS; i++) quiero[i] = P.mudo[i] ? 0 : powf(P.vol[i] / 100.f, 1.7f) * GANANCIA[i];
    float s0 = 0, s1 = 0;
    for (int k = 0; k < n; k++) {
        if (tocando && faltan-- <= 0) siguiente();
        float pista[PISTAS] = {0}, suelto = canta();
        for (int i = 0; i < VOCES; i++) {
            Voz *w = &V[i];
            if (w->tipo == LIBRE) continue;
            if (w->espera > 0) { w->espera--; continue; }
            float y = suena(w);
            if (w->pista < 0) suelto += y; else pista[w->pista] += y;
        }
        float a = 0, b = 0, manda = 0;
        for (int i = 0; i < PISTAS; i++) {
            g[i] += (quiero[i] - g[i]) * .001f;
            float y = pista[i] * g[i] * (i == ACORDES ? duck : 1), an = (LUGAR[i] + 1) * .7853982f;
            a += y * cosf(an) * 1.4142f * .7071f; b += y * sinf(an) * 1.4142f * .7071f;
            if (i < 3) manda += y;
        }
        if (duck < 1) duck = fminf(1, duck + sube);
        mEco += (quieroEco - mEco) * .0008f;
        float vuelve = eco[(ecoI - atras + ECO_MAX) % ECO_MAX];
        ecoLp += (vuelve - ecoLp) * .26f;
        eco[ecoI] = manda * mEco + ecoLp * .40f;
        ecoI = (ecoI + 1) % ECO_MAX;
        a += ecoLp * .7071f; b += ecoLp * .7071f;
        /* el polvo del vinilo: soplido y tronidos */
        float hay = tocando && P.bateria == VINILO ? .10f : 0;
        polvo += (hay - polvo) * .0002f;
        if (polvo > .0005f) { a += cinta[cintaI] * polvo * .7071f; b += cinta[(cintaI + 700) % cintaN] * polvo * .7071f; cintaI = (cintaI + 1) % cintaN; }
        /* el compresor del bus: junta todo sin aplastarlo */
        float pico = fmaxf(fabsf(a), fabsf(b)), db = pico > 1e-5f ? 20 * log10f(pico) : -100, baja = db > -15 ? powf(10, -(db + 15) * (1 - 1 / 3.2f) / 20) : 1;
        gComp += (baja - gComp) * (baja < gComp ? .0035f : .00013f);
        a *= gComp * 1.42f; b *= gComp * 1.42f;
        s0 += a * a; s1 += b * b;
        mMonitor += (quieroMon - mMonitor) * .001f;
        mAmbiente += (ambiente - mAmbiente) * .00008f;
        float m = mMonitor * mAmbiente;
        sale[k * 2] = tanhf(a * m + suelto); sale[k * 2 + 1] = tanhf(b * m + suelto);
    }
    /* las agujas miden la mezcla antes del monitor, y se mueven con su peso */
    for (int i = 0; i < 2; i++) { float s = fminf(1.35f, sqrtf((i ? s1 : s0) / n) * 3.3f), dt = (float)n / SR; vu[i] += (s - vu[i]) * (1 - expf(-dt * (s > vu[i] ? 13 : 6.5f))); }
}

/* ── Órdenes ────────────────────────────────────────────────────────────────── */
static int entero(char **p, int a, int b) { char *f; long v = strtol(*p, &f, 10); if (f == *p) return a; *p = f; return v < a ? a : v > b ? b : (int)v; }
static float decimal(char **p, float a, float b, float si) { char *f; float v = strtof(*p, &f); if (f == *p || !isfinite(v)) return si; *p = f; return acota(v, a, b); }

static void orden(char *r) {
    char *p = r + 1;
    switch (r[0]) {
    case 'p':
        P.bpm = entero(&p, 40, 220); P.eco = entero(&p, 0, 100); P.monitor = entero(&p, 0, 100);
        for (int i = 0; i < PISTAS; i++) P.vol[i] = entero(&p, 0, 100);
        for (int i = 0; i < PISTAS; i++) P.mudo[i] = entero(&p, 0, 1);
        for (int i = 0; i < 4; i++) P.acorde[i] = entero(&p, 0, 6);
        for (int i = PLATILLOS; i <= BAJO; i++) for (int k = 0; k < 16; k++) P.paso[i][k] = entero(&p, 0, i == BAJO ? 3 : 1);
        P.bateria = entero(&p, 0, 2);
        break;
    case 't': {
        int si = entero(&p, 0, 1);
        if (si && !tocando) { paso = compas = faltan = 0; }
        if (!si) { oido = -1; for (int i = 0; i < VOCES; i++) if (V[i].tipo == V_ACORDE && V[i].i < V[i].dura - SR / 5) { V[i].dura = V[i].i + SR / 5; V[i].espera = 0; } }
        tocando = si;
    } break;
    case 'a': ambiente = decimal(&p, 0, 1, 1); break;
    case 'd': {
        int i = entero(&p, 0, 4), v = entero(&p, 0, 127);
        if (i == ACORDES) acorde(v, 0, .9f); else if (i == BAJO) bajo(v ? v : 33, 0, .3f); else dispara(i, 0, 1, 1);
    } break;
    case 'n': { float f = decimal(&p, 20, 6000, 440), v = decimal(&p, 0, .5f, .1f), d = decimal(&p, .05f, 6, 1.7f), en = decimal(&p, 0, 4, 0), br = decimal(&p, 600, 12000, 3200); nota(f, v, d, en, br); } break;
    case 'v': canto.quiereHz = decimal(&p, 40, 2000, 220); canto.quiereV = decimal(&p, 0, .5f, 0); canto.vive = SR * 3 / 2; if (canto.v < 1e-4f) canto.hz = canto.quiereHz; break;
    case 'g': { float v = decimal(&p, 0, 1, .5f), f = decimal(&p, 20, 400, 74); Voz *w = nueva(V_GOLPE, -1, 0); w->v = v; w->d[0] = f * 2.1f / SR; w->dura = (int)(.36f * SR); } break;
    }
}

static void preparar(void) {
    for (int b = 0; b < 3; b++) for (int i = PLATILLOS; i <= BOMBO; i++) KIT[b][i] = golpe(b, i);
    eco = calloc(ECO_MAX, sizeof(float));
    afina(&canto.lp, 1500, .8f); afina(&canto.boca, 780, 3);
    cintaN = SR * 4; cinta = calloc(cintaN, sizeof(float));
    float l = 0;
    for (int i = 0; i < cintaN; i++) {
        l += ((azar() * 2 - 1) * .10f - l) * .25f;
        cinta[i] += l;
        if (azar() < .00011f) { float h = .3f + azar() * .7f; for (int k = 0; k < 32 && i + k < cintaN; k++) cinta[i + k] += (azar() * 2 - 1) * h * expf(-k / 6.f); }
    }
    for (int i = 0; i < PISTAS; i++) g[i] = P.mudo[i] ? 0 : powf(P.vol[i] / 100.f, 1.7f) * GANANCIA[i];
    mMonitor = powf(P.monitor / 100.f, 1.6f) * 1.6f; mEco = powf(P.eco / 100.f, 1.5f) * .75f;
}

/* Un WAV de 24 bits, con la cola del eco. El nivel, parejo: el pico queda a -1 dB. */
static int a_archivo(const char *ruta, int compases) {
    int uno = (int)(60.f / P.bpm / 4 * SR) * 16, n = uno * compases + SR * 3 / 2, bytes = n * 6;
    float *todo = malloc(sizeof(float) * 2 * (n + BLOQUE)), pico = 1e-6f;
    tocando = 1; P.monitor = 80; mMonitor = powf(.8f, 1.6f) * 1.6f;
    for (int i = 0; i < n; i += BLOQUE) { if (i >= uno * compases) tocando = 0; int k = i < uno * compases && i + BLOQUE > uno * compases ? uno * compases - i : BLOQUE; bloque(todo + i * 2, k); i += k - BLOQUE; }
    for (int i = 0; i < n * 2; i++) pico = fmaxf(pico, fabsf(todo[i]));
    FILE *f = fopen(ruta, "wb");
    if (!f) { perror(ruta); return 1; }
    uint32_t a4 = 36 + bytes, fmt = 16, tasa = SR, por = SR * 6, b4 = bytes; uint16_t uno16 = 1, can = 2, alin = 6, bits = 24;
    fwrite("RIFF", 1, 4, f); fwrite(&a4, 4, 1, f); fwrite("WAVEfmt ", 1, 8, f); fwrite(&fmt, 4, 1, f); fwrite(&uno16, 2, 1, f); fwrite(&can, 2, 1, f); fwrite(&tasa, 4, 1, f); fwrite(&por, 4, 1, f); fwrite(&alin, 2, 1, f); fwrite(&bits, 2, 1, f); fwrite("data", 1, 4, f); fwrite(&b4, 4, 1, f);
    for (int i = 0; i < n * 2; i++) { int32_t v = (int32_t)lrintf(todo[i] / pico * .891f * 8388607.f); unsigned char b[3] = {v & 255, (v >> 8) & 255, (v >> 16) & 255}; fwrite(b, 1, 3, f); }
    return fclose(f) ? 1 : 0;
}

/* ── En vivo ────────────────────────────────────────────────────────────────── */
static struct {
    struct pw_main_loop *bucle;
    struct pw_stream *flujo;
    size_t lleva;
    char renglones[4096];
    /* lo que el hilo de tiempo real deja a la vista */
    _Atomic int paso, compas;
    _Atomic float izquierda, derecha;
    int cuenta, dijo;
} vivo = {.paso = -1, .dijo = -2};

/* Corre en el hilo de tiempo real, cuando la tarjeta pide más. */
static void al_pedir(void *nada) {
    (void)nada;
    struct pw_buffer *b = pw_stream_dequeue_buffer(vivo.flujo);
    if (!b) return;
    struct spa_data *d = &b->buffer->datas[0];
    if (d->data) {
        uint32_t n = d->maxsize / (2 * sizeof(float));
        if (b->requested && b->requested < n) n = b->requested;
#ifdef __SSE__
        _mm_setcsr(_mm_getcsr() | 0x8040);       /* un eco que se apaga deja números diminutos, y esos son lentos */
#endif
        bloque(d->data, (int)n);
        *d->chunk = (struct spa_chunk){.offset = 0, .stride = 2 * sizeof(float), .size = n * 2 * sizeof(float)};
        atomic_store_explicit(&vivo.paso, oido, memory_order_relaxed);
        atomic_store_explicit(&vivo.compas, oidoC, memory_order_relaxed);
        atomic_store_explicit(&vivo.izquierda, vu[0], memory_order_relaxed);
        atomic_store_explicit(&vivo.derecha, vu[1], memory_order_relaxed);
    }
    pw_stream_queue_buffer(vivo.flujo, b);
}

static void al_cambiar(void *nada, enum pw_stream_state antes, enum pw_stream_state ahora, const char *error) {
    (void)nada; (void)antes;
    if (ahora == PW_STREAM_STATE_ERROR || ahora == PW_STREAM_STATE_UNCONNECTED) {
        if (error) fprintf(stderr, "andromeda-consola: %s\n", error);
        pw_main_loop_quit(vivo.bucle);           /* PipeWire se reinició: quien lo corre lo vuelve a encender */
    }
}

static int en_tiempo_real(struct spa_loop *l, bool a, uint32_t s, const void *texto, size_t largo, void *nada) {
    (void)l; (void)a; (void)s; (void)nada;
    char r[1024];
    if (largo < sizeof r) { memcpy(r, texto, largo); r[largo] = 0; orden(r); }
    return 0;
}

static void al_mandar(void *nada, int fd, uint32_t que) {
    (void)nada; (void)que;
    ssize_t k = read(fd, vivo.renglones + vivo.lleva, sizeof vivo.renglones - 1 - vivo.lleva);
    if (k <= 0) { pw_main_loop_quit(vivo.bucle); return; }
    vivo.lleva += k; vivo.renglones[vivo.lleva] = 0;
    char *a = vivo.renglones, *b;
    /* cada renglón pasa al otro hilo, que lo atiende entre un pedazo de sonido y el siguiente */
    while ((b = strchr(a, '\n'))) { if (b > a) pw_loop_invoke(pw_stream_get_data_loop(vivo.flujo), en_tiempo_real, 0, a, b - a, false, 0); a = b + 1; }
    vivo.lleva -= a - vivo.renglones; memmove(vivo.renglones, a, vivo.lleva);
    if (vivo.lleva >= sizeof vivo.renglones - 1) vivo.lleva = 0;
}

static void al_contar(void *nada, uint64_t veces) {
    (void)nada; (void)veces;
    int p = atomic_load_explicit(&vivo.paso, memory_order_relaxed), c = atomic_load_explicit(&vivo.compas, memory_order_relaxed);
    float a = atomic_load_explicit(&vivo.izquierda, memory_order_relaxed), b = atomic_load_explicit(&vivo.derecha, memory_order_relaxed);
    if (p == vivo.dijo && (++vivo.cuenta % 3 || (p < 0 && a < .001f && b < .001f))) return;
    vivo.dijo = p;
    if (printf("c %d %d %.3f %.3f\n", p, c, a, b) < 0 || fflush(stdout)) pw_main_loop_quit(vivo.bucle);
}

static void al_terminar(void *nada, int senal) { (void)nada; (void)senal; pw_main_loop_quit(vivo.bucle); }

static int en_vivo(const char *nombre, const char *aplicacion) {
    static const struct pw_stream_events OIDOS = {PW_VERSION_STREAM_EVENTS, .state_changed = al_cambiar, .process = al_pedir};
    uint8_t espacio[1024];
    struct spa_pod_builder arma = SPA_POD_BUILDER_INIT(espacio, sizeof espacio);
    const struct spa_pod *formato = spa_format_audio_raw_build(&arma, SPA_PARAM_EnumFormat, &SPA_AUDIO_INFO_RAW_INIT(.format = SPA_AUDIO_FORMAT_F32, .channels = 2, .rate = SR, .position = {SPA_AUDIO_CHANNEL_FL, SPA_AUDIO_CHANNEL_FR}));
    pw_init(0, 0);
    vivo.bucle = pw_main_loop_new(0);
    struct pw_loop *l = pw_main_loop_get_loop(vivo.bucle);
    vivo.flujo = pw_stream_new_simple(l, nombre, pw_properties_new(PW_KEY_MEDIA_TYPE, "Audio", PW_KEY_MEDIA_CATEGORY, "Playback", PW_KEY_MEDIA_ROLE, "Music", PW_KEY_NODE_NAME, "andromeda-consola", PW_KEY_NODE_DESCRIPTION, nombre,
        PW_KEY_MEDIA_NAME, nombre, PW_KEY_APP_NAME, aplicacion, PW_KEY_APP_ICON_NAME, "andromeda-consola", PW_KEY_NODE_LATENCY, "256/48000", NULL), &OIDOS, 0);
    pw_loop_add_signal(l, SIGTERM, al_terminar, 0);
    pw_loop_add_signal(l, SIGINT, al_terminar, 0);
    if (!vivo.flujo || pw_stream_connect(vivo.flujo, PW_DIRECTION_OUTPUT, PW_ID_ANY, PW_STREAM_FLAG_AUTOCONNECT | PW_STREAM_FLAG_MAP_BUFFERS | PW_STREAM_FLAG_RT_PROCESS, &formato, 1) < 0) {
        fputs("andromeda-consola: PipeWire no contesta\n", stderr);
        return 1;
    }
    pw_loop_add_io(l, 0, SPA_IO_IN | SPA_IO_HUP | SPA_IO_ERR, false, al_mandar, 0);
    struct spa_source *reloj = pw_loop_add_timer(l, al_contar, 0);
    struct timespec cada = {0, 11000000};
    pw_loop_update_timer(l, reloj, &cada, &cada, false);
    pw_main_loop_run(vivo.bucle);
    pw_stream_destroy(vivo.flujo);
    pw_main_loop_destroy(vivo.bucle);
    pw_deinit();
    return 0;
}

int main(int argc, char **argv) {
    static char renglon[1024];
    if (argc > 2 && !strcmp(argv[1], "--wav")) {
        while (fgets(renglon, sizeof renglon, stdin)) if (renglon[0] == 'p') { orden(renglon); break; }
        preparar();
        return a_archivo(argv[2], argc > 3 ? (int)acota(atoi(argv[3]), 1, 64) : 4);
    }
    preparar();
    return en_vivo(argc > 1 ? argv[1] : "Consola de ideas", argc > 2 ? argv[2] : "Andromeda");
}
