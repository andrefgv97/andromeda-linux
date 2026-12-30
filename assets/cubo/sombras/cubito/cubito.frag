#version 440
// El Cubo en chiquito, para la barra y para el escritorio: el mismo, con su marco, sus aristas de luz y sus
// esferas, y en cada cara un dibujo que se entiende a veinte pixeles.
//
// SPDX-FileCopyrightText: 2026 Andromeda Linux
// SPDX-License-Identifier: GPL-2.0-or-later

layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float giro;
    float alza;
    float prendido;      // tiene el ratón encima
    vec2 medida;         // en pixeles de verdad
    vec4 c0;             // la luz de cada cara y qué cara es
    vec4 c1;
    vec4 c2;
    vec4 c3;
    vec4 c4;
    vec4 c5;
};

const float LEJOS = 7.18, CABE = 1.52, ESFERA = 0.115;

vec3 dibujo(int cual, vec2 p, vec3 luz)
{
    vec3 noche = mix(vec3(0.030, 0.018, 0.075), luz * 0.42, 0.25 + 0.30 * (p.y * 0.5 + 0.5));
    if (cual == 0) {                                            // el escritorio: su galaxia
        vec2 q = mat2(0.94, -0.34, 0.34, 0.94) * p;
        q.y *= 1.7;
        float r = length(q), a = atan(q.y, q.x) - 2.3 * log(r + 0.03);
        return noche + vec3(0.78, 0.52, 1.0) * pow(0.5 + 0.5 * cos(2.0 * a), 2.5) * exp(-r * 1.5) * 1.3 + vec3(1.0, 0.94, 1.0) * exp(-r * r * 22.0);
    }
    if (cual == 1) {                                            // el Estudio: sus teclas
        vec2 g = (p * 0.5 + 0.5) * 4.0, f = abs(fract(g) - 0.5);
        int fila = int(g.y), puestas = 0x9 << 12 | 0xD << 8 | 0x2 << 4 | 0xA;
        vec3 c = fila == 3 ? vec3(0.37, 0.95, 0.60) : fila == 2 ? vec3(0.21, 0.83, 0.96) : fila == 1 ? vec3(1.0, 0.76, 0.24) : vec3(0.66, 0.48, 1.0);
        return mix(vec3(0.055, 0.050, 0.065), (puestas >> (fila * 4 + int(g.x)) & 1) == 1 ? c : vec3(0.17, 0.16, 0.20), smoothstep(0.47, 0.38, max(f.x, f.y)));
    }
    if (cual == 2) {                                            // Cabinas: el planeta por la ventana y la rueda de la estación
        float r = length(p - vec2(-0.20, -2.15)) - 1.86;
        vec2 q = (p - vec2(0.22, 0.34)) * mat2(0.94, -0.34, 0.34, 0.94);
        q.y *= 1.12;
        float aro = length(q), g = abs(fract(atan(q.y, q.x) / 1.0472 + 0.5) - 0.5) * 1.0472 * aro;
        vec3 c = r < 0.0 ? mix(vec3(0.05, 0.20, 0.44), vec3(0.62, 0.88, 1.0), exp(r * 6.0)) : vec3(0.030, 0.028, 0.095) + vec3(0.30, 0.62, 1.0) * exp(-r * 7.0) * 0.85;
        return mix(c, mix(vec3(0.72, 0.93, 0.84), vec3(1.0, 0.83, 0.50), step(abs(aro - 0.48), 0.045)), max(smoothstep(0.14, 0.10, abs(aro - 0.48)), step(aro, 0.48) * smoothstep(0.065, 0.040, min(g, aro - 0.10))));
    }
    if (cual == 3) {                                            // Phantom: dos ojos en lo oscuro
        float d = min(length((p - vec2(-0.30, 0.02)) * vec2(1.25, 0.85)), length((p - vec2(0.30, 0.02)) * vec2(1.25, 0.85)));
        return vec3(0.030, 0.022, 0.060) + vec3(0.10, 0.75, 0.88) * exp(-d * 4.2) * 0.9 + vec3(0.86, 1.0, 1.0) * smoothstep(0.20, 0.13, d);
    }
    if (cual == 4) {                                            // Papel: una hoja en la mesa
        vec2 h = abs(p - vec2(0.0, -0.12));
        float hoja = step(h.x, 0.56) * step(h.y, 0.88), f = fract(p.y * 2.6 + 0.3);
        vec3 c = mix(vec3(0.95, 0.92, 0.85), vec3(0.35, 0.32, 0.34), step(f, 0.26) * step(h.x, 0.40) * step(-0.75, p.y) * step(p.y, 0.62));
        return mix(vec3(0.42, 0.22, 0.10) * (0.85 + 0.25 * step(0.5, fract(p.y * 1.7))), c, hoja);
    }
    if (cual == 5) {                                            // Juegos: las barras de color
        int b = int((p.x * 0.5 + 0.5) * 6.0);
        vec3 c = vec3(b < 2 || b == 5 ? 0.95 : 0.12, b < 4 && b != 0 ? 0.85 : 0.16, b > 2 ? 0.92 : 0.14);
        return mix(c, vec3(0.05, 0.05, 0.10), step(p.y, -0.45)) * (1.0 - 0.45 * pow(dot(p, p) * 0.5, 2.0));
    }
    if (cual == 6) {                                            // un escritorio propio: dos ventanas en su color
        vec2 a = abs(p - vec2(-0.22, 0.16)) - vec2(0.46, 0.40), b = abs(p - vec2(0.26, -0.20)) - vec2(0.48, 0.42);
        vec3 c = mix(luz * 0.30, luz * 0.62, p.y * 0.5 + 0.5);
        if (max(a.x, a.y) < 0.0) c = p.y > 0.42 ? mix(luz, vec3(1.0), 0.35) : vec3(0.10, 0.08, 0.17);
        if (max(b.x, b.y) < 0.0) c = p.y > 0.08 ? mix(luz, vec3(1.0), 0.60) : vec3(0.93, 0.92, 0.97);
        return c;
    }
    if (cual == 7) {                                            // sin estrenar: tela cruda y un más
        vec2 a = abs(p);
        float mas = step(max(min(a.x, a.y) * 6.0, max(a.x, a.y)), 0.52);
        return mix(vec3(0.50, 0.45, 0.38) * (0.90 + 0.14 * step(0.5, fract((p.x + p.y) * 4.0))), vec3(0.13, 0.12, 0.13), mas);
    }
    return noche;
}

