#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    El oído de la máquina: la forma. Un oído interno de verdad —el caracol de dos vueltas y media, el
    vestíbulo y los tres canales, cada uno en su plano— con sus cables de audio enchufados.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "oido.glsl"
layout(location = 0) in vec4 qt_Vertex;
layout(location = 1) in vec2 qt_MultiTexCoord0;
layout(location = 0) out vec2 uv;
layout(location = 1) out vec3 normal;
layout(location = 2) out vec3 mira;

const vec3 VESTIBULO = vec3(0.98, -0.50, 0.02);

mat3 voltea(vec3 g) {
    float a = cos(g.x), b = sin(g.x), c = cos(g.y), d = sin(g.y), e = cos(g.z), f = sin(g.z);
    return mat3(1, 0, 0, 0, c, d, 0, -d, c) * mat3(a, 0, -b, 0, 1, 0, b, 0, a) * mat3(e, f, 0, -f, e, 0, 0, 0, 1);
}

// ── El caracol: una espiral que mengua y sube, con las vueltas pegadas ──
float mengua(float s) { return pow(MENGUA, VUELTAS * s); }
vec3 eje(float s) {
    // Antes de la primera vuelta sale derecho del vestíbulo.
    float d = min(s, 0.0) * TAU * VUELTAS;
    s = max(s, 0.0);
    float k = mengua(s), a = TAU * VUELTAS * s;
    return vec3(cos(a) * k, sin(a) * k + d, 1.02 * (1.0 - k) - 0.30 - d * 0.45);
}
float grueso(float s) { return mengua(max(s, 0.0)) * (1.0 - MENGUA) / (1.0 + MENGUA); }

vec3 caracol(vec2 q) {
    float s = mix(-0.026, 1.0, q.x), f = q.y * TAU, a = TAU * VUELTAS * max(s, 0.0);
    float r = grueso(s) * sqrt(clamp((1.0 - s) / 0.05, 0.0, 1.0)) * (1.0 + 0.16 * exp(-(s + 0.026) * 34.0));
    // Las costillas de una concha, y una respiración que la recorre.
    r *= 1.0 + 0.020 * sin(s * 300.0) + 0.022 * sin(s * 26.0 - reloj * 0.9);
    return eje(s) + r * (cos(f) * vec3(cos(a), sin(a), 0.0) + sin(f) * vec3(0.0, 0.0, 0.94));
}

// La onda que viaja por la membrana: los graves llegan hasta la punta, los agudos se quedan en la entrada.
float onda(float s) {
    float h = 0.0;
    for (int i = 0; i < 3; ++i) {
        float t = reloj * (0.23 + 0.05 * float(i)) + float(i) * 0.37;
        float llega = 0.22 + 0.68 * fract(sin(floor(t) * 91.7 + float(i) * 13.1) * 437.5);
        float va = fract(t) * 1.25;
        h += exp(-pow((s - va * llega) / 0.055, 2.0)) * smoothstep(1.25, 0.8, va) * sin(s * 210.0 - reloj * 7.0);
    }
    return h;
}

vec3 membrana(vec2 q) {
    float s = mix(-0.012, 0.985, q.x), a = TAU * VUELTAS * max(s, 0.0), r = grueso(s);
    vec3 fuera = vec3(cos(a), sin(a), 0.0);
    float v = q.y * 2.0 - 1.0;
    return eje(s) + fuera * v * r * 0.80 + vec3(0.0, 0.0, 1.0) * r * (0.34 * onda(s) * (1.0 - v * v) - 0.05);
}

// Las fibras del nervio: de la membrana al eje del caracol, y de ahí para abajo.
vec3 fibras(vec2 q) {
    float s = q.x * 0.97, v = q.y;
    vec3 de = membrana(vec2(q.x, 0.12)), a = vec3(0.0, 0.0, de.z - 0.10);
    vec3 b = vec3(0.045 * cos(s * 40.0), 0.045 * sin(s * 40.0), -1.15);
    return v < 0.5 ? mix(de, a + 0.05 * normalize(de), smoothstep(0.0, 1.0, v * 2.0)) : mix(a + 0.05 * normalize(de), b, (v - 0.5) * 2.0);
}

vec3 vestibulo(vec2 q) {
    float a = q.x * TAU, b = (q.y - 0.5) * TAU * 0.5;
    vec3 n = vec3(cos(a) * cos(b), sin(b), sin(a) * cos(b));
    float bulto = 1.0 + 0.05 * sin(3.0 * a + 1.0) * cos(b) + 0.03 * sin(5.0 * b + reloj * 0.5) * cos(b);
    return VESTIBULO + n * vec3(0.40, 0.50, 0.37) * bulto;
}

