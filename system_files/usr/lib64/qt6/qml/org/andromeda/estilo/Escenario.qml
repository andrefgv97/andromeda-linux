/*
    El escenario de las ventanas propias de Andromeda (Ecos, Cabinas y Cuarentena): el cielo
    y la galaxia de Despegue detrás, el tamaño ideal al abrirse y Esc para cerrar. Lo que se
    pone adentro ocupa toda la ventana.

    También avisa con qué se abrió: andromeda-ventana deja un argumento (una carpeta, un
    archivo) en la sesión, y «argumento» suena al abrirse y cada vez que llega otro.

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
    property real cuando: 0
    default property alias contenido: sala.data
    // Sin animaciones que se repiten: con las de Plasma apagadas o dibujando sin tarjeta gráfica.
    readonly property bool calma: Kirigami.Units.longDuration < 1 || GraphicsInfo.api === GraphicsInfo.Software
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

    Item {
        id: sala
        anchors.fill: parent
    }

    Ordenes { id: ordenes }

    function mirar() {
        ordenes.correr("cat \"${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/andromeda/ventana-" + nombre + ".json\" 2>/dev/null", (salida) => {
            try {
                const datos = JSON.parse(salida);
                if (datos.cuando > escenario.cuando) {
                    const primera = escenario.cuando === 0;
                    escenario.cuando = datos.cuando;
                    if (datos.argumento !== "" && (!primera || Date.now() / 1000 - datos.cuando < 30)) {
                        escenario.argumento(datos.argumento);
                    }
                }
            } catch (e) {
                // Se abrió sin argumento.
            }
        });
    }

    Timer {
        interval: 1200
        repeat: true
        triggeredOnStart: true
        running: escenario.nombre !== ""
        onTriggered: escenario.mirar()
    }

    // plasmawindowed abre la ventana del tamaño mínimo; si cabe, se agranda al ideal.
    // Después recuerda el tamaño que le dejes.
    Timer {
        interval: 60
        running: true
        onTriggered: {
            const w = escenario.Window.window;
            escenario.ventanaQt = w;
            if (w && w.width < escenario.anchoIdeal && Screen.desktopAvailableWidth >= escenario.anchoIdeal + 100
                    && Screen.desktopAvailableHeight >= escenario.altoIdeal + 100) {
                w.width = escenario.anchoIdeal;
                w.height = escenario.altoIdeal;
            }
        }
    }
}
