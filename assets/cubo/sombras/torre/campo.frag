#version 440
/*
    Lo que se ve desde la torre de Cabinas y casi no cambia: el cielo a la hora que es, los volcanes, la
    ciudad, la pista y la plataforma. Se dibuja una vez y se guarda; los aviones van encima (aviones.frag).

    En metros: la x a la derecha, la y hacia arriba y la z hacia el fondo, con la torre en el origen. No
    hay cámara inclinada sino corrida, como en las fotos de edificios: lo vertical se queda vertical.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float lejos;        // cuántos pixeles mide un metro a un metro
    vec2 medida;
    float horizonte;    // a cuántos pixeles del borde de arriba
    float torre;        // qué tan alta es, en metros
    float sol;          // su altura, en grados: negativa, ya se metió
    float rumbo;        // hacia dónde está, en radianes desde el frente
    vec4 pista;         // dónde empieza su eje (x, z) y hacia dónde va (x, z)
    vec4 suelo;         // el largo de la pista y, de la plataforma, su orilla de cerca, la de lejos y la izquierda
};

const float PI = 3.14159265;

float azar(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float ruido(vec2 p)
{
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(azar(i), azar(i + vec2(1, 0)), f.x), mix(azar(i + vec2(0, 1)), azar(i + vec2(1, 1)), f.x), f.y);
}
float nube(vec2 p)
{
    float s = 0.0, a = 0.5;
    for (int i = 0; i < 5; ++i) { s += a * ruido(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; }
    return s;
}

// De la noche al mediodía, según la altura del sol: cinco colores y en medio, lo de en medio.
vec3 segun(float e, vec3 noche, vec3 azul, vec3 ocaso, vec3 dorada, vec3 dia)
{
    vec3 c = mix(noche, azul, smoothstep(-16.0, -6.0, e));
    c = mix(c, ocaso, smoothstep(-6.0, 0.0, e));
    c = mix(c, dorada, smoothstep(0.0, 9.0, e));
    return mix(c, dia, smoothstep(9.0, 28.0, e));
}

vec3 cielo(vec3 d, vec3 haciaSol, float disco)
{
    float alto = clamp(d.y / 0.16, 0.0, 1.0), cerca = max(dot(normalize(vec3(d.x, 0.0, d.z)), normalize(vec3(haciaSol.x, 0.0, haciaSol.z))), 0.0);
    vec3 abajo = segun(sol, vec3(0.040, 0.036, 0.088), vec3(0.330, 0.170, 0.290), vec3(0.95, 0.42, 0.22), vec3(0.98, 0.72, 0.46), vec3(0.66, 0.80, 0.92));
    vec3 arriba = segun(sol, vec3(0.010, 0.010, 0.034), vec3(0.040, 0.050, 0.170), vec3(0.17, 0.18, 0.42), vec3(0.30, 0.46, 0.72), vec3(0.20, 0.42, 0.76));
    vec3 opuesto = segun(sol, vec3(0.034, 0.030, 0.080), vec3(0.120, 0.100, 0.260), vec3(0.52, 0.36, 0.48), vec3(0.72, 0.70, 0.74), vec3(0.66, 0.80, 0.92));
    vec3 c = mix(mix(opuesto, abajo, pow(cerca, 2.2)), arriba, pow(alto, 0.62));
    // El sol y su resplandor.
    float a = max(dot(d, haciaSol), 0.0);
    c += segun(sol, vec3(0), vec3(0.20, 0.07, 0.06), vec3(1.0, 0.42, 0.16), vec3(1.0, 0.72, 0.40), vec3(0.8, 0.8, 0.7)) * (0.55 * pow(a, 24.0) + 0.5 * disco * pow(a, 220.0));
    c += vec3(1.0, 0.86, 0.62) * 2.4 * disco * smoothstep(0.99968, 0.99986, a) * smoothstep(-1.5, 0.0, sol);
    return c;
}

// Las estrellas, y la galaxia que le da nombre a todo esto.
vec3 estrellas(vec3 d, float noche)
{
    vec2 q = vec2(atan(d.x, d.z), d.y) * 210.0, i = floor(q);
    float r = azar(i), brillo = 0.0;
    if (r > 0.955) {
        vec2 lugar = vec2(azar(i + 7.1), azar(i + 3.7)) * 0.7 + 0.15;
        brillo = smoothstep(0.26, 0.0, length(fract(q) - lugar)) * (0.25 + 0.75 * pow(azar(i + 1.3), 3.0)) * 1.4;
    }
    vec3 c = mix(vec3(0.75, 0.82, 1.0), vec3(1.0, 0.88, 0.72), azar(i + 9.2)) * brillo;
    vec2 g = vec2(atan(d.x, d.z) - 0.40, d.y - 0.108);
    g = mat2(0.90, 0.44, -0.44, 0.90) * g * vec2(1.0, 1.0) / vec2(0.088, 0.027);
    float ra = length(g), an = atan(g.y, g.x);
    float brazos = 0.55 + 0.45 * cos(2.0 * an + 6.5 * log(ra + 0.10));
    float disco = exp(-ra * 2.5) * brazos + 1.1 * exp(-ra * ra * 26.0);
    float grano = 0.55 + 0.9 * ruido(q * 5.0) * ruido(q * 2.3 + 4.0);
    c += (mix(vec3(0.52, 0.50, 1.0), vec3(1.0, 0.86, 0.76), exp(-ra * 3.4)) * disco * grano) * 0.95 * smoothstep(1.25, 0.6, ra);
    return c * noche;
}

float cerros(float x, float semilla, float quebrado)
{
    return ruido(vec2(x * 3.1 + semilla, semilla)) * 0.6 + ruido(vec2(x * 9.0 * quebrado + semilla, 2.0)) * 0.27 + ruido(vec2(x * 31.0 * quebrado, semilla)) * 0.10;
}

// El eje de la pista más cercano a ese punto del suelo: (a lo largo, de lado).
vec2 en_pista(vec2 p) { vec2 q = p - pista.xy; return vec2(dot(q, pista.zw), q.x * pista.w - q.y * pista.z); }

// Una raya con la orilla suave, aunque de lejos mida menos de un pixel.
float raya(float x, float medio, float px) { return clamp((medio - abs(x)) / px + 0.5, 0.0, 1.0) * min(1.0, 2.0 * medio / px); }

vec3 piso(vec2 p, float lejania, float noche, vec3 luzSol, vec3 ambiente, vec3 haciaSol)
{
    // Lo que mide un pixel ahí: a lo ancho y, mucho más, a lo hondo.
    float ancho = lejania / lejos, hondo = lejania * lejania / (lejos * torre), px = mix(ancho, hondo, 0.35);
    vec2 r = en_pista(p);
    float pasto = nube(p * 0.035), brizna = mix(ruido(p * vec2(1.9, 0.7)), 0.5, smoothstep(250.0, 700.0, lejania));
    vec3 c = mix(vec3(0.115, 0.150, 0.058), vec3(0.235, 0.235, 0.095), pasto) * (0.74 + 0.5 * brizna);
    c *= 0.93 + 0.14 * smoothstep(-0.2, 0.2, sin(r.y * 0.21)) * smoothstep(900.0, 300.0, lejania);       // por dónde pasó la podadora

    // La pista, y la calle que la une con la plataforma.
    float largo = suelo.x, dentro = clamp((24.0 - abs(r.y)) / px + 0.5, 0.0, 1.0) * clamp((r.x + 30.0) / px + 0.5, 0.0, 1.0) * clamp((largo - r.x) / px + 0.5, 0.0, 1.0);
    vec3 asfalto = vec3(0.105, 0.105, 0.118) * (0.80 + 0.4 * nube(p * 0.11)) * (0.92 + 0.16 * mix(ruido(p * 2.2), 0.5, smoothstep(250.0, 600.0, lejania)));
    asfalto *= 1.0 - 0.45 * exp(-r.y * r.y / 40.0) * (0.4 + 0.6 * ruido(vec2(r.x * 0.03, r.y * 0.9)));     // el hule de las llantas
    float pintura = raya(r.y, 0.55, px) * step(fract(r.x / 50.0), 0.6) * step(60.0, r.x);
    pintura = max(pintura, raya(abs(r.y) - 21.6, 0.5, px));
    pintura = max(pintura, raya(fract(r.y / 5.4) * 5.4 - 2.7, 1.1, px) * step(6.0, r.x) * step(r.x, 38.0) * step(abs(r.y), 20.0) * step(2.0, abs(r.y)));
    pintura = max(pintura, raya(abs(r.y) - 8.5, 2.2, px) * step(200.0, r.x) * step(r.x, 245.0));
    for (float k = 0.0; k < 2.0; ++k) pintura = max(pintura, raya(abs(r.y) - 11.0, 3.2, px) * step(110.0 + 190.0 * k, r.x) * step(r.x, 133.0 + 190.0 * k));
    asfalto = mix(asfalto, vec3(0.80, 0.80, 0.76), pintura * (0.70 + 0.25 * ruido(p * 1.3)));
    c = mix(c, asfalto, dentro);

    float calle = 0.0, guia = 0.0;
    float cabecera = pista.x + pista.z * 20.0, frente = suelo.z - 14.0;
    {
        // De la cabecera a la plataforma, derecho.
        vec2 a = pista.xy + pista.zw * 16.0, b = vec2(suelo.w + 34.0, frente), ab = b - a;
        float k = clamp(dot(p - a, ab) / dot(ab, ab), 0.0, 1.0), d = length(p - a - ab * k);
        calle = clamp((11.0 - d) / px + 0.5, 0.0, 1.0);
        guia = raya(d, 0.32, px);
    }
    vec3 concreto = vec3(0.330, 0.322, 0.300) * (0.76 + 0.36 * nube(p * 0.055)) * (0.94 + 0.12 * azar(floor(p / 7.5)));
    vec2 junta = abs(fract(p / 7.5) - 0.5) * 7.5;
    concreto *= 1.0 - 0.30 * max(raya(3.75 - junta.x, 0.09, ancho), raya(3.75 - junta.y, 0.09, hondo));
    concreto *= 1.0 - 0.26 * smoothstep(0.62, 0.80, nube(p * 0.16 + 9.0));                                // manchas de aceite
    float plataforma = clamp((p.y - suelo.y) / px + 0.5, 0.0, 1.0) * clamp((suelo.z - p.y) / px + 0.5, 0.0, 1.0) * clamp((p.x - suelo.w) / px + 0.5, 0.0, 1.0);
    c = mix(c, vec3(0.150, 0.148, 0.155) * (0.8 + 0.4 * nube(p * 0.12)), calle * (1.0 - dentro));
    c = mix(c, concreto, plataforma);
    // Las rayas amarillas por donde rueda la llanta de la nariz: de entrada, de salida y una por puerta.
    float amarilla = max(raya(p.y - frente, 0.30, hondo) * step(suelo.w + 34.0, p.x), raya(p.y - (suelo.y + 13.0), 0.30, hondo) * step(suelo.w + 16.0, p.x)) * plataforma;
    float puerta = p.x + 16.0 - 32.0 * round((p.x + 16.0) / 32.0);
    amarilla = max(amarilla, raya(puerta, 0.24, ancho) * step(suelo.y + 13.0, p.y) * step(p.y, frente) * step(-17.0, p.x) * step(p.x, 146.0));
    amarilla = max(amarilla, guia * (1.0 - plataforma) * (1.0 - dentro));
    c = mix(c, vec3(0.90, 0.62, 0.10), amarilla * 0.85);

    // La luz: el sol, el cielo y, de noche, los postes de la plataforma.
    vec3 luz = ambiente + luzSol * max(haciaSol.y, 0.0);
    float poste = 0.0;
    for (float k = 0.0; k < 5.0; ++k) {
        vec2 q = p - vec2(-38.0 + 48.0 * k, suelo.y + 4.0);
        poste += exp(-dot(q, q) / 1500.0) + 0.20 * exp(-dot(q, q) / 9000.0);
    }
    luz += vec3(1.0, 0.86, 0.62) * poste * 0.62 * noche;
    return c * luz;
}

vec3 brillo(vec2 d, float r, vec3 c) { float q = dot(d, d) / (r * r); return c * (exp(-q * 5.0) * 1.5 + 0.22 * exp(-q * 0.75)); }

vec2 en_pantalla(vec3 p) { return vec2(medida.x * 0.5 + lejos * p.x / p.z, horizonte + lejos * (torre - p.y) / p.z); }

// Una hilera de luces en el suelo, cada «salto» metros. En vez de recorrerlas todas, se busca cuál queda aquí.
vec3 hilera(vec2 px, vec2 desde, vec2 va, float salto, float cuantas, float r, vec3 c)
{
    float x = px.x - medida.x * 0.5;
    float s = (x * desde.y - lejos * desde.x) / (lejos * va.x - x * va.y);
    float k0 = clamp(round(s / salto), 0.0, cuantas - 1.0);
    vec3 suma = vec3(0);
    for (float j = -1.0; j < 2.0; ++j) {
        float k = clamp(k0 + j, 0.0, cuantas - 1.0);
        if (j != 0.0 && k == k0) continue;
        vec2 q = desde + va * k * salto;
        if (q.y < 40.0) continue;
        vec2 e = en_pantalla(vec3(q.x, 0.5, q.y));
        suma += brillo(px - e, max(1.7, r * lejos / q.y), c) * clamp(1.4 - q.y / 1900.0, 0.25, 1.0);
    }
    return suma;
}

float barranca(float r, float b) {
    return 0.62 * ruido(vec2(r * 3.1, b * 9.0 + 7.0)) + 0.38 * ruido(vec2(r * 8.3, b * 34.0 + 1.0));
}

void main()
{
    vec2 px = qt_TexCoord0 * medida;
    vec3 d = normalize(vec3((px.x - medida.x * 0.5) / lejos, (horizonte - px.y) / lejos, 1.0));
    float e = radians(sol);
    vec3 haciaSol = normalize(vec3(sin(rumbo) * cos(e), sin(e), cos(rumbo) * cos(e)));
    float noche = smoothstep(2.0, -9.0, sol), az = atan(d.x, d.z);
    vec3 luzSol = segun(sol, vec3(0), vec3(0), vec3(0.75, 0.32, 0.14), vec3(1.35, 0.92, 0.55), vec3(1.25, 1.20, 1.08)) * 1.25;
    vec3 ambiente = segun(sol, vec3(0.055, 0.058, 0.115), vec3(0.130, 0.120, 0.240), vec3(0.36, 0.28, 0.36), vec3(0.42, 0.42, 0.46), vec3(0.50, 0.55, 0.62));
    vec3 bruma = cielo(normalize(vec3(d.x, 0.004, d.z)), haciaSol, 0.0), c;

    if (d.y > 0.0) {
        c = cielo(d, haciaSol, 1.0) + estrellas(d, noche);
        // Nubes en franjas, alumbradas por debajo cuando el sol está bajo.
        vec2 n = vec2(az * 7.0, 1.0 / (d.y + 0.035) * 0.55);
        float masa = smoothstep(0.50, 0.78, nube(n * vec2(1.0, 0.55) + 3.0) + 0.10 * ruido(n * 6.0)) * smoothstep(0.004, 0.05, d.y);
        float canto = smoothstep(0.50, 0.78, nube((n + vec2(0.10 * sign(rumbo - az), 0.16)) * vec2(1.0, 0.55) + 3.0));
        vec3 deNube = segun(sol, vec3(0.030, 0.030, 0.062), vec3(0.200, 0.120, 0.230), vec3(0.98, 0.45, 0.32), vec3(1.0, 0.84, 0.68), vec3(0.97, 0.98, 1.0));
        c = mix(c, mix(deNube, ambiente * 0.9 + deNube * 0.35, clamp(canto, 0.0, 1.0) * 0.8), masa * mix(0.80, 0.55, noche));

        // Dos volcanes con su nieve, y los cerros de enfrente.
        float x1 = az + 0.36, x2 = az + 0.13;
        float quiebre = (ruido(vec2(az * 60.0, 3.0)) - 0.5) * 0.004 + (ruido(vec2(az * 170.0, 8.0)) - 0.5) * 0.0020;
        float cono = 0.112 * exp(-pow(abs(x1), 0.86) * 8.4) * (1.0 - 0.115 * exp(-pow((x1 - 0.003) * 88.0, 2.0))) + quiebre;
        float dormida = 0.050 * max(exp(-pow((x2 + 0.050) * 15.0, 2.0)), max(0.93 * exp(-pow((x2 - 0.012) * 17.0, 2.0)), 0.80 * exp(-pow((x2 - 0.078) * 16.0, 2.0)))) + quiebre;
        float volcan = max(cono, dormida), orilla = 1.4 / lejos;
        float nieve = smoothstep(0.0, 0.007, d.y - mix(0.040, 0.030, step(cono, dormida)) - 0.020 * ruido(vec2(az * 44.0, d.y * 60.0)) - 0.012 * ruido(vec2(az * 210.0, d.y * 36.0)));
        // Las barrancas bajan desde la cumbre: su filo serpentea, y cada una tiene su lado de luz y su lado de sombra.
        float baja = max(0.108 - d.y, 0.0), rayo = x1 / (baja + 0.016);
        float filo = x1 + (ruido(vec2(baja * 62.0, 2.0)) - 0.5) * baja * 0.55 + (ruido(vec2(baja * 210.0, 5.0)) - 0.5) * baja * 0.16;
        float falda = clamp(filo / (0.004 + baja * 0.22), -1.0, 1.0) * 0.72 + (barranca(rayo + 0.07, baja) - barranca(rayo - 0.07, baja)) * 2.6;
        float lado = clamp(0.5 + (cono > dormida ? falda : sin(x2 * 46.0) * 0.7 + (barranca(x2 * 30.0 + 0.09, d.y) - barranca(x2 * 30.0 - 0.09, d.y)) * 2.0) * sin(rumbo - az) * 0.9, 0.10, 1.0);
        vec3 roca = mix(vec3(0.17, 0.15, 0.17), vec3(1.05, 1.06, 1.12), nieve) * (ambiente * 0.95 + luzSol * lado * 0.62) * (0.86 + 0.28 * ruido(vec2(az * 130.0, d.y * 260.0)));
        c = mix(c, mix(roca, bruma, mix(0.34, 0.16, noche) * (1.0 + 0.9 * smoothstep(0.045, 0.0, d.y))), clamp((volcan - d.y) / orilla + 0.5, 0.0, 1.0));
        // La fumarola.
        vec2 f = vec2(az + 0.36 - 0.006, d.y - 0.094) * 40.0;
        float humo = smoothstep(0.34, 0.8, nube(f * vec2(1.6, 3.0) - 2.0)) * exp(-f.y * 1.4) * smoothstep(0.0, 0.25, f.y) * exp(-pow((f.x - f.y * 1.1) / (0.16 + f.y * 0.55), 2.0));
        c = mix(c, deNube * 0.92 + ambiente * 0.1, humo * 0.85);
        for (float k = 0.0; k < 2.0; ++k) {
            float alto = 0.010 + (0.024 - 0.011 * k) * cerros(az + 5.0 * k, 11.0 + 17.0 * k, 1.0);
            vec3 monte = mix(vec3(0.10, 0.12, 0.10), vec3(0.13, 0.14, 0.09), k) * (ambiente * 1.15 + luzSol * 0.30) * (0.8 + 0.4 * ruido(vec2(az * 90.0, d.y * 400.0)));
            c = mix(c, mix(monte, bruma, 0.52 - 0.24 * k), clamp((alto - d.y) / orilla + 0.5, 0.0, 1.0));
        }
    } else {
        float t = torre / max(-d.y, 1e-5);
        vec2 p = d.xz * t;
        float lejania = p.y;
        c = piso(p, lejania, noche, luzSol, ambiente, haciaSol);
        c = mix(c, bruma, (1.0 - exp(-lejania / 4200.0)) * mix(0.86, 0.72, noche));
    }

    // La ciudad, pegada al horizonte: casas de día, y de noche miles de focos.
    float y = horizonte - px.y;
    vec2 casa = vec2(floor(px.x / 5.0), 0.0);
    float techo = 2.0 + 5.0 * azar(casa) * ruido(vec2(px.x * 0.012, 4.0)) + 9.0 * step(0.965, azar(casa + 5.0)) * ruido(vec2(px.x * 0.006, 1.0));
    float hay = smoothstep(0.34, 0.80, ruido(vec2(az * 4.4 + 21.3, 6.0)) + 0.22 * (ruido(vec2(az * 23.0, 3.0)) - 0.5));
    c = mix(c, mix(vec3(0.34, 0.32, 0.33) * (ambiente + luzSol * 0.35) * (0.7 + 0.6 * azar(casa + 2.0)), bruma, 0.45), step(-1.0, y) * step(y, techo * hay) * 0.9);
    vec2 foquito = floor(px / vec2(2.6, 2.2));
    float prende = step(0.93 - 0.26 * hay, azar(foquito + 31.0)) * hay * smoothstep(3.0 + 9.0 * hay * azar(floor(foquito / vec2(5.0, 99.0))), 0.0, abs(y - 0.5));
    vec3 tono = azar(foquito + 3.0) < 0.62 ? vec3(1.0, 0.70, 0.36) : azar(foquito + 6.0) < 0.6 ? vec3(1.0, 0.92, 0.78) : vec3(0.55, 0.78, 1.0);
    c += tono * prende * (0.30 + 0.9 * azar(foquito + 12.0)) * noche * exp(-pow(length(fract(px / vec2(2.6, 2.2)) - 0.5) * 1.5, 2.0));
    c += vec3(1.0, 0.62, 0.30) * 0.075 * hay * exp(-abs(y) / 11.0) * noche;

    // Las luces del campo: blancas en la orilla de la pista, verdes en la cabecera, azules en las calles.
    float prendidas = mix(0.20, 1.0, smoothstep(12.0, -3.0, sol));
    vec2 lado = vec2(pista.w, -pista.z);
    vec3 luces = hilera(px, pista.xy + lado * 25.5, pista.zw, 60.0, floor(suelo.x / 60.0) + 1.0, 0.95, vec3(1.0, 0.84, 0.58))
               + hilera(px, pista.xy - lado * 25.5, pista.zw, 60.0, floor(suelo.x / 60.0) + 1.0, 0.95, vec3(1.0, 0.84, 0.58))
               + hilera(px, pista.xy - lado * 21.0 - pista.zw * 6.0, lado, 6.0, 8.0, 0.72, vec3(0.20, 1.0, 0.52))
               + hilera(px, pista.xy + pista.zw * (suelo.x + 4.0) - lado * 21.0, lado, 6.0, 8.0, 0.9, vec3(1.0, 0.16, 0.12))
               + hilera(px, vec2(suelo.w, suelo.z + 1.0), vec2(1.0, 0.0), 24.0, 14.0, 0.50, vec3(0.20, 0.42, 1.0))
               + hilera(px, vec2(suelo.w - 1.0, suelo.y), vec2(0.0, 1.0), 16.0, 7.0, 0.50, vec3(0.20, 0.42, 1.0));
    c += luces * prendidas;

    c = c * (1.0 + 0.10 * c) / (0.92 + 0.42 * c);           // que lo más claro no se queme
    c = pow(max(c, 0.0), vec3(1.0 / 1.75));
    c += (azar(px + 0.37) - 0.5) / 160.0;
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
