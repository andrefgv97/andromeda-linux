#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    Una burbuja de jabón. Es una cáscara tan delgada que la luz rebota dos veces, en la cara de adelante y en
    la de atrás (por eso el invernadero se ve derecho y, más chico, de cabeza), y los dos rebotes se estorban
    o se ayudan según el grosor: de ahí los colores. El jabón escurre: arriba queda más delgada.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "comun.glsl"
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float reloj;
    float semilla;
    float puntos;        // cuántos puntos de la pantalla mide su radio
    float borrosa;       // 0 en foco; 1, muy cerca o muy lejos
    float rompe;         // cuánto lleva reventándose, en segundos (negativo: entera)
    vec2 donde;          // su lugar en la pantalla, de −1 a 1 (para saber desde dónde se ve)
};
layout(binding = 1) uniform sampler2D cuarto;

const float PI = 3.14159265, TAU = 6.2831853;
const float MARGEN = 1.6;                        // el dibujo es más grande que ella: las gotitas salen volando

vec3 invernadero(vec3 r, float lod) {
    // La cámara mira a los 170°, un poco hacia arriba. Atrás de ella queda la ventana redonda.
    const float lo = 2.96706, la = 0.41888;
    vec3 f = vec3(cos(la) * cos(lo), cos(la) * sin(lo), sin(la)), d = vec3(sin(lo), -cos(lo), 0.0), u = cross(d, f);
    vec3 v = r.x * d + r.y * u - r.z * f;
    vec2 t = vec2(fract(atan(v.y, v.x) / TAU), 0.5 - asin(clamp(v.z, -1.0, 1.0)) / PI);
    return estirada(textureLod(cuarto, t, lod).rgb);
}

void main() {
    vec2 q = (qt_TexCoord0 * 2.0 - 1.0) * vec2(MARGEN, -MARGEN);
    float a = atan(q.y, q.x), l = length(q);
    // Tiembla: se estira y se achata, como gelatina.
    float t = reloj + semilla * 31.0;
    float tiembla = 0.016 * sin(2.0 * a + t * 1.9) * sin(t * 1.3) + 0.010 * sin(3.0 * a - t * 2.7);
    q /= 1.0 + tiembla;
    l /= 1.0 + tiembla;
    vec3 suma = vec3(0.0);
    float tapa = 0.0, suave = 1.2 / puntos + 0.16 * borrosa;

    float entera = 1.0;
    vec3 roto = normalize(vec3(sin(semilla * 40.0), 0.7 + 0.3 * cos(semilla * 23.0), 0.6));
    if (l < 1.0 + suave) {
        float r2 = min(l * l, 0.9995), z = sqrt(1.0 - r2);
        vec3 n = vec3(q * min(1.0, 0.99975 / max(l, 1e-4)), z);
        if (rompe >= 0.0) entera = smoothstep(-0.10, 0.02, -dot(n, roto) + cos(min(rompe / 0.15, 1.0) * PI));
        vec3 v = normalize(vec3(donde * vec2(0.62, 0.39), -1.0));
        float c = max(-dot(v, n), 0.012);
        // El jabón baja en remolinos lentos.
        vec2 s = vec2(atan(n.x, n.z + 0.4) * 1.3, n.y * 1.5) + semilla * 9.0;
        float g = nube(s * 1.4 + vec2(t * 0.05, t * 0.09)), g2 = nube(s * 3.1 + g * 2.6 + vec2(-t * 0.07, t * 0.12));
        float grueso = 330.0 - 190.0 * n.y + 330.0 * (g2 - 0.45) + 60.0 * sin(t * 0.11 + semilla * 20.0);
        float ct = sqrt(1.0 - (1.0 - c * c) / 1.7689);
        vec3 onda = sin(TAU * 1.33 * max(grueso, 12.0) * ct / vec3(640.0, 535.0, 450.0));
        vec3 pelicula = onda * onda;
        float f = 0.02 + 0.98 * pow(1.0 - c, 5.0);
        vec3 da = min(7.0 * f * pelicula + 0.006, vec3(0.96));      // un poco más de lo que daría: aquí no hay sol de verdad
        float lod = log2(max(1304.0 / (2.0 * puntos), 1.0)) - 0.4 + 3.4 * borrosa;
        vec3 r1 = reflect(v, n), r2v = reflect(v, vec3(-n.xy, n.z));
        suma = invernadero(r1, lod) * da + invernadero(r2v, lod + 0.3) * da * (1.0 - da) * 0.85;
        suma += vec3(0.80, 0.95, 1.0) * 0.05 * pow(1.0 - c, 2.0);
        tapa = 0.03 + 0.34 * pow(1.0 - c, 3.0);
        float orilla = smoothstep(1.0 + suave * 0.4, 1.0 - suave, l) * entera;
        suma *= orilla;
        tapa *= orilla;
    }
    // Al reventar, la orilla del hueco lleva gotitas, y salen disparadas.
    if (rompe >= 0.0 && rompe < 0.75) {
        float va = rompe / 0.75;
        for (int i = 0; i < 22; i++) {
            vec2 h = azar2(vec2(float(i), semilla * 91.0));
            float b = TAU * h.x, sale = 0.75 + 0.40 * h.y + (0.25 + 0.40 * h.y) * (1.0 - exp(-4.0 * va));
            vec2 g = vec2(cos(b), sin(b)) * sale - vec2(0.0, 0.30 * va * va);
            float m = (0.017 + 0.022 * h.y) * (1.0 - 0.4 * va) + 0.6 / puntos;
            float gota = smoothstep(m, m * 0.3, length(q - g)) * (1.0 - va) * step(0.03, rompe);
            suma += vec3(0.90, 0.98, 1.0) * 1.5 * gota;
        }
    }
    fragColor = vec4(suma, tapa) * qt_Opacity;
}
