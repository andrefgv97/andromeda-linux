#version 440
/*
    La pared de la marquetería: terciopelo oscuro en un bastidor, con una regla de latón en la orilla.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 medida;         // en pixeles
    vec4 luz;            // la de la cara, que apenas pinta el paño
    float regla;         // el ancho de la regla
    float acostada;      // 1: la regla va arriba, no a la izquierda
};

float azar(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float ruido(vec2 p)
{
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(azar(i), azar(i + vec2(1.0, 0.0)), f.x), mix(azar(i + vec2(0.0, 1.0)), azar(i + vec2(1.0, 1.0)), f.x), f.y);
}
vec3 pelicula(vec3 c) { return pow(clamp(c * (2.51 * c + 0.03) / (c * (2.43 * c + 0.59) + 0.14), 0.0, 1.0), vec3(1.0 / 2.2)); }

void main()
{
    vec2 p = qt_TexCoord0 * medida;
    float x = acostada > 0.5 ? p.y : p.x, y = acostada > 0.5 ? p.x : p.y, L = acostada > 0.5 ? medida.x : medida.y;
    // El pelo del terciopelo: peinado a mano, aquí para un lado y allá para el otro.
    float peinado = 0.62 * ruido(p / 210.0) + 0.38 * ruido(p / 64.0 + 7.0), pelo = 0.55 * azar(floor(p)) + 0.45 * ruido(p * vec2(0.9, 0.34));
    float lado = smoothstep(0.22, 0.86, peinado);
    vec3 c = mix(vec3(0.0100, 0.0070, 0.0220), vec3(0.0225, 0.0160, 0.0450), lado) * (0.72 + 0.56 * pelo);
    c += luz.rgb * luz.rgb * 0.010 * (0.4 + lado) + vec3(0.050, 0.042, 0.085) * exp(-length((qt_TexCoord0 - vec2(0.22, 0.06)) * vec2(1.0, 1.7)) * 2.6) * (0.5 + lado) * (0.75 + 0.5 * pelo);
    c *= 1.0 - 0.65 * exp(-max(x - regla, 0.0) / 9.0);                                       // la sombra de la regla
    // La regla: latón cepillado, con sus rayas y sus remaches.
    float en = smoothstep(regla + 0.6, regla - 0.6, x), k = x / regla;
    float cepillo = 0.55 * ruido(vec2(x * 2.6, y * 0.035)) + 0.45 * azar(vec2(floor(x * 1.5), floor(y / 90.0)));
    vec3 laton = vec3(0.62, 0.36, 0.095) * (0.40 + 0.35 * cepillo) + vec3(1.0, 0.82, 0.50) * (0.50 * exp(-pow((k - 0.30) / 0.13, 2.0)) + 0.16 * exp(-pow((k - 0.80) / 0.10, 2.0))) * (0.7 + 0.5 * cepillo) * (0.65 + 0.5 * exp(-pow((y / L - 0.18) / 0.22, 2.0)));
    float marca = mod(y, 12.0), larga = mod(floor(y / 12.0), 5.0) < 0.5 ? 0.62 : 0.34;
    laton *= 1.0 - 0.72 * smoothstep(1.0, 0.3, abs(marca - 6.0)) * step(1.0 - larga, k);
    laton *= 1.0 - 0.7 * smoothstep(1.6, 0.0, x) - 0.6 * smoothstep(1.4, 0.0, regla - x);
    c = mix(c, laton, en);
    float a = 1.0;
    c = pelicula(c) + (azar(p + 3.1) - 0.5) / 200.0;
    fragColor = vec4(c, 1.0) * mix(0.0, 1.0, a) * qt_Opacity;
}
