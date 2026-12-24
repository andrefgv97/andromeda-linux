#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    El oído de la máquina: la luz. Vidrio visto con rayos X: brilla donde la superficie está de canto, y
    cada pared se suma a las de atrás. No tapa nada: por eso no importa cuál se dibuja primero.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "oido.glsl"
layout(location = 0) in vec2 uv;
layout(location = 1) in vec3 normal;
layout(location = 2) in vec3 mira;
layout(location = 0) out vec4 fragColor;
layout(binding = 1) uniform sampler2D escala;       // las marcas grabadas en las pinzas

float pulso(float s, float n) {
    // Por cada cable va entrando una señal: un golpe de luz con su cola.
    float x = fract(s + reloj * 0.16 + n * 0.37);
    return pow(x, 14.0) * smoothstep(1.0, 0.985, x) + 0.35 * pow(fract(x + 0.5), 30.0) * smoothstep(1.0, 0.99, fract(x + 0.5));
}

void main() {
    vec3 n = normalize(normal), v = normalize(mira);
    float frente = abs(dot(n, v)), canto = 1.0 - frente;
    vec3 luz1 = normalize(vec3(-0.5, 0.75, 0.55)), luz2 = normalize(vec3(0.8, -0.2, 0.4));
    vec3 cara = dot(n, v) < 0.0 ? -n : n;
    float brillo = pow(max(dot(cara, normalize(luz1 + v)), 0.0), 90.0) + 0.45 * pow(max(dot(cara, normalize(luz2 + v)), 0.0), 40.0);
    float orilla = pow(canto, 2.6);
    vec3 c;
    if (pieza < 0.5) {
        // El caracol: la pared, sus costillas y la luz que trae adentro.
        float adentro = 0.0;
        for (int i = 0; i < 3; ++i) {
            float t = reloj * (0.23 + 0.05 * float(i)) + float(i) * 0.37;
            float llega = 0.22 + 0.68 * fract(sin(floor(t) * 91.7 + float(i) * 13.1) * 437.5);
            float va = fract(t) * 1.25;
            adentro += exp(-pow((uv.x - va * llega) / 0.075, 2.0)) * smoothstep(1.25, 0.8, va);
        }
        c = vidrio.rgb * (0.030 + 0.62 * orilla + 0.07 * pow(canto, 1.2)) + viva.rgb * adentro * (0.05 + 0.60 * orilla) + mix(vidrio.rgb, vec3(1.0), 0.75) * brillo * 0.55;
        c *= mix(0.80, 1.45, smoothstep(0.1, 0.95, uv.x));
    } else if (pieza < 1.5) {
        float fila = smoothstep(0.24, 0.0, abs(fract(uv.x * 260.0) - 0.5)) * smoothstep(0.5, 0.36, abs(uv.y - 0.5));
        float borde = smoothstep(0.40, 0.50, abs(uv.y - 0.5));
        float mueve = clamp(1.0 - frente, 0.0, 1.0);
        c = viva.rgb * (0.020 + 0.20 * fila + 0.42 * borde + 0.85 * mueve * fila) * mix(0.60, 1.25, uv.x);
    } else if (pieza < 2.5) {
        float fibra = pow(0.5 + 0.5 * cos(uv.x * TAU * 120.0), 6.0);
        float corre = pow(fract(uv.y * 0.8 - reloj * 0.35 + fract(sin(floor(uv.x * 120.0) * 12.9) * 43.7)), 10.0);
        c = (vidrio.rgb * 0.13 + viva.rgb * corre * 0.75) * fibra * smoothstep(1.0, 0.55, uv.y);
    } else if (pieza < 3.5) {
        // La ventana oval: una piel delgada que late con cada señal que entra.
        float ventana = length((uv - vec2(0.13, 0.44)) * vec2(1.5, 1.0)) / 0.13, late = pow(max(0.0, sin(reloj * TAU * 0.5)), 6.0);
        float aro = exp(-pow((ventana - 1.0) / 0.10, 2.0)) + 0.5 * exp(-pow((ventana - 0.62 - 0.10 * late) / 0.07, 2.0));
        c = viva.rgb * (aro * (0.10 + 0.35 * late) + smoothstep(1.0, 0.2, ventana) * 0.30 * late);
        c += vidrio.rgb * (0.035 + 0.62 * orilla) + mix(vidrio.rgb, vec3(1.0), 0.75) * brillo * 0.6;
    } else if (pieza < 4.5) {
        float corre = pow(fract(uv.x * 1.0 - reloj * 0.11 * (1.0 + 0.3 * numero) + numero * 0.31), 9.0);
        c = vidrio.rgb * (0.07 + 0.66 * orilla) + viva.rgb * corre * (0.12 + 0.75 * orilla) + mix(vidrio.rgb, vec3(1.0), 0.75) * brillo * 0.5;
    } else if (pieza < 5.5) {
        // Cuatro caras y cuatro cantos; en la de enfrente van grabadas las frecuencias que se oyen.
        float lado = fract(uv.y * 4.0 + 0.5), cual = floor(uv.y * 4.0 + 0.5);
        float arista = pow(abs(lado * 2.0 - 1.0), 14.0);
        float marca = cual == 1.0 ? texture(escala, vec2(1.0 - uv.x, lado)).r : 0.0;
        float punta = smoothstep(0.985, 1.0, abs(uv.x * 2.0 - 1.0)) + 0.6 * (exp(-pow((uv.x - 0.305) / 0.004, 2.0)) + exp(-pow((uv.x - 0.405) / 0.004, 2.0)) + exp(-pow((uv.x - 0.605) / 0.004, 2.0)) + exp(-pow((uv.x - 0.705) / 0.004, 2.0)));
        c = vidrio.rgb * (0.020 + 0.05 * canto + 0.34 * arista + 0.20 * punta) + mix(vidrio.rgb, viva.rgb, 0.35) * marca * 0.42 + mix(vidrio.rgb, vec3(1.0), 0.7) * brillo * 0.18;
    } else if (pieza < 6.5) {
        c = vidrio.rgb * (0.10 + 0.72 * orilla) + mix(vidrio.rgb, vec3(1.0), 0.8) * brillo * 1.1 + viva.rgb * exp(-uv.x * 14.0) * 0.9;
    } else if (numero > 2.5) {
        c = vidrio.rgb * 0.30 * (1.0 - 0.6 * uv.x) + viva.rgb * pow(fract(uv.x * 0.7 - reloj * 0.10 + numero * 0.31), 60.0) * 0.9;
    } else {
        c = vidrio.rgb * (0.060 + 0.52 * pow(canto, 1.8)) + viva.rgb * pulso(uv.x, numero) * (0.25 + 0.75 * canto) + vec3(0.6, 0.9, 0.5) * brillo * 0.35;
        c *= 1.0 - 0.45 * smoothstep(0.4, 1.0, uv.x);
    }
    fragColor = vec4(c * qt_Opacity, 0.0);
}