vec3 canal(vec2 q) {
    vec3 sale = numero < 0.5 ? vec3(0.62, -0.62, 0.48) : numero < 1.5 ? vec3(-0.10, -0.92, -0.38) : vec3(0.86, -0.12, -0.49);
    vec3 lado = numero < 0.5 ? vec3(-0.35, 0.33, 0.88) : numero < 1.5 ? vec3(0.93, 0.05, -0.36) : vec3(0.17, 0.98, 0.06);
    sale = normalize(sale);
    lado = normalize(lado - sale * dot(lado, sale));
    vec3 arriba = cross(sale, lado);
    float ancho = numero < 0.5 ? 0.60 : numero < 1.5 ? 0.56 : 0.49;
    float f = mix(-2.45, 2.45, q.x);
    vec3 c = VESTIBULO + sale * (ancho + 0.10);
    vec3 fuera = sale * cos(f) + lado * sin(f);
    // Cada canal empieza en su ampolla, más gorda.
    float r = 0.078 * (1.0 + 0.95 * exp(-pow((q.x - 0.12) / 0.065, 2.0)) + 0.5 * exp(-(1.0 - q.x) * 16.0));
    float g = q.y * TAU;
    return c + fuera * (ancho + r * cos(g)) + arriba * r * sin(g);
}

// Un punto del arco de una pinza. Cada una gira en su propio plano, como un giroscopio.
vec3 arco(float n, float a, float afuera, float arriba) {
    a += n * TAU / 3.0 + 0.30 + 0.58 * sin(reloj * (0.050 + 0.011 * n) + n * 2.3);
    vec3 p = vec3(cos(a), sin(a), 0.0) * (1.86 + 0.15 * n + afuera) + vec3(0.0, 0.0, arriba);
    float t = 0.42 * sin(n * 2.1 + 0.6) + 0.10 * sin(reloj * 0.13 + n * 2.0);
    return vec3(p.x, p.y * cos(t) - p.z * sin(t), p.y * sin(t) + p.z * cos(t));
}

// Una pinza: un arco de vidrio de sección cuadrada, con sus cantos matados.
vec3 pinza(vec2 q) {
    float g = q.y * TAU;
    vec2 e = vec2(cos(g), sin(g));
    e = sign(e) * pow(abs(e), vec2(0.34));
    float punta = 1.0 - 0.42 * smoothstep(0.86, 1.0, abs(q.x * 2.0 - 1.0));
    float muesca = 1.0 - 0.22 * (smoothstep(0.30, 0.31, q.x) - smoothstep(0.40, 0.41, q.x)) - 0.22 * (smoothstep(0.60, 0.61, q.x) - smoothstep(0.70, 0.71, q.x));
    float a = (q.x - 0.5) * 1.42;
    return arco(numero, a, e.x * 0.105 * punta * muesca, e.y * 0.12 * punta);
}

// ── Las clavijas y sus cables ──
void enchufe(float n, out vec3 donde, out vec3 hacia) {
    float s = n < 0.5 ? 0.182 : n < 1.5 ? 0.236 : 0.292;
    float a = TAU * VUELTAS * s;
    hacia = normalize(vec3(cos(a), sin(a), n < 0.5 ? 0.32 : n < 1.5 ? -0.10 : 0.12));
    donde = eje(s) + hacia * grueso(s) * 0.74;
}
// El perfil de una clavija de un cuarto de pulgada: punta, cintura, anillo, manga y su mango.
float perfil(float z) {
    float r = 0.0;
    r = mix(r, 0.052, smoothstep(0.0, 0.030, z));
    r = mix(r, 0.034, smoothstep(0.050, 0.075, z));
    r = mix(r, 0.050, smoothstep(0.085, 0.095, z));
    r = mix(r, 0.044, smoothstep(0.150, 0.155, z));
    r = mix(r, 0.050, smoothstep(0.165, 0.170, z));
    r = mix(r, 0.090, smoothstep(0.330, 0.336, z));
    r = mix(r, 0.082, smoothstep(0.360, 0.366, z));
    r = mix(r, 0.100, smoothstep(0.380, 0.390, z));
    r = mix(r, 0.092, smoothstep(0.560, 0.660, z));
    r = mix(r, 0.040, smoothstep(0.690, 0.720, z));
    return mix(r, 0.030, smoothstep(0.80, 0.90, z));
}
vec3 clavija(vec2 q) {
    vec3 donde, z;
    enchufe(numero, donde, z);
    vec3 x = normalize(cross(z, vec3(0.13, 0.22, 0.97))), y = cross(z, x);
    float a = q.y * TAU, l = q.x * 0.92, r = perfil(l);
    r *= 1.0 + 0.035 * sin(a * 18.0) * smoothstep(0.39, 0.41, l) * smoothstep(0.56, 0.54, l);
    return donde + z * (l - 0.16) + (x * cos(a) + y * sin(a)) * r;
}

