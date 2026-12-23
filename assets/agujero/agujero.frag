#version 440
// Agujero Negro: cada punto de la pantalla lanza un rayo de luz hacia atrás y lo sigue mientras
// la gravedad lo dobla (métrica de Schwarzschild). Por eso el disco se ve también por encima y
// por debajo del hueco: es la parte de atrás, doblada. El lado que viene hacia ti brilla más,
// y todo pierde fuerza y se enrojece al acercarse al borde, como en uno de verdad.
//
// Las medidas van en radios del agujero: 1 es el horizonte, 1.5 donde la luz da vueltas, 3 la
// última órbita en la que algo aguanta sin caer.
//
// SPDX-FileCopyrightText: 2026 Andromeda Linux
// SPDX-License-Identifier: GPL-2.0-or-later
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float tiempo;       // segundos
    float brillo;       // cuánto se ha tragado: de 0 (dormido) a 1
    float prende;       // el disco se enciende de adentro hacia afuera: 0 a 1
    float frio;         // en pausa: 1
    float cuantos;      // anuncios cayendo, de 0 a 5
    float esquina;      // radio de las esquinas, en puntos
    float finura;       // 1 = todos los pasos; menos, para equipos modestos
    vec2 medida;        // tamaño en puntos
    vec2 centro;        // dónde está el agujero, en puntos
    float escala;       // puntos por radio del agujero
    float altura;       // desde dónde se mira: ángulo sobre el disco
    float vuelta;       // y por qué lado
    float ladeo;        // inclinación de la cabeza
    // Cada anuncio: posición y opacidad; su lado ancho y cuánto se ha enrojecido; su lado alto
    // y cuál es. Los lados van divididos entre su largo al cuadrado.
    mat4 a0;
    mat4 a1;
    mat4 a2;
    mat4 a3;
    mat4 a4;
};
layout(binding = 1) uniform sampler2D cielo;
layout(binding = 2) uniform sampler2D gas;
layout(binding = 3) uniform sampler2D caidos;

const float LEJOS = 30.0;       // la distancia de quien mira
const float ORILLA = 10.5;      // hasta dónde llega el disco
const float DENTRO = 2.6;

vec4 turbulencia(float r, float ang) {
    // Lo de adentro gira más rápido que lo de afuera y el dibujo se iría enredando sin fin:
    // se dibuja dos veces, a destiempo, y cada una se desvanece antes de enredarse de más.
    float giro = 4.1 / pow(r, 1.5);
    float a = fract(tiempo / 26.0), b = fract(a + 0.5);
    float y = (r - DENTRO) / (ORILLA - DENTRO);
    vec2 pa = vec2(ang - giro * (a - 0.5) * 26.0, y), pb = vec2(ang - giro * (b - 0.5) * 26.0 + 2.4, y);
    // Los dos con la misma nitidez de derivada: sin costuras donde el ángulo da la vuelta.
    vec4 ta = textureLod(gas, vec2(fract(pa.x / 6.2831853), pa.y), 0.0);
    vec4 tb = textureLod(gas, vec2(fract(pb.x / 6.2831853), 1.0 - pb.y), 0.0);
    return mix(ta, tb, abs(2.0 * a - 1.0));
}

vec3 color_de(float t) {
    // De brasa a blanco, con los colores de Andromeda: violeta, rosa, durazno.
    vec3 c = mix(vec3(0.05, 0.010, 0.10), vec3(0.34, 0.09, 0.80), smoothstep(0.0, 0.28, t));
    c = mix(c, vec3(1.00, 0.20, 0.52), smoothstep(0.22, 0.50, t));
    c = mix(c, vec3(1.00, 0.56, 0.42), smoothstep(0.46, 0.72, t));
    c = mix(c, vec3(1.00, 0.88, 0.80), smoothstep(0.68, 0.95, t));
    return mix(c, vec3(0.86, 0.94, 1.12), smoothstep(0.95, 1.5, t));
}

