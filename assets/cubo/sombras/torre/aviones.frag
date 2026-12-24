#version 440
/*
    Los aviones de la torre de Cabinas, encima del campo ya dibujado (campo.frag): uno por cabina. Son de
    volumen: se busca su forma punto por punto, solo en el pedacito de pantalla que ocupa cada uno.

    Cada avión llega en una matriz, por columnas:
        x, y, z, rumbo          en metros; el rumbo, desde el fondo hacia la derecha
        cabeceo, alabeo, faros, si existe
        color de su cabina, y cuánto parpadea en ámbar
        tren abajo, la fase de sus luces, 0, 0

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
    vec4 pista;
    float tiempo;
    mat4 a0;
    mat4 a1;
    mat4 a2;
    mat4 a3;
    mat4 a4;
    mat4 a5;
};
layout(binding = 1) uniform sampler2D campo;

const float R = 19.0;       // la esfera en la que cabe un avión

mat4 avion(int i) { return i == 0 ? a0 : i == 1 ? a1 : i == 2 ? a2 : i == 3 ? a3 : i == 4 ? a4 : a5; }

// Las tres direcciones del avión: a su derecha, hacia su techo y hacia su nariz.
mat3 ejes(mat4 a)
{
    float r = a[0].w, c = a[1].x, l = a[1].y;
    vec3 nariz = vec3(sin(r) * cos(c), sin(c), cos(r) * cos(c));
    vec3 derecha = vec3(cos(r), 0.0, -sin(r)), techo = cross(nariz, derecha);
    return mat3(derecha * cos(l) - techo * sin(l), techo * cos(l) + derecha * sin(l), nariz);
}

float caja(vec3 p, vec3 m) { vec3 q = abs(p) - m; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0); }

// Qué tan lejos queda, y qué es: 1 fuselaje, 2 ala, 3 motor, 4 deriva, 5 rueda.
vec2 forma(vec3 p, float tren)
{
    float x = abs(p.x), z = p.z;
    // El fuselaje: redondo, chato de la nariz y con la cola que sube.
    float nariz = clamp((z - 9.5) / 7.0, 0.0, 1.0), cola = clamp((-5.0 - z) / 12.0, 0.0, 1.0);
    float radio = 2.35 * sqrt(max(1.0 - nariz * nariz, 0.0)) * (1.0 - 0.86 * cola * cola * (1.5 - 0.5 * cola));
    vec2 q = vec2(p.x, p.y - 1.55 * cola * cola + 0.45 * nariz * nariz);
    vec2 d = vec2(max(length(q) - max(radio, 0.02), abs(z) - 16.8) * 0.72, 1.0);
    // Las alas, hacia atrás y un poco hacia arriba, con la punta doblada.
    float ax = clamp((x - 1.6) / 13.4, 0.0, 1.0), adelante = 4.6 - 6.4 * ax, atras = -2.6 - 1.6 * ax;
    float sube = -1.15 + 1.25 * ax + 2.0 * smoothstep(0.93, 1.0, ax);
    float ala = max(max(abs(p.y - sube) - mix(0.52, 0.15, ax) - 0.55 * smoothstep(0.95, 1.0, ax), max(z - adelante, atras - z) * 0.84), x - 15.0) * 0.72;
    if (ala < d.x) d = vec2(ala, 2.0);
    // Los motores, colgados.
    vec3 m = vec3(x - 5.3, p.y + 1.95, z - 3.2);
    float motor = max(length(m.xy) - 1.22 + 0.18 * smoothstep(0.0, 2.4, -m.z), abs(m.z) - 2.3);
    motor = max(motor, -max(length(m.xy) - 0.98, 1.2 - m.z)) * 0.85;
    if (motor < d.x) d = vec2(motor, 3.0);
    // La cola.
    float ex = clamp((x - 0.4) / 5.4, 0.0, 1.0);
    float plano = max(max(abs(p.y - 1.75 - 0.35 * ex) - 0.16, max(z + 12.4 + 2.6 * ex, -16.6 - 0.7 * ex - z) * 0.84), x - 5.8) * 0.8;
    if (plano < d.x) d = vec2(plano, 2.0);
    float dy = clamp((p.y - 1.2) / 6.8, 0.0, 1.0);
    float deriva = max(max(x - mix(0.30, 0.15, dy), max(z + 9.8 + 5.0 * dy, -16.0 - 2.0 * dy - z) * 0.80), max(p.y - 8.0, 0.8 - p.y)) * 0.8;
    if (deriva < d.x) d = vec2(deriva, 4.0);
    if (tren > 0.02) {
        vec3 r1 = vec3(x - 2.6, p.y + 3.3 * tren + 0.4, z + 1.2), r2 = vec3(p.x, p.y + 3.4 * tren + 0.3, z - 12.6);
        float rueda = min(max(length(r1.yz) - 0.72, abs(r1.x) - 0.42), max(length(r2.yz) - 0.55, abs(r2.x) - 0.36));
        rueda = min(rueda, min(caja(vec3(r1.x, p.y + 2.1, r1.z), vec3(0.14, 1.2 * tren, 0.14)), caja(vec3(p.x, p.y + 2.1, r2.z), vec3(0.12, 1.3 * tren, 0.12))));
        if (rueda < d.x) d = vec2(rueda, 5.0);
    }
    return d;
}

vec3 mira(vec3 p, float tren)
{
    vec2 e = vec2(0.045, 0.0);
    float d = forma(p, tren).x;
    return normalize(vec3(forma(p + e.xyy, tren).x, forma(p + e.yxy, tren).x, forma(p + e.yyx, tren).x) - d);
}

vec3 segun(float e, vec3 noche, vec3 azul, vec3 ocaso, vec3 dorada, vec3 dia)
{
    vec3 c = mix(noche, azul, smoothstep(-16.0, -6.0, e));
    c = mix(c, ocaso, smoothstep(-6.0, 0.0, e));
    c = mix(c, dorada, smoothstep(0.0, 9.0, e));
    return mix(c, dia, smoothstep(9.0, 28.0, e));
}

vec2 en_pantalla(vec3 p) { return vec2(medida.x * 0.5 + lejos * p.x / p.z, horizonte + lejos * (torre - p.y) / p.z); }

// Un foco visto de frente: su punto, su halo y, si es fuerte, sus picos.
vec3 foco(vec2 d, float r, vec3 c, float picos)
{
    float q = dot(d, d) / (r * r);
    vec3 s = c * (exp(-q * 4.0) * 1.8 + 0.30 * exp(-q * 0.55));
    if (picos > 0.0) s += c * picos * (exp(-abs(d.y) * 1.6) * exp(-abs(d.x) / (r * 4.5)) + 0.7 * exp(-abs(d.x) * 1.6) * exp(-abs(d.y) / (r * 3.0))) * 0.55;
    return s;
}

void main()
{
    vec2 px = qt_TexCoord0 * medida;
    vec3 c = texture(campo, qt_TexCoord0).rgb;
    vec3 d = normalize(vec3((px.x - medida.x * 0.5) / lejos, (horizonte - px.y) / lejos, 1.0)), ojo = vec3(0.0, torre, 0.0);
    float e = radians(sol), noche = smoothstep(2.0, -9.0, sol);
    vec3 haciaSol = normalize(vec3(sin(rumbo) * cos(e), max(sin(e), 0.12), cos(rumbo) * cos(e)));
    vec3 luzSol = segun(sol, vec3(0), vec3(0.02), vec3(0.90, 0.42, 0.20), vec3(1.50, 1.05, 0.64), vec3(1.45, 1.38, 1.24));
    vec3 ambiente = segun(sol, vec3(0.070, 0.072, 0.135), vec3(0.165, 0.150, 0.280), vec3(0.42, 0.33, 0.42), vec3(0.46, 0.46, 0.52), vec3(0.52, 0.57, 0.66));
    vec3 haz = vec3(0), luces = vec3(0);
    float cerca = 1e9;
    vec3 suelo = d.y < 0.0 ? ojo + d * (torre / -d.y) : vec3(0);

    for (int i = 0; i < 6; ++i) {
        mat4 a = avion(i);
        if (a[1].w < 0.5) continue;
        vec3 centro = a[0].xyz;
        if (centro.z < 30.0) continue;
        mat3 m = ejes(a);
        vec3 tono = a[2].rgb;

        // Su sombra en el suelo, o el suelo que alumbra con sus faros.
        if (d.y < 0.0) {
            // Con el sol bajo no se aleja: la sombra que se despega de las llantas parece de un avión volando.
            vec3 cae = centro - haciaSol * (centro.y / max(haciaSol.y, 0.66));
            vec2 s = suelo.xz - mix(cae.xz, centro.xz, noche);
            if (dot(s, s) < 1200.0) {
                vec2 eje = vec2(sin(a[0].w), cos(a[0].w)), q = vec2(s.x * eje.y - s.y * eje.x, dot(s, eje));
                float bajo = exp(-centro.y * 0.05), blando = 0.7 + centro.y * 0.09;
                float cuerpo = smoothstep(blando, -blando, length(q * vec2(1.0, 0.135)) - 2.2);
                float ax = clamp((abs(q.x) - 1.6) / 13.4, 0.0, 1.0);
                float ala = smoothstep(blando, -blando, max(max(q.y - (4.6 - 6.4 * ax), (-2.6 - 1.6 * ax) - q.y), abs(q.x) - 15.0));
                c *= 1.0 - max(cuerpo, ala) * mix(0.62, 0.40, noche) * bajo;
            }
            if (a[1].z > 0.01) {
                vec2 q = suelo.xz - centro.xz, eje = vec2(sin(a[0].w), cos(a[0].w));
                float frente = dot(q, eje), lado = q.x * eje.y - q.y * eje.x, abre = 5.0 + max(frente, 0.0) * 0.20;
                haz += vec3(1.0, 0.95, 0.84) * a[1].z * smoothstep(10.0, 34.0, frente) * exp(-max(frente, 0.0) / 62.0) * exp(-lado * lado / (abre * abre)) * exp(-centro.y * 0.030);
            }
        }

        // El avión: solo donde su esfera tapa este pixel.
        vec3 o = ojo - centro;
        float b = dot(o, d), k = b * b - dot(o, o) + R * R;
        if (k > 0.0 && -b - sqrt(k) < cerca) {
            float t = max(-b - sqrt(k), 0.0), fin = -b + sqrt(k), tren = a[3].x, id = 0.0, roza = 1e9;
            for (int j = 0; j < 56; ++j) {
                vec2 f = forma((o + d * t) * m, tren);
                roza = min(roza, f.x);
                if (f.x < 0.02 + t * 0.00006) { id = f.y; break; }
                t += f.x;
                if (t > fin) break;
            }
            if (id > 0.0 && t < cerca) {
                cerca = t;
                vec3 l = (o + d * t) * m, n = m * mira(l, tren);
                vec3 blanco = vec3(0.90, 0.91, 0.94), piel = blanco;
                float ventanas = 0.0;
                if (id == 1.0) {
                    piel = mix(blanco, tono * 0.92, smoothstep(0.25, 0.10, abs(l.y + 0.35 + 0.012 * l.z)) * step(l.z, 14.0));
                    piel = mix(piel, tono, smoothstep(-8.6, -9.0, l.z - 0.75 * l.y));
                    piel = mix(piel, vec3(0.62, 0.64, 0.70), smoothstep(-1.15, -1.5, l.y));
                    float cuadro = length(vec2(fract(l.z / 1.05) - 0.5, (l.y - 0.62) * 1.25));
                    ventanas = smoothstep(0.34, 0.24, cuadro) * step(-10.0, l.z) * step(l.z, 11.0);
                    float cabina = step(12.9, l.z) * smoothstep(0.10, 0.26, l.y + 0.12 * (l.z - 12.9)) * smoothstep(1.45, 1.25, l.y + 0.10 * (l.z - 12.9)) * step(abs(fract(l.x * 0.85 + 0.5) - 0.5), 0.45);
                    piel = mix(piel, vec3(0.045, 0.055, 0.085), max(ventanas, cabina));
                } else if (id == 2.0) piel = mix(vec3(0.72, 0.74, 0.79), tono, smoothstep(14.1, 14.3, abs(l.x)));
                else if (id == 3.0) piel = l.z > 5.2 ? vec3(0.07) : tono * 0.95;
                else if (id == 4.0) {
                    // En la deriva, la galaxia.
                    vec2 g = vec2(l.z + 14.9, l.y - 5.0) * mat2(0.86, 0.50, -0.50, 0.86) / vec2(1.55, 0.80);
                    float ra = length(g), an = atan(g.y, g.x);
                    piel = mix(tono, vec3(1.0), clamp(exp(-ra * 1.6) * (0.55 + 0.45 * cos(2.0 * an + 5.0 * log(ra + 0.1))) * 1.5 + exp(-ra * ra * 16.0), 0.0, 0.95));
                } else piel = vec3(0.05);
                float da = max(dot(n, haciaSol), 0.0), cieloA = 0.5 + 0.5 * n.y;
                vec3 h = normalize(haciaSol - d);
                float lustre = pow(max(dot(n, h), 0.0), 60.0), canto = pow(1.0 - max(dot(n, -d), 0.0), 3.0);
                // De noche lo alumbran los postes de la plataforma; en el aire, casi nada.
                vec3 postes = vec3(1.0, 0.86, 0.64) * noche * exp(-centro.y * 0.09) * (0.24 + 0.52 * max(dot(n, normalize(vec3(-0.25, 0.75, -0.60))), 0.0)) * smoothstep(420.0, 250.0, centro.z);
                vec3 s = piel * (ambiente * mix(0.62, 1.12, cieloA) + luzSol * da + postes) + (luzSol * 0.55 + postes * 0.35) * lustre + ambiente * canto * 0.35;
                s += vec3(1.0, 0.80, 0.50) * ventanas * mix(0.10, 0.95, noche);
                s = s * (1.0 + 0.10 * s) / (0.92 + 0.42 * s);
                s = pow(max(s, 0.0), vec3(1.0 / 1.75));
                c = s;
            } else if (id == 0.0 && t > fin - 0.01 && roza < t / lejos && t < cerca) {
                // La orilla: ni avión ni fondo.
                c = mix(c, tono * 0.35 + ambiente * 0.4, 0.45 * (1.0 - roza * lejos / t));
            }
        }

        // Sus luces. Las de las puntas se ven desde donde se deben ver: roja a su izquierda, verde a su derecha.
        float fase = fract(a[3].y), lejosD = max(centro.z, 60.0), px1 = lejos / lejosD;
        float destella = smoothstep(0.03, 0.0, abs(fase - 0.10)) + smoothstep(0.03, 0.0, abs(fase - 0.20)), latido = smoothstep(0.10, 0.0, abs(fase - 0.60));
        vec3 deMi = normalize(ojo - centro);
        float base = mix(0.30, 1.0, noche);
        luces += foco(px - en_pantalla(centro + m * vec3(-15.0, 0.9, -1.8)), max(1.3, 0.8 * px1), vec3(1.0, 0.10, 0.08), 0.0) * base * smoothstep(0.35, -0.2, dot(deMi, m[0])) * smoothstep(-0.75, -0.3, dot(deMi, m[2]));
        luces += foco(px - en_pantalla(centro + m * vec3(15.0, 0.9, -1.8)), max(1.3, 0.8 * px1), vec3(0.10, 1.0, 0.35), 0.0) * base * smoothstep(-0.35, 0.2, dot(deMi, m[0])) * smoothstep(-0.75, -0.3, dot(deMi, m[2]));
        luces += foco(px - en_pantalla(centro + m * vec3(0.0, 1.6, -17.0)), max(1.2, 0.7 * px1), vec3(1.0, 0.97, 0.90), 0.0) * base * 0.8 * smoothstep(0.2, -0.3, dot(deMi, m[2]));
        luces += foco(px - en_pantalla(centro + m * vec3(0.0, 2.7, 1.0)), max(1.5, 1.1 * px1), mix(vec3(1.0, 0.12, 0.08), vec3(1.0, 0.62, 0.08), step(0.01, a[2].w)), 0.0) * latido * (0.75 + a[2].w) * base;
        if (centro.y > 5.0) for (float g = -1.0; g < 2.0; g += 2.0) luces += foco(px - en_pantalla(centro + m * vec3(15.0 * g, 1.0, -2.0)), max(1.6, 1.0 * px1), vec3(1.0), 0.0) * destella * base * 0.9;
        float cara = smoothstep(0.30, 0.98, dot(deMi, m[2]));
        if (a[1].z > 0.01) luces += foco(px - en_pantalla(centro + m * vec3(0.0, -1.0, 14.0)), max(2.6, 2.3 * px1) * (0.6 + 0.8 * cara), vec3(1.0, 0.96, 0.86), 0.9 * cara) * a[1].z * (0.10 + 1.15 * cara) * mix(0.55, 1.0, noche);
    }
    c += haz * mix(0.05, 0.34, noche) * (0.35 + c);
    c += luces;
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
