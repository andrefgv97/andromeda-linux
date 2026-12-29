#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    Lo que se ve por el ventanal de Cabinas y casi no cambia: el planeta a la hora que es, la luna, la galaxia que le
    da nombre a todo esto, las alas solares de la estación y su muelle. Se dibuja una vez y se guarda; la rueda
    (rueda.frag) y las naves (lugar.frag y nave.frag) van encima. Cómo se dibuja: oficio.glsl.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float lejos;        // cuántos pixeles mide un metro a un metro
    vec2 medida;
    float horizonte;    // a cuántos pixeles del borde de arriba queda lo que está a nuestra altura
    float torre;        // qué tan arriba del muelle estamos, en metros
    float sol;          // su altura sobre la orilla del planeta, en grados: negativa, está detrás
    float rumbo;        // hacia dónde está, en radianes desde el frente
    float grano;        // cuánto mide de verdad cada punto que se dibuja: menos detalle, más grande
    float giro;         // cuánto lleva girado el planeta, en radianes
    vec4 muelle;        // su primer lugar, cada cuánto hay otro, a qué distancia están y dónde acaba el piso
};
#include "oficio.glsl"

const mat3 VUELTA = mat3(0.00, 1.60, 1.20, -1.60, 0.72, -0.96, -1.20, -0.96, 1.28);
// Varias capas de ruido, cada una más fina. Lo que ya no cabe en un pixel («px», lo que mide ahí) no se dibuja.
float capas(vec3 p, int cuantas, float px)
{
    float s = 0.0, a = 0.5, f = 1.0;
    for (int i = 0; i < cuantas; ++i) {
        float cabe = 1.0 - smoothstep(0.25, 0.7, f * px);
        s += a * mix(0.5, ruido(p), cabe);
        if (cabe <= 0.0) { s += a * 0.5 * (1.0 - pow(0.5, float(cuantas - 1 - i))); break; }
        p = VUELTA * p + 3.1; a *= 0.5; f *= 2.0;
    }
    return s;
}

// ── El cielo ──
// Un montón de bolas, como las nubes de verano: qué tan adentro se está (z) y hacia dónde mira la superficie (xy).
vec3 bolas(vec2 p, float filo)
{
    vec2 i = floor(p), f = fract(p), v = vec2(0);
    float s = 0.0;
    for (int y = -1; y <= 1; ++y) for (int x = -1; x <= 1; ++x) {
        vec2 g = vec2(x, y), o = f - g - 0.12 - 0.76 * vec2(azar(i + g), azar(i + g + 17.3));
        float d = length(o), w = exp(-filo * d);
        s += w; v += o * w;
    }
    return vec3(v / s, 1.0 + log(s) / filo);
}
vec3 cumulo(vec2 p)
{
    vec3 a = bolas(p, 9.0), b = bolas(p * 2.13 + 5.2, 9.0), c = bolas(p * 4.6 + 1.7, 14.0), d = bolas(p * 9.7 + 8.3, 14.0);
    return a * vec3(1.0, 1.0, 0.56) + b * vec3(0.80, 0.80, 0.27) + c * vec3(0.34, 0.34, 0.13) + d * vec3(0.0, 0.0, 0.05);
}
// Una estrella de cuatro picos.
float destello(vec2 q, float r) { q = abs(q) / r; return corta(1.0, sqrt(q.x) + sqrt(q.y), 1.2 * grano / r * 1.6); }

vec3 estrellas(vec2 px)
{
    vec3 c = vec3(0);
    for (int k = 0; k < 2; ++k) {
        float paso = k == 0 ? 15.0 : 34.0;
        vec2 q = px / paso + float(k) * 31.0, i = floor(q);
        float r = azar(i + 0.5);
        if (r > (k == 0 ? 0.74 : 0.80)) {
            vec2 lugar = vec2(azar(i + 7.1), azar(i + 3.7)) * 0.7 + 0.15, z = (fract(q) - lugar) * paso;
            float b = azar(i + 1.3), radio = k == 0 ? 0.45 + 0.45 * b : 0.9 + 0.7 * b;
            vec3 tono = azar(i + 9.2) < 0.34 ? C(255, 214, 236) : azar(i + 9.2) < 0.62 ? C(176, 226, 255) : azar(i + 9.2) < 0.86 ? C(255, 255, 255) : C(255, 232, 178);
            c = max(c, tono * corta(radio, length(z), grano) * (k == 0 ? 0.45 + 0.4 * b : 0.95));
        }
    }
    return c;
}

vec3 cielo(vec2 px)
{
    vec2 p = px / 100.0;
    vec3 c = C(9, 7, 28);
    // La nebulosa: nubes sobre nubes. La alumbran dos luces, como a las de verano al atardecer: rosa por arriba y
    // cian por abajo.
    vec2 rosa = normalize(vec2(-0.45, -0.89)), cian = normalize(vec2(0.72, 0.69));
    float banda = 1.0 - abs(p.y - 1.30 + 0.060 * (p.x - 9.0) + 0.42 * sin(p.x * 0.8 + 0.6)) / 1.15;
    banda -= 0.62 * (smoothstep(14.6, 16.0, p.x) - smoothstep(18.6, 20.4, p.x));        // detrás de la rueda, más tranquila
    for (int k = 0; k < 3; ++k) {
        float fk = float(k);
        vec2 q = p * (0.72 + 0.30 * fk) * vec2(0.90, 1.20) + fk * 7.7 + 0.16 * vec2(ruido(p * 1.3 + fk), ruido(p * 1.3 + 9.0 + fk));
        vec3 n = cumulo(q);
        float gordo = ruido(vec2(p.x * 0.62 + fk * 3.1, fk * 5.0)), v = n.z * 0.72 + 0.46 * banda + 0.46 * gordo - 0.13 * fk, u = 0.80, px1 = fwidth(v);
        float r = 0.10 * (ruido(q * 11.0) - 0.5), a = dot(n.xy, rosa) + r, b = dot(n.xy, cian) + r, pa = fwidth(a), pb = fwidth(b);
        vec3 color;
        if (k == 0) color = mix(mix(C(20, 13, 58), C(18, 30, 88), corta(b, 0.16, pb)), C(38, 20, 88), corta(a, 0.12, pa));
        else if (k == 1) color = mix(mix(mix(C(36, 18, 84), C(24, 52, 122), corta(b, 0.14, pb)), C(68, 28, 120), corta(a, 0.06, pa)), C(124, 44, 146), corta(a, 0.34, pa));
        else {
            color = mix(mix(C(48, 22, 102), C(30, 76, 152), corta(b, 0.12, pb)), C(58, 146, 196), corta(b, 0.40, pb));
            color = mix(mix(mix(color, C(98, 36, 142), corta(a, 0.04, pa)), C(188, 64, 158), corta(a, 0.30, pa)), C(255, 150, 152), corta(a, 0.50, pa));
        }
        c = mix(c, color, corta(v, u, px1));
        c = mix(c, TINTA, linea(v, u, px1, 1.2) * 0.85);
    }
    return c;
}

