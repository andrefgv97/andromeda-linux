#version 440
/*
    Lo que se ve por la mirilla del telón: las luces de afuera, borrosas, que se corren cuando te mueves.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float tiempo;
    float abre;         // con el ratón encima se abre más
    vec2 mira;          // hacia dónde te asomas, de -1 a 1
};

float al_azar(float p) { return fract(sin(p * 91.3458) * 47453.5453); }

void main()
{
    vec2 c = qt_TexCoord0 * 2.0 - 1.0;
    float r = length(c), dentro = smoothstep(1.0, 1.0 - 2.5 * fwidth(r), r);
    vec3 sale = mix(vec3(0.115, 0.050, 0.050), vec3(0.030, 0.014, 0.034), r);
    for (int i = 0; i < 11; ++i) {
        float n = float(i), lejos = 0.25 + 0.75 * al_azar(n + 4.0);
        vec2 donde = vec2(al_azar(n) * 2.6 - 1.3, al_azar(n + 20.0) * 1.9 - 0.75) - mira * lejos * 0.55 + 0.035 * vec2(sin(tiempo * 0.4 + n * 2.0), cos(tiempo * 0.3 + n));
        float ancho = mix(0.13, 0.36, lejos), d = length(c - donde), disco = smoothstep(ancho, ancho * 0.84, d) * (0.55 + 0.45 * smoothstep(ancho * 0.45, ancho, d));
        vec3 tono = i % 4 == 0 ? vec3(0.45, 0.72, 1.0) : i % 3 == 0 ? vec3(1.0, 0.42, 0.50) : vec3(1.0, 0.70, 0.34);
        sale += tono * disco * (0.16 + 0.22 * al_azar(n + 9.0)) * (0.8 + 0.2 * sin(tiempo * (0.5 + al_azar(n)) + n * 3.0));
    }
    // La orilla de la tela, por dentro.
    sale *= (1.0 + 0.45 * abre) * (1.0 - 0.72 * smoothstep(0.50, 1.0, r + 0.14 * c.y));
    fragColor = vec4(sale, 1.0) * dentro * qt_Opacity;
}
