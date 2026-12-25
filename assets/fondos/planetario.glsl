/*
    El planetario: lo que comparten sus sombreadores. La cámara es la misma de modelos/planetario.py.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float pieza;         // 0 bola · 1 vara · 2 medio anillo
    float metal;         // 0 azogue · 1 cobre · 2 esmalte · 3 plata · 4 hierro · 5 estaño · 6 plomo · 7 latón
    float gira;          // cuánto lleva girado sobre sí mismo, en radianes
    float dia;
    float reloj;
    vec2 lienzo;
    vec2 puntero;
    vec4 aqui;           // una bola: su centro y su radio. Una vara: de dónde sale y qué tan gruesa es
    vec4 alla;           // hasta dónde llega la vara
    mat4 bolas;          // todas las bolas, para que se reflejen y se hagan sombra: Mercurio, Venus, la Tierra y la Luna…
    mat4 grandes;        // …Marte, Júpiter, Saturno y el Sol
};

const vec3 OJO = vec3(0.0, -1.92, 0.80), MIRA = vec3(0.0, 0.0, 0.085);
const float ABRE = 0.37388468;                               // la tangente de medio ángulo: 41°
const float PI = 3.14159265, TAU = 6.2831853;
const vec3 RAYO = vec3(-0.30131, 0.41326, 0.85932);          // de dónde viene la luz de la ventana

vec3 alfrente() { return normalize(MIRA - OJO); }
vec3 alado() { return normalize(cross(alfrente(), vec3(0.0, 0.0, 1.0))); }
vec3 arriba() { return cross(alado(), alfrente()); }

// De un punto del mundo a la foto (0 a 1, y hacia abajo). z: qué tan lejos queda.
vec3 enFoto(vec3 p) {
    vec3 d = p - OJO;
    float z = dot(d, alfrente());
    vec2 q = vec2(dot(d, alado()), dot(d, arriba())) / (z * ABRE);
    return vec3(0.5 + 0.5 * q.x, 0.5 - 0.5 * q.y * 16.0 / 9.0, z);
}
// Y de la foto al rayo que sale del ojo.
vec3 rayoDe(vec2 f) {
    return alfrente() + ABRE * ((2.0 * f.x - 1.0) * alado() + (1.0 - 2.0 * f.y) * 9.0 / 16.0 * arriba());
}
// La foto cubre la pantalla entera, tenga la forma que tenga.
vec2 cubre(vec2 uv) {
    float p = lienzo.x / lienzo.y;
    return 0.5 + (uv - 0.5) * vec2(min(1.0, p * 9.0 / 16.0), min(1.0, 16.0 / 9.0 / p));
}
vec2 descubre(vec2 f) {
    float p = lienzo.x / lienzo.y;
    return 0.5 + (f - 0.5) / vec2(min(1.0, p * 9.0 / 16.0), min(1.0, 16.0 / 9.0 / p));
}
