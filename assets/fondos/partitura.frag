#version 440
#extension GL_GOOGLE_include_directive : enable
/*
    La partitura: el escritorio es una foto (modelos/escritorio.py) con dos luces, la de la ventana y la de la
    vela, que se mezclan según la hora. Aquí se escribe la tinta, que primero brilla y luego se seca; anda la
    pluma, con su sombra, y arde la flama.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "comun.glsl"
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float reloj;
    float titila;            // cuánto alumbra la vela en este instante, alrededor de 1
    float mece;              // hacia dónde se dobla la flama
    vec2 lienzo;
    vec4 dia;                // de qué color llega la luz de la ventana
    vec4 vela;               // y la de la vela
    vec4 avanza;             // qué renglón va, cuánto lleva escrito, cuántos segundos dura y cuánto se ha desvanecido
    vec4 pluma;              // la punta en la foto, su tamaño y desde dónde se deja de ver (al mojarla)
    vec4 pisos;              // dónde nace su sombra con cada luz
    float ladea;
    float ondea;
};
layout(binding = 1) uniform sampler2D mesaDia;
layout(binding = 2) uniform sampler2D mesaVela;
layout(binding = 3) uniform sampler2D tinta;
layout(binding = 4) uniform sampler2D plumaDia;
layout(binding = 5) uniform sampler2D plumaVela;
layout(binding = 6) uniform sampler2D sombra;

// La misma cámara de modelos/escritorio.py
const vec3 OJO = vec3(0.026, -0.480, 0.590), MIRA = vec3(0.026, 0.026, 0.0);
const float ABRE = 0.44522869;                                                      // la tangente de medio ángulo: 48°
const vec2 HOJA = vec2(-0.040, -0.006), LADO = vec2(0.350, 0.24746094);
const float GIRO = 0.07853982;
const vec3 PABILO = vec3(0.2930, 0.1478, 0.0945);

vec3 frente() { return normalize(MIRA - OJO); }
vec3 lado() { return normalize(cross(frente(), vec3(0.0, 0.0, 1.0))); }
vec3 enFoto(vec3 p) {
    vec3 d = p - OJO, a = frente(), u = lado(), v = cross(u, a);
    float z = dot(d, a);
    return vec3(0.5 + 0.5 * dot(d, u) / (z * ABRE), 0.5 - 0.5 * dot(d, v) / (z * ABRE) * 16.0 / 9.0, z);
}
vec2 gira(vec2 p, float a) { float c = cos(a), s = sin(a); return vec2(c * p.x - s * p.y, s * p.x + c * p.y); }

void main() {
    vec2 f = cubre(qt_TexCoord0, lienzo);
    vec3 kd = dia.rgb, kv = vela.rgb * titila;
    vec3 c = estirada(texture(mesaDia, f).rgb) * kd + estirada(texture(mesaVela, f).rgb) * kv;

    // ── La tinta ── ¿Qué punto de la hoja se ve aquí?
    vec3 a = frente(), u = lado(), v = cross(u, a);
    vec3 r = a + ABRE * ((2.0 * f.x - 1.0) * u + (1.0 - 2.0 * f.y) * 9.0 / 16.0 * v);
    vec2 p = gira((OJO + r * (-OJO.z / r.z)).xy - HOJA, -GIRO) / LADO;
    vec2 q = vec2(0.5 + p.x, 0.5 - p.y);
    if (q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0) {
        vec3 t = texture(tinta, q).rgb;
        float cual = floor(t.b * 255.0 / 60.0 + 0.5);
        float hace = cual < avanza.x - 0.5 ? 30.0 : (cual > avanza.x + 0.5 ? -1.0 : (avanza.y - t.g) * avanza.z);
        float hay = t.r * smoothstep(-0.02, 0.06, hace);
        // Al final el papel se la bebe, por manchas
        float n = nube(q * vec2(9.0, 6.5) + 4.0) * 0.8 + 0.25 * ruido(q * 90.0);
        hay *= smoothstep(avanza.w * 1.3 - 0.22, avanza.w * 1.3, n);
        float fresca = exp(-max(0.0, hace) / 3.2) * hay;
        vec3 pinta = mix(vec3(0.070, 0.044, 0.040), vec3(0.010, 0.012, 0.030), fresca);
        c *= mix(vec3(1.0), pinta, min(1.0, hay * 1.04));
        c += fresca * (kd * 0.060 + kv * 0.022) * smoothstep(0.45, 0.95, t.r);        // mojada, refleja
    }

    // ── La sombra de la pluma ── Con cada luz cae para otro lado.
    vec2 k = vec2(1.0, 9.0 / 16.0);
    vec2 s1 = (f - pisos.xy) * k / pluma.z, s2 = (f - pisos.zw) * k / pluma.z;
    s1 = gira(s1, -ladea * 0.6); s2 = gira(s2, ladea * 0.4);
    vec2 m1 = (s1 + vec2(0.36, 0.06)) / vec2(0.70, 0.32), m2 = (s2 + vec2(0.36, 0.06)) / vec2(0.70, 0.32);
    float o1 = m1.x > 0.0 && m1.x < 1.0 && m1.y > 0.0 && m1.y < 1.0 ? texture(sombra, m1).r : 0.0;
    float o2 = m2.x > 0.0 && m2.x < 1.0 && m2.y > 0.0 && m2.y < 1.0 ? texture(sombra, m2).g : 0.0;
    vec2 e1 = min(m1, 1.0 - m1), e2 = min(m2, 1.0 - m2);
    o1 *= smoothstep(0.0, 0.14, min(e1.x, e1.y)); o2 *= smoothstep(0.0, 0.14, min(e2.x, e2.y));
    float pd = dot(kd, vec3(0.33)), pv = dot(vela.rgb, vec3(0.33)) * 0.13;             // cuánto pone cada luz sobre la hoja
    float parte = pd / max(1e-4, pd + pv);
    c *= 1.0 - (o1 * parte + o2 * (1.0 - parte)) * 0.92;

    // ── La pluma ──
    vec2 s = (f - pluma.xy) * k / pluma.z;
    s = gira(s, -ladea);
    float lejos = clamp(length(s) / 0.40, 0.0, 1.0);
    s.x += ondea * 0.012 * lejos * lejos + 0.0020 * lejos * sin(s.y * 34.0 + reloj * 5.0) * abs(ondea);
    vec2 m = (s + vec2(0.05, 0.38)) / vec2(0.40, 0.40);
    if (m.x > 0.0 && m.x < 1.0 && m.y > 0.0 && m.y < 1.0) {
        vec4 x = texture(plumaDia, m), y = texture(plumaVela, m);
        float tapa = x.a * smoothstep(pluma.w + 0.002, pluma.w - 0.002, f.y);
        vec3 l = vec3(0.0);
        // Donde casi no hay pluma, dividir entre su alfa da chispas: por eso el tope.
        if (x.a > 0.003) l = estirada(min(x.rgb / x.a, vec3(0.82))) * kd + estirada(min(y.rgb / max(y.a, 0.003), vec3(0.82))) * kv;
        c = mix(c, l, tapa);
    }

    // ── La flama ──
    if (vela.a > 0.0) {
        vec3 b = enFoto(PABILO);
        float alto = 0.0215 / b.z * (0.97 + 0.06 * titila);                         // en anchos de la foto
        vec2 w = vec2(f.x - b.x, (b.y - f.y) * 9.0 / 16.0) / alto;
        float y = w.y / 1.62;
        w.x -= (mece * 0.26 + 0.035 * sin(reloj * 9.0 + y * 5.0)) * y * y * 1.4;
        if (y > -0.12 && y < 1.1) {
            // Gota: panzona abajo y con punta arriba
            float g = 0.33 * pow(clamp((y + 0.09) / 0.36, 0.0, 1.0), 0.55) * pow(clamp((1.0 - y) / 0.80, 0.0, 1.0), 0.95);
            float d = abs(w.x) / max(g, 1e-3);
            float dentro = smoothstep(1.06, 0.52, d) * smoothstep(-0.09, -0.02, y);
            vec3 col = mix(vec3(4.2, 1.10, 0.14), vec3(10.0, 6.0, 2.1), smoothstep(0.95, 0.20, d) * smoothstep(-0.02, 0.40, y));
            col = mix(vec3(0.08, 0.20, 0.95), col, smoothstep(-0.05, 0.20, y + 0.12 * (1.0 - d)));
            col *= 1.0 - 0.72 * smoothstep(0.62, 0.0, d) * smoothstep(0.34, 0.04, y);  // lo oscuro alrededor del pabilo
            c = mix(c, col * titila, dentro * vela.a * (0.80 + 0.20 * smoothstep(0.0, 0.3, y)));
        }
        float l = length((f - vec2(b.x, b.y - 0.030)) * k);
        c += vec3(1.0, 0.46, 0.14) * vela.a * titila * (0.60 * exp(-l * 38.0) + 0.050 * exp(-l * 8.0));
    }
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
