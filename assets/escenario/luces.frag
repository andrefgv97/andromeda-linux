#version 440
#extension GL_GOOGLE_include_directive : enable
// Luces: la parrilla de un escenario con humo. Ocho cabezas móviles, una por cada parte del
// sonido; cuatro focos de piso que contestan al bajo; y dos cegadoras que solo prenden con la
// tarola fuerte.
#include "comun.glsl"

float segmento(vec2 p, vec2 a, vec2 b) {
    vec2 pa = p - a, ba = b - a;
    return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0));
}

vec3 pintura(float i) {
    // Los filtros de color, repartidos por parejas para que la parrilla se vea simétrica.
    float k = mod(i, 4.0);
    vec3 c = k < 0.5 ? VIOLETA : k < 1.5 ? CIAN : k < 2.5 ? ROSA : vec3(0.30, 0.36, 1.0);
    return mix(c, tinte.rgb, tinte.a * 0.55);
}

// Un haz: cono con el borde suave, más brillante cerca de la lámpara, y el humo que lo dibuja.
float haz(vec2 p, vec2 nace, float angulo, float abre, float humo) {
    vec2 d = p - nace;
    vec2 va = vec2(sin(angulo), cos(angulo));
    float largo = dot(d, va);
    if (largo < 0.0) {
        return 0.0;
    }
    float lado = abs(dot(d, vec2(va.y, -va.x)));
    float ancho = 0.011 + largo * abre;
    float dentro = smoothstep(ancho, ancho * 0.12, lado);
    return dentro * (0.65 * exp(-largo * 1.35) + 0.10) * (0.42 + 1.05 * humo) * smoothstep(0.0, 0.03, largo);
}

