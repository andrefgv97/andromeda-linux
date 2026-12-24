#version 440
/*
    La imagen de una tele de tubo: la curva del vidrio, las líneas, los puntos de fósforo, la nieve
    cuando no hay señal y el punto que se abre al prenderla.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float tiempo;       // en segundos, para la nieve y el barrido
    float nieve;        // 0 la imagen, 1 pura nieve; en medio, los letreros se salvan
    float prende;       // 0 apagada, 1 encendida
    float tubo;         // 0 lisa, 1 tele vieja
    float brillo;
    float puntos;       // cuántos renglones de fósforo se alcanzan a ver
    float triadas;      // y cuántas columnas de rojo, verde y azul
};
layout(binding = 1) uniform sampler2D source;

float azar(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

void main()
{
    vec2 c = qt_TexCoord0 * 2.0 - 1.0;
    // El vidrio es panzón: hacia las orillas la imagen se encoge.
    vec2 q = c * (1.0 + tubo * vec2(0.055, 0.060) * dot(c.yx, c.yx));
    // Al prenderla, primero es una raya que se abre.
    float abre = smoothstep(0.25, 1.0, prende), raya = smoothstep(0.0, 0.25, prende);
    q /= vec2(max(raya, 0.001), max(abre * abre, 0.012));
    vec2 uv = q * 0.5 + 0.5;
    vec2 orilla = smoothstep(vec2(1.0), vec2(1.0) - 1.6 * fwidth(q), abs(q));
    float dentro = orilla.x * orilla.y;
    // Los tres cañones no caen exactamente en el mismo lugar.
    float corre = 0.0016 * tubo;
    vec3 a = vec3(texture(source, uv + vec2(corre, 0.0)).r, texture(source, uv).g, texture(source, uv - vec2(corre, 0.0)).b);
    float copo = azar(floor(uv * vec2(168.0, 126.0)) + floor(tiempo * 24.0) * vec2(3.1, 7.7));
    float franja = smoothstep(0.10, 0.0, abs(fract(uv.y - tiempo * 0.23) - 0.5));
    // Los letreros los pone la tele, no la señal: donde los hay, no cae nieve.
    float cae = nieve > 0.995 ? 1.0 : nieve * (1.0 - texture(source, uv).a);
    a = mix(a, vec3(0.10 + 0.72 * copo * copo + 0.12 * franja) * vec3(0.96, 0.97, 1.06), cae);
    // Las líneas del barrido, más hondas donde la imagen es oscura, y la rejilla de fósforo.
    float luz = dot(a, vec3(0.30, 0.59, 0.11));
    // Donde ya no caben en los pixeles se desvanecen: si no, saldrían manchas de colores.
    vec2 paso = fwidth(uv) * vec2(triadas, puntos);
    vec2 cabe = 1.0 - smoothstep(vec2(0.30), vec2(0.48), paso);
    float linea = mix(0.5, 0.5 + 0.5 * cos(uv.y * puntos * 6.2831853), cabe.y);
    a *= mix(1.0, mix(0.62, 1.12, linea) + 0.16 * luz, tubo);
    float columna = fract(uv.x * triadas) * 3.0;
    vec3 fosforo = vec3(smoothstep(1.4, 0.4, abs(columna - 0.5)), smoothstep(1.4, 0.4, abs(columna - 1.5)), smoothstep(1.4, 0.4, abs(columna - 2.5)));
    a *= mix(vec3(1.0), 0.80 + 0.36 * fosforo, tubo * cabe.x);
    // Un barrido claro que baja despacio, como cuando una cámara filma una tele.
    a *= 1.0 + tubo * 0.045 * smoothstep(0.22, 0.0, abs(fract(uv.y + tiempo * 0.11) - 0.5));
    // El tubo nunca es negro del todo: queda un gris azulado.
    a = a * brillo + vec3(0.018, 0.020, 0.026) * tubo;
    a += (1.0 - abre) * raya * vec3(0.9, 0.95, 1.0);
    fragColor = vec4(a * dentro, 1.0) * qt_Opacity;
}
