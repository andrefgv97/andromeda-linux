#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    El agujero negro, vivo: el mismo del fondo fijo y de la ventana de Agujero Negro, con su disco girando.

    La luz se dobla de verdad. A dónde llega cada rayo está en una tabla (agujero.py), así que aquí solo se
    pregunta tres veces en qué lugar atraviesa el disco: por delante, por encima (la joroba es la parte de
    atrás, que se asoma) y por abajo. El gas de adentro da la vuelta más rápido que el de afuera; para que no se
    enrede sin fin hay dos capas que se turnan. El cielo es el de «Andromeda cósmico», doblado también.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "comun.glsl"
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float reloj;
    vec2 lienzo;
    vec2 centro;         // dónde está, de 0 a 1
    float escala;        // cuánto mide el agujero, en alturas de la pantalla
    float altura;        // desde qué tan arriba del disco se ve, en radianes
    float ladeo;
    float brillo;
    vec2 corre;          // cuánto se corre el cielo
};
layout(binding = 1) uniform sampler2D rayos;
layout(binding = 2) uniform sampler2D gas;
layout(binding = 3) uniform sampler2D niebla;
layout(binding = 4) uniform sampler2D cielo;

const float PI = 3.14159265, TAU = 6.2831853;
const float LEJOS = 30.0, CRITICO = 2.60787415, TOPE = 40.0, DENTRO = 2.6, ORILLA = 13.0;
const float TURNO = 34.0;                       // segundos que dura cada capa de gas
const vec3 MEDIA = vec3(0.486, 0.477, 0.501);

// En qué columna de la tabla está un rayo que apunta a s radios del centro.
float columna(float s) {
    float w = s < CRITICO ? -pow(1.0 - s / CRITICO, 1.0 / 3.0) : pow((s - CRITICO) / (TOPE - CRITICO), 1.0 / 3.0);
    return clamp((w * 0.5 + 0.5) * 512.0 - 0.5, 0.0, 510.999);
}
float dato(ivec2 p) { vec2 t = texelFetch(rayos, p, 0).rg; return (t.x * 65280.0 + t.y * 255.0) / 65535.0; }

// 1/r cuando el rayo lleva recorrido el ángulo psi, y si va hacia adentro (+) o hacia afuera (−).
vec2 donde(float c, float psi) {
    float f = clamp(psi / (3.0 * PI) * 512.0 - 0.5, 0.0, 510.999);
    ivec2 i = ivec2(c, f);
    vec2 q = vec2(c, f) - vec2(i);
    float a = dato(i), b = dato(i + ivec2(1, 0)), d = dato(i + ivec2(0, 1)), e = dato(i + ivec2(1, 1));
    float arriba = mix(a, b, q.x), abajo = mix(d, e, q.x);
    return vec2(mix(arriba, abajo, q.y), abajo >= arriba ? 1.0 : -1.0);
}

vec3 colorDe(float t) {
    vec3 c = mix(vec3(0.05, 0.010, 0.10), vec3(0.34, 0.09, 0.80), smoothstep(0.0, 0.28, t));
    c = mix(c, vec3(1.0, 0.20, 0.52), smoothstep(0.22, 0.50, t));
    c = mix(c, vec3(1.0, 0.56, 0.42), smoothstep(0.46, 0.72, t));
    c = mix(c, vec3(1.0, 0.88, 0.80), smoothstep(0.68, 0.95, t));
    return mix(c, vec3(0.86, 0.94, 1.12), smoothstep(0.95, 1.50, t));
}

vec3 delGas(vec2 p, vec2 paso, float lod) {
    vec3 s = vec3(0.0);
    for (int i = 0; i < 4; i++) {
        vec2 q = p + paso * (float(i) - 1.5) * 0.25;
        s += textureLod(gas, vec2((fract(q.x) * 1024.0 + 16.0) / 1056.0, clamp(q.y, 0.0, 1.0)), lod).rgb;
    }
    return s * 0.25;
}