// La galaxia de Andrómeda, que le da nombre a todo esto: dos brazos a tinta y su corazón encendido.
vec3 galaxia(vec3 c, vec2 px)
{
    vec2 z = px - vec2(medida.x * 0.5 + 0.2075 * lejos, horizonte - 0.0815 * lejos), g = mat2(0.891, -0.454, 0.454, 0.891) * z;
    g = vec2(g.x, g.y / 0.36) / 88.0;
    float r = length(g), an = atan(g.y, g.x), pr = 1.0 / 88.0 / 0.6 * grano;
    if (r > 1.5) return c;
    float brazo = cos(2.0 * an + 5.2 * log(r + 0.06) - 0.4), otro = cos(2.0 * an + 5.2 * log(r + 0.06) - 1.5), g2 = 0.10 * (ruido(g * 7.0) - 0.5);
    float cuerpo = brazo * 0.5 + 0.62 - 1.05 * r + g2 * 2.0, pc = max(fwidth(cuerpo), 1e-3);
    c = mix(c, C(46, 34, 128), corta(0.98 + g2 * 2.0 - 0.10 * brazo, r, pr) * 0.75);
    c = mix(c, C(98, 74, 214), corta(cuerpo, 0.06, pc));
    c = mix(c, C(178, 128, 246), corta(cuerpo, 0.34, pc));
    c = mix(c, C(255, 196, 232), corta(cuerpo, 0.62, pc));
    float polvo = otro * 0.5 + 0.5 - 0.9 * r;
    c = mix(c, C(40, 18, 88), linea(polvo, 0.36, max(fwidth(polvo), 1e-3), 1.6) * step(0.16, r) * step(r, 0.80) * 0.85);
    c = mix(c, C(255, 226, 206), corta(0.21, r, pr));
    c = mix(c, C(255, 252, 240), corta(0.11, r, pr));
    // Sus estrellas sueltas.
    vec2 i = floor(z / 5.0), o = (fract(z / 5.0) - 0.5 - 0.6 * (vec2(azar(i), azar(i + 4.0)) - 0.5)) * 5.0;
    c = mix(c, C(255, 240, 255), corta(0.75, length(o), grano) * step(0.80 + 0.20 * r, azar(i + 2.0)) * step(r, 1.25) * step(0.2, r));
    return max(c, C(255, 250, 236) * destello(z, 17.0));
}

// La luna, con sus mares y sus cráteres, y la fase que le toca.
vec3 luna(vec3 c, vec2 px, vec3 haciaSol)
{
    const float R = 31.0;
    vec2 q = (px - vec2(medida.x * 0.5 - 0.118 * lejos, horizonte - 0.0735 * lejos)) / R;
    float k = length(q), pq = grano / R;
    if (k > 1.15) return c;
    vec3 n = vec3(q.x, -q.y, -sqrt(max(1.0 - k * k, 0.0)));
    float L = dot(n, haciaSol) + 0.05 * (ruido(q * 9.0) - 0.5), pl = fwidth(L);
    float mar = ruido(q * 1.9 + 4.0) * 0.65 + ruido(q * 4.4 + 1.0) * 0.35, hoyo = 0.0, borde = 0.0, filo = 0.0;
    vec2 s = normalize(vec2(haciaSol.x, -haciaSol.y) + 1e-4);
    for (int i = 0; i < 9; ++i) {
        float f = float(i), rr = 0.07 + 0.17 * azar(vec2(f, 3.0)) * azar(vec2(f, 8.0)) + (i == 0 ? 0.10 : 0.0), an = f * 2.4 + 0.6, di = 0.80 * sqrt((f + 0.4) / 9.0);
        vec2 o = q - di * vec2(cos(an), sin(an));
        o *= 1.0 + 0.35 * di;
        hoyo = max(hoyo, corta(rr, length(o), pq));
        borde = max(borde, corta(rr, length(o), pq) * (1.0 - corta(rr * 0.92, length(o + s * rr * 0.36), pq)));      // la sombra de su propio borde
        filo = max(filo, corta(rr * 1.22, length(o), pq) * (1.0 - corta(rr, length(o), pq)) * step(dot(o, s), -rr * 0.2));
    }
    vec3 claro = mix(C(250, 240, 222), C(214, 200, 214), corta(mar, 0.52, 0.03));
    claro = mix(claro, C(226, 214, 220), hoyo * 0.6); claro = mix(claro, C(138, 118, 178), borde); claro = mix(claro, C(255, 253, 244), filo);
    vec3 oscuro = mix(C(44, 34, 98), C(34, 26, 82), corta(mar, 0.52, 0.03));
    oscuro = mix(oscuro, C(28, 20, 70), hoyo * 0.7);
    vec3 l = mix(oscuro, mix(claro * C(168, 150, 214), claro, corta(L, 0.20, pl)), corta(L, 0.0, pl));
    l = mix(l, C(96, 92, 196), corta(k, 0.93, pq) * (1.0 - corta(L, 0.0, pl)) * 0.8);        // lo que le refleja el planeta
    c = mix(c, TINTA, corta(1.075, k, pq));
    return mix(c, l, corta(1.0, k, pq));
}

// Una sonda vieja que va de paso, con su disco de oro: lleva música, por si alguien la encuentra. Cruza en una hora.
vec3 sonda(vec3 c, vec2 q)
{
    if (dot(q, q) > 900.0) return c;
    q = mat2(0.93, -0.37, 0.37, 0.93) * q;
    float palo = max(abs(q.y - 1.0) - 0.7, abs(q.x - 1.0) - 21.0), cuerpo = max(abs(q.x) - 5.0, abs(q.y - 1.0) - 3.4);
    float caja2 = max(abs(q.x - 20.0) - 2.6, abs(q.y - 1.0) - 1.8), plato = max(length((q - vec2(0.0, -6.0)) / vec2(10.5, 5.0)) - 1.0, (-7.6 - q.y) * 0.2) * 5.0, oro = length(q - vec2(-9.0, 5.5)) - 5.6;
    float todo = min(min(min(palo, cuerpo), min(caja2, plato)), oro);
    c = mix(c, TINTA, corta(1.5, todo, grano));
    c = mix(c, C(196, 188, 214), corta(0.0, palo, grano));
    c = mix(c, mix(C(108, 100, 160), C(150, 142, 196), step(q.y, 0.4)), corta(0.0, cuerpo, grano));
    c = mix(c, C(255, 126, 64), corta(0.0, caja2, grano));
    c = mix(c, mix(C(250, 246, 240), C(176, 170, 216), corta(q.x * 0.5 - q.y * 0.9, 6.6, 1.0)), corta(0.0, plato, grano));
    c = mix(c, TINTA, corta(0.55, abs(q.x) + max(-6.5 - q.y, 0.0) * 9.0 + max(q.y + 1.5, 0.0) * 9.0, grano));
    float surco = length(q - vec2(-9.0, 5.5));
    c = mix(c, mix(C(255, 206, 84), C(214, 142, 50), step(0.5, fract(surco / 1.5))), corta(0.0, oro, grano));
    vec2 b = normalize(q - vec2(-9.0, 5.5) + 1e-3);
    c = mix(c, C(255, 246, 206), step(0.90, abs(dot(b, vec2(0.80, -0.60)))) * corta(-0.8, oro, grano) * step(1.6, surco));
    return mix(c, TINTA, corta(1.1, surco, grano));
}

