#version 440
/*
    Letras y dibujos bordados con hilo: lo que llega de un solo color sale con sus puntadas, y con
    «relieve» en 1, hacia dónde mira cada hilo (ver noche.frag).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float relieve;
    float bulto;        // 0: sin volumen, para cuando se dibuja con menos pixeles
    vec2 medida;
};
layout(binding = 1) uniform sampler2D hilos;

float al_azar(float p) { return fract(sin(p * 12.9898) * 43758.5453); }

void main()
{
    vec2 p = qt_TexCoord0 * medida, inclina = vec2(0.42, 0.9075);
    float s = dot(p, inclina) / 2.7 + 0.35 * sin(dot(p, vec2(0.9075, -0.42)) * 0.05), fr = fract(s) - 0.5;
    float fino = smoothstep(0.75, 0.30, fwidth(s)), hebra = mix(0.62, 1.0 - 3.2 * fr * fr, fino);
    vec4 c = texture(hilos, qt_TexCoord0);
    if (relieve < 0.5) {
        fragColor = vec4(c.rgb * (0.60 + 0.48 * hebra) * (0.90 + 0.18 * al_azar(floor(s))), c.a) * qt_Opacity;
        return;
    }
    vec2 e = vec2(1.7) / medida;
    vec2 baja = vec2(texture(hilos, qt_TexCoord0 + vec2(e.x, 0.0)).a - texture(hilos, qt_TexCoord0 - vec2(e.x, 0.0)).a,
                     texture(hilos, qt_TexCoord0 + vec2(0.0, e.y)).a - texture(hilos, qt_TexCoord0 - vec2(0.0, e.y)).a);
    vec2 mira = clamp(-baja * 0.46 + inclina * fr * 0.80 * fino, -0.8, 0.8) * bulto;
    fragColor = vec4(mira.x * 0.5 + 0.5, 0.5 - mira.y * 0.5, 0.40, 1.0) * c.a * qt_Opacity;
}
