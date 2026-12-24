/*
    El botón del Cubo. En la barra es un cubo chiquito: un clic abre el grande, encima de todo, y con el derecho
    se va directo a cualquiera de sus seis caras. Suelto en el escritorio es el mismo, a buen tamaño.

    Quien lo hace girar es un efecto de KWin (kwin/effects/andromeda_cubo). Si esta computadora no lo puede
    encender, el clic abre la lista de las caras, y se entra en ellas sin el vuelo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.workspace.dbus as DBus
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

PlasmoidItem {
    id: raiz

    readonly property bool enBarra: Plasmoid.formFactor === PlasmaCore.Types.Horizontal || Plasmoid.formFactor === PlasmaCore.Types.Vertical
    // Como vienen de fábrica, mientras el servicio dice cómo las dejó la persona.
    property var caras: [
        { id: "escritorio", nombre: Estilo.t("Escritorio", "Desktop"), luz: "#8b5cf6", retrato: "" },
        { id: "consola", nombre: Estilo.t("Estudio", "Studio"), luz: "#ff9a3d", retrato: "" },
        { id: "torre", nombre: Estilo.t("Cabinas", "Booths"), luz: "#3ddc97", retrato: "" },
        { id: "fantasma", nombre: "Phantom", luz: "#7f7bff", retrato: "" },
        { id: "papel", nombre: Estilo.t("Papel", "Paper"), luz: "#f3dcae", retrato: "" },
        { id: "juegos", nombre: Estilo.t("Juegos", "Games"), luz: "#ff5470", retrato: "" }
    ]
    property real leidas: 0

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.icon: "andromeda-cubo"
    preferredRepresentation: compactRepresentation
    toolTipMainText: Estilo.t("El Cubo", "The Cube")
    toolTipSubText: Estilo.t("Seis escritorios en uno. También con Ctrl + Alt + C.", "Six desktops in one. Also with Ctrl + Alt + C.")

    // ── Pedir ──
    function pedir(servicio, camino, interfaz, miembro, firma, argumentos, alTerminar) {
        DBus.SessionBus.asyncCall({ service: servicio, path: camino, iface: interfaz, member: miembro, arguments: argumentos, signature: firma },
            (r) => alTerminar(r.value), () => alTerminar(null));
    }
    function atajo(cual, siNo) {
        pedir("org.kde.KWin", "/Effects", "org.kde.kwin.Effects", "isEffectLoaded", "(s)", [new DBus.string("andromeda_cubo")], (si) => {
            if (si === true) {
                raiz.expanded = false;
                pedir("org.kde.kglobalaccel", "/component/kwin", "org.kde.kglobalaccel.Component", "invokeShortcut", "(s)", [new DBus.string(cual)], () => {});
            } else {
                siNo();
            }
        });
    }
    function abrir() {
        atajo("AndromedaCubo", () => { expanded = !expanded; });
    }
    function ir(i) {
        atajo("AndromedaCubo" + (i + 1), () => sinVuelo(i));
    }
    function sinVuelo(i) {
        expanded = false;
        pedir("org.andromedalinux.Cubo", "/org/andromedalinux/Cubo", "org.andromedalinux.Cubo.Cubos", "Abrir", "(s)", [new DBus.string(caras[i].id)], () => {});
    }
    function leer() {
        if (Date.now() - leidas < 20000) {
            return;
        }
        leidas = Date.now();
        pedir("org.andromedalinux.Cubo", "/org/andromedalinux/Cubo", "org.andromedalinux.Cubo.Cubos", "Cubos", "", [], (texto) => {
            try {
                caras = JSON.parse(String(texto)).cubos[0].caras;
            } catch (e) {
                leidas = 0;
            }
        });
    }
    onExpandedChanged: (abierto) => {
        if (abierto) {
            leer();
        }
    }

    component IrA: PlasmaCore.Action {
        property int lugar: 0
        text: raiz.caras[lugar].nombre
        onTriggered: raiz.ir(lugar)
    }
    Plasmoid.contextualActions: [
        IrA { lugar: 0; icon.name: "user-desktop" },
        IrA { lugar: 1; icon.name: "andromeda-" + raiz.caras[1].id },
        IrA { lugar: 2; icon.name: "andromeda-" + raiz.caras[2].id },
        IrA { lugar: 3; icon.name: "andromeda-" + raiz.caras[3].id },
        IrA { lugar: 4; icon.name: "andromeda-" + raiz.caras[4].id },
        IrA { lugar: 5; icon.name: "andromeda-" + raiz.caras[5].id }
    ]

    compactRepresentation: MouseArea {
        id: boton
        Layout.minimumWidth: Plasmoid.formFactor === PlasmaCore.Types.Horizontal ? height : raiz.enBarra ? 0 : 96
        Layout.minimumHeight: Plasmoid.formFactor === PlasmaCore.Types.Vertical ? width : raiz.enBarra ? 0 : 96
        Layout.preferredWidth: raiz.enBarra ? -1 : 180
        Layout.preferredHeight: raiz.enBarra ? -1 : 180
        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: raiz.toolTipMainText
        Accessible.description: raiz.toolTipSubText
        Accessible.onPressAction: raiz.abrir()
        onClicked: raiz.abrir()
        onContainsMouseChanged: if (containsMouse) raiz.leer()
        Keys.onReturnPressed: raiz.abrir()
        Keys.onSpacePressed: raiz.abrir()

        Cubito {
            anchors.centerIn: parent
            width: Math.min(parent.width, parent.height, raiz.enBarra ? 34 : 4096)
            height: width
            scale: boton.pressed ? 0.92 : 1
            caras: raiz.caras
            despierto: boton.containsMouse || boton.activeFocus
            Behavior on scale { NumberAnimation { duration: Kirigami.Units.shortDuration } }
        }
    }

    // ── Las seis, sin vuelo ──
    fullRepresentation: Item {
        id: lista
        Layout.preferredWidth: 420
        Layout.preferredHeight: 330
        Layout.minimumWidth: 380
        Layout.minimumHeight: 300

        ColumnLayout {
            anchors { fill: parent; margins: 10 }
            spacing: 12
            Text {
                text: raiz.toolTipMainText
                color: Estilo.texto
                font { family: Estilo.letraTitulos; pixelSize: 24; bold: true }
            }
            GridLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                columns: 3
                rowSpacing: 14
                columnSpacing: 14
                Repeater {
                    model: 6
                    FocusScope {
                        id: celda
                        required property int index
                        readonly property var cara: raiz.caras[index]
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        activeFocusOnTab: true
                        Accessible.role: Accessible.Button
                        Accessible.name: cara.nombre
                        Accessible.onPressAction: raiz.sinVuelo(index)
                        Keys.onReturnPressed: raiz.sinVuelo(index)
                        Keys.onSpacePressed: raiz.sinVuelo(index)
                        Rectangle {
                            anchors { fill: parent; bottomMargin: 26 }
                            radius: 8
                            color: "#0a0716"
                            border { width: toca.containsMouse || celda.activeFocus ? 3 : 1.5; color: celda.cara.luz }
                            Image {
                                anchors { fill: parent; margins: 4 }
                                source: celda.cara.retrato
                                visible: source !== ""
                                fillMode: Image.PreserveAspectCrop
                                sourceSize.width: 320
                                asynchronous: true
                            }
                            Kirigami.Icon {
                                anchors.centerIn: parent
                                width: 44
                                height: 44
                                visible: celda.cara.id === "escritorio" || !celda.cara.retrato
                                source: celda.cara.id === "escritorio" ? "user-desktop" : "andromeda-" + celda.cara.id
                            }
                        }
                        Text {
                            anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter }
                            text: celda.cara.nombre
                            textFormat: Text.PlainText
                            color: Estilo.texto
                            font { family: Estilo.letra; pixelSize: 14 }
                        }
                        MouseArea { id: toca; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: raiz.sinVuelo(celda.index) }
                    }
                }
            }
        }
    }
}
