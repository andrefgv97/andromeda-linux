// La cámara del tocadiscos, para mover sus piezas en la pantalla de bienvenida sin volver a dibujarlas.
//
// Una pieza plana vista por una cámara se mueve con una matriz de 3 × 3 (una homografía). Aquí todas van
// por renglones, en arreglos de nueve. El modelo mide en unidades; la pantalla, en puntos del lienzo.
//
// SPDX-FileCopyrightText: 2026 Andromeda Linux
// SPDX-License-Identifier: GPL-2.0-or-later
.pragma library

function por(a, b) {
    var c = [];
    for (var i = 0; i < 3; i++)
        for (var j = 0; j < 3; j++)
            c.push(a[3 * i] * b[j] + a[3 * i + 1] * b[3 + j] + a[3 * i + 2] * b[6 + j]);
    return c;
}

function inversa(m) {
    var a = m[4] * m[8] - m[5] * m[7], b = m[5] * m[6] - m[3] * m[8], c = m[3] * m[7] - m[4] * m[6];
    var d = m[0] * a + m[1] * b + m[2] * c;
    return [a / d, (m[2] * m[7] - m[1] * m[8]) / d, (m[1] * m[5] - m[2] * m[4]) / d,
            b / d, (m[0] * m[8] - m[2] * m[6]) / d, (m[2] * m[3] - m[0] * m[5]) / d,
            c / d, (m[1] * m[6] - m[0] * m[7]) / d, (m[0] * m[4] - m[1] * m[3]) / d];
}

// Lo que gira con el brazo a la altura z, girado sobre su pivote y levantado de la punta.
function plano(camara, pivote, z, giro, alza) {
    var c = Math.cos(giro), s = Math.sin(giro), arriba = Math.cos(alza), sube = Math.sin(alza), m = [];
    for (var i = 0; i < 3; i++) {
        var p = camara.slice(4 * i, 4 * i + 4);
        m.push(p[0] * c - p[1] * s, (p[0] * s + p[1] * c) * arriba - p[2] * sube, p[0] * pivote[0] + p[1] * pivote[1] + p[2] * z + p[3]);
    }
    return m;
}

// De donde estaba la pieza a donde le toca, en sus propios puntos (contados desde su esquina).
function mueve(esquina, antes, ahora) {
    return por([1, 0, -esquina[0], 0, 1, -esquina[1], 0, 0, 1], por(por(ahora, inversa(antes)), [1, 0, esquina[0], 0, 1, esquina[1], 0, 0, 1]));
}

// Como la pide Qt.matrix4x4: la misma matriz, dejando quieta la profundidad.
function enCuatro(m) {
    return [m[0], m[1], 0, m[2], m[3], m[4], 0, m[5], 0, 0, 1, 0, m[6], m[7], 0, m[8]];
}
