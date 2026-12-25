#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    El mecanismo: un reloj por dentro, y a la hora. Los puentes, la platina y la esfera son una foto
    (modelos/calibre.py). Las ruedas también se fotografiaron, pero como discos enteros: aquí se les recortan
    los dientes y los rayos, y giran. El áncora, la espiral y las manecillas se dibujan aquí.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "comun.glsl"
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float ancora;            // de qué lado está: −1 o 1
    vec2 lienzo;
    vec4 cuarto;             // de qué color llega la luz
    vec4 giran;              // tercera rueda, escape, rueda de segundos y volante
    vec4 manecillas;         // horas, minutos y segundos, en vueltas; y qué tan rápido va el volante
};
layout(binding = 1) uniform sampler2D base;
layout(binding = 2) uniform sampler2D abajo;
layout(binding = 3) uniform sampler2D medio;
layout(binding = 4) uniform sampler2D arriba;
layout(binding = 5) uniform sampler2D alto;

// Las medidas de modelos/calibre.py, en milímetros
const vec3 OJO = vec3(1.80, -19.70, 56.30), MIRA = vec3(0.0, 0.10, 0.0);
const float ABRE = 0.26794919, TAU = 6.2831853;                                     // la tangente de medio ángulo: 30°
const vec2 VOLANTE = vec2(8.90, -2.40), ANCORA = vec2(3.10, -4.00), ESCAPE = vec2(0.20, -5.20);
const vec2 SEGUNDOS = vec2(0.30, -1.20), TERCERA = vec2(1.70, 3.60), ESFERA = vec2(-7.40, -0.20);
const vec2 SOL = vec2(-0.50, 0.58);                                                 // hacia dónde queda la luz, por cada milímetro de alto
const vec3 VENTANA = vec3(-0.467, 0.522, 0.714), TIRA = vec3(0.632, 0.632, 0.448), FRENTE = vec3(0.106, -0.799, 0.592);

vec2 gira(vec2 p, float a) { float c = cos(a), s = sin(a); return vec2(c * p.x - s * p.y, s * p.x + c * p.y); }
float caja(vec2 e, float r) { e += r; return length(max(e, vec2(0.0))) + min(max(e.x, e.y), 0.0) - r; }
float tramo(vec2 p, vec2 a, vec2 b, float ra, float rb) {
    vec2 q = p - a, l = b - a;
    float t = clamp(dot(q, l) / dot(l, l), 0.0, 1.0);
    return length(q - l * t) - mix(ra, rb, t);
}

// ── Siluetas ── Distancias con signo: adentro del metal es negativo.
float huecos(vec2 p, float k, float r0, float r1, float rayo) {
    float s = TAU / k, a = abs(mod(atan(p.y, p.x) + 0.5 * s, s) - 0.5 * s), r = length(p);
    return caja(vec2(abs(r - 0.5 * (r0 + r1)) - 0.5 * (r1 - r0), rayo - r * sin(0.5 * s - a)), min(0.28, 0.2 * (r1 - r0)));
}
float dientes(vec2 p, float r, float n, float hondo) {
    float u = abs(fract(atan(p.y, p.x) / TAU * n) - 0.5) * 2.0;
    return (length(p) - r + hondo * (smoothstep(0.34, 0.80, u) + 0.10 * u)) * 0.72;
}
float silueta(vec2 p, int cual) {
    float r = length(p);
    if (cual == 0)
        return max(dientes(p, 4.45, 84.0, 0.27), -huecos(p, 5.0, 0.95, 3.72, 0.21));
    if (cual == 1) {                                                                // el escape: quince dientes con su talón
        float u = fract(atan(p.y, p.x) / TAU * 15.0);
        float hondo = 0.60 * smoothstep(0.17, 0.22, u) * (1.0 - pow(smoothstep(0.40, 1.0, u), 1.7)) + 0.10 * (1.0 - smoothstep(0.0, 0.17, u)) * step(u, 0.17);
        return max((r - 2.30 + hondo) * 0.62, -huecos(p, 5.0, 0.52, 1.40, 0.10));
    }
    if (cual == 2)
        return max(dientes(p, 3.50, 72.0, 0.25), -huecos(p, 5.0, 0.88, 2.86, 0.18));
    return max(r - 5.0, -huecos(p, 3.0, 1.05, 4.40, 0.27));                         // el volante
}