// El disco donde lo cruza el rayo: luz (rgb) y qué tanto tapa (a).
vec4 disco(vec3 p, vec3 rayo) {
    float r = length(p.xz);
    float borde = mix(DENTRO, ORILLA, prende);
    if (r < DENTRO || r > borde || prende <= 0.0) {
        return vec4(0.0);
    }
    float ang = atan(p.z, p.x);
    vec4 g = turbulencia(r, ang);
    // Lo que gira hacia ti se ve más claro (Doppler) y todo se apaga cerca del borde (gravedad).
    float v = sqrt(0.5 / max(r - 1.0, 0.6));
    vec3 va = vec3(-p.z, 0.0, p.x) / r * v;
    float doppler = sqrt(1.0 - v * v) / (1.0 + dot(va, rayo));
    float corrimiento = doppler * sqrt(1.0 - 1.0 / r);
    float x = (r - DENTRO) / (ORILLA - DENTRO);
    float calor = pow(DENTRO / r, 0.85) * (0.70 + 0.62 * g.r) * corrimiento * mix(0.92, 1.46, brillo);     // con poco gas, apenas brasas
    float cuerpo = smoothstep(0.0, 0.035, x) * smoothstep(1.0, 0.42, x) * (0.30 + 1.05 * g.r * (0.45 + 0.75 * g.g));
    // Al encenderse, la orilla que avanza va al rojo blanco.
    float frente = prende < 1.0 ? exp(-(borde - r) * 3.4) * smoothstep(1.0, 0.75, prende) : 0.0;
    float luz = cuerpo * pow(corrimiento, 2.6) * (2.7 * pow(DENTRO / r, 1.55) + 0.20) * (1.0 + 1.7 * g.b * g.b) + frente * 0.6;
    vec3 c = color_de(calor + frente * 0.4) * luz * (0.16 + 2.05 * pow(brillo, 1.35));
    float gris = dot(c, vec3(0.3, 0.5, 0.2));
    c = mix(c, vec3(0.30, 0.42, 0.72) * gris * 0.62, frio);
    return vec4(c, clamp(cuerpo * 1.25, 0.0, 0.94) * (0.45 + 0.55 * min(1.0, brillo * 2.0 + 0.3)));
}

// ¿El rayo atraviesa este anuncio entre dos pasos? Solo cuenta el tramo de «desde» a «hasta»: si
// en el mismo paso también cruza el disco, primero va lo que está adelante.
void anuncio(mat4 m, vec3 antes, vec3 ahora, float desde, float hasta, inout vec3 luz, inout float pasa) {
    vec3 lugar = vec3(m[0][0], m[1][0], m[2][0]), ancho = vec3(m[0][1], m[1][1], m[2][1]), alto = vec3(m[0][2], m[1][2], m[2][2]);
    vec3 cara = cross(ancho, alto);
    float a = dot(antes - lugar, cara), b = dot(ahora - lugar, cara);
    if (a * b > 0.0) {
        return;
    }
    float t0 = a / (a - b);
    if (t0 < desde || t0 >= hasta) {
        return;
    }
    vec3 d = mix(antes, ahora, t0) - lugar;
    vec2 q = vec2(dot(d, ancho), dot(d, alto));
    if (abs(q.x) > 0.5 || abs(q.y) > 0.5) {
        return;
    }
    float cual = m[3][2], rojo = m[3][1];
    vec2 celda = vec2(mod(cual, 4.0), floor(cual / 4.0));
    vec4 t = textureLod(caidos, (celda + vec2(0.5 + q.x, 0.5 - q.y)) / vec2(4.0, 2.0), 0.0) * m[3][0];
    // Visto por detrás es el mismo papel, sin tinta.
    vec3 c = t.rgb * t.rgb * 1.05;
    // Le pega la luz del disco, y al caer pierde fuerza y se enrojece.
    c *= 0.55 + 0.9 * brillo * smoothstep(12.0, 3.0, length(lugar)) + 0.25;
    float gris = dot(c, vec3(0.35, 0.5, 0.15));
    c = mix(c, vec3(1.0, 0.10, 0.16) * gris, rojo) * (1.0 - 0.55 * rojo);
    luz += pasa * c;
    pasa *= 1.0 - t.a;
}

void anuncios(vec3 antes, vec3 ahora, float desde, float hasta, inout vec3 luz, inout float pasa) {
    anuncio(a0, antes, ahora, desde, hasta, luz, pasa);
    if (cuantos > 1.5) { anuncio(a1, antes, ahora, desde, hasta, luz, pasa); }
    if (cuantos > 2.5) { anuncio(a2, antes, ahora, desde, hasta, luz, pasa); }
    if (cuantos > 3.5) { anuncio(a3, antes, ahora, desde, hasta, luz, pasa); }
    if (cuantos > 4.5) { anuncio(a4, antes, ahora, desde, hasta, luz, pasa); }
}

