/* El agujero negro, en grande: el mismo de la ventana (agujero.frag), con más pasos, más detalle en el gas y el
   cielo de Andromeda atrás, doblado por la gravedad. Por eso la galaxia sale dos veces: una luz rodea el agujero
   por la izquierda y otra por la derecha. Todo se mide en radios del agujero. Lo llama fondo.py.

     fondo ANCHO ALTO MUESTRAS cielo.rgb ANCHO_CIELO ALTO_CIELO salida.f32 \
           X Y ESCALA ALTURA VUELTA LADEO BRILLO CIELO_X CIELO_Y

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct { float x, y, z; } V;
static V suma(V a, V b, float k) { return (V){a.x + b.x * k, a.y + b.y * k, a.z + b.z * k}; }
static float punto(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V cruz(V a, V b) { return (V){a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static float largo(V a) { return sqrtf(punto(a, a)); }
static V uno(V a) { return suma((V){0, 0, 0}, a, 1 / largo(a)); }
static float mezcla(float a, float b, float t) { return a + (b - a) * t; }
static float limita(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static float suave(float a, float b, float x) { float t = limita((x - a) / (b - a)); return t * t * (3 - 2 * t); }

#define LEJOS 30.0f
#define DENTRO 2.6f
#define ORILLA 13.0f

static float azar(int x, int y, int s) {
    uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u + (uint32_t)s * 2246822519u;
    h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16;
    return (h & 0xffffff) / 16777216.0f;
}
/* Ruido suave que da la vuelta en x cada `n` celdas. */
static float ruido(float x, float y, int n, int s) {
    float fx = floorf(x), fy = floorf(y), u = x - fx, v = y - fy;
    int ix = ((int)fx % n + n) % n, jx = (ix + 1) % n, iy = (int)fy;
    u = u * u * u * (u * (u * 6 - 15) + 10); v = v * v * v * (v * (v * 6 - 15) + 10);
    return mezcla(mezcla(azar(ix, iy, s), azar(jx, iy, s), u), mezcla(azar(ix, iy + 1, s), azar(jx, iy + 1, s), u), v);
}
/* El gas: hebras largas en el sentido del giro, enredadas en espiral porque lo de adentro va más rápido. */
static void gas(float r, float ang, float *cuerpo, float *huecos, float *nudos) {
    float a = ang / 6.2831853f, lr = logf(r / DENTRO), giro = 2.3f / powf(r / DENTRO, 1.5f);
    float n = 0, peso = 0, p = 1;
    for (int i = 0; i < 8; ++i) {
        int na = (int)(3 * powf(1.75f, i));
        float nr = 5.5f * powf(2.05f, i), f = ruido((a + giro + i * 0.137f) * na, lr * nr + 0.35f * i, na, i + 1);
        f = i > 2 ? 1 - fabsf(2 * f - 1) : f;               /* las finas, en crestas: se ven como hilos */
        n += f * p; peso += p; p *= 0.66f;
    }
    *cuerpo = suave(0.26f, 0.80f, n / peso);
    *huecos = suave(0.25f, 0.70f, ruido((a + giro * 0.9f) * 5, lr * 9, 5, 31) * 0.6f + ruido((a + giro) * 11, lr * 24, 11, 32) * 0.4f);
    *nudos = powf(ruido((a + giro) * 37, lr * 60, 37, 41), 5) * 1.6f;
}

static void color_de(float t, float c[3]) {
    static const float K[6][3] = {{.05f, .010f, .10f}, {.34f, .09f, .80f}, {1, .20f, .52f}, {1, .56f, .42f}, {1, .88f, .80f}, {.86f, .94f, 1.12f}};
    static const float D[5][2] = {{0, .28f}, {.22f, .50f}, {.46f, .72f}, {.68f, .95f}, {.95f, 1.5f}};
    for (int j = 0; j < 3; ++j) c[j] = K[0][j];
    for (int i = 0; i < 5; ++i) { float s = suave(D[i][0], D[i][1], t); for (int j = 0; j < 3; ++j) c[j] = mezcla(c[j], K[i + 1][j], s); }
}

static void disco(V p, V rayo, float brillo, float luz[3], float *pasa) {
    float r = sqrtf(p.x * p.x + p.z * p.z);
    if (r < DENTRO || r > ORILLA) return;
    float g, h, k; gas(r, atan2f(p.z, p.x) + 3.14159265f, &g, &h, &k);
    float v = sqrtf(0.5f / fmaxf(r - 1, 0.6f)); V va = {-p.z / r * v, 0, p.x / r * v};
    float doppler = sqrtf(1 - v * v) / (1 + punto(va, rayo)), corre = doppler * sqrtf(1 - 1 / r), x = (r - DENTRO) / (ORILLA - DENTRO);
    float calor = powf(DENTRO / r, 0.85f) * (0.70f + 0.62f * g) * corre * mezcla(0.92f, 1.46f, brillo);
    float cuerpo = suave(0, 0.030f, x) * (1 - suave(0.30f, 1, x)) * (0.22f + 1.15f * g * (0.40f + 0.80f * h));
    float l = cuerpo * powf(corre, 2.6f) * (2.7f * powf(DENTRO / r, 1.55f) + 0.20f) * (1 + 1.7f * k) * (0.16f + 2.05f * powf(brillo, 1.35f));
    float c[3]; color_de(calor, c);
    for (int j = 0; j < 3; ++j) luz[j] += *pasa * c[j] * l;
    *pasa *= 1 - fminf(cuerpo * 1.25f, 0.94f);
}

