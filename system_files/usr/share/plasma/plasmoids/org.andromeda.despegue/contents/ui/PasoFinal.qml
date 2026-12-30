/*
    Estación 5, «¡Despegamos!»: lo que quedó listo y el botón de despegar. Al pulsarlo
    cuenta 3, 2, 1, Sudo sale volando y la ventana se despide.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.andromeda.estilo

Item {
    id: paso

    property var despegue
    readonly property bool contando: despegue ? despegue.contando : false
    readonly property int cuenta: despegue ? despegue.cuenta : 3

    readonly property var resumen: {
        if (!despegue) {
            return [];
        }
        const estado = despegue.estado;
        const lengua = Estilo.espanol ? "es" : "en";
        const puesto = (estado.temas || []).find(x => x.id === estado.tema);
        const fondo = ((puesto || { fondos: [] }).fondos || []).find(x => x.id === estado.fondo);
        const tema = (puesto ? puesto.nombre[lengua] : Estilo.t("el que elegiste", "the one you chose"))
                   + (fondo ? " · " + fondo.nombre[lengua] : "");
        const nombres = {
            "steam": "Steam", "com.heroicgameslauncher.hgl": "Heroic", "net.lutris.Lutris": "Lutris",
            "waydroid": "Waydroid", "org.kde.krita": "Krita", "org.blender.Blender": "Blender",
            "com.obsproject.Studio": "OBS Studio", "org.kde.kdenlive": "Kdenlive", "org.gimp.GIMP": "GIMP",
            "org.inkscape.Inkscape": "Inkscape"
        };
        const listas = despegue.apps.filter(a => a.instalada).map(a => nombres[a.id] || a.id);
        let apps = Estilo.t("todavía ninguna de la lista; puedes volver cuando quieras",
                            "none from the list yet; come back whenever you like");
        if (listas.length > 0) {
            apps = listas.slice(0, 4).join(", ")
                + (listas.length > 4 ? Estilo.t(" y " + (listas.length - 4) + " más", " and " + (listas.length - 4) + " more") : "");
        }
        return [
            { titulo: Estilo.t("Tema", "Theme"), texto: tema },
            { titulo: Estilo.t("Apps", "Apps"), texto: apps },
            { titulo: Estilo.t("Modo Phantom", "Phantom Mode"),
              texto: estado.phantom === true ? Estilo.t("encendido", "on") : Estilo.t("apagado; el navegador te espera", "off; the browser is waiting") }
        ];
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 14
        opacity: paso.contando ? 0 : 1

        Behavior on opacity { NumberAnimation { duration: 300 } }

        Encabezado {
            Layout.fillWidth: true
            Layout.bottomMargin: 4
            titulo: Estilo.t("¡Todo listo!", "All set!")
            detalle: Estilo.t("Tu Andromeda está lista para despegar.", "Your Andromeda is ready for lift-off.")
        }

        Repeater {
            model: paso.resumen

            RowLayout {
                required property var modelData
                Layout.fillWidth: true
                spacing: 12

                Rectangle {
                    Layout.alignment: Qt.AlignTop
                    width: 24
                    height: 24
                    radius: 12
                    color: Qt.rgba(0.13, 0.83, 0.93, 0.16)
                    border.width: 1
                    border.color: Qt.rgba(0.13, 0.83, 0.93, 0.6)

                    Palomita {
                        anchors.centerIn: parent
                        width: 12
                        height: 12
                    }
                }

                Text {
                    Layout.fillWidth: true
                    textFormat: Text.StyledText
                    text: "<b>" + modelData.titulo + ":</b> " + modelData.texto
                    color: Estilo.texto
                    font.family: Estilo.letra
                    font.pixelSize: 15
                    wrapMode: Text.WordWrap
                }
            }
        }

        Hueco {
            Layout.fillWidth: true
            Layout.topMargin: 6
            implicitHeight: consejos.implicitHeight + 28

            Column {
                id: consejos
                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 16 }
                spacing: 8

                Text {
                    width: parent.width
                    text: Estilo.t("Para después", "For later")
                    color: Estilo.texto
                    font.family: Estilo.letra
                    font.pixelSize: 14
                    font.weight: Font.DemiBold
                }

                Text {
                    width: parent.width
                    textFormat: Text.StyledText
                    text: Estilo.t("El Cubo se abre con <b>Ctrl + Alt + C</b>, o con el cubito de la barra.<br>Despegue vive en el menú: ábrelo cuando quieras cambiar algo.<br>En la terminal, <b>andromeda</b> te ayuda con el sistema: actualizar, el tema, el Modo Phantom y más.",
                                   "The Cube opens with <b>Ctrl + Alt + C</b>, or with the little cube on the bar.<br>Despegue lives in the menu: open it whenever you want to change something.<br>In the terminal, <b>andromeda</b> helps with the system: updates, the theme, Phantom Mode and more.")
                    color: Estilo.textoSuave
                    font.family: Estilo.letra
                    font.pixelSize: 13
                    wrapMode: Text.WordWrap
                    lineHeight: 1.15
                }
            }
        }

        // La plataforma de lanzamiento: el botón sobre un resplandor.
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            Image {
                anchors.centerIn: parent
                width: 420
                height: 150
                source: Qt.resolvedUrl("../images/brillo-violeta.png")
                opacity: 0.8
            }

            Ordenes { id: ordenes }

            Row {
                anchors.centerIn: parent
                spacing: 16

                Boton {
                    texto: Estilo.t("Preparar el estudio", "Studio setup")
                    icono: "audio-card"
                    implicitWidth: 208
                    implicitHeight: 48
                    enabled: !paso.contando
                    onClicked: ordenes.pedir(["kstart", "--application", "andromeda-preparar"])
                }

                Boton {
                    texto: Estilo.t("¡Despegar!", "Lift off!")
                    destacado: true
                    implicitWidth: 208
                    implicitHeight: 48
                    enabled: !paso.contando
                    onClicked: paso.despegue.despegar()
                }
            }
        }
    }

    // La cuenta regresiva, grande, en medio de la tarjeta.
    Text {
        id: numero
        anchors.centerIn: parent
        visible: paso.contando
        text: paso.cuenta > 0 ? String(paso.cuenta) : Estilo.t("¡Buen viaje!", "Bon voyage!")
        color: paso.cuenta > 0 ? Estilo.texto : Estilo.cian
        font.family: Estilo.letraTitulos
        font.pixelSize: paso.cuenta > 0 ? 140 : 40
        font.weight: Font.Bold
        style: Text.Outline
        styleColor: Qt.rgba(0.55, 0.36, 0.96, 0.6)

        onTextChanged: if (visible) latido.restart()

        SequentialAnimation {
            id: latido
            ParallelAnimation {
                NumberAnimation { target: numero; property: "scale"; from: 1.5; to: 1; duration: 420; easing.type: Easing.OutCubic }
                NumberAnimation { target: numero; property: "opacity"; from: 0; to: 1; duration: 300 }
            }
        }

        Accessible.role: Accessible.StaticText
        Accessible.name: text
    }
}
