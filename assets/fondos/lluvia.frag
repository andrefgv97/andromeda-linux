#version 440
/*
    Lluvia de código: cuatro cortinas de signos a distinta profundidad que caen sobre un piso de
    vidrio negro y se reflejan en él. Cada tanto, los signos de una cortina traen a Sudo, que saluda,
    atrapa una nota y se va hecho lluvia (assets/fondos/signos.py hace la hoja de signos, y
    assets/fondos/visita, sus movimientos).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float reloj;
    float proporcion;       // ancho entre alto
    float asoma;            // 0 a 1: qué tanto le hace lugar la lluvia a Sudo
    float lugar;            // dónde sale, en anchos de pantalla
    float llega;            // 0 a 1: las columnas lo traen desde arriba
    float deshace;          // 0 a 1: y se lo llevan hacia abajo
    vec4 cuadro;            // el cuadro de su hoja, el que sigue, cuánto hay ya del segundo y la estela de la nota
    vec4 suelta;            // la nota que atrapa: dónde está (en altos), su tamaño y su luz
    vec4 fiesta;            // la onda de notas: su centro (en altos), hasta dónde va y su fuerza
    vec2 puntero;
    vec4 cabeza;            // la luz del primer signo de cada columna
    vec4 claro;             // el código
    vec4 hondo;             // el código al apagarse
    vec4 nota;              // las notas
    vec4 noche;             // el fondo
};
layout(binding = 1) uniform sampler2D signos;
layout(binding = 2) uniform sampler2D visita;

const float PISO = 0.885;
const float TALLA = 0.81;       // lo que mide en pantalla un cuadro de Sudo, en altos
const float ALTURA = 0.494;     // y dónde va su centro, para que pise el piso
const float FINA = 0.0080;     // lo ancho de un signo en la cortina del fondo, que es la que lo dibuja
const float NOTA = 101.0;       // de los signos, el que atrapa: dos corcheas unidas

float azar(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

// Sudo, en su hoja de 12 × 12 cuadros: cuánta luz le toca a ese punto y si ahí está él.
vec2 sudo(vec2 c) {
    if (any(lessThan(c, vec2(0.004))) || any(greaterThan(c, vec2(0.996)))) return vec2(0.0);
    float a = textureLod(visita, (vec2(mod(cuadro.x, 12.0), floor(cuadro.x / 12.0)) + c) / 12.0, 0.0).r;
    float b = textureLod(visita, (vec2(mod(cuadro.y, 12.0), floor(cuadro.y / 12.0)) + c) / 12.0, 0.0).r;
    float v = mix(a, b, cuadro.z);
    return vec2(clamp((v - 0.15) / 0.85, 0.0, 1.0), smoothstep(0.04, 0.12, v));
}

// Cuánto trae corrida a Sudo cada columna: baja del cielo hasta su lugar y, al irse, sigue de largo.
vec2 corrida(float col) {
    float turno = azar(vec2(col, 5.0));
    float viene = clamp(llega * 1.7 - 0.7 * turno, 0.0, 1.0), va = clamp(deshace * 1.7 - 0.7 * turno, 0.0, 1.0);
    return 0.5 - vec2(0.0, 1.12 * (va * va - pow(1.0 - viene, 2.2)));
}

// Una cortina: p y ancho, el de cada signo, van en altos de pantalla (0 arriba); corre la separa de las demás.
vec3 cortina(vec2 p, float corre, float ancho, float rapidez, float semilla, float cuantas, float borroso, float foto) {
    float alto = ancho * 1.42;
    vec2 q = vec2((p.x + corre) / ancho, p.y / alto);
    float col = floor(q.x), ren = floor(q.y);
    vec2 d = fract(q);
    float s1 = azar(vec2(col, semilla)), s2 = azar(vec2(col, semilla + 7.7));
    float renglones = 1.0 / alto;
    float largo = mix(11.0, 34.0, s2) * (0.7 + 0.3 * renglones / 40.0);
    float vuelta = renglones * mix(0.85, 1.45, azar(vec2(col, semilla + 3.1))) + largo;
    float baja = reloj * rapidez * mix(0.62, 1.5, s1) + s1 * 531.0 + s2 * 97.0;
    float n = floor(baja / vuelta);
    float frente = floor(baja - n * vuelta);
    // No todas las columnas llueven a la vez.
    float hay = step(azar(vec2(col + n * 13.0, semilla + 1.9)), cuantas);
    float atras = frente - ren;
    float fuerza = atras < 0.0 ? 0.0 : exp(-atras / largo * 3.1) * hay;
    float punta = (atras >= 0.0 && atras < 1.0 ? 1.0 : 0.0) * hay;

    // Cada signo cambia a su paso; unos pocos no se están quietos.
    float suyo = azar(vec2(col * 1.7 + n * 5.0, ren + semilla * 3.0));
    float paso = suyo > 0.90 ? 7.0 : 0.22 + 0.5 * suyo;
    float cual = azar(vec2(col + floor(reloj * paso + suyo * 40.0) * 0.71 + n, ren * 1.31 + semilla));
    // La onda de notas que suelta Sudo: por donde ya pasó, casi todo lo que llueve es música.
    vec2 celda = (vec2(col, ren) + 0.5) * vec2(ancho, alto) - vec2(corre, 0.0);
    float lejos = length(celda - fiesta.xy) - fiesta.z;
    float musical = step(azar(vec2(ren + n * 3.0, col + semilla * 5.0)), 0.20 + 0.64 * smoothstep(0.06, -0.06, lejos) * fiesta.w);
    float numero = musical > 0.5 ? 96.0 + floor(cual * 31.99) : floor(cual * 95.99);
    vec2 hoja = (vec2(mod(numero, 16.0), floor(numero / 16.0)) + clamp(d, 0.01, 0.99)) / vec2(16.0, 8.0);
    vec3 tinta = textureLod(signos, hoja, borroso).rgb;

    // Donde está Sudo manda él: cada signo brilla lo que le toca, y por detrás va su luz.
    float figura = 0.0, blanco = 0.0, libre = 1.0;
    if (foto > 0.0) {
        vec2 el = vec2(lugar * proporcion, ALTURA), donde = corrida(col);
        vec2 r = sudo((celda - el) / TALLA + donde);
        vec2 aqui = sudo((p - el) / TALLA + donde);
        figura = aqui.x * aqui.y;
        // La nota lo alumbra de cerca.
        vec2 junto = celda - suelta.xy;
        float claridad = 0.05 + 0.95 * smoothstep(0.06, 0.95, r.x) + exp(-dot(junto, junto) * 110.0) * 0.55 * suelta.w;
        fuerza = mix(fuerza, claridad * (0.82 + 0.18 * azar(vec2(col + floor(reloj * 3.0), ren))), r.y);
        blanco = smoothstep(0.62, 1.0, claridad) * r.y;
        libre = 1.0 - aqui.y;
        punta *= 1.0 - r.y;
        musical *= 1.0 - 0.8 * r.y;
    }
    fuerza = max(fuerza, exp(-lejos * lejos * 260.0) * 0.85 * fiesta.w);

    float parpadea = 0.78 + 0.22 * azar(vec2(col + 3.0, ren + floor(reloj * 9.0) * 0.37 + semilla));
    vec3 color = mix(hondo.rgb, claro.rgb, smoothstep(0.02, 0.62, fuerza));
    color = mix(color, nota.rgb * (0.35 + 0.75 * smoothstep(0.0, 0.6, fuerza)), musical * 0.85);
    vec3 luz = color * (tinta.r * (0.10 + 1.05 * fuerza) + tinta.g * 0.34 * fuerza) * parpadea * step(0.004, fuerza);
    luz += cabeza.rgb * (tinta.r * 1.05 + tinta.g * 0.55) * punta;
    luz += cabeza.rgb * tinta.r * blanco * 0.55 + claro.rgb * figura * figura * 0.34;
    // El signo que ya se apagó se queda grabado un momento en el vidrio.
    luz += hondo.rgb * tinta.r * 0.16 * step(suyo, 0.35);

    // El halo de la punta alumbra a sus vecinas.
    for (float i = -1.0; i < 1.5; i += 1.0) {
        float c = col + i;
        float a1 = azar(vec2(c, semilla)), a2 = azar(vec2(c, semilla + 7.7));
        float lar = mix(11.0, 34.0, a2) * (0.7 + 0.3 * renglones / 40.0);
        float vue = renglones * mix(0.85, 1.45, azar(vec2(c, semilla + 3.1))) + lar;
        float b = reloj * rapidez * mix(0.62, 1.5, a1) + a1 * 531.0 + a2 * 97.0;
        float k = floor(b / vue);
        float h = step(azar(vec2(c + k * 13.0, semilla + 1.9)), cuantas);
        vec2 e = vec2((q.x - c - 0.5) * 1.45, q.y - (b - k * vue) + 0.2);
        e.y *= e.y > 0.0 ? 1.0 : 0.34;
        luz += claro.rgb * h * exp(-dot(e, e) * 1.0) * 0.24 * libre;
    }
    return luz;
}

// La nota que cae a sus aletas, con su estela de signos.
vec3 laNota(vec2 p) {
    vec2 d = (p - suelta.xy) / vec2(suelta.z, suelta.z * 1.375);
    vec3 luz = nota.rgb * exp(-dot(d, d) * 0.9) * 0.30;
    float sube = -floor(d.y + 0.5);
    if (abs(d.x) < 0.5 && sube >= 0.0 && sube < 7.0) {
        float numero = sube < 0.5 ? NOTA : 96.0 + floor(azar(vec2(sube, floor(reloj * 6.0 + sube * 0.37))) * 31.99);
        vec2 hoja = (vec2(mod(numero, 16.0), floor(numero / 16.0)) + clamp(vec2(d.x, fract(d.y + 0.5) - 0.5) + 0.5, 0.01, 0.99)) / vec2(16.0, 8.0);
        vec3 tinta = textureLod(signos, hoja, 0.0).rgb;
        luz += sube < 0.5 ? cabeza.rgb * tinta.r * 1.5 + nota.rgb * tinta.g * 1.1 : nota.rgb * (tinta.r + tinta.g * 0.3) * exp(-sube * 0.62) * cuadro.w;
    }
    return luz * suelta.w;
}

vec3 llueve(vec2 p) {
    vec2 m = puntero;
    vec3 c = vec3(0.0);
    if (suelta.w > 0.0) c += laNota(p + m * 0.004);
    // La lluvia le hace lugar a Sudo: pasa por detrás de él, y se ve a través de su casco.
    float aparte = 1.0 - 0.60 * asoma;
    if (asoma > 0.0) {
        vec2 s = p + m * 0.004;
        aparte *= 1.0 - 0.92 * sudo((s - vec2(lugar * proporcion, ALTURA)) / TALLA + corrida(floor((s.x + 3.0) / FINA))).y;
    }
    c += cortina(p + m * 0.004, 3.0, FINA, 12.5, 11.0, 0.90, 0.5, asoma) * mix(0.42, 1.15, asoma);
    c += cortina(p + m * 0.009, 0.0, 0.0148, 9.5, 23.0, 0.86, 0.0, 0.0) * 0.92 * aparte;
    c += cortina(p + m * 0.020, 7.0, 0.0258, 7.6, 37.0, 0.58, 0.0, 0.0) * 1.05 * aparte;
    c += cortina(p + m * 0.045, 5.0, 0.0600, 5.6, 53.0, 0.26, 2.7, 0.0) * 0.34 * aparte;
    return c;
}

void main() {
    // La cámara no está del todo quieta.
    vec2 p = vec2(qt_TexCoord0.x * proporcion, qt_TexCoord0.y);
    vec2 centro = vec2(proporcion * 0.5, 0.45);
    float ladeo = 0.010 * sin(reloj * 0.11) + puntero.x * 0.006;
    float cerca = 1.035 + 0.018 * sin(reloj * 0.07);
    p = centro + mat2(cos(ladeo), sin(ladeo), -sin(ladeo), cos(ladeo)) * (p - centro) / cerca;

    float horizonte = PISO + 0.004 * puntero.y;
    float abajo = p.y - horizonte;
    vec3 c;
    vec3 aire = noche.rgb * (0.55 + 0.9 * exp(-pow(length((p - vec2(proporcion * 0.5, 0.80)) * vec2(0.75, 1.5)), 2.0) * 2.2));
    if (abajo < 0.0) {
        c = aire + llueve(p);
    } else {
        // El piso: la misma lluvia al revés, estirada y más tenue mientras más cerca.
        float hondura = abajo / (1.0 - horizonte + 0.02);
        vec2 r = vec2(centro.x + (p.x - centro.x) / (1.0 + hondura * 0.35), horizonte - abajo * 1.25);
        float onda = sin(r.x * 60.0 + reloj * 1.1) * 0.0007 * hondura;
        r.x += onda + (azar(vec2(floor(p.y * 700.0), 3.0)) - 0.5) * 0.004 * hondura;
        c = noche.rgb * 0.35 + llueve(r) * 0.62 * exp(-hondura * 1.7);
        c += claro.rgb * 0.05 * exp(-hondura * 9.0);
    }
    c += claro.rgb * 0.045 * exp(-pow(abajo / 0.012, 2.0));

    // Las orillas se apagan y los brillos no se queman.
    vec2 v = qt_TexCoord0 - 0.5;
    c *= 1.0 - 0.62 * smoothstep(0.30, 0.86, length(v * vec2(1.05, 0.95)));
    c = c / (1.0 + max(max(c.r, c.g), c.b) * 0.32) * 1.22;
    c += (azar(gl_FragCoord.xy) - 0.5) / 255.0;
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