// El sol, cuando se asoma: un disco, sus aros y sus picos.
vec3 elSol(vec3 c, vec2 px, vec3 haciaSol, float sale)
{
    if (haciaSol.z < 0.05) return c;
    vec2 q = px - vec2(medida.x * 0.5 + lejos * haciaSol.x / haciaSol.z, horizonte - lejos * haciaSol.y / haciaSol.z);
    float r = length(q), an = atan(q.y, q.x);
    c = mix(c, C(255, 150, 96), 0.16 * corta(150.0, r, grano) * sale);
    c = mix(c, C(255, 176, 104), 0.24 * corta(92.0, r, grano) * sale);
    float pico = abs(fract(an * 8.0 / PI + 0.25) - 0.5) * 2.0, largo = mix(60.0, 118.0, step(0.5, fract(an * 4.0 / PI + 0.125)));
    float g = r * (1.0 - pico) * PI / 16.0, ancho = 4.6 * (1.0 - r / largo);
    c = mix(c, C(255, 226, 158), corta(ancho, g, grano) * step(r, largo) * 0.92 * sale);
    c = mix(c, C(255, 206, 122), corta(37.0, r, grano) * sale);
    return mix(c, C(255, 252, 232), corta(28.0, r, grano) * sale);
}

// De noche, la aurora: cortinas de luz de pie sobre la orilla.
vec3 aurora(vec3 c, float a, float x, float cuanta)
{
    if (cuanta <= 0.0 || a < 0.0 || a > 80.0) return c;
    for (int k = 0; k < 2; ++k) {
        float fk = float(k), u = x * (1.0 + 0.35 * fk) + 3.7 * fk, pie = 7.0 + 8.0 * fk + 5.0 * sin(u * 5.0 + fk) + 3.0 * sin(u * 13.0);
        float raya = u * 46.0 + 3.0 * ruido(vec2(u * 11.0, fk)), pico = 1.0 - abs(fract(raya) - 0.5) * 2.0;
        float alto = (12.0 + 40.0 * ruido(vec2(u * 6.0, 2.0 + fk))) * smoothstep(0.34, 0.60, ruido(vec2(u * 1.9 + 1.4, 7.0 + fk))) * (0.45 + 0.55 * mix(1.0, azar(vec2(floor(raya), fk)), 0.7) * (0.35 + 0.65 * sqrt(pico)));
        float s = (a - pie) / max(alto, 0.5), ps = grano / max(alto, 0.5);
        if (alto < 2.0) continue;
        vec3 t = mix(mix(C(74, 78, 214), C(40, 196, 176), corta(-s, -0.62, ps)), C(168, 255, 214), corta(-s, -0.24, ps));
        c = mix(c, t, corta(s, 0.0, ps) * corta(-s, -1.0, ps) * mix(mix(0.32, 0.46, corta(-s, -0.62, ps)), 0.66, corta(-s, -0.24, ps)) * cuanta);
    }
    return c;
}

// ── El planeta ──
// El relieve: menos de «COSTA» es mar.
const float COSTA = 0.505;
vec3 torcido(vec3 v, float px) { vec3 w = v * 2.0 + 11.0; return vec3(capas(w, 3, px * 2.0), capas(w + 5.2, 3, px * 2.0), capas(w + 9.7, 3, px * 2.0)) - 0.5; }
float relieve(vec3 v, vec3 tuerce, float px) { return capas(v * 3.6 + tuerce * 2.2 + 99.5, 6, px * 3.6); }
// Las nubes: jirones que el viento enrosca y, cada tanto, una tormenta con su ojo.
float nubes(vec3 v, vec3 tuerce, float px)
{
    float paso = PI / 3.0, k = round(atan(v.z, v.y) / paso), x0 = 0.34 * sin(k * 2.4 + 0.9), f = k * paso + 0.30 * sin(k * 5.1);
    vec3 t = vec3(x0, sqrt(1.0 - x0 * x0) * vec2(cos(f), sin(f)));
    float r = length(v - t), g = 3.4 * exp(-r * r / 0.010);
    vec3 e = v * cos(g) + cross(t, v) * sin(g) + t * dot(t, v) * (1.0 - cos(g));       // el remolino
    vec3 q = e * vec3(4.4, 3.0, 3.0) + tuerce * 2.4 + 4.0;
    vec3 w = vec3(capas(q * 0.9 + 17.0, 3, px * 3.0), capas(q * 0.9 + 3.0, 3, px * 3.0), capas(q * 0.9 + 8.0, 3, px * 3.0)) - 0.5;
    float n = capas(q + 2.1 * w, 6, px * 4.4) + 0.16 * (capas(v * 1.9 + 31.0, 2, px) - 0.5) * 2.0;
    vec3 a = normalize(cross(t, vec3(1, 0, 0))), b = cross(t, a);
    float an = atan(dot(v, b), dot(v, a)), brazo = cos(2.0 * an - 7.0 * log(r * 14.0 + 0.16));
    float fuerza = exp(-r * r / 0.0040);
    n = mix(n, 0.52 + 0.075 * brazo + 0.10 * exp(-r * r / 0.0010), fuerza);
    return n - 0.30 * exp(-r * r / 0.000035);
}

// Los borregos de las nubes, en grados del planeta. Dan la vuelta completa sin costura: «n», cuántos caben en ella.
vec3 borregos(vec2 p, float n, float filo)
{
    vec2 i = floor(p), f = fract(p), v = vec2(0);
    float s = 0.0;
    for (int y = -1; y <= 1; ++y) for (int x = -1; x <= 1; ++x) {
        vec2 g = vec2(x, y), k = vec2(i.x + g.x, mod(i.y + g.y, n)), o = f - g - 0.12 - 0.76 * vec2(azar(k + n), azar(k + n + 17.3));
        float d = length(o), w = exp(-filo * d);
        s += w; v += o * w;
    }
    return vec3(v / s, 1.0 + log(s) / filo);
}
vec3 cumulos(vec2 g, float px)
{
    float u = 1.0 / (2.0 * PI);
    vec3 a = borregos(g * 96.0 * u, 96.0, 8.0), b = borregos(g * 208.0 * u, 208.0, 9.0), c = borregos(g * 470.0 * u, 470.0, 12.0);
    float cb = 1.0 - smoothstep(0.35, 0.8, px * 33.0), cc = 1.0 - smoothstep(0.35, 0.8, px * 75.0);
    return a * vec3(1.0, 1.0, 0.56) + vec3(b.xy * 0.85, (b.z - 0.55) * 0.30) * cb + vec3(c.xy * 0.42, (c.z - 0.55) * 0.15) * cc;
}

