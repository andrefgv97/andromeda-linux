#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    Las piezas del planetario que se mueven, puestas en su lugar de la foto: las bolas y las varas son cuadros
    que miran al ojo (el volumen lo hace el .frag); el anillo de Saturno, media rueda de verdad.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "planetario.glsl"
layout(location = 0) in vec4 qt_Vertex;
layout(location = 1) in vec2 qt_MultiTexCoord0;
layout(location = 0) out vec2 uv;
layout(location = 1) out vec3 lugar;

out gl_PerVertex { vec4 gl_Position; };

void main() {
    vec2 q = qt_MultiTexCoord0;
    vec3 p;
    uv = q * 2.0 - 1.0;
    float punto = 2.0 * ABRE / (descubre(vec2(1.0, 0.5)).x - descubre(vec2(0.0, 0.5)).x) / lienzo.x;    // un punto de la pantalla, a un metro
    if (pieza < 0.5) {
        vec3 d = aqui.xyz - OJO;
        float l = length(d), r = aqui.w / sqrt(max(1.0 - aqui.w * aqui.w / (l * l), 0.1)) + 1.5 * punto * l;
        vec3 z = d / l, x = normalize(cross(z, vec3(0.0, 0.0, 1.0))), y = cross(x, z);
        p = aqui.xyz + (x * uv.x - y * uv.y) * r;
    } else if (pieza < 1.5) {
        vec3 eje = alla.xyz - aqui.xyz, c = mix(aqui.xyz, alla.xyz, q.x);
        float l = length(c - OJO), r = aqui.w + 1.2 * punto * l;
        vec3 lado = normalize(cross(eje, c - OJO));
        p = c + lado * uv.y * r;
        uv.y *= r / aqui.w;
    } else {
        // alla: el eje del anillo y su radio de afuera; aqui.w: qué mitad (1, la que da al ojo).
        vec3 n = normalize(alla.xyz), h = normalize(OJO - aqui.xyz);
        vec3 x = normalize(h - n * dot(h, n)), y = cross(n, x);
        float a = (q.x - 0.5) * PI + (aqui.w > 0.0 ? 0.0 : PI), r = alla.w * mix(0.60, 1.02, q.y);
        p = aqui.xyz + (x * cos(a) + y * sin(a)) * r;
        uv = vec2(a, r / alla.w);
    }
    lugar = p;
    vec3 f = enFoto(p);
    gl_Position = qt_Matrix * vec4(descubre(f.xy) * lienzo, 0.0, 1.0);
}
