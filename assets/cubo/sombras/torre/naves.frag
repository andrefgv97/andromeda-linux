#version 440
/*
    Las naves de Cabinas, encima de lo que se ve por el ventanal (orbita.frag): una por cabina. Son de volumen:
    se busca su forma punto por punto, solo en el pedacito de pantalla que ocupa cada una.

    Cada nave llega en una matriz, por columnas:
        x, y, z, rumbo          en metros; el rumbo, desde el fondo hacia la derecha
        cabeceo, alabeo, motor (de 0 a 1), si existe
        color de su cabina, y cuánto parpadea en ámbar
        patas abajo, la fase de sus luces, 0, 0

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
    vec4 muelle;
    mat4 a0;
    mat4 a1;
    mat4 a2;
    mat4 a3;
    mat4 a4;
    mat4 a5;
};
layout(binding = 1) uniform sampler2D campo;

const float PI = 3.14159265;
const float R = 17.5;       // la esfera en la que cabe una nave
const float IZQUIERDA = -86.0;                       // dónde empieza el piso del muelle: lo mismo que en orbita.frag

mat4 nave(int i) { return i == 0 ? a0 : i == 1 ? a1 : i == 2 ? a2 : i == 3 ? a3 : i == 4 ? a4 : a5; }

// Las tres direcciones de la nave: a su derecha, hacia su techo y hacia su nariz.
mat3 ejes(mat4 a)
{
    float r = a[0].w, c = a[1].x, l = a[1].y;
    vec3 nariz = vec3(sin(r) * cos(c), sin(c), cos(r) * cos(c));
    vec3 derecha = vec3(cos(r), 0.0, -sin(r)), techo = cross(nariz, derecha);
    return mat3(derecha * cos(l) - techo * sin(l), techo * cos(l) + derecha * sin(l), nariz);
}

float junta(float a, float b, float k) { float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0); return mix(b, a, h) - k * h * (1.0 - h); }
float caja(vec3 p, vec3 m) { vec3 q = abs(p) - m; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0); }

// Qué tan lejos queda, y qué es: 1 cuerpo, 2 ala, 3 motor, 4 aleta, 5 pata.
vec2 forma(vec3 p, float patas)
{
    float x = abs(p.x), z = p.z;
    // El cuerpo: gordito, de panza plana y nariz redonda.
    float nariz = clamp((z - 1.5) / 11.5, 0.0, 1.0), cola = clamp((-4.0 - z) / 7.0, 0.0, 1.0);
    float llena = sqrt(max(1.0 - nariz * nariz, 0.0));
    vec2 m = vec2(3.7, 3.0) * llena * (1.0 - 0.16 * cola * cola), q = vec2(p.x, p.y + 0.55 * nariz * nariz);
    m = max(m * vec2(1.0, q.y < 0.0 ? 0.74 : 1.0), 0.06);
    float cuerpo = (length(q / m) - 1.0) * min(m.x, m.y);
    cuerpo = max(cuerpo, abs(z - 1.0) - 12.2) * 0.70;
    vec2 d = vec2(cuerpo, 1.0);
    // Las alas, cortas y hacia atrás, con su punta parada.
    float ax = clamp((x - 2.6) / 9.2, 0.0, 1.0), adelante = 4.2 - 8.6 * ax, atras = -9.4 - 0.8 * ax, sube = -1.0 + 0.9 * ax;
    float ala = max(max(abs(p.y - sube) - mix(0.62, 0.20, ax), max(z - adelante, atras - z) * 0.74), x - 11.8) * 0.75;
    if (ala < d.x) d = vec2(ala, 2.0);
    float py = clamp((p.y + 0.4) / 5.2, 0.0, 1.0);
    float punta = max(max(abs(x - 11.7 - 0.9 * py) - mix(0.26, 0.14, py), max(z + 4.0 + 3.0 * py, -10.6 - 1.5 * py - z) * 0.8), max(p.y - 4.8, -1.6 - p.y)) * 0.8;
    if (punta < d.x) d = vec2(punta, 4.0);
    // Los motores: dos barriles abiertos por atrás.
    vec3 k = vec3(x - 4.35, p.y - 1.15, z + 7.6);
    float rk = length(k.xy), motor = max(rk - 2.05 + 0.42 * smoothstep(-1.5, -4.6, k.z) + 0.55 * smoothstep(1.6, 4.4, k.z), abs(k.z) - 4.5);
    motor = max(motor, -max(rk - 1.38, k.z + 2.7)) * 0.80;
    if (motor < d.x) d = vec2(motor, 3.0);
    // La aleta de en medio, donde va la galaxia.
    float dy = clamp((p.y - 1.8) / 5.6, 0.0, 1.0);
    float aleta = max(max(x - mix(0.34, 0.16, dy), max(z + 2.2 + 5.4 * dy, -10.4 - 1.4 * dy - z) * 0.76), max(p.y - 7.4, 1.0 - p.y)) * 0.8;
    if (aleta < d.x) d = vec2(aleta, 4.0);
    if (patas > 0.02) {
        vec3 r1 = vec3(x - 4.0, p.y + 1.6 + 2.2 * patas, z + 5.0), r2 = vec3(p.x, p.y + 1.6 + 2.2 * patas, z - 7.0);
        float pata = min(max(length(r1.xz) - 1.15, abs(r1.y) - 0.24), max(length(r2.xz) - 1.0, abs(r2.y) - 0.24));
        pata = min(pata, min(caja(vec3(r1.x, p.y + 1.6 + 1.0 * patas, r1.z), vec3(0.20, 1.2 * patas, 0.20)), caja(vec3(r2.x, p.y + 1.6 + 1.0 * patas, r2.z), vec3(0.18, 1.2 * patas, 0.18))));
        if (pata < d.x) d = vec2(pata, 5.0);
    }
    return d;
}

vec3 mira(vec3 p, float patas)
{
    vec2 e = vec2(0.035, -0.035);
    return normalize(e.xyy * forma(p + e.xyy, patas).x + e.yyx * forma(p + e.yyx, patas).x + e.yxy * forma(p + e.yxy, patas).x + e.xxx * forma(p + e.xxx, patas).x);
}

vec3 segun(float e, vec3 noche, vec3 azul, vec3 ocaso, vec3 dorada, vec3 dia)
{
    vec3 c = mix(noche, azul, smoothstep(-16.0, -6.0, e));
    c = mix(c, ocaso, smoothstep(-6.0, 0.0, e));
    c = mix(c, dorada, smoothstep(0.0, 9.0, e));
    return mix(c, dia, smoothstep(9.0, 28.0, e));
}

vec2 en_pantalla(vec3 p) { return vec2(medida.x * 0.5 + lejos * p.x / p.z, horizonte + lejos * (torre - p.y) / p.z); }

vec3 foco(vec2 d, float r, vec3 c)
{
    float q = dot(d, d) / (r * r);
    return c * (exp(-q * 4.0) * 1.8 + 0.30 * exp(-q * 0.55));
}

// La flama de un motor: de la tobera hacia atrás, primero blanca y luego del color de su cabina.
vec3 flama(vec2 px, vec2 a, vec2 b, float ra, float rb, vec3 tono)
{
    vec2 l = b - a, q = px - a;
    float m = max(dot(l, l), 1e-3), f = clamp(dot(q, l) / m, 0.0, 1.0), e = length(q - l * f), r = mix(ra, rb, f);
    float cuerpo = exp(-e * e / (r * r) * 2.6) * (1.0 - f) * (1.0 - f), nucleo = exp(-e * e / (r * r) * 11.0) * pow(1.0 - f, 4.0);
    return tono * cuerpo * 1.05 + vec3(0.86, 0.94, 1.0) * nucleo * 1.5 + tono * 0.20 * exp(-dot(q, q) / (ra * ra * 26.0));
}

void main()
{
    vec2 px = qt_TexCoord0 * medida;
    vec3 c = texture(campo, qt_TexCoord0).rgb;
    vec3 d = normalize(vec3((px.x - medida.x * 0.5) / lejos, (horizonte - px.y) / lejos, 1.0)), ojo = vec3(0.0, torre, 0.0);
    float e = radians(sol + 1.05 * max(sol - 6.0, 0.0)), noche = smoothstep(11.0, -3.0, sol), dia = smoothstep(-8.0, 22.0, sol);
    vec3 haciaSol = normalize(vec3(sin(rumbo) * cos(e), sin(e), cos(rumbo) * cos(e))), haciaPlaneta = vec3(0.0, -0.913, 0.407);
    vec3 luzSol = segun(sol, vec3(0), vec3(0), vec3(1.15, 0.52, 0.24), vec3(1.50, 1.14, 0.80), vec3(1.55, 1.48, 1.38));
    vec3 dePlaneta = mix(vec3(0.012, 0.018, 0.036), vec3(0.20, 0.30, 0.46), dia);
    vec3 luces = vec3(0);
    float cerca = 1e9;
    vec3 suelo = d.y < 0.0 ? ojo + d * (torre / -d.y) : vec3(0);
    bool enMuelle = d.y < 0.0 && suelo.z < muelle.w && suelo.x > IZQUIERDA;

    for (int i = 0; i < 6; ++i) {
        mat4 a = nave(i);
        if (a[1].w < 0.5) continue;
        vec3 centro = a[0].xyz, tono = a[2].rgb;
        if (centro.z < 30.0) continue;
        mat3 m = ejes(a);
        float motor = a[1].z;

        // En el muelle: su sombra y el aro de luz de su lugar, del color de su cabina.
        if (enMuelle) {
            vec2 g = suelo.xz - vec2(muelle.x + muelle.y * float(i), muelle.z);
            float rg = length(g), pxm = mix(suelo.z / lejos, suelo.z * suelo.z / (lejos * torre), abs(g.y) / max(rg, 0.1)) * grano;
            float aro = clamp((0.55 - abs(rg - 13.6)) / pxm + 0.5, 0.0, 1.0) * min(1.0, 1.1 / pxm);
            vec3 lin = tono * tono;
            c += lin * (aro * 1.05 + 0.16 * exp(-pow((rg - 13.6) / 2.6, 2.0))) * mix(0.42, 1.0, noche);
            vec3 cae = centro - mix(haciaSol, vec3(0, 1, 0), noche) * (centro.y / max(mix(haciaSol.y, 1.0, noche), 0.5));
            vec2 s = suelo.xz - cae.xz;
            if (dot(s, s) < 500.0) {
                vec2 eje = vec2(sin(a[0].w), cos(a[0].w)), q = vec2(s.x * eje.y - s.y * eje.x, dot(s, eje));
                float blando = 0.5 + centro.y * 0.10, ax = clamp((abs(q.x) - 2.6) / 9.2, 0.0, 1.0);
                float cuerpo = smoothstep(blando, -blando, max(abs(q.x) - 3.4, abs(q.y - 0.8) - 12.0));
                float ala = smoothstep(blando, -blando, max(max(q.y - (4.2 - 8.6 * ax), (-9.4 - 0.8 * ax) - q.y), abs(q.x) - 11.8));
                c *= 1.0 - max(cuerpo, ala) * mix(0.72, 0.50, noche) * exp(-max(centro.y - 4.0, 0.0) * 0.07);
            }
            // Lo que alumbran sus motores en el piso.
            vec2 z = suelo.xz - (centro - m[2] * 17.0).xz;
            c += lin * motor * 0.55 * exp(-dot(z, z) / 150.0) * exp(-max(centro.y - 4.0, 0.0) * 0.05);
        }

        vec3 o = ojo - centro;
        float b = dot(o, d), k = b * b - dot(o, o) + R * R;
        if (k > 0.0 && -b - sqrt(k) < cerca) {
            float t = max(-b - sqrt(k), 0.0), fin = -b + sqrt(k), patas = a[3].x, id = 0.0, roza = 1e9;
            for (int j = 0; j < 72; ++j) {
                vec2 f = forma((o + d * t) * m, patas);
                roza = min(roza, f.x);
                if (f.x < 0.012 + t * 0.00006) { id = f.y; break; }
                t += f.x;
                if (t > fin) break;
            }
            if (id > 0.0 && t < cerca) {
                cerca = t;
                vec3 l = (o + d * t) * m, nl = mira(l, patas), n = m * nl;
                vec3 blanco = vec3(0.74, 0.75, 0.78), lin = tono * tono, piel = blanco, propia = vec3(0);
                float lustre = 0.22;
                if (id == 1.0) {
                    float placa = max(smoothstep(0.07, 0.02, abs(fract(l.z / 3.1) - 0.5) * 0.9), smoothstep(0.05, 0.01, abs(fract((l.y + 0.4) / 2.4) - 0.5)) * step(1.6, abs(l.x)));
                    piel = blanco * (1.0 - 0.32 * placa);
                    piel = mix(piel, lin, smoothstep(0.62, 0.52, abs(l.y - 0.10)) * step(1.4, abs(l.x)) * step(l.z, 8.4));               // su franja
                    piel = mix(piel, lin, smoothstep(0.85, 0.75, abs(l.x)) * step(0.5, l.y) * step(l.z, 5.0));                          // y otra en el lomo
                    piel = mix(piel, vec3(0.055, 0.058, 0.068), smoothstep(-1.15, -1.45, l.y));                                        // la panza, de losetas
                    float cabina = smoothstep(5.2, 5.5, l.z) * smoothstep(9.6, 9.3, l.z + 0.4 * abs(l.x)) * smoothstep(0.55, 0.75, l.y) * step(0.10, abs(abs(l.x) - 1.05));
                    piel = mix(piel, vec3(0.012, 0.018, 0.030), cabina); lustre = mix(lustre, 1.0, cabina);
                    propia += vec3(1.0, 0.72, 0.40) * cabina * 0.10 * noche;
                    if (l.z < -11.0) {
                        // Atrás, la compuerta: su aro del color de la cabina, una rueda para abrirla y una ventanita.
                        float r = length(l.xy - vec2(0.0, 0.15)), g = atan(l.x, l.y - 0.15);
                        piel = vec3(0.30, 0.31, 0.33) * (1.0 - 0.45 * smoothstep(0.10, 0.03, abs(r - 1.95)));
                        piel = mix(piel, lin, smoothstep(0.16, 0.08, abs(r - 1.62)));
                        piel = mix(piel, vec3(0.13), smoothstep(1.36, 1.30, r));
                        piel = mix(piel, vec3(0.42), smoothstep(0.10, 0.05, abs(r - 0.80)) + smoothstep(0.07, 0.03, abs(sin(g * 1.5)) * r) * step(r, 0.8));
                        float vidrio = smoothstep(0.42, 0.34, r);
                        propia += vec3(1.0, 0.74, 0.42) * vidrio * mix(0.25, 1.1, noche);
                        piel = mix(piel, vec3(0.80, 0.55, 0.10), step(abs(abs(l.x) - 2.75), 0.35) * step(0.5, fract((l.y + l.x) * 1.1)) * step(abs(l.y), 0.9));
                    }
                } else if (id == 2.0) piel = mix(l.y > -1.0 + 0.9 * clamp((abs(l.x) - 2.6) / 9.2, 0.0, 1.0) ? blanco * (1.0 - 0.25 * smoothstep(0.06, 0.02, abs(fract(l.x / 2.6) - 0.5))) : vec3(0.06, 0.062, 0.072), lin, smoothstep(8.6, 8.8, abs(l.x)));
                else if (id == 3.0) {
                    float rk = length(vec2(abs(l.x) - 4.35, l.y - 1.15));
                    float adentro = step(l.z, -10.2) * step(rk, 1.48);
                    piel = l.z < -10.6 ? vec3(0.085, 0.085, 0.095) : mix(blanco * 0.86, lin, step(abs(l.z + 6.4), 0.75));
                    propia += (lin * 0.35 + vec3(0.9, 0.95, 1.0) * smoothstep(1.4, 0.2, rk)) * adentro * (0.10 + 1.6 * motor);
                } else if (id == 4.0) {
                    piel = lin;
                    if (abs(l.x) < 2.0) {
                        vec2 g = vec2(l.z + 8.0, l.y - 4.2) * mat2(0.86, 0.50, -0.50, 0.86) / vec2(1.55, 0.80);
                        float ra = length(g), an = atan(g.y, g.x);
                        piel = mix(lin, vec3(1.0), clamp(exp(-ra * 1.6) * (0.55 + 0.45 * cos(2.0 * an + 5.0 * log(ra + 0.1))) * 1.5 + exp(-ra * ra * 16.0), 0.0, 0.95));
                    }
                } else piel = vec3(0.16);
                float da = max(dot(n, haciaSol), 0.0);
                vec3 h = normalize(haciaSol - d), rr = reflect(d, n);
                float canto = pow(1.0 - max(dot(n, -d), 0.0), 4.0);
                // De noche la alumbran las lámparas del muelle: vienen de adelante y de arriba.
                vec3 postes = vec3(1.0, 0.83, 0.58) * noche * exp(-max(centro.y - 4.0, 0.0) * 0.05) * smoothstep(420.0, 280.0, centro.z);
                vec3 s = piel * (luzSol * da + dePlaneta * (0.50 + 0.50 * dot(n, haciaPlaneta)) + vec3(0.016, 0.017, 0.028) + luzSol * 0.075 * max(dot(n, -d), 0.0)
                         + postes * (0.16 + 0.95 * max(dot(n, normalize(vec3(0.0, 0.55, 0.65))), 0.0) + 0.42 * max(dot(n, normalize(vec3(-0.35, 0.70, -0.62))), 0.0)));
                s += (luzSol * pow(max(dot(n, h), 0.0), 60.0) + postes * 0.30 * pow(max(dot(rr, normalize(vec3(0.0, 0.40, 0.90))), 0.0), 12.0)) * lustre;
                s += (dePlaneta * 0.55 * smoothstep(-0.15, 0.6, dot(rr, haciaPlaneta)) + vec3(0.02, 0.016, 0.045)) * (canto + 0.10 * lustre) + propia;
                s = s * (1.0 + 0.10 * s) / (0.92 + 0.42 * s);
                c = pow(max(s, 0.0), vec3(1.0 / 1.75));
            } else if (id == 0.0 && t > fin - 0.01 && roza < t / lejos * grano && t < cerca) c = mix(c, tono * 0.35 + dePlaneta * 0.4, 0.45 * (1.0 - roza * lejos / (t * grano)));
        }

        // Sus luces y sus motores.
        float fase = fract(a[3].y), px1 = lejos / max(centro.z, 60.0);
        float destella = smoothstep(0.03, 0.0, abs(fase - 0.10)) + smoothstep(0.03, 0.0, abs(fase - 0.20)), latido = smoothstep(0.10, 0.0, abs(fase - 0.60));
        vec3 deMi = normalize(ojo - centro);
        float base = mix(0.45, 1.0, noche);
        luces += foco(px - en_pantalla(centro + m * vec3(-12.8, 4.2, -9.5)), max(1.3, 0.8 * px1), vec3(1.0, 0.10, 0.08)) * base * smoothstep(0.75, 0.2, dot(deMi, m[0]));
        luces += foco(px - en_pantalla(centro + m * vec3(12.8, 4.2, -9.5)), max(1.3, 0.8 * px1), vec3(0.10, 1.0, 0.35)) * base * smoothstep(-0.75, -0.2, dot(deMi, m[0]));
        luces += foco(px - en_pantalla(centro + m * vec3(0.0, 7.6, -9.8)), max(1.5, 1.0 * px1), mix(vec3(1.0, 0.12, 0.08), vec3(1.0, 0.62, 0.08), step(0.01, a[2].w))) * latido * (0.75 + a[2].w) * base;
        if (centro.y > 6.0) for (float g = -1.0; g < 2.0; g += 2.0) luces += foco(px - en_pantalla(centro + m * vec3(12.8 * g, 4.4, -9.5)), max(1.5, 0.9 * px1), vec3(1.0)) * destella * base * 0.8;
        if (motor > 0.01) {
            float atras = smoothstep(-0.35, 0.5, dot(deMi, -m[2]));
            vec3 lin = mix(tono * tono, vec3(0.35, 0.65, 1.0), 0.35);
            for (float g = -1.0; g < 2.0; g += 2.0) {
                vec3 boca = centro + m * vec3(4.35 * g, 1.15, -11.9), fin2 = boca - m[2] * (4.0 + 34.0 * motor);
                if (boca.z < 25.0 || fin2.z < 25.0) continue;
                luces += flama(px, en_pantalla(boca), en_pantalla(fin2), max(1.6, 1.7 * px1), max(0.9, 0.7 * px1), lin) * motor * (0.55 + 0.45 * atras);
                luces += foco(px - en_pantalla(boca), max(1.8, 1.9 * px1), mix(lin, vec3(0.9, 0.95, 1.0), 0.5)) * motor * atras * 0.9;
            }
        }
    }
    c += luces;
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