vec3 planeta(vec2 px, vec3 d, vec3 n, float D, float b, float raiz, vec3 haciaSol)
{
    float t = b - raiz;
    vec3 q = d * t - n * D;
    float mira = raiz, ancho = t / lejos * grano, pxT = mix(ancho, ancho / max(mira, 0.05), 0.5);
    float cg = cos(giro), sg = sin(giro);
    vec3 v = vec3(q.x, q.y * cg - q.z * sg, q.y * sg + q.z * cg), vs = vec3(haciaSol.x, haciaSol.y * cg - haciaSol.z * sg, haciaSol.y * sg + haciaSol.z * cg);
    float muS = dot(q, haciaSol);
    vec3 corre = normalize(vs - v * dot(vs, v) + 1e-4);

    vec3 tuerce = torcido(v, pxT);
    float h = relieve(v, tuerce, pxT), ph = fwidth(h);

    // El mar, en tres azules.
    vec3 dia = C(24, 74, 170);
    dia = mix(dia, C(28, 112, 204), corta(h, COSTA - 0.060, ph));
    dia = mix(dia, C(44, 172, 220), corta(h, COSTA - 0.020, ph));
    dia = mix(dia, C(150, 236, 236), corta(h, COSTA - 0.005, ph));
    // La tierra: playa, selva, llano, sierra y nieve.
    float seco = capas(v * 4.6 + tuerce * 2.4 + 21.0, 4, pxT * 4.6), pseco = fwidth(seco);
    vec3 suelo = mix(C(70, 176, 126), C(244, 190, 108), corta(seco, 0.50, pseco));
    suelo = mix(suelo, mix(C(34, 132, 112), C(224, 142, 88), corta(seco, 0.50, pseco)), corta(h, COSTA + 0.040, ph));
    float mata = capas(v * 34.0 + tuerce * 6.0, 3, pxT * 34.0), pmata = fwidth(mata);
    suelo = mix(suelo, suelo * mix(C(150, 214, 210), C(240, 206, 190), corta(seco, 0.50, pseco)), corta(mata, 0.58, pmata) * corta(h, COSTA + 0.010, ph));
    // Las sierras: un lomo, con su lado de luz y su lado de sombra.
    vec3 vs2 = v + corre * 0.0045;
    float lomo = 1.0 - abs(capas(v * 11.0 + tuerce * 5.0 + 13.0, 4, pxT * 11.0) - 0.5) * 7.0, lomoS = 1.0 - abs(capas(vs2 * 11.0 + tuerce * 5.0 + 13.0, 4, pxT * 11.0) - 0.5) * 7.0;
    float alto = lomo - 0.30 + 5.0 * (h - COSTA - 0.050), hayS = corta(alto, 0.40, fwidth(alto)), baja = lomo - lomoS;
    suelo = mix(suelo, mix(C(186, 110, 104), C(238, 178, 132), corta(seco, 0.47, pseco)), hayS);
    suelo = mix(suelo, C(104, 58, 118), hayS * corta(baja, 0.02, fwidth(baja)));
    suelo = mix(suelo, C(255, 244, 250), corta(alto, 0.86, fwidth(alto)) * (1.0 - corta(baja, 0.05, fwidth(baja))));
    suelo = mix(suelo, C(58, 34, 78), linea(alto, 0.40, fwidth(alto), 1.0) * 0.8 * (1.0 - smoothstep(0.006, 0.016, pxT)));
    // Un río de vez en cuando.
    float rio = ruido(v * 7.5 + tuerce * 3.0 + 41.0);
    suelo = mix(suelo, C(120, 226, 236), linea(rio, 0.5, fwidth(rio), 1.3) * (1.0 - hayS) * (1.0 - smoothstep(0.004, 0.010, pxT)));
    float tierra = corta(h, COSTA, ph);
    dia = mix(dia, suelo, tierra);
    float cabe = 1.0 - smoothstep(0.006, 0.016, pxT);
    dia = mix(dia, C(20, 40, 92), linea(h, COSTA + 0.003, ph, 1.1) * 0.75 * cabe);

    // Las nubes y su sombra en el suelo.
    vec2 g = vec2(asin(clamp(v.x, -1.0, 1.0)), atan(v.z, v.y)), haciaLuz = normalize(vec2(-0.45, 0.90));
    float cubre = nubes(v, tuerce, pxT), cubreS = nubes(v + corre * 0.010, tuerce, pxT);
    vec3 bo = cumulos(g + tuerce.xy * 0.10, pxT), boS = cumulos(g + tuerce.xy * 0.10 + haciaLuz * 0.016, pxT);
    float m = (cubre - 0.505) * 4.2 + (bo.z - 0.50) * 1.25, pm = fwidth(m), ms = (cubreS - 0.505) * 4.2 + (boS.z - 0.50) * 1.25;
    float hay = corta(m, 0.0, pm), sombra = corta(ms, 0.0, fwidth(ms)) * (1.0 - hay);
    dia = mix(dia, dia * C(92, 98, 184), sombra * 0.9);
    float cara = dot(bo.xy, haciaLuz) + 0.10 * (ruido(v * 90.0) - 0.5), pcara = fwidth(cara);
    vec3 nube = mix(C(140, 152, 226), C(202, 210, 252), corta(cara, -0.30, pcara));
    nube = mix(nube, C(255, 255, 255), corta(cara, -0.02, pcara));
    dia = mix(dia, nube, hay);
    dia = mix(dia, C(60, 72, 158), linea(m, 0.0, pm, 1.2) * 0.85 * cabe);

    // La noche: todo índigo, con las ciudades encendidas.
    vec3 noche = mix(C(11, 13, 52), C(20, 20, 74), tierra);
    noche = mix(noche, C(46, 62, 150), linea(h, COSTA, ph, 1.2) * cabe);
    float gente = smoothstep(0.45, 0.60, capas(v * 7.0 + 105.0, 4, pxT * 7.0) + 1.1 * max(0.05 - abs(h - COSTA - 0.02), 0.0)) * tierra;
    float barrio = gente * (0.35 + 0.75 * ruido(v * 21.0 + 5.0) + 0.35 * ruido(v * 63.0 + 1.0)), pb = fwidth(barrio);
    noche = mix(noche, C(40, 26, 88), corta(barrio, 0.36, pb));
    noche = mix(noche, C(78, 36, 98), corta(barrio, 0.66, pb));
    noche = mix(noche, C(132, 58, 96), corta(barrio, 0.90, pb));
    float fina = 1.0 - smoothstep(0.0009, 0.0030, pxT), media = 1.0 - smoothstep(0.003, 0.009, pxT);
    float r1 = ruido(v * 24.0 + 2.0), r2 = ruido(v * 61.0 + 8.0), r3 = ruido(v * 140.0 + 5.0);
    noche = mix(noche, C(255, 142, 78), linea(r1, 0.5, fwidth(r1), 1.5) * corta(barrio, 0.36, pb) * mix(0.30, 1.0, media));
    noche = mix(noche, C(255, 158, 88), linea(r2, 0.5, fwidth(r2), 1.0) * corta(barrio, 0.58, pb) * mix(0.25, 0.95, media));
    noche = mix(noche, C(238, 128, 84), linea(r3, 0.5, fwidth(r3), 0.8) * corta(barrio, 0.74, pb) * 0.85 * fina);
    for (int k = 0; k < 3; ++k) {
        float paso = k == 0 ? 78.0 : k == 1 ? 210.0 : 430.0;
        vec3 i = floor(v * paso), o = (i + 0.25 + 0.5 * vec3(azar(i), azar(i + 3.3), azar(i + 6.1))) / paso;
        float rr = length(v - o * (dot(v, o) / dot(o, o))) * paso, radio = (k == 0 ? 0.040 : k == 1 ? 0.085 : 0.12) * (0.5 + azar(i + 9.0));
        float vive = corta(radio, rr, pxT * paso * 1.1) * step(k == 0 ? 0.45 : 0.30, azar(i + 1.7) * corta(barrio, k == 0 ? 0.50 : k == 1 ? 0.42 : 0.60, pb)) * (k == 2 ? fina : mix(0.5, 1.0, media));
        noche = mix(noche, k == 0 ? C(255, 246, 214) : k == 1 ? C(255, 222, 150) : C(255, 190, 112), vive);
    }
    noche = mix(noche, mix(C(24, 28, 86), C(38, 46, 122), corta(cara, -0.02, pcara)), hay * 0.94);
    noche = mix(noche, C(70, 84, 176), linea(m, 0.0, pm, 1.0) * 0.6 * cabe);

    // La luz: del día a la noche en escalones, cada uno de su color.
    float brocha = 0.030 * (capas(v * vec3(14.0, 40.0, 14.0), 3, pxT * 30.0) - 0.5) * 2.0, L = muS + 0.035 + brocha, pL = fwidth(L);
    vec3 c = dia;
    c = mix(dia * C(255, 178, 132) + C(20, 0, 26), c, corta(L, 0.155, pL));
    c = mix(dia * C(250, 116, 118) * 0.92 + C(38, 0, 44), c, corta(L, 0.085, pL));
    c = mix(dia * C(158, 66, 146) * 0.85 + C(34, 4, 58), c, corta(L, 0.030, pL));
    c = mix(mix(noche, dia * C(70, 44, 140) * 0.7 + C(22, 8, 60), 0.6), c, corta(L, -0.020, pL));
    c = mix(noche, c, corta(L, -0.080, pL));
    // Rayado de plumilla donde se va la luz.
    float achura = abs(fract((px.x * 0.52 + px.y) / 5.0) - 0.5) * 5.0, tinta = 1.25 * smoothstep(0.075, -0.010, L) * smoothstep(-0.085, -0.065, L);
    c = mix(c, TINTA, 0.42 * corta(tinta, achura, grano) * step(0.02, tinta));

    // El sol en el mar: tajos de luz, más juntos donde se refleja.
    vec3 medio = normalize(haciaSol - d);
    float brilla = max(dot(q, medio), 0.0), ola = capas(v * vec3(60.0, 230.0, 230.0) + tuerce * 8.0, 2, pxT * 130.0);
    float reflejo = pow(brilla, 60.0) * 0.30 + pow(brilla, 420.0) * 0.30;
    c = mix(c, mix(C(255, 214, 150), C(240, 255, 255), smoothstep(0.05, 0.30, muS)), corta(ola + reflejo, 0.74, fwidth(ola + reflejo)) * (1.0 - tierra) * (1.0 - hay) * step(-0.02, muS));

    // El aire, por capas, más grueso hacia la orilla.
    float canto = mira + 0.012 * brocha / 0.030, pc = fwidth(canto), conSol = smoothstep(-0.10, 0.10, muS);
    vec3 aire = mix(C(30, 44, 130), mix(C(255, 142, 120), C(112, 200, 255), smoothstep(0.02, 0.24, muS)), conSol);
    c = mix(c, aire, 0.22 * corta(-canto, -0.300, pc));
    c = mix(c, aire, 0.30 * corta(-canto, -0.190, pc));
    c = mix(c, mix(aire, vec3(1), 0.25 * conSol), 0.55 * corta(-canto, -0.105, pc));
    return c;
}

