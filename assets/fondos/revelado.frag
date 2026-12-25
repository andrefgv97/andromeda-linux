#version 440
/*
    El revelado: toma la escena en luz de verdad (puede pasar de blanco), le da resplandor a lo que
    brilla, comprime los brillos en vez de quemarlos y le pone un grano fino que quita las franjas.
    El resplandor sale de los tamaños chicos de la misma imagen (mipmaps): no cuesta casi nada.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float exposicion;
    float resplandor;
    float viveza;
    float gama;          // 1: la escena ya viene en claros de pantalla; 2.2: viene en luz pura, como una foto
    float conserva;      // 0: lo muy brillante se va a blanco, como en una foto; 1: guarda su color
};
layout(binding = 1) uniform sampler2D source;

vec3 suave(float nivel) {
    // Cuatro muestras alrededor: así no se notan los cuadritos de la imagen chica.
    vec2 t = 0.75 * exp2(nivel) / vec2(textureSize(source, 0));
    return (textureLod(source, qt_TexCoord0 + t * vec2(1.0, 0.4), nivel).rgb + textureLod(source, qt_TexCoord0 + t * vec2(-0.4, 1.0), nivel).rgb
          + textureLod(source, qt_TexCoord0 + t * vec2(-1.0, -0.4), nivel).rgb + textureLod(source, qt_TexCoord0 + t * vec2(0.4, -1.0), nivel).rgb) * 0.25;
}

float azar(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

void main() {
    vec3 c = textureLod(source, qt_TexCoord0, 0.0).rgb;
    c += (suave(2.0) * 0.30 + suave(3.4) * 0.30 + suave(4.8) * 0.26 + suave(6.0) * 0.20) * resplandor;
    c = max(c, 0.0) * exposicion;
    float mas = max(max(c.r, c.g), max(c.b, 1e-5));
    c = pow(mix(1.0 - exp(-c), c / mas * (1.0 - exp(-mas)), conserva), vec3(1.0 / gama));
    c = max(mix(vec3(dot(c, vec3(0.30, 0.59, 0.11))), c, viveza), 0.0);
    c += (azar(gl_FragCoord.xy) - 0.5) / 160.0;
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
