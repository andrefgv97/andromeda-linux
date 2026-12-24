#version 440
/*
    Una cara del Cubo desdoblado: su retrato, recortado al cuadro, detrás de un vidrio y con la orilla de su luz.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 medida;         // en pixeles
    float cual;          // de 0 a 5
    float proporcion;    // el ancho entre el alto de cada retrato
    vec4 luz;
    float viva;          // es la que se está mirando
    float encima;
};
layout(binding = 1) uniform sampler2D caras;

float caja(vec2 p, vec2 m, float r)
{
    vec2 q = abs(p) - m + r;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

void main()
{
    vec2 p = (qt_TexCoord0 - 0.5) * medida, m = medida * 0.5 - 7.0;
    float d = caja(p, m, 7.0), marco = 2.6 + 0.8 * viva, dentro = smoothstep(0.6, -0.6, d + marco), cubre = smoothstep(0.6, -0.6, d);
    vec2 q = p / (2.0 * (m - marco));
    q.x /= proporcion;
    vec2 celda = vec2(mod(cual, 3.0), floor(cual / 3.0)), paso = vec2(1.0 / 3.0, 0.5);
    vec3 c = texture(caras, (celda + clamp(q + 0.5, 0.004, 0.996)) * paso).rgb;
    c *= mix(0.66, 1.0, max(viva, encima)) * (1.0 - 0.55 * exp(-max(-d - marco, 0.0) / 3.5) * step(p.y, 0.0) - 0.30 * exp(-max(-d - marco, 0.0) / 2.6));
    c += vec3(0.10) * smoothstep(0.02, -0.02, (p.x + p.y * 0.9) / medida.x + 0.16) * smoothstep(-0.42, -0.10, (p.x + p.y * 0.9) / medida.x) * 0.55;      // un reflejo de lado
    float canto = clamp(-d / marco, 0.0, 1.0);
    vec3 orilla = mix(luz.rgb, vec3(1.0), 0.55 * pow(1.0 - abs(canto * 2.0 - 1.0), 2.0) * (0.35 + 0.65 * viva)) * mix(0.50, 1.0, max(viva, 0.7 * encima));
    float halo = exp(-max(d, 0.0) / 2.6) * (1.0 - cubre) * (0.25 + 0.55 * viva) * smoothstep(7.0, 3.0, d);
    c = mix(orilla, c, dentro);
    fragColor = vec4(c * cubre + luz.rgb * halo, max(cubre, 0.6 * halo)) * qt_Opacity;
}
