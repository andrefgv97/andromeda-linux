#version 440
/*
    Suaviza los filos del Cubo ya dibujado: donde cambia de golpe, promedia a lo largo del filo. Lo que va dentro
    de las pantallas (alfa) se queda como está.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 pixel;          // el tamaño de un pixel de la fuente, de 0 a 1
};
layout(binding = 1) uniform sampler2D fuente;

float claro(vec3 c) { return dot(c, vec3(0.299, 0.587, 0.114)); }

void main()
{
    vec2 u = qt_TexCoord0;
    vec4 m = textureLod(fuente, u, 0.0);
    vec4 no = textureLod(fuente, u + vec2(-1.0, -1.0) * pixel, 0.0), ne = textureLod(fuente, u + vec2(1.0, -1.0) * pixel, 0.0);
    vec4 so = textureLod(fuente, u + vec2(-1.0, 1.0) * pixel, 0.0), se = textureLod(fuente, u + vec2(1.0, 1.0) * pixel, 0.0);
    vec3 c = m.rgb;
    // Adentro de una pantalla y entre las estrellas no se toca nada; en las orillas del Cubo, sí.
    if (min(m.a, min(min(no.a, ne.a), min(so.a, se.a))) < 0.99) {
        float lm = claro(m.rgb), a = claro(no.rgb), b = claro(ne.rgb), e = claro(so.rgb), f = claro(se.rgb);
        float bajo = min(lm, min(min(a, b), min(e, f))), alto = max(lm, max(max(a, b), max(e, f)));
        if (alto - bajo > max(0.022, alto * 0.09)) {
            vec2 d = vec2(-((a + b) - (e + f)), (a + e) - (b + f));
            float corto = max((a + b + e + f) * 0.03, 0.008);
            d = clamp(d / (min(abs(d.x), abs(d.y)) + corto), vec2(-8.0), vec2(8.0)) * pixel;
            vec3 A = 0.5 * (textureLod(fuente, u - d / 6.0, 0.0).rgb + textureLod(fuente, u + d / 6.0, 0.0).rgb);
            vec3 B = A * 0.5 + 0.25 * (textureLod(fuente, u - d * 0.5, 0.0).rgb + textureLod(fuente, u + d * 0.5, 0.0).rgb);
            float lb = claro(B);
            c = lb < bajo || lb > alto ? A : B;
        }
    }
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