// Afuera de su orilla: el aire visto de canto, en franjas que se adelgazan donde no les da el sol.
vec3 halo(vec3 c, float a, float mu, float junto, vec2 px)
{
    float pa = grano, dia = smoothstep(-0.30, 0.10, mu), k = mix(0.30, 1.0, dia), bajo = smoothstep(0.34, 0.06, mu) * dia;
    vec3 t1 = mix(C(62, 84, 190), mix(C(214, 246, 255), C(255, 236, 190), bajo), dia), t2 = mix(C(40, 50, 146), mix(C(96, 206, 255), C(255, 164, 92), bajo), dia);
    vec3 t3 = mix(C(26, 30, 104), mix(C(46, 126, 236), C(244, 88, 108), bajo), dia), t4 = mix(C(18, 18, 74), mix(C(40, 66, 180), C(146, 44, 138), bajo), dia), t5 = mix(C(14, 12, 48), mix(C(28, 30, 112), C(64, 26, 112), bajo), dia);
    k *= mix(1.0, 0.55 + 0.9 * junto, bajo);
    // La última franja se deshace en puntos.
    vec2 r = mat2(0.7071, -0.7071, 0.7071, 0.7071) * px / 4.0;
    float punto = length(fract(r) - 0.5) * 4.0, queda = clamp(1.0 - (a / k - 21.0) / 21.0, 0.0, 1.0);
    c = mix(c, t5, corta(sqrt(queda) * 2.7, punto, 1.4 * grano) * step(0.02, queda));
    c = mix(c, t5, corta(-a, -21.0 * k, pa));
    c = mix(c, t4, corta(-a, -13.5 * k, pa));
    c = mix(c, t3, corta(-a, -8.0 * k, pa));
    c = mix(c, t2, corta(-a, -4.4 * k, pa));
    return mix(c, t1, corta(-a, -1.9 * k, pa));
}

// ── La estación ──
const vec3 ALAS = vec3(-470.0, 26.0, 820.0);

// Las alas solares, a la izquierda: dos hojas a cada lado de su mástil.
vec3 alas(vec3 p)
{
    float x = abs(p.x) - 86.0, y = abs(p.y) - 19.5;
    vec3 d = vec3(caja(vec3(x, y, p.z), vec3(78.0, 15.5, 0.5)), 1.0, 1e9);
    pieza(d, max(max(abs(p.y), abs(p.z)) - 2.4, abs(p.x) - 176.0), 2.0);
    pieza(d, caja(vec3(abs(p.x) - 86.0, p.y, p.z), vec3(3.4, 5.2, 3.2)), 3.0);
    return d;
}

