#version 440
/*
    Lo que se ve por el ventanal de Cabinas y casi no cambia: el planeta a la hora que es, la luna, la galaxia que
    le da nombre a todo esto y la estación: sus alas solares, la rueda donde se vive y el muelle. Se dibuja una vez
    y se guarda; las naves van encima (naves.frag).

    En metros: la x a la derecha, la y hacia arriba y la z hacia el fondo; el piso del muelle está a la altura
    cero y nosotros, «torre» metros arriba. No hay cámara inclinada sino corrida, como en las fotos de edificios:
    lo vertical se queda vertical. El planeta va aparte: mide uno de radio.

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
    float giro;         // cuánto lleva girado el planeta, en radianes
    float grano;        // cuánto mide de verdad cada punto que se dibuja: menos detalle, más grande
    vec4 muelle;        // su primer lugar, cada cuánto hay otro, a qué distancia están y dónde acaba el piso
};

const float PI = 3.14159265;

float azar(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float azar(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yzx + 33.33); return fract((p.x + p.y) * p.z); }
float ruido(vec2 p)
{
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(azar(i), azar(i + vec2(1, 0)), f.x), mix(azar(i + vec2(0, 1)), azar(i + vec2(1, 1)), f.x), f.y);
}
float ruido(vec3 p)
{
    vec3 i = floor(p), f = fract(p);
    f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    return mix(mix(mix(azar(i), azar(i + vec3(1, 0, 0)), f.x), mix(azar(i + vec3(0, 1, 0)), azar(i + vec3(1, 1, 0)), f.x), f.y),
               mix(mix(azar(i + vec3(0, 0, 1)), azar(i + vec3(1, 0, 1)), f.x), mix(azar(i + vec3(0, 1, 1)), azar(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
const mat3 VUELTA = mat3(0.00, 1.60, 1.20, -1.60, 0.72, -0.96, -1.20, -0.96, 1.28);
// Varias capas de ruido, cada una más fina. Lo que ya no cabe en un pixel («px», lo que mide ahí) no se dibuja.
float capas(vec3 p, int cuantas, float px)
{
    float s = 0.0, a = 0.5, f = 1.0;
    for (int i = 0; i < cuantas; ++i) {
        float cabe = 1.0 - smoothstep(0.35, 0.9, f * px);
        s += a * mix(0.5, ruido(p), cabe);
        if (cabe <= 0.0) { s += a * 0.5 * (1.0 - pow(0.5, float(cuantas - 1 - i))); break; }
        p = VUELTA * p + 3.1; a *= 0.5; f *= 2.0;
    }
    return s;
}

vec3 segun(float e, vec3 noche, vec3 azul, vec3 ocaso, vec3 dorada, vec3 dia)
{
    vec3 c = mix(noche, azul, smoothstep(-16.0, -6.0, e));
    c = mix(c, ocaso, smoothstep(-6.0, 0.0, e));
    c = mix(c, dorada, smoothstep(0.0, 9.0, e));
    return mix(c, dia, smoothstep(9.0, 28.0, e));
}

// ── El planeta ──
const float ORILLA = 66.0 * PI / 180.0;      // qué tan grande se ve: de su centro a su orilla
const float BAJO = 0.4 * PI / 180.0;         // cuánto queda su orilla por debajo de nuestra altura
const float LADEO = -0.075;                  // vamos un poco ladeados
const float IZQUIERDA = -86.0;               // dónde empieza el piso del muelle; por la derecha sigue y sigue

vec3 estrellas(vec3 d)
{
    vec3 c = vec3(0);
    for (int k = 0; k < 2; ++k) {
        vec2 q = vec2(atan(d.x, d.z), d.y) * (k == 0 ? 210.0 : 95.0) + float(k) * 31.0, i = floor(q);
        float r = azar(i), hay = k == 0 ? 0.90 : 0.965;
        if (r > hay) {
            vec2 lugar = vec2(azar(i + 7.1), azar(i + 3.7)) * 0.7 + 0.15;
            float q2 = length(fract(q) - lugar);
            float b = (k == 0 ? smoothstep(0.24, 0.0, q2) : smoothstep(0.13, 0.0, q2)) * (0.10 + 0.90 * pow(azar(i + 1.3), 4.0)) * (k == 0 ? 1.0 : 1.7);
            c += mix(vec3(0.70, 0.80, 1.0), vec3(1.0, 0.86, 0.70), azar(i + 9.2)) * b;
        }
    }
    return c;
}

vec3 galaxia(vec3 d)
{
    vec2 g = vec2(atan(d.x, d.z) - 0.205, d.y - 0.086);
    g = mat2(0.90, 0.44, -0.44, 0.90) * g / vec2(0.105, 0.031);
    float ra = length(g), an = atan(g.y, g.x);
    if (ra > 1.6) return vec3(0);
    float brazos = 0.50 + 0.50 * cos(2.0 * an + 6.5 * log(ra + 0.10));
    float disco = exp(-ra * 2.4) * (0.30 + 0.95 * brazos) + 1.5 * exp(-ra * ra * 30.0);
    vec2 q = vec2(atan(d.x, d.z), d.y) * 900.0;
    float grano = 0.55 + 0.95 * ruido(q) * ruido(q * 0.43 + 4.0);
    float polvo = 1.0 - 0.55 * smoothstep(0.35, 0.9, brazos) * ruido(q * 0.21) * smoothstep(0.1, 0.4, ra);
    return mix(vec3(0.46, 0.50, 1.0), vec3(1.0, 0.86, 0.76), exp(-ra * 3.0)) * disco * grano * polvo * smoothstep(1.5, 0.7, ra);
}

vec3 cielo(vec3 d)
{
    float az = atan(d.x, d.z);
    // La nebulosa: violeta y cian, apenas.
    vec3 p = vec3(az * 5.0, d.y * 9.0, 2.0);
    float w = capas(p * 0.9 + 4.0, 4, 0.002), n = capas(p * 1.6 + 2.6 * w, 6, 0.002), m = capas(p * 1.1 - 1.9 * w + 9.0, 5, 0.002);
    vec3 c = vec3(0.0035, 0.0040, 0.0085);
    c += vec3(0.20, 0.085, 0.42) * pow(smoothstep(0.42, 0.86, n), 1.6) * 0.42;
    c += vec3(0.045, 0.22, 0.34) * pow(smoothstep(0.46, 0.84, m), 1.8) * 0.36;
    float polvo = smoothstep(0.50, 0.72, capas(p * 3.1 + w * 3.0, 6, 0.004));
    c *= 1.0 - 0.6 * polvo;
    return c + estrellas(d) * (1.0 - 0.35 * polvo) + galaxia(d) * 0.85;
}

vec3 luna(vec3 d, vec3 haciaSol, out float tapa)
{
    vec3 donde = normalize(vec3(-0.120, 0.074, 1.0));
    float r = 0.0165;
    vec3 u = normalize(cross(vec3(0, 1, 0), donde)), v = cross(donde, u);
    vec2 q = vec2(dot(d, u), dot(d, v)) / r;
    float k = dot(q, q);
    tapa = smoothstep(1.0 + 1.6 * grano / (r * lejos), 1.0 - 1.6 * grano / (r * lejos), k);
    if (k > 1.2) return vec3(0);
    vec3 n = u * q.x + v * q.y - donde * sqrt(max(1.0 - k, 0.0));
    float mar = capas(n * 1.9 + 7.0, 5, 0.03), crater = capas(n * 7.0 + 1.0, 3, 0.05);
    vec3 piel = vec3(0.62, 0.60, 0.58) * (0.62 + 0.75 * smoothstep(0.35, 0.65, mar)) * (0.80 + 0.40 * crater);
    return piel * (max(dot(n, haciaSol), 0.0) * 1.5 + 0.020 * vec3(0.5, 0.7, 1.0));
}


// ── La estación ──
float caja(vec3 p, vec3 m) { vec3 q = abs(p) - m; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0); }
float tubo(vec3 p, vec3 a, vec3 b, float r) { vec3 q = p - a, l = b - a; return length(q - l * clamp(dot(q, l) / dot(l, l), 0.0, 1.0)) - r; }
mat3 marco(vec3 eje, vec3 arriba) { vec3 z = normalize(eje), x = normalize(cross(arriba, z)); return mat3(x, cross(z, x), z); }

// La rueda donde se vive: gira, y por eso adentro hay arriba y abajo.
const vec3 RUEDA = vec3(585.0, 74.0, 1040.0);
const float AROMAYOR = 128.0, AROMENOR = 13.0;
vec2 rueda(vec3 p)
{
    float an = atan(p.y, p.x), r = length(p.xy);
    vec2 q = vec2(r - AROMAYOR, p.z);
    // El aro es de tramos: cuadrado con las esquinas redondas, y una cintura en cada junta.
    float junta = abs(fract(an * 24.0 / (2.0 * PI)) - 0.5) * 2.0;
    vec2 a = abs(q) - vec2(AROMENOR - 5.0) + 1.1 * smoothstep(0.93, 0.98, junta);
    vec2 d = vec2(length(max(a, 0.0)) + min(max(a.x, a.y), 0.0) - 5.0, 1.0);
    // Los rayos, de seis en seis.
    float paso = 2.0 * PI / 6.0, g = mod(an + paso * 0.5, paso) - paso * 0.5;
    vec3 s = vec3(r * cos(g), r * sin(g), p.z);
    float rayo = max(length(s.yz) - 3.6 - 1.2 * smoothstep(0.4, 0.0, abs(fract(s.x / 21.0) - 0.5)), abs(s.x - 66.0) - 58.0);
    if (rayo < d.x) d = vec2(rayo, 2.0);
    // El centro: un tambor, su cuello y el plato de la antena.
    float tambor = max(length(p.xy) - 19.0 + 3.0 * smoothstep(15.0, 24.0, abs(p.z)), abs(p.z) - 24.0);
    tambor = min(tambor, max(length(p.xy) - 7.0, abs(p.z + 38.0) - 18.0));
    if (tambor < d.x) d = vec2(tambor, 3.0);
    return d;
}

// Las alas solares, a la izquierda: dos hojas a cada lado de su mástil.
const vec3 ALAS = vec3(-470.0, 26.0, 820.0);
vec2 alas(vec3 p)
{
    float x = abs(p.x) - 86.0, y = abs(p.y) - 19.5;
    vec2 d = vec2(caja(vec3(x, y, p.z), vec3(78.0, 15.0, 0.35)), 4.0);
    float mastil = max(max(abs(p.y), abs(p.z)) - 2.2, abs(p.x) - 176.0);
    if (mastil < d.x) d = vec2(mastil, 5.0);
    return d;
}

// Lo que sobresale del muelle: los postes de luz; entre unos y otros, tanques o una caja con su pantallita; y
// en la esquina, el brazo que ayuda a acomodar las naves.
vec2 encima(vec3 p)
{
    float k = clamp(round(p.x / 32.0), 0.0, 6.0), x = p.x - 32.0 * k;
    vec2 d = vec2(max(length(vec2(x, p.z - 288.0)) - mix(0.42, 0.24, p.y / 13.0), abs(p.y - 6.4) - 6.4), 6.0);
    d.x = min(d.x, tubo(vec3(x, p.y, p.z), vec3(0.0, 12.7, 288.0), vec3(0.0, 14.0, 284.0), 0.22));
    d.x = min(d.x, caja(vec3(x, p.y - 0.4, p.z - 288.0), vec3(1.6, 0.4, 1.6)));
    float cabeza = tubo(vec3(x, p.y, p.z), vec3(-1.5, 13.8, 283.4), vec3(1.5, 13.8, 283.4), 0.42);
    if (cabeza < d.x) d = vec2(cabeza, 7.0);
    if (mod(k, 3.0) == 1.0) {
        // Tres tanques, uno encima de dos.
        vec3 q = vec3(abs(x) - 8.0, p.y, p.z);
        float tanque = min(min(tubo(q, vec3(-4.0, 1.9, 290.0), vec3(4.0, 1.9, 290.0), 1.55), tubo(q, vec3(-4.0, 1.9, 286.6), vec3(4.0, 1.9, 286.6), 1.55)), tubo(q, vec3(-4.0, 4.7, 288.3), vec3(4.0, 4.7, 288.3), 1.55));
        if (tanque < d.x) d = vec2(tanque, 8.0);
        float cuna = caja(vec3(abs(q.x) - 3.0, p.y - 1.2, p.z - 288.3), vec3(0.35, 1.2, 3.8));
        if (cuna < d.x) d = vec2(cuna, 6.0);
    } else {
        float armario = caja(vec3(x - 6.4, p.y - 1.9, p.z - 288.0), vec3(3.0, 1.9, 1.5)) - 0.12;
        if (armario < d.x) d = vec2(armario, 9.0);
    }
    if (p.x < 0.0) {
        vec3 b = vec3(-68.0, 0.0, 270.0), h = vec3(-68.0, 4.6, 270.0), c = vec3(-58.0, 22.0, 276.0), m = vec3(-35.0, 15.5, 268.0), f = vec3(-31.0, 11.0, 266.5);
        float base = max(length(p.xz - b.xz) - 3.4 + 0.18 * p.y, abs(p.y - 2.0) - 2.0);
        float brazo = min(tubo(p, h, c, 1.05), min(tubo(p, c, m, 0.88), tubo(p, m, f, 0.62)));
        float codos = min(min(length(p - h) - 2.3, length(p - c) - 1.9), length(p - m) - 1.35);
        vec3 l = normalize(f - m), s = normalize(cross(l, vec3(0, 1, 0)));
        float mano = min(tubo(p, f, f + l * 3.0 + s * 1.7, 0.34), tubo(p, f, f + l * 3.0 - s * 1.7, 0.34));
        float todo = min(min(base, brazo), mano);
        if (todo < d.x) d = vec2(todo, brazo < codos ? 10.0 : 10.0);
        if (codos < d.x) d = vec2(codos, 11.0);
    }
    return d;
}

vec2 forma(int cual, vec3 p) { return cual == 0 ? rueda(p) : cual == 1 ? alas(p) : encima(p); }

// Busca dónde toca el rayo: la distancia y qué es.
vec2 busca(int cual, vec3 o, vec3 d, float desde, float hasta)
{
    float t = desde;
    for (int i = 0; i < 110; ++i) {
        vec2 f = forma(cual, o + d * t);
        if (f.x < 0.00035 * t) return vec2(t, f.y);
        t += f.x * 0.92;
        if (t > hasta) break;
    }
    return vec2(-1.0, 0.0);
}
vec3 cara(int cual, vec3 p, float h)
{
    vec2 e = vec2(h, -h);
    return normalize(e.xyy * forma(cual, p + e.xyy).x + e.yyx * forma(cual, p + e.yyx).x + e.yxy * forma(cual, p + e.yxy).x + e.xxx * forma(cual, p + e.xxx).x);
}
// La luz de afuera: el sol, duro; lo que refleja el planeta, de abajo; y casi nada más.
vec3 alumbrada(vec3 piel, vec3 n, vec3 d, vec3 haciaSol, vec3 haciaPlaneta, vec3 luzSol, vec3 dePlaneta, float lustre)
{
    float da = max(dot(n, haciaSol), 0.0);
    vec3 h = normalize(haciaSol - d);
    return piel * (luzSol * da + dePlaneta * (0.50 + 0.50 * dot(n, haciaPlaneta)) + vec3(0.012, 0.013, 0.022) + luzSol * 0.055 * max(dot(n, -d), 0.0)) + luzSol * pow(max(dot(n, h), 0.0), 40.0) * lustre * step(0.0, da) + dePlaneta * pow(1.0 - max(dot(n, -d), 0.0), 4.0) * lustre * 0.8;
}
float raya(float x, float medio, float px) { return clamp((medio - abs(x)) / px + 0.5, 0.0, 1.0) * min(1.0, 2.0 * medio / px); }
vec3 brillo(vec2 d, float r, vec3 c) { float q = dot(d, d) / (r * r); return c * (exp(-q * 5.0) * 1.5 + 0.22 * exp(-q * 0.75)); }
vec2 en_pantalla(vec3 p) { return vec2(medida.x * 0.5 + lejos * p.x / p.z, horizonte + lejos * (torre - p.y) / p.z); }

// ── Las piezas de volumen: su color, y si el rayo las toca ──
struct Luces { vec3 haciaSol, haciaPlaneta, sol, planeta; float noche; };

vec4 lasAlas(vec3 ojo, vec3 d, Luces z)
{
    mat3 m = marco(normalize(vec3(0.10, 0.62, -0.78)), vec3(-0.10, 1.0, 0.0));
    vec3 o = (ojo - ALAS) * m, r = d * m;
    vec3 inv = 1.0 / r, a = (-vec3(178.0, 38.0, 4.0) - o) * inv, bb = (vec3(178.0, 38.0, 4.0) - o) * inv, mn = min(a, bb), mx = max(a, bb);
    float cerca = max(max(mn.x, mn.y), mn.z), fin = min(min(mx.x, mx.y), mx.z);
    if (fin <= max(cerca, 0.0)) return vec4(0);
    vec2 f = busca(1, o, r, max(cerca, 1.0), fin);
    if (f.x <= 0.0) return vec4(0);
    vec3 p = o + r * f.x, nn = m * cara(1, p, 0.05), s;
    if (f.y == 4.0) {
        float pxm = f.x / lejos * grano;
        vec2 q = vec2(abs(p.x) - 86.0, abs(p.y) - 19.5);
        float cuadro = max(raya(fract(q.x / 13.0) * 13.0 - 6.5, 0.34, pxm), raya(fract(q.y / 7.5) * 7.5 - 3.75, 0.30, pxm)), hoja = max(raya(abs(q.x) - 77.2, 1.0, pxm), raya(abs(q.y) - 14.4, 0.8, pxm));
        float celda = azar(floor(vec2(q.x / 13.0, q.y / 7.5)) + floor(sign(p.xy)) * 9.0);
        vec3 piel = mix(vec3(0.020, 0.030, 0.095), vec3(0.055, 0.040, 0.130), celda);
        piel = mix(piel, vec3(0.52, 0.42, 0.26), max(cuadro * 0.55, hoja));
        // De este lado se ven las celdas; el cielo se refleja en ellas.
        s = alumbrada(piel, nn, d, z.haciaSol, z.haciaPlaneta, z.sol, z.planeta, 0.10);
        vec3 rr = reflect(d, nn);
        s += (z.sol * (0.10 * pow(max(dot(rr, z.haciaSol), 0.0), 6.0) + 0.9 * pow(max(dot(rr, z.haciaSol), 0.0), 90.0)) + z.planeta * 0.16 * smoothstep(-0.1, 0.7, dot(rr, z.haciaPlaneta))) * (0.75 + 0.5 * celda) * (1.0 - hoja);
        // A contraluz, la película se ve de cobre: el sol pasa por las rendijas entre celda y celda.
        float contra = smoothstep(0.0, 0.6, -dot(nn, z.haciaSol)), rendija = max(raya(fract(q.x / 6.5) * 6.5 - 3.25, 0.22, pxm), raya(fract(q.y / 3.75) * 3.75 - 1.875, 0.16, pxm));
        s += z.sol * contra * (1.0 - hoja) * (mix(vec3(0.105, 0.046, 0.030), vec3(0.150, 0.066, 0.034), celda) * (1.0 - 0.75 * cuadro) + vec3(0.62, 0.34, 0.13) * rendija * (1.0 - cuadro) * 0.55);
    } else s = alumbrada(vec3(0.46, 0.45, 0.43), nn, d, z.haciaSol, z.haciaPlaneta, z.sol, z.planeta, 0.12);
    return vec4(s + vec3(0.010, 0.012, 0.024) * z.noche, 1.0);
}

vec4 laRueda(vec3 ojo, vec3 d, Luces z)
{
    mat3 m = marco(normalize(vec3(-0.42, 0.40, -0.82)), vec3(0.12, 1.0, 0.0));
    vec3 o = (ojo - RUEDA) * m, r = d * m;
    float R = AROMAYOR + 18.0, bq = dot(o, r), k = bq * bq - dot(o, o) + R * R;
    if (k <= 0.0) return vec4(0);
    vec2 f = busca(0, o, r, max(-bq - sqrt(k), 1.0), -bq + sqrt(k));
    if (f.x <= 0.0) return vec4(0);
    vec3 p = o + r * f.x, nl = cara(0, p, 0.12), nn = m * nl;
    float pxm = f.x / lejos * grano, an = atan(p.y, p.x), largo = an * AROMAYOR, rr = length(p.xy);
    vec3 piel = vec3(0.60, 0.60, 0.61);
    float foco = 0.0;
    vec3 tono = vec3(1.0, 0.80, 0.52);
    if (f.y == 1.0) {
        float tramo = floor(an * 24.0 / (2.0 * PI)), placa = azar(vec2(tramo, floor((atan(p.z, rr - AROMAYOR) + PI) * 1.27)));
        piel *= 0.80 + 0.30 * placa;
        piel = mix(piel, vec3(0.095, 0.40, 0.31), step(0.80, azar(vec2(tramo, 4.0))) * step(abs(p.z), 9.0) * 0.8);
        piel *= 1.0 - 0.45 * raya(fract(largo / 5.6) * 5.6 - 2.8, 0.18, pxm);
        // Las ventanas: dos hileras por fuera y dos por el costado.
        vec2 w = abs(nl.z) > 0.7 ? vec2(largo / 3.3, (rr - AROMAYOR) / 5.2) : vec2(largo / 3.3, p.z / 5.2);
        vec2 q = fract(w) - 0.5;
        float hay = step(abs(w.y), 1.0) * step(0.34, azar(floor(w) + 3.0)) * step(0.28, azar(vec2(tramo, 9.0)));
        foco = hay * smoothstep(0.42 + pxm * 0.10, 0.30, abs(q.x)) * smoothstep(0.30 + pxm * 0.10, 0.16, abs(q.y));
        tono = mix(tono, vec3(0.62, 0.86, 1.0), step(0.82, azar(floor(w) + 8.0)));
        foco *= 0.45 + 0.75 * azar(floor(w) + 5.0);
    } else if (f.y == 2.0) piel *= 0.78 + 0.3 * step(0.5, fract(rr / 14.0));
    else {
        piel *= 0.72 + 0.35 * azar(vec2(floor(atan(p.y, p.x) * 2.6), floor(p.z / 6.0)));
        foco = smoothstep(0.34, 0.20, abs(fract(atan(p.y, p.x) * 3.2) - 0.5)) * smoothstep(1.1, 0.7, abs(p.z - 10.0));
    }
    vec3 s = alumbrada(piel, nn, d, z.haciaSol, z.haciaPlaneta, z.sol, z.planeta, 0.10);
    return vec4(mix(s, vec3(0.03, 0.04, 0.05), foco * 0.7) + tono * foco * mix(0.22, 1.05, z.noche), 1.0);
}

vec4 loDeEncima(vec3 ojo, vec3 d, Luces z)
{
    vec3 inv = 1.0 / d, a = (vec3(-74.0, 0.0, 262.0) - ojo) * inv, bb = (vec3(204.0, 25.0, 292.0) - ojo) * inv, mn = min(a, bb), mx = max(a, bb);
    float cerca = max(max(mn.x, mn.y), mn.z), fin = min(min(mx.x, mx.y), mx.z);
    if (fin <= max(cerca, 0.0)) return vec4(0);
    vec2 f = busca(2, ojo, d, max(cerca, 1.0), fin);
    if (f.x <= 0.0) return vec4(0);
    vec3 p = ojo + d * f.x, nn = cara(2, p, 0.03);
    float x = p.x - 32.0 * round(p.x / 32.0), pantallita = 0.0;
    vec3 piel = vec3(0.30, 0.31, 0.33);
    if (f.y == 7.0) piel = vec3(0.10);
    else if (f.y == 8.0) piel = mix(vec3(0.66, 0.66, 0.64), vec3(0.72, 0.30, 0.05), step(abs(abs(abs(x) - 8.0) - 2.2), 0.5));
    else if (f.y == 9.0) {
        piel = vec3(0.095, 0.36, 0.28) * (0.8 + 0.3 * step(0.0, x - 6.4));
        pantallita = smoothstep(1.25, 1.10, abs(x - 5.2)) * smoothstep(0.75, 0.60, abs(p.y - 2.5)) * step(nn.z, -0.7);
    } else if (f.y == 10.0) piel = mix(vec3(0.70, 0.70, 0.69), vec3(0.76, 0.42, 0.05), step(0.80, fract(length(p - vec3(-58.0, 22.0, 276.0)) / 6.6)));
    else if (f.y == 11.0) piel = vec3(0.14, 0.145, 0.16);
    vec3 s = alumbrada(piel, nn, d, z.haciaSol, z.haciaPlaneta, z.sol, z.planeta, f.y >= 8.0 ? 0.20 : 0.08);
    s += piel * vec3(1.0, 0.83, 0.58) * z.noche * (0.10 + 0.60 * max(dot(nn, normalize(vec3(0.4, 0.7, -0.6))), 0.0)) * exp(-max(p.y - 3.0, 0.0) * 0.045);
    if (f.y == 7.0) s += vec3(1.0, 0.86, 0.62) * smoothstep(0.25, -0.5, nn.y) * z.noche * 2.2;
    return vec4(mix(s, vec3(0.10, 0.75, 0.70) * (0.35 + 0.65 * step(0.45, fract(p.y * 2.4))) * mix(0.5, 1.0, z.noche), pantallita), 1.0);
}

vec3 haciaDonde(vec2 px) { return normalize(vec3((px.x - medida.x * 0.5) / lejos, (horizonte - px.y) / lejos, 1.0)); }

// Una pieza encima de lo que ya hay. Cada punto, con cuatro rayos: así sus orillas salen lisas.
vec3 pon(vec3 c, int cual, vec2 px, vec3 ojo, Luces z)
{
    vec4 s = vec4(0);
    for (int i = 0; i < 4; ++i) {
        vec3 d = haciaDonde(px + grano * (i == 0 ? vec2(-0.125, -0.375) : i == 1 ? vec2(0.375, -0.125) : i == 2 ? vec2(0.125, 0.375) : vec2(-0.375, 0.125)));
        s += cual == 0 ? laRueda(ojo, d, z) : cual == 1 ? lasAlas(ojo, d, z) : loDeEncima(ojo, d, z);
    }
    s *= 0.25;
    return c * (1.0 - s.a) + s.rgb;
}

void main()
{
    vec2 px = qt_TexCoord0 * medida;
    vec3 d = haciaDonde(px);
    float cl = cos(LADEO), sl = sin(LADEO), e = radians(sol + 1.05 * max(sol - 6.0, 0.0));      // a mediodía queda arriba y un poco atrás de nosotros
    vec3 n = vec3(0.0, -sin(BAJO + ORILLA), cos(BAJO + ORILLA));        // hacia su centro
    n = normalize(vec3(n.x * cl - n.y * sl, n.x * sl + n.y * cl, n.z));
    // El sol: «sol» grados por encima de la orilla del planeta, hacia el rumbo que lleva.
    vec3 frente = normalize(vec3(sin(rumbo), 0.0, cos(rumbo)));
    vec3 lado = normalize(cross(n, frente)), hacia = cross(lado, n);    // perpendicular a n, por ese rumbo
    // Dónde corta la orilla ese rumbo.
    vec3 haciaSol = normalize(n * cos(ORILLA + e) + hacia * sin(ORILLA + e));

    float D = 1.0 / sin(ORILLA), b = dot(d, n) * D, det = b * b - D * D + 1.0;
    vec3 c;
    float tapa;
    if (det > 0.0 && b > 0.0) {
        float raiz = sqrt(det), t = b - raiz;
        vec3 q = d * t - n * D;
        float mira = raiz;                       // el coseno de cómo la vemos: 1 de frente, 0 en la orilla
        float ancho = t / lejos * grano, fino = ancho / max(mira, 0.05), pxT = mix(ancho, fino, 0.55);
        float cg = cos(giro), sg = sin(giro);
        vec3 v = vec3(q.x, q.y * cg - q.z * sg, q.y * sg + q.z * cg);
        float muS = dot(q, haciaSol), dia = smoothstep(-0.075, 0.24, muS);

        // Tierra y mar.
        vec3 w = v * 2.1 + 11.0;
        vec3 tuerce = vec3(capas(w, 4, pxT * 2.1), capas(w + 5.2, 4, pxT * 2.1), capas(w + 9.7, 4, pxT * 2.1)) - 0.5;
        float h = capas(v * 4.2 + tuerce * 1.7 + 99.5, 9, pxT * 4.2);        // con esta semilla, a toda hora hay mar y tierra a la vista
        float costa = 0.500, tierra = smoothstep(costa - 0.002, costa + 0.004, h);
        float seco = capas(v * 5.0 + tuerce * 2.0 + 21.0, 6, pxT * 5.0), rugoso = capas(v * 24.0 + 3.0, 6, pxT * 24.0);
        vec3 mar = mix(vec3(0.0055, 0.022, 0.062), vec3(0.018, 0.115, 0.140), smoothstep(costa - 0.045, costa, h));
        vec3 suelo = mix(vec3(0.036, 0.080, 0.030), vec3(0.270, 0.170, 0.085), smoothstep(0.42, 0.62, seco));
        suelo = mix(suelo, vec3(0.120, 0.085, 0.060), smoothstep(0.575, 0.66, h));
        // Las sierras: su lado de sol y su lado de sombra.
        float sierra = 1.0 - abs(capas(v * 15.0 + tuerce * 5.0 + 13.0, 7, pxT * 15.0) - 0.5) * 5.0;
        suelo = mix(suelo, vec3(0.105, 0.078, 0.058), smoothstep(0.35, 0.95, sierra) * 0.75);
        suelo *= 0.42 + 1.20 * rugoso + 0.30 * smoothstep(0.6, 1.0, sierra);
        vec3 piel = mix(mar, suelo, tierra);

        // Las nubes, con su sombra en el suelo.
        vec3 nq = v * 7.0 + tuerce * 3.4;
        float cubre = capas(v * 2.6 + 31.0, 3, pxT * 2.6);
        float masa = capas(nq + 1.4 * (capas(nq * 0.7 + 17.0, 4, pxT * 5.0) - 0.5), 8, pxT * 7.0);
        float umbral = mix(0.66, 0.485, smoothstep(0.36, 0.70, cubre));
        float nube = smoothstep(umbral, umbral + 0.15, masa);
        nube *= 0.72 + 0.56 * smoothstep(0.34, 0.62, capas(v * 34.0 + tuerce * 9.0, 5, pxT * 34.0));
        float borrego = smoothstep(0.55, 0.68, capas(v * 74.0 + tuerce * 6.0 + 5.0, 5, pxT * 74.0)) * smoothstep(umbral - 0.17, umbral + 0.02, masa) * 0.9;
        nube = clamp(max(nube, borrego), 0.0, 1.0);
        vec3 vs = vec3(haciaSol.x, haciaSol.y * cg - haciaSol.z * sg, haciaSol.y * sg + haciaSol.z * cg);
        vec3 corre = (vs - v * dot(vs, v)) * 0.010 / max(muS, 0.18);
        float sombra = smoothstep(umbral, umbral + 0.22, capas(nq + corre * 7.0 + 1.4 * (capas((nq + corre * 7.0) * 0.7 + 17.0, 4, pxT * 5.0) - 0.5), 6, pxT * 7.0));
        // El relieve de las nubes: más claras del lado del sol.
        float relieve = clamp((masa - capas(nq + corre * 5.0 + 1.4 * (capas((nq + corre * 5.0) * 0.7 + 17.0, 4, pxT * 5.0) - 0.5), 7, pxT * 7.0)) * 7.0, -1.0, 1.0);

        vec3 luzSol = mix(vec3(1.0, 0.36, 0.12), vec3(1.0, 0.96, 0.90), smoothstep(-0.02, 0.26, muS)) * dia * (0.22 + 0.72 * max(muS, 0.0));
        c = piel * luzSol * 2.1 * (1.0 - 0.62 * sombra * (1.0 - nube));
        // El sol en el mar.
        vec3 medio = normalize(haciaSol - d);
        float espejo = pow(max(dot(q, medio), 0.0), 190.0) * 1.5 + pow(max(dot(q, medio), 0.0), 26.0) * 0.16;
        c += vec3(1.0, 0.86, 0.66) * espejo * dia * (1.0 - tierra) * (1.0 - nube) * (0.65 + 0.7 * ruido(v * 260.0));
        vec3 deNube = vec3(0.86, 0.90, 0.96) * luzSol * (0.90 + 0.46 * relieve) * (0.80 + 0.34 * smoothstep(0.35, 0.65, capas(v * 52.0 + tuerce * 8.0 + 3.0, 5, pxT * 52.0))) + vec3(0.016, 0.024, 0.045) * dia;
        c = mix(c, deNube, nube * 0.94);

        // De noche, las ciudades: racimos en la costa, y las carreteras que las unen.
        float noche = smoothstep(0.02, -0.12, muS);
        if (noche > 0.0) {
            float gente = smoothstep(0.42, 0.66, capas(v * 9.0 + 105.0, 4, pxT * 9.0)) * (0.35 + 0.65 * smoothstep(costa + 0.075, costa, h));
            float racimo = smoothstep(0.56, 0.80, capas(v * 38.0 + 13.0, 5, pxT * 38.0));
            float r1 = abs(ruido(v * 30.0 + 2.0) - 0.5) * 2.0, r2 = abs(ruido(v * 64.0 + 8.0) - 0.5) * 2.0;
            float grueso = 0.030 + 26.0 * pxT;
            float via = (smoothstep(grueso, 0.0, r1) * 0.8 + smoothstep(grueso * 1.6, 0.0, r2) * 0.45) * min(1.0, 0.030 / (pxT * 22.0) + 0.25);
            float foquitos = mix(1.0, 0.25 + 2.6 * pow(ruido(v * 900.0), 3.0), smoothstep(0.0016, 0.0004, pxT));
            float luces = (racimo * 1.7 + via * 0.55 + 0.05) * gente * tierra * foquitos;
            c += vec3(1.0, 0.62, 0.26) * luces * noche * (1.0 - 0.72 * nube) * 1.7 + vec3(1.0, 0.86, 0.62) * pow(luces, 2.6) * noche * (1.0 - nube) * 0.35;
            c += vec3(0.010, 0.014, 0.030) * (0.35 + 1.9 * nube) * noche;          // la luna y las estrellas, en las nubes
        }

        // El aire: más, mientras más de lado se mira.
        float espesor = 1.0 - exp(-0.034 / (mira + 0.030));
        vec3 aire = mix(vec3(1.00, 0.36, 0.13), vec3(0.24, 0.50, 1.0), smoothstep(-0.05, 0.20, muS)) * smoothstep(-0.16, 0.26, muS);
        c = mix(c, aire * 0.92, espesor * smoothstep(-0.16, 0.05, muS) * 0.95);
        c += vec3(0.020, 0.040, 0.075) * espesor * (1.0 - dia);
        tapa = 1.0;
    } else {
        c = cielo(d);
        float tapaLuna;
        vec3 l = luna(d, normalize(haciaSol * 0.55 + vec3(0.62, 0.30, -0.60)), tapaLuna);
        c = mix(c, l, tapaLuna);
        // La orilla del planeta: el aire visto de canto.
        float m = sqrt(max(D * D - b * b, 0.0)), a = max(m - 1.0, 0.0);
        vec3 u = normalize(d * b - n * D);
        float mu = dot(u, haciaSol), alumbra = smoothstep(-0.24, 0.16, mu);
        float bajo = exp(-a / 0.0021), medioA = exp(-a / 0.0052), alto = exp(-a / 0.0125);
        vec3 deDia = vec3(0.60, 0.82, 1.0) * bajo * 0.95 + vec3(0.17, 0.46, 1.0) * medioA * 0.80 + vec3(0.05, 0.18, 0.70) * alto * 0.26;
        // Al salir y al meterse el sol, por capas: rojo pegado al suelo, oro encima y azul hasta arriba.
        float junto = pow(max(dot(normalize(d - n * dot(d, n)), normalize(haciaSol - n * dot(haciaSol, n))), 0.0), 3.0);
        vec3 deOcaso = vec3(1.0, 0.22, 0.03) * exp(-a / 0.0017) * 1.25 + vec3(1.0, 0.50, 0.10) * exp(-pow((a - 0.0030) / 0.0021, 2.0)) * 0.95 + vec3(0.90, 0.72, 0.42) * exp(-pow((a - 0.0066) / 0.0024, 2.0)) * 0.26
                     + vec3(0.08, 0.30, 0.95) * exp(-pow((a - 0.0135) / 0.0064, 2.0)) * 0.42 + vec3(0.05, 0.14, 0.60) * alto * 0.16;
        deOcaso *= 0.16 + 1.10 * junto;
        c += mix(deOcaso, deDia, smoothstep(0.02, 0.34, mu)) * alumbra;
        c += vec3(0.10, 0.20, 0.16) * exp(-pow((a - 0.0135) / 0.0024, 2.0)) * 0.32 * (1.0 - alumbra) + vec3(0.03, 0.07, 0.16) * medioA * (1.0 - alumbra);
        // El sol.
        float an = acos(clamp(dot(d, haciaSol), -1.0, 1.0));
        vec3 r = d - haciaSol;
        float seVe = smoothstep(-1.2, 0.6, sol);
        vec2 s = vec2(dot(r, normalize(cross(vec3(0, 1, 0), haciaSol))), r.y);
        float picos = 0.0;
        for (int k = 0; k < 3; ++k) { float g = float(k) * PI / 3.0 + 0.26; vec2 z = vec2(s.x * cos(g) + s.y * sin(g), -s.x * sin(g) + s.y * cos(g)); picos += exp(-abs(z.y) * lejos * 0.55) * exp(-abs(z.x) * 11.0); }
        c += vec3(1.0, 0.88, 0.70) * (smoothstep(0.0135, 0.0105, an) * 6.0 + 1.1 * exp(-an * 40.0) + 0.10 * exp(-an * 9.0) + picos * 0.22) * seVe;
    }

    // ── La estación, encima ──
    vec3 ojo = vec3(0.0, torre, 0.0);
    float diaP = smoothstep(-8.0, 22.0, sol), noche = smoothstep(11.0, -3.0, sol);
    vec3 luzSol = segun(sol, vec3(0), vec3(0), vec3(1.15, 0.52, 0.24), vec3(1.50, 1.14, 0.80), vec3(1.55, 1.48, 1.38));
    vec3 dePlaneta = mix(vec3(0.012, 0.018, 0.036), vec3(0.20, 0.30, 0.46), diaP);
    Luces z = Luces(haciaSol, n, luzSol, dePlaneta, noche);

    c = pon(c, 1, px, ojo, z);
    for (float g = 0.0; g < 2.0; ++g) c += brillo(px - en_pantalla(ALAS + marco(normalize(vec3(0.10, 0.62, -0.78)), vec3(-0.10, 1.0, 0.0)) * vec3(176.0 * g, 0.0, -3.0)), 2.2, vec3(1.0, 0.14, 0.08)) * mix(0.35, 1.0, noche);

    c = pon(c, 0, px, ojo, z);

    // El muelle: por donde llegan y salen las naves de las cabinas.
    if (d.y < 0.0) {
        float t = torre / -d.y;
        vec2 p = d.xz * t;
        float ancho = p.y / lejos * grano, hondo = p.y * p.y / (lejos * torre) * grano;
        float dentro = step(p.y, 2.0 * muelle.w) * clamp((muelle.w - p.y) / hondo + 0.5, 0.0, 1.0) * clamp((p.x - IZQUIERDA) / ancho + 0.5, 0.0, 1.0);
        if (dentro > 0.0) {
            vec3 q3 = vec3(p * 0.11, 3.0);
            vec2 losa = floor(p / vec2(8.0, 7.6)), junta = abs(fract(p / vec2(8.0, 7.6)) - 0.5) * vec2(8.0, 7.6);
            vec3 piel = vec3(0.225, 0.235, 0.250) * (0.80 + 0.34 * azar(losa)) * (0.80 + 0.40 * capas(q3, 5, 0.01));
            piel = mix(piel, vec3(0.115, 0.260, 0.215), step(0.90, azar(losa + 5.0)) * 0.75);
            float hueco = max(raya(4.0 - junta.x, 0.10, ancho), raya(3.8 - junta.y, 0.10, hondo));
            piel *= 1.0 - 0.60 * hueco;
            vec2 remache = abs(junta - vec2(3.3, 3.2));
            piel *= 1.0 + 0.35 * smoothstep(0.34, 0.12, length(remache)) * smoothstep(0.6, 0.2, hondo);
            // Lo pintado: el lugar de cada nave, con su cruz, y la orilla con franjas.
            float i = clamp(round((p.x - muelle.x) / muelle.y), 0.0, 5.0);
            vec2 g = p - vec2(muelle.x + muelle.y * i, muelle.z);
            float rg = length(g), ag = atan(g.x, g.y);
            float pinta = max(raya(rg - 14.2, 0.34, mix(ancho, hondo, abs(g.y) / max(rg, 0.1))), raya(rg - 12.9, 0.16, mix(ancho, hondo, abs(g.y) / max(rg, 0.1))) * step(0.35, fract(ag * 24.0 / (2.0 * PI))));
            pinta = max(pinta, raya(g.x, 0.26, ancho) * step(14.2, abs(g.y)) * step(abs(g.y), 47.0));
            piel = mix(piel, vec3(0.74, 0.75, 0.73), pinta * (0.62 + 0.3 * ruido(p * 1.7)));
            float orilla = step(muelle.w - 3.6, p.y) + step(p.x, IZQUIERDA + 3.6);
            piel = mix(piel, mix(vec3(0.75, 0.50, 0.06), vec3(0.05), smoothstep(0.48, 0.52, abs(fract((p.x + p.y) / 5.2) - 0.5) * 2.0)), min(orilla, 1.0) * 0.9);
            piel *= 1.0 - 0.35 * smoothstep(0.55, 0.80, capas(vec3(p * vec2(0.09, 0.035), 8.0), 5, 0.01));       // lo que han quemado los motores
            // La luz: el sol y, de noche, las lámparas de los postes.
            vec3 nn = normalize(vec3((azar(losa + 1.0) - 0.5) * 0.03, 1.0, (azar(losa + 2.0) - 0.5) * 0.03));
            vec3 s = alumbrada(piel, nn, d, haciaSol, n, luzSol, dePlaneta, 0.05 * (0.4 + azar(losa + 6.0)));
            float lampara = 0.0;
            for (float k = 0.0; k < 7.0; ++k) { vec2 l = p - vec2(32.0 * k, 264.0); lampara += exp(-dot(l, l) / 420.0) + 0.16 * exp(-dot(l, l) / 3600.0); }
            s += piel * vec3(1.0, 0.83, 0.58) * lampara * 1.25 * noche;
            c = mix(c, s, dentro);
        }
        // Las luces de la orilla: cian.
        for (float k = 0.0; k < 30.0; ++k) {
            vec2 q = en_pantalla(vec3(IZQUIERDA + 2.0 + 16.0 * k, 0.4, muelle.w - 1.0));
            c += brillo(px - q, 1.9, vec3(0.16, 0.80, 1.0)) * mix(0.18, 1.0, noche);
        }
    }
    {
        // Lo que sobresale.
        c = pon(c, 2, px, ojo, z);
        for (float k = 0.0; k < 7.0; ++k) c += brillo((px - en_pantalla(vec3(32.0 * k, 13.6, 283.0))) * vec2(0.62, 1.0), 5.0, vec3(1.0, 0.84, 0.60)) * noche * 0.8;
    }

    c = c * (1.0 + 0.10 * c) / (0.92 + 0.42 * c);
    c = pow(max(c, 0.0), vec3(1.0 / 1.75));
    c += (azar(px + 0.37) - 0.5) / 160.0;
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
