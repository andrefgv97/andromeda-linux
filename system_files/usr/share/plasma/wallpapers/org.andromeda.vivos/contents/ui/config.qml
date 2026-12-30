/*
    La galería: los fondos de cada tema, primero los del que llevas puesto. Al pasar el puntero, se mueven.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.andromeda.estilo as Andromeda
import "fondos.js" as Fondos

// En los ajustes del escritorio la página entera se desplaza; en las Preferencias del sistema, solo esto. Por eso
// es un Flickable pelón: cuando cabe completo, deja pasar la rueda del ratón a quien lo contiene.
Flickable {
    id: root

    // Los pone el cuadro de ajustes de Plasma.
    property var configDialog
    property var wallpaperConfiguration

    property string cfg_Escena
    property alias cfg_Animacion: mueve.checked
    property alias cfg_Sigue: sigue.checked
    property alias cfg_Noche: hora.checked
    property alias cfg_Fugaces: fugaces.checked
    property alias cfg_PausarTapado: tapado.checked
    property alias cfg_PausarConBateria: bateria.checked
    property alias cfg_PausarSinAceleracion: aceleracion.checked
    property alias cfg_PausarEnEstudio: estudio.checked

    readonly property bool es: Qt.locale().name.startsWith("es")
    readonly property string puesto: Andromeda.Estilo.tema || "cosmico"
    // El tema puesto va primero; los demás, en su orden de siempre.
    readonly property var grupos: [puesto].concat(Object.keys(Fondos.temas).filter((x) => x !== puesto))
        .map((tema) => ({ "tema": tema, "fondos": Fondos.todos.filter((x) => x.tema === tema) })).filter((x) => x.fondos.length > 0)

    implicitWidth: Kirigami.Units.gridUnit * 30
    implicitHeight: columna.implicitHeight
    contentWidth: width
    contentHeight: columna.implicitHeight
    interactive: contentHeight > height + 1
    boundsBehavior: Flickable.StopAtBounds
    clip: true

    QQC2.ScrollBar.vertical: QQC2.ScrollBar {
        visible: root.interactive
    }

    ColumnLayout {
        id: columna
        width: root.width
        spacing: Kirigami.Units.largeSpacing

        Flow {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.smallSpacing
            spacing: Kirigami.Units.largeSpacing

            QQC2.CheckBox {
                id: mueve
                text: root.es ? "Se mueve" : "It moves"
            }
            QQC2.CheckBox {
                id: sigue
                text: root.es ? "Sigue un poco al puntero" : "Follows the pointer a little"
            }
            QQC2.CheckBox {
                id: hora
                text: root.es ? "Su luz cambia con la hora" : "Its light changes with the time of day"
            }
        }

        Repeater {
            model: root.grupos

            ColumnLayout {
                id: grupo
                required property var modelData
                required property int index

                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.largeSpacing
                Layout.rightMargin: Kirigami.Units.largeSpacing
                spacing: Kirigami.Units.largeSpacing

                Kirigami.Heading {
                    level: 3
                    text: Fondos.temas[grupo.modelData.tema][root.es ? "es" : "en"]
                          + (grupo.modelData.tema === root.puesto ? (root.es ? " · el que llevas puesto" : " · the one you're using") : "")
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }

                GridLayout {
                    Layout.fillWidth: true
                    columns: Math.max(2, Math.min(3, Math.floor(width / (Kirigami.Units.gridUnit * 9))))
                    columnSpacing: Kirigami.Units.largeSpacing * 1.5
                    rowSpacing: Kirigami.Units.largeSpacing
                    uniformCellWidths: true

                    Repeater {
                        model: grupo.modelData.fondos

                        Muestra {
                            required property var modelData
                            Layout.fillWidth: true
                            Layout.alignment: Qt.AlignTop
                            fondo: modelData
                            es: root.es
                            elegida: root.cfg_Escena === modelData.id
                            onClicked: root.cfg_Escena = modelData.id
                        }
                    }
                    // Los huecos de un tema que todavía no llena su fila.
                    Repeater {
                        model: Math.max(0, 3 - grupo.modelData.fondos.length)
                        Item { Layout.fillWidth: true }
                    }
                }
                Item { Layout.preferredHeight: Kirigami.Units.smallSpacing }
            }
        }

        Kirigami.Heading {
            level: 3
            Layout.leftMargin: Kirigami.Units.largeSpacing
            text: root.es ? "Descansa solo" : "It rests on its own"
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.leftMargin: Kirigami.Units.largeSpacing
            Layout.bottomMargin: Kirigami.Units.largeSpacing
            enabled: mueve.checked
            spacing: Kirigami.Units.smallSpacing

            QQC2.CheckBox {
                id: tapado
                Layout.fillWidth: true
                text: root.es ? "Cuando una ventana maximizada o un juego lo tapa" : "While a maximized window or a game covers it"
            }
            QQC2.CheckBox {
                id: bateria
                Layout.fillWidth: true
                text: root.es ? "Con batería baja" : "On low battery"
            }
            QQC2.CheckBox {
                id: estudio
                Layout.fillWidth: true
                text: root.es ? "En los modos Eco, IA, Juegos y Estudio" : "In Eco, AI, Games and Studio modes"
            }
            QQC2.Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: root.es ? "Creación 3D y Equilibrio siempre pausan el fondo." : "3D Creation and Balance always pause the wallpaper."
            }
            QQC2.CheckBox {
                id: aceleracion
                Layout.fillWidth: true
                text: root.es ? "Sin aceleración gráfica (máquinas virtuales)" : "Without graphics acceleration (virtual machines)"
            }
            QQC2.CheckBox {
                id: fugaces
                Layout.fillWidth: true
                visible: root.cfg_Escena === "galaxia"
                text: root.es ? "En la galaxia, estrellas fugaces de noche: tantas como verías afuera" : "In the galaxy, shooting stars at night: as many as you would see outside"
            }
        }
    }
}