// Lo que sobresale del muelle: los postes de luz; entre unos y otros, tanques o una caja con su pantallita; y
// en la esquina, el brazo que ayuda a acomodar las naves.
vec3 encima(vec3 p)
{
    float k = clamp(round(p.x / 32.0), 0.0, 6.0), x = p.x - 32.0 * k;
    vec3 d = vec3(max(length(vec2(x, p.z - 288.0)) - mix(0.50, 0.32, p.y / 13.0), abs(p.y - 6.4) - 6.4), 6.0, 1e9);
    d.x = min(d.x, tubo(vec3(x, p.y, p.z), vec3(0.0, 12.7, 288.0), vec3(0.0, 14.0, 284.0), 0.28));
    d.x = min(d.x, caja(vec3(x, p.y - 0.5, p.z - 288.0), vec3(1.7, 0.5, 1.7)));
    pieza(d, tubo(vec3(x, p.y, p.z), vec3(-1.7, 13.8, 283.4), vec3(1.7, 13.8, 283.4), 0.55), 7.0);
    if (mod(k, 3.0) == 1.0) {
        // Tres tanques, uno encima de dos.
        vec3 q = vec3(abs(x) - 8.0, p.y, p.z);
        pieza(d, tubo(q, vec3(-4.0, 1.9, 290.0), vec3(4.0, 1.9, 290.0), 1.7), 8.0);
        pieza(d, tubo(q, vec3(-4.0, 1.9, 286.4), vec3(4.0, 1.9, 286.4), 1.7), 8.0);
        pieza(d, tubo(q, vec3(-4.0, 5.0, 288.2), vec3(4.0, 5.0, 288.2), 1.7), 8.0);
        pieza(d, caja(vec3(abs(q.x) - 3.0, p.y - 1.2, p.z - 288.2), vec3(0.40, 1.2, 4.0)), 6.0);
    } else pieza(d, caja(vec3(x - 6.4, p.y - 2.1, p.z - 288.0), vec3(3.0, 2.1, 1.5)) - 0.15, 9.0);
    if (p.x < 0.0) {
        vec3 b = vec3(-68.0, 0.0, 270.0), h = vec3(-68.0, 4.8, 270.0), c = vec3(-58.0, 22.0, 276.0), m = vec3(-35.0, 15.5, 268.0), f = vec3(-31.0, 11.0, 266.5);
        pieza(d, max(length(p.xz - b.xz) - 3.8 + 0.20 * p.y, abs(p.y - 2.0) - 2.0), 12.0);
        pieza(d, tubo(p, h, c, 1.20), 10.0);
        pieza(d, min(tubo(p, c, m, 1.0), tubo(p, m, f, 0.72)), 13.0);
        pieza(d, min(min(length(p - h) - 2.5, length(p - c) - 2.1), length(p - m) - 1.5), 11.0);
        vec3 l = normalize(f - m), s = normalize(cross(l, vec3(0, 1, 0)));
        pieza(d, min(tubo(p, f, f + l * 3.2 + s * 1.9, 0.42), tubo(p, f, f + l * 3.2 - s * 1.9, 0.42)), 11.0);
    }
    return d;
}

vec3 forma(int cual, vec3 p) { return cual == 1 ? alas(p) : encima(p); }
vec3 cara(int cual, vec3 p, float h)
{
    vec2 e = vec2(h, -h);
    return normalize(e.xyy * forma(cual, p + e.xyy).x + e.yyx * forma(cual, p + e.yyx).x + e.yxy * forma(cual, p + e.yxy).x + e.xxx * forma(cual, p + e.xxx).x);
}
// Busca dónde toca el rayo: la distancia, qué es, a cuántos pixeles pasó de una orilla y a cuántos queda de otra
// pieza. Con lo tercero se dibuja el contorno; con lo cuarto, la línea donde dos piezas se juntan.
vec4 busca(int cual, vec3 o, vec3 d, float desde, float hasta)
{
    float t = desde, menos = 1e9, orilla = 1e9;
    for (int i = 0; i < 120; ++i) {
        vec3 f = forma(cual, o + d * t);
        float r = f.x * lejos / t;
        if (f.x < 0.00030 * t) return vec4(t, f.y, orilla, f.z * lejos / t);
        if (r < menos) menos = r; else if (r > menos * 1.3 + 0.35) { orilla = min(orilla, menos); menos = r; }
        t += f.x * 0.90;
        if (t > hasta) break;
    }
    return vec4(-1.0, 0.0, min(orilla, menos), 1e9);
}

vec4 lasAlas(vec3 ojo, vec3 d, Luces z, vec2 px)
{
    mat3 m = marco(normalize(vec3(0.10, 0.62, -0.78)), vec3(-0.10, 1.0, 0.0));
    vec3 o = (ojo - ALAS) * m, r = d * m, caben = vec3(182.0, 40.0, 7.0), inv = 1.0 / r, a = (-caben - o) * inv, bb = (caben - o) * inv, mn = min(a, bb), mx = max(a, bb);
    float cerca = max(max(mn.x, mn.y), mn.z), fin = min(min(mx.x, mx.y), mx.z);
    if (fin <= max(cerca, 0.0)) return vec4(0);
    vec4 f = busca(1, o, r, max(cerca, 1.0), fin);
    if (f.z < 1.5) return vec4(TINTA, 1.0);
    if (f.x <= 0.0) return vec4(0);
    if (f.w < 0.9) return vec4(TINTA, 1.0);
    vec3 p = o + r * f.x, nn = m * cara(1, p, 0.05);
    if (f.y == 1.0) {
        vec2 q = vec2(abs(p.x) - 86.0, abs(p.y) - 19.5), i = floor(q / vec2(13.0, 7.75)), g = abs(fract(q / vec2(13.0, 7.75)) - 0.5) * vec2(13.0, 7.75);
        float celda = azar(i + floor(sign(p.xy)) * 9.0);
        if (max(abs(q.x) - 76.6, abs(q.y) - 14.2) > 0.0) return vec4(cel(C(255, 214, 140), nn, d, z, 1.0, 0.0, px), 1.0);
        if (g.x > 6.05 || g.y > 3.45) return vec4(C(255, 190, 104) * mix(z.claro, z.medio, 0.5), 1.0);
        // El reflejo: dos tajos en diagonal que cruzan toda la hoja, como se dibuja el vidrio.
        float tajo = fract((p.x + p.y * 1.9) / 88.0);
        vec3 base = celda < 0.5 ? C(46, 58, 178) : celda < 0.82 ? C(58, 48, 168) : C(34, 74, 190);
        vec3 c = base * mix(z.medio, z.claro, 0.4) * 1.12;
        if (tajo > 0.12 && tajo < 0.34) c = mix(c, C(106, 176, 255) * mix(z.claro, vec3(1), 0.2), 0.75);
        else if (tajo > 0.39 && tajo < 0.45) c = mix(c, C(190, 232, 255) * mix(z.claro, vec3(1), 0.2), 0.80);
        return vec4(c, 1.0);
    }
    return vec4(cel(f.y == 2.0 ? C(236, 232, 226) : C(255, 122, 72), nn, d, z, 1.0, 0.0, px), 1.0);
}