void main() {
    // y crece hacia abajo, como en la pantalla; el centro del piso está en (0, 0.5).
    vec2 p = (qt_TexCoord0 - vec2(0.5, 0.5)) * vec2(proporcion, 1.0);
    vec3 c = NOCHE * 0.55;

    vec2 viento = vec2(tiempo * 0.035, -tiempo * 0.012);
    float humo = nube(p * 2.6 + viento) * 0.65 + nube(p * 6.0 - viento * 1.7 + 3.0) * 0.35;
    humo = smoothstep(0.18, 0.82, humo);
    float piso = 0.36;

    // El telón de fondo: tela con pliegues que recoge un poco de cada luz.
    float pliegue = 0.5 + 0.5 * sin(p.x * 58.0 + 2.2 * sin(p.x * 7.0) + 0.6 * sin(p.y * 3.0 + tiempo * 0.12));
    float tela = (0.30 + 0.70 * pliegue * pliegue) * smoothstep(0.02, 0.10, piso - p.y);

    vec3 suma = vec3(0.0), moja = vec3(0.0);
    for (int n = 0; n < 8; ++n) {
        float i = float(n), s = n < 4 ? graves[n] : agudos[n - 4];
        float x = (i - 3.5) / 3.5 * (proporcion * 0.5 - 0.13);
        vec2 nace = vec2(x, -0.405);
        float espejo = i < 3.5 ? 1.0 : -1.0, k = i < 3.5 ? i : 7.0 - i;
        float mueve = sin(giro * 6.2832 * 0.55 + k * 0.85) * 0.52 + 0.16 * sin(tiempo * 0.31 + k * 2.1);
        float angulo = espejo * mueve - x * 0.18;
        float fuerza = 0.10 + 1.45 * s * s + 0.28 * golpe;
        vec3 color = pintura(k + floor(giro * 0.25) );
        float h = haz(p, nace, angulo, 0.055 + 0.030 * golpe + 0.02 * s, humo);
        suma += color * h * fuerza * 1.55;
        suma += vec3(1.0) * haz(p, nace, angulo, 0.012, humo) * fuerza * 0.34;           // el centro del haz, casi blanco
        // La mancha donde el haz toca el piso.
        float toca = nace.x + tan(angulo) * (piso + 0.06 - nace.y);
        vec2 m = (p - vec2(toca, piso + 0.055)) / vec2(0.115, 0.028);
        suma += color * exp(-dot(m, m)) * fuerza * 0.75;
        moja += color * fuerza * exp(-abs(p.x - toca) * 2.4);
        // La lámpara: el lente encendido y su resplandor.
        float l = length(p - nace - vec2(sin(angulo), cos(angulo)) * 0.016);
        suma += (color * 0.0016 + vec3(0.0006)) / (l * l + 0.00035) * fuerza;
    }
    c += tela * moja * 0.050 + tela * vec3(0.10, 0.05, 0.20) * (0.35 + 0.8 * graves.y);

    // Los focos de piso, con el bajo: luz hacia arriba por los lados.
    for (int n = 0; n < 4; ++n) {
        float lado = n < 2 ? -1.0 : 1.0, k = n == 0 || n == 3 ? 1.0 : 0.62;
        vec2 nace = vec2(lado * k * (proporcion * 0.5 - 0.10), 0.43);
        float angulo = 3.14159 + lado * (0.20 + 0.16 * sin(tiempo * 0.23 + k * 4.0));
        float fuerza = 0.05 + 1.25 * graves[n == 0 || n == 3 ? 0 : 1] + 0.5 * golpe;
        suma += mix(VIOLETA, ROSA, k * 0.6) * haz(p, nace, angulo, 0.085, humo) * fuerza * 0.95;
    }

    // Las cegadoras: dos paneles de lámparas cálidas.
    for (int n = 0; n < 2; ++n) {
        vec2 nace = vec2((n == 0 ? -1.0 : 1.0) * (proporcion * 0.25), -0.375);
        vec2 q = p - nace;
        vec2 foco = vec2(abs(abs(q.x) - 0.018) , abs(abs(q.y) - 0.014));
        float l = length(foco);
        float prende = 0.02 + pow(chispa, 1.6) * (0.35 + 0.9 * agudos.y);
        suma += vec3(1.0, 0.80, 0.52) * (0.00055 / (l * l + 0.00012) + 0.055 / (length(q) + 0.10) * 0.55) * prende;
    }

    // El piso: madera oscura que refleja la parrilla.
    float abajo = smoothstep(piso - 0.004, piso + 0.012, p.y);
    vec2 tabla = vec2(p.x / (0.25 + (p.y - piso) * 2.2), 1.0 / (0.12 + max(p.y - piso, 0.0)));
    float veta = 0.72 + 0.28 * ruido(vec2(floor(tabla.x * 9.0) * 7.0, tabla.y * 3.0 + tabla.x * 2.0));
    float junta = smoothstep(0.0, 0.05, abs(fract(tabla.x * 9.0) - 0.5) * 2.0 - 0.03 + 0.02);
    c = mix(c, vec3(0.030, 0.018, 0.045) * veta * junta, abajo);
    c += abajo * moja * 0.055 * veta * exp(-(p.y - piso) * 7.0) + suma * mix(1.0, 0.72, abajo);

    // La estructura, en primer plano: dos tubos y sus diagonales, con el filo que les da la luz.
    float arriba = -0.448, bajo = -0.412, paso = 0.062;
    float tubo = min(abs(p.y - arriba), abs(p.y - bajo)) - 0.0042;
    float zig = abs(fract(p.x / paso) - 0.5) * 2.0;
    float diagonal = abs(p.y - mix(bajo, arriba, zig)) * 0.86 - 0.0022;
    float fierro = min(tubo, max(diagonal, max(arriba - p.y, p.y - bajo)));
    float mascara = smoothstep(0.0016, -0.0010, fierro);
    float filo = smoothstep(0.0, -0.0032, fierro) * 0.5 + 0.5;
    c = mix(c, vec3(0.040, 0.036, 0.062) + (0.05 + 0.10 * volumen) * (1.0 - filo) * vec3(0.75, 0.70, 1.0) + moja * 0.02, mascara);
    // Las cabezas: el yugo y el cuerpo de cada lámpara.
    for (int n = 0; n < 8; ++n) {
        float i = float(n), x = (i - 3.5) / 3.5 * (proporcion * 0.5 - 0.13);
        float espejo = i < 3.5 ? 1.0 : -1.0, k = i < 3.5 ? i : 7.0 - i;
        float mueve = sin(giro * 6.2832 * 0.55 + k * 0.85) * 0.52 + 0.16 * sin(tiempo * 0.31 + k * 2.1);
        float angulo = espejo * mueve - x * 0.18;
        vec2 eje = vec2(x, -0.405), va = vec2(sin(angulo), cos(angulo));
        float cuerpo = segmento(p, eje - va * 0.012, eje + va * 0.008) - 0.0115;
        float yugo = max(abs(length(p - eje) - 0.0185) - 0.0022, p.y - eje.y);
        float pieza = min(cuerpo, yugo);
        c = mix(c, vec3(0.030, 0.027, 0.048) + vec3(0.16, 0.14, 0.26) * smoothstep(-0.0005, -0.004, -abs(pieza)) * 0.4, smoothstep(0.0014, -0.0008, pieza));
    }

    c *= 1.0 - 0.35 * pow(length(p) / (0.5 * length(vec2(proporcion, 1.0))), 3.0);
    fragColor = vec4(tono(c), 1.0) * qt_Opacity;
}
