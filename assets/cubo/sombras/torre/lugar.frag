#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    El lugar de una cabina en el muelle, encima de orbita.frag y con el fondo transparente: su aro de luz, la sombra
    de su nave y lo que alumbran sus motores. La nave llega como en nave.frag. Cómo se dibuja: oficio.glsl.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float lejos;
    vec2 medida;
    float horizonte;
    float torre;
    float sol;
    float rumbo;
    float grano;
    vec4 donde;         // el pedacito del ventanal que ocupa: x, y, ancho y alto
    vec4 lugar;         // su centro (x, z) y dónde acaba el piso
    mat4 a;
};
#include "oficio.glsl"

void main()
{
    vec3 d = haciaDonde(donde.xy + qt_TexCoord0 * donde.zw), centro = a[0].xyz, tono = a[2].rgb;
    vec2 p = d.xz * (torre / max(-d.y, 1e-4));
    vec4 c = vec4(0);
    if (d.y < 0.0 && p.y < lugar.z && p.x > IZQUIERDA) {
        float hondo = p.y * p.y / (lejos * torre) * grano;                  // cuánto piso cabe en un pixel, hacia el fondo
        vec2 g = p - lugar.xy;
        float rg = length(g), pg = mix(p.y / lejos * grano, hondo, abs(g.y) / max(rg, 0.1)), e = abs(rg - 13.4);
        c = mix(c, vec4(tono, 1.0), 0.26 * clamp((2.6 - e) / pg + 0.5, 0.0, 1.0));
        c = mix(c, vec4(tono, 1.0), clamp((1.05 - e) / pg + 0.5, 0.0, 1.0));
        c = mix(c, vec4(mix(tono, vec3(1.0), 0.72), 1.0), clamp((0.42 - e) / pg + 0.5, 0.0, 1.0));
        if (centro.z < 420.0) {
            // La sombra: su silueta, más de arriba que de lado.
            vec3 n = alPlaneta(), luz = normalize(mix(luces(alSol(n), n).clave, vec3(0.0, 1.0, 0.0), 0.6));
            vec2 s = p - (centro - luz * (centro.y / luz.y)).xz, eje = vec2(sin(a[0].w), cos(a[0].w)), q = vec2(s.x * eje.y - s.y * eje.x, dot(s, eje));
            float ax = clamp((abs(q.x) - 2.6) / 9.2, 0.0, 1.0), cuerpo = max(abs(q.x) - 3.8, abs(q.y - 0.8) - 12.0), ala = max(max(q.y - (4.2 - 8.6 * ax), (-9.4 - 0.8 * ax) - q.y), abs(q.x) - 12.0);
            c = mix(c, vec4(C(14, 10, 46), 1.0), clamp(-min(cuerpo, ala) / (hondo * 0.6) + 0.5, 0.0, 1.0) * 0.72);
            // Lo que alumbran los motores.
            vec2 v = (p - (centro - vec3(eje.x, 0.0, eje.y) * 19.0).xz) / vec2(1.0, 1.25);
            float f = a[1].z * smoothstep(40.0, 6.0, centro.y);
            c = mix(c, vec4(tono, 1.0), 0.22 * f * clamp((15.0 - length(v)) / hondo + 0.5, 0.0, 1.0));
            c = mix(c, vec4(mix(tono, vec3(1.0), 0.4), 1.0), 0.30 * f * clamp((8.5 - length(v)) / hondo + 0.5, 0.0, 1.0));
        }
    }
    fragColor = c * qt_Opacity;
}
