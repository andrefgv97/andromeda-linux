// Lo común a los visuales del Modo Escenario. Lo llena Telon.qml en cada cuadro.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float tiempo;       // segundos
    float giro;         // vueltas: avanza más rápido mientras más fuerte suena
    float volumen;
    float golpe;        // 1 cuando cae el bombo; baja solo
    float chispa;       // 1 cuando cae la tarola; baja solo
    float proporcion;   // ancho entre alto
    float detalle;      // 0 = pocas cuentas, para equipos modestos
    vec4 graves;        // las ocho bandas: de lo más grave…
    vec4 agudos;        // …a lo más agudo
    vec4 ondas;         // la edad, de 0 a 1, de los últimos golpes
    vec4 tinte;         // el color de la canción
};

const vec3 NOCHE = vec3(0.020, 0.016, 0.055);
const vec3 VIOLETA = vec3(0.545, 0.361, 0.965);
const vec3 CIAN = vec3(0.133, 0.827, 0.933);
const vec3 ROSA = vec3(0.957, 0.447, 0.714);
const vec3 CREMA = vec3(1.0, 0.905, 0.74);

float banda(float i) {
    // Las ocho bandas como una curva: entre una y otra se funden.
    i = clamp(i, 0.0, 6.999);
    int a = int(i);
    float b0 = a < 4 ? graves[a] : agudos[a - 4];
    float b1 = a + 1 < 4 ? graves[a + 1] : agudos[a - 3];
    return mix(b0, b1, smoothstep(0.0, 1.0, fract(i)));
}

float azar(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

float ruido(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(azar(i), azar(i + vec2(1, 0)), f.x), mix(azar(i + vec2(0, 1)), azar(i + vec2(1, 1)), f.x), f.y);
}

float nube(vec2 p) {
    float s = 0.0, a = 0.5;
    int cuantas = detalle > 0.5 ? 5 : 3;
    for (int i = 0; i < cuantas; ++i) {
        s += a * ruido(p);
        p = mat2(1.62, 1.18, -1.18, 1.62) * p + 7.3;
        a *= 0.5;
    }
    return s;
}

vec3 tono(vec3 c) {
    // Revelado: los brillos se comprimen en vez de quemarse, y un grano fino quita las franjas.
    c = max(mix(vec3(dot(c, vec3(0.30, 0.59, 0.11))), c, 1.30), 0.0);
    c = 1.0 - exp(-c * 1.25);
    return c + (azar(gl_FragCoord.xy + fract(tiempo) * 91.7) - 0.5) / 90.0;
}