// Lo que refleja un pedacito de metal pulido que mira hacia n
float brillo(vec3 n, vec3 v) {
    vec3 r = reflect(v, n);
    return 2.2 * smoothstep(0.84, 0.965, dot(r, VENTANA)) + 0.9 * smoothstep(0.90, 0.98, dot(r, TIRA)) + 0.5 * smoothstep(0.86, 0.97, dot(r, FRENTE)) + 0.10 + 0.10 * r.z;
}

// Cuánta luz llega a un punto que está a cierta altura: se la tapan las ruedas de más arriba.
float llega(vec2 p, float h) {
    float l = 1.0;
    if (h < 0.45)
        l *= 1.0 - 0.62 * smoothstep(0.10 + 0.22 * (0.5 - h), -0.10 - 0.10 * (0.5 - h), silueta(gira(p + SOL * (0.5 - h) - TERCERA, -giran.x), 0));
    if (h < 0.80)
        l *= 1.0 - 0.62 * smoothstep(0.08 + 0.22 * (0.9 - h), -0.08 - 0.08 * (0.9 - h), silueta(gira(p + SOL * (0.9 - h) - ESCAPE, -giran.y), 1));
    if (h < 1.25)
        l *= 1.0 - 0.62 * smoothstep(0.08 + 0.22 * (1.32 - h), -0.08 - 0.10 * (1.32 - h), silueta(gira(p + SOL * (1.32 - h) - SEGUNDOS, -giran.z), 2));
    if (h < 3.50)
        l *= 1.0 - 0.58 * smoothstep(0.06 + 0.20 * (3.6 - h), -0.06 - 0.12 * (3.6 - h), silueta(gira(p + SOL * (3.6 - h) - VOLANTE, -giran.w), 3));
    return l;
}

// ── Las manecillas ── De acero pavonado, a la Breguet: una manzanita hueca cerca de la punta.
float mano(vec2 q, float largo, float w0, float w1, float manzana, float radio) {
    float d = max(abs(q.y) - mix(w0, w1, clamp(q.x / largo, 0.0, 1.0)) * (1.0 - smoothstep(largo - 0.55, largo, q.x)), max(-q.x - 0.62, q.x - largo));
    if (radio > 0.0) {
        vec2 m = q - vec2(manzana, 0.0);
        d = max(min(d, length(m) - radio), radio * 0.58 - length(m - vec2(radio * 0.16, 0.0)));
    }
    return min(d, length(q) - w0 * 1.9);
}
void acero(inout vec3 c, vec2 q, float d, vec2 rumbo, vec3 v, float punto) {
    vec2 lado = vec2(-rumbo.y, rumbo.x) * sign(q.y);
    float b = brillo(normalize(vec3(lado * 0.42 * smoothstep(0.0, 0.03, abs(q.y)), 1.0)), v);
    vec3 azul = vec3(0.014, 0.046, 0.26) * (0.40 + 1.7 * b) + vec3(0.26, 0.34, 0.52) * b * b * 0.07;
    c = mix(c, azul * cuarto.rgb, smoothstep(0.6 * punto, -0.6 * punto, d));
}