vec3 bezier(vec3 a, vec3 b, vec3 c, vec3 d, float t) {
    float s = 1.0 - t;
    return a * s * s * s + 3.0 * b * s * s * t + 3.0 * c * s * t * t + d * t * t * t;
}
vec3 hilo(float t, mat3 m) {
    vec3 donde, z;
    enchufe(numero, donde, z);
    vec3 a = m * (donde + z * 0.74), b = a + m * z * 1.15;
    vec2 orilla = vec2(lienzo.x / lienzo.y, 1.0) * 0.5 / tamano;
    vec3 d = numero < 0.5 ? vec3(-orilla.x * 1.12, orilla.y * 0.62, -0.6) : numero < 1.5 ? vec3(-orilla.x * 1.12, -orilla.y * 0.42, 0.9) : vec3(-orilla.x * 0.42, -orilla.y * 1.30, 0.5);
    d.xy -= (centro - 0.5) * vec2(orilla.x, -orilla.y) * 2.0;
    vec3 c = d + (numero < 0.5 ? vec3(1.5, 1.1, 0.3) : numero < 1.5 ? vec3(1.4, -1.6, 0.0) : vec3(-0.9, 1.0, 0.4));
    c.y += 0.16 * sin(reloj * 0.31 + numero * 2.1);
    b.xy += 0.05 * vec2(sin(reloj * 0.23 + numero), cos(reloj * 0.27 + numero));
    return bezier(a, b, c, d, t);
}
// Los hilos finos: salen de las pinzas y se pierden en la cámara.
vec3 fino(float t, mat3 m) {
    float n = numero - 3.0, s = sin(reloj * 0.12 + n * 2.0);
    vec2 orilla = vec2(lienzo.x / lienzo.y, 1.0) * 0.5 / tamano;
    // Nace en la punta de su pinza y sigue por donde iba el arco.
    vec3 a = m * arco(n, 0.70, 0.0, 0.0), z = normalize(m * arco(n, 0.71, 0.0, 0.0) - a);
    vec3 d = n < 0.5 ? vec3(-orilla.x * 0.30, orilla.y * 1.5, 1.0) : n < 1.5 ? vec3(-orilla.x * 0.75, -orilla.y * 1.5, -1.0) : vec3(orilla.x * 1.30, -orilla.y * 0.10, 0.5);
    vec3 c = n < 0.5 ? vec3(-orilla.x * 0.75, orilla.y * 0.65 + 0.2 * s, 0.4) : n < 1.5 ? vec3(-orilla.x * 0.95, -orilla.y * 0.30 + 0.2 * s, -1.2) : vec3(orilla.x * 0.60, -orilla.y * 1.45 + 0.2 * s, 0.6);
    return bezier(a, a + z * 1.5, c, d, t);
}
vec3 cable(vec2 q, mat3 m) {
    if (numero > 2.5) {
        vec3 p = fino(q.x, m), t = normalize(fino(q.x + 0.004, m) - p), x = normalize(cross(t, vec3(0.1, 0.2, 0.97))), y = cross(t, x);
        return p + (x * cos(q.y * TAU) + y * sin(q.y * TAU)) * 0.0095;
    }
    vec3 p = hilo(q.x, m), t = normalize(hilo(q.x + 0.004, m) - p);
    vec3 x = normalize(cross(t, vec3(0.1, 0.2, 0.97))), y = cross(t, x);
    float a = q.y * TAU;
    return p + (x * cos(a) + y * sin(a)) * 0.030;
}

vec3 forma(vec2 q, mat3 m) {
    if (pieza < 0.5) return m * caracol(q);
    if (pieza < 1.5) return m * membrana(q);
    if (pieza < 2.5) return m * fibras(q);
    if (pieza < 3.5) return m * vestibulo(q);
    if (pieza < 4.5) return m * canal(q);
    if (pieza < 5.5) return m * pinza(q);
    if (pieza < 6.5) return m * clavija(q);
    return cable(q, m);
}

void main() {
    uv = qt_MultiTexCoord0;
    mat3 m = voltea(giro);
    vec3 p = forma(uv, m);
    vec2 e = vec2(0.0016, 0.012);
    vec3 du = forma(uv + vec2(e.x, 0.0), m) - forma(uv - vec2(e.x, 0.0), m);
    vec3 dv = forma(uv + vec2(0.0, e.y), m) - forma(uv - vec2(0.0, e.y), m);
    normal = cross(du, dv);
    normal = dot(normal, normal) > 1e-14 ? normalize(normal) : vec3(0.0, 0.0, 1.0);
    // La cámara está a siete unidades: lo que se acerca crece.
    float lejos = 7.0 / (7.0 - p.z);
    mira = normalize(vec3(0.0, 0.0, 7.0) - p);
    vec2 donde = centro * lienzo + vec2(p.x, -p.y) * lejos * tamano * lienzo.y + puntero * vec2(-0.012, -0.010) * lienzo.y * (1.0 + p.z);
    gl_Position = qt_Matrix * vec4(donde, 0.0, 1.0);
}
