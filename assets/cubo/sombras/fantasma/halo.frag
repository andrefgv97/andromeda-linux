#version 440
/*
    El resplandor de algo que da luz. Se suma a lo que hay detrás, no lo tapa.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float fuerza;
    float centro;       // qué tan grande es lo que brilla parejo, de 0 a 1
    float rayos;        // 1: con un destello de cuatro puntas
    vec4 tono;
};

void main()
{
    vec2 c = qt_TexCoord0 * 2.0 - 1.0;
    float r = length(c), orilla = smoothstep(1.0, 0.55, r);
    float d = max(r - centro, 0.0) / (1.0 - centro), brilla = exp(-d * d * 22.0) + 0.30 * exp(-d * 5.5);
    float cruz = rayos * (exp(-abs(c.x) * 46.0 - abs(c.y) * 5.0) + exp(-abs(c.y) * 46.0 - abs(c.x) * 5.0));
    // Lo que brilla mucho se va al blanco, como en los ojos.
    float f = (brilla + 0.8 * cruz) * orilla * fuerza;
    vec3 sale = tono.rgb * f + vec3(1.0) * max(0.0, f - 0.82) * 1.1;
    fragColor = vec4(min(sale, vec3(1.0)), 0.0) * qt_Opacity;
}