// El disco en un punto: cuánta luz da (rgb) y cuánta deja pasar (a).
vec4 disco(float r, float ang, float contra, vec2 dr, vec2 dang) {
    if (r < DENTRO || r > ORILLA) return vec4(0.0, 0.0, 0.0, 1.0);
    float k = pow(r / DENTRO, -1.5), giro = 2.3 * k, omega = k / 19.0;
    float f1 = fract(reloj / TURNO), f2 = fract(reloj / TURNO + 0.5);
    float n1 = floor(reloj / TURNO), n2 = floor(reloj / TURNO + 0.5);
    float t1 = (f1 - 0.5) * TURNO, t2 = (f2 - 0.5) * TURNO;
    float a = ang / TAU + 0.5, lr = log(r / DENTRO) / 1.6094379;
    // Qué tanto del dibujo cabe en un punto de la pantalla: a lo largo se junta, a lo ancho no se borra.
    vec2 dlr = dr / (r * 1.6094379), da = dang / TAU - 1.5 * giro / r * dr;
    vec2 jx = vec2(da.x, dlr.x), jy = vec2(da.y, dlr.y);
    float lx = length(jx), ly = length(jy);
    vec2 mayor = lx > ly ? jx : jy;
    float lod = log2(max(max(min(lx, ly), max(lx, ly) * 0.25) * 1024.0, 1.0));
    vec3 g1 = delGas(vec2(a + giro - omega * t1 + n1 * 0.377, lr), mayor, lod), g2 = delGas(vec2(a + giro - omega * t2 + n2 * 0.377 + 0.21, lr), mayor, lod);
    float w = 1.0 - abs(2.0 * f1 - 1.0);
    vec3 n = MEDIA + ((g1 - MEDIA) * w + (g2 - MEDIA) * (1.0 - w)) / sqrt(w * w + (1.0 - w) * (1.0 - w));
    float g = smoothstep(0.26, 0.80, n.r * 0.7 + 0.2), h = smoothstep(0.25, 0.70, n.g), nudos = pow(max(n.b, 0.0), 5.0) * 1.6;

    float v = sqrt(0.5 / max(r - 1.0, 0.6));
    float doppler = sqrt(1.0 - v * v) / (1.0 + v * contra), va = doppler * sqrt(1.0 - 1.0 / r), x = (r - DENTRO) / (ORILLA - DENTRO);
    float calor = pow(DENTRO / r, 0.85) * (0.70 + 0.62 * g) * va * mix(0.92, 1.46, brillo);
    float cuerpo = smoothstep(0.0, 0.030, x) * (1.0 - smoothstep(0.30, 1.0, x)) * (0.22 + 1.15 * g * (0.40 + 0.80 * h));
    float l = cuerpo * pow(va, 2.6) * (2.7 * pow(DENTRO / r, 1.55) + 0.20) * (1.0 + 1.7 * nudos) * (0.16 + 2.05 * pow(brillo, 1.35));
    return vec4(colorDe(calor) * l, 1.0 - min(cuerpo * 1.25, 0.94));
}

struct Rayo { vec3 r, ang, contra; };       // en cada uno de los tres cruces: a qué distancia, en qué ángulo y qué tan de frente viene el gas

Rayo sigue(vec2 q, vec3 ade, vec3 arr) {
    Rayo y;
    float s = max(length(q), 1e-3), c = columna(s);
    vec3 T = (vec3(1.0, 0.0, 0.0) * q.x + arr * q.y) / s;
    float psi = atan(ade.y, T.y);
    if (psi < 0.0) psi += PI;
    float e = 1.0 / (s * s) + (1.0 - 1.0 / LEJOS) / (LEJOS * LEJOS);
    for (int k = 0; k < 3; k++, psi += PI) {
        vec2 u = donde(c, psi);
        float r = 1.0 / max(u.x, 0.004), cp = cos(psi), sp = sin(psi);
        vec3 er = -cp * ade + sp * T, ep = sp * ade + cp * T;
        float baja = -u.y * sqrt(max(e - u.x * u.x * (1.0 - u.x), 0.0)) * r;            // r′/r
        vec3 va = vec3(-er.z, 0.0, er.x);
        y.r[k] = r;
        y.ang[k] = atan(er.z, er.x);
        y.contra[k] = dot(va, baja * er + ep) / sqrt(1.0 + baja * baja);
    }
    return y;
}

