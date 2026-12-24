#version 440
/*
    Una tecla de vidrio pulido en su bisel de acero, alumbrada por el mismo estudio que el Cubo. El vidrio se
    enciende por abajo, como las piedras cuando las atraviesa la luz.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 medida;         // en pixeles, con su orilla para la sombra
    float radio;
    float orilla;        // lo que queda libre alrededor
    vec4 color;          // el del vidrio, sin la curva de la pantalla; al final, qué tan encendido está
    float baja;          // 0, suelta; 1, apretada
    float encima;        // el puntero está encima
    float bisel;         // de qué ancho
};

float caja(vec2 p, vec2 m, float r)
{
    vec2 q = abs(p) - m + r;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}
float azar(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
vec3 pelicula(vec3 c) { return pow(clamp(c * (2.51 * c + 0.03) / (c * (2.43 * c + 0.59) + 0.14), 0.0, 1.0), vec3(1.0 / 2.2)); }

vec3 estudio(vec3 d)
{
    vec3 c = mix(vec3(0.020, 0.014, 0.050), vec3(0.090, 0.075, 0.190), 0.5 + 0.5 * d.y);
    float q = length(d - normalize(vec3(-0.42, 0.72, 0.56)));
    c += vec3(1.00, 0.94, 0.86) * 4.2 * smoothstep(0.46, 0.34, q);
    c += vec3(0.52, 0.86, 1.00) * 1.6 * smoothstep(0.30, 0.16, abs(d.x - 0.88)) * smoothstep(-0.5, 0.3, d.y);
    c += vec3(0.50, 0.26, 1.00) * 0.9 * smoothstep(0.35, 0.05, abs(d.y + 0.86));
    return c;
}

void main()
{
    vec2 p = (qt_TexCoord0 - 0.5) * medida, m = medida * 0.5 - orilla;
    p.y = -p.y;
    float d = caja(p, m, radio);
    // Hacia dónde mira la orilla: para eso basta medir dos veces más.
    vec2 g = vec2(caja(p + vec2(0.7, 0.0), m, radio) - d, caja(p + vec2(0.0, 0.7), m, radio) - d) / 0.7;
    float hondo = max(-d - bisel, 0.0), grueso = min(m.y - bisel, 26.0), k = clamp(1.0 - hondo / grueso, 0.0, 1.0);

    // El bisel: un cordón de acero.
    float a = clamp((-d) / bisel, 0.0, 1.0) * 2.0 - 1.0;
    vec3 nb = normalize(vec3(g * -a * -1.0, sqrt(max(1.0 - a * a * 0.92, 0.05))));
    vec3 acero = estudio(reflect(vec3(0.0, 0.0, -1.0), nb)) * vec3(0.80, 0.83, 0.92) + 0.018;

    // El vidrio: abombado en la orilla y casi plano en medio; apretado se hunde y se enciende.
    float cae = k * k * (3.0 - 2.0 * k) * mix(0.92, 0.70, baja);
    vec3 n = normalize(vec3(g * cae * 1.5 + vec2(0.0, 0.10 * p.y / m.y), 1.0));
    float arriba = p.y / m.y * 0.5 + 0.5, claro = dot(color.rgb, vec3(0.30, 0.59, 0.11));
    vec3 dentro = color.rgb * (0.40 + 0.95 * pow(1.0 - arriba, 1.6) + 0.30 * pow(k, 2.0)) * (0.62 + 0.55 * color.a + 0.30 * encima + 0.35 * baja);
    dentro += color.rgb * 0.55 * exp(-pow((p.y + m.y * 0.62) / (m.y * 0.30), 2.0)) * (1.0 - 0.6 * k);
    vec3 r = reflect(vec3(0.0, 0.0, -1.0), n);
    vec3 vidrio = dentro + estudio(r) * (0.045 + 0.50 * pow(1.0 - n.z, 1.4));
    // La ventana larga de luz de arriba, con su orilla suave: es lo que hace que se vea vidrio.
    float larga = caja(p - vec2(0.0, m.y * 0.44), vec2(m.x - radio * 0.62, m.y * 0.24), m.y * 0.24);
    vidrio += vec3(1.0, 0.97, 0.93) * (0.055 + 0.085 * (0.5 + 0.5 * p.y / m.y)) * smoothstep(1.6, -2.2, larga) * (1.0 - 0.5 * baja) * (1.0 + 1.2 * claro);
    vidrio *= 1.0 - 0.55 * smoothstep(3.0, 0.0, hondo);

    float esVidrio = smoothstep(0.6, -0.6, d + bisel), cubre = smoothstep(0.6, -0.6, d);
    vec3 c = pelicula(mix(acero, vidrio, esVidrio)) + (azar(p) - 0.5) / 160.0;
    // Su sombra, y la luz de color que deja caer alrededor.
    float ds = caja(p + vec2(0.0, mix(5.0, 2.0, baja)), m, radio);
    float sombra = 0.55 * smoothstep(orilla * 0.72, -4.0, ds) * (1.0 - cubre);
    vec3 halo = pow(color.rgb, vec3(1.0 / 2.2)) * exp(-max(d, 0.0) / (orilla * 0.24)) * smoothstep(orilla * 0.95, orilla * 0.3, d) * (0.16 + 0.26 * encima) * color.a * (1.0 - cubre);
    fragColor = vec4(c * cubre + halo, cubre + sombra * (1.0 - cubre)) * qt_Opacity;
}
