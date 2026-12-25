/*
    Lo que usan varios fondos: volver a estirar la luz que guardó Blender, cubrir la pantalla con una foto de
    16:9 y ruido que da la vuelta sin costura.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
// modelos/comun.py (encoge_luz) la guardó de 0 a 1: aquí vuelve a ser luz sin tope.
vec3 estirada(vec3 c) { vec3 x = pow(c, vec3(2.2)); return x / max(vec3(1.0) - x, 0.012); }
vec3 deTinta(vec3 c) { return c * c * (c * 0.305306 + 0.682171) + c * 0.012523; }     // un color de pantalla, en luz

// La foto cubre la pantalla entera, tenga la forma que tenga.
vec2 cubre(vec2 uv, vec2 lienzo) {
    float p = lienzo.x / lienzo.y;
    return 0.5 + (uv - 0.5) * vec2(min(1.0, p * 9.0 / 16.0), min(1.0, 16.0 / 9.0 / p));
}

float azar(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}
vec2 azar2(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
    q += dot(q, q.yzx + 33.33);
    return fract((q.xx + q.yz) * q.zy);
}
float ruido(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    return mix(mix(azar(i), azar(i + vec2(1.0, 0.0)), f.x), mix(azar(i + vec2(0.0, 1.0)), azar(i + vec2(1.0, 1.0)), f.x), f.y);
}
float nube(vec2 p) {
    float s = 0.0, a = 0.5;
    for (int i = 0; i < 4; i++) {
        s += a * ruido(p);
        p = mat2(1.6, 1.2, -1.2, 1.6) * p + 17.3;
        a *= 0.5;
    }
    return s;
}