void main() {
    vec2 f = cubre(qt_TexCoord0, lienzo);
    vec3 a = normalize(MIRA - OJO), u = normalize(cross(a, vec3(0.0, 0.0, 1.0))), w = cross(u, a);
    vec3 r = normalize(a + ABRE * ((2.0 * f.x - 1.0) * u + (1.0 - 2.0 * f.y) * 9.0 / 16.0 * w));
    #define EN(h) (OJO + r * (((h) - OJO.z) / r.z)).xy
    float punto = length(fwidth(EN(2.0))) * 0.7;

    float aqui = texture(alto, f).r * 7.5 - 1.5;                                    // a qué altura está lo que se ve
    vec3 c = estirada(texture(base, f).rgb) * cuarto.rgb * llega(EN(aqui), aqui);

    // ── Las ruedas ── de abajo hacia arriba
    for (int i = 0; i < 4; i++) {
        vec2 centro = i == 0 ? TERCERA : i == 1 ? ESCAPE : i == 2 ? SEGUNDOS : VOLANTE;
        float R = i == 0 ? 4.45 : i == 1 ? 2.30 : i == 2 ? 3.50 : 5.42;
        float z = i == 0 ? 0.70 : i == 1 ? 1.10 : i == 2 ? 1.54 : 3.98, grueso = i == 3 ? 0.38 : 0.21;
        float giro = i == 0 ? giran.x : i == 1 ? giran.y : i == 2 ? giran.z : giran.w;
        float seVe = smoothstep(z + 0.12, z - 0.02, aqui);

        if (i == 2) {                                                               // el áncora va encima del escape y debajo de los segundos
            vec2 q = gira(EN(1.12) - ANCORA, -0.085 * ancora);
            if (dot(q, q) < 32.0) {
                vec2 lejos = vec2(4.42, 1.22);
                float d = min(min(tramo(q, vec2(0.0), vec2(-1.36, 0.55), 0.24, 0.17), tramo(q, vec2(0.0), vec2(-0.58, -1.35), 0.24, 0.17)), tramo(q, vec2(0.0), lejos, 0.26, 0.11));
                vec2 k = q - lejos;                                                 // la horquilla
                d = min(d, max(abs(length(k - vec2(0.24, 0.066)) - 0.21) - 0.065, dot(k, vec2(0.964, 0.266)) - 0.27));
                vec2 e = vec2(0.02, 0.0);
                vec2 n = vec2(tramo(q + e.xy, vec2(0.0), lejos, 0.26, 0.11), tramo(q + e.yx, vec2(0.0), lejos, 0.26, 0.11)) - tramo(q, vec2(0.0), lejos, 0.26, 0.11);
                float filo = smoothstep(-0.10, -0.02, d);
                vec3 metal = vec3(0.60, 0.61, 0.63) * (brillo(normalize(vec3(n / e.x * filo * 0.8, 1.0)), r) + 0.16);
                float visto = smoothstep(1.45, 1.30, aqui);
                c = mix(c, metal * cuarto.rgb * llega(EN(1.12), 1.12), visto * smoothstep(0.6 * punto, -0.6 * punto, d));
                // Las paletas, de rubí
                for (int j = 0; j < 2; j++) {
                    vec2 l = j == 0 ? vec2(-1.44, 0.58) : vec2(-0.62, -1.43), m = normalize((ESCAPE - ANCORA) - l);
                    vec2 o = vec2(dot(q - l, m), dot(q - l, vec2(-m.y, m.x)));
                    float p = caja(abs(o - vec2(0.05, 0.0)) - vec2(0.33, 0.10), 0.03);
                    vec3 rojo = vec3(0.62, 0.012, 0.055) * (0.55 + 1.6 * smoothstep(-0.10, 0.02, o.y) * smoothstep(0.10, 0.04, o.y)) + 0.18 * smoothstep(0.03, 0.0, abs(o.y - 0.06));
                    c = mix(c, rojo * cuarto.rgb, visto * smoothstep(0.6 * punto, -0.6 * punto, p));
                }
            }
        }

        vec2 p = EN(z) - centro;
        if (dot(p, p) > (R + 0.5) * (R + 0.5) || seVe <= 0.0)
            continue;
        vec2 q = gira(p, -giro);
        float d = silueta(q, i), borra = 0.6 * punto + (i == 3 ? 0.010 * manecillas.w * length(p) * smoothstep(1.0, 1.6, length(p)) * step(length(p), 4.35) : 0.0);
        // El canto, que se asoma del lado de acá
        float canto = silueta(gira(EN(z - grueso) - centro, -giro), i);
        vec3 metal = i == 1 ? vec3(0.62, 0.63, 0.66) : i == 3 ? vec3(0.72, 0.42, 0.14) : vec3(0.66, 0.42, 0.13);
        float hay = smoothstep(borra, -borra, d);
        vec3 lado = metal * (0.10 + 0.34 * smoothstep(-1.0, 1.0, p.x / R)) * cuarto.rgb;
        c = mix(c, lado, seVe * smoothstep(borra, -borra, canto) * (1.0 - hay));
        if (hay <= 0.0 && i != 3)
            continue;
        vec3 cara = estirada(i < 2 ? texture(abajo, f).rgb : i == 2 ? texture(medio, f).rgb : texture(arriba, f).rgb) * cuarto.rgb;
        cara = mix(min(cara, metal * cuarto.rgb * 2.6), cara, 0.35) * (i == 1 ? 1.0 : 1.35) * llega(EN(z), z);
        // El bisel: mira hacia afuera de la orilla más cercana
        vec2 e = vec2(0.015, 0.0);
        vec2 n = gira(vec2(silueta(q + e.xy, i) - d, silueta(q + e.yx, i) - d) / e.x, giro);
        float filo = smoothstep(i == 3 ? -0.10 : -0.075, -0.02, d);
        cara = mix(cara, metal * brillo(normalize(vec3(n, 0.9)), r) * cuarto.rgb, filo * 0.85);
        c = mix(c, cara, hay * seVe);

        if (i == 3) {                                                               // sus doce tornillos de oro
            float an = mod(atan(q.y, q.x) + 0.2617994, 0.5235988) - 0.2617994, l = length(q);
            vec2 s = vec2(l * cos(an) - 5.13, l * sin(an));
            float t = length(s) - 0.25;
            vec2 m = gira(gira(s, atan(q.y, q.x) - an), giro);
            vec3 cabeza = vec3(0.86, 0.55, 0.17) * brillo(normalize(vec3(m * 3.2, 1.0)), r) * cuarto.rgb;
            cabeza *= 1.0 - 0.75 * smoothstep(0.045 + punto, 0.045, abs(s.y)) * step(-0.25, s.x);
            c = mix(c, cabeza, seVe * smoothstep(0.6 * punto, -0.6 * punto, t));

            // ── La espiral ── respira: se aprieta y se afloja con cada vaivén
            vec2 h = EN(4.35) - VOLANTE;
            float rr = length(h), vueltas = 9.0 + giro / TAU, paso = 2.05 / vueltas;
            float donde = vueltas * (1.0 - (rr - 1.20) / 2.05) + (atan(h.y, h.x) - 2.2) / TAU;
            float hilo = abs(fract(donde + 0.5) - 0.5) * paso;
            float dentro = smoothstep(1.10, 1.20, rr) * smoothstep(3.26, 3.22, rr);
            vec2 hs = EN(4.0) + SOL * 0.30 - VOLANTE;
            float rs = length(hs), ds = vueltas * (1.0 - (rs - 1.20) / 2.05) + (atan(hs.y, hs.x) - 2.2) / TAU;
            float sombra = smoothstep(0.075, 0.0, abs(fract(ds + 0.5) - 0.5) * paso) * smoothstep(1.1, 1.2, rs) * smoothstep(3.26, 3.2, rs);
            float libre = smoothstep(4.62, 4.40, aqui);
            c *= 1.0 - 0.42 * sombra * libre;
            float luce = abs(dot(h / rr, normalize(vec2(-0.62, 0.78))));
            vec3 pavon = mix(vec3(0.05, 0.12, 0.42), vec3(0.62, 0.72, 0.95), pow(luce, 7.0)) * (0.55 + 1.3 * pow(luce, 3.0));
            c = mix(c, pavon * cuarto.rgb, libre * dentro * smoothstep(0.024 + 0.8 * punto, 0.024 - 0.2 * punto, hilo));
        }
    }

    // ── La hora ──
    vec2 cara = EN(2.60) - ESFERA;
    if (dot(cara, cara) < 32.0) {
        for (int i = 0; i < 3; i++) {
            float vuelta = (i == 0 ? manecillas.z : i == 1 ? manecillas.x : manecillas.y) * TAU, h = i == 0 ? 0.16 : i == 1 ? 0.34 : 0.50;
            vec2 rumbo = vec2(sin(vuelta), cos(vuelta)), eje = i == 0 ? ESFERA - vec2(0.0, 2.725) : ESFERA;
            vec2 p = EN(2.60) + SOL * h - eje, q = EN(2.60 + h) - eje;
            vec2 s = vec2(dot(p, rumbo), dot(p, vec2(-rumbo.y, rumbo.x))), m = vec2(dot(q, rumbo), dot(q, vec2(-rumbo.y, rumbo.x)));
            float ds, dm;
            if (i == 0) {
                ds = min(tramo(s, vec2(-0.42, 0.0), vec2(1.22, 0.0), 0.040, 0.018), length(s) - 0.12);
                dm = min(tramo(m, vec2(-0.42, 0.0), vec2(1.22, 0.0), 0.040, 0.018), length(m) - 0.12);
            } else {
                float largo = i == 1 ? 3.02 : 4.73, w0 = i == 1 ? 0.145 : 0.115, w1 = i == 1 ? 0.075 : 0.048, d0 = i == 1 ? 1.97 : 3.45, rm = i == 1 ? 0.40 : 0.33;
                ds = mano(s, largo, w0, w1, d0, rm);
                dm = mano(m, largo, w0, w1, d0, rm);
            }
            c *= 1.0 - 0.42 * smoothstep(0.05 + 0.10 * h, -0.05 - 0.05 * h, ds);
            acero(c, m, dm, rumbo, r, punto);
        }
        vec2 q = EN(3.18) - ESFERA;
        c = mix(c, vec3(0.86, 0.55, 0.17) * brillo(normalize(vec3(q * 3.0, 1.0)), r) * cuarto.rgb, smoothstep(0.6 * punto, -0.6 * punto, length(q) - 0.15));
    }

    c *= 1.0 + 0.012 * (azar(qt_TexCoord0 * lienzo) - 0.5);
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
