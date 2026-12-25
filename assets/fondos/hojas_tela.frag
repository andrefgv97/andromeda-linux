#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    La tela de «Sombra de hojas»: lino tejido hilo por hilo, con sus dobleces, y la etiqueta de cuero cosida.
    Se dibuja una sola vez. Sale su relieve (hacia dónde mira cada punto), qué tan clara es y qué tan alta está;
    la luz se la pone hojas.frag.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "comun.glsl"
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float proporcion;
    vec4 dondeEtiqueta;      // x, y, ancho, alto (en alturas de la pantalla)
};
layout(binding = 1) uniform sampler2D etiqueta;

const float HILOS = 158.0;                                              // los que caben en el alto de la pantalla

// Un hilo visto de lado sube y baja: pasa por encima de uno y por debajo del siguiente.
float hilo(float traves, float largo, float cual, float signo, out float tono) {
    float gordo = 0.41 + 0.075 * (ruido(vec2(largo * 0.045, cual * 7.3)) - 0.5) * 2.0;
    float nudo = smoothstep(0.80, 0.97, ruido(vec2(largo * 0.10 + 31.0, cual * 3.7)));  // el lino trae hilos disparejos
    gordo += 0.10 * nudo;
    float u = (traves + 0.10 * (ruido(vec2(largo * 0.22, cual * 5.1)) - 0.5)) / gordo;
    float lomo = 1.0 - u * u;
    tono = 0.90 + 0.17 * (azar(vec2(cual, 3.0)) - 0.5) + 0.12 * (ruido(vec2(largo * 0.35, cual * 9.0)) - 0.5) + 0.05 * nudo;
    tono *= 0.95 + 0.10 * sin((traves * 9.0 + largo * 3.1) * 2.2 + cual);                // las fibras van torcidas
    if (lomo <= 0.0) return -2.0;
    return signo * 0.44 + sqrt(lomo) * 0.62;
}
vec2 tejido(vec2 p) {                                                   // alto y tono
    vec2 q = p * HILOS;
    q += 0.9 * (vec2(ruido(p * 5.0), ruido(p * 5.0 + 41.0)) - 0.5) + 0.5 * (vec2(ruido(p * 21.0 + 9.0), ruido(p * 21.0 + 77.0)) - 0.5);
    vec2 i = floor(q), f = q - i - 0.5;
    float par = mod(i.x + i.y, 2.0) * 2.0 - 1.0, ta, tb;
    float a = hilo(f.x, q.y, i.x, par * cos(3.14159 * f.y), ta);
    float b = hilo(f.y, q.x, i.y + 500.0, -par * cos(3.14159 * f.x), tb);
    float h = max(a, b), t = a > b ? ta : tb;
    if (h < -1.0) return vec2(-0.55, 0.38);                             // entre hilo e hilo se ve lo oscuro
    return vec2(h, t * (0.66 + 0.34 * smoothstep(-0.35, 0.85, h)));
}

float doblez(vec2 p, vec2 a, vec2 b, float ancho, float alto, float s) {
    vec2 d = b - a;
    float l = length(d), u = dot(p - a, d) / (l * l);
    float v = dot(p - a, vec2(-d.y, d.x)) / l;
    v += 0.035 * sin(u * 5.0 + s) + 0.030 * (ruido(vec2(u * 3.0 + s, s)) - 0.5);
    float w = ancho * (0.75 + 0.5 * ruido(vec2(u * 2.2 + s * 3.0, 4.0))) * (v > 0.0 ? 1.0 : 0.62);
    float va = smoothstep(-0.10, 0.22, u) * smoothstep(1.10, 0.74, u);
    return alto * va * exp(-v * v / (w * w));
}
float pliegues(vec2 p) {
    float h = 0.0;
    h += doblez(p, vec2(-1.05, 0.34), vec2(0.18, -0.58), 0.080, 0.058, 1.0);
    h += doblez(p, vec2(-0.96, 0.52), vec2(-0.12, 0.02), 0.055, 0.032, 2.3);
    h += doblez(p, vec2(-0.30, 0.62), vec2(0.98, -0.12), 0.088, 0.062, 4.1);
    h += doblez(p, vec2(0.10, 0.60), vec2(1.00, 0.16), 0.050, 0.028, 5.7);
    h += doblez(p, vec2(0.24, -0.60), vec2(1.02, -0.36), 0.062, 0.036, 7.9);
    h -= doblez(p, vec2(-0.90, 0.06), vec2(-0.20, -0.56), 0.070, 0.022, 9.2);
    h += 0.030 * (nube(p * 1.7 + 3.0) - 0.5) + 0.006 * (nube(p * 7.0 + 11.0) - 0.5);
    // Las marcas de cuando estuvo doblada en el cajón
    h += 0.0016 * exp(-pow(abs(p.x - 0.36 + 0.004 * sin(p.y * 9.0)) / 0.0055, 1.4));
    h += 0.0014 * exp(-pow(abs(p.y + 0.17 + 0.004 * sin(p.x * 8.0)) / 0.0055, 1.4));
    return h;
}

void main() {
    vec2 p = (qt_TexCoord0 - 0.5) * vec2(proporcion, 1.0);
    float e = 0.0020, h = pliegues(p);
    vec2 g = vec2(pliegues(p + vec2(e, 0.0)) - h, pliegues(p + vec2(0.0, e)) - h) / e;
    vec2 t = tejido(p);
    float k = 0.12 / HILOS;
    vec2 gt = vec2(tejido(p + vec2(k, 0.0)).x - t.x, tejido(p + vec2(0.0, k)).x - t.x) / 0.12;
    float claro = t.y;
    // En lo hondo de un doblez llega menos luz.
    float r = 0.045, junto = 0.0;
    for (int i = 0; i < 6; i++) {
        float a = 1.0472 * float(i);
        junto += pliegues(p + r * vec2(cos(a), sin(a)));
    }
    claro *= clamp(1.0 - 11.0 * (junto / 6.0 - h), 0.55, 1.12);

    vec2 u = (p - dondeEtiqueta.xy) / dondeEtiqueta.zw + 0.5;
    vec2 d = (abs(u - 0.5) - 0.5) * dondeEtiqueta.zw;
    float l = length(max(d - vec2(0.002, 0.003), 0.0)) ;
    claro *= 1.0 - 0.55 * exp(-l * 190.0);                              // la sombrita que deja alrededor
    if (u.x > 0.0 && u.x < 1.0 && u.y > 0.0 && u.y < 1.0) {
        float tapa = texture(etiqueta, vec2(u.x * 0.5, u.y)).a;
        vec2 z = vec2(1.0 / 920.0, 1.0 / 190.0);
        vec2 q = vec2(0.5 + u.x * 0.5, u.y);
        q.x = clamp(q.x, 0.502, 0.998);
        float a0 = texture(etiqueta, q).r;
        vec2 ge = vec2(texture(etiqueta, q + vec2(z.x, 0.0)).r - texture(etiqueta, q - vec2(z.x, 0.0)).r, texture(etiqueta, q + vec2(0.0, z.y)).r - texture(etiqueta, q - vec2(0.0, z.y)).r) * 8.0;
        gt = mix(gt, ge * 0.9, tapa);
        claro = mix(claro, 1.0, tapa);
        h += 0.004 * tapa;
    }
    vec3 n = normalize(vec3(-g * 1.0 - gt * 0.42, 1.0));
    fragColor = vec4(n.xy, claro, h);
}
