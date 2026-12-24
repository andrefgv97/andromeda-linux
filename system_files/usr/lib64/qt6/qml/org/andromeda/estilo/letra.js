.pragma library
/*
    La letra nueva para lo que ya estaba dibujado (ver Letra.qml).

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

// Recorre las piezas que cuelgan de `raiz` y les pone la letra nueva a las que llevan una de las de antes.
// Devuelve a cuántas. A las que escogieron otra a propósito no las toca.
function poner(raiz, antes, nueva) {
    const pila = [raiz], vistas = new Set();
    let cuantas = 0;
    while (pila.length > 0 && vistas.size < 30000) {
        const pieza = pila.pop();
        if (!pieza || vistas.has(pieza)) {
            continue;
        }
        vistas.add(pieza);
        if (pieza.font && antes.indexOf(pieza.font.family) >= 0) {
            try {
                pieza.font.family = nueva;
                ++cuantas;
            } catch (e) {
                // Es de solo lectura: la toma de otra.
            }
        }
        for (let i = 0; pieza.children && i < pieza.children.length; ++i) {
            pila.push(pieza.children[i]);
        }
        // Lo que abre un widget de la barra vive en otra ventana.
        pila.push(pieza.fullRepresentationItem, pieza.compactRepresentationItem);
    }
    return cuantas;
}
