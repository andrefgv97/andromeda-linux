#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    La alberca de la galaxia: el mosaico (agua.py) visto a través del agua, con la luz del sol que baila en el
    fondo (agua_luz), los destellos de la superficie y, de vez en cuando, Sudo que pasa nadando.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "agua.glsl"
#include "comun.glsl"
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(binding = 1) uniform sampler2D mosaico;
layout(binding = 2) uniform sampler2D fondo;             // la luz que llega al fondo
layout(binding = 3) uniform sampler2D nadador;

const vec2 SOL = vec2(0.62, 0.78);                       // hacia dónde se va la sombra
const float TAMANO = 0.115;                              // medio lado de la foto de Sudo, en alturas

vec4 sudo(vec2 p, float suave) {
    vec2 v = p - nada.xy;
    float c = cos(nada.z), s = sin(nada.z);
    v = vec2(v.x * c + v.y * s, -v.x * s + v.y * c) / TAMANO;
    if (abs(v.x) >= 1.0 || abs(v.y) >= 1.0) return vec4(0.0);
    vec2 casilla = vec2(mod(aleteo.x, 8.0), floor(aleteo.x / 8.0));
    return textureLod(nadador, (casilla + clamp(0.5 + 0.5 * vec2(v.x, -v.y), 0.02, 0.98)) / vec2(8.0, 2.0), suave);
}

// Sus burbujas: suben hacia uno, así que crecen, se mecen y se acaban.
vec2 burbujas(vec2 p) {
    vec2 suma = vec2(0.0);
    for (int i = 0; i < 16; i++) {
        vec4 c = estela[i / 4];
        vec2 o = (i / 2 & 1) == 0 ? c.xy : c.zw;
        float n = float(i), va = (n + 0.5) / 16.0;
        vec2 h = azar2(vec2(n, 4.0)) - 0.5;
        o += h * (0.030 + 0.050 * va) + 0.006 * vec2(sin(reloj * 3.1 + n), cos(reloj * 2.6 + n * 2.0));
        float r = (0.0026 + 0.0062 * azar(vec2(n, 9.0))) * (0.55 + 0.9 * va), l = length(p - o) / r;
        if (l > 1.25 || o.x < -0.05) continue;
        float vive = smoothstep(1.0, 0.7, va) * smoothstep(0.0, 0.06, va);
        float aro = smoothstep(1.12, 0.96, l) * smoothstep(0.45, 0.98, l), chispa = smoothstep(0.42, 0.10, length((p - o) / r + vec2(0.36, 0.42)));
        suma += vec2(0.75 * aro + 1.6 * chispa, 0.30 * smoothstep(1.1, 0.9, l)) * vive;
    }
    return suma;
}

void main() {
    float forma = lienzo.x / lienzo.y;
    vec2 p = qt_TexCoord0 * vec2(forma, 1.0), baja;
    vec3 curva;
    agua(p, baja, curva);
    vec2 q = p - MIRA * baja, uv = q / vec2(forma, 1.0);

    // El mosaico es de 16:10; cubre la pantalla entera.
    float a = forma / 1.6;
    vec2 m = 0.5 + (uv - 0.5) * vec2(min(1.0, a), min(1.0, 1.0 / a)) * 0.92;
    vec3 c = deTinta(texture(mosaico, m).rgb);

    // La luz del sol se abre apenas en colores al entrar.
    vec2 abre = SOL * 0.0030 / vec2(forma, 1.0);
    vec3 sol = vec3(texture(fondo, uv - abre).r, texture(fondo, uv).g, texture(fondo, uv + abre).b);
    vec3 junta = textureLod(fondo, uv, 3.0).rgb;
    float tapa = 0.0;
    if (nada.w > 0.0) tapa = 0.80 * sudo(q - SOL * 0.075, 3.2).a;
    c *= vec3(0.30, 0.38, 0.45) + (sol * 0.54 + junta * 0.06) * vec3(1.04, 0.98, 0.84) * (1.0 - tapa);
    c *= (1.0 - 0.30 * tapa) * vec3(0.80, 0.97, 1.0);                          // lo que se come el agua

    if (nada.w > 0.0) {
        vec4 el = sudo(p - 0.5 * MIRA * baja, 0.0);
        if (el.a > 0.003) {
            vec3 luz = estirada(el.rgb / el.a) * (1.05 + 0.26 * sol) * vec3(0.84, 0.97, 1.0);
            c = mix(c, mix(luz, c, 0.10), el.a);
        }
        vec2 b = burbujas(p - 0.25 * MIRA * baja);
        c = c * (1.0 + b.y) + vec3(0.80, 0.95, 1.0) * b.x;
    }

    // La superficie: el cielo que se refleja en las pendientes.
    float cielo = dot(baja, normalize(vec2(-0.55, -0.83)));
    c += vec3(0.62, 0.84, 1.0) * (0.012 + 0.050 * smoothstep(0.002, 0.050, cielo));
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
