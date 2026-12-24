/*
    El Cubo, en el espacio: seis pantallas enmarcadas, doce aristas de luz, ocho esferas de acero y una galaxia
    que le pasa por detrás y por delante. Todo se calcula aquí, sin mallas; las molduras, la nebulosa y la
    galaxia salen de assets/cubo/girar.py. En el canal alfa va lo que fino.frag no debe suavizar: lo que
    enseñan las pantallas y las estrellas.

    De aquí salen dos: cubo.frag, con todo, y solo.frag (SOLO), un cubo nada más, sin su universo y con el
    fondo transparente, para la repisa.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float tiempo;        // en segundos
    vec2 medida;         // de la pantalla, en pixeles
    vec2 centro;         // del Cubo, en pixeles
    float lado;          // de una cara vista de frente, en pixeles
    float acerca;        // 0, el Cubo entero; 1, la cara de enfrente es la pantalla
    float late;          // cuánto se avivan las aristas
    float brilla;        // el universo, de apagado a encendido
    float alto;          // la mitad del alto de lo que se ve en cada pantalla, en unidades del Cubo (mide 2)
    float nitida;        // cuál cara va en «viva», de 0 a 5; -1, ninguna
    mat4 giro;           // del Cubo al mundo
    vec4 c0;             // la luz de cada cara y, al final, su moldura
    vec4 c1;
    vec4 c2;
    vec4 c3;
    vec4 c4;
    vec4 c5;
    vec4 tinte;          // la luz de la que miras
    vec4 corre;          // hacia dónde se corre el fondo al girar
    vec4 calma;          // dónde se lee: ahí el cielo se apaga (centro y radios, en pixeles); en SOLO, el alto de la pantalla
};
layout(binding = 1) uniform sampler2D caras;        // las seis pantallas, de tres en tres
layout(binding = 2) uniform sampler2D viva;         // la que se acerca, a todo su tamaño
layout(binding = 3) uniform sampler2D marcos;
layout(binding = 4) uniform sampler2D relieve;
layout(binding = 5) uniform sampler2D nebulosa;
layout(binding = 6) uniform sampler2D galaxia;

const float TAN = 0.267949, HUECO = 0.775, FUERA = 0.905, ARISTA = 0.955, BOLA = 0.945, VIDRIO = 0.950;

vec4 carasDe[6];

vec3 lineal(vec3 c) { return pow(c, vec3(2.2)); }

// ── La forma ────────────────────────────────────────────────────────────────
// El Cubo es igual por todos lados: basta con ordenar las coordenadas de mayor a menor y mirar un solo rincón.
vec3 orden(vec3 p)
{
    p = abs(p);
    if (p.x < p.y) p.xy = p.yx;
    if (p.y < p.z) p.yz = p.zy;
    if (p.x < p.y) p.xy = p.yx;
    return p;
}

float caja(vec2 p, vec2 m, float r)
{
    vec2 q = abs(p) - m + r;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

float moldura(float r, float w) { return caja(vec2(r - 0.8430, w - 0.9400), vec2(0.0620, 0.0600), 0.018); }

// Qué tan lejos queda y qué es: 1, pantalla; 2, marco; 3, el filo del vidrio; 4, arista; 5, esfera; 6, lo de adentro.
vec2 forma(vec3 p)
{
    vec3 s = orden(p);
    vec2 d = vec2(max(s.x - VIDRIO, s.y - 0.782), 1.0);
    float m = min(moldura(s.y, s.x), moldura(s.x, s.y));
    if (m < d.x) d = vec2(m, 2.0);
    m = caja(vec2(s.y - 0.7775, s.x - 0.9540), vec2(0.0080, 0.0200), 0.005);
    if (m < d.x) d = vec2(m, 3.0);
    m = length(vec3(s.xy - ARISTA, max(s.z - 0.875, 0.0))) - 0.0215;
    if (m < d.x) d = vec2(m, 4.0);
    m = length(s - BOLA) - 0.078;
    if (m < d.x) d = vec2(m, 5.0);
    m = s.x - 0.884;
    if (m < d.x) d = vec2(m, 6.0);
    return d;
}

vec3 normal(vec3 p, float e)
{
    vec2 k = vec2(1.0, -1.0);
    return normalize(k.xyy * forma(p + k.xyy * e).x + k.yyx * forma(p + k.yyx * e).x + k.yxy * forma(p + k.yxy * e).x + k.xxx * forma(p + k.xxx * e).x);
}

// ── Las luces ───────────────────────────────────────────────────────────────
// Un estudio de fotografía en medio de la nada: un paraguas redondo arriba a la izquierda y dos barras a los lados.
vec3 barra(vec3 d, vec3 n, vec3 a, vec2 m, float rug, vec3 color)
{
    vec3 b = cross(n, a);
    float frente = dot(d, n);
    vec2 q = abs(vec2(dot(d, a), dot(d, b))) - m;
    float borde = 0.015 + rug * 0.75;
    return color * smoothstep(borde, -borde * 0.6, max(q.x, q.y)) * smoothstep(0.0, 0.2, frente) / (1.0 + rug * rug * 10.0);
}

vec3 estudio(vec3 d, float rug)
{
    vec3 c = mix(vec3(0.016, 0.010, 0.046), vec3(0.058, 0.044, 0.150), 0.5 + 0.5 * d.y);
    c += tinte.rgb * 0.05 * (1.0 + d.z);
    vec3 n = texture(nebulosa, d.xy * 0.22 + 0.5 + corre.xy).rgb;
    c += (vec3(0.16, 0.07, 0.46) * n.r * n.r + vec3(0.02, 0.17, 0.26) * n.g) * (1.0 - rug) * 0.42;
    // El paraguas: más fuerte en medio, con su orilla y sus ocho varillas.
    vec3 p = normalize(vec3(-0.60, 0.66, 0.52));
    float q = sqrt(max(0.0, 2.0 - 2.0 * dot(d, p))), borde = 0.012 + rug * 0.85;
    float varilla = 1.0 - 0.10 * smoothstep(0.96, 1.0, cos(8.0 * atan(dot(d, normalize(cross(p, vec3(0.0, 1.0, 0.0)))), dot(d, normalize(vec3(0.30, 0.74, -0.60)))))) * smoothstep(0.25, 0.0, rug);
    c += vec3(1.00, 0.93, 0.83) * 7.6 * (1.0 - 0.45 * q * q / 0.20) * varilla * smoothstep(0.42 + borde, 0.42 - borde * 0.7, q) / (1.0 + rug * rug * 9.0);
    c += barra(d, normalize(vec3(0.90, 0.16, 0.40)), vec3(0.0, 1.0, 0.0), vec2(0.62, 0.085), rug, vec3(0.52, 0.86, 1.00) * 4.2);
    c += barra(d, normalize(vec3(-0.94, -0.10, -0.24)), vec3(0.0, 1.0, 0.0), vec2(0.50, 0.10), rug, vec3(0.62, 0.48, 1.00) * 3.2);
    c += barra(d, normalize(vec3(0.05, -0.94, 0.34)), vec3(1.0, 0.0, 0.0), vec2(0.66, 0.12), rug, vec3(0.50, 0.26, 1.00) * 2.2);
    return c;
}

int cual(int eje, float lado_) { return eje == 0 ? (lado_ > 0.0 ? 1 : 4) : eje == 1 ? (lado_ > 0.0 ? 2 : 3) : (lado_ > 0.0 ? 0 : 5); }

// Lo que brillan las doce aristas a lo largo de un rayo, hasta donde algo lo tape.
vec3 aristas(vec3 o, vec3 d, float tope, float fino)
{
    vec3 suma = vec3(0.0);
    for (int eje = 0; eje < 3; ++eje) {
        vec3 O = eje == 0 ? o.xyz : eje == 1 ? o.yzx : o.zxy, D = eje == 0 ? d.xyz : eje == 1 ? d.yzx : d.zxy;
        int a = eje == 0 ? 1 : eje == 1 ? 2 : 0, b = eje == 0 ? 2 : eje == 1 ? 0 : 1;
        float q = max(dot(D.yz, D.yz), 1e-4);
        for (int k = 0; k < 4; ++k) {
            vec2 lados = vec2((k & 1) == 0 ? 1.0 : -1.0, (k & 2) == 0 ? 1.0 : -1.0), c = lados * ARISTA;
            float t = dot(c - O.yz, D.yz) / q;
            vec3 P = vec3(clamp(O.x + D.x * t, -0.87, 0.87), c);
            t = max(dot(P - O, D), 0.0);
            float r = length(O + D * t - P);
            vec3 color = 0.5 * (carasDe[cual(a, lados.x)].rgb + carasDe[cual(b, lados.y)].rgb);
            suma += color * (fino * 0.00075 / (r * r + 0.0011) + 0.115 * exp(-r * 8.5)) * smoothstep(-0.06, 0.03, tope - t);
        }
    }
    return suma;
}

// ── El universo ─────────────────────────────────────────────────────────────
float azar(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

vec3 estrellas(vec2 p, float celda, float cuantas)
{
    vec2 i = floor(p / celda), f = p - (i + 0.5) * celda;
    float s = azar(i);
    if (s > cuantas) return vec3(0.0);
    vec2 lugar = (vec2(azar(i + 7.1), azar(i + 3.7)) - 0.5) * celda * 0.7;
    float b = 0.25 + 0.75 * pow(azar(i + 11.3), 3.0), r = length(f - lugar);
    b *= 0.78 + 0.22 * sin(tiempo * (0.7 + 2.0 * azar(i + 1.9)) + 40.0 * s);
    vec3 tono = mix(vec3(0.70, 0.84, 1.0), vec3(1.0, 0.86, 0.78), azar(i + 5.3));
    return tono * b * (exp(-r * r / (0.55 + 0.75 * b)) + 0.05 * b * exp(-r * 0.55));
}

vec3 universo(vec2 px)
{
    vec2 p = (px - centro) / medida.y;
    vec2 q = p * vec2(0.52, -0.52) + 0.5 + corre.xy;
    vec3 m = texture(nebulosa, q + vec2(tiempo * 0.0012, 0.0)).rgb, k = texture(nebulosa, q * 1.9 + vec2(-tiempo * 0.0019, 0.3)).rgb;
    float r = length(p), d = smoothstep(0.24, 0.86, m.r * 0.72 + k.r * 0.34);
    vec3 c = vec3(0.0040, 0.0026, 0.0125) + vec3(0.034, 0.014, 0.104) * d * d + vec3(0.005, 0.034, 0.056) * m.g * m.g * (0.15 + d) * 0.6;
    c += tinte.rgb * (d * d * 0.036 + k.b * k.b * 0.013);
    c += tinte.rgb * (0.120 * exp(-r * r * 9.0) + 0.036 * exp(-r * 2.6)) * (0.70 + 0.55 * k.r);
    c *= 1.0 - 0.55 * smoothstep(0.35, 1.15, r);
    vec2 e = px + corre.zw * 60.0;
    c += (estrellas(e, 46.0, 0.34) + estrellas(e * 0.71 + 300.0, 31.0, 0.20) * 0.6) * (0.35 + 0.65 * smoothstep(0.9, 0.2, d)) * 0.55;
    return c;
}

// El disco: gira en su propio plano, inclinado. Regresa su luz y a qué distancia pasa.
vec4 disco(vec3 o, vec3 d, float pixel)
{
    const vec3 N = vec3(0.14675, 0.90934, 0.38941);
    float baja = dot(d, N), t = -dot(o, N) / baja;
    if (t < 0.0) return vec4(0.0, 0.0, 0.0, 1e6);
    vec3 h = o + d * t, X = normalize(vec3(N.y, -N.x, 0.0)), Z = cross(X, N);
    vec2 g = vec2(dot(h, X), dot(h, Z)) / 5.9;
    float r = length(g);
    if (r > 1.0) return vec4(0.0, 0.0, 0.0, t);
    float a = tiempo * 0.030, s = sin(a), c = cos(a);
    g = mat2(c, s, -s, c) * g;
    vec2 m = texture(galaxia, g * 0.5 + 0.5).gb;
    float deja = smoothstep(0.305, 0.40, r) * smoothstep(1.0, 0.90, r);
    // Cada estrella es un punto redondo en la pantalla, aunque el plano se vea casi de canto.
    mat2 J = inverse(mat2(dFdx(g), dFdy(g)));
    vec3 suma = (tinte.rgb * 0.50 + vec3(0.12, 0.08, 0.30)) * m.x * m.x * 0.24;
    for (float k = 0.0; k < 3.0; ++k) {
        float celda = 0.0098 * (1.0 + 0.62 * k);
        vec2 i = floor(g / celda), lugar = (i + 0.5 + (vec2(azar(i + 7.1 + k * 31.0), azar(i + 3.7 + k * 17.0)) - 0.5) * 0.62) * celda;
        vec2 n = textureLod(galaxia, lugar * 0.5 + 0.5, 2.0).gb;
        float suerte = azar(i + k * 53.0);
        if (suerte > 0.012 + 1.55 * n.x * n.x) continue;
        float b = azar(i + 11.3 + k * 5.0), e = length(J * (lugar - g)) * 1080.0 / medida.y;
        b *= b; b = 0.10 + 0.90 * b * b * b * b;
        float ancho = 0.42 + 1.25 * b;
        vec3 tono = mix(mix(vec3(0.50, 0.86, 1.0), vec3(0.78, 0.68, 1.0), smoothstep(0.25, 0.55, n.y)), vec3(1.0, 0.66, 0.84), smoothstep(0.62, 0.85, n.y));
        float late_ = 0.75 + 0.25 * sin(tiempo * (0.6 + 1.8 * azar(i + 1.9)) + 50.0 * suerte);
        suma += mix(tono, tono * tinte.rgb * 2.4, 0.38) * (exp(-e * e / ancho) * (0.30 + 1.25 * b) + 0.05 * b * exp(-e * 0.35)) * late_;
    }
    return vec4(suma * deja, t);
}

// ── De qué está hecho ───────────────────────────────────────────────────────
void ejes(int id, out vec3 n, out vec3 u, out vec3 v)
{
    u = vec3(1.0, 0.0, 0.0);
    v = vec3(0.0, 1.0, 0.0);
    n = vec3(0.0, 0.0, 1.0);
    if (id == 1) { n = vec3(1.0, 0.0, 0.0); u = vec3(0.0, 0.0, -1.0); }
    else if (id == 2) { n = vec3(0.0, 1.0, 0.0); v = vec3(0.0, 0.0, -1.0); }
    else if (id == 3) { n = vec3(0.0, -1.0, 0.0); v = vec3(0.0, 0.0, 1.0); }
    else if (id == 4) { n = vec3(-1.0, 0.0, 0.0); u = vec3(0.0, 0.0, 1.0); }
    else if (id == 5) { n = vec3(0.0, 0.0, -1.0); u = vec3(-1.0, 0.0, 0.0); }
}

vec3 pelicula(vec3 c) { return pow(clamp(c * (2.51 * c + 0.03) / (c * (2.43 * c + 0.59) + 0.14), 0.0, 1.0), vec3(1.0 / 2.2)); }

void main()
{
    carasDe[0] = c0; carasDe[1] = c1; carasDe[2] = c2; carasDe[3] = c3; carasDe[4] = c4; carasDe[5] = c5;
    vec2 px = qt_TexCoord0 * medida;
#ifdef SOLO
    // La cámara es la de la pantalla entera, aunque esto sea un recorte: así, al volar al centro, no brinca.
    float D = calma.x / (lado * TAN), pixel = 2.0 * TAN / calma.x;
#else
    float D = medida.y / (lado * TAN), pixel = 2.0 * TAN / medida.y;
#endif
    vec3 oM = vec3(0.0, 0.0, 1.0 + D), dM = normalize(vec3((px.x - centro.x) * 2.0 / lado, (centro.y - px.y) * 2.0 / lado, -D));
    mat3 R = mat3(giro);
    vec3 o = oM * R, d = dM * R;                    // al revés de la matriz: del mundo al Cubo

    float lejos = 1.0 - acerca;
#ifdef SOLO
    vec3 fondo = vec3(0.0);
    vec4 polvo = vec4(0.0, 0.0, 0.0, 1e6);
#else
    vec2 lee = (px - calma.xy) / calma.zw;
    float apaga = lejos * exp(-pow(dot(lee, lee), 1.6) * 1.1);
    vec3 fondo = universo(px) * brilla * mix(1.0, 0.45, acerca) * (1.0 - 0.55 * apaga);
    vec4 polvo = disco(oM, dM, pixel);
    polvo.rgb *= brilla * lejos * (1.0 - 0.90 * apaga);
#endif

    // Hasta la caja que lo envuelve, y de ahí a pasos.
    vec3 inv = 1.0 / d, ta = (-1.03 - o) * inv, tb = (1.03 - o) * inv, mn = min(ta, tb), mx = max(ta, tb);
    float t = max(max(mn.x, mn.y), mn.z), fin = min(min(mx.x, mx.y), mx.z), que = 0.0, roza = 1e9, tr = 0.0, qr = 0.0;
    if (fin > max(t, 0.0)) {
        t = max(t, 0.0);
        for (int i = 0; i < 56; ++i) {
            vec2 f = forma(o + d * t);
            float cerca = f.x / (t * pixel);
            if (cerca < roza) { roza = cerca; tr = t; qr = f.y; }
            if (cerca < 0.35) { que = f.y; break; }
            t += f.x;
            if (t > fin) break;
        }
    }
    float cubre = que > 0.0 ? 1.0 : clamp(1.35 - roza, 0.0, 1.0);        // lo que apenas roza, se difumina
    if (que < 0.5 && cubre > 0.0) { t = tr; que = qr; }

    vec3 color = vec3(0.0), foto = vec3(0.0);
    float pantalla = 0.0, tapa = 1e6;
    if (cubre > 0.0) {
        tapa = t;
        vec3 p = o + d * t, a = abs(p), n = normal(p, max(0.0006, t * pixel * 0.7));
        // Las dos caras que se juntan aquí: la de esta y la de junto.
        int e1 = a.x > a.y && a.x > a.z ? 0 : a.y > a.z ? 1 : 2;
        vec3 sin1 = a * vec3(e1 != 0, e1 != 1, e1 != 2) - vec3(e1 == 0, e1 == 1, e1 == 2);
        int e2 = sin1.x > sin1.y && sin1.x > sin1.z ? 0 : sin1.y > sin1.z ? 1 : 2, e3 = 3 - e1 - e2;
        int id = cual(e1, p[e1]), id2 = cual(e2, p[e2]), id3 = cual(e3, p[e3]);
        vec3 s = orden(p), x1 = vec3(0.0), x2 = vec3(0.0), x3 = vec3(0.0);
        x1[e1] = sign(p[e1]); x2[e2] = sign(p[e2]); x3[e3] = sign(p[e3]);

        vec3 luz12 = 0.5 * (carasDe[id].rgb + carasDe[id2].rgb), luz13 = 0.5 * (carasDe[id].rgb + carasDe[id3].rgb);
        vec3 ojo = -d, N, U, V;

        if (que < 1.5) {
            // La pantalla: la imagen tal cual, un vidrio apenas curvo y la sombra del marco.
            ejes(id, N, U, V);
            vec2 uv = vec2(dot(p, U), dot(p, V));
            vec2 q = vec2(uv.x / (alto * medida.x / medida.y), -uv.y / alto) * 0.5 + 0.5;
            float dentro = step(0.0, q.x) * step(q.x, 1.0) * step(0.0, q.y) * step(q.y, 1.0);
            vec2 orilla = 0.5 / vec2(textureSize(caras, 0));
            vec2 lugar = (vec2(float(id % 3), float(id / 3)) + clamp(q, vec2(0.0), vec2(1.0))) * vec2(1.0 / 3.0, 0.5);
            vec2 desde = vec2(float(id % 3), float(id / 3)) * vec2(1.0 / 3.0, 0.5) + orilla, hasta = desde + vec2(1.0 / 3.0, 0.5) - 2.0 * orilla;
            float cos_ = max(dot(ojo, N), 0.05), lodA = log2(max(t * pixel / sqrt(cos_) / (2.0 * alto) * float(textureSize(caras, 0).y) * 0.5, 0.0001));
            foto = float(id) == nitida ? textureLod(viva, q, max(log2(t * pixel / (2.0 * alto) * float(textureSize(viva, 0).y)), 0.0)).rgb : textureLod(caras, clamp(lugar, desde, hasta), max(lodA, 0.0)).rgb;
            foto *= dentro;
            float marco = 1.0 - 0.52 * exp(-(HUECO - uv.y) / 0.035) - 0.42 * exp(-(HUECO + uv.x) / 0.030) - 0.20 * exp(-(HUECO + uv.y) / 0.018) - 0.20 * exp(-(HUECO - uv.x) / 0.018);
            foto *= mix(1.0, clamp(marco, 0.0, 1.0) * mix(0.62, 1.0, smoothstep(0.05, 0.75, dot(ojo, N))), smoothstep(1.0, 0.7, acerca));
            vec3 nv = normalize(N + (U * uv.x + V * uv.y) * 0.085), rebota = R * reflect(d, nv);
            float F = 0.035 + 0.965 * pow(1.0 - max(dot(ojo, nv), 0.0), 5.0);
            color = estudio(rebota, 0.22) * F * 0.30 * lejos;
            pantalla = 1.0;
        } else if (que > 3.5 && que < 4.5) {
            // Una arista: un tubo de luz, de un color por cada lado y casi blanco en medio.
            float cara_ = max(dot(n, ojo), 0.0);
            vec3 c = mix(carasDe[id2].rgb, carasDe[id].rgb, smoothstep(-0.55, 0.55, dot(n, x1) - dot(n, x2)));
            color = (c * (0.55 + 1.15 * cara_) + vec3(0.34) * pow(cara_, 9.0)) * (1.0 + 0.9 * late);
        } else {
            vec3 base, rebote, T = vec3(0.0), B = vec3(0.0);
            float rug = 0.3, metal = 0.0, laca = 0.0, propia = 0.0, ao = 1.0;
            if (que > 4.5 && que < 5.5) {                       // acero pulido
                base = vec3(0.86, 0.89, 0.95);
                metal = 1.0;
                rug = 0.035;
            } else if (que > 5.5) {                             // lo de adentro, a oscuras
                base = vec3(0.010, 0.008, 0.020);
                rug = 0.5;
            } else {
                bool deAqui = moldura(s.y, s.x) <= moldura(s.x, s.y) || que > 2.5;
                int m = deAqui ? id : id2;
                ejes(m, N, U, V);
                vec2 uv = vec2(dot(p, U), dot(p, V));
                float largo, r;
                if (abs(uv.x) > abs(uv.y)) { B = U * sign(uv.x); T = V * sign(uv.x); largo = uv.y * sign(uv.x); r = abs(uv.x); }
                else { B = V * sign(uv.y); T = -U * sign(uv.y); largo = -uv.x * sign(uv.y); r = abs(uv.y); }
                if (que > 2.5) {                                // el filo del vidrio
                    base = vec3(0.060, 0.058, 0.075);
                    metal = 1.0;
                    rug = 0.55;
                } else {
                    float cual_ = carasDe[m].w, ancho = t * pixel / max(abs(dot(ojo, n)), 0.25);
                    vec2 q = vec2(largo / FUERA * 0.5 + 0.5, clamp((r - 0.783) / 0.120, 0.0, 1.0));
                    float nivel = clamp(log2(ancho * 760.0), 0.0, 3.0), cerca = smoothstep(0.55, 0.95, dot(n, N));
                    vec2 w = vec2(1.0, 128.0 / 1296.0), z = vec2(0.0, (cual_ * 144.0 + 8.0) / 1296.0);
                    vec3 g = textureLod(relieve, z + q * w, nivel).rgb;
                    metal = smoothstep(0.49, 0.51, g.b);
                    rug = g.b > 0.5 ? (g.b - 0.52) / 0.48 : g.b / 0.48;
                    vec2 k = (g.rg * 2.0 - 1.0) * mix(0.25, 1.0, cerca);
                    vec3 fino = normalize(T * k.x + B * k.y + n * sqrt(max(1.0 - dot(k, k), 0.05)));
                    if (cual_ < 0.5) {
                        // Vidrio: lo que trae adentro se ve más hondo, y se corre al moverse.
                        vec3 h = refract(d, fino, 0.67);
                        vec2 corrido = vec2(dot(h, T) / FUERA * 0.5, dot(h, B) / 0.120) / max(-dot(h, N), 0.35) * 0.050;
                        vec3 c = lineal(textureLod(marcos, z + clamp(q + corrido, vec2(0.0), vec2(1.0)) * w, nivel).rgb);
                        vec3 c2 = lineal(textureLod(marcos, z + clamp(vec2(1.0 - q.x, q.y) + corrido * 2.1, vec2(0.0), vec2(1.0)) * w, nivel + 0.7).rgb);
                        base = c * 0.55;
                        propia = 1.0;
                        color += c * 1.05 + c2 * 0.42;
                        laca = 1.0;
                    } else {
                        base = lineal(textureLod(marcos, z + q * w, nivel).rgb);
                        laca = cual_ < 3.5 ? 0.85 : cual_ < 4.5 ? 0.16 : cual_ < 6.5 ? 0.0 : cual_ < 7.5 ? 0.75 : 1.0;
                    }
                    n = fino;
                    // El inglete: donde se juntan los dos lados, una rendija finísima.
                    ao *= 1.0 - 0.62 * smoothstep(0.0022 + ancho, 0.0008, abs(abs(uv.x) - abs(uv.y)));
                    // Las tachuelas: tantas como el número de la cara, igual que en un dado.
                    float i = float(m), j = clamp(floor(uv.x / 0.066 + i * 0.5 + 0.5), 0.0, i);
                    vec2 c = (uv - vec2((j - i * 0.5) * 0.066, -0.843)) / 0.0150;
                    float en = dot(c, c), borde = ancho / 0.0150;
                    if (en < 1.8 && dot(ojo, N) > 0.0) {
                        float hay = smoothstep(1.0 + borde, 1.0 - borde, sqrt(en));
                        vec3 bola = normalize(U * c.x + V * c.y + N * sqrt(max(1.05 - en, 0.04)));
                        ao *= 1.0 - 0.55 * smoothstep(1.34, 1.0, sqrt(en)) * (1.0 - hay);
                        n = normalize(mix(n, bola, hay));
                        base = mix(base, vec3(0.95, 0.70, 0.30), hay);
                        metal = mix(metal, 1.0, hay);
                        rug = mix(rug, 0.14, hay);
                        laca *= 1.0 - hay;
                        color *= 1.0 - hay;
                    }
                }
            }
            for (float k = 1.0; k < 3.0; ++k) ao *= clamp(0.35 + 0.65 * forma(p + n * 0.045 * k).x / (0.045 * k), 0.0, 1.0);

            vec3 nM = R * n, rM = R * reflect(d, n);
            float mira = max(dot(ojo, n), 0.0), borde = pow(1.0 - mira, 5.0);
            // Luz pareja: el paraguas, la barra fría y lo que rebota del espacio.
            vec3 L = normalize(vec3(-0.60, 0.66, 0.52));
            float tras = 0.5 + 0.5 * smoothstep(-0.15, 0.35, dot(R * x1, L));
            vec3 pareja = vec3(1.00, 0.93, 0.83) * 1.75 * max(dot(nM, L) * 0.86 + 0.14, 0.0) * tras + vec3(0.42, 0.62, 1.00) * 0.52 * max(dot(nM, normalize(vec3(0.90, 0.10, 0.42))), 0.0)
                        + mix(vec3(0.075, 0.045, 0.190), vec3(0.150, 0.130, 0.300), 0.5 + 0.5 * nM.y) + tinte.rgb * 0.05;
            // La de las aristas de junto, que está muy cerca y por eso pinta.
            vec3 h1 = x1 * (ARISTA - s.x) + x2 * (ARISTA - s.y), h2 = x1 * (ARISTA - s.x) + x3 * (ARISTA - s.z);
            float l1 = dot(h1, h1), l2 = dot(h2, h2);
            vec3 cercana = (luz12 * max(dot(n, h1) / sqrt(l1) + 0.25, 0.0) * 0.0115 / (l1 + 0.0035) + luz13 * max(dot(n, h2) / sqrt(l2) + 0.25, 0.0) * 0.0115 / (l2 + 0.0035)) * (1.0 + 0.8 * late);
            pareja += cercana * 0.75;
            vec3 F0 = mix(vec3(0.045), base, metal), Fr = F0 + (max(vec3(1.0 - rug), F0) - F0) * borde;
            rebote = estudio(rM, rug) + cercana * 0.22;
            if (que > 4.5 && que < 5.5) rebote = estudio(rM, rug) * 0.92 + aristas(p + n * 0.02, reflect(d, n), 1e6, 0.9) * 0.55;
            color = color * (0.55 + 0.45 * ao) + base * (1.0 - metal) * pareja * ao + rebote * Fr * mix(ao, 1.0, 0.25);
            if (laca > 0.0) color += estudio(R * reflect(d, normalize(mix(n, propia > 0.5 ? n : normal(p, 0.004), 0.55))), 0.05) * (0.04 + 0.96 * borde) * laca * mix(ao, 1.0, 0.4);
            if (propia > 0.5) color += luz12 * 0.30 * exp(-sqrt(l1) * 11.0) + luz13 * 0.30 * exp(-sqrt(l2) * 11.0);
        }
    }

#ifdef SOLO
    // La luz que suelta se suma a lo que haya detrás: no lleva alfa.
    vec3 suelta = aristas(o, d, tapa, 1.0) * (1.0 + 1.5 * late) * brilla * mix(0.40, 0.10, cubre);
    vec3 propio = mix(pelicula(color + suelta), pow(min(lineal(foto) + color + suelta * 0.6, vec3(1.0)), vec3(1.0 / 2.2)), pantalla);
    vec3 halo = (vec3(1.0) - exp(-suelta * 1.7)) * smoothstep(0.5, 0.36, length(px / medida - 0.5));
    fragColor = vec4(propio * cubre + pow(halo, vec3(1.0 / 1.7)) * (1.0 - cubre) * 0.75, cubre) * qt_Opacity;
    return;
#endif

    // De atrás para adelante: el fondo, el polvo de atrás, el Cubo, el polvo de enfrente y el resplandor.
    vec3 detras = fondo + polvo.rgb * step(tapa, polvo.w), delante = polvo.rgb * step(polvo.w, tapa);
    if (cubre <= 0.0) { detras = fondo + polvo.rgb; delante = vec3(0.0); }
    vec3 resplandor = length(px - centro) < lado * 2.4 ? aristas(o, d, tapa, 1.0) * (1.0 + 1.5 * late) * brilla * lejos * mix(0.40, 0.10, cubre) : vec3(0.0);
    vec3 c = mix(detras, color, cubre) + delante + resplandor;
    float mascara = pantalla * cubre;
    // Las pantallas no pasan por la película: al acercarse tienen que quedar idénticas a lo que enseñan.
    c = mix(pelicula(c), pow(min(lineal(foto) + color + delante + resplandor * 0.6, vec3(1.0)), vec3(1.0 / 2.2)), mascara);
    c += (azar(px + fract(tiempo)) - 0.5) / 255.0 * (1.0 - mascara);
    fragColor = vec4(c, 1.0 - cubre * (1.0 - pantalla));
}
