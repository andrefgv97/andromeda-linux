#version 440
#extension GL_GOOGLE_include_directive : enable
// Surcos: un vinilo que se graba en vivo. Cada instante de la canción queda como un surco
// nuevo junto a la etiqueta y se va hacia la orilla: el lado izquierdo del disco es el canal
// izquierdo y el derecho, el derecho. Lo que acaba de sonar va al rojo vivo y se enfría.
#include "comun.glsl"

// Un renglón por surco: R = lado izquierdo, G = derecho (0.5 es quieto), B = con cuánta fuerza sonó.
layout(binding = 1) uniform sampler2D historia;

const float FILAS = 48.0;
const float NACE = 0.150;
const float ENTRE = 0.0115;

vec3 surco(float m, float ang, float ahora) {
    // Contesta: el radio del surco m en ese ángulo, su edad y su fuerza.
    float u = abs(ang) / 3.14159;                        // 0 abajo… 1 arriba, por cada lado
    float fila = (mod(m, FILAS) + 0.5) / FILAS;
    vec4 t = texture(historia, vec2(0.02 + 0.96 * u, fila));
    float onda = (ang < 0.0 ? t.r : t.g) - 0.5;
    float orilla = sin(3.14159 * u);                     // en la costura de los dos lados no hay salto
    float edad = ahora - m;
    float mueve = onda * orilla * (0.055 + 0.050 * t.b) * smoothstep(0.0, 1.5, edad) * (1.0 + 0.012 * edad);
    return vec3(NACE + ENTRE * edad + mueve, edad, t.b);
}

void main() {
    vec2 p = (qt_TexCoord0 - 0.5) * vec2(proporcion, 1.0) / (1.0 + 0.018 * golpe);
    float r = length(p);
    float ang = atan(p.x, p.y);                          // 0 abajo, ±π arriba; negativo a la izquierda
    float ahora = ondas.x;                               // aquí, cuántos surcos van (con decimales)

    // El plástico: surcos finísimos y los dos abanicos de luz que hace cualquier disco.
    float fino = 0.5 + 0.5 * sin(r * 1500.0 + 3.0 * ruido(vec2(r * 60.0, 1.0)));
    float fresa = 0.6 + 0.4 * ruido(vec2(r * 420.0, 3.0));
    float vaiven = 0.10 * sin(tiempo * 0.7) + 0.05 * sin(giro * 6.2832);
    float abanico = pow(abs(cos(ang * 1.0 - 0.75 + vaiven)), 22.0) + 0.55 * pow(abs(cos(ang - 2.05 - vaiven * 0.6)), 40.0);
    vec3 c = vec3(0.020, 0.017, 0.034) * (0.75 + 0.5 * fino * fresa);
    c += (mix(VIOLETA, CIAN, 0.5 + 0.5 * sin(ang * 2.0 + r * 5.0)) * 0.55 + 0.45) * abanico * (0.085 + 0.14 * volumen) * (0.55 + 0.9 * fino * fresa) * smoothstep(1.15, 0.2, r);

    // Los surcos de la canción. Cerca de cada punto solo pueden pasar unos cuantos.
    float edad = (r - NACE) / ENTRE;
    float base = floor(ahora - edad);
    int cerca = detalle > 0.5 ? 5 : 3;
    vec3 luz = vec3(0.0);
    for (int k = -cerca; k <= cerca; ++k) {
        float m = base + float(k);
        if (m < 0.0 || m > floor(ahora) || ahora - m > FILAS - 2.0) {
            continue;
        }
        vec3 s = surco(m, ang, ahora);
        float vieja = clamp(s.y / (FILAS - 2.0), 0.0, 1.0);
        float d = abs(r - s.x);
        float grueso = 0.0011 + 0.0010 * s.z;
        float linea = smoothstep(grueso + 1.6 / 1080.0, grueso * 0.35, d);
        float halo = 0.0000065 / (d * d + 0.000030);
        vec3 tinta = mix(CREMA * 1.25, ROSA * 1.15, smoothstep(0.0, 0.14, vieja));
        tinta = mix(tinta, VIOLETA * 1.15, smoothstep(0.12, 0.42, vieja));
        tinta = mix(tinta, mix(CIAN, vec3(0.20, 0.30, 0.85), 0.55), smoothstep(0.40, 0.95, vieja));
        tinta = mix(tinta, tinte.rgb, tinte.a * 0.45);
        float vive = (0.16 + 1.15 * s.z) * pow(1.0 - vieja, 1.15) * smoothstep(0.0, 0.8, s.y);
        luz += tinta * (linea * 0.95 + halo * (0.35 + 0.9 * s.z)) * vive;
    }
    c += luz * smoothstep(NACE - 0.006, NACE + 0.004, r);

    // La etiqueta: papel crema impreso a una tinta, con su agujero. Gira.
    float v = giro * 6.2832 * 1.0;
    vec2 q = mat2(cos(v), -sin(v), sin(v), cos(v)) * p;
    float etiqueta = smoothstep(0.1375, 0.1358, r);
    float fibra = 0.90 + 0.12 * ruido(q * 240.0) + 0.06 * ruido(q * vec2(60.0, 900.0));
    vec3 papel = vec3(0.93, 0.87, 0.74) * fibra;
    float tinta1 = smoothstep(0.0016, 0.0004, abs(r - 0.1290)) + smoothstep(0.0013, 0.0003, abs(r - 0.1255)) * 0.8;
    float qa = atan(q.y, q.x), espiral = 0.5 + 0.5 * cos(qa * 2.0 + 5.0 * log(r + 0.004) + 0.6);
    float galaxia = smoothstep(0.62, 0.95, espiral) * smoothstep(0.092, 0.055, r) * smoothstep(0.007, 0.014, r);
    papel = mix(papel, vec3(0.33, 0.18, 0.62) * (0.9 + 0.2 * fibra), clamp(tinta1 + galaxia * 0.92, 0.0, 1.0));
    papel *= 0.60 + 0.16 * dot(normalize(p + 1e-4), normalize(vec2(-0.5, -0.8))) + 0.22 * volumen + 0.18 * golpe;
    papel = mix(papel, vec3(0.015), smoothstep(0.0068, 0.0052, r));
    papel += 0.55 * smoothstep(0.0013, 0.0004, abs(r - 0.0066)) * vec3(0.8, 0.8, 0.95);
    c = mix(c, papel, etiqueta);
    // El canto entre la etiqueta y el plástico.
    c *= 1.0 - 0.75 * exp(-pow((r - 0.1385) / 0.0022, 2.0));

    c *= 1.0 - 0.55 * smoothstep(0.55, 1.10, r);
    vec3 salida = etiqueta > 0.5 ? c : tono(c);
    fragColor = vec4(salida, 1.0) * qt_Opacity;
}
