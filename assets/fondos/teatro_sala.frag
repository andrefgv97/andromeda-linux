#version 440
/*
    La penumbra de la sala: las orillas quedan más oscuras que el centro del foro.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float cuanta;
};

void main() {
    vec2 q = (qt_TexCoord0 - vec2(0.5, 0.52)) * vec2(1.0, 0.92);
    float a = smoothstep(0.36, 0.86, length(q)) * cuanta;
    fragColor = vec4(vec3(0.07, 0.03, 0.02) * a, a) * qt_Opacity;
}