vec4 loDeEncima(vec3 ojo, vec3 d, Luces z, vec2 px)
{
    vec3 inv = 1.0 / d, a = (vec3(-76.0, 0.0, 260.0) - ojo) * inv, bb = (vec3(206.0, 27.0, 294.0) - ojo) * inv, mn = min(a, bb), mx = max(a, bb);
    float cerca = max(max(mn.x, mn.y), mn.z), fin = min(min(mx.x, mx.y), mx.z);
    if (fin <= max(cerca, 0.0)) return vec4(0);
    vec4 f = busca(2, ojo, d, max(cerca, 1.0), fin);
    if (f.z < 1.35) return vec4(TINTA, 1.0);
    if (f.x <= 0.0) return vec4(0);
    if (f.w < 0.8) return vec4(TINTA, 1.0);
    vec3 p = ojo + d * f.x, nn = cara(2, p, 0.03), piel = C(92, 98, 140);
    float x = p.x - 32.0 * round(p.x / 32.0), lustre = 0.0;
    if (f.y == 7.0) return vec4(nn.y < 0.35 ? mix(C(255, 226, 160), C(255, 248, 224), z.noche) : piel * z.medio, 1.0);
    if (f.y == 8.0) { float faja = abs(abs(abs(x) - 8.0) - 2.2); piel = faja < 0.62 ? C(255, 118, 64) : C(246, 242, 232); lustre = 1.0; if (abs(faja - 0.72) < 0.10) return vec4(TINTA, 1.0); }
    else if (f.y == 9.0) {
        piel = x > 6.4 ? C(30, 160, 142) : C(44, 190, 164);
        if (nn.z < -0.7 && abs(x - 5.1) < 1.35 && abs(p.y - 2.7) < 0.85) {
            if (abs(x - 5.1) > 1.15 || abs(p.y - 2.7) > 0.66) return vec4(TINTA, 1.0);
            return vec4(fract(p.y * 2.2) > 0.45 ? C(150, 255, 226) : C(28, 112, 122), 1.0);
        }
        if (nn.z < -0.7 && abs(x - 6.4) < 0.10) return vec4(TINTA, 1.0);
    } else if (f.y == 10.0 || f.y == 13.0) { piel = fract(length(p - vec3(-58.0, 22.0, 276.0)) / 6.6) > 0.78 ? C(255, 126, 54) : C(248, 244, 236); lustre = 0.6; }
    else if (f.y == 11.0) { piel = C(70, 66, 122); lustre = 0.8; }
    else if (f.y == 12.0) piel = C(255, 190, 64);
    return vec4(cel(piel, nn, d, z, 1.0, lustre, px), 1.0);
}

// Una pieza encima de lo que ya hay. Cada punto, con cuatro rayos: así sus orillas salen lisas.
vec3 pon(vec3 c, int cual, vec2 px, vec3 ojo, Luces z)
{
    vec4 s = vec4(0);
    for (int i = 0; i < 4; ++i) {
        vec2 q = px + grano * (i == 0 ? vec2(-0.125, -0.375) : i == 1 ? vec2(0.375, -0.125) : i == 2 ? vec2(0.125, 0.375) : vec2(-0.375, 0.125));
        vec4 uno = cual == 1 ? lasAlas(ojo, haciaDonde(q), z, q) : loDeEncima(ojo, haciaDonde(q), z, q);
        s += vec4(uno.rgb * uno.a, uno.a);
    }
    s *= 0.25;
    return c * (1.0 - s.a) + s.rgb;
}
float raya(float x, float medio, float px) { return clamp((medio - abs(x)) / px + 0.5, 0.0, 1.0) * min(1.0, 2.0 * medio / px); }

// El muelle: por donde llegan y salen las naves de las cabinas.
vec3 elMuelle(vec3 c, vec2 px, vec3 d, Luces z)
{
    if (d.y >= 0.0) return c;
    float t = torre / -d.y;
    vec2 p = d.xz * t;
    float ancho = p.y / lejos * grano, hondo = p.y * p.y / (lejos * torre) * grano, cerca = step(p.y, 2.0 * muelle.w);
    float dentro = cerca * clamp((muelle.w - p.y) / hondo + 0.5, 0.0, 1.0) * clamp((p.x - IZQUIERDA) / ancho + 0.5, 0.0, 1.0);
    // El canto del piso, con su tinta.
    float tinta = cerca * clamp((muelle.w + 1.7 * hondo / grano - p.y) / hondo + 0.5, 0.0, 1.0) * clamp((p.x - IZQUIERDA + 1.6 * ancho / grano) / ancho + 0.5, 0.0, 1.0);
    c = mix(c, TINTA, tinta);
    if (dentro <= 0.0) return c;

    vec2 losa = floor(p / vec2(16.0, 10.6)), junta = (0.5 - abs(fract(p / vec2(16.0, 10.6)) - 0.5)) * vec2(16.0, 10.6);
    float a = azar(losa), dia = 1.0 - z.noche;
    vec3 piel = a < 0.42 ? C(66, 68, 128) : a < 0.74 ? C(76, 80, 142) : a < 0.90 ? C(58, 58, 114) : C(34, 112, 124);
    // Pinceladas: dos o tres por losa, a lo ancho, un tono arriba o uno abajo.
    for (int k = 0; k < 3; ++k) {
        float fk = float(k), y0 = 10.6 * (0.18 + 0.64 * azar(losa + fk * 3.1 + 1.0)), x0 = 16.0 * azar(losa + fk * 5.7 + 2.0), largo = 2.5 + 5.5 * azar(losa + fk + 9.0);
        vec2 q = fract(p / vec2(16.0, 10.6)) * vec2(16.0, 10.6) - vec2(x0, y0);
        float punta = max(1.0 - abs(q.x) / largo, 0.0), grueso = (0.30 + 0.55 * azar(losa + fk * 2.3)) * sqrt(punta) * step(0.001, punta);
        piel = mix(piel, piel * (k == 1 ? 0.80 : 1.18), clamp((grueso - abs(q.y + 0.10 * sin(q.x * 1.7))) / hondo + 0.5, 0.0, 1.0) * step(0.001, punta) * 0.9);
    }
    // Lo pintado: el lugar de cada nave, su línea de guía y la orilla con franjas.
    float i = clamp(round((p.x - muelle.x) / muelle.y), 0.0, 5.0);
    vec2 g = p - vec2(muelle.x + muelle.y * i, muelle.z);
    float rg = length(g), ag = atan(g.x, g.y), pg = mix(ancho, hondo, abs(g.y) / max(rg, 0.1));
    piel = mix(piel, C(44, 42, 92), clamp((15.4 - rg) / pg + 0.5, 0.0, 1.0));
    float pinta = raya(rg - 15.4, 0.42, pg);
    pinta = max(pinta, raya(g.x, 0.42, ancho) * step(15.4, abs(g.y)) * step(abs(g.y), 47.0) * step(0.30, fract(g.y / 6.0)));
    piel = mix(piel, C(236, 232, 240), pinta * 0.92);
    float franja = clamp((3.8 - (muelle.w - p.y)) / hondo + 0.5, 0.0, 1.0), lado = clamp((IZQUIERDA + 4.2 - p.x) / ancho + 0.5, 0.0, 1.0), r = max(franja, lado);
    piel = mix(piel, mix(C(255, 196, 48), C(38, 30, 74), corta(abs(fract((p.x + p.y) / 6.4) - 0.5) * 2.0, 0.5, 2.0 * (ancho + hondo * lado) / 6.4)), r);
    // La luz: plana, con la sombra larga de cada poste y, de noche, los charcos de las lámparas.
    vec3 s = piel * mix(z.medio, z.claro, step(0.34, z.clave.y));
    float sombra = 0.0;
    vec2 cae = -z.clave.xz / max(z.clave.y, 0.16);
    for (float k = 0.0; k < 7.0; ++k) {
        vec2 q = p - vec2(32.0 * k, 288.0), l = cae * 14.0;
        float f = clamp(dot(q, l) / max(dot(l, l), 0.01), 0.0, 1.0);
        sombra = max(sombra, clamp((0.75 - length(q - l * f)) / mix(ancho, hondo, 0.5) + 0.5, 0.0, 1.0));
    }
    s = mix(s, piel * z.sombra, sombra * dia * 0.9);
    float charco = 0.0, mancha = 0.0;
    for (float k = 0.0; k < 7.0; ++k) { float e = length((p - vec2(32.0 * k, 266.0)) * vec2(1.0, 0.82)); charco = max(charco, clamp((15.0 - e) / hondo + 0.5, 0.0, 1.0)); mancha = max(mancha, clamp((24.0 - e) / hondo + 0.5, 0.0, 1.0)); }
    s = mix(s, piel * C(255, 206, 150) * 0.80, mancha * z.noche * 0.55);
    s = mix(s, piel * C(255, 232, 184) * 1.18, charco * z.noche * 0.85);
    // Las juntas, a tinta; más claras lejos, para que no se amontonen.
    float hueco = max(raya(junta.x, 0.10, ancho), raya(junta.y, 0.12, hondo)) * (1.0 - clamp((16.0 - rg) / pg, 0.0, 1.0));
    s = mix(s, TINTA, hueco * 0.75);
    vec2 re = abs(junta - vec2(1.3, 1.3));
    s = mix(s, piel * z.claro * 1.25, clamp((0.42 - length(re)) / hondo + 0.5, 0.0, 1.0) * 0.6 * step(hondo, 1.0));
    return mix(c, s, dentro);
}

