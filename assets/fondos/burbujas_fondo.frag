#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    Lo que hay detrás de las burbujas: el invernadero, fuera de foco (invernadero.py). La luz del sol se mece
    con las hojas.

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
    vec2 lienzo;
    vec2 puntero;
};
layout(binding = 1) uniform sampler2D lejos;

void main() {
    float a = lienzo.x / lienzo.y / 1.6;
    vec2 f = 0.5 + (qt_TexCoord0 - 0.5) * vec2(min(1.0, a), min(1.0, 1.0 / a)) * 0.95 + puntero * vec2(0.010, 0.008);
    f += 0.0035 * vec2(sin(reloj * 0.31 + f.y * 9.0), sin(reloj * 0.23 + f.x * 7.0));
    vec3 c = estirada(texture(lejos, f).rgb);
    c *= 0.93 + 0.14 * nube(f * vec2(3.0, 2.0) + vec2(reloj * 0.05, -reloj * 0.03));
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
