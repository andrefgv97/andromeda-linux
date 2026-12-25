#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    La grabadora de cinta: el tablero es una foto (modelos/grabadora.py). Aquí giran los carretes: se abren sus
    ventanas, por ellas se ve la cinta que se va pasando de uno al otro, y se mueven las agujas y el contador,
    que da la hora.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "comun.glsl"
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float foquitos;          // cuánto alumbran los medidores
    vec2 lienzo;
    vec4 cuarto;             // de qué color llega la luz del cuarto
    vec4 giran;              // cuánto ha girado cada carrete y hasta dónde llega su cinta, en metros
    vec4 agujas;             // las dos agujas (0 a 1), la luz roja y el giro del rodillo
    vec4 cifras;             // las cuatro ruedas del contador: el número que se va…
    vec4 siguen;             // …el que llega…
    vec4 ruedan;             // …y cuánto lleva de vuelta
    vec4 tramoI;             // la cinta del carrete a su guía, de punta a punta
    vec4 tramoD;
};
layout(binding = 1) uniform sampler2D tablero;
layout(binding = 2) uniform sampler2D vacio;
layout(binding = 3) uniform sampler2D lleno;
layout(binding = 4) uniform sampler2D focos;
layout(binding = 5) uniform sampler2D numeros;
layout(binding = 6) uniform sampler2D etiqueta;

// La misma cámara y las mismas medidas de modelos/grabadora.py. El tablero es el plano y = 0; se mira desde −y.
const vec3 OJO = vec3(0.085, -1.0, 0.135), MIRA = vec3(0.004, 0.0, 0.001);
const float ABRE = 0.34432761;                                                      // la tangente de medio ángulo: 38°
const float RADIO = 0.0890, CARA = -0.0205, CINTA = -0.0165, FONDO = -0.0124;
const vec2 SOL = vec2(0.72, -0.90);                                                 // cuánto se corre una sombra por cada metro de hondo
const float CONTADOR = 0.1185;

vec3 frente() { return normalize(MIRA - OJO); }
vec3 lado() { return normalize(cross(frente(), vec3(0.0, 0.0, 1.0))); }
vec2 enFoto(vec3 p) {
    vec3 d = p - OJO, a = frente(), u = lado(), v = cross(u, a);
    float z = dot(d, a);
    return vec2(0.5 + 0.5 * dot(d, u) / (z * ABRE), 0.5 - 0.5 * dot(d, v) / (z * ABRE) * 16.0 / 9.0);
}
vec2 gira(vec2 p, float a) { float c = cos(a), s = sin(a); return vec2(c * p.x - s * p.y, s * p.x + c * p.y); }

// Qué tan lejos queda la orilla de las tres ventanas del carrete, en metros; adentro es negativo.
float ventana(vec2 p) {
    float r = length(p), a = abs(mod(atan(p.y, p.x) + 1.0471976, 2.0943951) - 1.0471976);
    vec2 e = vec2(abs(r - 0.0595) - 0.0205, 0.0078 - r * sin(1.0471976 - a)) + 0.0075;
    return length(max(e, vec2(0.0))) + min(max(e.x, e.y), 0.0) - 0.0075;
}
float tramo(vec2 p, vec2 a, vec2 b) {
    vec2 q = p - a, l = b - a;
    return length(q - l * clamp(dot(q, l) / dot(l, l), 0.0, 1.0));
}
vec3 luz(sampler2D foto, vec2 f) { return estirada(texture(foto, f).rgb) * cuarto.rgb; }

