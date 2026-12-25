#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    La mesa del planetario: la foto de lo que no se mueve, más el rayo de la ventana con la sombra viva de los
    planetas y de sus brazos.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "planetario.glsl"
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(binding = 1) uniform sampler2D mesa;
layout(binding = 2) uniform sampler2D rayo;

vec3 estirada(vec3 c) { vec3 x = pow(c, vec3(2.2)); return x / max(vec3(1.0) - x, 0.012); }
vec4 bola(int i) { return i < 4 ? bolas[i] : grandes[i - 4]; }

// Qué tan lejos pasa el rayo (de p hacia l) de un palo que va de a a b.
float palo(vec3 p, vec3 l, vec3 a, vec3 b) {
    // Todo visto a lo largo de la luz: ahí el palo es una raya y p es un punto.
    vec3 u = normalize(cross(l, vec3(0.0, 1.0, 0.0))), v = cross(l, u);
    vec2 q = vec2(dot(p, u), dot(p, v)), c = vec2(dot(a, u), dot(a, v)), d = vec2(dot(b, u), dot(b, v)) - c;
    float t = clamp(dot(q - c, d) / dot(d, d), 0.0, 1.0);
    return length(q - c - d * t);
}

void main() {
    vec2 f = cubre(qt_TexCoord0);
    vec3 c = estirada(texture(mesa, f).rgb), b = estirada(texture(rayo, f).rgb);
    vec3 r = rayoDe(f);
    if (r.z < -0.01) {
        vec3 p = OJO + r * (-OJO.z / r.z);
        float sombra = 1.0, junto = 1.0, ancho = 0.0045;
        for (int i = 0; i < 7; i++) {
            vec4 s = bola(i);
            vec3 d = s.xyz - p;
            float t = dot(d, RAYO), falta = length(d - RAYO * t);
            sombra = min(sombra, smoothstep(s.w - ancho, s.w + ancho, falta));
            // Y la sombra suave de la luz del cuarto.
            float k = s.w / max(s.z, 0.01), l2 = dot(d.xy, d.xy) / (s.z * s.z);
            junto *= 1.0 - min(0.9, 1.6 * k * k) / ((1.0 + l2) * (1.0 + l2));
            if (i != 3) {
                vec3 abajo = vec3(s.xy, i == 0 ? 0.212 : i == 1 ? 0.196 : i == 2 ? 0.180 : i == 4 ? 0.164 : i == 5 ? 0.148 : 0.132);
                float g = min(palo(p, RAYO, vec3(0.0, 0.0, abajo.z), abajo) - 0.0032, palo(p, RAYO, abajo, s.xyz) - 0.0026);
                sombra = min(sombra, smoothstep(-0.0022, 0.0026, g));
            }
        }
        // La laca es un espejo: los que pasan por encima tapan ahí lo que se refleja del cuarto.
        vec3 e = normalize(vec3(r.xy, -r.z));
        float tapado = 0.0;
        for (int i = 0; i < 7; i++) {
            vec4 s = bola(i);
            vec3 d = s.xyz - p;
            float t = dot(d, e), falta = length(d - e * t), suave = 0.004 + t * 0.012;
            tapado = max(tapado, smoothstep(s.w + suave, s.w - suave, falta));
            if (i != 3) {
                vec3 abajo = vec3(s.xy, i == 0 ? 0.212 : i == 1 ? 0.196 : i == 2 ? 0.180 : i == 4 ? 0.164 : i == 5 ? 0.148 : 0.132);
                float g = min(palo(p, e, vec3(0.0, 0.0, abajo.z), abajo), palo(p, e, abajo, s.xyz));
                tapado = max(tapado, 0.75 * smoothstep(0.0065, 0.0015, g));
            }
        }
        c *= junto * (1.0 - mix(0.58, 0.30, dia) * tapado);
        b *= sombra;
    }
    fragColor = vec4(c + b, 1.0) * qt_Opacity;
}
