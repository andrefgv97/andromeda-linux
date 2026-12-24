#version 440
/*
    Una esquina de moldura, como las muestras que cuelgan en la pared de una marquetería: dos tramos a inglete, con
    la misma luz que el Cubo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 medida;         // en pixeles
    float moldura;       // cuál, de 0 a 8
    float ancho;         // de la moldura, en pixeles
    float orilla;        // lo que queda libre alrededor
    vec4 luz;            // la de la cara; al final, qué tan escogida está
    float encima;
};
layout(binding = 1) uniform sampler2D marcos;
layout(binding = 2) uniform sampler2D relieve;

float caja(vec2 p, vec2 m, float r)
{
    vec2 q = abs(p) - m + r;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}
vec3 pelicula(vec3 c) { return pow(clamp(c * (2.51 * c + 0.03) / (c * (2.43 * c + 0.59) + 0.14), 0.0, 1.0), vec3(1.0 / 2.2)); }

vec3 estudio(vec3 d, float rug)
{
    vec3 c = mix(vec3(0.022, 0.016, 0.052), vec3(0.085, 0.070, 0.170), 0.5 + 0.5 * d.y);
    float q = length(d - normalize(vec3(-0.50, 0.66, 0.56))), b = 0.015 + rug * 0.85;
    c += vec3(1.00, 0.94, 0.85) * 5.2 * smoothstep(0.44 + b, 0.44 - b * 0.7, q) / (1.0 + rug * rug * 9.0);
    c += vec3(0.52, 0.86, 1.00) * 2.6 * smoothstep(0.14 + b, 0.14 - b, abs(d.x - 0.84)) / (1.0 + rug * rug * 10.0);
    return c;
}

// La escuadra: qué tan lejos queda su orilla. El rincón va arriba a la izquierda.
float escuadra(vec2 p, vec2 m) { return max(caja(p - m * 0.5, m * 0.5, 2.0), -caja(p - ancho - m, m, 0.5)); }

void main()
{
    vec2 p = qt_TexCoord0 * medida - orilla, m = medida - 2.0 * orilla;
    float sube = 2.0 * max(encima * 0.6, luz.a);
    p.y += sube;
    float d = escuadra(p, m), cubre = smoothstep(0.6, -0.6, d);
    bool arriba = p.x > p.y;
    float r = 1.0 - (arriba ? p.y : p.x) / ancho, largo = arriba ? p.x : p.y, nivel = clamp(log2(128.0 / ancho), 0.0, 3.0);
    vec2 q = vec2(fract((largo / ancho * 128.0 + (arriba ? 90.0 : 530.0)) / 1024.0), (moldura * 144.0 + 8.0 + clamp(r, 0.0, 1.0) * 128.0) / 1296.0);
    vec3 T = arriba ? vec3(1.0, 0.0, 0.0) : vec3(0.0, -1.0, 0.0), B = arriba ? vec3(0.0, 1.0, 0.0) : vec3(-1.0, 0.0, 0.0);
    vec3 g = textureLod(relieve, q, nivel).rgb, base = pow(textureLod(marcos, q, nivel).rgb, vec3(2.2));
    vec2 k = g.rg * 2.0 - 1.0;
    vec3 n = normalize(T * k.x + B * k.y + vec3(0.0, 0.0, sqrt(max(1.0 - dot(k, k), 0.05))));
    float metal = smoothstep(0.49, 0.51, g.b), rug = g.b > 0.5 ? (g.b - 0.52) / 0.48 : g.b / 0.48;
    float laca = moldura < 3.5 ? 0.9 : moldura < 4.5 ? 0.15 : moldura < 6.5 ? 0.0 : 0.9;
    vec3 L = normalize(vec3(-0.50, 0.66, 0.56)), rebota = reflect(vec3(0.0, 0.0, -1.0), n);
    float borde = pow(1.0 - max(n.z, 0.0), 5.0), ao = 1.0 - 0.6 * smoothstep(1.6, 0.2, abs(p.x - p.y) * 0.7071);
    vec3 c = base * (1.0 - metal) * (vec3(1.00, 0.93, 0.83) * 1.9 * max(dot(n, L), 0.0) + vec3(0.13, 0.11, 0.22)) * ao;
    c += estudio(rebota, rug) * mix(vec3(0.045 + 0.7 * borde), base, metal) * ao;
    c += estudio(normalize(mix(rebota, vec3(0.0, 0.0, 1.0), 0.35)), 0.05) * (0.04 + 0.6 * borde) * laca;
    if (moldura < 0.5) c += base * 1.3;
    c *= 1.0 - 0.45 * smoothstep(2.4, 0.0, -d);
    // Su sombra sobre el paño, y la luz de la cara si es la que está puesta.
    float sombra = 0.62 * smoothstep(orilla * 0.9, -3.0, escuadra(p - vec2(2.0, 5.0 + sube * 2.0), m)) * (1.0 - cubre);
    vec3 halo = luz.rgb * luz.a * (0.85 * smoothstep(3.0, 1.4, abs(d - 3.2)) + 0.40 * exp(-max(d, 0.0) / 5.0)) * (1.0 - cubre) * smoothstep(orilla, orilla * 0.4, d);
    float a = max(cubre, max(sombra, max(halo.r, max(halo.g, halo.b))));
    fragColor = vec4(pelicula(c) * cubre * mix(0.86, 1.0, max(encima, luz.a)) + halo, a) * qt_Opacity;
}
