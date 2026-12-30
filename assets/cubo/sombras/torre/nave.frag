#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    La nave de una cabina, en su pedacito del ventanal y con el fondo transparente: encima de orbita.frag. Es de
    volumen: se busca su forma punto por punto. Cómo se dibuja: oficio.glsl.

    Llega en una matriz, por columnas:
        x, y, z, rumbo          en metros; el rumbo, desde el fondo hacia la derecha
        cabeceo, alabeo, motor (de 0 a 1), 1
        color de su cabina, y cuánto parpadea en ámbar
        patas abajo, el reloj de sus luces, cuál es, 0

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
    float rayos;        // cuántos por punto: con cuatro, las líneas de adentro salen lisas
    vec4 donde;         // el pedacito del ventanal que ocupa: x, y, ancho y alto
    mat4 a;
};
#include "oficio.glsl"

const float R = 17.5;       // la esfera en la que cabe una nave

// Las tres direcciones de la nave: a su derecha, hacia su techo y hacia su nariz.
mat3 ejes(mat4 a)
{
    float r = a[0].w, c = a[1].x, l = a[1].y;
    vec3 nariz = vec3(sin(r) * cos(c), sin(c), cos(r) * cos(c)), derecha = vec3(cos(r), 0.0, -sin(r)), techo = cross(nariz, derecha);
    return mat3(derecha * cos(l) - techo * sin(l), techo * cos(l) + derecha * sin(l), nariz);
}

// Qué tan lejos queda, qué es (1 cuerpo, 2 ala, 3 motor, 4 aleta, 5 pata, 6 aro del motor) y a cuánto queda otra pieza.
vec3 forma(vec3 p, float patas)
{
    float x = abs(p.x), z = p.z;
    // El cuerpo: gordito, de panza plana y nariz redonda.
    float nariz = clamp((z - 1.5) / 11.5, 0.0, 1.0), cola = clamp((-4.0 - z) / 7.0, 0.0, 1.0), llena = sqrt(max(1.0 - nariz * nariz, 0.0));
    vec2 m = vec2(3.9, 3.2) * llena * (1.0 - 0.13 * cola * cola), q = vec2(p.x, p.y + 0.55 * nariz * nariz);
    m = max(m * vec2(1.0, q.y < 0.0 ? 0.74 : 1.0), 0.06);
    vec3 d = vec3(max((length(q / m) - 1.0) * min(m.x, m.y), abs(z - 1.0) - 12.2) * 0.70, 1.0, 1e9);
    // Las alas, cortas y hacia atrás, con su punta parada.
    float ax = clamp((x - 2.6) / 9.2, 0.0, 1.0), adelante = 4.2 - 8.6 * ax, atras = -9.4 - 0.8 * ax, sube = -1.0 + 0.9 * ax;
    pieza(d, max(max(abs(p.y - sube) - mix(0.72, 0.28, ax), max(z - adelante, atras - z) * 0.74), x - 11.8) * 0.75, 2.0);
    float py = clamp((p.y + 0.4) / 5.2, 0.0, 1.0);
    pieza(d, max(max(abs(x - 11.7 - 0.9 * py) - mix(0.36, 0.22, py), max(z + 4.0 + 3.0 * py, -10.6 - 1.5 * py - z) * 0.8), max(p.y - 4.8, -1.8 - p.y)) * 0.8, 4.0);
    // Los motores: dos barriles abiertos por atrás, cada uno con su aro.
    vec3 k = vec3(x - 4.45, p.y - 1.15, z + 7.6);
    float rk = length(k.xy), motor = max(rk - 2.15 + 0.42 * smoothstep(-1.5, -4.6, k.z) + 0.55 * smoothstep(1.6, 4.4, k.z), abs(k.z) - 4.5);
    pieza(d, max(motor, -max(rk - 1.42, k.z + 2.7)) * 0.80, 3.0);
    pieza(d, (length(vec2(rk - 1.78, k.z + 4.3)) - 0.42) * 0.9, 6.0);
    // La aleta de en medio, donde va la galaxia.
    float dy = clamp((p.y - 1.8) / 5.6, 0.0, 1.0);
    pieza(d, max(max(x - mix(0.44, 0.24, dy), max(z + 2.2 + 5.4 * dy, -10.4 - 1.4 * dy - z) * 0.76), max(p.y - 7.4, 1.0 - p.y)) * 0.8, 4.0);
    if (patas > 0.02) {
        vec3 r1 = vec3(x - 4.0, p.y + 1.6 + 2.2 * patas, z + 5.0), r2 = vec3(p.x, p.y + 1.6 + 2.2 * patas, z - 7.0);
        float pata = min(max(length(r1.xz) - 1.35, abs(r1.y) - 0.30), max(length(r2.xz) - 1.2, abs(r2.y) - 0.30));
        pata = min(pata, min(caja(vec3(r1.x, p.y + 1.6 + 1.0 * patas, r1.z), vec3(0.30, 1.2 * patas, 0.30)), caja(vec3(r2.x, p.y + 1.6 + 1.0 * patas, r2.z), vec3(0.28, 1.2 * patas, 0.28))));
        pieza(d, pata, 5.0);
    }
    return d;
}
vec3 mira(vec3 p, float patas)
{
    vec2 e = vec2(0.035, -0.035);
    return normalize(e.xyy * forma(p + e.xyy, patas).x + e.yyx * forma(p + e.yyx, patas).x + e.yxy * forma(p + e.yxy, patas).x + e.xxx * forma(p + e.xxx, patas).x);
}

