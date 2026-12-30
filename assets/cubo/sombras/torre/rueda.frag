#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    La rueda de la estación, donde se vive: gira despacio, y por eso adentro hay arriba y abajo. Va en su propio
    pedacito del ventanal, encima de orbita.frag y con el fondo transparente. Cómo se dibuja: oficio.glsl.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float lejos;
    vec2 medida;
    float horizonte;
    float torre;
    float sol;
    float rumbo;
    float grano;
    vec4 donde;         // el pedacito del ventanal que ocupa: x, y, ancho y alto
    float vuelta;       // cuánto ha girado, en radianes
};
#include "oficio.glsl"

const vec3 RUEDA = vec3(585.0, 74.0, 1040.0);
const float MAYOR = 128.0, MENOR = 14.5;

vec3 forma(vec3 p)
{
    float an = atan(p.y, p.x), r = length(p.xy);
    vec2 q = vec2(r - MAYOR, p.z);
    // El aro es de tramos: cuadrado con las esquinas redondas, y una cintura en cada junta.
    float junta = abs(fract(an * 24.0 / (2.0 * PI)) - 0.5) * 2.0;
    vec2 a = abs(q) - vec2(MENOR - 5.0) + 1.6 * smoothstep(0.90, 0.95, junta);
    vec3 d = vec3(length(max(a, 0.0)) + min(max(a.x, a.y), 0.0) - 5.0, 1.0, 1e9);
    // Los rayos, de seis en seis, con sus collares.
    float paso = 2.0 * PI / 6.0, g = mod(an + paso * 0.5, paso) - paso * 0.5;
    vec3 s = vec3(r * cos(g), r * sin(g), p.z);
    pieza(d, max(length(s.yz) - 3.8, abs(s.x - 66.0) - 58.0), 2.0);
    pieza(d, max(length(s.yz) - 6.2, abs(abs(s.x - 66.0) - 22.0) - 3.0), 4.0);
    // El centro: un tambor, su cuello y la boca donde atracan.
    float c = length(p.xy);
    pieza(d, max(c - 21.0 + 5.0 * smoothstep(12.0, 25.0, abs(p.z)), abs(p.z) - 25.0), 3.0);
    pieza(d, max(max(c - 10.0, 6.4 - c), abs(p.z + 33.0) - 12.0), 5.0);
    return d;
}
vec3 cara(vec3 p)
{
    vec2 e = vec2(0.14, -0.14);
    return normalize(e.xyy * forma(p + e.xyy).x + e.yyx * forma(p + e.yyx).x + e.yxy * forma(p + e.yxy).x + e.xxx * forma(p + e.xxx).x);
}

