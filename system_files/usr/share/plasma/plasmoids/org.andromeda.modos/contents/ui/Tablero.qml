/*
    El tablero entero: 960 × 524. Lo quieto es una sola imagen (assets/modos/generar.py) y encima va, en su lugar, lo que
    se mueve o se enciende. Se agranda o se achica completo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

FocusScope {
    id: tablero

    property string modo: "normal"
    property bool esperando: false
    property var luces: []
    property var lectura: null
    property var cuentas: null
    property string titulo: ""
    property string texto: ""
    property var botones: []
    property bool abierta: false
    property bool calma: false
    property bool aLaVista: true

    signal elegir(string modo)
    signal pulsado(string clave)
    signal cerrarGuantera()
    property alias cartilla: guantera.cartilla
    property alias consola: panel

    property bool prueba: false                  // la prueba de luces de cada vez que se abre

    width: 960
    height: 524

    function imagen(nombre) {
        return Qt.resolvedUrl("../images/" + nombre + ".png");
    }

    // Como al girar la llave: se encienden todos los testigos y la aguja da su vuelta.
    function arrancar() {
        if (!calma) {
            llave.restart();
        }
    }

    SequentialAnimation {
        id: llave
        PropertyAction { target: tablero; property: "prueba"; value: true }
        NumberAnimation { target: reloj; property: "vuelta"; from: 0; to: 1; duration: 520; easing.type: Easing.InOutQuad }
        PauseAnimation { duration: 90 }
        NumberAnimation { target: reloj; property: "vuelta"; to: 0; duration: 430; easing.type: Easing.InOutQuad }
        PropertyAction { target: reloj; property: "vuelta"; value: -1 }
        PropertyAction { target: tablero; property: "prueba"; value: false }
    }

    onModoChanged: {
        antes.modo = ahora.modo;
        ahora.modo = modo;
        if (!calma) {
            cambiaPaisaje.restart();
            figura.saluda();
        }
    }
    Component.onCompleted: ahora.modo = modo

    // ── Por el parabrisas ──
    Camino { id: antes; anda: false; visible: cambiaPaisaje.running }
    Camino { id: ahora; anda: tablero.aLaVista && !tablero.calma }
    NumberAnimation { id: cambiaPaisaje; target: ahora; property: "opacity"; from: 0; to: 1; duration: 620; easing.type: Easing.InOutQuad }

    Image { anchors.fill: parent; source: tablero.imagen("tablero"); mipmap: true }

    // La luz de afuera, en el lomo del cuero: cambia con el paisaje.
    Image { y: 148; width: 960; height: 64; source: Qt.resolvedUrl("../images/cuero-" + antes.cuero + ".webp"); visible: cambiaPaisaje.running; opacity: 1 - ahora.opacity }
    Image { y: 148; width: 960; height: 64; source: Qt.resolvedUrl("../images/cuero-" + ahora.cuero + ".webp"); opacity: ahora.opacity }

    // ── Sudo, de copiloto ──
    Item {
        id: figura
        x: 830
        y: 159

        property real inclina: 0
        function saluda() {
            bamboleo.restart();
        }

        Image { x: -33; y: -11; width: 66; height: 22; source: tablero.imagen("sudo-base") }
        Item {
            x: -34
            y: -99
            width: 68
            height: 104
            // Va parado en un resorte: se mece con el camino y brinca cuando se gira la perilla.
            transform: Rotation { origin.x: 34; origin.y: 100; angle: figura.inclina + camina.angulo }
            Image { anchors.fill: parent; source: tablero.imagen("sudo"); mipmap: true; antialiasing: true }
            Image { id: parpados; anchors.fill: parent; source: tablero.imagen("sudo-parpadea"); mipmap: true; visible: false }
        }

        SequentialAnimation {
            id: bamboleo
            NumberAnimation { target: figura; property: "inclina"; to: 11; duration: 90; easing.type: Easing.OutQuad }
            NumberAnimation { target: figura; property: "inclina"; to: 0; duration: 1500; easing.type: Easing.OutElastic; easing.amplitude: 1.4; easing.period: 0.22 }
        }
        QtObject {
            id: camina
            property real angulo: 0
            property SequentialAnimation mece: SequentialAnimation {
                running: tablero.aLaVista && !tablero.calma
                loops: Animation.Infinite
                NumberAnimation { target: camina; property: "angulo"; from: -1.1; to: 1.1; duration: 900; easing.type: Easing.InOutSine }
                NumberAnimation { target: camina; property: "angulo"; from: 1.1; to: -1.1; duration: 900; easing.type: Easing.InOutSine }
            }
        }
        Timer {
            interval: 3600
            repeat: true
            running: tablero.aLaVista && !tablero.calma
            onTriggered: {
                parpados.visible = !parpados.visible;
                interval = parpados.visible ? 130 : 2600 + Math.random() * 4200;
            }
        }
    }

    Reloj {
        id: reloj
        x: 36
        y: 256
        modo: ahora.digital ? "ia" : tablero.modo
        lectura: tablero.lectura
        calma: tablero.calma
    }

    // La perilla: su centro cae en (470, 356).
    Perilla {
        id: perilla
        x: 298
        y: 230
        focus: true
        modo: tablero.modo
        esperando: tablero.esperando
        calma: tablero.calma
        onElegir: (cual) => tablero.elegir(cual)
    }

    Testigos {
        x: 313
        y: 432
        luces: tablero.luces
        prueba: tablero.prueba
        calma: tablero.calma
        resumen: {
            // El fusible no le cambia nada al equipo: no se cuenta.
            const si = tablero.luces.filter((l) => l.como === "puesto" && l.clave !== "fusible").length;
            const no = tablero.luces.filter((l) => l.como === "falla").length;
            const fundido = tablero.luces.find((l) => l.como === "fundido");
            if (tablero.esperando) {
                return Estilo.t("Cambiando…", "Switching…");
            }
            if (fundido) {
                return fundido.dice;                  // lo primero que se quiere saber: a dónde se fue el modelo
            }
            if (tablero.modo === "normal") {
                return Estilo.t("Nada cambió: el equipo está como lo dejaste", "Nothing changed: the computer is as you left it");
            }
            const cambio = si === 1 ? Estilo.t("Cambió una cosa", "One thing changed") : Estilo.t("Cambiaron " + si + " cosas", si + " things changed");
            return no ? cambio + (no === 1 ? Estilo.t(" y una no se pudo", " and one could not") : Estilo.t(" y " + no + " no se pudieron", " and " + no + " could not")) : si ? cambio + (si === 1 ? Estilo.t(". Al salir, vuelve", ". It comes back when you leave") : Estilo.t(". Al salir, todo vuelve", ". They all come back when you leave")) : "";
        }
    }

    Consola {
        id: panel
        x: 669
        y: 235
        visible: perfil !== ""
        esperando: tablero.esperando
        onElegir: (cual) => tablero.elegir(cual)
        onPulsado: (clave) => tablero.pulsado(clave)
    }

    Guantera {
        id: guantera
        visible: !panel.visible
        x: 664
        y: 230
        titulo: tablero.titulo
        texto: tablero.texto
        botones: tablero.botones
        cuentas: tablero.cuentas
        abierta: tablero.abierta
        calma: tablero.calma
        onPulsado: (clave) => tablero.pulsado(clave)
        onCerrar: tablero.cerrarGuantera()
    }
}
