#version 440
/*
    La cámara donde flota el oído: el conducto de la espiral visto por dentro. El panal del tema se
    enrosca y se aleja hacia el centro; algunas celdas se encienden cuando les llega una señal.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float reloj;
    float proporcion;
    vec2 centro;
    vec2 puntero;
    vec4 vidrio;
    vec4 viva;
};
const float TAU = 6.2831853;

float azar(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

// Un panal: x, la distancia a la orilla de la celda; yz, cuál es.
vec3 panal(vec2 p) {
    const vec2 s = vec2(1.0, 1.7320508);
    vec4 c = floor(vec4(p, p - vec2(0.5, 0.8660254)) / s.xyxy) + 0.5;
    vec4 h = vec4(p - c.xy * s, p - (c.zw + 0.5) * s);
    vec2 d = dot(h.xy, h.xy) < dot(h.zw, h.zw) ? h.xy : h.zw;
    vec2 cual = dot(h.xy, h.xy) < dot(h.zw, h.zw) ? c.xy : c.zw + 9.5;
    d = abs(d);
    return vec3(0.5 - max(dot(d, vec2(0.5, 0.8660254)), d.x), cual);
}

void main() {
    vec2 p = (qt_TexCoord0 - centro) * vec2(proporcion, 1.0);
    p += puntero * vec2(0.020, 0.014);
    // El conducto no es redondo del todo.
    p *= mat2(cos(0.5), sin(0.5), -sin(0.5), cos(0.5));
    p.y *= 1.16 + 0.03 * sin(reloj * 0.09);
    float r = max(length(p), 0.002), a = atan(p.y, p.x), l = log(r);
    float hondo = smoothstep(0.02, 0.85, r);

    const float N = 34.0;
    float tuerce = a / TAU + l * 0.085 + reloj * 0.0012;
    vec2 q = vec2(tuerce * N, (l - reloj * 0.006) * N / TAU - a / TAU * 0.0);
    vec3 h = panal(q);
    // La línea de la celda, con su filo y su halo; más gruesa mientras más cerca.
    float px = fwidth(l) * N / TAU + 0.0005;
    float linea = smoothstep(0.020 + px * 1.2, 0.020 - px * 0.2, h.x) * 0.75 + exp(-h.x * 15.0) * 0.26;
    vec3 fina = panal(q * 3.0 + 4.0);
    float menuda = smoothstep(0.030 + px * 3.6, 0.0, fina.x) * 0.16 * smoothstep(0.24, 0.8, r);

    // Costillas: el conducto se angosta y se ensancha, y la luz del centro las pega de canto.
    float c1 = 0.5 + 0.5 * cos((l * 3.1 + a * 0.9) - reloj * 0.030);
    float costilla = 0.42 + 0.58 * smoothstep(0.0, 1.0, c1);
    float canto = exp(-pow((c1 - 0.965) / 0.035, 2.0)) * 0.26 * smoothstep(0.12, 0.55, r);

    // Las señales: una celda se enciende y contagia un poco a sus vecinas al apagarse.
    float suerte = azar(h.yz + 3.0), turno = reloj * 0.16 + suerte * 19.0;
    float prende = step(0.90, azar(h.yz + floor(turno) * 1.7)) * exp(-fract(turno) * 5.0) * smoothstep(0.10, 0.4, r);
    float relleno = prende * smoothstep(0.0, 0.42, h.x);

    vec3 c = mix(vec3(0.001, 0.008, 0.002), vec3(0.006, 0.040, 0.008), hondo) * costilla;
    c += vidrio.rgb * (linea * 0.105 + menuda * 0.26) * mix(0.06, 1.0, hondo) * (0.35 + 0.65 * costilla);
    c += vidrio.rgb * canto * 0.16;
    c += mix(vidrio.rgb, viva.rgb, 0.6) * relleno * 0.15;
    // El resplandor del oído sobre las paredes.
    float late = 0.86 + 0.14 * sin(reloj * 0.9);
    c += vidrio.rgb * exp(-r * r * 9.0) * 0.050 * late;

    // Motas que flotan en el líquido.
    for (float i = 0.0; i < 3.0; i += 1.0) {
        vec2 m = (qt_TexCoord0 * vec2(proporcion, 1.0) + puntero * 0.012 * (i + 1.0)) * (7.0 + 5.0 * i) + vec2(reloj * 0.020 * (1.0 + i * 0.4), -reloj * 0.034 + i * 7.3);
        vec2 celda = floor(m), d = fract(m) - 0.5;
        vec2 lugar = (vec2(azar(celda + i * 3.0), azar(celda + 17.0 + i)) - 0.5) * 0.7;
        lugar += 0.10 * vec2(sin(reloj * 0.4 + celda.x * 5.0), cos(reloj * 0.33 + celda.y * 7.0));
        float t = 0.012 + 0.028 * azar(celda + 5.0);
        float g = length(d - lugar) / t;
        c += mix(vidrio.rgb, viva.rgb, 0.3) * step(0.62, azar(celda + 31.0)) * (exp(-g * g * 0.7) * 0.34 + exp(-g * 0.55) * 0.05);
    }

    vec2 v = qt_TexCoord0 - 0.5;
    c *= 1.0 - 0.72 * smoothstep(0.36, 0.86, length(v * vec2(1.0, 0.92)));
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
