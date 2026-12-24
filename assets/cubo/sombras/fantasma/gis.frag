#version 440
/*
    Lo escrito con gis: el grano de la pizarra se come el trazo. Al salir, «polvo» va de 0 a 1 y cada
    pedacito se suelta y cae por su cuenta.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float polvo;
    vec2 medida;
};
layout(binding = 1) uniform sampler2D letras;
layout(binding = 2) uniform sampler2D grano;

float al_azar(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

vec4 trazo(vec2 p)
{
    vec2 uv = p / medida;
    if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) {
        return vec4(0.0);
    }
    // El gis resbala: la orilla del trazo queda mordida, y alrededor, una nubecita de polvo.
    float g = texture(grano, p / 118.0).r, h = texture(grano, p / 57.0 + 0.3).r;
    vec2 tiembla = (vec2(g, h) - 0.5) * 2.4 / medida;
    vec4 c = texture(letras, uv + tiembla);
    float nube = (texture(letras, uv + vec2(0.9, 1.3) / medida).a + texture(letras, uv - vec2(1.4, 0.7) / medida).a) * 0.10;
    return c * (0.16 + 0.84 * smoothstep(0.34, 0.60, g * 0.6 + h * 0.4 + c.a * 0.08)) + vec4(0.95, 0.95, 0.92, 1.0) * nube * h * (1.0 - c.a);
}

void main()
{
    vec2 p = qt_TexCoord0 * medida;
    if (polvo <= 0.0) {
        fragColor = trazo(p) * qt_Opacity;
        return;
    }
    // Ocho montoncitos de polvo: cada grano es de uno, y cada uno cae a su paso y se abre hacia un lado.
    vec4 suma = vec4(0.0);
    for (int i = 0; i < 9; ++i) {
        float k = float(i) / 9.0, sale = 0.36 * k, t = max(0.0, polvo * 1.36 - sale), cae = t * t * (150.0 + 250.0 * k), abre = t * (k - 0.42) * 92.0 + t * t * 26.0 * sin(p.y * 0.05 + k * 40.0);
        vec2 de = p - vec2(abre, cae), celda = floor(de / 1.7);
        float suyo = al_azar(celda);
        if (suyo >= k && suyo < k + 1.0 / 9.0) {
            suma += trazo((celda + 0.5) * 1.7) * (1.0 - smoothstep(0.35, 0.95, t));
        }
    }
    fragColor = suma * qt_Opacity;
}
