#version 440
/*
    Azogue: siete gotas de mercurio (o de oro) que ruedan por la mesa del alquimista, se juntan en el
    centro y se vuelven a separar.

    Cada gota es un círculo que se estira; juntas, una sola orilla lisa (así les sale el cuello cuando se
    tocan). Son espejos de verdad: arriba se ve el laboratorio con su ventana redonda (modelos/laboratorio.py)
    y, en el canto, la mesa. Sale luz de verdad, sin tope; después la revela revelado.frag.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float proporcion;
    float dia;
    float reloj;
    vec2 puntero;
    vec4 sol;        // de día, la mancha de sol que entra por la ventana: lugar, radio y qué tanto da
    vec4 onda;       // de dónde sale la onda (xy), cuánto lleva andando y qué tan alta va
    vec4 prende;     // los signos que se encienden: cuál y cuánto, dos a la vez
    mat4 unas;       // las gotas, una por columna: lugar (xy), radio y hacia dónde se estira (en vueltas)
    mat4 otras;
    mat4 chicas;
    mat4 estira;     // cuánto se estira cada una de las primeras ocho (dos por renglón de vec2: x, y)
};
layout(binding = 1) uniform sampler2D mesa;
layout(binding = 2) uniform sampler2D cuarto;

const float PI = 3.14159265, TAU = 6.2831853;
const float K = 0.0105;                          // qué tan pronto se jalan dos gotas
const float ANCHA = 1.7777778;                   // la foto de la mesa es de 16:9

vec3 luz(vec3 c) { return c * c * (c * 0.305306 + 0.682171) + c * 0.012523; }
vec3 estirada(vec3 c) { vec3 x = pow(c, vec3(2.2)); return x / max(vec3(1.0) - x, 0.012); }

vec4 gota(int i) { return i < 4 ? unas[i] : i < 8 ? otras[i - 4] : chicas[i - 8]; }
vec2 tira(int i) { vec4 e = estira[i / 2]; return i >= 8 ? vec2(0.0) : (i & 1) == 0 ? e.xy : e.zw; }

// La orilla de todas: x, la distancia (negativa adentro); yz, hacia dónde queda afuera; w, el radio de ahí.
vec4 orilla(vec2 q) {
    float s = 1e-30, r = 0.0;
    vec2 g = vec2(0.0);
    for (int i = 0; i < 12; i++) {
        vec4 c = gota(i);
        if (c.z <= 0.0004) continue;
        vec2 v = q - c.xy, e = tira(i);
        float l = length(v) + 1e-6;
        vec2 u = v / l;
        float c2 = u.x * u.x - u.y * u.y, s2 = 2.0 * u.x * u.y;
        float borde = c.z * (1.0 + e.x * c2 + e.y * s2);
        float cambia = c.z * 2.0 * (e.y * c2 - e.x * s2);
        float w = exp(clamp(-(l - borde) / K, -80.0, 60.0));
        s += w;
        r += w * c.z;
        g += w * (u - vec2(-u.y, u.x) * cambia / l);
    }
    return vec4(-K * log(s), g / s, r / s);
}

// Solo la distancia, para las sombras.
float cerca(vec2 q) {
    float s = 1e-30;
    for (int i = 0; i < 12; i++) {
        vec4 c = gota(i);
        if (c.z <= 0.0004) continue;
        vec2 v = q - c.xy, e = tira(i);
        float l2 = dot(v, v) + 1e-9;
        s += exp(clamp(-(sqrt(l2) - c.z * (1.0 + (e.x * (v.x * v.x - v.y * v.y) + e.y * 2.0 * v.x * v.y) / l2)) / K, -80.0, 60.0));
    }
    return -K * log(s);
}

// Cuántos puntos del cuarto caben en uno de la pantalla: así no tiemblan los reflejos chicos.
float grano(float curva, float px) { return log2(max(240.0 * px * curva, 1.0)); }

// El laboratorio, visto desde la mesa. y crece hacia abajo, como en la pantalla.
vec3 refleja(vec3 r, float nivel) {
    float f = acos(clamp(r.z, -1.0, 1.0)) / PI;               // 0 arriba, 0.5 en el horizonte
    vec2 p = 0.5 + min(f, 0.494) * r.xy / max(length(r.xy), 1e-5);
    return estirada(textureLod(cuarto, p, nivel).rgb);
}

vec2 enLaFoto(vec2 q) { return vec2(q.x / ANCHA + 0.5, q.y + 0.47); }

// La mesa en un punto, ya con su luz: laca con oro incrustado, o pergamino con tinta.
vec3 laMesa(vec2 q, vec3 mira, bool sola, float nivel) {
    vec3 c = luz(textureLod(mesa, enLaFoto(q), nivel).rgb);
    float brillo = max(c.r, max(c.g, c.b));
    // De dónde viene la luz: la ventana de arriba a la izquierda y las velas de la derecha.
    vec2 a = q - vec2(-0.62, -0.42), b = q - vec2(0.60, 0.16);
    vec3 fria = mix(vec3(0.66, 0.77, 1.00) * 1.7, vec3(1.06, 1.02, 0.94) * 1.02, dia) * mix(exp(-dot(a, a) * 0.95), 0.55 + 0.45 * exp(-dot(a, a) * 0.5), dia);
    vec3 calida = mix(vec3(1.00, 0.80, 0.56) * 1.0, vec3(1.0, 0.90, 0.72) * 0.18, dia) * exp(-dot(b, b) * 1.5);
    // De día, por la ventana redonda entra una mancha de sol, con la sombra de su aro.
    vec2 m = (q - sol.xy) * mat2(0.94, 0.34, -0.34, 0.94) * vec2(1.0, 1.28);
    float lm = length(m) - sol.z;
    float da = dia * sol.w * smoothstep(0.016, -0.016, lm) * (1.0 - 0.55 * smoothstep(0.011, 0.003, abs(lm + 0.055)));
    fria *= mix(1.0, 0.70, dia);
    vec3 sola_luz = vec3(1.0, 0.93, 0.80) * 0.95 * da;
    float s1 = 1.0, s2 = 1.0, s3 = 1.0, junto = 1.0;
    vec3 rebote = vec3(0.0);
    if (sola) {
        vec4 o = orilla(q);
        float d = o.x;
        // La sombra de cada luz cae del otro lado; mientras más lejos de la gota, más difusa.
        float k = clamp(o.w / 0.054, 0.10, 1.25);
        float e1 = cerca(q + vec2(-0.0135, -0.0115) * k), e2 = cerca(q + vec2(-0.030, -0.026) * k), e3 = cerca(q + vec2(0.024, 0.006) * k);
        s1 = mix(0.16, 1.0, smoothstep(-0.006, 0.010, e1)) * mix(0.55, 1.0, smoothstep(-0.012, 0.030, e2));
        s2 = mix(0.42, 1.0, smoothstep(-0.010, 0.022, e3));
        s3 = smoothstep(-0.003, 0.004, cerca(q + vec2(-0.028, -0.024) * k));
        junto = (1.0 - 0.55 * exp(-max(d, 0.0) / 0.0045)) * (1.0 - 0.42 * exp(-max(d, 0.0) / (0.020 * k)));
        // El costado de la gota es un espejo: le echa luz a la mesa del lado de donde viene.
        float cae = exp(-max(d, 0.0) / (0.018 * k)) * smoothstep(0.0, 0.004, d);
        vec2 n = normalize(o.yz + 1e-5);
        vec3 tinte = mix(vec3(1.0), vec3(1.0, 0.66, 0.20), dia);
        rebote = ((fria + sola_luz * 1.8) * pow(max(dot(n, normalize(vec2(-0.72, -0.69))), 0.0), 3.0) * mix(0.9, 0.75, dia) + calida * pow(max(dot(n, vec2(0.97, 0.25)), 0.0), 3.0) * 0.9) * cae * tinte * (0.6 + 0.8 * exp(-pow((d - 0.012) / 0.006, 2.0)));
    }
    // La sombra no es negra: algo le llega del cuarto.
    vec3 llega = mix(vec3(0.26, 0.24, 0.25), vec3(0.50, 0.46, 0.40), dia) + fria * s1 + calida * s2 + sola_luz * s3;
    vec3 sale = c * (llega * junto + rebote * mix(4.0, 1.15, dia));
    if (dia < 0.5) {
        // El oro incrustado es metal: brilla con lo que refleja. Los signos se encienden cuando llega su gota.
        float oro = smoothstep(0.050, 0.20, brillo);
        vec3 r = reflect(mira, vec3(0.0, 0.0, 1.0));
        vec3 ve = refleja(normalize(r + vec3(0.02 * sin(q.y * 900.0), 0.02 * sin(q.x * 900.0), 0.0)), 4.2);
        sale = mix(sale, sale * 0.75 + vec3(1.0, 0.76, 0.40) * ve * 1.1, oro);
        float l = length(q), g = 0.0;
        for (int i = 0; i < 2; i++) {
            float an = TAU * prende[i * 2] / 7.0;
            vec2 v = q - vec2(sin(an), -cos(an)) * 0.397;
            g += exp(-dot(v, v) / 0.0011) * prende[i * 2 + 1];
        }
        sale += vec3(1.0, 0.66, 0.26) * (oro * 2.6 + 0.045) * g;
        // Y encima, la laca pulida refleja el cuarto, apenas.
        float f = 0.035 + 0.965 * pow(1.0 - max(r.z, 0.0), 5.0);
        sale += refleja(r, 0.8) * f * mix(1.0, 0.25, 1.0 - s1);
    }
    return sale;
}

void main() {
    // La foto de la mesa cubre la pantalla entera, tenga la forma que tenga.
    float cabe = max(1.0, proporcion / ANCHA);
    vec2 q = (qt_TexCoord0 - 0.5) * vec2(proporcion, 1.0) / cabe + vec2(0.0, 0.03);
    vec3 ojo = vec3(puntero * vec2(0.42, 0.26) + vec2(0.0, 0.10), 2.3);
    vec3 mira = normalize(vec3(q, 0.0) - ojo);
    vec4 o = orilla(q);
    float px = max(fwidth(o.x), 1e-5);
    float dentro = clamp(0.5 - o.x / px, 0.0, 1.0);
    float nivel = log2(max(1440.0 * length(dFdy(q)), 1.0));
    vec3 c = dentro < 1.0 ? laMesa(q, mira, true, nivel) : vec3(0.0);
    if (dentro > 0.0) {
        float D = max(-o.x, 0.0), r = max(o.w, 0.002);
        // El perfil: una gota chica es media bola; una grande se aplana arriba por su peso.
        float cae = clamp(1.0 - D / r, 0.0, 1.0) * exp(-D / 0.085);
        vec2 n = o.yz * min(cae * 1.02, 1.0);
        // La onda de cuando se juntan, que se aleja y se apaga.
        vec2 v = q - onda.xy;
        float l = length(v) + 1e-5;
        n += v / l * sin((l - onda.z * 0.13) * 170.0) * onda.w * exp(-l * 8.0) * smoothstep(0.0, 0.02, D) * (1.0 - smoothstep(0.0, 0.03, l - onda.z * 0.17));
        n += 0.004 * vec2(sin(q.x * 61.0 + reloj * 0.9 + q.y * 23.0), sin(q.y * 57.0 - reloj * 1.1 + q.x * 31.0));
        float m = dot(n, n);
        if (m > 0.998) n *= sqrt(0.998 / m);
        vec3 N = vec3(n, sqrt(max(1.0 - dot(n, n), 0.002)));
        vec3 R = reflect(mira, N);
        float alto = min(r, 0.040) * (0.35 + 0.75 * N.z);
        float fino = grano((1.0 / r + 5.0) / max(N.z, 0.25), length(dFdy(q)));
        vec3 arriba = refleja(vec3(R.xy, max(R.z, 0.0)), fino);
        vec3 espejo = arriba;
        if (R.z < 0.12) {
            vec2 donde = q + R.xy * alto / max(-R.z, 0.06);
            vec3 abajo = laMesa(donde, normalize(vec3(R.xy, min(R.z, -0.05))), true, nivel + 1.6);
            espejo = mix(abajo, arriba, smoothstep(-0.06, 0.12, R.z));
        }
        float f = pow(1.0 - clamp(dot(-mira, N), 0.0, 1.0), 5.0);
        vec3 metal = mix(mix(vec3(0.80, 0.82, 0.85), vec3(1.00, 0.70, 0.26), dia), vec3(1.0), f);
        // El azogue lo vuelve todo plata; el oro, en su canto, se refleja en sí mismo y se pone más hondo.
        espejo = mix(mix(vec3(dot(espejo, vec3(0.30, 0.59, 0.11))) * vec3(0.95, 0.99, 1.06), espejo, 0.50), espejo, dia);
        vec3 g = espejo * metal * mix(vec3(1.0), mix(vec3(0.86, 0.62, 0.36), vec3(1.0), N.z), dia);
        // Entre la gota y la mesa queda una rendija oscura.
        g *= mix(0.30, 1.0, smoothstep(0.0, 0.0045, D));
        c = mix(c, g, dentro);
    }
    // Las orillas de la mesa se pierden en la penumbra.
    vec2 z = (qt_TexCoord0 - 0.5) * vec2(1.0, 0.9);
    c *= 1.0 - mix(0.62, 0.30, dia) * smoothstep(0.30, 0.78, length(z));
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
