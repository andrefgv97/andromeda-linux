#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    La columna del planetario con su Sol: el recorte de la misma foto, para taparle a los brazos de atrás.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "planetario.glsl"
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(binding = 1) uniform sampler2D mesa;
layout(binding = 2) uniform sampler2D rayo;
layout(binding = 3) uniform sampler2D columna;

vec3 estirada(vec3 c) { vec3 x = pow(c, vec3(2.2)); return x / max(vec3(1.0) - x, 0.012); }

void main() {
    vec2 f = cubre(qt_TexCoord0);
    float a = abs(f.x - 0.5) < 0.08 ? texture(columna, f).r : 0.0;
    if (a <= 0.0) discard;
    fragColor = vec4(estirada(textureLod(mesa, f, 0.0).rgb) + estirada(textureLod(rayo, f, 0.0).rgb), 1.0) * a * qt_Opacity;
}