void main()
{
    vec2 px = qt_TexCoord0 * medida;
    vec3 d = haciaDonde(px);
    vec3 n = alPlaneta(), haciaSol = alSol(n);

    // A cuántos pixeles queda de la orilla del planeta: negativo, adentro.
    float D = 1.0 / sin(ORILLA), b = dot(d, n) * D, m = sqrt(max(D * D - b * b, 0.0)), afuera = (m - 1.0) * lejos / sqrt(D * D - 1.0);
    vec2 p0 = px + vec2(960.0 - medida.x * 0.5, 0.0);          // el cielo se acomoda desde el centro: en cualquier pantalla queda igual
    vec3 c = max(cielo(p0), estrellas(p0));
    c = galaxia(c, px);
    for (int i = 0; i < 7; ++i) {
        vec2 z = i == 0 ? vec2(560, 34) : i == 1 ? vec2(706, 88) : i == 2 ? vec2(1032, 26) : i == 3 ? vec2(1392, 116) : i == 4 ? vec2(268, 40) : i == 5 ? vec2(1510, 196) : vec2(1886, 212);
        c = max(c, (i == 1 || i == 5 ? C(255, 206, 236) : i == 3 || i == 0 ? C(190, 236, 255) : C(255, 255, 255)) * destello(p0 - z, i == 0 || i == 3 ? 13.0 : 9.0));
    }
    vec3 u = normalize(d * b - n * D);
    float junto = pow(max(dot(normalize(d - n * dot(d, n)), normalize(haciaSol - n * dot(haciaSol, n))), 0.0), 3.0);
    c = halo(c, afuera, dot(u, haciaSol), junto, px);
    c = luna(c, px, normalize(haciaSol * 0.55 + vec3(0.62, 0.30, -0.60)));
    c = aurora(c, afuera, d.x / d.z, smoothstep(-2.0, -14.0, sol));
    {
        // Va siguiendo la orilla, de izquierda a derecha; «giro» trae la hora.
        float x = mix(-0.44, 0.44, fract(giro * 12.0 / PI));
        float alto = 0.0;
        for (int i = 0; i < 4; ++i) { vec3 e2 = normalize(vec3(x, alto, 1.0)); float b2 = dot(e2, n) * D, m2 = sqrt(max(D * D - b2 * b2, 0.0)); alto += ((44.0 / lejos) * sqrt(D * D - 1.0) + 1.0 - m2) * 1.05; }
        c = sonda(c, px - vec2(medida.x * 0.5 + x * lejos, horizonte - alto * lejos));
    }
    c = elSol(c, px, haciaSol, smoothstep(-1.2, 0.6, sol));
    c = mix(c, planeta(px, d, n, D, b, sqrt(max(b * b - D * D + 1.0, 1e-5)), haciaSol), corta(-afuera, 0.0, grano) * step(0.0, b));

    // ── La estación, encima ──
    vec3 ojo = vec3(0.0, torre, 0.0);
    Luces z = luces(haciaSol, n);
    c = pon(c, 1, px, ojo, z);
    c = elMuelle(c, px, d, z);
    // Las luces de la orilla, cian.
    for (float k = 0.0; k < 30.0; ++k) {
        vec2 q = px - en_pantalla(vec3(IZQUIERDA + 2.0 + 16.0 * k, 0.5, muelle.w - 1.2));
        c = mix(c, C(40, 210, 240), 0.35 * corta(4.2, length(q), grano) * z.noche);
        c = mix(c, C(196, 255, 255), corta(1.7, length(q), grano));
    }
    c = pon(c, 2, px, ojo, z);
    // Los faroles: su luz es un disco de color sobre otro, como las luces recortadas del celuloide.
    for (float k = 0.0; k < 7.0; ++k) {
        vec2 q = (px - en_pantalla(vec3(32.0 * k, 13.5, 283.4))) * vec2(0.62, 1.0);
        c = mix(c, C(255, 196, 110), 0.20 * corta(13.0, length(q), grano) * z.noche);
        c = mix(c, C(255, 224, 150), 0.34 * corta(7.0, length(q), grano) * z.noche);
    }
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
