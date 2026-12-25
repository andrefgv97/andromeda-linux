#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    Sombra de hojas: por una ventana redonda entra el Sol, pasa entre las ramas de un olivo y cae sobre la tela.
    La ventana y las hojas se proyectan de verdad: siguen los dobleces, se mueven con la hora y con el viento, y
    lo que está más lejos se ve más borroso.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "comun.glsl"
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float proporcion;
    float reloj;
    float viento;            // 0 calma, 1 ráfaga
    float asoma;             // Sudo: 0 escondido, 1 de pie en la ventana
    float cuadro;            // cuál de sus 24 dibujos, y cuánto del que sigue
    float seViene;           // de qué lado de la ventana sale
    vec2 centro;             // dónde cae la luz
    vec2 forma;              // qué tan larga y qué tan ladeada llega
    vec4 dondeEtiqueta;
    vec4 rumbo;              // hacia dónde está el Sol (x, y, z)
    vec4 sol;                // su luz
    vec4 cielo;              // la del cuarto
};
layout(binding = 1) uniform sampler2D tela;
layout(binding = 2) uniform sampler2D ramas;
layout(binding = 3) uniform sampler2D sudo;
layout(binding = 4) uniform sampler2D etiqueta;

vec2 gira(vec2 p, vec2 eje, float a) {
    float c = cos(a), s = sin(a);
    return eje + mat2(c, s, -s, c) * (p - eje);
}

float suSombra(float n, vec2 s) { return texture(sudo, (vec2(mod(n, 6.0), floor(n / 6.0)) + s) / vec2(6.0, 4.0)).r; }

void main() {
    vec2 p = (qt_TexCoord0 - 0.5) * vec2(proporcion, 1.0);
    vec4 t = texture(tela, qt_TexCoord0);
    vec3 n = vec3(t.xy, sqrt(max(0.0, 1.0 - dot(t.xy, t.xy))));

    // Este punto de la tela, visto desde la ventana (de −1 a 1)
    vec2 q = p - centro + rumbo.xy / max(rumbo.z, 0.62) * t.w * 0.85;
    vec2 w = vec2(q.x - q.y * forma.y, q.y / forma.x) / 0.425;
    float r = length(w), a = atan(w.y, w.x);
    float e = 0.016;
    float entra = smoothstep(1.0 + e, 1.0 - e, r);
    entra *= 1.0 - smoothstep(e, 0.0, abs(r - 0.29) - 0.011);           // el aro de en medio
    float gajo = abs(fract(a * 8.0 / 6.28318 + 0.5) - 0.5) / 8.0 * 6.28318 * r;
    entra *= 1.0 - smoothstep(e, 0.0, gajo - 0.009) * step(0.29, r);    // y sus ocho varillas
    // El vidrio viejo hace olas
    float ola = sin(w.x * 5.0 + 3.0 * ruido(w * 2.0 + 7.0)) * sin(w.y * 4.0 + 3.0 * ruido(w * 2.3 + 31.0));
    entra *= 0.93 + 0.12 * ola;

    // Las tres ramas, cada una a su paso
    vec2 f = w * 0.40 + 0.5;
    float fuerza = 0.35 + 0.65 * viento;
    vec2 tiembla = vec2(sin(f.y * 31.0 + reloj * 4.3) + 0.6 * sin(f.x * 47.0 - reloj * 5.9), cos(f.x * 29.0 + reloj * 3.7) + 0.6 * sin(f.y * 41.0 + reloj * 6.1));
    float lejosDe = distance(f, vec2(0.96, 0.02));
    vec2 f1 = gira(f, vec2(0.96, -0.04), fuerza * (0.030 * sin(reloj * 0.83) + 0.017 * sin(reloj * 1.71 + 1.0))) + tiembla * 0.0021 * fuerza * lejosDe;
    vec2 f2 = gira(f, vec2(0.60, -0.25), fuerza * (0.024 * sin(reloj * 0.67 + 1.3) + 0.013 * sin(reloj * 1.43 + 2.0))) + tiembla.yx * 0.0017 * fuerza;
    vec2 f3 = gira(f, vec2(0.70, -0.60), fuerza * (0.018 * sin(reloj * 0.53 + 2.9) + 0.008 * sin(reloj * 1.13))) + 0.004 * fuerza * vec2(sin(reloj * 0.91), cos(reloj * 0.77));
    float hojas = (1.0 - 0.97 * texture(ramas, f1).r) * (1.0 - 0.94 * texture(ramas, f2).g) * (1.0 - 0.90 * texture(ramas, f3).b);

    // Y de vez en cuando alguien se asoma
    vec2 s = vec2((w.x - seViene) / 0.92, (w.y - 1.02 + 0.92 * asoma) / 0.92) + vec2(0.5, 0.0);
    if (asoma > 0.0 && s.x > 0.005 && s.x < 0.995 && s.y > 0.005 && s.y < 0.995)
        hojas *= 1.0 - 0.96 * mix(suSombra(floor(cuadro), s), suSombra(mod(floor(cuadro) + 1.0, 24.0), s), fract(cuadro));

    float luz = entra * hojas;
    float pega = max(0.0, dot(n, rumbo.xyz)) / rumbo.z;
    vec3 c = deTinta(vec3(0.835, 0.785, 0.700)) * t.z;
    vec2 u = (p - dondeEtiqueta.xy) / dondeEtiqueta.zw + 0.5;
    if (u.x > 0.0 && u.x < 1.0 && u.y > 0.0 && u.y < 1.0) {
        vec4 x = texture(etiqueta, vec2(clamp(u.x * 0.5, 0.001, 0.498), u.y));
        c = mix(c, deTinta(x.rgb / max(x.a, 0.004)), x.a);
    }
    vec3 sombra = cielo.rgb * max(0.25, 0.70 + 0.30 * n.z + 0.62 * dot(n.xy, vec2(-0.45, -0.75)));
    sombra += sol.rgb * 0.085 * exp(-r * r * 0.62);                     // lo que rebota de la mancha de luz
    c *= sombra + sol.rgb * luz * pega;
    c *= 1.0 - 0.30 * smoothstep(0.42, 1.15, length(p * vec2(0.80, 1.0)));
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