vec4 rueda(vec3 o, vec3 r, mat3 m, vec3 d, Luces z, vec2 px)
{
    float R = MAYOR + 19.0, bq = dot(o, r), k = bq * bq - dot(o, o) + R * R;
    if (k <= 0.0) return vec4(0);
    float t = max(-bq - sqrt(k), 1.0), fin = -bq + sqrt(k), menos = 1e9, orilla = 1e9;
    vec3 f = vec3(0);
    bool toca = false;
    for (int i = 0; i < 90; ++i) {
        f = forma(o + r * t);
        float e = f.x * lejos / t;
        if (f.x < 0.00030 * t) { toca = true; break; }
        if (e < menos) menos = e; else if (e > menos * 1.3 + 0.35) { orilla = min(orilla, menos); menos = e; }
        t += f.x * 0.90;
        if (t > fin) break;
    }
    if (!toca) orilla = min(orilla, menos);
    if (orilla < 1.5) return vec4(TINTA, 1.0);
    if (!toca) return vec4(0);
    if (f.z * lejos / t < 0.9) return vec4(TINTA, 1.0);

    vec3 p = o + r * t, nl = cara(p), nn = m * nl;
    float an = atan(p.y, p.x), rr = length(p.xy), tramo = floor(an * 24.0 / (2.0 * PI)), dentro = fract(an * 24.0 / (2.0 * PI)), px1 = t / lejos, lustre = 0.0;
    vec3 piel = C(248, 244, 236);
    if (f.y == 1.0) {
        float cual = mod(tramo + 24.0, 6.0), a = (dentro - 0.5) * 33.5;                      // metros a lo largo del tramo
        float b = abs(nl.z) > 0.72 ? rr - MAYOR : p.z;                                      // y a lo ancho
        bool plana = max(abs(nl.z), abs(dot(nl.xy, p.xy / rr))) > 0.90;
        if (abs(a) > 15.6) piel = C(82, 76, 138);
        else if (cual == 0.0) piel = C(255, 122, 66);
        else if (cual == 3.0) piel = C(38, 180, 162);
        if (abs(abs(a) - 15.6) < 0.7 * px1) return vec4(TINTA, 1.0);
        if (plana && abs(a) < 15.0) {
            if (cual == 3.0) {
                // El invernadero: vidrio, y adentro, verde.
                vec2 w = vec2(a / 7.4, b / 5.4), q = fract(w + 0.5) - 0.5;
                if (abs(w.y) < 1.45 && abs(w.x) < 1.95) {
                    if (abs(q.x) > 0.42 || abs(q.y) > 0.40) return vec4(TINTA, 1.0);
                    float hoja = ruido(vec2(a, b) * 0.55 + tramo * 7.0);
                    return vec4(mix(hoja > 0.56 ? C(46, 178, 104) : hoja > 0.40 ? C(118, 232, 128) : C(214, 255, 190), C(30, 60, 90), 0.12), 1.0);
                }
            } else {
                // Las ventanas: dos hileras, casi todas encendidas; también de día.
                vec2 w = vec2(a / 4.1, b / 6.6), q = fract(w) - 0.5, i = floor(w);
                if (abs(w.y) < 1.0 && abs(w.x) < 3.0) {
                    vec2 x = abs(q) * vec2(4.1, 6.6);
                    if (x.x < 1.35 && x.y < 1.75) {
                        float vive = azar(i + tramo * 3.1);
                        vec3 luz = vive < 0.56 ? C(255, 226, 140) : vive < 0.72 ? C(255, 178, 96) : vive < 0.84 ? C(150, 236, 255) : C(52, 44, 112);
                        return vec4(luz, 1.0);
                    }
                    if (x.x < 1.35 + 1.0 * px1 && x.y < 1.75 + 1.0 * px1) return vec4(TINTA, 1.0);
                }
            }
        }
    } else if (f.y == 2.0) { piel = fract(rr / 9.5) < 0.5 ? C(236, 230, 228) : C(206, 200, 216); lustre = 0.8; }
    else if (f.y == 3.0) {
        float g = fract(an * 9.0 / (2.0 * PI));
        piel = abs(p.z) > 14.0 ? C(248, 244, 236) : g < 0.5 ? C(255, 190, 64) : C(94, 86, 152);
        if (min(g, abs(g - 0.5)) * rr * 2.0 * PI / 9.0 < 0.8 * px1 && abs(p.z) < 14.0) return vec4(TINTA, 1.0);
        if (abs(abs(p.z) - 14.0) < 0.8 * px1) return vec4(TINTA, 1.0);
        if (nl.z < -0.8 && rr < 13.0) piel = C(120, 236, 255);
        lustre = 0.6;
    } else if (f.y == 4.0) piel = C(255, 122, 66);
    else { piel = C(94, 86, 152); lustre = 0.8; }

    // Su propia sombra, de orilla dura: la de los rayos cruza el aro.
    vec3 s = z.clave * m;
    float libre = 1.0, u = 2.5;
    for (int i = 0; i < 26; ++i) { float h = forma(p + nl * 0.6 + s * u).x; if (h < 0.05) { libre = 0.0; break; } u += max(h, 0.8); if (u > 190.0) break; }
    return vec4(cel(piel, nn, d, z, libre, lustre, px), 1.0);
}

void main()
{
    vec2 px = donde.xy + qt_TexCoord0 * donde.zw;
    vec3 n = alPlaneta(), ojo = vec3(0.0, torre, 0.0);
    Luces z = luces(alSol(n), n);
    float c = cos(vuelta), s = sin(vuelta);
    mat3 m = marco(vec3(-0.42, 0.40, -0.82), vec3(0.12, 1.0, 0.0)) * mat3(c, s, 0.0, -s, c, 0.0, 0.0, 0.0, 1.0);
    vec3 o = (ojo - RUEDA) * m;
    vec4 suma = vec4(0);
    for (int i = 0; i < 4; ++i) {
        vec2 q = px + grano * (i == 0 ? vec2(-0.125, -0.375) : i == 1 ? vec2(0.375, -0.125) : i == 2 ? vec2(0.125, 0.375) : vec2(-0.375, 0.125));
        vec3 d = haciaDonde(q);
        vec4 uno = rueda(o, d * m, m, d, z, q);
        suma += vec4(uno.rgb * uno.a, uno.a);
    }
    fragColor = suma * 0.25 * qt_Opacity;
}
