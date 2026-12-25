#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    El papel del cielo. De noche se le prende una luz por detrás, y las estrellas son agujeritos.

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
    float estrellas;     // 0 de día, 1 de noche
    float proporcion;
    vec2 astro;          // dónde está el Sol o la Luna, de 0 a 1
    vec4 arriba;
    vec4 abajo;
    vec4 halo;           // el resplandor que lo rodea, y qué tanto
};
layout(binding = 1) uniform sampler2D papel;
layout(binding = 2) uniform sampler2D puntitos;

void main() {
    vec2 q = qt_TexCoord0 * vec2(proporcion, 1.0);
    vec2 f = vec2(q.x / 1.7 + 0.5 - proporcion / 3.4, q.y * 0.94 + 0.01);
    float grano = texture(papel, f).r;
    float y = pow(smoothstep(0.0, 0.80, qt_TexCoord0.y), 1.25);
    vec3 c = mix(arriba.rgb, abajo.rgb, y);
    float l = distance(q, astro * vec2(proporcion, 1.0));
    c += halo.rgb * halo.a * (0.55 * exp(-l * 3.2) + 0.35 * exp(-l * 9.0));
    c *= 0.84 + 0.32 * grano;                                           // el grano del papel
    float cual = azar(floor(f * vec2(46.0, 29.0)));                     // cada estrella parpadea a su paso
    float parpadea = (0.70 + 0.30 * sin(reloj * (0.5 + 1.7 * cual) + cual * 91.0)) * estrellas;
    vec3 e = mix(vec3(1.0, 0.86, 0.60), vec3(0.86, 0.93, 1.0), step(0.5, fract(cual * 7.0)));
    float punto = texture(puntitos, f).r;
    c = mix(c, e, clamp(punto * 1.7, 0.0, 1.0) * parpadea);
    c += e * 0.42 * textureLod(puntitos, f, 3.0).r * parpadea;          // y alumbra tantito el papel de alrededor
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
