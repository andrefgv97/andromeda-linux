#version 440
/*
    Un tubo de luz con sus dos casquillos de acero, como las aristas del Cubo. Con «arcoiris», trae todas las luces
    a lo largo, para escoger una.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 medida;         // en pixeles
    vec4 luz;            // rgb y, al final, qué tan prendido está
    float arcoiris;
    float grueso;        // medio grosor del tubo, en pixeles
};

vec3 arco(float h)
{
    vec3 c = clamp(abs(mod(h * 6.0 + vec3(0.0, 4.0, 2.0), 6.0) - 3.0) - 1.0, 0.0, 1.0);
    return mix(vec3(1.0), c, 0.62) * vec3(1.0, 0.97, 1.0);
}

void main()
{
    vec2 p = (qt_TexCoord0 - 0.5) * medida;
    float medio = medida.x * 0.5 - grueso * 2.0, casco = grueso * 1.15;
    vec3 color = arcoiris > 0.5 ? arco(clamp((p.x + medio) / (2.0 * medio), 0.0, 1.0)) : luz.rgb;
    float d = length(vec2(max(abs(p.x) - medio, 0.0), p.y)) - grueso, dentro = smoothstep(0.6, -0.6, d);
    float h = sqrt(max(1.0 - pow(p.y / grueso, 2.0), 0.0)), prende = luz.a;
    vec3 c = mix(color * color, vec3(1.0), 0.72 * pow(h, 3.0) * prende) * mix(0.42, 1.15, prende) * (0.45 + 0.55 * h);
    c += vec3(0.55) * smoothstep(1.3, 0.2, abs(p.y + grueso * 0.55)) * (1.0 - 0.7 * prende);                       // el brillo del vidrio
    // Los casquillos.
    float x = abs(p.x) - medio + casco * 0.4, tapa = smoothstep(-0.6, 0.6, x) * smoothstep(0.6, -0.6, max(abs(p.y) - grueso * 1.14, x - casco * 1.5));
    float k = clamp(p.y / (grueso * 1.14), -1.0, 1.0);
    vec3 acero = vec3(0.16, 0.16, 0.20) + vec3(0.85, 0.86, 0.92) * exp(-pow((k + 0.42) / 0.20, 2.0)) + vec3(0.30, 0.31, 0.38) * exp(-pow((k - 0.55) / 0.22, 2.0));
    acero = mix(acero, color * 0.6, 0.25 * prende) * (0.85 + 0.15 * step(0.5, fract(x / 3.0)));
    float cubre = max(dentro, tapa);
    c = mix(c, acero, tapa);
    float halo = (0.62 * exp(-max(d, 0.0) / (grueso * 0.75)) + 0.20 * exp(-max(d, 0.0) / (grueso * 2.2))) * prende * (1.0 - cubre) * smoothstep(medida.y * 0.5, medida.y * 0.25, abs(p.y)) * smoothstep(medida.x * 0.5, medida.x * 0.5 - grueso * 2.0, abs(p.x));
    fragColor = vec4(c * cubre + color * halo, max(cubre, halo * 0.75)) * qt_Opacity;
}