int main(int n, char **v) {
    if (n != 17) return 2;
    int an = atoi(v[1]), al = atoi(v[2]), finas = atoi(v[3]), ca = atoi(v[5]), cl = atoi(v[6]);
    float cx = an * atof(v[8]), cy = al * atof(v[9]), esc = al * atof(v[10]);            /* dónde está y cuánto mide */
    float alt = atof(v[11]), vu = atof(v[12]), lad = atof(v[13]), brillo = atof(v[14]);  /* desde dónde se ve */
    float corx = an * atof(v[15]), cory = al * atof(v[16]);                              /* cuánto se corre el cielo */
    uint8_t *cielo = malloc((size_t)ca * cl * 3); FILE *f = fopen(v[4], "rb");
    if (!f || fread(cielo, 3, (size_t)ca * cl, f) != (size_t)ca * cl) return 3;
    fclose(f);
    float *sale = calloc((size_t)an * al * 4, sizeof(float)), lin[256];
    for (int i = 0; i < 256; ++i) lin[i] = powf(i / 255.0f, 1.9f);
    float cg = cosf(lad), sg = sinf(lad), c_ = cosf(alt), s_ = sinf(alt), cv = cosf(vu), sv = sinf(vu);
    V ade = {-sv * c_, -s_, cv * c_}, der = {cv, 0, sv}, arr = cruz(ade, der);
    float ek = (float)ca / an;                                /* del dibujo al cielo */
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < al; ++y) for (int x = 0; x < an; ++x) {
        float tot[4] = {0, 0, 0, 0}, cerca = hypotf(x + .5f - cx, y + .5f - cy) / esc;
        int ms = cerca > 2.4f && cerca < 3.0f ? 4 * finas : finas;      /* el anillo de luz es delgadísimo */
        for (int m = 0; m < ms * ms; ++m) {
            float px = x + (m % ms + 0.5f) / ms, py = y + (m / ms + 0.5f) / ms;
            float sx = (px - cx) / esc, sy = -(py - cy) / esc, t = sx * cg + sy * sg; sy = -sx * sg + sy * cg; sx = t;
            V p = suma((V){0, 0, 0}, ade, -LEJOS), d = uno(suma(suma(suma((V){0, 0, 0}, ade, LEJOS), der, sx), arr, sy));
            float luz[3] = {0, 0, 0}, pasa = 1, niebla = 0;
            int adentro = 0;
            {
                V h = cruz(p, d); float h2 = punto(h, h), r = LEJOS; V a = suma((V){0, 0, 0}, p, -1.5f * h2 / powf(r, 5));
                for (int i = 0; i < 700; ++i) {
                    float dl = 0.050f * fmaxf(r - 0.78f, 0.16f); V antes = p;
                    d = suma(d, a, dl * 0.5f); p = suma(p, d, dl); r = largo(p);
                    a = suma((V){0, 0, 0}, p, -1.5f * h2 / (r * r * r * r * r)); d = suma(d, a, dl * 0.5f);
                    if (antes.y * p.y < 0) { float q = antes.y / (antes.y - p.y); V en = suma(antes, suma(p, antes, -1), q); disco(en, uno(d), brillo, luz, &pasa); }
                    float plano = sqrtf(p.x * p.x + p.z * p.z);
                    if (plano > 1.6f && plano < 18) niebla += pasa * dl * expf(-fabsf(p.y) * 2.1f - plano * 0.30f) * suave(1.6f, 3.2f, plano) * (1 - suave(6, 18, plano));
                    if (r < 1) { adentro = 1; break; }
                    if ((r > 32 && punto(p, d) > 0) || pasa < 0.01f) break;
                }
            }
            if (!adentro && pasa > 0.01f) {
                /* Lo que le falta doblarse desde aquí hasta el infinito. */
                float r = largo(p), bb = largo(cruz(p, d)), co = sqrtf(fmaxf(0, 1 - bb * bb / (r * r)));
                V hacia = uno(suma(p, d, -punto(p, d)));
                V g = uno(suma(d, hacia, -(1 - co) / bb));
                float gx = punto(g, der), gy = punto(g, arr), gz = fmaxf(punto(g, ade), 0.12f), k = LEJOS * esc / gz;
                gx *= k; gy *= k;                             /* sin doblarse, cada rayo cae en su mismo punto */
                float qx = (cx + gx * cg - gy * sg + corx) * ek, qy = (cy - (gx * sg + gy * cg) + cory) * ek;
                /* Fuera de la foto, el cielo sigue en espejo. */
                qx = fmodf(fabsf(qx), 2.0f * ca); if (qx >= ca) qx = 2 * ca - 1 - qx;
                qy = fmodf(fabsf(qy), 2.0f * cl); if (qy >= cl) qy = 2 * cl - 1 - qy;
                int ix = (int)fminf(fmaxf(qx - .5f, 0), ca - 2), iy = (int)fminf(fmaxf(qy - .5f, 0), cl - 2);
                float ux = limita(qx - .5f - ix), uy = limita(qy - .5f - iy); const uint8_t *z = cielo + 3 * ((size_t)iy * ca + ix);
                for (int j = 0; j < 3; ++j) luz[j] += pasa * mezcla(mezcla(lin[z[j]], lin[z[3 + j]], ux), mezcla(lin[z[3 * ca + j]], lin[z[3 * ca + 3 + j]], ux), uy);
            }
            float nb = niebla * 0.40f * brillo * (adentro ? 0.30f : 1);
            luz[0] += 0.62f * nb; luz[1] += 0.20f * nb; luz[2] += 0.72f * nb;
            for (int j = 0; j < 3; ++j) tot[j] += luz[j];
            tot[3] += adentro ? pasa : 0;
        }
        for (int j = 0; j < 4; ++j) sale[4 * ((size_t)y * an + x) + j] = tot[j] / (ms * ms);
    }
    f = fopen(v[7], "wb"); fwrite(sale, 16, (size_t)an * al, f); fclose(f);
    return 0;
}
