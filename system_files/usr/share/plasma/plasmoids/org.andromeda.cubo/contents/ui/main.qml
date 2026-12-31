/*
    El botón del Cubo. En la barra es un cubo chiquito: un clic abre el grande, encima de todo, y con el derecho
    se va directo a cualquiera de sus caras: las del cubo donde estás, si tienes varios en la repisa. Suelto en el
    escritorio es el mismo, a buen tamaño.

    Quien lo hace girar es un efecto de KWin (kwin/effects/andromeda_cubo). Si esta computadora no lo puede
    encender, el clic abre la lista de las caras, y se entra en ellas sin el vuelo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PlasmaComponents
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
    property int cubo: 0                         // de cuál de tus cubos son
    property var cubos: []                       // todos, para la lista
    property string donde: ""                    // el nombre de la cara donde estás, si no es el escritorio
    property real leidas: 0

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.icon: "andromeda-cubo"
    preferredRepresentation: compactRepresentation
    toolTipMainText: Estilo.t("El Cubo", "The Cube")
    toolTipSubText: (donde !== "" ? Estilo.t("Estás en «%1».", "You are in “%1”.").arg(donde) : Estilo.t("Seis escritorios en uno.", "Six desktops in one."))
                    + " " + Estilo.t("Se abre también con Ctrl + Alt + C.", "It also opens with Ctrl + Alt + C.")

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
        atajo("AndromedaCubo" + (i + 1), () => sinVuelo(caras[i].id));
    }
    function sinVuelo(cual) {
        if (cual === "") {
            return;
        }
        expanded = false;
        pedir("org.andromedalinux.Cubo", "/org/andromedalinux/Cubo", "org.andromedalinux.Cubo.Cubos", "Abrir", "(s)", [new DBus.string(cual)], () => {});
    }
    // Una vacía se estrena con el tema que tengas, y se entra en ella.
    function estrenar(cual, lugar) {
        expanded = false;
        pedir("org.andromedalinux.Cubo", "/org/andromedalinux/Cubo", "org.andromedalinux.Cubo.Cubos", "Estrenar", "(sis)", [new DBus.string(cual), new DBus.int32(lugar), new DBus.string("{}")], (texto) => {
            leidas = 0;
            sinVuelo(texto ? JSON.parse(String(texto)).nueva : "");
        });
    }
    function leer() {
        if (Date.now() - leidas < 20000) {
            return;
        }
        leidas = Date.now();
        pedir("org.andromedalinux.Cubo", "/org/andromedalinux/Cubo", "org.andromedalinux.Cubo.Cubos", "Cubos", "", [], (texto) => {
            try {
                const d = JSON.parse(String(texto));
                cubo = d.cubo;
                cubos = d.cubos;
                caras = d.cubos[cubo].caras;
                donde = d.cara === "escritorio" ? "" : (caras.find((c) => c.id === d.cara) || { nombre: "" }).nombre;
            } catch (e) {
                leidas = 0;
            }
        });
    }
    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: "org.andromedalinux.Cubo"
        path: "/org/andromedalinux/Cubo"
        iface: "org.andromedalinux.Cubo.Cubos"
        function dbusLlegaste(cara) {
            raiz.leidas = 0;                     // cambió de escritorio: lo que se sabía ya no sirve
        }
    }
    onExpandedChanged: (abierto) => {
        if (abierto) {
            leer();
        }
    }

    component IrA: PlasmaCore.Action {
        property int lugar: 0
        readonly property var cara: raiz.caras[lugar]
        text: cara.nombre
        visible: cara.id !== ""
        icon.name: cara.id === "escritorio" || cara.propia ? "user-desktop" : "andromeda-" + cara.id
        onTriggered: raiz.ir(lugar)
    }
    Plasmoid.contextualActions: [
        IrA { lugar: 0 },
        IrA { lugar: 1 },
        IrA { lugar: 2 },
        IrA { lugar: 3 },
        IrA { lugar: 4 },
        IrA { lugar: 5 },
        PlasmaCore.Action {
            text: Estilo.t("Al escritorio de siempre", "Back to the usual desktop")
            icon.name: "go-home"
            visible: raiz.cubo > 0
            onTriggered: raiz.sinVuelo("escritorio")
        }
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

        // Está en la barra de fábrica: de paso, le pone la letra del tema a lo que ya estaba en ella.
        Letra {}
    }

    // ── Las seis, sin vuelo ──
    fullRepresentation: Globo {
        enBarra: raiz.enBarra
        abierto: raiz.expanded
        boton: raiz.compactRepresentationItem
        sourceComponent: raiz.lamina
    }
    preloadFullRepresentation: enBarra
    readonly property Component lamina: Item {
        id: lista
        property int viendo: 0
        readonly property var caras: raiz.cubos.length ? raiz.cubos[Math.min(viendo, raiz.cubos.length - 1)].caras : raiz.caras
        Connections {
            target: raiz
            function onCubosChanged() { lista.viendo = raiz.cubo; }
        }
        Component.onCompleted: viendo = raiz.cubo
        Layout.preferredWidth: 420
        Layout.preferredHeight: 330
        Layout.minimumWidth: 380
        Layout.minimumHeight: 300

        ColumnLayout {
            anchors { fill: parent; margins: 10 }
            spacing: 12
            RowLayout {
                Layout.fillWidth: true
                Text {
                    Layout.fillWidth: true
                    text: raiz.cubos.length > 1 ? raiz.cubos[Math.min(lista.viendo, raiz.cubos.length - 1)].nombre : raiz.toolTipMainText
                    textFormat: Text.PlainText
                    elide: Text.ElideRight
                    color: Estilo.texto
                    font { family: Estilo.letraTitulos; pixelSize: 24; bold: true }
                }
                // Los otros cubos de la repisa.
                Repeater {
                    model: raiz.cubos.length > 1 ? [-1, 1] : []
                    PlasmaComponents.ToolButton {
                        required property int modelData
                        icon.name: modelData < 0 ? "go-previous" : "go-next"
                        text: modelData < 0 ? Estilo.t("El cubo anterior", "The previous cube") : Estilo.t("El cubo que sigue", "The next cube")
                        display: PlasmaComponents.AbstractButton.IconOnly
                        onClicked: lista.viendo = (lista.viendo + modelData + raiz.cubos.length) % raiz.cubos.length
                    }
                }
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
                        readonly property var cara: lista.caras[index]
                        function tocar() {
                            if (cara.id === "") {
                                raiz.estrenar(raiz.cubos[lista.viendo].id, index);
                            } else {
                                raiz.sinVuelo(cara.id);
                            }
                        }
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        activeFocusOnTab: true
                        Accessible.role: Accessible.Button
                        Accessible.name: cara.nombre
                        Accessible.onPressAction: tocar()
                        Keys.onReturnPressed: tocar()
                        Keys.onSpacePressed: tocar()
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
                                visible: celda.cara.id === "" || celda.cara.id === "escritorio" || !celda.cara.retrato
                                source: celda.cara.id === "" ? "list-add" : celda.cara.id === "escritorio" || celda.cara.propia ? "user-desktop" : "andromeda-" + celda.cara.id
                            }
                        }
                        Text {
                            anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter }
                            text: celda.cara.nombre
                            textFormat: Text.PlainText
                            color: Estilo.texto
                            font { family: Estilo.letra; pixelSize: 14 }
                        }
                        MouseArea { id: toca; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: celda.tocar() }
                    }
                }
            }
        }
    }
}
