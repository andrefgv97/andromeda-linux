#version 440
/*
    Una pieza del tablero de la torre: su color y su relieve, alumbrados con la luz que hay en el cuarto a esa
    hora. Se estira por la mitad sin tocar sus orillas (como un marco de nueve partes) y deja su sombra.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float margen;       // lo que se agrega alrededor para que quepa la sombra
    vec2 donde;         // su esquina, en el cuarto
    vec2 medida;
    vec2 fuente;        // cuánto mide su imagen
    vec4 corte;         // lo que no se estira: izquierda, arriba, derecha y abajo
    vec4 tinte;         // el color de los plásticos que se pintan, y cuánto
    vec4 prende;        // lo que da luz propia: color y fuerza
    float sombra;       // qué tan fuerte es
    float despega;      // qué tan levantada está: su sombra se aleja y se ablanda
    float repisa;       // dónde acaba el ventanal y empieza el tablero
    float inclina;      // el sol, hacia un lado u otro
    vec4 ventana;       // la luz que entra: color y fuerza
    vec4 foco1;         // los focos del techo: x, y, z y fuerza
    vec4 foco2;
    vec4 pantalla;      // la grande: su centro y sus medios lados
    vec4 resplandor;    // su color y su fuerza
};
layout(binding = 1) uniform sampler2D color;
layout(binding = 2) uniform sampler2D relieve;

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

// Dónde cae en la imagen algo que va a «x» de «largo», si las orillas «a» y «b» no se estiran.
float estira(float x, float largo, float suyo, float a, float b)
{
    if (a + b <= 0.0) return x / largo * suyo;
    if (x < a) return x;
    if (x > largo - b) return suyo - (largo - x);
    return a + (x - a) / max(largo - a - b, 0.001) * (suyo - a - b);
}

float redonda(vec2 p, vec2 m, float r) { vec2 q = abs(p) - m + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }

void main()
{
    vec2 p = qt_TexCoord0 * (medida + 2.0 * margen) - margen;
    float al = 0.0;
    vec3 c = vec3(0);
    // Las imágenes se leen también donde no hay pieza: adentro de la condición, la tarjeta no sabe qué tan chicas se ven
    // en la orilla, toma la versión más borrosa y pinta una raya.
    vec2 e = clamp(p, vec2(0), medida);
    vec2 uv = vec2(estira(e.x, medida.x, fuente.x, corte.x, corte.z), estira(e.y, medida.y, fuente.y, corte.y, corte.w)) / fuente;
    vec4 t = texture(color, uv), r = texture(relieve, uv);
    if (all(greaterThanEqual(p, vec2(0))) && all(lessThanEqual(p, medida))) {
        al = t.a;
        if (al > 0.004) {
            vec3 pinta = pow(t.rgb / al, vec3(2.2));
            pinta = mix(pinta, pinta * tinte.rgb, tinte.a);
            r /= max(r.a, 0.004);
            vec2 m = (r.xy - 128.0 / 255.0) * 2.0;
            vec3 n = normalize(vec3(m, sqrt(max(1.0 - dot(m, m), 0.02))));
            c = a_pantalla(alumbra(vec3(donde + p, 20.0), n, pinta, r.b, 1.0) + prende.rgb * prende.a * (0.35 + 0.65 * n.z) * pinta);
        }
    }
    vec2 s = p - medida * 0.5 - vec2(-inclina * 6.0, 7.0) * (1.0 + 2.6 * despega);
    float blando = 15.0 * (1.0 + 1.5 * despega);
    float cae = sombra * (1.0 - smoothstep(-blando, blando, redonda(s, medida * 0.5 - 1.0, 9.0))) * (1.0 - al);
    fragColor = vec4(c * al, al + cae) * qt_Opacity;
}
