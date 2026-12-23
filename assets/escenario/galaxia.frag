#version 440
#extension GL_GOOGLE_include_directive : enable
// Galaxia: un disco que gira. Cada anillo es una parte del sonido (el bajo en el centro, los
// platillos en la orilla), cada golpe del bombo manda una onda hacia afuera y la tarola
// enciende estrellas.
#include "comun.glsl"

vec3 estrellas(vec2 p, float escala, float cuantas) {
    vec2 q = p * escala, celda = floor(q), d = fract(q) - 0.5;
    float suerte = azar(celda + 3.1);
    if (suerte < 1.0 - cuantas) {
        return vec3(0.0);
    }
    vec2 lugar = (vec2(azar(celda + 11.7), azar(celda + 27.3)) - 0.5) * 0.7;
    vec2 e = d - lugar;
    float r = length(e);
    float fase = azar(celda + 5.9);
    float titila = 0.55 + 0.45 * sin(tiempo * (1.0 + 3.0 * fase) + fase * 40.0);
    // Unas cuantas, con la tarola, se abren en cruz.
    float abre = step(0.80, azar(celda + 91.0)) * chispa;
    float punto = 0.0011 / (r * r + 0.0006) * titila;
    float cruz = abre * (exp(-abs(e.x) * 90.0) * exp(-abs(e.y) * 11.0) + exp(-abs(e.y) * 90.0) * exp(-abs(e.x) * 11.0)) * 2.2;
    vec3 c = mix(mix(vec3(0.75, 0.85, 1.0), CREMA, fase), CIAN, step(0.86, fase));
    return c * (punto * (0.25 + 0.75 * suerte) + cruz) * smoothstep(0.5, 0.30, r);
}

void main() {
    vec2 p = (qt_TexCoord0 - 0.5) * vec2(proporcion, 1.0);
    float respira = 1.0 + 0.030 * golpe + 0.05 * volumen;

    // El cielo de atrás, con dos profundidades de estrellas y nubes muy tenues.
    vec2 deriva = vec2(tiempo * 0.0035, sin(tiempo * 0.03) * 0.02);
    float gas = nube(p * 2.1 + deriva * 3.0 + 4.0);
    vec3 c = NOCHE + mix(VIOLETA, CIAN, smoothstep(0.35, 0.75, nube(p * 1.3 - deriva + 9.0))) * pow(gas, 3.0) * (0.16 + 0.30 * volumen);
    c += estrellas(p + deriva, 17.0, 0.30) * 0.65 + estrellas(p * 1.03 + deriva * 1.8 + 5.0, 34.0, 0.22) * 0.45;

    // El disco, visto de lado: se inclina despacio.
    float ladeo = -0.42 + 0.10 * sin(tiempo * 0.05);
    vec2 q = mat2(cos(ladeo), sin(ladeo), -sin(ladeo), cos(ladeo)) * p / respira;
    float aplana = 0.40 + 0.05 * sin(tiempo * 0.041);
    vec2 d = vec2(q.x, q.y / aplana);
    float r = length(d);
    float ang = atan(d.y, d.x);
    float R = r / 0.62;                                  // 1 = la orilla del disco

    float vuelta = giro * 6.2832;
    float espiral = ang * 2.0 + 5.4 * log(r + 0.045) + vuelta;
    // Los brazos no son parejos: el polvo los deshilacha.
    vec2 pegado = vec2(cos(ang + vuelta * 0.5 + 2.7 * log(r + 0.045)), sin(ang + vuelta * 0.5 + 2.7 * log(r + 0.045))) * (1.4 + 5.0 * r);
    float polvo = nube(pegado * 2.3);
    float brazos = 0.5 + 0.5 * cos(espiral + 2.3 * (polvo - 0.5));
    brazos = mix(brazos, brazos * brazos * brazos, smoothstep(0.05, 0.5, R));
    float suena = banda(R * 7.4);
    float orilla = smoothstep(1.12, 0.25, R);
    float disco = orilla * (0.10 + brazos * (0.45 + 1.7 * suena)) * (0.45 + 0.95 * polvo);
    // Las franjas oscuras de polvo, por dentro de cada brazo.
    disco *= 1.0 - 0.62 * smoothstep(0.30, 0.85, 0.5 + 0.5 * cos(espiral + 1.15 + 2.6 * (polvo - 0.5))) * smoothstep(0.10, 0.30, R) * smoothstep(1.0, 0.6, R);

    vec3 brazo = mix(VIOLETA * 1.15, CIAN, smoothstep(0.35, 1.0, R + 0.5 * (polvo - 0.5)));
    brazo = mix(brazo, ROSA * 1.2, smoothstep(0.58, 0.80, nube(pegado * 4.1 + 3.0)) * 0.75);
    brazo = mix(brazo, tinte.rgb, tinte.a * 0.5);
    vec3 luz = mix(CREMA * 1.1, brazo, smoothstep(0.02, 0.42, R));
    c = mix(c, c * 0.35, orilla * 0.75) + luz * disco * 1.25;

    // Cúmulos: puntitos de luz montados en los brazos.
    vec2 g = pegado * 7.0;
    vec2 celda = floor(g);
    float cumulo = smoothstep(0.42, 0.0, length(fract(g) - 0.5)) * step(0.90, azar(celda + 1.3)) * brazos * orilla;
    c += mix(vec3(0.8, 0.95, 1.0), ROSA, step(0.965, azar(celda + 1.3))) * cumulo * (0.35 + 1.6 * suena + 0.7 * chispa);

    // Las ondas de los golpes, que van levantando el disco.
    for (int i = 0; i < 4; ++i) {
        float edad = ondas[i];
        if (edad < 1.0) {
            float frente = edad * 1.35;
            float o = exp(-pow((R - frente) / (0.028 + 0.07 * edad), 2.0)) * (1.0 - edad) * (1.0 - edad);
            c += mix(CREMA * 1.1, mix(CIAN, ROSA, 0.35), edad) * o * (0.85 + 0.8 * polvo) * smoothstep(1.35, 0.9, R);
        }
    }

    // El corazón: redondo, late con el bajo.
    float bulbo = length(vec2(q.x, q.y / mix(aplana, 1.0, 0.55)));
    c += CREMA * (0.0062 / (bulbo * bulbo + 0.0042)) * (0.40 + 0.55 * graves.x + 0.45 * golpe);
    c += mix(ROSA, VIOLETA, 0.55) * exp(-bulbo * 7.0) * (0.20 + 0.45 * graves.y);

    c *= 1.0 - 0.42 * pow(length(p) / (0.5 * length(vec2(proporcion, 1.0))), 2.6);
    fragColor = vec4(tono(c), 1.0) * qt_Opacity;
}
