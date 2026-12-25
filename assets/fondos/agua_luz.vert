#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    La luz del sol en el fondo del agua: una malla que cubre la superficie; cada punto se va a donde el agua
    manda su rayo. Donde se amontonan, brilla (agua_luz.frag).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "agua.glsl"
layout(location = 0) in vec4 qt_Vertex;
layout(location = 1) in vec2 qt_MultiTexCoord0;
layout(location = 0) out vec2 sale;

void main() {
    float forma = lienzo.x / lienzo.y;
    vec2 uv = qt_MultiTexCoord0 * 1.16 - 0.08;
    sale = uv * vec2(forma, 1.0);
    vec2 baja;
    vec3 curva;
    agua(sale, baja, curva);
    vec2 llega = (sale - HONDO * baja) / vec2(forma, 1.0);
    gl_Position = qt_Matrix * vec4(llega * lienzo, 0.0, 1.0);
}
