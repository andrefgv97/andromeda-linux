/*
 * objetos.c — los objetos que hay en las caras del Cubo, en volumen: vistos desde arriba, sobre una
 * mesa, o de frente, en una pared.
 *
 * Cada objeto es una fórmula de distancia (qué tan lejos queda la superficie más cercana) y un
 * rayo por muestra que camina hasta tocarla. La luz es una lámpara arriba a la izquierda, con
 * sombras suaves, y un cuarto en penumbra con una ventana redonda que se refleja en lo que brilla.
 *
 *     gcc -O3 -march=native -ffast-math -fopenmp -o objetos objetos.c -lm
 *     ./objetos taza 640 640 4 > taza.raw       RGBA de 16 bits por canal, sin premultiplicar
 *     ./objetos relieve:puerta 700 1400 3       dos imágenes seguidas, sin luz: ver «En relieve»
 *
 * El alfa trae al objeto y, debajo, su sombra sobre la mesa.
 *
 * SPDX-FileCopyrightText: 2026 Andromeda Linux
 * SPDX-License-Identifier: GPL-2.0-or-later
 */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { float x, y, z; } V;
static inline V v(float x, float y, float z) { V a = {x, y, z}; return a; }
static inline V mas(V a, V b) { return v(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V men(V a, V b) { return v(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline V por(V a, float k) { return v(a.x * k, a.y * k, a.z * k); }
static inline V mul(V a, V b) { return v(a.x * b.x, a.y * b.y, a.z * b.z); }
static inline float pun(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline float lar(V a) { return sqrtf(pun(a, a)); }
static inline V uni(V a) { return por(a, 1.f / (lar(a) + 1e-9f)); }
static inline float cl(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float mez(float a, float b, float t) { return a + (b - a) * t; }
static inline V mezv(V a, V b, float t) { return v(mez(a.x, b.x, t), mez(a.y, b.y, t), mez(a.z, b.z, t)); }
static inline float esc(float a, float b, float x) { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
static inline float hip(float a, float b) { return sqrtf(a * a + b * b); }
static inline float smin(float a, float b, float k) { float h = cl(.5f + .5f * (b - a) / k, 0, 1); return mez(b, a, h) - k * h * (1 - h); }
static inline float smax(float a, float b, float k) { return -smin(-a, -b, k); }

/* ── Ruido ─────────────────────────────────────────────────────────────────── */
static inline float az(int x, int y, int z) {
    uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u + (uint32_t)z * 2147483647u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return (float)((h ^ (h >> 16)) & 0xffffff) / 16777215.f;
}
static float ruido(V p) {
    int x = (int)floorf(p.x), y = (int)floorf(p.y), z = (int)floorf(p.z);
    float a = p.x - x, b = p.y - y, c = p.z - z;
    a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); c = c * c * (3 - 2 * c);
    float q[2];
    for (int k = 0; k < 2; k++)
        q[k] = mez(mez(az(x, y, z + k), az(x + 1, y, z + k), a), mez(az(x, y + 1, z + k), az(x + 1, y + 1, z + k), a), b);
    return mez(q[0], q[1], c);
}
static float nube(V p, int n) { float s = 0, a = .5f; for (int i = 0; i < n; i++) { s += a * ruido(p); p = por(p, 2.03f); a *= .5f; } return s; }
/* celdas: el grano del cuero. Entrega qué tan lejos queda la orilla de la celda */
static float celdas(V p) {
    int X = (int)floorf(p.x), Y = (int)floorf(p.y), Z = (int)floorf(p.z);
    float a = 9, b = 9;
    for (int i = -1; i < 2; i++) for (int j = -1; j < 2; j++) for (int k = -1; k < 2; k++) {
        V c = v(X + i + az(X + i, Y + j, Z + k), Y + j + az(Y + j, Z + k, X + i), Z + k + az(Z + k, X + i, Y + j));
        float d = lar(men(c, p));
        if (d < a) { b = a; a = d; } else if (d < b) b = d;
    }
    return b - a;
}

/* ── Formas ────────────────────────────────────────────────────────────────── */
static inline float caja2(float x, float y, float a, float b, float r) { x = fabsf(x) - a + r; y = fabsf(y) - b + r; return hip(fmaxf(x, 0), fmaxf(y, 0)) + fminf(fmaxf(x, y), 0) - r; }
static inline float cilindro(V p, float r, float h, float f) { return caja2(hip(p.x, p.y), p.z, r, h, f); }
static inline float dona(V p, float R, float r) { return hip(hip(p.x, p.y) - R, p.z) - r; }

enum { NADA, CERAMICA, ESMALTE, LACA, FERULA, GOMA, MADERA, GRAFITO, CUERO, ALUMINIO, ACERO, EMBLEMA, COJIN, ORO, PLASTICO, HULE, TRENZA, BAQUELITA, LATON, TORNEADO, HULE_NEGRO, RAYA, CROMO, NOGAL, PLASTICO_TV, BRONCE, BISEL, HUECO,
       PINTURA, HIERRO, PIZARRA, PINO, SEDA, OPALO, VITRAL, NEGRO, GIS, FIELTRO, ARRUGADO, ANODIZADO, ANODIZADO_NEGRO, PLASTICO_MATE, AMARILLO, ROJO, FIBRA, TELA, HOJAS, PAPEL };
static V TINTE = {.5f, .5f, .5f};                 /* el color del plástico, para lo que lo lleva */
typedef struct { float d; int m; } D;
static inline D une(D a, float d, int m) { if (d < a.d) { a.d = d; a.m = m; } return a; }

/* La taza de peltre: por fuera esmalte índigo salpicado, como las de campamento; por dentro, crema. */
static D taza(V p) {
    D o = {1e9f, NADA};
    float r = hip(p.x, p.y), z = p.z, R = 1.f + .035f * z;
    float fuera = caja2(r, z - .95f, R, .95f, .10f), dentro = caja2(r, z - 1.16f, R - .085f, 1.06f, .16f);
    float pared = fmaxf(fuera, -dentro), labio = hip(r - (R - .042f), z - 1.88f) - .058f;
    o = une(o, pared, r < R - .045f && z > .06f ? CERAMICA : ESMALTE);
    o = une(o, labio, ESMALTE);
    /* El asa nace del cuerpo: una cinta gruesa que sale arriba, da la vuelta y regresa abajo. */
    V q = v(p.x - .98f, p.y, p.z - 1.02f);
    float a = hip(fmaxf(q.x, -.2f) * .84f, q.z * .86f) - .60f, asa = hip(fmaxf(fabsf(a) - .035f, 0), fmaxf(fabsf(q.y) - .10f, 0)) - .062f;
    asa = fmaxf(asa, -(q.x + .06f));
    float u = smin(o.d, asa, .10f);
    if (asa < o.d + .02f && r > R - .02f) o.m = ESMALTE;
    o.d = r < R - .06f ? o.d : u;
    return o;
}

/* El lápiz: hexagonal, con su férula y su goma. Va de x = -4 (goma) a x = 4 (punta). Donde el cono
   del sacapuntas corta al hexágono, la laca termina en ondas: salen solas de la geometría. */
static D lapiz(V p) {
    D o = {1e9f, NADA};
    p.z -= .30f;
    float ay = fabsf(p.y), hex = fmaxf(ay * .8660254f + fabsf(p.z) * .5f, fabsf(p.z)) - .285f, r = hip(p.y, p.z);
    float cono = (r - (4.02f - p.x) * .245f) * .971f;
    hex = smin(hex, 9, .01f) - .012f;
    o = une(o, fmaxf(fmaxf(hex, cono), -p.x - 3.10f), hex > cono ? LACA : p.x > 3.42f ? GRAFITO : MADERA);
    /* la férula: un tubo con dos cinturas acanaladas */
    float c = fmaxf(esc(.13f, .10f, fabsf(p.x + 3.16f)), esc(.13f, .10f, fabsf(p.x + 3.52f)));
    float radio = .352f - .012f * c * (1 + cosf(p.x * 78.f)) - .012f * esc(.03f, 0, fabsf(p.x + 3.34f));
    o = une(o, (hip(fmaxf(r - radio + .015f, 0), fmaxf(fabsf(p.x + 3.34f) - .325f, 0)) - .015f) * .8f, FERULA);
    /* la goma, ya usada: se gastó más de un lado */
    float g = hip(fmaxf(-(p.x + 3.62f) - .30f - .05f * p.y, 0), fmaxf(r - .20f, 0)) - .11f;
    o = une(o, fmaxf(g, p.x + 3.62f), GOMA);
    return o;
}

/* Los audífonos, acostados: dos copas con su cojín, sus varillas y la diadema de cuero. */
static D audifonos(V p) {
    D o = {1e9f, NADA};
    float s = fabsf(p.x);
    V c = v(s - 1.02f, p.y + .74f, p.z);
    /* copa ovalada, un poco girada hacia afuera */
    float k = .966f, l = .2588f, X = c.x * k + c.y * l, Y = -c.x * l + c.y * k;
    float e = hip(X / .50f, Y / .64f), dr = (e - 1) * .50f;
    float copa = hip(fmaxf(dr + .11f, 0), fmaxf(fabsf(c.z - .30f) - .19f, 0)) - .11f;
    o = une(o, copa * .82f, CUERO);
    float plato = fmaxf((e - .70f) * .50f, fabsf(c.z - .575f) - .045f);
    plato = fmaxf(plato, -(hip((e - .60f) * .50f, c.z - .625f) - .022f));
    o = une(o, plato * .82f, ALUMINIO);
    o = une(o, fmaxf(hip(X, Y) - .115f, fabsf(c.z - .60f) - .040f), EMBLEMA);
    /* la horquilla de acero abraza la copa por arriba y sube hasta la diadema */
    float vx = s - 1.045f, vy = p.y - .02f;
    o = une(o, caja2(hip(vx, p.z - .32f), vy, .062f, .40f, .03f), ACERO);
    o = une(o, caja2(hip(vx, p.z - .32f), p.y + .16f, .115f, .10f, .04f), ACERO);
    /* la diadema: medio aro que arranca de las varillas, más ancho arriba */
    float yy = p.y - .30f, rr = hip(p.x, yy), an = atan2f(fmaxf(yy, 0), s), ancho = mez(.105f, .165f, esc(.1f, 1.3f, an));
    float aro = yy > 0 ? fabsf(rr - 1.045f) : hip(s - 1.045f, 0);
    float dia = hip(fmaxf(aro - ancho + .07f, 0), fmaxf(fabsf(p.z - .32f) - .085f, 0)) - .07f;
    dia = fmaxf(dia, -yy - .02f);
    o = une(o, dia, CUERO);
    return o;
}

static inline float caja3(V p, float a, float b, float c, float r) {
    V q = v(fabsf(p.x) - a + r, fabsf(p.y) - b + r, fabsf(p.z) - c + r);
    return lar(v(fmaxf(q.x, 0), fmaxf(q.y, 0), fmaxf(q.z, 0))) + fminf(fmaxf(q.x, fmaxf(q.y, q.z)), 0) - r;
}

/* Un dado de laca con sus puntos de oro: el número de la cara en la que estás. */
static int NUMERO = 5;
static D dado(V p) {
    D o = {1e9f, NADA};
    V q = v(p.x * .9659f + p.y * .2588f, -p.x * .2588f + p.y * .9659f, p.z - .5f);
    float d = smin(caja3(q, .5f, .5f, .5f, .10f), 9, .01f), hoyo = 1e9f, l = .235f;
    int n = NUMERO;
    if (n & 1) hoyo = fminf(hoyo, lar(men(q, v(0, 0, .555f))));
    if (n > 1) hoyo = fminf(hoyo, fminf(lar(men(q, v(-l, -l, .555f))), lar(men(q, v(l, l, .555f)))));
    if (n > 3) hoyo = fminf(hoyo, fminf(lar(men(q, v(-l, l, .555f))), lar(men(q, v(l, -l, .555f)))));
    if (n == 6) hoyo = fminf(hoyo, fminf(lar(men(q, v(-l, 0, .555f))), lar(men(q, v(l, 0, .555f)))));
    hoyo -= .108f;
    o = une(o, fmaxf(d, -hoyo), -hoyo > d - .001f ? ORO : LACA);
    return o;
}

/* El cable de red, con su clavija: por aquí llega el internet cuando está conectado. */
static D clavija(V p) {
    D o = {1e9f, NADA};
    V q = v(p.x, p.y, p.z - .20f);
    float cuerpo = caja3(q, .44f, .20f, .15f, .025f);
    /* ocho contactos en ranuras, y el escalón donde entra el cable */
    float r = fabsf(q.y * 22.f - floorf(q.y * 22.f) - .5f), ranura = caja3(v(q.x + .33f, q.y, q.z - .15f), .115f, .168f, .035f, .004f);
    o = une(o, fmaxf(cuerpo, -ranura), PLASTICO);
    o = une(o, fmaxf(caja3(v(q.x + .33f, q.y, q.z - .125f), .110f, .165f, .012f, .004f), (r - .26f) / 22.f), ORO);
    /* la lengüeta que hace clic */
    V k = v(q.x - .10f, q.y, q.z - .205f - .11f * esc(-.35f, .55f, q.x));
    o = une(o, caja3(k, .40f, .075f, .020f, .015f) * .9f, PLASTICO);
    /* la bota de hule, con sus anillos */
    float t = esc(.40f, 1.10f, q.x), w = mez(.215f, .125f, t), h = mez(.165f, .125f, t);
    float bota = caja3(v(q.x - .74f, q.y, q.z), .36f, w - .012f * (cosf(q.x * 58.f) > .2f) * (q.x > .52f && q.x < .98f), h, .09f);
    o = une(o, bota * .8f, HULE);
    /* el cable: sale derecho, da la curva y se va por la orilla */
    float R = 1.05f, X = p.x - 1.05f, Y = p.y + R, z = p.z - mez(.20f, .10f, esc(1.f, 2.2f, p.x));
    float c = Y > 0 && X > 0 ? hip(hip(X, Y) - R, z) : X <= 0 ? hip(p.y, z) : hip(X - R, z);
    if (X <= 0) c = fmaxf(c, .9f - p.x);
    o = une(o, c - .092f, TRENZA);
    return o;
}
/* Y dónde se conecta: una placa de latón con su caja de baquelita. */
static D enchufe(V p) {
    D o = {1e9f, NADA};
    o = une(o, caja3(v(p.x, p.y, p.z - .03f), .50f, .56f, .045f, .03f), LATON);
    for (int i = -1; i < 2; i += 2) {
        V q = v(p.x + .02f, p.y - i * .455f, p.z - .075f);
        float cab = fmaxf(lar(v(q.x, q.y, q.z + .075f)) - .115f, -q.z), ran = caja2(q.x * .8f + q.y * .6f, q.z - .04f, .012f, .030f, 0);
        o = une(o, fmaxf(cab, -ran), ACERO);
    }
    float caja = caja3(v(p.x, p.y, p.z - .23f), .36f, .315f, .225f, .05f), boca = caja3(v(p.x - .36f, p.y, p.z - .20f), .34f, .215f, .170f, .01f);
    o = une(o, fmaxf(caja, -boca), BAQUELITA);
    return o;
}

/* La perilla de la consola: falda de hule estriado y tapa de aluminio torneado. La raya que marca
   dónde va no está aquí: gira aparte, y la luz se queda en su lugar. */
static D perilla(V p) {
    D o = {1e9f, NADA};
    float r = hip(p.x, p.y), an = atan2f(p.y, p.x), estria = .022f * fabsf(cosf(an * 26)) * esc(.62f, .50f, p.z);
    o = une(o, caja2(r - estria, p.z - .29f, .975f - .05f * p.z, .29f, .07f) * .8f, HULE_NEGRO);
    float tapa = caja2(r, p.z - .45f, .80f, .36f, .06f), hondo = p.z - .785f - .022f * r * r;
    o = une(o, smin(tapa, 9, .01f) > hondo ? tapa : fmaxf(tapa, hondo), TORNEADO);
    return o;
}
/* El botón de un fader acostado: hule con estrías para el dedo y su raya blanca. */
static D fader(V p) {
    D o = {1e9f, NADA};
    float hondo = .060f * esc(.62f, .0f, fabsf(p.x)), z = p.z - .20f;
    float d = caja3(v(p.x, p.y, z + hondo * .5f), .60f - .10f * p.z, .34f, .20f - hondo * .5f, .06f);
    d += .012f * cosf(p.x * 44.f) * esc(.10f, .16f, fabsf(p.x)) * esc(.56f, .48f, fabsf(p.x)) * esc(.10f, .25f, p.z);
    o = une(o, d * .8f, fabsf(p.x) < .034f && p.z > .16f ? RAYA : HULE_NEGRO);
    return o;
}
/* Un tornillo de cruz. Cada quien lo apretó hasta donde quiso. */
static float GIRO = .4f;
static D tornillo(V p) {
    D o = {1e9f, NADA};
    float c = cosf(GIRO), s = sinf(GIRO), cab = fmaxf(lar(v(p.x, p.y, p.z + 1.05f)) - 1.42f, -p.z), X = p.x * c + p.y * s, Y = -p.x * s + p.y * c;
    cab = fmaxf(cab, hip(p.x, p.y) - .92f);
    float cruz = fmaxf(fminf(caja2(X, Y, .56f, .105f, .02f), caja2(X, Y, .105f, .56f, .02f)), .10f - p.z);
    o = une(o, fmaxf(cab, -cruz) * .8f, ACERO);
    return o;
}

/* Una palanca de equipo viejo: tuerca, casquillo con rosca y el bate de acero, arriba o abajo. */
static float LADO = 1;
static D palanca(V p) {
    D o = {1e9f, NADA};
    float ax = fabsf(p.x), ay = fabsf(p.y), hex = fmaxf(ax * .8660254f + ay * .5f, ay) - .50f;
    o = une(o, smin(hip(fmaxf(hex + .05f, 0), fmaxf(fabsf(p.z - .09f) - .04f, 0)) - .05f, 9, .01f), ACERO);
    float r = hip(p.x, p.y), casq = fmaxf(caja2(r + .010f * sinf(p.z * 95.f), p.z - .20f, .30f, .20f, .03f), -caja2(r, p.z - .42f, .205f, .10f, .03f));
    o = une(o, casq * .85f, ACERO);
    /* el bate: delgado abajo y gordo en la punta, inclinado 24 grados */
    V q = v(p.x, p.y, p.z - .22f); float c = .9135f, s = .4067f * LADO, Y = q.y * c - q.z * s, Z = q.y * s + q.z * c;
    float h = cl(Z / 1.35f, 0, 1), g = mez(.085f, .185f, esc(0, 1, h));
    o = une(o, (hip(hip(q.x, Y), Z - h * 1.35f) - g) * .85f, CROMO);
    return o;
}

/* ── Las teles de la pared de Juegos, de frente ────────────────────────────── */
/* Caja de esquinas redondas vista de frente, con su grueso y el filo suave */
static inline float losa(float x, float y, float z, float a, float b, float r, float z0, float z1, float f) {
    float d = caja2(x, y, a, b, r), c = (z0 + z1) * .5f, h = (z1 - z0) * .5f;
    float u = d + f, w = fabsf(z - c) - h + f;
    return hip(fmaxf(u, 0), fmaxf(w, 0)) + fminf(fmaxf(u, w), 0) - f;
}
static int TELE = 0;                             /* 0 consola de nogal, 1 redonda de plástico, 2 portátil */
/* el hueco de la pantalla: 4 a 3, con los lados un poco panzones */
static inline float boca(float x, float y, float mas) {
    x += .47f; y -= .02f;
    float X = x / (1 + .045f * (1 - y * y)), Y = y / (1 + .050f * (1 - x * x * .6f));
    return caja2(X, Y, 1.16f + mas, .88f + mas, .20f + mas * .8f);
}
static D perillas(D o, V p, float x, float y, float r, int cromo) {
    V q = v(p.x - x, p.y - y, p.z); float d = hip(q.x, q.y), an = atan2f(q.y, q.x);
    o = une(o, caja2(d - .010f * fabsf(cosf(an * 17)) * esc(1.16f, 1.06f, q.z), q.z - 1.02f, r, .13f, .03f) * .8f, cromo ? CROMO : BAQUELITA);
    o = une(o, caja2(d, q.z - 1.12f, r * .62f, .09f, .03f), cromo ? TORNEADO : CROMO);
    /* el dedo de la perilla, que dice en qué canal está */
    float g = y > .4f ? .7f : -.9f, X = q.x * cosf(g) + q.y * sinf(g), Y = -q.x * sinf(g) + q.y * cosf(g);
    o = une(o, caja3(v(X, Y, q.z - 1.20f), r * .94f, r * .17f, .075f, .03f), cromo ? CROMO : BAQUELITA);
    o = une(o, caja3(v(X - r * .62f, Y, q.z - 1.262f), r * .22f, .012f, .016f, .004f), RAYA);
    return o;
}
static D tele(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y, z = p.z, hueco = boca(x, y, 0), cueva = boca(x, y, .05f);
    if (TELE == 0) {
        float mueble = losa(x, y, z, 2.f, 1.42f, .11f, 0, 1.f, .06f), hondo = losa(x, y, z, 1.87f, 1.29f, .05f, .90f, 1.4f, .01f);
        o = une(o, fmaxf(fmaxf(mueble, -hondo), -cueva), NOGAL);
        o = une(o, fmaxf(losa(x, y, z, 1.88f, 1.30f, .05f, .5f, .915f, .01f), -cueva), z > .9f && x > 1.02f ? BRONCE : BAQUELITA);
        /* un junquillo de latón donde el mueble se encuentra con el frente */
        o = une(o, hip(fabsf(caja2(x, y, 1.855f, 1.275f, .05f)) - .004f, z - .925f) - .017f, LATON);
        float marco = boca(x, y, .15f);
        o = une(o, smax(hip(fmaxf(marco + .06f, 0), fmaxf(z - .98f, 0)) - .06f, fmaxf(-hueco, .35f - z), .05f), BISEL);
        /* la rejilla de la bocina */
        float r = losa(x - 1.44f, y + .62f, z, .33f, .56f, .05f, .5f, .945f, .02f);
        if (r < .1f) { float s = fabsf(fmodf(y * 11.f + 100.f, 1.f) - .5f) / 11.f - .024f; o = une(o, fmaxf(r, -fmaxf(fmaxf(s, .80f - z), fabsf(x - 1.44f) - .28f)) * .9f, z < .90f ? BAQUELITA : LATON); } else o = une(o, r, LATON);
        o = perillas(perillas(o, v(x, y, z), 1.44f, .82f, .25f, 0), v(x, y, z), 1.44f, .23f, .25f, 0);
    } else {
        int g = TELE == 1;
        float R = g ? .50f : .22f, H = g ? 1.42f : 1.36f, Y = g ? y : y + .06f;
        float cuerpo = losa(x, Y, z, 2.f, H, R, 0, 1.02f, g ? .20f : .10f);
        /* un canal alrededor del frente, donde se juntan las dos mitades */
        float canal_ = hip(caja2(x, Y, 1.93f, H - .07f, R - .05f), z - 1.0f) - (g ? .0f : .022f);
        if (!g) cuerpo = fmaxf(cuerpo, -canal_);
        float costado = losa(x - 1.44f, Y, z, .37f, g ? 1.06f : 1.12f, g ? .33f : .10f, .93f, 1.5f, .05f);
        o = une(o, fmaxf(fmaxf(cuerpo, -smin(costado, 9, .01f)), -cueva), PLASTICO_TV);
        float marco = boca(x, y, .15f);
        o = une(o, smax(hip(fmaxf(marco + .07f, 0), fmaxf(z - 1.03f, 0)) - .07f, fmaxf(-hueco, .35f - z), .05f), BISEL);
        o = une(o, hip(fmaxf(fabsf(boca(x, y, .165f)) - .006f, 0), z - 1.03f) - .016f, CROMO);
        float s = losa(x - 1.44f, Y + .60f, z, .24f, .40f, .05f, .5f, .955f, .02f);
        if (s < .1f) { float q = fabsf(fmodf(y * 12.f + 100.f, 1.f) - .5f) / 12.f - .022f; o = une(o, fmaxf(s, -fmaxf(fmaxf(q, .80f - z), fabsf(x - 1.44f) - .20f)) * .9f, z < .92f ? BAQUELITA : CROMO); } else o = une(o, s, CROMO);
        o = perillas(perillas(o, v(x, y, z - .02f), 1.44f, .70f, .205f, 1), v(x, y, z - .02f), 1.44f, .17f, .205f, 1);
        if (!g) {
            /* la antena de conejo: su base, dos varillas que nacen de ella y sus puntas */
            o = une(o, losa(x - .1f, y - 1.33f, z, .30f, .11f, .08f, .30f, .74f, .05f), BAQUELITA);
            for (int k = -1; k < 2; k += 2) {
                V a = v(.1f + k * .10f, 1.38f, .52f), b = v(.1f + k * .78f, 2.24f, .52f), ab = men(b, a), ap = men(p, a);
                float h = cl(pun(ap, ab) / pun(ab, ab), 0, 1); V c = men(ap, por(ab, h));
                o = une(o, lar(c) - mez(.026f, .014f, floorf(h * 3.01f) / 3), CROMO);
                o = une(o, lar(men(p, b)) - .042f, CROMO);
            }
        }
    }
    /* el vidrio va aparte: aquí solo se deja pasar la mirada */
    if (z > .1f) o = une(o, fmaxf(hueco - .012f, fabsf(z - .52f) - .02f), HUECO);
    return o;
}

/* ── El teatro vacío de Phantom, de frente. Cien pixeles de su plano por unidad ── */
/* Un cerrojo: la placa ovalada, el ojo de la cerradura y su tapa, que cuelga de un remache y gira. */
static float ABRE = 0;
static D cerrojo(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y, z = p.z, ovalo = caja2(x, y, .50f, .82f, .48f);
    float ojo = fminf(hip(x, y + .02f) - .105f, fmaxf(fabsf(x) - mez(.040f, .080f, cl((-.02f - y) / .30f, 0, 1)), fabsf(y + .17f) - .16f));
    float placa = hip(fmaxf(ovalo + .04f, 0), fmaxf(fabsf(z - .04f) - .02f, 0)) - .04f;
    o = une(o, fmaxf(placa, -ojo), LATON);
    o = une(o, hip(ovalo + .055f, z - .085f) - .030f, LATON);
    o = une(o, hip(fmaxf(fabsf(ojo - .035f) - .006f, 0), z - .080f) - .020f, LATON);
    if (ojo < .02f) o = une(o, fmaxf(ojo - .01f, fabsf(z - .005f) - .01f), NEGRO);
    for (int i = -1; i < 2; i += 2) {
        V q = v(x, y - i * .645f, z - .055f); float c = i < 0 ? .8f : .35f, s = sqrtf(1 - c * c);
        o = une(o, fmaxf(fmaxf(lar(v(q.x, q.y, q.z + .05f)) - .115f, -q.z), -caja2(q.x * c + q.y * s, q.z - .07f, .011f, .025f, 0)), ACERO);
    }
    float a = ABRE * 1.95f, ca = cosf(a), sa = sinf(a), X = x * ca + (y - .40f) * sa, Y = -x * sa + (y - .40f) * ca;
    float gota = smin(hip(X, Y) - .115f, (hip(X / .210f, (Y + .47f) / .315f) - 1) * .210f, .16f), panza = .035f * esc(.0f, -.16f, gota);
    o = une(o, (hip(fmaxf(gota + .025f, 0), fmaxf(fabsf(z - .150f - panza * .5f) - .012f - panza * .5f, 0)) - .025f) * .8f, ORO);
    o = une(o, lar(v(X, Y + .80f, z - .155f)) - .055f, ORO);
    o = une(o, fmaxf(lar(v(X, Y, z - .14f)) - .085f, .14f - z), ACERO);
    return o;
}

/* La puerta de los artistas: cinco tablones pintados, herrajes, y una placa abajo para las patadas. */
static D puerta(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y, z = p.z, t = (x + 1.45f) / .58f, junta = (.5f - fabsf(t - floorf(t) - .5f)) * .58f;
    float hondo = .040f * esc(.034f, .004f, junta) * (fabsf(x) < 1.40f);
    o = une(o, caja3(v(x, y, z - .10f + hondo), 1.45f, 3.20f, .10f, .012f) * .8f, PINTURA);
    /* el marco no pasa por abajo: ahí está el piso */
    float hoja = fmaxf(fabsf(x) - 1.465f, fabsf(y + .5f) - 3.715f), alto = .17f + .05f * esc(.03f, .05f, hoja) - .06f * esc(.10f, .125f, hoja) + .045f * esc(.195f, .22f, hoja);
    float marco = fmaxf(fmaxf(-hoja, hoja - .27f), fmaxf(z - alto, -3.2f - y));
    o = une(o, (marco - .008f) * .8f, PINTURA);
    for (int i = -1; i < 2; i += 2) {
        float Y = y - (i > 0 ? 2.62f : -2.28f), punta = fmaxf(fabsf(Y) * .72f - (x + 1.42f) * .70f, 0);
        o = une(o, caja3(v(x - .04f, Y, z - .215f), 1.40f, .092f, .028f, .018f) * .9f + punta * .5f, HIERRO);
        float k = cl(floorf(t), 0, 4), bx = x - (-1.45f + (k + .5f) * .58f);
        o = une(o, fmaxf(lar(v(bx, Y, z - .215f)) - .062f, .235f - z), HIERRO);
        o = une(o, caja2(hip(x - 1.47f, z - .20f), Y, .062f, .20f, .02f), HIERRO);
    }
    o = une(o, caja3(v(x, y + 2.83f, z - .205f), 1.37f, .27f, .014f, .008f), LATON);
    for (int i = 0; i < 6; i++) o = une(o, fmaxf(lar(v(x - (i % 3 - 1) * 1.28f, y + 2.83f - (i / 3 * 2 - 1) * .20f, z - .195f)) - .040f, .2f - z), ACERO);
    return o;
}

static inline float palo(V p, V a, V b, float r) { V ab = men(b, a), ap = men(p, a); return lar(men(ap, por(ab, cl(pun(ap, ab) / pun(ab, ab), 0, 1)))) - r; }

/* La pizarra: colgada de un clavo, con su repisa, dos gises y el borrador. */
static D pizarra(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y, z = p.z, fuera = caja2(x, y, 1.65f, 2.20f, .03f), dentro = caja2(x, y, 1.40f, 1.95f, .01f);
    float perfil = .15f - .05f * esc(.10f, .02f, dentro);
    o = une(o, (fmaxf(fmaxf(fuera, -dentro), z - perfil) - .010f) * .85f, PINO);
    o = une(o, fmaxf(dentro - .03f, fabsf(z - .035f) - .025f), PIZARRA);
    o = une(o, caja3(v(x, y + 2.16f, z - .20f), 1.22f, .035f, .19f, .02f), PINO);
    o = une(o, caja3(v(x, y + 2.105f, z - .375f), 1.22f, .045f, .018f, .012f), PINO);
    o = une(o, palo(p, v(-.72f, -2.075f, .24f), v(-.40f, -2.075f, .27f), .046f) + .004f * ruido(por(p, 40)), GIS);
    o = une(o, palo(p, v(-.22f, -2.078f, .22f), v(-.10f, -2.078f, .25f), .043f) + .004f * ruido(por(p, 40)), GIS);
    o = une(o, caja3(v(x - .72f, y + 2.06f, z - .24f), .26f, .040f, .10f, .02f), FIELTRO);
    o = une(o, caja3(v(x - .72f, y + 1.985f, z - .24f), .27f, .045f, .105f, .03f), PINO);
    for (int i = -1; i < 2; i += 2) o = une(o, palo(p, v(i * 1.15f, 2.17f, .10f), v(0, 2.92f, .06f), .017f), GIS);
    o = une(o, palo(p, v(0, 2.93f, 0), v(0, 2.955f, .14f), .024f), HIERRO);
    o = une(o, fmaxf(lar(v(x, y - 2.955f, z - .11f)) - .058f, .13f - z), HIERRO);
    return o;
}

/* La luz del teatro: un foco pelón en su jaula, sobre un palo. Se ve un poquito desde arriba. */
static D lampara(V p) {
    D o = {1e9f, NADA};
    float c = .985f, s = .174f; V q = v(p.x, p.y * c + (p.z - 1.f) * s, -p.y * s + (p.z - 1.f) * c);
    float r = hip(q.x, q.z), y = q.y;
    float base = caja2(r, y + 2.18f, .54f, .055f, .045f), tubo_ = caja2(r, y + .55f, .046f, 1.68f, .01f);
    o = une(o, smin(base, tubo_, .16f) * .9f, HIERRO);
    o = une(o, caja2(r, y + .30f, .082f, .11f, .02f), HIERRO);
    o = une(o, palo(q, v(.07f, -.30f, .03f), v(.20f, -.30f, .08f), .022f), HIERRO);
    o = une(o, caja3(v(q.x - .225f, y + .30f, q.z - .09f), .035f, .085f, .018f, .015f), HIERRO);
    o = une(o, caja2(r, y - 1.25f, .125f, .15f, .03f), BAQUELITA);
    o = une(o, caja2(r, y - 1.41f, .165f, .030f, .02f), LATON);
    o = une(o, smin(lar(v(q.x, y - 1.82f, q.z)) - .265f, caja2(r, y - 1.52f, .115f, .14f, .04f), .16f), OPALO);
    /* seis alambres que suben por fuera y dos aros */
    float an = atan2f(q.z, q.x) + .30f, paso = 1.04720f, da = an - paso * floorf(an / paso + .5f), k = hip(r / .43f, (y - 1.80f) / .52f);
    float curva = (k - 1) * .43f * cl(k, .6f, 1.f);
    o = une(o, fmaxf(hip(curva, r * sinf(da)) - .017f, 1.40f - y) * .8f, HIERRO);
    o = une(o, hip(r - .43f, y - 1.80f) - .017f, HIERRO);
    o = une(o, hip(r - .325f, y - 2.142f) - .015f, HIERRO);
    o = une(o, hip(r - .285f, y - 1.42f) - .022f, HIERRO);
    o = une(o, hip(hip(q.x, y - 2.385f) - .060f, q.z) - .014f, HIERRO);
    return o;
}

/* El cordón del telón, con su borla de seda. */
static D borla(V p) {
    D o = {1e9f, NADA};
    V q = v(p.x, p.y, p.z - .32f); float r = hip(q.x, q.z), an = atan2f(q.z, q.x), y = q.y;
    if (y > -.62f) for (int i = 0; i < 3; i++) { float g = y * 8.5f + i * 2.0944f; o = une(o, fmaxf(hip(q.x - .036f * cosf(g), q.z - .036f * sinf(g)) - .043f, -.60f - y) * .8f, SEDA); }
    float hilos = .008f * cosf(an * 26 + 1.2f * sinf(y * 4.f)) + .010f * (ruido(v(an * 9, y * 1.5f, 3)) - .5f);
    o = une(o, (lar(v(q.x, (y + .70f) * .92f, q.z)) - .165f - hilos * .5f) * .8f, SEDA);
    for (int i = 0; i < 3; i++) o = une(o, hip(r - .108f, y + .855f + i * .040f) - .024f, ORO);
    float t = cl((-.93f - y) / .95f, 0, 1), ancho = mez(.115f, .235f, 1 - (1 - t) * (1 - t)) + .012f * sinf(t * 9), fin = -1.86f - .06f * ruido(v(an * 7, 1, 1)) - .03f * cosf(an * 26);
    o = une(o, fmaxf(fmaxf(r - ancho - hilos * (1 + t), y + .90f), fin - y) * .6f, SEDA);
    return o;
}

/* La mirilla del telón: por ahí los actores ven al público sin que el público los vea. */
static D mirilla(V p) {
    D o = {1e9f, NADA};
    float r = hip(p.x, p.y);
    o = une(o, (hip(hip(fmaxf(fabsf(r - .40f) - .045f, 0), p.z - .05f), 0) - .062f) * .9f, LATON);
    o = une(o, hip(r - .335f, p.z - .11f) - .022f, ORO);
    if (r < .34f) o = une(o, fmaxf(r - .33f, fabsf(p.z - .02f) - .02f), HUECO);
    return o;
}

/* La caja del letrero de salida. El vidrio va aparte, porque da luz. */
static D letrero(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y, z = p.z, caja = losa(x, y, z, 1.27f, .40f, .06f, 0, .34f, .03f), vidrio = losa(x, y, z, 1.13f, .27f, .03f, .285f, .6f, .01f);
    o = une(o, fmaxf(caja, -vidrio), HIERRO);
    for (int i = 0; i < 4; i++) o = une(o, fmaxf(lar(v(x - (i & 1 ? 1.19f : -1.19f), y - (i & 2 ? .33f : -.33f), z - .325f)) - .032f, .33f - z), ACERO);
    for (int i = -1; i < 2; i += 2) { o = une(o, caja3(v(x - i * .72f, y - .52f, z - .08f), .035f, .16f, .035f, .01f), HIERRO); o = une(o, caja3(v(x - i * .72f, y - .66f, z - .03f), .10f, .055f, .03f, .015f), HIERRO); }
    return o;
}

/* Un cristal de color para la luz, con su aro de latón, colgado de su gancho. */
static D cristal(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y + .07f, z = p.z, r = hip(x, y), orilla = r - .375f;
    o = une(o, (hip(fmaxf(fabsf(orilla) - .012f, 0), z - .075f) - .036f) * .95f, LATON);
    o = une(o, fmaxf(orilla + .01f, lar(v(x, y, z + .52f)) - .69f) * .95f, VITRAL);
    o = une(o, hip(hip(x, y - .455f) - .050f, z - .075f) - .014f, LATON);
    o = une(o, palo(p, v(0, .425f, 0), v(0, .425f, .13f), .020f), HIERRO);
    o = une(o, palo(p, v(0, .425f, .13f), v(0, .465f, .145f), .020f), HIERRO);
    return o;
}

/* El dado, sobre el tablado: arriba el cuatro, y a los lados el dos y el uno. */
static D dado_parado(V p) {
    D o = {1e9f, NADA};
    float a = .62f, c = cosf(a), s = sinf(a), e = .5f, ce = cosf(e), se = sinf(e);
    V q = v(p.x, p.y * ce + (p.z - .9f) * se, -p.y * se + (p.z - .9f) * ce); q = v(q.x * c - q.z * s, q.y, q.x * s + q.z * c);
    float d = caja3(q, .5f, .5f, .5f, .10f), l = .235f, k = .555f, hoyo = 1e9f;
    for (int i = -1; i < 2; i += 2) for (int j = -1; j < 2; j += 2) hoyo = fminf(hoyo, lar(men(q, v(i * l, k, j * l))));
    hoyo = fminf(hoyo, fminf(lar(men(q, v(-l, -l, k))), lar(men(q, v(l, l, k)))));
    hoyo = fminf(hoyo, lar(men(q, v(-k, 0, 0))));
    hoyo -= .108f;
    o = une(o, fmaxf(d, -hoyo), -hoyo > d - .001f ? ORO : LACA);
    return o;
}

/* ── La torre de Cabinas, de frente. Cien pixeles de su plano por unidad. Los marcos se estiran por la mitad ── */
static float HUNDE = 0;                          /* qué tan apretado está un botón, de 0 a 1 */
/* un tornillo de cruz, visto por arriba */
static D pija(D o, V p, float x, float y, float z, float g) {
    V q = v(p.x - x, p.y - y, p.z - z); float c = cosf(g), s = sinf(g), X = q.x * c + q.y * s, Y = -q.x * s + q.y * c;
    float cruz = fminf(caja2(X, Y, .050f, .011f, .003f), caja2(X, Y, .011f, .050f, .003f));
    o = une(o, fmaxf(hip(q.x, q.y) - .098f, fabsf(q.z) - .004f), HULE_NEGRO);
    return une(o, fmaxf(fmaxf(lar(v(q.x, q.y, q.z + .060f)) - .098f, -q.z), -fmaxf(cruz, .014f - q.z)), ACERO);
}

/* El monitor: caja de lámina con pintura arrugada, que baja inclinada hacia la pantalla, y su empaque. Abajo lleva
   un labio más ancho; el del monitor grande, lo bastante para que sus teclas queden en lo plano. */
static float LABIO = .62f;
static D monitor(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y, z = p.z, techo = 1.12f, piso = LABIO - 1.5f;
    float fuera = caja2(x, y, 2.f, 1.5f, .17f), dentro = caja2(x, y - (techo + piso) / 2, 1.62f, (techo - piso) / 2, .06f);
    float alto = .32f - .19f * esc(.20f, .02f, dentro);
    o = une(o, smax(smax(fuera, -dentro, .02f), z - alto, .06f) * .75f, ARRUGADO);
    o = une(o, hip(fabsf(dentro) - .004f, z - .125f) - .030f, HULE_NEGRO);
    for (int i = 0; i < 4; i++) o = pija(o, p, i & 1 ? 1.81f : -1.81f, i & 2 ? 1.31f : -1.31f, .318f, .3f + i * 1.1f);
    if (z > .02f) o = une(o, fmaxf(dentro - .01f, fabsf(z - .05f) - .02f), HUECO);
    return o;
}

/* La bahía de las tiras: una charola de aluminio negro con sus dos rieles. */
static D bahia(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y, z = p.z, fuera = caja2(x, y, 2.f, 1.5f, .07f), dentro = caja2(x, y, 1.87f, 1.37f, .02f);
    o = une(o, smax(smax(fuera, -dentro, .01f), z - .17f, .035f) * .85f, ANODIZADO_NEGRO);
    o = une(o, fmaxf(dentro - .02f, fabsf(z - .015f) - .015f), ANODIZADO_NEGRO);
    if (dentro < .05f) for (int i = -1; i < 2; i += 2) o = une(o, fmaxf(caja2(x - i * 1.79f, z - .06f, .032f, .030f, .012f), dentro), ACERO);
    return o;
}

/* El portatiras: plástico blanco (el color se le pone después), con su agarradera de rayas y dos labios que detienen el papel. */
static D porta(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y, z = p.z, cuerpo = losa(x, y, z, 2.1f, .225f, .045f, 0, .170f, .030f);
    float cama = losa(x - .13f, y, z, 1.90f, .175f, .02f, .095f, .6f, .010f);
    cuerpo = smax(cuerpo, -cama, .012f);
    for (int i = 0; i < 4; i++) cuerpo = smax(cuerpo, -(caja2(x + 2.015f - i * .058f, z - .175f, .013f, .035f, .010f) - .004f), .012f);
    return une(o, cuerpo * .85f, PLASTICO_MATE);
}

/* La impresora de tiras: el papel sale por la ranura de arriba y se corta contra los dientes. */
static D impresora(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y, z = p.z, cuerpo = losa(x, y + .09f, z, 2.2f, .56f, .13f, 0, .40f, .08f);
    float tapa = caja2(hip(fmaxf(y - .16f, 0) * 1.0f, z - .06f) , x, .44f, 2.02f, .06f);
    tapa = fmaxf(tapa, .02f - y);
    cuerpo = smin(cuerpo, tapa, .05f);
    float ranura = caja3(v(x + .16f, y - .515f, z - .46f), 1.90f, .034f, .42f, .01f);
    cuerpo = smax(cuerpo, -ranura, .02f);
    /* las rejillas de un costado, y donde va la placa */
    for (int i = 0; i < 7; i++) cuerpo = smax(cuerpo, -caja3(v(x - 1.36f - i * .092f, y + .30f, z - .42f), .022f, .155f, .10f, .016f), .008f);
    cuerpo = smax(cuerpo, -losa(x + 1.12f, y + .30f, z, .86f, .135f, .03f, .375f, .6f, .01f), .01f);
    o = une(o, cuerpo * .8f, PLASTICO_TV);
    if (ranura < .03f) o = une(o, fmaxf(ranura - .01f, fabsf(z - .08f) - .03f), NEGRO);
    float diente = fabsf(fmodf(x * 11.f + 100.f, 1.f) - .5f) * .060f;
    o = une(o, fmaxf(caja3(v(x + .16f, y - .600f, z - .315f), 1.93f, .045f, .012f, .004f), (y - .628f) + diente) * .8f, ACERO);
    o = une(o, lar(v(x - 1.02f, y + .30f, (z - .41f) * 1.3f)) - .052f, OPALO);
    o = une(o, hip(hip(x - 1.02f, y + .30f) - .066f, z - .402f) - .016f, CROMO);
    return o;
}

/* El botón de alto: un hongo rojo sobre su placa amarilla. */
static D hongo(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y, z = p.z, r = hip(x, y), c = .56f - .17f * HUNDE;
    o = une(o, losa(x, y, z, .98f, .98f, .12f, 0, .10f, .025f), AMARILLO);
    for (int i = 0; i < 4; i++) o = pija(o, p, i & 1 ? .80f : -.80f, i & 2 ? .80f : -.80f, .10f, .7f + i * .9f);
    float aro = caja2(r - .57f, z - .16f, .085f, .10f, .03f);
    aro += .006f * esc(.05f, .02f, fabsf(z - .16f)) * cosf(atan2f(y, x) * 60);
    o = une(o, aro * .9f, ACERO);
    o = une(o, caja2(r, z - .26f, .40f, .22f, .02f), HULE_NEGRO);
    float domo = lar(v(x, y, z - c + .92f)) - 1.09f, falda = caja2(r, z - c + .02f, .60f, .16f, .075f);
    o = une(o, smax(domo, falda, .07f), ROJO);
    return o;
}

/* Una tecla de tablero de avión: cuadrada, negra y con la letra que se enciende. */
static D korry(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y, z = p.z, dentro = caja2(x, y, .455f, .285f, .035f);
    o = une(o, fmaxf(losa(x, y, z, .53f, .36f, .06f, 0, .13f, .025f), -dentro), ANODIZADO);
    o = une(o, fmaxf(dentro, fabsf(z - .02f) - .015f), NEGRO);
    o = une(o, losa(x, y, z, .435f, .265f, .035f, 0, .205f - .10f * HUNDE, .030f), BISEL);
    return o;
}

/* La repisa del ventanal: un perfil de aluminio con su canal y su hule. Se repite cada dos unidades. */
static D repisa(V p) {
    D o = {1e9f, NADA};
    float x = p.x - 2 * floorf(p.x * .5f + .5f), y = p.y, z = p.z;
    float perfil = smax(caja2(y - .055f, z - .11f, .215f, .13f, .075f), -caja2(y - .13f, z - .25f, .018f, .04f, .012f), .015f);
    o = une(o, perfil * .9f, ANODIZADO);
    o = une(o, caja2(y + .205f, z - .055f, .065f, .075f, .035f), HULE_NEGRO);
    return pija(o, v(x, y, z), 0, .005f, .238f, .5f + floorf(p.x * .5f + .5f));
}

/* Lo que separa los vidrios: un tubo pintado, con hule a los dos lados. Se repite cada dos unidades, hacia arriba. */
static D parteluz(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y - 2 * floorf(p.y * .5f + .5f), z = p.z;
    o = une(o, caja2(x, z - .15f, .135f, .16f, .045f), PLASTICO_TV);
    o = une(o, caja2(fabsf(x) - .165f, z - .08f, .040f, .085f, .025f), HULE_NEGRO);
    return pija(o, v(x, y, z), 0, 0, .305f, 1.1f);
}

/* Una placa grabada: plástico de dos capas, negro por encima y blanco en el canto. */
static D placa(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y, z = p.z, d = losa(x, y, z, 1.f, .20f, .035f, 0, .055f, .018f), orilla = caja2(x, y, 1.f, .20f, .035f);
    o = une(o, d, orilla > -.016f ? RAYA : BAQUELITA);
    for (int i = -1; i < 2; i += 2) o = pija(o, p, i * .87f, 0, .050f, .9f * i);
    return o;
}

/* La tabla de las entregas: fibra prensada y una pinza de acero. */
static D tabla(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y, z = p.z;
    o = une(o, losa(x, y, z, 3.2f, 3.9f, .16f, 0, .09f, .03f), FIBRA);
    float X = x, Y = y - 3.62f, base = losa(X, Y, z, 1.15f, .20f, .05f, .08f, .15f, .02f);
    o = une(o, base, ACERO);
    float boca_ = caja2(hip(Y + .15f, z - .20f), X, .085f, 1.12f, .02f);
    o = une(o, boca_, ACERO);
    float lengua = smax(losa(X, Y - .16f, z, .50f, .34f, .16f, .19f, .245f, .025f), -(hip(X, Y - .30f) - .095f), .02f);
    o = une(o, lengua, ACERO);
    for (int i = -1; i < 2; i += 2) o = une(o, fmaxf(lar(v(X - i * .92f, Y, z - .14f)) - .060f, .15f - z), LATON);
    return o;
}

/* La de los exámenes, chica y recargada en el vidrio: dos hojas, una con la esquina levantada, y la pinza más ancha para
   que de lejos se entienda qué es. */
static D tablilla(V p) {
    D o = {1e9f, NADA};
    float x = p.x, Y = p.y + .075f, z = p.z, H = Y + .05f, C = Y - .735f;
    o = une(o, losa(x, Y, z, .66f, .835f, .06f, 0, .055f, .014f), FIBRA);
    o = une(o, losa(x * .9994f + H * .035f, H * .9994f - x * .035f, z, .580f, .722f, .006f, .054f, .061f, .002f), PAPEL);
    float punta = fmaxf((x / .575f - H / .715f) * .5f - .60f, 0) / .40f;
    o = une(o, losa(x, H, z - .105f * punta * punta, .575f, .715f, .006f, .061f, .068f, .002f) * .75f, PAPEL);
    o = une(o, losa(x, C, z, .36f, .072f, .020f, .050f, .092f, .010f), ACERO);
    o = une(o, caja2(hip(C + .064f, z - .088f), x, .036f, .35f, .008f), ACERO);
    o = une(o, smax(losa(x, C - .066f, z, .19f, .125f, .060f, .078f, .108f, .010f), -(hip(x, C - .118f) - .038f), .008f), ACERO);
    for (int i = -1; i < 2; i += 2) o = une(o, fmaxf(lar(v(x - i * .285f, C + .004f, z - .086f)) - .022f, .088f - z), LATON);
    return o;
}

/* Los aros de una libreta: alambre redondo que sale por un hoyo del papel, da la vuelta por encima de la orilla y
   regresa por atrás. «n» de cada lado del de en medio. Con «hoyo» se sabe dónde perforar. */
static inline float aros(V p, float paso, float n, float y0, float z0, float R, float r, float *hoyo) {
    float x = p.x - cl(floorf(p.x / paso + .5f), -n, n) * paso, y = p.y - y0;
    *hoyo = hip(x, y + R);
    return hip(hip(y, p.z - z0) - R, x) - r;
}

/* La libreta de tropiezos: tapas de tela con esquineras de latón, una etiqueta, su liga y el lápiz metido en los aros. */
static D libreta(V p) {
    D o = {1e9f, NADA};
    float x = p.x, y = p.y, z = p.z, Y = y + .075f, hoyo, aro = aros(p, .124f, 4, .715f, .085f, .112f, .0135f, &hoyo);
    o = une(o, fmaxf(losa(x, Y, z, .62f, .79f, .05f, 0, .034f, .012f), .024f - hoyo), TELA);
    o = une(o, fmaxf(losa(x - .004f, Y, z, .597f, .768f, .03f, .034f, .118f, .004f), .024f - hoyo) * .8f, HOJAS);
    o = une(o, smax(losa(x, Y, z, .62f, .79f, .05f, .118f, .156f, .015f), .026f - hoyo, .008f), TELA);
    o = une(o, losa(x + .055f, y - .165f, z, .405f, .165f, .018f, .148f, .163f, .004f), RAYA);
    /* las esquineras: una lámina doblada sobre cada punta de abajo */
    float sx = fabsf(x), punta = (.62f - sx + (.79f + Y)) * .7071f, lamina = losa(x, Y, z, .632f, .802f, .06f, .10f, .172f, .016f);
    o = une(o, smax(lamina, punta - .135f, .010f), LATON);
    o = une(o, fmaxf(lar(v(sx - .565f, Y + .735f, z - .166f)) - .017f, .160f - z), LATON);
    o = une(o, losa(x - .556f, Y, z, .018f, .803f, .008f, .10f, .176f, .006f), HULE_NEGRO);
    o = une(o, aro * .9f, CROMO);
    D l = lapiz(por(v(x * .9986f + (y - .735f) * .0524f - .03f, (y - .735f) * .9986f - x * .0524f, z - .030f), 1 / .185f));
    return une(o, l.d * .185f, l.m);
}

/* Los aros de cerca, para la hoja abierta: diez por pieza, y se repite. */
static D espiral(V p) {
    D o = {1e9f, NADA};
    float hoyo, paso = .4f, x = p.x - paso * .5f;
    V q = v(x - paso * floorf(x / paso + .5f), p.y, p.z);
    float aro = aros(q, paso, 0, .06f, .04f, .27f, .034f, &hoyo);
    o = une(o, fmaxf(hoyo - .085f, fabsf(p.z - .004f) - .004f), NEGRO);
    return une(o, aro * .9f, CROMO);
}

typedef D (*Mapa)(V);
static Mapa mapa;

static V normal(V p, float e) {
    V a = v(1, -1, -1), b = v(-1, -1, 1), c = v(-1, 1, -1), d = v(1, 1, 1);
    return uni(mas(mas(por(a, mapa(mas(p, por(a, e))).d), por(b, mapa(mas(p, por(b, e))).d)), mas(por(c, mapa(mas(p, por(c, e))).d), por(d, mapa(mas(p, por(d, e))).d))));
}

/* ── Luz ───────────────────────────────────────────────────────────────────── */
static V LAMPARA;
static float sombra(V p, V l, float lejos, float k) {
    float s = 1, t = .02f;
    for (int i = 0; i < 48 && t < lejos; i++) {
        float d = mapa(mas(p, por(l, t))).d;
        s = fminf(s, k * d / t);
        t += cl(d, .012f, .25f);
        if (s < .003f) return 0;
    }
    s = cl(s, 0, 1);
    return s * s * (3 - 2 * s);
}
static float hueco(V p, V n) { float o = 0, k = 1; for (int i = 1; i < 6; i++) { float h = .035f * i * i * .5f + .01f; o += (h - mapa(mas(p, por(n, h))).d) * k; k *= .72f; } return cl(1 - 1.5f * o, 0, 1); }
/* el cuarto: penumbra violeta, una ventana redonda de nueve vidrios arriba a la izquierda y un filo de luz fría a la derecha */
static V cuarto(V d, float aspero) {
    float b = .06f + aspero * .5f;
    V c = mezv(v(.050f, .034f, .030f), v(.13f, .105f, .115f), esc(-.4f, 1, d.z));
    float x = d.x / (fabsf(d.z) + .35f), y = d.y / (fabsf(d.z) + .35f), arriba = esc(-.05f, .25f, d.z);
    float u = (x + .62f) / .44f, w = (y - .55f) / .44f, g = .05f + b * .8f, barrotes = 1;
    for (int k = -1; k < 2; k += 2) barrotes *= (1 - .8f * esc(g, .3f * g, fabsf(u - .33f * k))) * (1 - .8f * esc(g, .3f * g, fabsf(w - .33f * k)));
    float ventana = esc(1 + 2.2f * b, 1 - 2.2f * b, hip(u, w)) * arriba;
    c = mas(c, por(v(3.1f, 2.62f, 2.05f), ventana * mez(barrotes, .72f, cl(aspero * 2, 0, 1)) / (1 + aspero * 5)));
    float tira = esc(.16f + b, .16f - b, fabsf(x - 1.35f)) * arriba;
    return mas(c, por(v(.34f, .42f, .78f), tira / (1 + aspero * 4)));
}

typedef struct { V color; float aspero, metal, barniz; } M;
static M materia(int m, V p, V *n) {
    M a = {v(.8f, .8f, .8f), .5f, 0, 0};
    if (m == CERAMICA) {
        float q = nube(por(p, 2.4f), 3);
        a.color = mezv(v(.80f, .745f, .64f), v(.88f, .835f, .745f), q); a.aspero = .24f; a.barniz = 1;
    } else if (m == ESMALTE) {
        /* salpicado de estrellas, como el peltre */
        float s = 0; for (int i = 0; i < 2; i++) { V q = por(p, 15.f + 11 * i); int X = floorf(q.x), Y = floorf(q.y), Z = floorf(q.z); float r = az(X, Y, Z + 7 * i); if (r > .80f) { V c = v(X + .3f + .4f * az(Y, Z, X), Y + .3f + .4f * az(Z, X, Y), Z + .3f + .4f * az(X, Z, Y)); s = fmaxf(s, esc(.30f * (r - .74f) * 3.4f, .05f, lar(men(q, c)))); } }
        float q = nube(por(p, 3.1f), 3);
        a.color = mezv(mezv(v(.050f, .046f, .175f), v(.115f, .100f, .335f), q), v(.70f, .74f, .92f), s * .85f); a.aspero = .20f; a.barniz = 1;
    } else if (m == LACA) {
        float q = nube(v(p.x * .8f, p.y * 9, p.z * 9), 3);
        a.color = mezv(v(.092f, .040f, .345f), v(.140f, .066f, .470f), q); a.aspero = .26f; a.barniz = 1;
    } else if (m == FERULA) { a.color = v(.74f, .66f, .46f); a.aspero = .30f; a.metal = 1; }
    else if (m == GOMA) {
        float q = nube(por(p, 9.f), 4);
        a.color = mezv(v(.62f, .235f, .215f), v(.78f, .36f, .32f), q); a.aspero = .9f;
        *n = uni(mas(*n, por(v(ruido(por(p, 38)) - .5f, ruido(por(mas(p, v(9, 0, 0)), 38)) - .5f, 0), .22f)));
    } else if (m == MADERA) {
        float f = nube(v(p.x * 1.6f, p.y * 22, p.z * 22), 3), l = esc(.35f, .75f, ruido(v(p.x * 3, p.y * 60, p.z * 60)));
        a.color = por(mezv(v(.58f, .345f, .165f), v(.78f, .535f, .30f), f), .86f + .20f * l); a.aspero = .75f;
        /* las marcas del sacapuntas dan la vuelta */
        n->x += .10f * sinf(p.x * 90.f + 3 * atan2f(p.z - .30f, p.y)); *n = uni(*n);
    } else if (m == GRAFITO) { a.color = v(.075f, .075f, .085f); a.aspero = .36f; a.metal = .45f; n->x += .08f * sinf(p.x * 130.f); *n = uni(*n); }
    else if (m == CUERO || m == COJIN) {
        V q = por(p, 26.f); float e = .35f, c = celdas(q);
        V g = v(celdas(mas(q, v(e, 0, 0))) - c, celdas(mas(q, v(0, e, 0))) - c, celdas(mas(q, v(0, 0, e))) - c);
        *n = uni(mas(*n, por(g, -.34f)));
        float t = nube(por(p, 2.2f), 3), hondo = esc(.0f, .22f, c);
        a.color = por(mezv(v(.066f, .030f, .015f), v(.150f, .071f, .036f), t), .55f + .45f * hondo); a.aspero = .46f;
        /* el pespunte de la diadema: puntadas de hilo crudo a lo largo de las dos orillas */
        float yy = p.y - .30f;
        if (yy > 0 && p.z > .30f) {
            float rr = hip(p.x, yy), an = atan2f(yy, p.x), w = mez(.105f, .165f, esc(.1f, 1.3f, atan2f(yy, fabsf(p.x)))) - .038f;
            float lejos = fabsf(fabsf(rr - 1.045f) - w), paso = an * 26.f, fr = fabsf(paso - floorf(paso) - .5f);
            float hilo = esc(.014f, .006f, lejos) * esc(.40f, .33f, fr), surco = esc(.030f, .012f, lejos);
            a.color = mezv(por(a.color, 1 - .55f * surco), v(.66f, .54f, .36f), hilo); if (hilo > .4f) a.aspero = .8f;
        }
    } else if (m == ALUMINIO) {
        float s = p.x < 0 ? -1 : 1, X = p.x - s * 1.02f, Y = p.y + .74f, r = hip(X, Y), an = atan2f(Y, X);
        float ray = ruido(v(r * 150.f, an * 1.2f, 3)) - .5f;
        a.color = por(v(.80f, .81f, .84f), 1 + .14f * ray); a.aspero = .30f; a.metal = 1;
        /* torneado: el brillo se abre en abanico */
        V t = v(cosf(an), sinf(an), 0); *n = uni(mas(*n, por(t, .22f * ray))); 
    } else if (m == ACERO) { a.color = v(.62f, .63f, .66f); a.aspero = .22f; a.metal = 1; }
    else if (m == CROMO) { a.color = v(1.f, .99f, .97f); a.aspero = .30f; a.metal = .82f; a.barniz = 1; }
    else if (m == NOGAL) {
        float ch = nube(v(p.x * .42f, p.y * 1.9f + p.z, 3), 3), an_ = (p.y * 2.6f + ch * 5.2f), f = an_ - floorf(an_);
        float vena = esc(.1f, .95f, f) * esc(1.f, .93f, f), fibra = nube(v(p.x * 1.4f, p.y * 46, p.z * 46), 3), poro = esc(.62f, .80f, ruido(v(p.x * 9, p.y * 95, p.z * 95)));
        a.color = mezv(v(.235f, .112f, .046f), v(.085f, .036f, .016f), cl(vena * .75f + (fibra - .5f) * .9f, 0, 1)); a.color = por(a.color, 1 - .35f * poro); a.aspero = .42f; a.barniz = .55f;
    } else if (m == PLASTICO_TV) { a.color = por(TINTE, .93f + .14f * nube(por(p, 1.7f), 3)); a.aspero = .34f; a.barniz = .85f; }
    else if (m == BISEL) { a.color = por(v(.030f, .028f, .033f), .8f + .5f * nube(por(p, 4.f), 3)); a.aspero = .24f; a.barniz = 1; }
    else if (m == BRONCE) { float q = ruido(v(p.x * 1.1f, p.y * 150, 2)) - .5f, h = nube(por(p, 1.9f), 3); a.color = por(mezv(v(.30f, .20f, .12f), v(.46f, .33f, .21f), h), 1 + .30f * q); a.aspero = .42f; a.metal = .9f; n->y += .10f * q; *n = uni(*n); }
    else if (m == EMBLEMA) {
        /* una galaxia chiquita, de esmalte */
        float s = p.x < 0 ? -1 : 1, X = p.x - s * 1.02f, Y = p.y + .74f, c = .82f, d = .57f, x = X * c + Y * d, y = (-X * d + Y * c) * 2.3f, r = hip(x, y);
        a.color = mezv(v(.10f, .055f, .30f), v(.86f, .80f, 1.f), expf(-r * r * 260.f)); a.aspero = .16f; a.barniz = 1;
    }
    else if (m == HULE_NEGRO) { a.color = por(v(.034f, .032f, .037f), .7f + .7f * nube(por(p, 11.f), 3)); a.aspero = .52f; }
    else if (m == RAYA) { a.color = v(.82f, .80f, .76f); a.aspero = .5f; }
    else if (m == TORNEADO) {
        float r = hip(p.x, p.y), an = atan2f(p.y, p.x), s = ruido(v(r * 190.f, 0, 1)) - .5f, s2 = ruido(v(r * 46.f, an * .6f, 5)) - .5f;
        a.color = por(v(.70f, .70f, .73f), 1 + .16f * s + .10f * s2); a.aspero = .34f; a.metal = 1;
        float d = .16f * s; n->x += cosf(an) * d; n->y += sinf(an) * d; *n = uni(*n);
    } else if (m == ORO) { a.color = v(.92f, .68f, .30f); a.aspero = .26f; a.metal = 1; }
    else if (m == LATON) {
        float q = nube(v(p.x * 3, p.y * 90, 2), 2), h = nube(por(p, 3.f), 4);
        a.color = por(mezv(v(.50f, .33f, .13f), v(.80f, .58f, .27f), h), .88f + .24f * q); a.aspero = .34f; a.metal = 1; n->y += .10f * (q - .5f); *n = uni(*n);
    } else if (m == PLASTICO) { a.color = mezv(v(.30f, .30f, .37f), v(.46f, .46f, .54f), nube(por(p, 7.f), 2)); a.aspero = .16f; a.barniz = 1; }
    else if (m == HULE) { a.color = por(v(.070f, .046f, .200f), .8f + .5f * nube(por(p, 8.f), 3)); a.aspero = .62f; }
    else if (m == TRENZA) {
        /* funda tejida: hilos que se cruzan en diagonal */
        float X = p.x - 1.05f, Y = p.y + 1.05f, lado = Y > 0 && X > 0 ? hip(X, Y) - 1.05f : X <= 0 ? p.y : X - 1.05f, corre = Y > 0 && X > 0 ? atan2f(X, Y) * 1.05f : X <= 0 ? p.x - 1.05f : 1.65f - Y;
        float g = asinf(cl(lado / .092f, -1, 1)) * 2.6f, a1 = sinf(corre * 62.f + g * 3), a2 = sinf(corre * 62.f - g * 3), h = fmaxf(a1, a2);
        a.color = por(a1 > a2 ? v(.155f, .095f, .440f) : v(.090f, .060f, .270f), .55f + .5f * h); a.aspero = .7f;
    } else if (m == BAQUELITA) { a.color = por(v(.040f, .026f, .022f), .6f + .8f * nube(por(p, 5.f), 3)); a.aspero = .28f; a.barniz = .8f; }
    else if (m == PINTURA) {
        /* pintura de aceite sobre madera: se le nota la veta, y en los filos ya se cayó */
        float veta = nube(v(p.x * 26, p.y * 1.1f, p.z * 9), 3), nubes = nube(por(p, 1.7f), 4), t = (p.x + 1.45f) / .58f, junta = (.5f - fabsf(t - floorf(t) - .5f)) * .58f;
        float filo = fabsf(p.x) < 1.44f ? esc(.075f, .025f, junta) * esc(.018f, .034f, junta) : esc(.05f, .0f, fabsf(p.x) - 1.46f), manos = esc(1.2f, .2f, hip(p.x + 1.35f, (p.y + .5f) * .40f)) * .12f;
        float queda = nube(v(p.x * 7, p.y * 2.6f, p.z * 5), 5) + filo * .19f + manos + esc(-2.5f, -3.2f, p.y) * .14f - .115f, roto = esc(.60f, .63f, queda);
        V madera = por(mezv(v(.120f, .066f, .034f), v(.235f, .148f, .082f), veta), .55f + .45f * esc(.62f, .70f, queda));
        a.color = mezv(por(mezv(v(.014f, .046f, .044f), v(.026f, .072f, .066f), nubes), .72f + .5f * veta), madera, roto);
        a.aspero = mez(.36f, .85f, roto); a.barniz = roto < .5f; n->x += .16f * (veta - .5f); *n = uni(*n);
    } else if (m == HIERRO) {
        float g = nube(por(p, 9.f), 4), o = esc(.62f, .78f, nube(por(p, 4.f), 4));
        a.color = mezv(por(v(.045f, .044f, .050f), .7f + .8f * g), v(.150f, .062f, .028f), o * .55f); a.aspero = .44f + .3f * o; a.metal = o < .5f;
        /* martillado: abolladuras suaves */
        V q = por(p, 6.5f); float h = nube(q, 2), e = .12f;
        *n = uni(mas(*n, v((h - nube(mas(q, v(e, 0, 0)), 2)) * 1.5f, (h - nube(mas(q, v(0, e, 0)), 2)) * 1.5f, 0)));
    } else if (m == PIZARRA) {
        /* lo que borraron ayer todavía se alcanza a ver */
        float b = nube(v(p.x * 1.1f + p.y * .5f, p.y * 2.3f - p.x * .7f, 1), 4), c = nube(v((p.x + p.y * .35f) * 1.4f, (p.y - p.x * .35f) * 9, 4), 3), f = ruido(por(p, 70));
        float polvo = esc(.42f, .80f, b) * (.35f + .65f * c) + .25f * esc(-1.3f, -1.95f, p.y) * c;
        a.color = mezv(por(v(.017f, .021f, .024f), .8f + .4f * f), v(.33f, .34f, .35f), polvo * .15f); a.aspero = .70f;
        *n = uni(mas(*n, v((f - .5f) * .08f, (ruido(por(mas(p, v(3, 9, 0)), 70)) - .5f) * .08f, 0)));
    } else if (m == PINO) {
        int acostada = fabsf(p.y) - 2.20f > fabsf(p.x) - 1.65f; float l = acostada ? p.x : p.y, w = acostada ? p.y : p.x;
        float f = nube(v(l * 1.3f, w * 24, p.z * 24), 3), an_ = nube(v(l * .5f, w * 4.5f, p.z * 3 + 4 * acostada), 2) * 9.f, vena = esc(.2f, .95f, an_ - floorf(an_)), mugre = nube(por(p, 2.6f), 3);
        a.color = por(mezv(v(.360f, .205f, .098f), v(.190f, .092f, .040f), cl(vena * .7f + (f - .5f), 0, 1)), .55f + .60f * mugre); a.aspero = .50f; a.barniz = .4f;
        n->x += .10f * (f - .5f); n->y += .10f * (f - .5f); *n = uni(*n);
    } else if (m == SEDA) {
        float an = atan2f(p.z - .32f, p.x), h = ruido(v(an * 34, p.y * 2.2f, 2)), h2 = ruido(v(an * 11, p.y * 4.f, 8));
        a.color = por(mezv(v(.30f, .175f, .050f), v(.72f, .52f, .21f), h * .7f + h2 * .3f), 1.f); a.aspero = .46f; a.barniz = .7f;
        n->x += .5f * (h - .5f); *n = uni(*n);
    } else if (m == OPALO) { a.color = v(.80f, .79f, .76f); a.aspero = .10f; a.barniz = 1; }
    else if (m == VITRAL) { float r = hip(p.x, p.y + .07f) / .375f; a.color = por(TINTE, (1.05f - .62f * r * r) * (.86f + .28f * nube(por(p, 6.f), 2))); a.aspero = .10f; a.barniz = 1; }
    else if (m == NEGRO) { a.color = v(.002f, .002f, .002f); a.aspero = 1; }
    else if (m == GIS) { a.color = por(v(.80f, .80f, .77f), .86f + .2f * ruido(por(p, 30))); a.aspero = .95f; }
    else if (m == FIELTRO) { a.color = por(v(.100f, .085f, .120f), .6f + .8f * ruido(por(p, 45))); a.aspero = .98f; }
    else if (m == ARRUGADO) {
        /* pintura arrugada, de la que llevan los aparatos: gusanitos con brillo en el lomo */
        V q = v(p.x * 46.f, p.y * 46.f, p.z * 46.f), w = v(q.x + 2.4f * ruido(por(p, 19)), q.y + 2.4f * ruido(por(mas(p, v(4, 4, 0)), 19)), q.z);
        float e = .16f, h = fabsf(ruido(w) - .5f) * 2, hx = fabsf(ruido(mas(w, v(e, 0, 0))) - .5f) * 2, hy = fabsf(ruido(mas(w, v(0, e, 0))) - .5f) * 2;
        a.color = por(v(.052f, .058f, .060f), .55f + .75f * (1 - h)); a.aspero = .42f; a.barniz = .5f;
        *n = uni(mas(*n, v((hx - h) * 1.25f, (hy - h) * 1.25f, 0)));
    } else if (m == ANODIZADO || m == ANODIZADO_NEGRO) {
        float q = ruido(v(p.x * 1.6f, p.y * 170, p.z * 120)) - .5f, h = nube(por(p, 1.9f), 3), negro = m == ANODIZADO_NEGRO;
        a.color = por(mezv(v(.44f, .46f, .47f), v(.045f, .049f, .053f), negro), .84f + .24f * h + .16f * q); a.aspero = negro ? .40f : .34f; a.metal = 1; n->y += .07f * q; *n = uni(*n);
    } else if (m == PLASTICO_MATE) { a.color = por(v(.84f, .84f, .84f), .94f + .10f * nube(por(p, 6.f), 3)); a.aspero = .38f; a.barniz = .5f; }
    else if (m == AMARILLO) { float g = nube(por(p, 3.f), 4), k = esc(.66f, .72f, nube(por(p, 9.f), 4)); a.color = mezv(por(v(.86f, .56f, .045f), .84f + .28f * g), v(.20f, .16f, .10f), k * .55f); a.aspero = .36f; a.barniz = .9f; }
    else if (m == ROJO) { a.color = por(v(.62f, .026f, .020f), .90f + .20f * nube(por(p, 4.f), 3)); a.aspero = .26f; a.barniz = 1; }
    else if (m == FIBRA) { float g = ruido(por(p, 34)), h = nube(v(p.x * 9, p.y * 9, 2), 4); a.color = por(mezv(v(.235f, .128f, .064f), v(.340f, .200f, .108f), h), .82f + .30f * g); a.aspero = .62f; n->x += .10f * (g - .5f); *n = uni(*n); }
    else if (m == TELA) {
        /* tela de encuadernar: un hilo pasa por encima y el que lo cruza, por debajo. Donde se agarra, ya está luida */
        float u = p.x * 78, w = p.y * 78, sube = sinf(u * 3.1416f) * sinf(w * 3.1416f), h = nube(por(p, 5.f), 4), uso = esc(.05f, .0f, .62f - fabsf(p.x)) + esc(.05f, .0f, .79f - fabsf(p.y + .075f));
        a.color = por(mezv(TINTE, v(.23f, .27f, .38f), cl(uso * .30f * esc(.35f, .7f, h), 0, 1)), .74f + .34f * h + .16f * sube); a.aspero = .82f;
        n->x += .20f * cosf(u * 3.1416f) * sinf(w * 3.1416f); n->y += .20f * sinf(u * 3.1416f) * cosf(w * 3.1416f); *n = uni(*n);
    } else if (m == PAPEL) {
        float q = nube(v(p.x * 5, p.y * 5, 3), 4), f = ruido(v(p.x * 46 + 9 * q, p.y * 120, 1));
        a.color = por(v(.85f, .81f, .71f), .90f + .09f * q + .05f * f); a.aspero = .92f; n->x += .05f * (f - .5f); n->y += .05f * (q - .5f); *n = uni(*n);
    } else if (m == HOJAS) { a.color = por(v(.80f, .76f, .66f), .70f + .30f * esc(.25f, .7f, ruido(v(p.x * 3, p.y * 3, p.z * 190)))); a.aspero = .9f; }
    return a;
}

static V alumbra(V p, V d, int m, V n) {
    V g = n; M a = materia(m, p, &n); (void)g;
    V l = uni(men(LAMPARA, p)); float nl = fmaxf(pun(n, l), 0), nv = fmaxf(-pun(n, d), .03f), s = sombra(mas(p, por(g, .012f)), l, 7, 9.f), o = hueco(p, g);
    V h = uni(men(l, d)); float nh = fmaxf(pun(n, h), 0), vh = fmaxf(-pun(d, h), 0), A = a.aspero * a.aspero, A2 = A * A, q = nh * nh * (A2 - 1) + 1, D_ = A2 / (3.14159f * q * q + 1e-6f);
    float k = (a.aspero + 1) * (a.aspero + 1) / 8, G = 1 / ((nl * (1 - k) + k) * (nv * (1 - k) + k) * 4), F = powf(1 - vh, 5);
    V f0 = mezv(v(.04f, .04f, .04f), a.color, a.metal), fr = mas(f0, por(men(v(1, 1, 1), f0), F));
    V luz = v(3.0f, 2.62f, 2.05f), difusa = por(a.color, (1 - a.metal));
    V c = mul(por(mas(por(difusa, .3183f), por(fr, D_ * G)), nl * s), por(luz, 1.18f));
    /* la luz que llega de todos lados, y la que rebota de la mesa */
    V cielo = mezv(v(.34f, .205f, .115f), v(.40f, .37f, .40f), .5f + .5f * n.z);
    c = mas(c, mul(por(difusa, o * .50f), cielo));
    V r = men(d, por(n, 2 * pun(n, d))); float fe = powf(1 - nv, 5);
    V re = cuarto(r, a.aspero), fs = mas(f0, por(men(v(1, 1, 1), f0), fe * (1 - a.aspero * .7f)));
    float tapa = a.metal > .5f || a.barniz > 0 ? mez(o, 1, .25f) * mez(.45f, 1, sombra(mas(p, por(g, .02f)), uni(mas(r, v(0, 0, .02f))), 3, 6)) : o;
    c = mas(c, por(mul(re, fs), tapa * (a.metal > .5f ? 1.25f : 1)));
    if (m == TORNEADO) {
        /* los surcos dan la vuelta: el brillo se abre en dos abanicos, uno hacia la luz */
        float an = atan2f(p.y, p.x), t = pun(uni(v(h.x, h.y, 0)), v(-sinf(an), cosf(an), 0)), r2 = hip(p.x, p.y);
        float ab = expf(-t * t * 9.f) * esc(0, .12f, r2); V re2 = v(1.f, .93f, .82f);
        c = mas(c, mul(por(re2, ab * .42f * (.35f + .65f * s)), a.color));
        float t2 = t * .24f + .97f * sqrtf(fmaxf(0, 1 - t * t)); c = mas(c, por(v(.30f, .36f, .62f), .12f * expf(-(1 - t2) * 30.f) * esc(0, .2f, r2)));
    }
    if (a.barniz > 0) { V nb = g; V r2 = men(d, por(nb, 2 * pun(nb, d))); float f2 = .04f + .96f * powf(1 - fmaxf(-pun(nb, d), 0), 5); c = mas(c, por(cuarto(r2, .05f), f2 * a.barniz * tapa)); }
    return c;
}

/* ── En relieve ────────────────────────────────────────────────────────────────
   Para lo que se alumbra en vivo, con la luz que mueve la persona. Aquí no hay lámpara: sale primero
   el color de cada punto, ya con la sombra de sus rincones, y luego otra imagen con hacia dónde mira
   (rojo a la derecha, verde hacia arriba) y qué tanto brilla (azul: hasta la mitad, lo que no es
   metal; de ahí en adelante, los metales). El alfa de la segunda no trae sombra. */
static float SUELO = 1;                           /* si detrás hay una pared que reciba su sombra */

static void en_relieve(int W, int H, int S, float ancho, float cx, float cy, float alto, float lejos) {
    uint16_t *sale = calloc((size_t)W * H * 2, 8);
#pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        V c = v(0, 0, 0), nn = v(0, 0, 0); float al = 0, so = 0, br = 0;
        for (int i = 0; i < S; i++) for (int j = 0; j < S; j++) {
            float X = ((x + (i + .5f) / S) / W - .5f) * ancho + cx, Y = (.5f * H - (y + (j + .5f) / S)) / W * ancho + cy;
            V ojo = v(cx, cy, alto + lejos), d = uni(men(v(X, Y, alto), ojo)), p = ojo;
            float t = lejos * .80f; int m = NADA;
            for (int k = 0; k < 260; k++) { p = mas(ojo, por(d, t)); if (p.z < 0) break; D q = mapa(p); if (q.d < .0008f) { m = q.m; break; } t += q.d * .80f; }
            if (m == HUECO && p.z >= 0) continue;
            if (m != NADA && p.z >= 0) {
                V n = normal(p, .0011f), g = n; M a = materia(m, p, &n);
                float w = m == VITRAL ? .74f : 1;             /* el cristal deja ver lo que tiene detrás */
                c = mas(c, por(a.color, w * mez(.22f, 1, hueco(p, g)))); nn = mas(nn, n); al += w;
                br += w * (a.metal > .5f ? .5f + .5f * (1 - a.aspero) : .5f * (1 - a.aspero) * (a.barniz > 0 ? 1 : .5f));
            } else if (SUELO > 0) so += cl((1 - hueco(mas(ojo, por(d, -ojo.z / d.z)), v(0, 0, 1))) * .9f, 0, .85f);
        }
        float n = S * S, a = al / n, A = cl(a + so / n, 0, 1), f = A > 0 ? a / A : 0, r[3] = {c.x, c.y, c.z};
        uint16_t *q = sale + ((size_t)y * W + x) * 4, *w = q + (size_t)W * H * 4;
        for (int k = 0; k < 3; k++) q[k] = (uint16_t)(65535 * cl(al > 0 ? powf(r[k] / al, 1 / 2.2f) * f : 0, 0, 1));
        q[3] = (uint16_t)(65535 * A);
        nn = uni(nn);
        w[0] = (uint16_t)(65535 * cl(nn.x * .5f + .5f, 0, 1)); w[1] = (uint16_t)(65535 * cl(nn.y * .5f + .5f, 0, 1));
        w[2] = (uint16_t)(65535 * cl(al > 0 ? br / al : 0, 0, 1)); w[3] = (uint16_t)(65535 * a);
    }
    fwrite(sale, 16, (size_t)W * H, stdout);
}

static inline float tono(float x) { x = fmaxf(x, 0); return cl((x * (2.51f * x + .03f)) / (x * (2.43f * x + .59f) + .14f), 0, 1); }

int main(int argc, char **argv) {
    if (argc < 5) { fprintf(stderr, "uso: objetos taza|lapiz|audifonos|dado1…6|clavija|enchufe|perilla|fader|tornillo0…3|palanca0|palanca1 ANCHO ALTO MUESTRAS\n"); return 2; }
    int plano = !strncmp(argv[1], "relieve:", 8);
    if (plano) argv[1] += 8;
    int W = atoi(argv[2]), H = atoi(argv[3]), S = atoi(argv[4]);
    float ancho, cx = 0, cy = 0, alto = 1.2f, lejos = 13, expo = 1.f;
    if (!strcmp(argv[1], "taza")) { mapa = taza; ancho = 4.5f; cx = .62f; cy = -.52f; alto = 1.9f; lejos = 8.5f; }
    else if (!strcmp(argv[1], "lapiz")) { mapa = lapiz; ancho = 8.9f; cx = .06f; cy = -.05f; alto = .3f; lejos = 26; }
    else if (!strcmp(argv[1], "audifonos")) { mapa = audifonos; ancho = 4.1f; cx = .14f; cy = -.06f; alto = .5f; lejos = 11; }
    else if (!strncmp(argv[1], "dado", 4) && argv[1][4]) { mapa = dado; NUMERO = atoi(argv[1] + 4); ancho = 2.3f; cx = .22f; cy = -.24f; alto = 1.f; lejos = 7; }
    else if (!strcmp(argv[1], "clavija")) { mapa = clavija; ancho = 3.1f; cx = .85f; cy = -.95f; alto = .3f; lejos = 14; }
    else if (!strcmp(argv[1], "enchufe")) { mapa = enchufe; ancho = 1.7f; cx = .06f; cy = -.07f; alto = .4f; lejos = 14; }
    else if (!strncmp(argv[1], "tele", 4)) {
        /* tele0, tele1:RRGGBB, tele2:RRGGBB. La portátil lleva más arriba, para su antena. */
        mapa = tele; TELE = argv[1][4] - '0'; ancho = 5.4f; cx = .30f; cy = TELE == 2 ? .16f : -.30f; alto = .95f; lejos = 21;
        unsigned c = 0x808080; if (argv[1][5] == ':') sscanf(argv[1] + 6, "%x", &c);
        TINTE = v(powf((c >> 16 & 255) / 255.f, 2.2f), powf((c >> 8 & 255) / 255.f, 2.2f), powf((c & 255) / 255.f, 2.2f));
    }
    else if (!strcmp(argv[1], "perilla")) { mapa = perilla; ancho = 2.6f; cx = .10f; cy = -.12f; alto = .8f; lejos = 14; }
    else if (!strcmp(argv[1], "fader")) { mapa = fader; ancho = 1.7f; cx = .06f; cy = -.08f; alto = .4f; lejos = 14; }
    else if (!strncmp(argv[1], "palanca", 7)) { mapa = palanca; LADO = argv[1][7] == '0' ? -1 : 1; ancho = 3.4f; cx = .16f; cy = -.16f; alto = .5f; lejos = 12; }
    else if (!strncmp(argv[1], "tornillo", 8)) { mapa = tornillo; GIRO = .4f + .83f * atoi(argv[1] + 8); ancho = 2.3f; cx = .05f; cy = -.06f; alto = .3f; lejos = 16; }
    else if (!strncmp(argv[1], "cerrojo", 7)) { mapa = cerrojo; ABRE = atoi(argv[1] + 7) / 7.f; ancho = 1.9f; cx = .22f; alto = .1f; lejos = 30; }
    else if (!strcmp(argv[1], "puerta")) { mapa = puerta; ancho = 3.7f; cy = .10f; alto = .2f; lejos = 60; }
    else if (!strcmp(argv[1], "pizarra")) { mapa = pizarra; ancho = 3.7f; cy = .28f; alto = .2f; lejos = 60; }
    else if (!strcmp(argv[1], "lampara")) { mapa = lampara; ancho = 1.3f; cy = .06f; alto = 1; lejos = 60; SUELO = 0; }
    else if (!strcmp(argv[1], "borla")) { mapa = borla; ancho = .66f; alto = .3f; lejos = 60; SUELO = 0; }
    else if (!strcmp(argv[1], "mirilla")) { mapa = mirilla; ancho = 1.3f; alto = .1f; lejos = 30; }
    else if (!strcmp(argv[1], "letrero")) { mapa = letrero; ancho = 2.8f; cy = .13f; alto = .3f; lejos = 40; }
    else if (!strncmp(argv[1], "cristal:", 8)) {
        mapa = cristal; ancho = 1.1f; alto = .1f; lejos = 30;
        unsigned c = 0x808080; sscanf(argv[1] + 8, "%x", &c);
        TINTE = v(powf((c >> 16 & 255) / 255.f, 2.2f), powf((c >> 8 & 255) / 255.f, 2.2f), powf((c & 255) / 255.f, 2.2f));
    }
    else if (!strncmp(argv[1], "monitor", 7)) { mapa = monitor; if (argv[1][7]) LABIO = .92f; ancho = 4.f; alto = .2f; lejos = 60; SUELO = 0; }
    else if (!strcmp(argv[1], "bahia")) { mapa = bahia; ancho = 4.f; alto = .1f; lejos = 60; SUELO = 0; }
    else if (!strcmp(argv[1], "porta")) { mapa = porta; ancho = 4.2f; alto = .1f; lejos = 60; SUELO = 0; }
    else if (!strcmp(argv[1], "impresora")) { mapa = impresora; ancho = 4.4f; alto = .2f; lejos = 60; SUELO = 0; }
    else if (!strncmp(argv[1], "hongo", 5)) { mapa = hongo; HUNDE = argv[1][5] == '1'; ancho = 2.f; alto = .3f; lejos = 30; SUELO = 0; }
    else if (!strncmp(argv[1], "korry", 5)) { mapa = korry; HUNDE = argv[1][5] == '1'; ancho = 1.1f; alto = .1f; lejos = 40; SUELO = 0; }
    else if (!strcmp(argv[1], "repisa")) { mapa = repisa; ancho = 2.f; alto = .1f; lejos = 400; SUELO = 0; }
    else if (!strcmp(argv[1], "parteluz")) { mapa = parteluz; ancho = .5f; alto = .1f; lejos = 400; SUELO = 0; TINTE = v(.135f, .190f, .165f); }
    else if (!strcmp(argv[1], "placa")) { mapa = placa; ancho = 2.f; alto = .05f; lejos = 60; SUELO = 0; }
    else if (!strcmp(argv[1], "tabla")) { mapa = tabla; ancho = 6.5f; cy = .19f; alto = .1f; lejos = 60; SUELO = 0; }
    else if (!strcmp(argv[1], "tablilla")) { mapa = tablilla; ancho = 1.5f; alto = .1f; lejos = 60; SUELO = 0; }
    else if (!strcmp(argv[1], "libreta")) { mapa = libreta; ancho = 1.7f; alto = .1f; lejos = 60; SUELO = 0; TINTE = v(.022f, .052f, .150f); }
    else if (!strcmp(argv[1], "espiral")) { mapa = espiral; ancho = 4.f; alto = .1f; lejos = 400; SUELO = 0; }
    else if (!strcmp(argv[1], "dado")) { mapa = dado_parado; ancho = 1.9f; alto = .9f; lejos = 40; SUELO = 0; }
    else return 2;
    if (plano) { en_relieve(W, H, S, ancho, cx, cy, alto, lejos); return 0; }
    LAMPARA = v(-4.6f, 5.8f, 13.f);
    uint16_t *sale = malloc((size_t)W * H * 8);
#pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        V c = v(0, 0, 0); float al = 0, so = 0;
        for (int i = 0; i < S; i++) for (int j = 0; j < S; j++) {
            float X = ((x + (i + .5f) / S) / W - .5f) * ancho + cx, Y = (.5f * H - (y + (j + .5f) / S)) / W * ancho + cy;
            V ojo = v(cx, cy, alto + lejos), d = uni(men(v(X, Y, alto), ojo));
            float t = lejos * .55f; int m = NADA; V p = ojo;
            for (int k = 0; k < 170; k++) { p = mas(ojo, por(d, t)); if (p.z < 0) break; D q = mapa(p); if (q.d < .0009f) { m = q.m; break; } t += q.d * .82f; }
            if (m == HUECO && p.z >= 0) continue;
            if (m != NADA && p.z >= 0) { V n = normal(p, .0011f); c = mas(c, alumbra(p, d, m, n)); al += 1; }
            else { V s = mas(ojo, por(d, -ojo.z / d.z)); V l = uni(men(LAMPARA, s)); float o = 1 - sombra(mas(s, v(0, 0, .004f)), l, 9, 5.5f), h = 1 - hueco(s, v(0, 0, 1)); so += cl(o * .80f + h * .55f, 0, .92f); }
        }
        float n = S * S, a = al / n, b = so / n, A = cl(a + b * .86f, 0, 1);
        if (al > 0) c = por(c, expo / al);
        float f = A > 0 ? a / A : 0;
        uint16_t *q = sale + ((size_t)y * W + x) * 4; float r[3] = {c.x, c.y, c.z}, sm[3] = {.055f, .022f, .008f};
        for (int k = 0; k < 3; k++) q[k] = (uint16_t)(65535 * cl(powf(tono(r[k]), 1 / 2.2f) * f + sm[k] * (1 - f), 0, 1));
        q[3] = (uint16_t)(65535 * A);
    }
    fwrite(sale, 8, (size_t)W * H, stdout);
    return 0;
}