// Un rayo contra una nave: su color, y si la toca (o si le toca tinta).
vec4 rayo(mat4 a, mat3 m, vec3 o, vec3 d, Luces z, vec2 px, float ancho)
{
    vec3 tono = a[2].rgb;
    float b = dot(o, d), k = b * b - dot(o, o) + R * R, motor = a[1].z, patas = a[3].x;
    if (k <= 0.0) return vec4(0);
    float t = max(-b - sqrt(k), 0.0), fin = -b + sqrt(k), menos = 1e9, orilla = 1e9;
    vec3 f = vec3(0);
    bool toca = false;
    for (int j = 0; j < 64; ++j) {
        f = forma((o + d * t) * m, patas);
        float e = f.x * lejos / t;
        if (f.x < 0.010 + t * 0.00005) { toca = true; break; }
        if (e < menos) menos = e; else if (e > menos * 1.3 + 0.3) { orilla = min(orilla, menos); menos = e; }
        t += f.x;
        if (t > fin) break;
    }
    if (!toca) orilla = min(orilla, menos);
    if (orilla < ancho) return vec4(TINTA, 1.0);
    if (!toca) return vec4(0);
    float px1 = t / lejos, fina = ancho * 0.55 * px1;                  // media línea de las de adentro, en metros
    if (f.z < fina * 1.3) return vec4(TINTA, 1.0);

    vec3 l = (o + d * t) * m, nl = mira(l, patas), n = m * nl, blanco = C(250, 246, 240), piel = blanco, gris = C(78, 72, 128);
    float x = abs(l.x), lustre = 0.35;
    if (f.y == 1.0) {
        if (l.z < -11.0) {
            // Atrás, la compuerta: su aro del color de la cabina, una rueda para abrirla y una ventanita.
            float r = length(l.xy - vec2(0.0, 0.15)), g = atan(l.x, l.y - 0.15);
            if (abs(r - 2.12) < fina || abs(r - 1.42) < fina) return vec4(TINTA, 1.0);
            piel = r > 2.12 ? C(206, 200, 222) : r > 1.42 ? tono : gris;
            if (r < 1.05 && (abs(r - 0.86) < 0.17 || abs(sin(g * 1.5)) * r < 0.15)) piel = C(236, 230, 244);
            if (r < 0.46) return vec4(r < 0.46 - fina ? C(255, 226, 140) : TINTA, 1.0);
            lustre = 0.0;
        } else {
            float vidrio = max(max(5.4 - l.z, l.z + 0.4 * x - 9.4), 0.65 - l.y);
            if (l.y < -1.30) piel = gris;
            else if (abs(l.y - 0.05) < 0.72 && l.z < 8.4 && x > 1.4) piel = tono;                    // su franja
            else if (x < 0.95 && l.y > 0.5 && l.z < 4.6) piel = tono;                               // y otra en el lomo
            if (abs(vidrio) < fina * 1.2) return vec4(TINTA, 1.0);
            if (vidrio < 0.0) {
                if (x < 0.10) return vec4(TINTA, 1.0);
                float tajo = fract((l.x + l.z * 1.3) / 4.6);
                return vec4(tajo > 0.20 && tajo < 0.42 ? C(170, 226, 255) : z.noche > 0.5 ? C(255, 190, 104) : C(34, 40, 104), 1.0);
            }
            if (abs(l.z + 2.6) < fina || (abs(l.z - 4.6) < fina && l.y > -1.3) || abs(l.y + 1.30) < fina) return vec4(TINTA, 1.0);
        }
    } else if (f.y == 2.0) {
        bool arriba = l.y > -1.0 + 0.9 * clamp((x - 2.6) / 9.2, 0.0, 1.0);
        piel = !arriba ? gris : x > 8.8 ? tono : blanco;
        if (arriba && (abs(x - 8.8) < fina || abs(l.z + 6.6) < fina)) return vec4(TINTA, 1.0);
    } else if (f.y == 3.0) {
        float rk = length(vec2(x - 4.45, l.y - 1.15));
        if (l.z < -10.0 && rk < 1.46) {
            // Adentro de la tobera: apagada, casi negra; encendida, en aros, del blanco al color de su cabina.
            float g = rk / 1.46;
            vec3 fuego = g < 0.42 ? vec3(1.0) : g < 0.72 ? mix(tono, vec3(1.0), 0.62) : tono;
            return vec4(mix(g < 0.55 ? C(38, 30, 74) : C(22, 16, 52), fuego, step(0.05, motor)), 1.0);
        }
        piel = abs(l.z + 6.2) < 0.95 ? tono : blanco;
        if (abs(abs(l.z + 6.2) - 0.95) < fina) return vec4(TINTA, 1.0);
        lustre = 0.8;
    } else if (f.y == 4.0) {
        piel = tono;
        if (x < 2.0) {
            vec2 g = vec2(l.z + 8.0, l.y - 4.2) * mat2(0.86, 0.50, -0.50, 0.86) / vec2(1.75, 0.92);
            float ra = length(g), an = atan(g.y, g.x);
            if (ra < 0.34 || (ra < 1.15 && cos(2.0 * an + 5.0 * log(ra + 0.1)) > 0.25 + 0.6 * ra)) piel = vec3(1.0);
        }
    } else if (f.y == 6.0) piel = C(128, 120, 180);
    else piel = gris;

    // Su propia sombra, de orilla dura.
    vec3 s = z.clave * m;
    float libre = 1.0, u = 0.35;
    for (int i = 0; i < 20; ++i) { float h = forma(l + nl * 0.06 + s * u, patas).x; if (h < 0.015) { libre = 0.0; break; } u += max(h, 0.10); if (u > 16.0) break; }
    return vec4(cel(piel, n, d, z, libre, lustre, px), 1.0);
}

