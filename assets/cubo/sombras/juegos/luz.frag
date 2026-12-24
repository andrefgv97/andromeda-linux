#version 440
/*
    La luz que una tele echa sobre la pared.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 color;
    float fuerza;
};

void main()
{
    vec2 c = qt_TexCoord0 * 2.0 - 1.0;
    float lejos = clamp(1.0 - length(c), 0.0, 1.0);
    // Un poco de grano, para que el degradado no se vea en escalones.
    float grano = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5;
    float a = clamp(pow(lejos, 1.9) * fuerza + grano / 255.0, 0.0, 1.0);
    fragColor = vec4(color.rgb * a, a * 0.35) * qt_Opacity;
}
