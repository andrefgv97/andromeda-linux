#version 440
/*
    Un interruptor: una canaleta y, adentro, una esfera de acero como las de las esquinas del Cubo. Encendido, la
    canaleta trae la luz de la cara.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 medida;         // en pixeles
    vec4 luz;
    float puesto;        // de 0 a 1
    float encima;
};

float caja(vec2 p, vec2 m, float r)
{
    vec2 q = abs(p) - m + r;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}
vec3 pelicula(vec3 c) { return pow(clamp(c * (2.51 * c + 0.03) / (c * (2.43 * c + 0.59) + 0.14), 0.0, 1.0), vec3(1.0 / 2.2)); }

void main()
{
    vec2 p = (qt_TexCoord0 - 0.5) * medida;
    float R = medida.y * 0.5 - 7.0, alto = R * 0.74;
    vec2 m = vec2(medida.x * 0.5 - 7.0, alto);
    float d = caja(p, m, alto), adentro = smoothstep(0.6, -0.6, d);
    // La canaleta: honda, con la orilla de arriba en sombra y la de abajo con su filo de luz.
    vec3 fondo = mix(vec3(0.018, 0.014, 0.034), luz.rgb * luz.rgb * 0.9, puesto * (0.55 + 0.45 * smoothstep(-m.x, m.x, p.x)));
    fondo *= 1.0 - 0.72 * exp(-max(p.y + alto, 0.0) / (alto * 0.55));
    fondo += luz.rgb * puesto * 0.50 * exp(-pow((p.y - alto * 0.12) / (alto * 0.34), 2.0));
    vec3 c = pelicula(fondo) * adentro;
    float filo = smoothstep(1.7, 0.3, abs(d - 1.0));
    c += (vec3(0.42, 0.40, 0.52) * smoothstep(-0.2, 1.0, p.y / alto) + vec3(0.10, 0.09, 0.14)) * filo * (0.7 + 0.5 * encima);
    float a = max(adentro, filo * 0.85);
    // La esfera.
    vec2 q = p - vec2(mix(-1.0, 1.0, puesto) * (m.x - alto), 0.0);
    float r = length(q) / R, esta = smoothstep(1.0 + 0.7 / R, 1.0 - 0.7 / R, r);
    float sombra = 0.6 * smoothstep(1.35, 0.75, length(q - vec2(1.0, R * 0.22)) / R) * (1.0 - esta);
    c *= 1.0 - sombra;
    a = max(a, sombra * 0.8);
    vec3 n = vec3(q.x / R, -q.y / R, sqrt(max(1.0 - r * r, 0.0))), v = reflect(vec3(0.0, 0.0, -1.0), n);
    vec3 e = mix(vec3(0.014, 0.010, 0.030), vec3(0.075, 0.062, 0.145), 0.5 + 0.5 * v.y);
    e += vec3(1.0, 0.94, 0.86) * 5.0 * smoothstep(0.50, 0.42, length(v - normalize(vec3(-0.50, 0.66, 0.56))));
    e += vec3(0.42, 0.40, 0.62) * 0.55 * smoothstep(0.75, 1.0, r) * (0.4 + 0.6 * smoothstep(-0.4, 0.9, n.x));
    e += luz.rgb * puesto * 0.55 * smoothstep(0.1, -0.9, n.x);
    vec3 bola = pelicula(e * vec3(0.88, 0.91, 0.97)) * (1.0 + 0.12 * encima);
    c = mix(c, bola, esta);
    fragColor = vec4(c, max(a, esta)) * qt_Opacity;
}