// La flama de un motor, en tres tonos planos: de la tobera hacia atrás, blanca, clara y del color de su cabina.
vec4 flama(vec4 c, vec2 px, vec2 a, vec2 b, float ra, vec3 tono, float titila)
{
    vec2 l = b - a, q = px - a;
    float largo = length(l);
    if (largo < 1.0) return c;
    vec2 e = l / largo;
    float x = dot(q, e), y = abs(dot(q, vec2(-e.y, e.x)));
    for (int k = 0; k < 3; ++k) {
        float fk = float(k), L = largo * (k == 0 ? 1.0 : k == 1 ? 0.66 : 0.36) * titila, f = clamp(x / L, 0.0, 1.0), w = ra * (1.0 - 0.24 * fk) * pow(1.0 - f, 0.75) * (1.0 + 0.16 * sin(f * 9.0 - titila * 40.0));
        c = mix(c, vec4(k == 0 ? tono : k == 1 ? mix(tono, vec3(1.0), 0.55) : vec3(1.0), 1.0), corta(w, y, grano) * corta(x, -0.5, grano) * corta(-x, -L, grano) * (k == 0 ? 0.92 : 1.0));
    }
    return c;
}
// Una lucecita: un punto y, cuando destella, su estrella.
vec4 lucecita(vec4 c, vec2 q, float r, vec3 tono, float prende, float estrella)
{
    c = mix(c, vec4(tono, 1.0), 0.34 * corta(r * 2.3, length(q), grano) * prende);
    c = mix(c, vec4(mix(tono, vec3(1.0), 0.45), 1.0), corta(r, length(q), grano) * max(prende, 0.35));
    if (estrella > 0.0) { float m = r * 5.4 * estrella; vec2 e = abs(q) / m; c = mix(c, vec4(1.0), corta(1.0, sqrt(e.x) + sqrt(e.y), 1.9 * grano / m)); }
    return c;
}

