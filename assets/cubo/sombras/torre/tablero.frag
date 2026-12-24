#version 440
/*
    El tablero de la torre: lámina con esmalte martillado, en tres hojas atornilladas. La luz es la misma
    que alumbra a sus piezas (pieza.frag).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 medida;
    vec2 donde;         // su esquina, en el cuarto
    vec4 pintura;       // el color del esmalte
    vec4 juntas;        // dónde se juntan las hojas: dos rayas, a lo ancho
    float repisa;       // dónde acaba el ventanal y empieza el tablero
    float inclina;      // el sol, hacia un lado u otro
    vec4 ventana;       // la luz que entra: color y fuerza
    vec4 foco1;         // los focos del techo: x, y, z y fuerza
    vec4 foco2;
    vec4 pantalla;      // la grande: su centro y sus medios lados
    vec4 resplandor;    // su color y su fuerza
};
layout(binding = 1) uniform sampler2D martillado;      // se repite: hacia dónde mira y qué tan alto

// ── La luz del cuarto: la del ventanal, a la hora que es; dos focos en el techo y el resplandor de la pantalla ──
vec3 una(vec3 n, vec3 difuso, vec3 espejo, float lustre, vec3 l, vec3 luz)
{
    float nl = max(dot(n, l), 0.0), e = exp2(2.0 + 8.0 * lustre);
    float nh = max(dot(n, normalize(l + vec3(0.0, 0.0, 1.0))), 0.0);
    return luz * nl * (difuso + espejo * pow(nh, e) * (e + 8.0) / 26.0);
}

vec3 foco(vec3 p, vec3 n, vec3 difuso, vec3 espejo, float lustre, vec4 cual)
{
    vec3 d = cual.xyz - p;
    float lejos = length(d);
    return una(n, difuso, espejo, lustre, d / lejos, vec3(1.0, 0.80, 0.54) * cual.w * 1.25 / (1.0 + pow(length(d.xy) / 330.0, 2.6)));
}

// «brilla» trae las dos cosas de las piezas: hasta la mitad, qué tanto; de ahí en adelante, los metales.
vec3 alumbra(vec3 p, vec3 n, vec3 color, float brilla, float tapado)
{
    bool metal = brilla > 0.5;
    float lustre = metal ? (brilla - 0.5) * 2.0 : brilla * 2.0;
    vec3 difuso = color * (metal ? 0.22 : 1.0), espejo = metal ? color : vec3(0.045);
    float baja = max(p.y - repisa, 0.0);
    vec3 cielo = ventana.rgb * ventana.a;
    vec3 c = color * (metal ? 0.45 : 1.0) * (cielo * 0.30 + vec3(0.030, 0.029, 0.040)) * tapado * (0.80 + 0.35 * n.y);
    c += una(n, difuso, espejo, lustre, normalize(vec3(inclina, 0.95, 0.62 + baja * 0.0011)), cielo * 1.55 / (1.0 + pow(baja / 560.0, 1.7)));
    c += foco(p, n, difuso, espejo, lustre, foco1) + foco(p, n, difuso, espejo, lustre, foco2);
    // La pantalla grande alumbra lo que la rodea.
    vec2 q = p.xy - pantalla.xy, orilla = clamp(q, -pantalla.zw, pantalla.zw) - q;
    float d = length(orilla);
    c += una(n, difuso, espejo, lustre, normalize(vec3(orilla.x, -orilla.y, 26.0)), resplandor.rgb * resplandor.a * exp(-d / 85.0));
    // Lo que se refleja: arriba el ventanal, abajo el cuarto a oscuras.
    float rozando = pow(1.0 - clamp(n.z, 0.0, 1.0), 3.0);
    vec3 refleja = mix(vec3(0.020, 0.020, 0.028), cielo * 1.10, smoothstep(0.04, 0.62, 2.0 * n.z * n.y)) + vec3(1.0, 0.80, 0.54) * 0.30 * (foco1.w + foco2.w) * smoothstep(0.90, 1.0, n.z);
    c += refleja * (metal ? color * 0.72 : vec3(0.030 + 0.45 * rozando) * lustre) * tapado;
    return c;
}

vec3 a_pantalla(vec3 c) { c = c * (1.0 + 0.10 * c) / (0.92 + 0.40 * c); return pow(max(c, 0.0), vec3(1.0 / 2.0)); }

float azar(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float ruido(vec2 p)
{
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(azar(i), azar(i + vec2(1, 0)), f.x), mix(azar(i + vec2(0, 1)), azar(i + vec2(1, 1)), f.x), f.y);
}
float nube(vec2 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 4; ++i) { s += a * ruido(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; } return s; }

void main()
{
    vec2 q = qt_TexCoord0 * medida, p = donde + q;
    vec3 t = texture(martillado, p / 236.0).rgb;
    vec2 m = (t.xy - 128.0 / 255.0) * 2.0;
    float viejo = nube(p * 0.0062), tapado = 0.62 + 0.38 * smoothstep(0.15, 0.75, t.b);
    vec3 esmalte = pintura.rgb * (0.86 + 0.26 * viejo) * (0.86 + 0.18 * t.b);

    // Donde se juntan dos hojas: un surco, y la pintura gastada en el filo.
    float j = min(abs(p.x - juntas.x), abs(p.x - juntas.y)), lado = abs(p.x - juntas.x) < abs(p.x - juntas.y) ? p.x - juntas.x : p.x - juntas.y;
    float surco = smoothstep(2.6, 0.8, j), filo = smoothstep(6.0, 2.6, j) * (1.0 - surco);
    m = mix(m, vec2(sign(lado) * -0.55, 0.0), filo * 0.8);
    float gastado = filo * smoothstep(0.46, 0.62, nube(p * vec2(0.05, 0.022) + 5.0));
    // Y la mugre que se queda abajo, contra la orilla.
    float mugre = smoothstep(120.0, 0.0, donde.y + medida.y - p.y) * 0.22 * nube(p * 0.02 + 3.0);
    esmalte *= 1.0 - mugre;
    esmalte = mix(esmalte, vec3(0.34, 0.33, 0.31), gastado);
    tapado *= 1.0 - 0.85 * surco;
    // La repisa le hace sombra al empezar.
    tapado *= mix(0.52, 1.0, smoothstep(-6.0, 34.0, p.y - repisa));
    vec3 n = normalize(vec3(m * 0.62, 1.0));
    vec3 c = alumbra(vec3(p, 0.0), n, esmalte * (1.0 - 0.9 * surco), gastado > 0.5 ? 0.72 : 0.31, tapado);
    c *= mix(0.55, 1.0, smoothstep(-4.0, 26.0, p.y - repisa));
    c = a_pantalla(c) + (azar(p + 0.37) - 0.5) / 190.0;
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