vec3 firmamento(vec3 d) {
    // Hacia adelante, una foto plana; lo que se dobla hacia los lados y hacia atrás la repite en espejo.
    vec2 q = d.xy / max(d.z, 0.16) / 1.80;
    q = vec2(q.x, -q.y * 1.6) + 0.5;
    q = abs(mod(q + 1.0, 2.0) - 1.0);
    vec3 c = texture(cielo, q).rgb;
    return pow(c, vec3(1.6));
}

void main() {
    vec2 s = (qt_TexCoord0 * medida - centro) / escala;
    float cg = cos(ladeo), sg = sin(ladeo);
    s = vec2(s.x * cg - s.y * sg, s.x * sg + s.y * cg);
    s.y = -s.y;

    // Quien mira, un poco por encima del disco.
    float ca = cos(altura), sa = sin(altura), cv = cos(vuelta), sv = sin(vuelta);
    vec3 adelante = -vec3(sv * ca, sa, -cv * ca), derecha = vec3(cv, 0.0, sv), arriba = cross(adelante, derecha);
    vec3 p = -adelante * LEJOS;
    vec3 v = normalize(adelante * LEJOS + derecha * s.x + arriba * s.y);

    vec3 luz = vec3(0.0);
    float pasa = 1.0;           // cuánta luz de más atrás llega todavía
    float niebla = 0.0;
    float h2 = dot(cross(p, v), cross(p, v));
    float r = LEJOS;
    bool adentro = false;
    vec3 a = -1.5 * h2 * p / pow(r, 5.0);

    int pasos = int(mix(52.0, 110.0, finura));
    float afuera = cuantos > 0.5 ? 20.0 : 14.0;     // más allá de aquí la luz ya casi no se dobla
    float largo = mix(0.20, 0.115, finura);
    for (int i = 0; i < pasos; ++i) {
        float dl = largo * max(r - 0.72, 0.28);
        vec3 antes = p;
        v += a * dl * 0.5;
        p += v * dl;
        r = length(p);
        a = -1.5 * h2 * p / (r * r * r * r * r);
        v += a * dl * 0.5;

        bool cruza = antes.y * p.y < 0.0;
        float donde = cruza ? antes.y / (antes.y - p.y) : 1.0;
        if (cuantos > 0.5) {
            anuncios(antes, p, 0.0, cruza ? donde : 1.01, luz, pasa);
        }
        if (cruza) {
            vec4 d = disco(mix(antes, p, donde), normalize(v));
            luz += pasa * d.rgb;
            pasa *= 1.0 - d.a;
            if (cuantos > 0.5) {
                anuncios(antes, p, donde, 1.01, luz, pasa);
            }
        }
        // Un resplandor alrededor del disco: gas que no alcanza a verse.
        float plano = length(p.xz);
        niebla += pasa * dl * exp(-abs(p.y) * 2.1 - plano * 0.30) * smoothstep(1.6, 3.2, plano);
        if (r < 1.0) {
            adentro = true;
            break;
        }
        if ((r > afuera && dot(p, v) > 0.0) || pasa < 0.02) {
            break;
        }
    }
    if (!adentro && pasa > 0.02) {
        // Lo que falta de doblarse hasta el infinito.
        vec3 d = normalize(v - 1.0 * p / (r * r) * length(cross(p, v)) / r);
        vec3 fuera = vec3(dot(d, derecha), dot(d, arriba), dot(d, adelante));
        luz += pasa * firmamento(fuera) * mix(1.0, 0.82, brillo);
    }
    vec3 bruma = mix(vec3(0.62, 0.20, 0.72), vec3(0.20, 0.30, 0.60), frio);
    luz += bruma * niebla * (0.04 + 0.42 * brillo) * prende * mix(1.0, 0.45, frio) * (adentro ? 0.30 : 1.0);

    // Revelado: los brillos se comprimen en vez de quemarse y conservan su color, y un grano
    // fino quita las franjas.
    float mas = max(max(luz.r, luz.g), max(luz.b, 1e-5));
    luz = mix(1.0 - exp(-luz * 1.25), luz / mas * (1.0 - exp(-mas * 1.25)), 0.62);
    luz = pow(luz, vec3(1.0 / 1.9));
    luz += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 160.0;

    float tapa = 1.0;
    if (esquina > 0.0) {
        vec2 q = abs(qt_TexCoord0 * medida - medida * 0.5) - medida * 0.5 + esquina;
        tapa = clamp(0.5 - (length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - esquina), 0.0, 1.0);
    }
    fragColor = vec4(luz, 1.0) * tapa * qt_Opacity;
}