void main()
{
    vec2 px = donde.xy + qt_TexCoord0 * donde.zw;
    vec3 n = alPlaneta(), ojo = vec3(0.0, torre, 0.0), centro = a[0].xyz, tono = a[2].rgb;
    Luces z = luces(alSol(n), n);
    vec4 c = vec4(0);
    float px1 = lejos / max(centro.z, 60.0), motor = a[1].z, ancho = mix(0.75, 1.75, smoothstep(0.9, 4.0, px1)), reloj = a[3].y;
    vec2 aqui = px - en_pantalla(centro);
    mat3 m = ejes(a);
    bool deEspaldas = dot(normalize(ojo - centro), -m[2]) > 0.0;
    // De noche, en el muelle, la alumbran los faroles: tibio.
    float tibio = z.noche * smoothstep(420.0, 290.0, centro.z) * smoothstep(46.0, 12.0, centro.y);
    z.claro = mix(z.claro, C(255, 226, 184), tibio);
    z.medio = mix(z.medio, C(176, 142, 168), tibio);
    z.sombra = mix(z.sombra, C(78, 62, 126), tibio);

    for (int w = 0; w < 2; ++w) {
        if ((w == 0) == deEspaldas) {
            // El cuerpo: si nos da la espalda, sus flamas van encima; si viene de frente, detrás.
            if (dot(aqui, aqui) < (R * px1 + 3.0) * (R * px1 + 3.0)) {
                vec4 s = vec4(0);
                vec3 o = ojo - centro;
                if (rayos > 2.0) {
                    for (int r = 0; r < 4; ++r) {
                        vec2 q = px + grano * (r == 0 ? vec2(-0.125, -0.375) : r == 1 ? vec2(0.375, -0.125) : r == 2 ? vec2(0.125, 0.375) : vec2(-0.375, 0.125));
                        vec4 uno = rayo(a, m, o, haciaDonde(q), z, q, ancho);
                        s += vec4(uno.rgb * uno.a, uno.a) * 0.25;
                    }
                } else { s = rayo(a, m, o, haciaDonde(px), z, px, ancho); s.rgb *= s.a; }
                c = c * (1.0 - s.a) + s;
            }
        } else if (motor > 0.02) {
            float titila = 0.86 + 0.20 * azar(vec2(floor(reloj * 14.0), a[3].z));
            for (float g = -1.0; g < 2.0; g += 2.0) {
                vec3 boca = centro + m * vec3(4.45 * g, 1.15, -11.7), punta = boca - m[2] * (3.0 + 34.0 * motor);
                if (boca.z < 25.0 || punta.z < 25.0) continue;
                c = flama(c, px, en_pantalla(boca), en_pantalla(punta), 1.32 * px1, tono, titila);
                if (deEspaldas) {
                    float r = length(px - en_pantalla(boca));
                    c = mix(c, vec4(mix(tono, vec3(1.0), 0.5), 1.0), corta(1.36 * px1, r, grano));
                    c = mix(c, vec4(1.0), corta(0.86 * px1, r, grano));
                }
            }
        }
    }

    // Sus luces: roja a la izquierda, verde a la derecha, y la de la aleta, que late.
    float fase = fract(reloj), destella = max(smoothstep(0.06, 0.0, abs(fase - 0.10)), smoothstep(0.06, 0.0, abs(fase - 0.22))), late = smoothstep(0.14, 0.0, abs(fase - 0.60)), suelta = step(6.0, centro.y), r = clamp(0.62 * px1, 0.9, 2.6);
    c = lucecita(c, px - en_pantalla(centro + m * vec3(-12.7, 5.2, -9.6)), r, C(255, 66, 84), 1.0, destella * suelta);
    c = lucecita(c, px - en_pantalla(centro + m * vec3(12.7, 5.2, -9.6)), r, C(70, 255, 150), 1.0, destella * suelta);
    c = lucecita(c, px - en_pantalla(centro + m * vec3(0.0, 7.9, -10.2)), r * 1.1, a[2].w > 0.01 ? C(255, 182, 40) : C(255, 90, 90), late, late * (0.7 + 0.6 * a[2].w));
    fragColor = c * qt_Opacity;
}
