#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    El tocadiscos: la mesa es una foto (modelos/tocadiscos.py) y aquí gira lo que gira. La galleta da
    33 vueltas y un tercio por minuto, los surcos centellean al pasar por el brillo de la lámpara, Sudo baila
    en el centro y el café humea.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "comun.glsl"
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float vuelta;        // cuánto lleva girado el disco, en vueltas (a la derecha)
    float cuadro;        // qué foto de Sudo toca
    float reloj;
    vec2 lienzo;
};
layout(binding = 1) uniform sampler2D mesa;
layout(binding = 2) uniform sampler2D llega;
layout(binding = 3) uniform sampler2D encima;
layout(binding = 4) uniform sampler2D galleta;
layout(binding = 5) uniform sampler2D bailarin;

// La misma cámara de modelos/tocadiscos.py
const vec3 OJO = vec3(0.040, -0.800, 0.640), MIRA = vec3(0.040, 0.012, -0.030);
const float ABRE = 0.44522869;                                                      // la tangente de medio ángulo: 48°
const float TAU = 6.2831853, DISCO = 0.1500, GALLETA = 0.0500;
const vec3 CAFE = vec3(0.415, 0.150, -0.038);
const vec4 SUDO = vec4(0.45531562, 0.42325759, 0.03792373, 0.0);                    // dónde está en la foto y qué tan grande

vec3 frente() { return normalize(MIRA - OJO); }
vec3 lado() { return normalize(cross(frente(), vec3(0.0, 0.0, 1.0))); }
vec3 enFoto(vec3 p) {
    vec3 d = p - OJO, a = frente(), u = lado(), v = cross(u, a);
    float z = dot(d, a);
    return vec3(0.5 + 0.5 * dot(d, u) / (z * ABRE), 0.5 - 0.5 * dot(d, v) / (z * ABRE) * 16.0 / 9.0, z);
}

void main() {
    vec2 f = cubre(qt_TexCoord0, lienzo);
    vec3 c = estirada(texture(mesa, f).rgb);

    // ── El disco ──
    vec3 a = frente(), u = lado(), v = cross(u, a);
    vec3 r = a + ABRE * ((2.0 * f.x - 1.0) * u + (1.0 - 2.0 * f.y) * 9.0 / 16.0 * v);
    vec2 p = (OJO + r * (-OJO.z / r.z)).xy;
    float l = length(p), suave = fwidth(l);
    float tapa = texture(encima, f).r;
    if (l < DISCO + 0.002) {
        // Los surcos llevan la música escrita: por eso el brillo tiembla cuando pasan.
        float g = atan(p.y, p.x) + vuelta * TAU;
        float canto = sin(l * 4100.0) * 1.7 + sin(l * 910.0 + 1.3) * 2.3;
        float tiembla = 0.30 * sin(g * 5.0 + canto) + 0.26 * sin(g * 11.0 - canto * 1.4 + 2.1) + 0.22 * sin(g * 23.0 + canto * 2.2) + 0.20 * sin(g * 47.0 + l * 6200.0);
        float surcos = smoothstep(0.0545, 0.0560, l) * smoothstep(0.1455, 0.1435, l);
        vec3 vinil = c * (1.0 + 0.34 * tiembla * surcos);
        // Un par de motas que dan la vuelta con él
        vec2 q = vec2(l * 95.0, g * 9.0 / TAU * 6.0), i = floor(q);
        vec2 h = azar2(i + 3.0);
        float mota = step(0.80, azar(i + 11.0)) * smoothstep(0.055, 0.0, length((fract(q) - 0.2 - 0.6 * h) * vec2(1.0, l * 8.0)));
        vec3 blanca = estirada(texture(llega, f).rgb);
        vinil += blanca * 0.030 * mota * surcos;

        // La galleta: papel impreso, con la luz que le llega y un brillo apenas.
        float ang = vuelta * TAU, co = cos(ang), se = sin(ang);
        vec2 e = mat2(co, se, -se, co) * p / GALLETA;
        vec2 t = 0.5 + 0.5 * vec2(e.x, -e.y);
        vec3 tinta = deTinta(texture(galleta, t).rgb);
        vec3 papel = tinta * blanca * 0.92 + c * 0.55;
        papel *= 1.0 - 0.45 * smoothstep(GALLETA - 0.0011, GALLETA - 0.0002, l);
        float en = smoothstep(GALLETA + suave * 0.7, GALLETA - suave * 0.7, l);
        c = mix(mix(vinil, papel, en), c, tapa);
    }

    // ── Sudo, que baila sobre el estabilizador ──
    vec2 s = (f - SUDO.xy) / vec2(SUDO.z, SUDO.z * 16.0 / 9.0);
    if (abs(s.x) < 1.0 && abs(s.y) < 1.0) {
        vec2 casilla = vec2(mod(cuadro, 9.0), floor(cuadro / 9.0));
        vec2 t = (casilla + clamp(0.5 + 0.5 * s, 0.004, 0.996)) / vec2(9.0, 6.0);
        vec4 el = textureLod(bailarin, t, max(0.0, log2(512.0 * SUDO.z * 0.0 + 256.0 * fwidth(f.x) / (2.0 * SUDO.z))));
        vec3 luz = estirada(el.a > 0.0 ? el.rgb / el.a : vec3(0.0));
        c = mix(c, luz, el.a);
    }

    // ── El vapor del café ──
    vec3 b = enFoto(CAFE);
    float alto = 0.30, ancho = 0.034;
    vec2 w = vec2((f.x - b.x) * 16.0 / 9.0, b.y - f.y);
    float y = w.y / alto;
    if (y > -0.06 && y < 1.0 && abs(w.x) < 0.14) {
        float x = w.x / ancho;
        x += (nube(vec2(y * 2.6 - reloj * 0.16, reloj * 0.05)) - 0.5) * 3.4 * y + sin(y * 5.0 - reloj * 0.5) * 0.35 * y;
        float hebra = nube(vec2(x * 1.7 + 4.0, y * 3.1 - reloj * 0.30)), otra = nube(vec2(x * 3.4 - 7.0, y * 5.3 - reloj * 0.46 + hebra * 1.5));
        float d = smoothstep(0.42, 0.78, hebra * 0.62 + otra * 0.42);
        d *= exp(-x * x / (0.55 + 1.6 * y)) * smoothstep(-0.05, 0.10, y) * pow(max(0.0, 1.0 - y), 1.6);
        c = mix(c, vec3(1.02, 0.86, 0.68) * 0.72, 0.42 * d);
    }
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
