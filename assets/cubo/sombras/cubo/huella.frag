#version 440
// Donde un cubo pisa la repisa: su sombra, la mancha de luz de sus aristas en el barniz y su reflejo, apenas.
//
// SPDX-FileCopyrightText: 2026 Andromeda Linux
// SPDX-License-Identifier: GPL-2.0-or-later

layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float lado;
    vec2 medida;
    vec2 centro;         // del cubo, en pixeles de este dibujo
    vec4 ab;             // las esquinas de abajo, en orden, desde el centro
    vec4 cd;
    vec4 luzA;           // la de la cara de enfrente
    vec4 luzB;           // y la del costado
};

float tramo(vec2 p, vec2 a, vec2 b)
{
    vec2 v = b - a;
    return length(p - a - v * clamp(dot(p - a, v) / dot(v, v), 0.0, 1.0));
}

// Qué tan adentro queda de las cuatro esquinas: negativo, adentro.
float dentro(vec2 p, vec2 q[4])
{
    float d = 1e6, s = -1.0;
    for (int i = 0; i < 4; ++i) {
        vec2 a = q[i], b = q[(i + 1) % 4], v = b - a;
        d = min(d, tramo(p, a, b));
        if (v.x * (p.y - a.y) - v.y * (p.x - a.x) > 0.0) s = 1.0;
    }
    return d * s;
}

void main()
{
    vec2 p = qt_TexCoord0 * medida - centro, q[4] = vec2[4](ab.xy, ab.zw, cd.xy, cd.zw);
    // La vista es rasante: a lo hondo todo mide la mitad.
    float d = dentro(p - vec2(0.05, 0.02) * lado, q) / lado, toca = dentro(p, q) / lado;
    float sombra = 0.80 * smoothstep(0.20, -0.06, d) + 0.18 * smoothstep(0.55, 0.0, d);
    float a = tramo(p, q[0], q[1]) / lado, b = tramo(p, q[1], q[2]) / lado, afuera = smoothstep(-0.03, 0.02, toca);
    vec3 luz = luzA.rgb * (0.42 * exp(-a * 9.0) + 0.55 * exp(-a * 34.0)) + luzB.rgb * (0.42 * exp(-b * 9.0) + 0.55 * exp(-b * 34.0));
    // El barniz devuelve las aristas de abajo, y la de la esquina, como una raya hacia quien mira.
    float raya = exp(-abs(p.x - q[1].x) / lado * 22.0) * exp(-max(p.y - q[1].y, 0.0) / lado * 7.0) * step(q[1].y - 2.0, p.y);
    luz += (luzA.rgb + luzB.rgb) * 0.30 * raya;
    luz *= afuera * (0.8 + 0.2 * sin(p.y * 0.9));
    float orilla = smoothstep(0.0, 0.10, qt_TexCoord0.x) * smoothstep(1.0, 0.90, qt_TexCoord0.x);
    fragColor = vec4(luz, sombra * mix(1.0, 0.75, afuera)) * orilla * qt_Opacity;
}