void main() {
    vec2 f = cubre(qt_TexCoord0, lienzo);
    vec3 a = frente(), u = lado(), v = cross(u, a);
    vec3 r = a + ABRE * ((2.0 * f.x - 1.0) * u + (1.0 - 2.0 * f.y) * 9.0 / 16.0 * v);
    #define EN(hondo) (OJO + r * (((hondo) - OJO.y) / r.y)).xz
    float punto = length(fwidth(EN(0.0))) * 0.7;                                    // de qué tamaño es un punto aquí, en metros

    vec3 c = luz(tablero, f);

    // ── La cinta en el aire ── y su sombra sobre el aluminio
    vec2 p = EN(0.0) - SOL * 0.0162, q = EN(-0.0162);
    float s = min(tramo(p, tramoI.xy, tramoI.zw), tramo(p, tramoD.xy, tramoD.zw));
    c *= 1.0 - 0.34 * smoothstep(0.0048, 0.0, s);
    s = min(tramo(q, tramoI.xy, tramoI.zw), tramo(q, tramoD.xy, tramoD.zw));
    float hilo = smoothstep(0.00055 + punto, 0.00055, s) * step(0.0095, min(length(EN(-0.0235) - vec2(-0.2060, -0.0300)), length(EN(-0.0235) - vec2(0.2060, -0.0300))));
    c = mix(c, vec3(0.105, 0.052, 0.030) * cuarto.rgb * (1.0 + 2.2 * smoothstep(0.0004, 0.0, abs(s - 0.0002))), hilo);

    // ── Los carretes ──
    for (int i = 0; i < 2; i++) {
        vec2 centro = vec2(i == 0 ? -0.1120 : 0.1120, 0.0640);
        float vuelta = i == 0 ? giran.x : giran.y, rollo = i == 0 ? giran.z : giran.w;
        vec2 cara = EN(CARA) - centro;
        float rc = length(cara);
        float hay = smoothstep(RADIO, RADIO - 1.2 * punto, rc);
        vec2 g = gira(cara, -vuelta);
        float d = ventana(g);
        // Lo que se ve por la ventana: la cinta enrollada y, donde ya no hay, la cara de atrás.
        vec2 enCinta = EN(CINTA) - centro, enFondo = EN(FONDO) - centro;
        float rr = length(enCinta), rf = length(enFondo);
        vec3 adentro = luz(vacio, f);
        float pasa = smoothstep(0.0028, -0.0028, ventana(gira(enFondo - SOL * 0.0081, -vuelta)));
        float tapa = smoothstep(rollo - 0.0022, rollo + 0.0026, length(enFondo - SOL * 0.0041));
        adentro *= (0.30 + 0.70 * pasa * tapa) * (0.62 + 0.38 * smoothstep(0.0, 0.0065, rf - rollo));
        vec3 canto = vec3(0.060, 0.031, 0.019) * cuarto.rgb * 1.25;                   // el canto del rollo, de lado
        adentro = mix(adentro, canto, smoothstep(rollo + punto, rollo, rf));
        vec2 gc = gira(enCinta, -vuelta);
        float veta = 0.90 + 0.13 * ruido(gc * 210.0) + 0.07 * ruido(gc * 46.0 + 9.0);  // ninguna cinta queda enrollada perfecta
        float sol = smoothstep(0.0013, -0.0013, ventana(gira(enCinta - SOL * 0.0040, -vuelta)));
        vec3 enrollada = luz(lleno, f) * veta * (0.36 + 0.64 * sol);
        enrollada *= 1.0 + 0.55 * smoothstep(0.0009, 0.0, abs(rr - rollo + 0.0008));    // la última vuelta
        adentro = mix(adentro, enrollada, smoothstep(rollo + 0.5 * punto, rollo - 0.5 * punto, rr));

        // La cara de enfrente, con el filo de sus ventanas
        vec3 metal = luz(tablero, f);
        vec2 e = vec2(0.0004, 0.0);
        vec2 n = vec2(ventana(gira(cara + e.xy, -vuelta)) - d, ventana(gira(cara + e.yx, -vuelta)) - d) / e.x;
        float filo = smoothstep(0.0011, 0.0002, d) * step(0.0, d + punto);
        float mira = dot(normalize(n + 1e-5), normalize(vec2(-0.62, 0.78)));          // hacia la ventana del cuarto
        metal *= 1.0 + filo * (mira < 0.0 ? 0.9 * -mira : -0.45 * mira);
        // Rayitas que dejó el uso: giran con el carrete
        metal *= 1.0 - 0.10 * smoothstep(0.62, 0.95, ruido(g * 85.0)) + 0.05 * ruido(vec2(rc * 5200.0, atan(g.y, g.x) * 1.5));
        // La etiqueta
        vec4 papel = texture(etiqueta, 0.5 + g * vec2(1.0, -1.0) / 0.0680);
        vec2 b = enFoto(vec3(centro.x - 0.0168, CARA, centro.y + 0.0168));
        vec3 llega = luz(vacio, b) / 0.66;
        float hayPapel = papel.a * smoothstep(0.0178, 0.0178 + punto, rc) * step(rc, 0.0340);
        metal = mix(metal * (1.0 - 0.35 * smoothstep(0.0362, 0.0340, rc) * (1.0 - hayPapel)), deTinta(papel.rgb) * llega, hayPapel * step(0.0172, rc));

        vec3 todo = mix(metal, adentro, smoothstep(0.5 * punto, -0.5 * punto, d));
        c = mix(c, todo, hay);
    }

    // ── El rodillo ── tres puntitos que giran
    q = gira(EN(-0.0240) - vec2(0.0985, -0.0483), -agujas.w);
    float an = mod(atan(q.y, q.x), 2.0943951) - 1.0471976;
    float hoyo = length(vec2(length(q) - 0.0084, an * 0.0084));
    c *= 1.0 - 0.75 * smoothstep(0.0010 + punto, 0.0010, hoyo);

    // ── Los medidores ──
    vec3 alumbra = estirada(texture(focos, f).rgb) * foquitos;
    for (int i = 0; i < 2; i++) {
        vec2 centro = vec2(i == 0 ? -0.0980 : 0.0140, -0.1255);
        vec2 marco = abs(EN(-0.0060) - centro) - vec2(0.0490, 0.0290);
        float dentro = smoothstep(0.0, -0.0006, max(marco.x, marco.y));
        float g = radians(-47.0 + 94.0 * (i == 0 ? agujas.x : agujas.y));
        vec2 eje = vec2(0.0, -0.0409), rumbo = vec2(sin(g), cos(g));
        vec2 w = EN(0.0052) - centro - vec2(0.0007, -0.0017);
        float sombra = smoothstep(0.0012, 0.0, tramo(w, eje, eje + rumbo * 0.0557));
        w = EN(0.0030) - centro;
        float l = clamp(dot(w - eje, rumbo) / 0.0557, 0.0, 1.0);
        float aguja = smoothstep(mix(0.00062, 0.00022, l) + 0.8 * punto, mix(0.00062, 0.00022, l) - 0.2 * punto, tramo(w, eje, eje + rumbo * 0.0557));
        vec3 k = vec3((1.0 - 0.42 * sombra * dentro) * (1.0 - 0.94 * aguja * dentro));
        c *= k;
        alumbra *= k;
    }
    c += alumbra;

    // ── El contador ── cuatro ruedas con números
    q = EN(0.0020) - vec2(0.0, CONTADOR);
    vec2 orilla = abs(EN(-0.0010) - vec2(0.0, CONTADOR)) - vec2(0.0270, 0.0098);
    float caja = smoothstep(0.0, -0.0005, max(orilla.x, orilla.y));
    float x = q.x + 0.0252, cual = floor(x / 0.0126);
    int n = int(clamp(cual, 0.0, 3.0));
    float x0 = (float(n) + 0.5) * 0.0126 - 0.0252 + (n < 2 ? -0.0004 : 0.0004);
    float sube = asin(clamp(q.y / 0.0263, -0.95, 0.95)) / 0.62831853;               // en números, a lo largo de la rueda
    float va = ruedan[n] - sube, pieza = floor(va + 0.5);
    float num = pieza < 0.5 ? (pieza < -0.5 ? cifras[n] + 9.0 : cifras[n]) : (pieza < 1.5 ? siguen[n] : siguen[n] + 1.0);
    vec2 t = vec2((q.x - x0) / 0.0112 + 0.5, (mod(num, 10.0) + clamp(va - pieza + 0.5, 0.02, 0.98)) / 11.0);
    float tinta = textureGrad(numeros, t, dFdx(q) * 80.0, dFdy(q) * 5.0).r * step(abs(t.x - 0.5), 0.5);
    float curva = cos(sube * 1.35);
    vec3 rueda = mix(vec3(0.018), vec3(0.74, 0.71, 0.64), tinta) * (0.25 + 0.95 * curva * curva);
    rueda += 0.05 * smoothstep(0.35, 0.0, abs(sube - 0.22));
    rueda *= smoothstep(0.0062, 0.0054, abs(q.x - x0)) * 0.94 + 0.06;
    rueda *= 1.0 - 0.55 * smoothstep(-0.0036, 0.0, orilla.y + (q.y > 0.0 ? 0.0016 : -0.0020));
    c = mix(c, rueda * (cuarto.rgb * 1.25 + 0.020 * foquitos * vec3(1.0, 0.72, 0.42)), caja);

    // ── La luz de que está grabando ──
    vec2 h = (f - enFoto(vec3(0.2400, -0.0050, -0.1250))) * vec2(1.0, 9.0 / 16.0);
    float lejos = length(h) / 0.0046;
    c += agujas.z * (vec3(3.4, 0.24, 0.13) * exp(-lejos * lejos * 2.2) + vec3(0.42, 0.018, 0.010) * exp(-lejos * 0.62));

    // Grano, que los degradados del aluminio no hagan escalones
    c *= 1.0 + 0.012 * (azar(qt_TexCoord0 * lienzo) - 0.5);
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
