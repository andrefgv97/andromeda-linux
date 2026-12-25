/*
    El agua: las olas, que son las mismas para la luz del fondo (agua_luz) y para lo que se ve a través (agua).
    Las medidas van en alturas de la pantalla.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float reloj;
    vec2 lienzo;
    mat4 aros;           // las ondas de las gotas que caen: lugar (xy), cuánto llevan andando y qué tan altas son
    vec4 nada;           // Sudo: lugar (xy), hacia dónde va y si está (0 o 1)
    vec2 aleteo;         // qué foto de él toca; cuánto lleva cruzando, en segundos
    mat4 estela;         // por dónde pasó: ocho lugares, dos por columna, del más nuevo al más viejo
};

const float HONDO = 1.75;                        // qué tan hondo está el piso: qué tanto se junta la luz
const float MIRA = 0.62;                         // y qué tanto se mueve lo que se ve a través
const int OLAS = 14;
// De cada ola: hacia dónde va (en vueltas), qué tan corta es, qué tan empinada y en qué va al empezar.
const vec4 ola[OLAS] = vec4[OLAS](
    vec4(0.071, 8.6, 0.0250, 0.12), vec4(0.193, 10.4, 0.0207, 0.71), vec4(0.402, 12.9, 0.0167, 0.33), vec4(0.561, 15.2, 0.0141, 0.94),
    vec4(0.688, 17.8, 0.0121, 0.55), vec4(0.847, 20.9, 0.0103, 0.08), vec4(0.949, 24.3, 0.0088, 0.62), vec4(0.133, 28.6, 0.0075, 0.27),
    vec4(0.301, 33.5, 0.0064, 0.83), vec4(0.478, 39.2, 0.0055, 0.41), vec4(0.622, 46.0, 0.0041, 0.19), vec4(0.777, 54.0, 0.0030, 0.76),
    vec4(0.021, 63.0, 0.0023, 0.48), vec4(0.247, 74.0, 0.0017, 0.05));

// La pendiente del agua (xy) y cómo cambia: xx, yy, xy.
void agua(vec2 p, out vec2 baja, out vec3 curva) {
    baja = vec2(0.0);
    curva = vec3(0.0);
    for (int i = 0; i < OLAS; i++) {
        float a = ola[i].x * 6.2831853, k = ola[i].y;
        vec2 d = vec2(cos(a), sin(a));
        float f = dot(d, p) * k - reloj * 0.42 * sqrt(k) + ola[i].w * 6.2831853;
        float s = ola[i].z * cos(f), c = -ola[i].z * k * sin(f);
        baja += d * s;
        curva += c * vec3(d.x * d.x, d.y * d.y, d.x * d.y);
    }
    for (int i = 0; i < 4; i++) {
        vec4 o = aros[i];
        if (o.w <= 0.0) continue;
        vec2 v = p - o.xy;
        float r = max(length(v), 1e-3), k = 58.0, ancho = 0.030 + 0.020 * o.z, x = r - 0.17 * o.z;
        float e = exp(-x * x / (ancho * ancho)) * o.w * exp(-0.85 * o.z) * smoothstep(0.0, 0.06, r) / (1.0 + 4.0 * r);
        float s = 0.034 * e * cos(k * x), c = -0.034 * e * k * sin(k * x) - 2.0 * x / (ancho * ancho) * s;
        vec2 u = v / r;
        baja += u * s;
        curva += c * vec3(u.x * u.x, u.y * u.y, u.x * u.y) + s / r * vec3(u.y * u.y, u.x * u.x, -u.x * u.y);
    }
}
