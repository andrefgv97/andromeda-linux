/*
    Lo que se ve en una cara. El escritorio donde estás, en vivo, con sus ventanas en su lugar; las demás, su ventana
    si está abierta o, si no, el retrato de la última vez. Una sin estrenar es un lienzo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.kwin as KWinComponents

Item {
    id: vista

    property var cara: null
    property var ventana: null                   // la de esa cara, si está abierta
    property var pantalla: null
    property bool deInmediato: false             // la ventana ya estaba abierta al abrir el Cubo
    property bool quieta: false                  // solo el retrato, sin nada en vivo
    readonly property bool esEscritorio: !quieta && cara !== null && cara.id !== "" && cara.id === efecto.viva
    signal llego()

    clip: true

    Rectangle { anchors.fill: parent; z: -2; color: "#05030d" }

    // Las ventanas de un escritorio, donde están. Del que no es el de ahora, solo las suyas: la barra, el dock y el
    // fondo de Plasma son los mismos para todos, y ahí se verían los de este.
    component Ventanas: Item {
        id: escritorio
        property string actividad: ""
        property bool completo: false
        readonly property real k: width / Math.max(1, vista.pantalla.geometry.width)
        readonly property int cuantas: lasSuyas.count

        Repeater {
            id: lasSuyas
            model: KWinComponents.WindowFilterModel {
                activity: escritorio.actividad
                desktop: KWinComponents.Workspace.currentDesktop
                screenName: vista.pantalla.name
                windowModel: KWinComponents.WindowModel {}
                windowType: escritorio.completo ? ~0 : ~(KWinComponents.WindowFilterModel.Dock | KWinComponents.WindowFilterModel.Desktop | KWinComponents.WindowFilterModel.Notification | KWinComponents.WindowFilterModel.CriticalNotification)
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
    Loader {
        anchors.fill: parent
        active: vista.esEscritorio && vista.pantalla !== null
        sourceComponent: Ventanas { actividad: KWinComponents.Workspace.currentActivity; completo: true }
    }
    Loader {
        id: deLejos
        anchors.fill: parent
        active: !vista.quieta && !vista.esEscritorio && vista.pantalla !== null && vista.cara !== null && (vista.cara.actividad || "") !== ""
        sourceComponent: Ventanas { actividad: vista.cara.actividad }
    }
    // Si todavía no abre nada, las que recuerda: su lugar, y de qué app es cada una.
    Repeater {
        model: vista.cara && vista.cara.ventanas && !vista.esEscritorio && !(deLejos.item && deLejos.item.cuantas > 0) ? vista.cara.ventanas : []
        Rectangle {
            required property var modelData
            readonly property real k: vista.width / (vista.pantalla ? vista.pantalla.geometry.width : 1920)
            x: modelData[0] * k
            y: modelData[1] * k
            width: modelData[2] * k
            height: modelData[3] * k
            radius: 9 * k
            color: Qt.rgba(0.055, 0.040, 0.110, 0.80)
            border { width: Math.max(1, 2.5 * k); color: Qt.tint(vista.cara.luz, "#40ffffff") }
            Rectangle { width: parent.width; height: 34 * parent.k; radius: parent.radius; color: Qt.alpha(vista.cara.luz, 0.26) }
            Kirigami.Icon { anchors.centerIn: parent; width: Math.min(parent.width, parent.height) * 0.34; height: width; source: parent.modelData[4] || "application-x-executable" }
        }
    }
    // Siempre está, aunque lo tapen: si apareciera después, la imagen que se le toma a esta vista no se entera.
    Image {
        anchors.fill: parent
        z: -1
        source: !vista.cara || vista.esEscritorio ? "" : vista.cara.vacia ? "imagenes/lienzo.webp" : vista.cara.retrato
        fillMode: Image.PreserveAspectCrop
        onStatusChanged: if (status === Image.Ready) vista.llego()
        asynchronous: true
        retainWhileLoading: true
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
