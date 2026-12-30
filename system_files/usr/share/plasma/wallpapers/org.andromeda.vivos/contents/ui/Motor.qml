/*
    El motor de los fondos vivos: pone la escena, le da cuerda y la deja descansar.

    El reloj se detiene cuando una ventana maximizada o un juego tapa el escritorio, con batería baja, con
    el Modo Estudio encendido o si el escritorio se dibuja sin aceleración gráfica (máquinas virtuales).
    Las escenas hechas de luz necesitan tarjeta gráfica: sin ella, o mientras se sabe si hay, se ve su foto.
    Si la tarjeta no alcanza a moverla parejo, la escena baja sola su nitidez.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Window
import "fondos.js" as Fondos

Item {
    id: motor

    property string cual: "galaxia"
    property bool animacion: true
    property bool siguePuntero: true
    property bool fugaces: true
    property bool cambiaConLaHora: true
    property bool pausarTapado: true
    property bool pausarConBateria: true
    property bool pausarSinAceleracion: true
    property bool pausarEnEstudio: true
    property bool enGaleria: false            // en la galería: sin vigías, y no toca nada de la ventana

    readonly property var este: Fondos.buscar(cual) || Fondos.todos[0]
    readonly property color acento: este.acento

    readonly property bool sabe: aceleracion.status === Loader.Error || aceleracion.status === Loader.Ready && (aceleracion.item.contesto !== false)
    readonly property bool sinTarjeta: aceleracion.status === Loader.Ready && aceleracion.item.sinAceleracion
    readonly property bool trabajo: estudio.status === Loader.Ready && estudio.item.trabajo
    readonly property bool anima: animacion && !trabajo && !(pausarSinAceleracion && sinTarjeta)
    readonly property bool quieto: !anima
        || pausarTapado && vigia.status === Loader.Ready && vigia.item.tapado
        || pausarConBateria && bateria.status === Loader.Ready && bateria.item.baja
        || pausarEnEstudio && estudio.status === Loader.Ready && estudio.item.encendido
    // Con batería se mueve un poco menos fino.
    readonly property bool ahorra: bateria.status === Loader.Ready && bateria.item.desconectada
    readonly property bool sigue: siguePuntero && !trabajo && !enGaleria && !(pausarSinAceleracion && sinTarjeta)
    // Una escena de luz solo se arma si hay con qué dibujarla.
    readonly property bool conFoto: este.luz && (trabajo || !sabe || pausarSinAceleracion && sinTarjeta)

    property real reloj: 20
    property real px: 0
    property real py: 0
    property real hora: 12
    property real noche: 0
    property real horaReal: 12              // para los fondos que traen un reloj: siempre la de verdad
    // Lo más fino a lo que se dibuja lo hecho de luz, y lo menos. Sin tarjeta gráfica (si pidieron que se mueva
    // de todos modos) lo dibuja el procesador: con menos puntos y más despacio.
    readonly property real tope: sinTarjeta ? 0.42 : ahorra ? 0.8 : 1
    readonly property real piso: sinTarjeta ? 0.24 : 0.45
    readonly property int ritmo: Math.min(este.ritmo, sinTarjeta && este.luz ? 12 : ahorra ? 20 : 60)
    property real cede: 1                   // baja si la tarjeta no alcanza

    clip: true

    function mirarHora() {
        const d = new Date();
        hora = d.getHours() + d.getMinutes() / 60;
        // 0 de día, 1 de noche; sube entre las 6 y las 9 de la tarde y baja entre las 6 y las 8 de la mañana.
        noche = !cambiaConLaHora ? 0 : hora >= 12 ? Math.min(1, Math.max(0, (hora - 18) / 3)) : 1 - Math.min(1, Math.max(0, (hora - 6) / 2));
    }

    Rectangle {
        anchors.fill: parent
        color: Qt.darker(motor.acento, 6)
    }

    Image {
        id: foto
        anchors.fill: parent
        visible: motor.este.luz && viva.opacity < 1
        source: visible ? Qt.resolvedUrl("../images/fijos/" + motor.este.id + ".jpg") : ""
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }

    Loader {
        id: viva
        anchors.fill: parent
        active: !motor.conFoto
        asynchronous: true
        source: "escenas/" + motor.este.escena + ".qml"
        opacity: status === Loader.Ready ? 1 : 0
        Behavior on opacity {
            enabled: motor.este.luz && !motor.trabajo
            NumberAnimation { duration: 900; easing.type: Easing.InOutQuad }
        }

        Binding { target: viva.item; property: "variante"; value: motor.este.variante; when: viva.item }
        Binding { target: viva.item; property: "reloj"; value: motor.reloj; when: viva.item }
        Binding { target: viva.item; property: "vivo"; value: !motor.quieto; when: viva.item }
        Binding { target: viva.item; property: "anima"; value: motor.anima; when: viva.item }
        Binding { target: viva.item; property: "px"; value: motor.px; when: viva.item }
        Binding { target: viva.item; property: "py"; value: motor.py; when: viva.item }
        Binding { target: viva.item; property: "hora"; value: motor.hora; when: viva.item }
        Binding { target: viva.item; property: "noche"; value: motor.noche; when: viva.item }
        Binding { target: viva.item; property: "horaReal"; value: motor.horaReal; when: viva.item }
        Binding { target: viva.item; property: "enVivo"; value: !motor.enGaleria; when: viva.item }
        Binding { target: viva.item; property: "fugaces"; value: motor.fugaces; when: viva.item }
        Binding { target: viva.item; property: "nitidez"; value: Math.max(motor.piso, motor.tope * motor.cede); when: viva.item }
    }

    onCualChanged: cede = 1

    Timer {
        property real antes: 0
        property real tarde: 0          // cuánto lleva sin alcanzar el paso
        interval: Math.round(1000 / motor.ritmo)
        repeat: true
        running: !motor.quieto
        onRunningChanged: antes = 0
        onTriggered: {
            const ahora = Date.now(), dt = antes ? (ahora - antes) / 1000 : interval / 1000;
            antes = ahora;
            motor.reloj += Math.min(0.12, dt);
            if (!motor.este.luz || dt > 2) {
                return;                 // un tropezón al abrir algo no cuenta
            }
            tarde = Math.max(0, tarde + (dt > interval * 0.0017 ? dt : -dt * 1.5));
            if (tarde > 3 && motor.tope * motor.cede > motor.piso) {
                motor.cede *= 0.78;
                tarde = 0;
            }
        }
    }

    Timer {
        interval: 60000
        repeat: true
        running: motor.cambiaConLaHora
        triggeredOnStart: true
        onTriggered: motor.mirarHora()
    }

    // En punto de cada minuto, también cuando el fondo descansa: un reloj parado no sirve.
    Timer {
        interval: 60000
        repeat: true
        running: true
        triggeredOnStart: true
        onTriggered: {
            const d = new Date();
            motor.horaReal = d.getHours() + d.getMinutes() / 60 + d.getSeconds() / 3600 + d.getMilliseconds() / 3600000;
            interval = 60040 - d.getSeconds() * 1000 - d.getMilliseconds();
        }
    }

    // La zona de íconos está encima de este fondo y se queda con el puntero. Una hoja invisible
    // hasta arriba de la ventana lo ve pasar sin quitárselo a nadie, ni sus clics.
    Item {
        parent: motor.Window.window ? motor.Window.window.contentItem : motor
        anchors.fill: parent
        z: 1000

        HoverHandler {
            enabled: motor.sigue
            onPointChanged: {
                if (hovered && motor.width > 0 && motor.height > 0) {
                    motor.px = Math.max(-1, Math.min(1, point.position.x / motor.width * 2 - 1));
                    motor.py = Math.max(-1, Math.min(1, point.position.y / motor.height * 2 - 1));
                }
            }
        }
    }

    Behavior on px {
        enabled: motor.sigue
        SmoothedAnimation { duration: 1100; velocity: -1; easing.type: Easing.OutQuad }
    }
    Behavior on py {
        enabled: motor.sigue
        SmoothedAnimation { duration: 1100; velocity: -1; easing.type: Easing.OutQuad }
    }

    // Los vigías son los del fondo de la galaxia. Si alguno no carga, el fondo sigue funcionando.
    Loader {
        id: aceleracion
        source: Qt.resolvedUrl("../../../org.andromeda.cosmos/contents/ui/Aceleracion.qml")
    }
    Loader {
        id: vigia
        active: motor.pausarTapado && !motor.enGaleria
        source: Qt.resolvedUrl("../../../org.andromeda.cosmos/contents/ui/Vigia.qml")
    }
    Loader {
        id: bateria
        active: motor.pausarConBateria && !motor.enGaleria
        source: Qt.resolvedUrl("../../../org.andromeda.cosmos/contents/ui/Bateria.qml")
    }
    Loader {
        id: estudio
        active: !motor.enGaleria
        source: Qt.resolvedUrl("../../../org.andromeda.cosmos/contents/ui/Estudio.qml")
    }

    // Los nombres de tus archivos, con la letra del tema.
    Loader {
        active: !motor.enGaleria
        source: Qt.resolvedUrl("../../../org.andromeda.cosmos/contents/ui/Letra.qml")
    }
}
