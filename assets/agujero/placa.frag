#version 440
// La rebanada de meteorito donde van los controles de Agujero Negro. Cada familia de láminas
// brilla cuando la luz le llega en su ángulo: al mover el puntero se encienden unas y se apagan
// otras, como al ladear una de verdad. Del lado izquierdo le pega la luz del disco.
//
// SPDX-FileCopyrightText: 2026 Andromeda Linux
// SPDX-License-Identifier: GPL-2.0-or-later
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float brillo;       // el del disco
    float frio;
    float mira;         // desde dónde llega la luz: ángulo
    vec2 medida;        // tamaño en puntos
    vec2 centro;        // dónde está el agujero, visto desde la esquina de la placa
    vec2 parte;         // qué tanto de la imagen se usa
};
layout(binding = 1) uniform sampler2D placa;
layout(binding = 2) uniform sampler2D caras;

float destello(float angulo) {
    float c = cos(2.0 * (mira - angulo));
    return exp((c - 1.0) * 2.6);
}

void main() {
    vec2 q = qt_TexCoord0 * parte;
    vec4 p = texture(placa, q);
    vec3 cual = texture(caras, q).rgb;
    float enciende = dot(cual, vec3(destello(0.244), destello(1.239), destello(2.286)));
    vec3 c = p.rgb * (0.80 + 0.62 * enciende);

    // La luz del disco entra por la izquierda y se va perdiendo; las láminas la reflejan más.
    vec2 punto = qt_TexCoord0 * medida;
    vec2 d = punto - centro;
    float cerca = exp(-max(punto.x, 0.0) / 150.0) * exp(-d.y * d.y / 130000.0);
    vec3 tinte = mix(vec3(1.0, 0.36, 0.62), vec3(0.42, 0.58, 1.0), frio);
    c += tinte * cerca * brillo * (0.10 + 1.15 * dot(p.rgb, vec3(0.4, 0.4, 0.2)) + 0.35 * enciende * p.g);
    c = c / (1.0 + max(max(c.r, max(c.g, c.b)) - 0.82, 0.0));
    fragColor = vec4(c * step(0.001, p.a), p.a) * qt_Opacity;
}
