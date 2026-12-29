/*
    El globo que abre un botón de la barra. Es el mismo que arma Plasma (sigue a su CompactApplet.qml: el
    lugar, el tamaño, la raya que lo separa de la barra), con una diferencia: existe solo mientras hace falta.
    Se arma al acercar el puntero a su botón, para que al hacer clic ya esté, y un rato después de cerrarlo se
    va entero, con sus imágenes y con lo que la tarjeta gráfica guardaba de él. Los de Plasma se arman al
    iniciar la sesión y se quedan dibujados hasta apagar.

    En el widget:

        fullRepresentation: enBarra ? globo.nada : lamina
        Globo { id: globo; widget: raiz; hoja: raiz.lamina }
        readonly property Component lamina: Item { … }

    Lo demás sigue igual: se abre y se cierra con «expanded», y la marca del botón la pinta Plasma.

    SPDX-FileCopyrightText: 2013 Marco Martin <mart@kde.org>
    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.ksvg as KSvg
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

Loader {
    id: globo

    required property PlasmoidItem widget
    required property Component hoja
    // Cerrado, espera un poco antes de irse: abrirlo otra vez enseguida es inmediato.
    property int espera: 20000
    property bool hace: false

    // Lo que se le da a Plasma en lugar de la hoja: como no es algo que se dibuje, no arma su propio globo.
    readonly property Component nada: Component { QtObject {} }
    // Si el widget llegó del escritorio, Plasma ya tiene su hoja y abre él.
    readonly property bool mio: widget.fullRepresentation === nada && !widget.fullRepresentationItem

    active: mio && hace
    // Mientras nadie lo pide se arma de a poco, sin trabar la barra; con el clic, de un tirón.
    asynchronous: !widget.expanded

    Connections {
        target: globo.widget
        function onExpandedChanged() {
            if (globo.widget.expanded) {
                globo.hace = true;
            }
        }
    }

    // Quien avisa que el puntero está sobre el botón vive en el botón, que Plasma arma después que esto.
    readonly property Item boton: widget.compactRepresentationItem
    readonly property bool encima: aviso !== null && aviso.hovered
    property HoverHandler aviso: null
    onBotonChanged: aviso = boton ? avisador.createObject(boton) : null
    Component {
        id: avisador
        HoverHandler {}
    }

    onEncimaChanged: encima ? llega.restart() : llega.stop()
    // Pasar de largo por la barra no cuenta.
    Timer {
        id: llega
        interval: 80
        onTriggered: {
            globo.hace = true;
            if (ida.running) {
                ida.restart();
            }
        }
    }

    Timer {
        id: ida
        interval: globo.espera
        running: globo.hace && !globo.widget.expanded
        onTriggered: globo.hace = false
    }

    sourceComponent: PlasmaCore.AppletPopup {
        id: ventana

        readonly property bool acostada: Plasmoid.location === PlasmaCore.Types.TopEdge || Plasmoid.location === PlasmaCore.Types.BottomEdge
        property var estadoDeAntes: PlasmaCore.Types.UnknownStatus

        objectName: "popupWindow"
        appletInterface: globo.widget
        visualParent: globo.widget.compactRepresentationItem
        visible: false
        hideOnWindowDeactivate: globo.widget.hideOnWindowDeactivate
        floating: Plasmoid.location === PlasmaCore.Types.Floating
        removeBorderStrategy: floating ? PlasmaCore.AppletPopup.AtScreenEdges : PlasmaCore.AppletPopup.AtScreenEdges | PlasmaCore.AppletPopup.AtPanelEdges
        backgroundHints: (Plasmoid.containmentDisplayHints & PlasmaCore.Types.ContainmentPrefersOpaqueBackground) ? PlasmaCore.AppletPopup.SolidBackground : PlasmaCore.AppletPopup.StandardBackground
        margin: (Plasmoid.containmentDisplayHints & PlasmaCore.Types.ContainmentPrefersFloatingApplets) ? Kirigami.Units.largeSpacing : 0
        popupDirection: {
            switch (Plasmoid.location) {
            case PlasmaCore.Types.TopEdge:
                return Qt.BottomEdge;
            case PlasmaCore.Types.LeftEdge:
                return Qt.RightEdge;
            case PlasmaCore.Types.RightEdge:
                return Qt.LeftEdge;
            default:
                return Qt.TopEdge;
            }
        }

        Behavior on margin { NumberAnimation { duration: Kirigami.Units.veryLongDuration; easing.type: Easing.OutCubic } }

        onVisibleChanged: {
            if (visible) {
                // Con él abierto, una barra que se esconde sola se queda.
                estadoDeAntes = Plasmoid.status;
                Plasmoid.status = PlasmaCore.Types.RequiresAttentionStatus;
                requestActivate();
            } else {
                Plasmoid.status = estadoDeAntes;
                alcance.restart();
            }
        }
        // Se enseña cuando ya sabe dónde va.
        Component.onCompleted: visible = Qt.binding(() => globo.widget.expanded)

        // Como en Plasma, un momento después: si lo escondió el clic que va a caer en su botón, ese clic
        // tiene que encontrarlo abierto para cerrarlo, no para volverlo a abrir.
        Timer {
            id: alcance
            interval: 100
            onTriggered: globo.widget.expanded = ventana.visible
        }

        mainItem: Item {
            id: marco

            readonly property Item lamina: lugar.item
            // La raya ocupa un punto, y la ventana crece lo mismo.
            readonly property int alto: raya.visible && ventana.acostada ? 1 : 0
            readonly property int ancho: raya.visible && !ventana.acostada ? 1 : 0

            focus: true
            enabled: ventana.visible
            implicitWidth: (lamina ? lamina.Layout.preferredWidth : 200) + ancho
            implicitHeight: (lamina ? lamina.Layout.preferredHeight : 200) + alto
            Layout.minimumWidth: (lamina ? lamina.Layout.minimumWidth : 0) + ancho
            Layout.minimumHeight: (lamina ? lamina.Layout.minimumHeight : 0) + alto
            Layout.maximumWidth: lamina ? lamina.Layout.maximumWidth + ancho : Infinity
            Layout.maximumHeight: lamina ? lamina.Layout.maximumHeight + alto : Infinity
            LayoutMirroring.enabled: Application.layoutDirection === Qt.RightToLeft
            LayoutMirroring.childrenInherit: true

            Keys.onEscapePressed: globo.widget.expanded = false
            onActiveFocusChanged: {
                if (activeFocus && lamina) {
                    lamina.forceActiveFocus();
                }
            }

            Loader {
                id: lugar
                sourceComponent: globo.hoja
                anchors {
                    fill: parent
                    topMargin: raya.visible && Plasmoid.location === PlasmaCore.Types.TopEdge ? 1 : 0
                    bottomMargin: raya.visible && Plasmoid.location === PlasmaCore.Types.BottomEdge ? 1 : 0
                    leftMargin: raya.visible && Plasmoid.location === PlasmaCore.Types.LeftEdge ? 1 : 0
                    rightMargin: raya.visible && Plasmoid.location === PlasmaCore.Types.RightEdge ? 1 : 0
                }
            }

            KSvg.SvgItem {
                id: raya
                visible: !ventana.floating && !ventana.margin
                z: 999
                imagePath: "widgets/line"
                elementId: ventana.acostada ? "horizontal-line" : "vertical-line"
                x: Plasmoid.location === PlasmaCore.Types.RightEdge ? parent.width - 1 + ventana.rightPadding : -ventana.leftPadding
                y: Plasmoid.location === PlasmaCore.Types.BottomEdge ? parent.height - 1 + ventana.bottomPadding : -ventana.topPadding
                width: ventana.acostada ? parent.width + ventana.leftPadding + ventana.rightPadding : 1
                height: ventana.acostada ? 1 : parent.height + ventana.topPadding + ventana.bottomPadding
            }
        }
    }
}
