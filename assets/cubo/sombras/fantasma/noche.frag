#version 440
/*
    El teatro a oscuras de Phantom. Dibuja lo grande (el telón de terciopelo, el muro de ladrillo y el
    tablado), pone encima las cosas y lo alumbra todo junto, con volumen de verdad: cada punto tiene su
    color y hacia dónde mira, y las luces se mueven.

    Las cosas llegan en dos capas dibujadas aparte: «lienzo», su color, y «relieve», hacia dónde miran
    (rojo a la derecha, verde hacia arriba) y cuánto brillan (azul: los metales, de la mitad en adelante).
    Todo se mide en las unidades del foro: la y crece hacia abajo y la z hacia quien mira.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float tiempo;
    float ala;          // dónde acaba el telón y empieza el muro
    float piso;         // dónde empieza el tablado
    vec2 medida;
    vec2 centro;        // de la puerta, para el resplandor del letrero en el piso
    vec4 farol;         // tu luz: x, y, z y su radio
    vec4 tinte;         // su color y su fuerza
    vec4 foco;          // la luz del teatro: x, y, z y su fuerza
    vec4 salida;        // el letrero: x, y, medio ancho y su fuerza
    vec4 ojal;          // la mirilla: x, y, radio y su fuerza
    vec4 pulso;         // lo que va por el camino: x, y, radio y su fuerza
    vec4 ojos;          // la luz que entra por cada cerrojo abierto
    vec4 ojosy;
    vec4 bulto;         // Sudo, detrás del telón: x, y, radio y cuánto lo empuja
    vec4 sudo;          // y enfrente: x, y, ancho, alto
    vec4 pizarra;       // cuando se acerca para escribir: x, y, medio ancho y medio alto
    float cerca;
    float ojosx;
    float presencia;    // qué tanto está enfrente, para su sombra
};
layout(binding = 1) uniform sampler2D lienzo;
layout(binding = 2) uniform sampler2D relieve;
layout(binding = 3) uniform sampler2D grano;        // se repite: pelusa, nubes y fibra
layout(binding = 4) uniform sampler2D espectro;     // Sudo: se mueve todo el tiempo, y por eso no va en las capas
layout(binding = 5) uniform sampler2D espectroR;

const float PI = 3.14159265;

float al_azar(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

// Qué tanto llega de una luz redonda: lleno en el centro y nada en la orilla.
float alcance(float d, float radio)
{
    float s = 1.0 - smoothstep(0.06, 1.0, d / (radio * 1.9));
    return s * s * (1.35 - 0.35 * s);
}

// ── El telón ─────────────────────────────────────────────────────────────────
// Qué tan salida está la tela. Los pliegues no miden lo mismo, se abren hacia abajo y respiran.
float tela(vec2 p)
{
    float baja = clamp(p.y / piso, 0.0, 1.0), x = p.x / 82.0;
    x += (0.05 + 0.16 * baja) * sin(p.y * 0.0040 + x * 0.41 + tiempo * 0.13) + 0.05 * baja * sin(p.y * 0.0105 + x * 1.9 - tiempo * 0.21);
    float w = x + 0.30 * sin(x * 0.71 + 1.3) + 0.17 * sin(x * 1.83 + 0.4);
    float a = 0.5 + 0.5 * cos(2.0 * PI * w), b = 0.5 + 0.5 * cos(4.0 * PI * w + 1.7 * sin(x * 0.9) + 2.0 * baja);
    float alto = (a * (1.5 - 0.5 * a) * 0.84 + b * (1.0 - a) * 0.34) * (27.0 + 19.0 * baja);
    vec2 q = (p - bulto.xy) / (bulto.z * vec2(1.0, 1.25));
    float g = exp(-dot(q, q));
    return alto * (1.0 - 0.62 * g * min(bulto.w / 60.0, 1.0)) + bulto.w * g;
}

// La tela se tapa sola: se camina hacia la luz para ver si otro pliegue estorba.
float tapa(vec2 p, float z, vec3 luz, float brinco)
{
    vec3 d = luz - vec3(p, z);
    vec2 paso = d.xy / max(d.z, 30.0);
    float llega = 1.0, techo = 48.0 + bulto.w;
    for (int i = 0; i < 5; ++i) {
        float s = (techo - z) * (float(i) + 0.35 + 0.65 * brinco) / 5.0;
        llega = min(llega, 1.0 - (tela(p + paso * s) - z - s) * 0.16);
    }
    return clamp(llega, 0.0, 1.0);
}

struct Punto {
    vec3 color;
    vec3 mira;
    float brillo;       // qué tan pulido
    float metal;
    float pelusa;       // terciopelo: brilla de canto
    float z;
    float hueco;        // lo que se tapan los rincones
};

// ── El muro ──────────────────────────────────────────────────────────────────
float ladrillos(vec2 p)
{
    vec2 q = p / vec2(118.0, 41.0);
    float hilada = floor(q.y);
    q.x += 0.5 * mod(hilada, 2.0) + 0.06 * al_azar(vec2(hilada, 3.0));
    vec2 cual = floor(q), r = abs(fract(q) - 0.5) * vec2(118.0, 41.0) - vec2(54.5, 16.5) + 4.0;
    float d = length(max(r, 0.0)) + min(max(r.x, r.y), 0.0) - 4.0;
    vec3 g = texture(grano, p / 420.0).rgb;
    d += (texture(grano, p / 300.0).g - 0.5) * 5.0;
    return smoothstep(2.5, -4.0, d) * (6.5 + 3.0 * al_azar(cual)) + (g.g - 0.5) * 5.0 + (texture(grano, p / 150.0).r - 0.5) * 1.1;
}

Punto muro(vec2 p)
{
    float e = 1.6, h = ladrillos(p);
    vec2 baja = vec2(ladrillos(p + vec2(e, 0.0)) - h, ladrillos(p + vec2(0.0, e)) - h) / e;
    float viejo = texture(grano, p / 760.0).g, junta = smoothstep(5.0, 0.5, h);
    vec3 pintura = mix(vec3(0.030, 0.027, 0.038), vec3(0.060, 0.052, 0.066), viejo);
    // Donde la pintura negra ya se cayó, asoma el ladrillo.
    float caido = smoothstep(0.80, 0.87, texture(grano, p / 533.0 + 0.37).g + 0.10 * texture(grano, p / 140.0).r);
    vec3 color = mix(pintura, vec3(0.165, 0.062, 0.040) * (0.6 + 0.8 * viejo), caido * (1.0 - junta)) * mix(1.0, 0.45, junta);
    float zoclo = p.y - (piso - 40.0);
    Punto q = Punto(color, normalize(vec3(-baja * 0.70, 1.0)), 0.16 * (1.0 - caido), 0.0, 0.0, 0.0, mix(1.0, 0.55, junta));
    if (zoclo > 0.0) {
        float veta = texture(grano, vec2(p.y / 90.0, p.x / 900.0)).b;
        q = Punto(vec3(0.050, 0.030, 0.026) * (0.5 + veta), normalize(vec3(0.0, -smoothstep(7.0, 0.0, zoclo) * 1.4 + 0.10 * (veta - 0.5), 1.0)), 0.36, 0.0, 0.0, 9.0, 1.0);
    } else {
        q.hueco *= 1.0 - 0.45 * smoothstep(-26.0, 0.0, zoclo);
    }
    return q;
}

// ── El tablado ───────────────────────────────────────────────────────────────
Punto tablado(vec2 p)
{
    float t = (p.y - piso) / 150.0, lejos = 1.0 / (0.62 + 0.38 * t), x = (p.x - medida.x * 0.5) * lejos / 96.0, fondo = 3.4 * lejos;
    float cual = floor(x), f = fract(x), suerte = al_azar(vec2(cual, 7.0));
    float junta = min(f, 1.0 - f) * 96.0 / lejos, corte = abs(fract(fondo * 0.55 + suerte) - 0.5) * 2.0;
    float raya = 1.0 - smoothstep(0.8, 2.4, junta), veta = texture(grano, vec2(x * 0.42 + suerte, fondo * 0.23 + suerte)).b, nube = texture(grano, vec2(x * 0.05, fondo * 0.18)).g;
    raya = max(raya, 1.0 - smoothstep(0.0, 0.016, corte));
    vec3 color = mix(vec3(0.080, 0.043, 0.024), vec3(0.190, 0.112, 0.062), veta) * (0.45 + 0.35 * suerte + 0.75 * nube) * (1.0 - 0.8 * raya);
    vec3 mira = normalize(vec3((f - 0.5) * 0.10 + 0.22 * (veta - 0.5), -0.66, 0.62));
    return Punto(color, mira, 0.44 + 0.16 * nube, 0.0, 0.0, 40.0 + 90.0 * t, 0.40 + 0.60 * smoothstep(0.0, 0.16, t));
}

Punto telon(vec2 p, float dentro)
{
    float e = 1.8, h = tela(p);
    vec2 baja = vec2(tela(p + vec2(e, 0.0)) - tela(p - vec2(e, 0.0)), tela(p + vec2(0.0, e)) - tela(p - vec2(0.0, e))) / (2.0 * e);
    vec3 g = texture(grano, p / 256.0).rgb;
    float peinado = texture(grano, p / vec2(900.0, 1300.0)).g;                 // hacia dónde quedó el pelo
    baja += (g.r - 0.5) * vec2(0.34, 0.22) + (peinado - 0.5) * vec2(0.45, 0.55);
    baja.x -= 1.5 * smoothstep(13.0, 0.0, dentro);                             // la orilla da la vuelta
    Punto q = Punto(vec3(0.023, 0.009, 0.056) * (0.75 + 0.5 * g.r), normalize(vec3(-baja, 1.0)), 0.0, 0.0, 1.0, h, 0.34 + 0.66 * smoothstep(2.0, 30.0, h));
    // El galón dorado y sus flecos.
    float sube = piso + 5.0 - p.y + 2.0 * sin(p.x * 0.043);
    if (sube < 62.0) {
        float hilo = p.x + 1.8 * sin(p.y * 0.16 + p.x * 0.31), cabo = abs(fract(hilo / 4.6) - 0.5) * 2.0, suerte = al_azar(vec2(floor(hilo / 4.6), 1.0));
        if (sube < 40.0 - 0.0) {
            q.color = mix(vec3(0.225, 0.125, 0.034), vec3(0.52, 0.35, 0.125), suerte) * (0.35 + 0.65 * (1.0 - cabo * cabo));
            q.mira = normalize(q.mira + vec3((fract(hilo / 4.6) - 0.5) * 1.7, 0.0, 0.0));
        } else {
            float trenza = abs(fract((p.x + abs(sube - 51.0) * 1.0) / 13.0) - 0.5) * 2.0;
            q.color = vec3(0.50, 0.33, 0.115) * (0.45 + 0.7 * trenza);
            q.mira = normalize(q.mira + vec3((trenza - 0.5) * 0.9, (sube - 51.0) / -15.0, 0.0));
        }
        q.brillo = 0.52;
        q.pelusa = 0.0;
        q.metal = 0.55;
        q.hueco *= smoothstep(-3.0, 8.0, sube);
    }
    return q;
}

// ── La luz ───────────────────────────────────────────────────────────────────
vec3 alumbra(Punto q, vec2 p, vec3 luz, vec3 color)
{
    vec3 l = normalize(luz - vec3(p, q.z)), v = normalize(vec3((medida * 0.5 - p) * 0.5, 1500.0)), h = normalize(l + v);
    float nl = dot(q.mira, l), nh = max(dot(q.mira, h), 0.0), nv = max(dot(q.mira, v), 0.04), cara = max(nl, 0.0);
    float a = mix(0.62, 0.16, q.brillo);
    a *= a;
    float k = nh * nh * (a * a - 1.0) + 1.0, d = min(a * a / (PI * k * k), 28.0);
    vec3 espejo = mix(vec3(0.045), q.color, q.metal);
    vec3 sale = q.color * (1.0 - 0.78 * q.metal) * cara + espejo * d * cara * 0.42;
    // El terciopelo casi no brilla de frente: lo hace de canto, donde se dobla.
    float canto = sqrt(max(1.0 - nh * nh, 0.0)), medio = clamp(nl * 0.75 + 0.25, 0.0, 1.0);
    sale += q.pelusa * vec3(0.128, 0.066, 0.300) * (0.60 * canto * canto * canto + 0.62 * pow(1.0 - nv, 2.0)) * medio;
    return sale * color;
}

void main()
{
    vec2 p = qt_TexCoord0 * medida;
    float azar = al_azar(p + fract(tiempo));
    // Cuánta luz llega aquí. Casi todo está a oscuras, y a oscuras no hay nada que calcular.
    float mio = alcance(distance(p, farol.xy), farol.w) * tinte.a;
    float rojo = salida.w * exp(-pow(length(max(abs(p - salida.xy) - vec2(salida.z, 30.0), 0.0)) / 190.0, 1.2));
    float rendija = ojal.w * exp(-distance(p, ojal.xy) / (ojal.z * 1.5));
    float va = pulso.w * alcance(distance(p, pulso.xy), pulso.z);
    vec4 aparta = vec4(distance(p, vec2(ojosx, ojosy.x)), distance(p, vec2(ojosx, ojosy.y)), distance(p, vec2(ojosx, ojosy.z)), distance(p, vec2(ojosx, ojosy.w)));
    vec4 cuanto = ojos * exp(-aparta * aparta / 3400.0);
    float entra = dot(cuanto, vec4(1.0));
    float reflejo = p.y > piso ? salida.w * exp(-pow((p.x - centro.x) / 150.0, 2.0)) * smoothstep(medida.y + 60.0, piso - 20.0, p.y) : 0.0;
    vec4 cosa = texture(lienzo, qt_TexCoord0), dice = texture(relieve, qt_TexCoord0);
    vec2 g = (p - sudo.xy) / sudo.zw + 0.5;
    float enfrente = 0.0;
    if (presencia > 0.01 && abs(g.x - 0.5) < 0.5 && abs(g.y - 0.5) < 0.5) {
        vec4 c = texture(espectro, g) * presencia;
        enfrente = c.a;
        cosa = c + cosa * (1.0 - c.a);
        dice = texture(espectroR, g) * presencia + dice * (1.0 - c.a);
    }
    float total = mio + rojo + rendija + va + entra + reflejo + foco.w;
    if (total < 0.0005) {
        fragColor = vec4(vec3(0.012, 0.009, 0.024) + cosa.rgb * 0.022, 1.0) * qt_Opacity;
        return;
    }

    float orilla = ala + 9.0 * sin(p.y * 0.0062 + 0.8 + tiempo * 0.17) + 4.0 * sin(p.y * 0.017 - tiempo * 0.11), dentro = orilla - p.x;
    bool es_telon = dentro > 0.0 && p.y < piso + 5.0 + 2.0 * sin(p.x * 0.043);
    Punto q;
    if (es_telon) {
        q = telon(p, dentro);
    } else if (p.y > piso) {
        q = tablado(p);
    } else {
        q = muro(p);
        q.hueco *= 0.30 + 0.70 * smoothstep(0.0, 70.0, -dentro);
    }

    // Lo que hay encima.
    if (cosa.a > 0.004) {
        vec3 suyo = cosa.rgb / cosa.a;
        q.color = mix(q.color, suyo * suyo * (0.25 + 0.75 * suyo), cosa.a);
    }
    if (dice.a > 0.004) {
        vec3 r = dice.rgb / dice.a;
        vec2 xy = (r.xy * 2.0 - 1.0) * vec2(1.0, -1.0);
        vec3 mira = vec3(xy, sqrt(max(1.0 - dot(xy, xy), 0.02)));
        float metal = smoothstep(0.49, 0.53, r.z);
        // Lo bordado sigue los pliegues; lo demás está enfrente.
        float firme = es_telon && metal < 0.5 && r.z < 0.47 && r.z > 0.33 ? 0.55 : 1.0;
        q.mira = normalize(mix(q.mira, mira + vec3(q.mira.xy * (1.0 - firme) * 1.4, 0.0), dice.a));
        q.brillo = mix(q.brillo, metal > 0.5 ? r.z * 2.0 - 1.0 : r.z * 2.0, dice.a);
        q.metal = mix(q.metal, metal, dice.a);
        q.pelusa *= 1.0 - dice.a;
        q.hueco = mix(q.hueco, mix(q.hueco, 1.0, firme), dice.a);
        q.z = mix(q.z, max(q.z, 26.0), dice.a);
    }

    // La pizarra, de cerca, ya no está contra el muro: le da la luz pareja, y lo de atrás queda en penumbra.
    vec2 b = abs(p - pizarra.xy) - pizarra.zw;
    float orillas = length(max(b, 0.0)) + min(max(b.x, b.y), 0.0), encima = cerca * step(orillas, 0.0) * dice.a * (1.0 - enfrente);
    rendija *= 1.0 - encima;
    va *= 1.0 - encima;
    cuanto *= 1.0 - encima;
    q.hueco = mix(q.hueco, 1.0, encima) * (1.0 - 0.62 * cerca * (1.0 - encima) * exp(-max(orillas, 0.0) / 46.0));

    vec3 sale = vec3(0.0);
    // La sombra de Sudo en lo que tiene detrás: más grande y más borrosa mientras más de lado le da la luz.
    vec2 s = (mix(farol.xy, p, 1.0 - 62.0 / farol.z) - sudo.xy) / sudo.zw + 0.5;
    float sombra = presencia * (1.0 - enfrente) * textureLod(espectro, clamp(s, 0.0, 1.0), 2.6).a * step(abs(s.x - 0.5), 0.5) * step(abs(s.y - 0.5), 0.5);
    if (mio > 0.002) {
        vec3 luz = farol.xyz;
        float llega = es_telon && dice.a < 0.5 ? mix(0.10, 1.0, tapa(p, q.z, luz, azar)) : 1.0;
        if (!es_telon && p.y < piso) {
            // El telón también le hace sombra al muro.
            llega *= mix(smoothstep(orilla - 10.0, orilla + 46.0, mix(p.x, luz.x, 58.0 / luz.z)), 1.0, encima);
        }
        sale += alumbra(q, p, luz, tinte.rgb * mio * 4.6) * llega * (1.0 - 0.86 * sombra);
    }
    if (foco.w > 0.002) {
        vec3 luz = foco.xyz;
        float d = distance(vec3(p, 0.0), luz), llega = es_telon && dice.a < 0.5 ? mix(0.22, 1.0, tapa(p, q.z, luz, azar)) : 1.0;
        sale += alumbra(q, p, luz, vec3(1.0, 0.660, 0.360) * foco.w * (3.0 / (1.0 + d * d / 430000.0))) * llega;
        sale += q.color * vec3(0.52, 0.42, 0.56) * foco.w;                     // lo que rebota por todo el foro
    }
    if (rojo > 0.002) {
        sale += alumbra(q, p, vec3(salida.xy, 120.0), vec3(1.0, 0.055, 0.040) * rojo * 1.45);
    }
    if (reflejo > 0.002) {
        sale += vec3(0.95, 0.050, 0.040) * reflejo * (0.030 + 0.25 * q.color.r) * q.hueco;
    }
    if (rendija > 0.002) {
        sale += alumbra(q, p, vec3(ojal.xy, 90.0), vec3(1.0, 0.74, 0.44) * rendija * 1.5);
    }
    if (va > 0.002) {
        sale += alumbra(q, p, vec3(pulso.xy, 70.0), vec3(0.72, 0.66, 1.0) * va * 2.4);
    }
    if (entra > 0.002) {
        for (int i = 0; i < 4; ++i) {
            sale += alumbra(q, p, vec3(ojosx, ojosy[i], 44.0), vec3(1.0, 0.80, 0.52) * cuanto[i] * 0.55);
        }
    }
    sale *= q.hueco;
    // El polvo del aire se ve donde pasa la luz.
    vec2 deriva = vec2(tiempo * 5.0 + 9.0 * sin(tiempo * 0.3), -tiempo * 3.4);
    float mota = smoothstep(0.905, 0.985, texture(grano, (p + deriva) / 610.0).r) + 0.7 * smoothstep(0.915, 0.99, texture(grano, (p * 0.83 - deriva * 0.6) / 470.0 + 0.4).r);
    sale += tinte.rgb * mio * mio * (0.0085 + 0.075 * mota) + vec3(1.0, 0.66, 0.36) * foco.w * (0.0042 + 0.020 * mota);

    sale = max(sale, vec3(0.0)) * smoothstep(0.0005, 0.008, total);
    sale = clamp(sale * (2.51 * sale + 0.03) / (sale * (2.43 * sale + 0.59) + 0.14), 0.0, 1.0);
    fragColor = vec4(pow(sale, vec3(1.0 / 2.2)) + vec3(0.012, 0.009, 0.024) + (azar - 0.5) / 255.0, 1.0) * qt_Opacity;
}