vec3 material(int cual)
{
    return cual == 0 ? vec3(0.34, 0.28, 0.92) : cual == 1 ? vec3(0.46, 0.24, 0.12) : cual == 2 ? vec3(0.13, 0.56, 0.41)
         : cual == 3 ? vec3(0.15, 0.13, 0.24) : cual == 4 ? vec3(0.44, 0.16, 0.13) : cual == 5 ? vec3(0.72, 0.50, 0.17) : vec3(0.30, 0.28, 0.40);
}

// Lo que se ve por un punto. Con su alfa ya multiplicado.
vec4 mira(vec2 p, mat3 R)
{
    vec3 o = vec3(0.0, 0.0, LEJOS), d = normalize(vec3(p * CABE, 0.0) - o);
    o = o * R;
    d = d * R;
    vec4 c = vec4(0.0);
    float cerca = 1e6;
    vec3 paso = 1.0 / d, a = (-0.97 - o) * paso, b = (0.97 - o) * paso, ta = min(a, b), tb = max(a, b);
    float entra = max(ta.x, max(ta.y, ta.z)), sale = min(tb.x, min(tb.y, tb.z));
    if (entra < sale) {
        cerca = entra;
        vec3 h = (o + d * entra) / 0.97;
        bvec3 eje = greaterThanEqual(ta, vec3(entra - 1e-4));
        vec4 cara = eje.x ? (h.x > 0.0 ? c1 : c4) : eje.y ? (h.y > 0.0 ? c2 : c3) : (h.z > 0.0 ? c0 : c5);
        vec2 q = eje.x ? vec2(-h.z * sign(h.x), h.y) : eje.y ? vec2(h.x, -h.z * sign(h.y)) : vec2(h.x * sign(h.z), h.y);
        float m = max(abs(q.x), abs(q.y));
        int cual = int(cara.w + 0.5);
        vec3 n = eje.x ? vec3(sign(h.x), 0.0, 0.0) : eje.y ? vec3(0.0, sign(h.y), 0.0) : vec3(0.0, 0.0, sign(h.z));
        float luz = 0.72 + 0.34 * max(dot(R * n, normalize(vec3(-0.45, 0.75, 0.62))), 0.0);
        if (m > 0.90) {
            c.rgb = mix(cara.rgb, vec3(1.0), 0.34 + 0.22 * prendido);
        } else if (m > 0.70) {
            // El marco: el listón de arriba y el de la izquierda agarran más luz.
            float lado = abs(q.x) > abs(q.y) ? -sign(q.x) * 0.10 : sign(q.y) * 0.20;
            c.rgb = material(cual) * luz * (1.0 + lado + 0.55 * exp(-pow((m - 0.80) / 0.035, 2.0)));
        } else {
            c.rgb = dibujo(cual, q / 0.70, cara.rgb) * (0.80 + 0.28 * luz) + vec3(0.10) * smoothstep(0.5, 1.2, q.x * -0.6 + q.y);
        }
        c.a = 1.0;
    }
    for (int i = 0; i < 8; ++i) {
        vec3 e = vec3((i & 1) == 0 ? 1.0 : -1.0, (i & 2) == 0 ? 1.0 : -1.0, (i & 4) == 0 ? 1.0 : -1.0) * 0.96 - o;
        float t = dot(e, d), r2 = dot(e, e) - t * t;
        if (r2 < ESFERA * ESFERA && t - ESFERA < cerca) {
            cerca = t;
            vec3 n = R * normalize(d * (t - sqrt(ESFERA * ESFERA - r2)) - e);
            c = vec4(mix(vec3(0.20, 0.16, 0.42), vec3(0.86, 0.85, 1.0), smoothstep(-0.5, 0.8, n.y)) + vec3(0.9) * smoothstep(0.80, 0.94, dot(n, normalize(vec3(-0.35, 0.60, 0.72)))), 1.0);
        }
    }
    return c;
}

void main()
{
    float sg = sin(giro), cg = cos(giro), sa = sin(alza), ca = cos(alza);
    mat3 R = mat3(1.0, 0.0, 0.0, 0.0, ca, sa, 0.0, -sa, ca) * mat3(cg, 0.0, -sg, 0.0, 1.0, 0.0, sg, 0.0, cg);
    vec2 p = (qt_TexCoord0 * 2.0 - 1.0) * vec2(1.0, -1.0), paso = 2.0 / medida;
    int n = medida.x < 90.0 ? 4 : 2;
    vec4 suma = vec4(0.0);
    for (int j = 0; j < n; ++j) {
        for (int i = 0; i < n; ++i) {
            suma += mira(p + (vec2(float(i), float(j)) + 0.5 - float(n) * 0.5) / float(n) * paso, R);
        }
    }
    suma = min(suma / float(n * n), vec4(1.0));
    float halo = prendido * 0.42 * exp(-dot(p, p) * 2.2) * smoothstep(1.0, 0.75, length(p));
    suma += vec4(c0.rgb, 1.0) * halo * (1.0 - suma.a);
    fragColor = suma * qt_Opacity;
}
