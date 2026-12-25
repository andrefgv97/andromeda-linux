#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    El planetario: de qué está hecho lo que se mueve. Cada planeta es la bola de su metal y refleja el
    laboratorio, la mesa, el Sol y a los demás. Sale luz de verdad; la revela revelado.frag.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "planetario.glsl"
layout(location = 0) in vec2 uv;
layout(location = 1) in vec3 lugar;
layout(location = 0) out vec4 fragColor;
layout(binding = 1) uniform sampler2D cuarto;
layout(binding = 2) uniform sampler2D mesa;
layout(binding = 3) uniform sampler2D rayo;

vec3 estirada(vec3 c) { vec3 x = pow(c, vec3(2.2)); return x / max(vec3(1.0) - x, 0.012); }
vec4 bola(int i) { return i < 4 ? bolas[i] : grandes[i - 4]; }

float azar(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
float ruido(vec3 p) {
    vec3 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(azar(i), azar(i + vec3(1, 0, 0)), f.x), mix(azar(i + vec3(0, 1, 0)), azar(i + vec3(1, 1, 0)), f.x), f.y),
               mix(mix(azar(i + vec3(0, 0, 1)), azar(i + vec3(1, 0, 1)), f.x), mix(azar(i + vec3(0, 1, 1)), azar(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
float nubes(vec3 p) { return ruido(p) * 0.55 + ruido(p * 2.03) * 0.28 + ruido(p * 4.1) * 0.17; }

// Lo que se ve desde p mirando hacia r, con qué tan borroso.
vec3 ve(vec3 p, vec3 r, float nivel, bool conBolas) {
    vec3 c;
    if (r.z > 0.0) {
        float f = acos(clamp(r.z, 0.0, 1.0)) / PI;
        c = estirada(textureLod(cuarto, 0.5 + min(f, 0.492) * vec2(r.x, -r.y) / max(length(r.xy), 1e-4), nivel).rgb);
    }
    if (r.z < 0.06) {
        vec3 q = p + r * (max(p.z, 0.001) / max(-r.z, 0.02));
        vec2 f = enFoto(q).xy;
        float cabe = smoothstep(0.0, 0.08, min(min(f.x, 1.0 - f.x), min(f.y, 1.0 - f.y))) * step(0.3, dot(q - OJO, alfrente()));
        vec3 abajo = mix(vec3(0.030, 0.026, 0.028), vec3(0.42, 0.27, 0.15), dia);
        if (cabe > 0.0) abajo = mix(abajo, estirada(textureLod(mesa, f, nivel + 1.0).rgb) + estirada(textureLod(rayo, f, nivel + 1.0).rgb), cabe);
        c = r.z > 0.0 ? mix(abajo, c, smoothstep(0.0, 0.06, r.z)) : abajo;
    }
    if (conBolas) {
        float cerca = 1e9;
        for (int i = 0; i < 8; i++) {
            vec4 s = bola(i);
            vec3 d = s.xyz - p;
            float t = dot(d, r);
            if (t < s.w * 1.2 || t > cerca) continue;
            float falta = sqrt(max(dot(d, d) - t * t, 0.0)), suave = t * (0.010 + 0.05 * nivel);
            float k = smoothstep(s.w + suave, s.w - suave, falta);
            if (k <= 0.0) continue;
            vec3 suyo = i == 7 ? mix(vec3(9.0, 5.2, 1.7), vec3(0.95, 0.66, 0.24), dia) * (0.55 + 0.45 * (1.0 - falta / s.w))
                               : mix(vec3(0.16, 0.13, 0.11), vec3(0.50, 0.46, 0.42), dia) * (0.45 + 0.8 * max(r.z * -0.4 + 0.4, 0.0));
            c = mix(c, suyo, k);
            cerca = t;
        }
    }
    return c;
}

// Cuánto tapan las demás bolas la luz que viene de l.
float tapa(vec3 p, vec3 l, float hasta, float ancho, int yo) {
    float s = 1.0;
    for (int i = 0; i < 7; i++) {
        if (i == yo) continue;
        vec4 b = bola(i);
        vec3 d = b.xyz - p;
        float t = dot(d, l);
        if (t < 0.002 || t > hasta) continue;
        float falta = sqrt(max(dot(d, d) - t * t, 0.0));
        s = min(s, smoothstep(b.w - ancho * t, b.w + ancho * t + 1e-5, falta));
    }
    return s;
}

vec3 metalDe(int m) {
    return m == 0 ? vec3(0.80, 0.82, 0.85) : m == 1 ? vec3(0.95, 0.52, 0.33) : m == 2 ? vec3(0.04) : m == 3 ? vec3(0.95, 0.94, 0.91)
         : m == 4 ? vec3(0.44, 0.41, 0.39) : m == 5 ? vec3(0.80, 0.77, 0.70) : m == 6 ? vec3(0.40, 0.43, 0.48) : vec3(0.92, 0.66, 0.30);
}

void main() {
    int m = int(metal + 0.5);
    vec3 d = normalize(lugar - OJO), P, N;
    float a = 1.0, punto = 2.0 * ABRE / (descubre(vec2(1.0, 0.5)).x - descubre(vec2(0.0, 0.5)).x) / lienzo.x;
    float curva = 1.0;
    if (pieza < 0.5) {
        vec3 o = OJO - aqui.xyz;
        float b = dot(o, d), l2 = dot(o, o), falta = sqrt(max(l2 - b * b, 0.0));
        a = clamp((aqui.w - falta) / (punto * -b) + 0.5, 0.0, 1.0);
        if (a <= 0.0) discard;
        P = OJO + d * (-b - sqrt(max(b * b - l2 + aqui.w * aqui.w, 0.0)));
        N = normalize(P - aqui.xyz);
        curva = 1.0 / aqui.w;
    } else if (pieza < 1.5) {
        vec3 eje = normalize(alla.xyz - aqui.xyz), lado = normalize(cross(eje, d));
        float v = clamp(uv.y, -1.0, 1.0), z = sqrt(1.0 - v * v);
        a = clamp((1.0 - abs(uv.y)) / max(fwidth(uv.y), 1e-5) + 0.5, 0.0, 1.0);
        N = normalize(lado * v + normalize(cross(eje, lado) * sign(-dot(cross(eje, lado), d))) * z);
        P = lugar;
        curva = 1.0 / aqui.w;
    } else {
        N = normalize(alla.xyz);
        if (dot(N, d) > 0.0) N = -N;
        P = lugar;
        float r = uv.y, f = max(fwidth(r), 1e-5);
        a = clamp((r - 0.64) / f + 0.5, 0.0, 1.0) * clamp((1.0 - r) / f + 0.5, 0.0, 1.0) * (1.0 - 0.94 * smoothstep(f, 0.0, abs(r - 0.845) - 0.012));
        if (a <= 0.0) discard;
        // Los surcos de los anillos, como los de un disco.
        vec3 fuera = normalize(P - aqui.xyz);
        N = normalize(N + fuera * 0.05 * sin(r * 260.0) * clamp(0.02 / (f * 40.0), 0.0, 1.0));
        curva = 2.0;
    }

    // Su propio cuerpo: girado e inclinado.
    vec3 base = metalDe(m), luz_ = vec3(0.0);
    float nivel = m == 0 ? 0.0 : m == 1 ? 1.2 : m == 2 ? 0.2 : m == 3 ? 1.0 : m == 4 ? 3.0 : m == 5 ? 1.7 : m == 6 ? 3.6 : 1.5;
    vec3 difusa = vec3(0.0);
    if (pieza < 0.5) {
        float c = cos(gira), s = sin(gira), ci = 0.93, si = 0.3676;
        vec3 n = vec3(N.x, N.y * ci - N.z * si, N.y * si + N.z * ci);
        n = vec3(n.x * c + n.y * s, n.y * c - n.x * s, n.z);
        float lat = asin(clamp(n.z, -1.0, 1.0)), lon = atan(n.y, n.x), fino = clamp(aqui.w / (punto * length(P - OJO)) / 60.0, 0.15, 1.0);
        if (m == 0) {                               // azogue: tiembla
            N = normalize(N + 0.05 * vec3(sin(n.x * 9.0 + reloj * 1.3), sin(n.y * 8.0 - reloj), sin(n.z * 10.0 + reloj * 0.8)));
        } else if (m == 1) {                        // cobre martillado
            vec3 q = n * 9.0, i = floor(q);
            N = normalize(N + 0.22 * fino * (vec3(ruido(q), ruido(q + 7.0), ruido(q + 13.0)) - 0.5));
            base *= 0.80 + 0.35 * nubes(n * 3.0);
        } else if (m == 2) {                        // la Tierra: esmalte azul, con tierras y meridianos de oro
            float t = smoothstep(0.50, 0.53, nubes(n * 2.1 + 3.0)), g = min(abs(fract(lon / TAU * 12.0 + 0.5) - 0.5) / 12.0 * TAU * cos(lat), abs(fract(lat / PI * 6.0 + 0.5) - 0.5) / 6.0 * PI);
            float raya = max(t, smoothstep(0.022, 0.012, g));
            base = mix(vec3(0.045), vec3(0.98, 0.70, 0.30), raya);
            difusa = mix(vec3(0.012, 0.060, 0.30), vec3(0.0), raya);
            nivel = mix(0.2, 1.6, raya);
        } else if (m == 3) {                        // la Luna: plata con sus mares
            float mar = nubes(n * 2.6);
            base *= mix(0.62, 1.0, smoothstep(0.42, 0.56, mar));
            N = normalize(N + 0.25 * fino * (vec3(ruido(n * 11.0), ruido(n * 11.0 + 9.0), ruido(n * 11.0 + 19.0)) - 0.5));
        } else if (m == 4) {                        // hierro forjado, con algo de óxido
            float o = smoothstep(0.48, 0.70, nubes(n * 3.4 + 5.0));
            base = mix(base, vec3(0.34, 0.15, 0.08), o * 0.75);
            difusa = vec3(0.16, 0.050, 0.022) * o;
            N = normalize(N + 0.30 * fino * (vec3(ruido(n * 13.0), ruido(n * 13.0 + 9.0), ruido(n * 13.0 + 19.0)) - 0.5));
        } else if (m == 5) {                        // estaño torneado: bandas, y su mancha
            float tuerce = 0.10 * (nubes(vec3(cos(lon) * 2.0, sin(lon) * 2.0, lat * 5.0)) - 0.5);
            float banda = sin((lat + tuerce) * 17.0) * 0.5 + 0.5;
            vec2 e = vec2(atan(sin(lon - 1.0), cos(lon - 1.0)) * cos(lat) / 0.40, (lat + 0.36) / 0.20);
            float ojo = smoothstep(1.05, 0.90, length(e));
            base = mix(mix(vec3(0.55, 0.47, 0.38), vec3(0.93, 0.90, 0.83), smoothstep(0.25, 0.75, banda)), vec3(0.72, 0.34, 0.20), ojo * 0.85);
            nivel = mix(2.6, 1.2, smoothstep(0.25, 0.75, banda));
            N = normalize(N + 0.10 * cos((lat + tuerce) * 17.0) * vec3(0.0, 0.0, 1.0) * fino + 0.012 * sin(lat * 210.0) * vec3(0.0, 0.0, 1.0) * fino);
        } else if (m == 6) {                        // plomo: opaco, con bandas apenas
            base *= 0.86 + 0.22 * sin(lat * 13.0) + 0.25 * (nubes(n * 5.0) - 0.5);
            difusa = vec3(0.030, 0.034, 0.040);
        }
    }

    vec3 R = reflect(d, N);
    float f = pow(1.0 - clamp(-dot(d, N), 0.0, 1.0), 5.0);
    vec3 F = base + (1.0 - base) * f * (nivel > 2.5 ? 0.35 : 1.0);
    float chico = log2(max(120.0 * punto * length(P - OJO) * curva, 1.0));
    vec3 c = ve(P + N * 0.0005, R, max(nivel, chico), pieza < 0.5) * F;
    // La luz de la ventana le pega derecho; y de noche, la del Sol, que es lámpara.
    int yo = pieza < 0.5 ? int(alla.w + 0.5) : -1;
    float s = tapa(P, RAYO, 9.0, 0.02, yo);
    vec3 rayoLuz = mix(vec3(0.42, 0.52, 0.80) * 1.7, vec3(1.0, 0.90, 0.72) * 4.0, dia);
    vec3 H = normalize(RAYO - d);
    float filo = exp2(9.5 - nivel * 1.6);
    c += rayoLuz * s * (F * pow(max(dot(N, H), 0.0), filo) * filo * 0.030 + difusa) * smoothstep(-0.05, 0.15, dot(N, RAYO));
    vec3 al = grandes[3].xyz - P;
    float lejos = length(al);
    al /= lejos;
    float eclipse = tapa(P, al, lejos - grandes[3].w, 0.10, yo);
    vec3 lampara = mix(vec3(1.0, 0.60, 0.22) * 0.050, vec3(0.0), dia) / (lejos * lejos) * eclipse;
    c += lampara * max(dot(N, al), 0.0) * (difusa + F * (0.10 + 0.10 * nivel)) * 0.9;
    c += difusa * mix(vec3(0.20, 0.17, 0.16), vec3(0.75, 0.72, 0.68), dia);
    // Abajo de la bola llega menos luz.
    if (pieza < 0.5) c *= 0.62 + 0.38 * smoothstep(-0.9, 0.5, N.z);
    fragColor = vec4(c, 1.0) * a * qt_Opacity;
}
