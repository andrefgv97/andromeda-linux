/*
    El oficio de las tres sombras del ventanal de Cabinas (orbita, rueda y naves): cómo se dibuja aquí. Como en el
    ánime de celuloide: tonos planos de orilla dura, una sombra que es de otro color y no más negra, contornos de
    tinta y el borde encendido. Lo incluyen las tres, así que la luz es la misma en todas.

    En metros: la x a la derecha, la y hacia arriba y la z hacia el fondo; el piso del muelle está a la altura
    cero y nosotros, «torre» metros arriba. No hay cámara inclinada sino corrida, como en las fotos de edificios:
    lo vertical se queda vertical. El planeta va aparte: mide uno de radio.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
const float PI = 3.14159265;
#define C(r, g, b) (vec3(r, g, b) / 255.0)
#define TINTA C(12.0, 8.0, 36.0)
const float IZQUIERDA = -86.0;               // dónde empieza el piso del muelle; por la derecha sigue y sigue

float azar(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float azar(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yzx + 33.33); return fract((p.x + p.y) * p.z); }
float ruido(vec2 p)
{
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(azar(i), azar(i + vec2(1, 0)), f.x), mix(azar(i + vec2(0, 1)), azar(i + vec2(1, 1)), f.x), f.y);
}
float ruido(vec3 p)
{
    vec3 i = floor(p), f = fract(p);
    f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    return mix(mix(mix(azar(i), azar(i + vec3(1, 0, 0)), f.x), mix(azar(i + vec3(0, 1, 0)), azar(i + vec3(1, 1, 0)), f.x), f.y),
               mix(mix(azar(i + vec3(0, 0, 1)), azar(i + vec3(1, 0, 1)), f.x), mix(azar(i + vec3(0, 1, 1)), azar(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

// De qué lado del corte queda, con la orilla lisa. «px», cuánto cambia el valor en un punto.
float corta(float v, float donde, float px) { return clamp((v - donde) / max(px, 1e-6) + 0.5, 0.0, 1.0); }
// Una línea de tinta sobre el corte, de tantos pixeles de ancho.
float linea(float v, float donde, float px, float ancho) { float g = ancho / grano; return clamp(g * 0.5 + 0.5 - abs(v - donde) / max(px, 1e-6), 0.0, 1.0) * min(1.0, g); }
vec3 segun(float e, vec3 noche, vec3 azul, vec3 ocaso, vec3 dorada, vec3 dia)
{
    vec3 c = mix(noche, azul, smoothstep(-16.0, -6.0, e));
    c = mix(c, ocaso, smoothstep(-6.0, 0.0, e));
    c = mix(c, dorada, smoothstep(0.0, 9.0, e));
    return mix(c, dia, smoothstep(9.0, 28.0, e));
}

vec3 haciaDonde(vec2 px) { return normalize(vec3((px.x - medida.x * 0.5) / lejos, (horizonte - px.y) / lejos, 1.0)); }
vec2 en_pantalla(vec3 p) { return vec2(medida.x * 0.5 + lejos * p.x / p.z, horizonte + lejos * (torre - p.y) / p.z); }


// ── El planeta: dónde está y hacia dónde queda el sol ──
const float ORILLA = 58.0 * PI / 180.0;      // qué tan grande se ve: de su centro a su orilla
const float BAJO = -1.6 * PI / 180.0;        // cuánto queda su orilla por debajo de nuestra altura
const float LADEO = -0.075;                  // vamos un poco ladeados
vec3 alPlaneta()
{
    float c = cos(LADEO), s = sin(LADEO), a = BAJO + ORILLA;
    return normalize(vec3(sin(a) * s, -sin(a) * c, cos(a)));
}
// El sol: «sol» grados por encima de la orilla del planeta, hacia el rumbo que lleva. A mediodía queda arriba y un
// poco atrás de nosotros.
vec3 alSol(vec3 n)
{
    float e = radians(sol + 1.05 * max(sol - 6.0, 0.0));
    vec3 frente = normalize(vec3(sin(rumbo), 0.0, cos(rumbo))), hacia = cross(normalize(cross(n, frente)), n);
    return normalize(n * cos(ORILLA + e) + hacia * sin(ORILLA + e));
}

// ── El volumen, a tinta ──
float caja(vec3 p, vec3 m) { vec3 q = abs(p) - m; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0); }
float tubo(vec3 p, vec3 a, vec3 b, float r) { vec3 q = p - a, l = b - a; return length(q - l * clamp(dot(q, l) / dot(l, l), 0.0, 1.0)) - r; }
mat3 marco(vec3 eje, vec3 arriba) { vec3 z = normalize(eje), x = normalize(cross(arriba, z)); return mat3(x, cross(z, x), z); }
// Dos piezas que se juntan: la más cercana, qué es, y a cuánto queda la otra: donde se tocan va una línea.
void pieza(inout vec3 d, float otra, float cual) { if (otra < d.x) d = vec3(otra, cual, d.x); else d.z = min(d.z, otra); }

// La luz de esta hora, en tres tonos y un filo: el lado del sol, el medio, la sombra (que es de otro color, no más
// negra) y el borde que enciende el planeta.
struct Luces { vec3 clave, haciaSol, haciaPlaneta, claro, medio, sombra, filo, contra; float noche; };
Luces luces(vec3 haciaSol, vec3 haciaPlaneta)
{
    Luces z;
    float dia = smoothstep(4.0, 26.0, sol);
    z.noche = smoothstep(11.0, -3.0, sol);
    // De noche, la luna y las lámparas; a mediodía, el sol un poco de lado: de frente no hay sombras que dibujar.
    z.clave = normalize(mix(mix(haciaSol, normalize(haciaSol + vec3(-0.70, 0.10, -0.75)), dia), vec3(-0.42, 0.72, -0.55), smoothstep(0.0, -5.0, sol)));
    z.haciaPlaneta = haciaPlaneta;
    z.haciaSol = haciaSol;
    z.claro = segun(sol, C(122, 128, 214), C(140, 122, 208), C(255, 168, 134), C(255, 220, 172), C(255, 252, 244));
    z.medio = segun(sol, C(76, 78, 156), C(92, 76, 158), C(176, 104, 154), C(208, 156, 172), C(190, 190, 234));
    z.sombra = segun(sol, C(42, 38, 98), C(50, 40, 104), C(86, 56, 126), C(108, 82, 150), C(108, 102, 174));
    z.filo = segun(sol, C(92, 120, 236), C(150, 120, 244), C(255, 122, 122), C(255, 170, 122), C(132, 214, 255));
    // A contraluz, el sol dibuja la orilla de las cosas: solo cuando anda bajo.
    z.contra = C(255, 206, 132) * smoothstep(-3.0, 1.0, sol) * smoothstep(24.0, 12.0, sol);
    return z;
}
// El color de un punto: escalones de orilla dura, rayado de plumilla donde se va la luz, brillo y filo.
vec3 cel(vec3 piel, vec3 n, vec3 d, Luces z, float libre, float lustre, vec2 px)
{
    float L = min(dot(n, z.clave), libre * 2.0 - 1.0), k = 1.0 - max(dot(n, -d), 0.0);
    vec3 c = piel * (L > 0.34 ? z.claro : L > 0.0 ? z.medio : z.sombra);
    float achura = abs(fract((px.x * 0.62 + px.y) / 4.4) - 0.5) * 4.4;
    if (lustre < 0.5 && L <= 0.0 && L > -0.22 && achura < 1.5 + 6.0 * L) c = mix(c, piel * z.medio, 0.55);        // en lo muy redondo o muy delgado, estorba
    vec3 h = normalize(z.clave - d);
    if (lustre > 0.0 && L > 0.0 && dot(n, h) > 1.0 - 0.10 * lustre) c = mix(c, vec3(1.0), 0.85 * (1.0 - 0.45 * z.noche));
    if (k > 0.60 && dot(n, z.haciaPlaneta) > -0.05) c = mix(c, z.filo, 0.72);
    if (k > 0.52 && dot(n, z.haciaSol) > 0.30) c = mix(c, C(255, 214, 142), z.contra.r);
    return c;
}
