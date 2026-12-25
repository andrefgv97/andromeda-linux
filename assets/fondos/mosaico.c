/* Teselas acomodadas a mano, o casi: cada una es un cuadrito girado como manda el dibujo, y entre todas se
   empujan hasta repartirse el piso (diagramas de Voronoi con distancia de cuadrado, el método de A. Hausner).

     mosaico ANCHO ALTO TESELAS VUELTAS campo.f32 salida.i32 sitios.f32

   campo.f32: hacia dónde va el dibujo en cada punto, en radianes. salida.i32: de qué tesela es cada punto.
   sitios.f32: x, y y giro de cada una.

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int c, char **v) {
    if (c != 8) return 2;
    int an = atoi(v[1]), al = atoi(v[2]), n = atoi(v[3]), vueltas = atoi(v[4]);
    size_t todo = (size_t)an * al;
    float *campo = malloc(todo * 4), *s = malloc((size_t)n * 12);
    int *de = malloc(todo * 4);
    FILE *f = fopen(v[5], "rb");
    if (!f || fread(campo, 4, todo, f) != todo) return 3;
    fclose(f);
    f = fopen(v[7], "rb");
    if (!f || fread(s, 12, n, f) != (size_t)n) return 4;
    fclose(f);
    float lado = sqrtf((float)todo / n);
    int celda = (int)ceilf(lado * 1.5f), cx = an / celda + 1, cy = al / celda + 1;
    int *cabeza = malloc((size_t)cx * cy * 4), *sigue = malloc((size_t)n * 4);
    double *suma = malloc((size_t)n * 24);
    for (int it = 0; it <= vueltas; ++it) {
        memset(cabeza, -1, (size_t)cx * cy * 4);
        for (int i = 0; i < n; ++i) {
            int gx = (int)(s[3 * i] / celda), gy = (int)(s[3 * i + 1] / celda);
            gx = gx < 0 ? 0 : gx >= cx ? cx - 1 : gx; gy = gy < 0 ? 0 : gy >= cy ? cy - 1 : gy;
            sigue[i] = cabeza[gy * cx + gx]; cabeza[gy * cx + gx] = i;
        }
        memset(suma, 0, (size_t)n * 24);
        for (int y = 0; y < al; ++y) for (int x = 0; x < an; ++x) {
            int gx = x / celda, gy = y / celda, mejor = -1; float dm = 1e9f;
            for (int j = gy - 1; j <= gy + 1; ++j) for (int i = gx - 1; i <= gx + 1; ++i) {
                if (i < 0 || j < 0 || i >= cx || j >= cy) continue;
                for (int k = cabeza[j * cx + i]; k >= 0; k = sigue[k]) {
                    float dx = x - s[3 * k], dy = y - s[3 * k + 1], co = cosf(s[3 * k + 2]), se = sinf(s[3 * k + 2]);
                    float a = fabsf(dx * co + dy * se), b = fabsf(-dx * se + dy * co), d = a > b ? a : b;
                    if (d < dm) { dm = d; mejor = k; }
                }
            }
            de[(size_t)y * an + x] = mejor;
            if (mejor >= 0) { suma[3 * mejor] += x; suma[3 * mejor + 1] += y; suma[3 * mejor + 2] += 1; }
        }
        if (it == vueltas) break;
        for (int i = 0; i < n; ++i) if (suma[3 * i + 2] > 0) {
            float x = suma[3 * i] / suma[3 * i + 2], y = suma[3 * i + 1] / suma[3 * i + 2];
            s[3 * i] = x; s[3 * i + 1] = y;
            s[3 * i + 2] = campo[(size_t)((int)y) * an + (int)x];
        }
    }
    f = fopen(v[6], "wb"); fwrite(de, 4, todo, f); fclose(f);
    f = fopen(v[7], "wb"); fwrite(s, 12, n, f); fclose(f);
    return 0;
}