vec2 enredado(vec2 d) { return d - TAU * round(d / TAU); }       // el ángulo salta de π a −π: la diferencia, no

void main() {
    vec2 px = 1.0 / (lienzo.y * vec2(escala));
    vec2 s0 = (qt_TexCoord0 - centro) * vec2(lienzo.x / lienzo.y, -1.0) / escala;
    float cg = cos(ladeo), sg = sin(ladeo), ca = cos(altura), sa = sin(altura);
    vec2 q0 = vec2(s0.x * cg + s0.y * sg, -s0.x * sg + s0.y * cg);
    vec3 ade = vec3(0.0, -sa, ca), arr = vec3(0.0, ca, sa);

    Rayo m = sigue(q0, ade, arr);
    vec3 rx = dFdx(m.r), ry = dFdy(m.r), ax = dFdx(m.ang), ay = dFdy(m.ang);

    // El cielo. La luz que casi se queda dando vueltas llega de cualquier lado: ahí se repite en espejo.
    float l = length(q0), c = columna(l);
    float escapa = mix(dato(ivec2(int(c), 513)), dato(ivec2(int(c) + 1, 513)), fract(c)) * 4.0 * PI;
    float ro = l > TOPE * 0.98 ? l : LEJOS * sin(escapa) / max(-cos(escapa), 0.12);
    vec2 g = q0 / max(l, 1e-3) * ro;
    g = vec2(g.x * cg - g.y * sg, g.x * sg + g.y * cg) * escala;                         // en alturas de la pantalla
    vec2 foto = vec2(centro.x * lienzo.x / lienzo.y + g.x + corre.x, centro.y - g.y + corre.y);
    foto = vec2((foto.x - 0.5 * lienzo.x / lienzo.y) * 9.0 / 16.0 + 0.5, foto.y);
    vec2 gx = dFdx(foto), gy = dFdy(foto);
    float tope = 0.06;
    gx = clamp(gx, -tope, tope);
    gy = clamp(gy, -tope, tope);
    vec2 espejo = abs(mod(foto + 1.0, 2.0) - 1.0);
    vec3 noche = pow(textureGrad(cielo, espejo, gx, gy).rgb, vec3(1.9));

    // Cerca del anillo de luz, que es delgadísimo, se mira varias veces por punto, de adentro hacia afuera.
    vec3 total = vec3(0.0);
    int veces = l > 2.52 && l < 2.72 ? 10 : l > 2.3 && l < 3.3 ? 4 : 1;
    for (int i = 0; i < veces; i++) {
        vec2 q = q0;
        Rayo y = m;
        if (veces > 1) {
            q *= 1.0 + ((float(i) + 0.5) / float(veces) - 0.5) * 1.5 * px.y / l;
            y = sigue(q, ade, arr);
        }
        float lq = length(q);
        vec3 luz = vec3(0.0);
        float pasa = 1.0;
        for (int k = 0; k < 3; k++) {
            vec4 d = disco(y.r[k], y.ang[k], y.contra[k], clamp(vec2(rx[k], ry[k]), -0.6, 0.6), enredado(vec2(ax[k], ay[k])));
            luz += pasa * d.rgb;
            pasa *= d.a;
        }
        bool adentro = lq < CRITICO;
        if (!adentro) luz += pasa * noche;
        float nb = textureLod(niebla, 0.5 + vec2(q.x, -q.y) / 32.0, 0.0).r;
        nb = nb * nb * 0.80 * brillo * (adentro ? 0.30 : 1.0) * smoothstep(16.0, 9.0, lq);
        total += luz + vec3(0.62, 0.20, 0.72) * nb;
    }
    fragColor = vec4(total / float(veces), 1.0) * qt_Opacity;
}
