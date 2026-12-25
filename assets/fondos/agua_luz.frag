#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    Cuánto se amontona la luz: lo que mide un pedacito de agua entre lo que mide su mancha en el fondo. Donde
    la malla se dobla sobre sí misma, las dos hojas se suman.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "agua.glsl"
layout(location = 0) in vec2 sale;
layout(location = 0) out vec4 fragColor;

void main() {
    vec2 baja;
    vec3 c;
    agua(sale, baja, c);
    float d = (1.0 - HONDO * c.x) * (1.0 - HONDO * c.y) - HONDO * HONDO * c.z * c.z;
    float luz = 1.0 / (abs(d) + 0.075);
    fragColor = vec4(vec3(luz), 0.0) * qt_Opacity;      // sin tapar: se suma a lo que ya haya
}
