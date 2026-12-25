/*
    La grabadora de cinta: la cinta se pasa de un carrete al otro en hora y media, el contador da la hora y las
    agujas se mueven con lo que suena en la computadora; si no suena nada, con un vals que solo ella oye. Ver
    assets/fondos/cinta.frag, cinta.py y modelos/grabadora.py.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import ".."

Escena {
    id: escena

    function va(a, b, x) {
        const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
        return t * t * (3 - 2 * t);
    }

    // ── La luz del cuarto ──
    readonly property real h: ((hora % 24) + 24) % 24
    readonly property real claro: va(5.7, 8.2, h) * (1 - va(17.4, 19.9, h))
    readonly property vector4d luzCuarto: {
        const t = 1 - va(0.25, 0.95, claro), c = [1, 0.985 - 0.20 * t, 0.965 - 0.38 * t], n = [0.050, 0.066, 0.104];
        return Qt.vector4d(c[0] * claro + n[0], c[1] * claro + n[1], c[2] * claro + n[2], 1);
    }

    // ── La cinta ── De 35 milésimas de milímetro: por cada vuelta, el rollo engorda eso.
    readonly property real nucleo: 0.0285
    readonly property real lleno: 0.0840
    readonly property real grueso: 0.000035
    readonly property real paso: 0.095                                              // metros por segundo
    readonly property real cabe: lleno * lleno - nucleo * nucleo
    readonly property real dura: 0.88 * cabe * Math.PI / (paso * grueso)            // hora y media de un lado al otro, y de regreso
    readonly property real pasada: {
        const t = ((reloj / dura + 0.34) % 2 + 2) % 2;
        return 0.06 + 0.88 * (t < 1 ? t : 2 - t);
    }
    readonly property real rolloI: Math.sqrt(nucleo * nucleo + cabe * (1 - pasada))
    readonly property real rolloD: Math.sqrt(nucleo * nucleo + cabe * pasada)
    function vuelta(r) {
        return (r - nucleo) / grueso % 1 * 2 * Math.PI;
    }

    // De la orilla del rollo a la garganta de su guía: la recta que toca a los dos por fuera.
    function tramo(lado, r) {
        const ax = 0.1120 * lado, ay = 0.0640, dx = 0.2060 * lado - ax, dy = -0.0300 - ay, d = Math.hypot(dx, dy), g = 0.0062;
        const c = (r - g) / d, s = Math.sqrt(1 - c * c) * lado, ex = dx / d, ey = dy / d;
        const nx = c * ex - s * ey, ny = c * ey + s * ex;
        return Qt.vector4d(ax + nx * r, ay + ny * r, 0.2060 * lado + nx * g, -0.0300 + ny * g);
    }

    // ── La hora ── Cada rueda rueda cuando le toca.
    readonly property int minuto: Math.floor(((horaReal % 24) + 24) % 24 * 60 + 0.01)
    property int antes: -1
    property int ahora: -1
    property real rueda: 1
    function cifras(m) {
        const hh = Math.floor(m / 60), mm = m % 60;
        return Qt.vector4d(Math.floor(hh / 10), hh % 10, Math.floor(mm / 10), mm % 10);
    }
    onMinutoChanged: {
        antes = ahora < 0 ? minuto : ahora;
        ahora = minuto;
        if (vivo && antes !== ahora)
            daVuelta.restart();
        else
            rueda = 1;
    }
    NumberAnimation {
        id: daVuelta
        target: escena
        property: "rueda"
        from: 0
        to: 1
        duration: 850
        easing.type: Easing.InOutBack
        easing.overshoot: 0.9
    }

    // ── Las agujas ── 0 es el tope de la izquierda; 0.825, el cero.
    function enEscala(fuerza) {
        return Math.min(1.02, 0.825 * Math.pow(Math.max(0, fuerza), 0.92));
    }
    // El vals que solo ella oye: un bajo y dos acordes por compás, y una melodía que entra y sale.
    function vals(t, oido) {
        const negra = 60 / 84;
        let f = 0;
        for (let k = 0; k < 4; ++k) {
            const n = Math.floor(t / negra) - k, u = t - n * negra, i = ((n % 3) + 3) % 3, compas = Math.floor(n / 3);
            const golpe = (i === 0 ? 0.60 : 0.34) * (0.82 + 0.18 * Math.sin(compas * 1.7 + oido * 2.1));
            f += golpe * (1 - Math.exp(-u / 0.11)) * Math.exp(-u / (i === 0 ? 0.62 : 0.34));
        }
        const canta = 0.5 + 0.5 * Math.sin(t * 0.13 + oido * 0.4);
        return f * 0.86 + 0.24 * canta * (0.6 + 0.4 * Math.sin(t * 2.2 + 1.3 * Math.sin(t * 0.7) + oido * 0.9));
    }
    property real agujaI: enEscala(vals(reloj, 0))
    property real agujaD: enEscala(vals(reloj, 1))

    // Lo que de verdad suena: solo en el escritorio, y solo mientras se mueve.
    Loader {
        id: oreja
        active: escena.enVivo && escena.vivo
        source: "Suena.qml"
    }
    readonly property bool suena: oreja.status === Loader.Ready && oreja.item.suena
    property real cuantoSuena: suena ? 1 : 0
    Behavior on cuantoSuena {
        NumberAnimation { duration: 700 }
    }
    property real verdadI: 0
    property real verdadD: 0
    property real relojAntes: 0
    onRelojChanged: {
        const dt = Math.max(0, Math.min(0.2, reloj - relojAntes));
        relojAntes = reloj;
        if (cuantoSuena > 0) {
            const n = suena ? oreja.item.nivel / 0.70 : 0;
            verdadI += (n - verdadI) * (1 - Math.exp(-dt / 0.13));                   // tardan como las de verdad
            verdadD += (n * (0.94 + 0.06 * Math.sin(reloj * 1.9)) - verdadD) * (1 - Math.exp(-dt / 0.15));
        }
    }

    component Foto: Image {
        smooth: true
        mipmap: true
        visible: false
    }
    Foto { id: elTablero; source: Qt.resolvedUrl("../../images/cinta/tablero.webp") }
    Foto { id: elVacio; source: Qt.resolvedUrl("../../images/cinta/vacio.webp") }
    Foto { id: elLleno; source: Qt.resolvedUrl("../../images/cinta/lleno.webp") }
    Foto { id: losFocos; source: Qt.resolvedUrl("../../images/cinta/focos.webp") }
    Foto { id: losNumeros; source: Qt.resolvedUrl("../../images/cinta/numeros.webp") }
    Foto { id: laEtiqueta; source: Qt.resolvedUrl("../../images/cinta/etiqueta.webp") }

    Revelado {
        anchors.fill: parent
        puntos: escena.puntos
        exposicion: 1.15 + 0.35 * (1 - escena.claro)
        resplandor: 0.14 + 0.16 * (1 - escena.claro)
        viveza: 1.03
        gama: 1.90
        conserva: 0.40

        ShaderEffect {
            readonly property vector4d van: escena.cifras(Math.max(0, escena.antes))
            readonly property vector4d llegan: escena.cifras(Math.max(0, escena.ahora))
            property real foquitos: 1
            property vector2d lienzo: Qt.vector2d(width, height)
            property vector4d cuarto: escena.luzCuarto
            property vector4d giran: Qt.vector4d(escena.vuelta(escena.rolloI), -escena.vuelta(escena.rolloD), escena.rolloI, escena.rolloD)
            property vector4d agujas: Qt.vector4d(escena.agujaI * (1 - escena.cuantoSuena) + escena.enEscala(escena.verdadI) * escena.cuantoSuena,
                                                  escena.agujaD * (1 - escena.cuantoSuena) + escena.enEscala(escena.verdadD) * escena.cuantoSuena,
                                                  0.62 + 0.38 * Math.sin(escena.reloj * 1.25), escena.pasada * escena.dura * escena.paso / 0.0118 % (2 * Math.PI))
            property vector4d cifras: van
            property vector4d siguen: llegan
            property vector4d ruedan: Qt.vector4d(van.x !== llegan.x ? escena.rueda : 0, van.y !== llegan.y ? escena.rueda : 0, van.z !== llegan.z ? escena.rueda : 0, van.w !== llegan.w ? escena.rueda : 0)
            property vector4d tramoI: escena.tramo(-1, escena.rolloI)
            property vector4d tramoD: escena.tramo(1, escena.rolloD)
            property var tablero: elTablero
            property var vacio: elVacio
            property var lleno: elLleno
            property var focos: losFocos
            property var numeros: losNumeros
            property var etiqueta: laEtiqueta
            anchors.fill: parent
            blending: false
            fragmentShader: Qt.resolvedUrl("../../sombras/cinta.frag.qsb")
        }
    }
}
