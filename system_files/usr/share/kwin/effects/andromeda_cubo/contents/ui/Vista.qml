/*
    Lo que se ve en una cara. El escritorio, en vivo, con sus ventanas donde están; las demás, su ventana si está
    abierta o, si no, el retrato de la última vez.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.kwin as KWinComponents

Item {
    id: vista

    property var cara: null
    property var ventana: null                   // la de esa cara, si está abierta
    property var pantalla: null
    property bool deInmediato: false             // la ventana ya estaba abierta al abrir el Cubo
    readonly property bool esEscritorio: cara !== null && cara.id === "escritorio"

    clip: true

    Rectangle { anchors.fill: parent; z: -2; color: "#05030d" }

    Loader {
        anchors.fill: parent
        active: vista.esEscritorio && vista.pantalla !== null
        sourceComponent: Item {
            id: escritorio
            readonly property real k: width / Math.max(1, vista.pantalla.geometry.width)

            Repeater {
                model: KWinComponents.WindowFilterModel {
                    activity: KWinComponents.Workspace.currentActivity
                    desktop: KWinComponents.Workspace.currentDesktop
                    screenName: vista.pantalla.name
                    windowModel: KWinComponents.WindowModel {}
                }
                KWinComponents.WindowThumbnail {
                    required property var model
                    readonly property var suya: model.window
                    wId: suya.internalId
                    x: (suya.x - vista.pantalla.geometry.x) * escritorio.k
                    y: (suya.y - vista.pantalla.geometry.y) * escritorio.k
                    width: suya.width * escritorio.k
                    height: suya.height * escritorio.k
                    z: suya.stackingOrder
                    visible: !suya.minimized && !suya.hidden && !/^andromeda-(consola|torre|fantasma|papel|juegos)$/.test(String(suya.resourceClass))
                }
            }
        }
    }
    // Siempre está, aunque lo tapen: si apareciera después, la imagen que se le toma a esta vista no se entera.
    Image {
        anchors.fill: parent
        z: -1
        source: vista.cara && !vista.esEscritorio ? vista.cara.retrato : ""
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        cache: false
        mipmap: true
    }
    Loader {
        anchors.fill: parent
        active: vista.ventana !== null
        sourceComponent: KWinComponents.WindowThumbnail {
            wId: vista.ventana.internalId
            // Una que apenas abre se asoma poco a poco sobre su retrato.
            opacity: vista.deInmediato ? 1 : 0
            NumberAnimation on opacity { running: !vista.deInmediato; from: 0; to: 1; duration: 420 }
        }
    }
}
