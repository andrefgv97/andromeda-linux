/*
    El escenario de las ventanas propias de Andromeda (Ecos, Cabinas, Cuarentena…): el cielo
    y la galaxia de Despegue detrás, el tamaño ideal al abrirse y Esc para cerrar. Lo que se
    pone adentro ocupa toda la ventana.

    También avisa con qué se abrió (ver Llamada.qml): «argumento» suena al abrirse y cada vez
    que llega otra carpeta u otro archivo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.kirigami as Kirigami
import "file:///usr/share/plasma/plasmoids/org.andromeda.despegue/contents/ui" as Despegue

Item {
    id: escenario

    property string nombre: ""
    property int anchoIdeal: 1080
    property int altoIdeal: 700
    property bool conCielo: true                 // las que traen su propio fondo lo apagan
    default property alias contenido: sala.data
    // Sin animaciones que se repiten: con las animaciones de Plasma apagadas o donde el procesador
    // dibuja todo (una máquina virtual sin aceleración gráfica).
    readonly property bool calma: Kirigami.Units.longDuration < 1 || GraphicsInfo.api === GraphicsInfo.Software || sinAceleracion
    property bool sinAceleracion: false
    property var ventanaQt: null

    signal argumento(string valor)

    function cerrar() {
        if (ventanaQt) {
            ventanaQt.close();
        } else {
            Qt.quit();
        }
    }

    Layout.preferredWidth: anchoIdeal
    Layout.preferredHeight: altoIdeal
    Layout.minimumWidth: 940
    Layout.minimumHeight: 620
    focus: true
    clip: true

    Keys.onEscapePressed: cerrar()

    Loader {
        anchors.fill: parent
        active: escenario.conCielo
        sourceComponent: Item {
            Despegue.Fondo {
                anchors.fill: parent
                quieto: escenario.calma
                recorrido: 1
            }

            // Un velo más: aquí el cielo es el fondo del trabajo, no el protagonista.
            Rectangle {
                anchors.fill: parent
                color: Qt.rgba(0.03, 0.025, 0.09, 0.34)
            }
        }
    }

    Item {
        id: sala
        anchors.fill: parent
    }

    Ordenes {
        id: ordenes
        Component.onCompleted: correr("/usr/libexec/andromeda-aceleracion-grafica", (salida) => { escenario.sinAceleracion = salida === "no"; })
    }

    Llamada {
        nombre: escenario.nombre
        ventana: escenario.ventanaQt
        onArgumento: (valor) => escenario.argumento(valor)
    }

    // plasmawindowed abre la ventana del tamaño mínimo; si cabe, se agranda al ideal.
    // Después recuerda el tamaño que le dejes. En un equipo ocupado, Plasma la acomoda tarde y
    // le devuelve el mínimo: por eso se pide unas cuantas veces.
    Timer {
        property int veces: 0
        interval: 60 + 240 * veces
        repeat: veces < 4
        running: true
        onTriggered: {
            const w = escenario.Window.window;
            escenario.ventanaQt = w;
            veces += 1;
            if (w && w.width <= Math.max(escenario.Layout.minimumWidth, w.minimumWidth) + 1 && w.width < escenario.anchoIdeal
                    && Screen.desktopAvailableWidth >= escenario.anchoIdeal + 100 && Screen.desktopAvailableHeight >= escenario.altoIdeal + 100) {
                w.width = escenario.anchoIdeal;
                w.height = escenario.altoIdeal;
            }
        }
    }
}
