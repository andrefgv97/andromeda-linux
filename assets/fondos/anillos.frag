#version 440
/*
    Anillos de neón sobre el panal: cada arco gira a su paso, los puntos corren por su órbita con su cola y,
    cada nueve segundos, una onda de luz sale del centro y enciende lo que toca. El panal y la luz del fondo
    son los del fondo fijo (assets/temas/capas.py); los radios y los ángulos, también.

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
    vec2 puntero;
    vec2 centro;
    vec4 lima;
    vec4 honda;
    vec4 menta;
};
layout(binding = 1) uniform sampler2D panal;

const float TAU = 6.2831853;
const float U = 1.0 / 1440.0;       // las medidas vienen del dibujo de 2560 × 1440

// radio, grueso, fuerza
const vec3 ANILLOS[8] = vec3[8](vec3(236, 2.2, .85), vec3(330, 1.4, .45), vec3(436, 3.0, .75), vec3(560, 1.4, .34), vec3(700, 2.4, .50), vec3(860, 1.4, .26), vec3(1050, 2.0, .30), vec3(1290, 1.6, .20));
// radio, de qué ángulo a cuál, grueso
const vec4 ARCOS[12] = vec4[12](vec4(284, -78, 22, 10), vec4(284, 118, 176, 10), vec4(384, 40, 128, 6), vec4(384, 196, 214, 6), vec4(384, 222, 240, 6), vec4(498, -128, -44, 13), vec4(498, 66, 82, 13),
                                vec4(630, 98, 206, 5), vec4(780, -64, -12, 9), vec4(780, 150, 168, 9), vec4(955, 172, 238, 6), vec4(1170, -60, -28, 7));
// grados por segundo: los del mismo radio van juntos
const float PASO[12] = float[12](5.2, 5.2, -3.6, -3.6, -3.6, 2.5, 2.5, -1.7, 1.25, 1.25, -0.9, 0.7);
// radio, ángulo, tamaño, grados por segundo
const vec4 PUNTOS[10] = vec4[10](vec4(330, -38, 11, 17), vec4(330, 202, 8, 17), vec4(560, 24, 13, -9.5), vec4(560, 40, 7, -11.5), vec4(700, -96, 10, 7.4), vec4(700, 138, 15, 7.4), vec4(860, 12, 9, -5.6), vec4(860, 214, 12, -5.6), vec4(1050, -140, 14, 4.2), vec4(1050, 128, 9, 4.2));

// Un tubo de neón visto a esa distancia de su centro: el gas blanco, el vidrio de color y su resplandor.
vec3 tubo(float d, float grueso, vec3 color, float fino) {
    float g = grueso * 0.5 * U;
    float adentro = 1.0 - smoothstep(g - fino, g + fino, d);
    float corazon = 1.0 - smoothstep(0.0, g * 0.85 + fino, d);
    float cerca = exp(-max(d - g, 0.0) / (9.0 * U)), lejos = exp(-max(d - g, 0.0) / (34.0 * U));
    return color * (adentro * 0.85 + cerca * 0.42 + lejos * 0.20) + vec3(0.85, 1.0, 0.72) * corazon * 0.75;
}

void main() {
    float escala = max(1.0, proporcion / (16.0 / 9.0));                 // el dibujo llena la pantalla, y se recorta
    vec2 q = (qt_TexCoord0 - 0.5) * vec2(proporcion, 1.0) / escala;
    vec2 c = (centro - 0.5) * vec2(16.0 / 9.0, 1.0);
    float fino = fwidth(q.y) * 0.75;
    vec2 mano = puntero * (16.0 / 9.0);

    vec3 luz = texture(panal, 0.5 + q * vec2(9.0 / 16.0, 1.0)).rgb;
    luz *= luz;                                                         // en luz de verdad
    // La onda que sale del centro.
    float r0 = length(q - c);
    float onda = 0.0;
    for (int i = 0; i < 2; ++i) {
        float edad = mod(reloj + float(i) * 9.0, 18.0);
        float frente = edad * 0.135 + 0.02;
        onda += exp(-pow((r0 - frente) / (0.035 + 0.02 * edad), 2.0)) * exp(-edad * 0.20) * smoothstep(0.0, 0.6, edad);
    }
    luz *= 1.0 + 0.10 * sin(reloj * 0.42) + onda * 1.5;

    // Los anillos enteros, los del fondo.
    float r = length(q - c - mano * 0.006);
    for (int i = 0; i < 8; ++i) {
        float d = abs(r - ANILLOS[i].x * U);
        if (d < 0.09) {
            luz += tubo(d, ANILLOS[i].y, honda.rgb, fino) * ANILLOS[i].z * ANILLOS[i].z * (0.75 + onda * 2.0);
        }
    }

    // Los arcos.
    vec2 a = q - c - mano * 0.013;
    r = length(a);
    float ang = atan(a.y, a.x);
    for (int i = 0; i < 12; ++i) {
        vec4 este = ARCOS[i];
        float radio = este.x * U;
        if (abs(r - radio) > 0.12) {
            continue;
        }
        float medio = radians((este.y + este.z) * 0.5 + reloj * PASO[i]), abre = radians((este.z - este.y) * 0.5);
        float da = mod(ang - medio + TAU * 0.5, TAU) - TAU * 0.5;
        float fuera = max(abs(da) - abre, 0.0);
        // Al pasarse de la punta, la distancia a la punta.
        vec2 aca = vec2(r * cos(fuera) - radio, r * sin(min(fuera, 1.5)));
        float d = fuera > 0.0 ? length(aca) : abs(r - radio);
        // Una chispa corre por dentro del tubo.
        float corre = exp(-pow((da / abre - sin(reloj * 0.5 + float(i) * 1.7) * 1.2) * 3.0, 2.0));
        luz += tubo(d, este.w, lima.rgb, fino) * (0.80 + 0.45 * corre + onda * 0.8);
    }

    // La graduación, como la de una perilla.
    float fijo = 436.0 * U;
    if (r > fijo && r < fijo + 28.0 * U) {
        float vuelta = degrees(ang) + reloj * 1.1;
        float k = mod(vuelta + 2.5, 5.0) - 2.5;
        float largo = mod(round(vuelta / 5.0), 6.0) == 0.0 ? 26.0 : 12.0;
        float raya = 1.0 - smoothstep(1.2 * U - fino, 1.2 * U + fino, abs(radians(k)) * r);
        luz += lima.rgb * raya * step(r, fijo + largo * U) * (largo > 20.0 ? 1.0 : 0.45);
    }

    // Los puntos y sus colas, los de enfrente.
    a = q - c - mano * 0.024;
    r = length(a);
    ang = atan(a.y, a.x);
    for (int i = 0; i < 10; ++i) {
        vec4 este = PUNTOS[i];
        float radio = este.x * U, lado = sign(este.w);
        if (abs(r - radio) > 0.10) {
            continue;
        }
        float donde = radians(este.y + reloj * este.w);
        vec2 p = radio * vec2(cos(donde), sin(donde));
        float d = length(a - p), g = este.z * U;
        luz += menta.rgb * (exp(-max(d - g, 0.0) / (8.0 * U)) * 0.6 + exp(-max(d - g, 0.0) / (30.0 * U)) * 0.25) + vec3(0.85, 1.0, 0.92) * (1.0 - smoothstep(g - fino, g + fino, d)) * 1.2;
        // La cola.
        float atras = mod((donde - ang) * lado, TAU);
        float cola = exp(-atras * 5.5 / (0.5 + este.z / 12.0)) * step(g * 1.2, atras * radio);
        luz += menta.rgb * cola * (1.0 - smoothstep(1.4 * U, 1.4 * U + fino * 2.0, abs(r - radio))) * 1.1;
        // Una mira alrededor de los grandes.
        if (este.z > 12.5) {
            luz += menta.rgb * (1.0 - smoothstep(1.0 * U, 1.0 * U + fino * 1.6, abs(d - (32.0 + 3.0 * sin(reloj * 1.3 + float(i))) * U))) * 0.7;
        }
    }

    fragColor = vec4(luz, 1.0) * qt_Opacity;
}
