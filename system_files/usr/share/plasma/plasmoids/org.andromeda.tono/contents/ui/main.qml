/*
    Tonalidad: la rueda del Sistema afinado. Encendido, el sistema oye la canción que suena,
    reconoce en qué tonalidad está y afina en ella los avisos y el metrónomo. Con un clic en
    la rueda se fija a mano.

    Quien oye y afina es andromeda-afinado.service; aquí solo se ve y se elige. Apagado, no
    hay nada corriendo.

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

    property var estado: ({})
    property bool ocupado: false
    property var pedida: null                    // lo que se acaba de elegir, mientras el servicio contesta
    property bool sinAceleracion: false          // el procesador dibuja todo: las luces cambian sin transición

    readonly property bool encendido: estado.activo === true || (pedida !== null)
    readonly property int nota: pedida ? pedida.nota : encendido && estado.nota !== undefined ? estado.nota : -1
    readonly property bool menor: pedida ? pedida.menor : estado.menor === true
    readonly property bool fija: pedida !== null || estado.como === "fijo"
    readonly property string nombre: {
        if (nota < 0) {
            return "";
        }
        return nombreNota(nota, menor) + " " + modo;
    }
    readonly property string modo: menor ? Estilo.t("menor", "minor") : Estilo.t("mayor", "major")

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "andromeda-afinado"
    toolTipMainText: Estilo.t("Tonalidad", "Key")
    toolTipSubText: !encendido ? Estilo.t("Sistema afinado: apagado", "Tuned System: off") : nombre || Estilo.t("Escuchando…", "Listening…")

    function nombreNota(n, esMenor) {
        const mayores = Estilo.espanol ? ["Do", "Re♭", "Re", "Mi♭", "Mi", "Fa", "Fa♯", "Sol", "La♭", "La", "Si♭", "Si"] : ["C", "D♭", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B"];
        const menores = Estilo.espanol ? ["Do", "Do♯", "Re", "Mi♭", "Mi", "Fa", "Fa♯", "Sol", "Sol♯", "La", "Si♭", "Si"] : ["C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "G♯", "A", "B♭", "B"];
        return (esMenor ? menores : mayores)[n];
    }

    function llamar(que, argumentos, firma, alTerminar) {
        DBus.SessionBus.asyncCall({
            service: "org.andromedalinux.Afinado",
            path: "/org/andromedalinux/Afinado",
            iface: "org.andromedalinux.Afinado",
            member: que,
            arguments: argumentos,
            signature: firma
        }, (r) => alTerminar && alTerminar(r.value), () => alTerminar && alTerminar(null));
    }

    function recibir(texto) {
        try {
            const nuevo = JSON.parse(String(texto));
            if (pedida && nuevo.nota === pedida.nota && nuevo.menor === pedida.menor) {
                pedida = null;
            }
            estado = nuevo;
        } catch (e) {
            // El siguiente aviso lo corrige.
        }
    }

    function mirar() {
        llamar("Mirar", [], "", (r) => {
            if (r === null) {
                estado = {};
            } else {
                recibir(r);
            }
        });
    }

    // Encender, apagar y elegir con el servicio apagado pasan por el programa, que lo deja como debe.
    function pedir(que) {
        ocupado = true;
        paciencia.restart();
        ordenes.leer(["/usr/bin/andromeda-afinado"].concat(que).concat(["--json"]), (d) => {
            ocupado = false;
            pedida = null;
            if (d) {
                estado = d;
                if (d.activo) {
                    mirar();
                }
            }
        });
    }

    function elegir(n, esMenor) {
        pedida = { nota: n, menor: esMenor };
        olvidar.restart();
        elige.restart();
    }

    function soltar() {
        pedida = null;
        llamar("DeOido", [], "", () => mirar());
    }

    // Con el teclado se pasa de largo por varias: solo se afina la última.
    Timer {
        id: elige
        interval: 220
        onTriggered: {
            if (!raiz.pedida) {
                return;
            }
            const cual = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"][raiz.pedida.nota] + (raiz.pedida.menor ? " minor" : " major");
            if (raiz.estado.activo === true) {
                raiz.llamar("Fijar", [new DBus.string(cual)], "(s)", (r) => r === null && raiz.mirar());
            } else {
                raiz.pedir([cual]);
            }
        }
    }
    Timer { id: olvidar; interval: 9000; onTriggered: raiz.pedida = null }
    Timer { id: paciencia; interval: 20000; onTriggered: raiz.ocupado = false }

    Ordenes { id: ordenes }

    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: "org.andromedalinux.Afinado"
        path: "/org/andromedalinux/Afinado"
        iface: "org.andromedalinux.Afinado"
        function dbusCambio(texto) {
            raiz.recibir(texto);
        }
    }

    DBus.DBusServiceWatcher {
        busType: DBus.BusType.Session
        watchedService: "org.andromedalinux.Afinado"
        onRegisteredChanged: raiz.mirar()
    }

    Component.onCompleted: {
        mirar();
        ordenes.correr("/usr/libexec/andromeda-aceleracion-grafica", (salida) => { sinAceleracion = salida === "no"; });
    }

    fullRepresentation: Item {
        id: hoja
        readonly property bool calma: Kirigami.Units.longDuration < 1 || GraphicsInfo.api === GraphicsInfo.Software || raiz.sinAceleracion

        Layout.preferredWidth: 408
        Layout.preferredHeight: 272
        Layout.minimumWidth: 396
        Layout.minimumHeight: 266

        Tarjeta {
            anchors.fill: parent
            anchors.margins: 12
            anchors.bottomMargin: 18

            ColumnLayout {
                anchors.fill: parent
                // La rueda se asoma por la orilla derecha, para girarla con el pulgar.
                anchors.rightMargin: 200
                spacing: 0

                Text {
                    text: Estilo.t("Tonalidad", "Key")
                    color: Estilo.textoSuave
                    font.family: Estilo.letra
                    font.pixelSize: 12
                }

                // El nombre. Un clic toca el aviso como quedó.
                Item {
                    Layout.topMargin: 8
                    Layout.preferredHeight: 34
                    Layout.preferredWidth: letrero.width
                    visible: raiz.nota >= 0

                    Row {
                        id: letrero
                        spacing: 1

                        Text {
                            text: raiz.nota < 0 ? "" : raiz.nombreNota(raiz.nota, raiz.menor).replace(/[♯♭]/, "")
                            color: Estilo.texto
                            font.family: Estilo.letraTitulos
                            font.pixelSize: 29
                            font.weight: Font.Bold
                        }

                        Image {
                            readonly property string cual: raiz.nota < 0 ? "" : raiz.nombreNota(raiz.nota, raiz.menor).slice(-1)
                            visible: cual === "♯" || cual === "♭"
                            source: !visible ? "" : Qt.resolvedUrl("../images/" + (cual === "♯" ? "sostenido" : "bemol") + ".png")
                            height: 27
                            fillMode: Image.PreserveAspectFit
                            y: -2
                        }
                    }

                    MouseArea {
                        anchors.fill: parent
                        anchors.margins: -5
                        cursorShape: Qt.PointingHandCursor
                        onClicked: raiz.llamar("Probar", [], "")
                    }

                    Accessible.role: Accessible.Button
                    Accessible.name: raiz.nombre
                    Accessible.description: Estilo.t("Oír el aviso en esta tonalidad", "Hear the notification in this key")
                    Accessible.onPressAction: raiz.llamar("Probar", [], "")
                }

                Text {
                    visible: raiz.nota >= 0
                    text: raiz.modo
                    color: Estilo.texto
                    font.family: Estilo.letra
                    font.pixelSize: 16
                }

                Text {
                    Layout.topMargin: 2
                    visible: text !== "" && raiz.nota >= 0
                    text: {
                        const c = raiz.pedida ? 0 : Math.round(raiz.estado.centesimas || 0);
                        return Math.abs(c) < 4 ? "" : (c > 0 ? "+" : "−") + Math.abs(c) + Estilo.t(" centésimas", " cents");
                    }
                    color: Estilo.cian
                    font.family: Estilo.letra
                    font.pixelSize: 12
                }

                Text {
                    Layout.topMargin: 8
                    Layout.fillWidth: true
                    visible: raiz.nota >= 0 && !raiz.pedida && !raiz.estado.error
                    text: (raiz.estado.acordes || []).map((a) => a[1]).join("  ")
                    color: Estilo.textoSuave
                    wrapMode: Text.WordWrap
                    font.family: Estilo.letra
                    font.pixelSize: 13
                    lineHeight: 1.12
                    Accessible.name: Estilo.t("Sus acordes: ", "Its chords: ") + text
                }

                Text {
                    visible: raiz.encendido && raiz.nota < 0
                    Layout.topMargin: 10
                    text: Estilo.t("Te escucho", "Listening")
                    color: Estilo.texto
                    font.family: Estilo.letraTitulos
                    font.pixelSize: 13
                    font.weight: Font.Bold
                }

                Text {
                    Layout.topMargin: 8
                    Layout.fillWidth: true
                    visible: text !== ""
                    text: {
                        if (raiz.estado.error) {
                            return raiz.estado.error;
                        }
                        if (!raiz.encendido) {
                            return Estilo.t("Los avisos pueden sonar en la tonalidad de tu canción. Enciéndelo y ponla, o elige una en la rueda.",
                                            "Notifications can sound in the key of your song. Turn it on and play it, or pick one on the wheel.");
                        }
                        return raiz.nota < 0 ? Estilo.t("Pon tu canción. En unos segundos sabré en qué tonalidad está.", "Play your song. In a few seconds I will know its key.") : "";
                    }
                    color: raiz.estado.error ? "#FFC46B" : Estilo.textoSuave
                    wrapMode: Text.WordWrap
                    elide: Text.ElideRight
                    maximumLineCount: 7
                    font.family: Estilo.letra
                    font.pixelSize: 12
                    lineHeight: 1.15
                }

                Item { Layout.fillHeight: true }

                RowLayout {
                    spacing: 9

                    Interruptor {
                        Layout.preferredWidth: 46
                        Layout.preferredHeight: 26
                        encendido: raiz.encendido
                        ocupado: raiz.ocupado
                        descripcion: Estilo.t("Sistema afinado", "Tuned System")
                        onCambiado: (valor) => raiz.pedir([valor ? "on" : "off"])
                    }

                    ColumnLayout {
                        spacing: 0

                        Text {
                            text: !raiz.encendido ? Estilo.t("Apagado", "Off") : raiz.fija ? Estilo.t("Fija", "Fixed") : Estilo.t("De oído", "By ear")
                            color: Estilo.texto
                            font.family: Estilo.letra
                            font.pixelSize: 12
                        }

                        Text {
                            id: vuelve
                            visible: raiz.encendido && raiz.fija && !raiz.pedida
                            text: Estilo.t("volver a oír", "listen again")
                            color: zonaVuelve.containsMouse || activeFocus ? Estilo.texto : Estilo.textoSuave
                            font.family: Estilo.letra
                            font.pixelSize: 12
                            font.underline: true
                            activeFocusOnTab: true

                            MouseArea {
                                id: zonaVuelve
                                anchors.fill: parent
                                anchors.margins: -6
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: raiz.soltar()
                            }

                            Keys.onReturnPressed: raiz.soltar()
                            Keys.onSpacePressed: raiz.soltar()
                            Accessible.role: Accessible.Button
                            Accessible.name: Estilo.t("Volver a reconocerla de oído", "Go back to finding it by ear")
                            Accessible.onPressAction: raiz.soltar()
                        }
                    }
                }
            }
        }

        Rueda {
            anchors.right: parent.right
            anchors.rightMargin: -11
            y: 12 + (parent.height - 30 - height) / 2
            nota: raiz.nota
            menor: raiz.menor
            fija: raiz.encendido && raiz.fija
            encendida: raiz.encendido
            parecido: raiz.estado.parecido || []
            calma: hoja.calma
            nombre: raiz.nombre
            onElegida: (n, esMenor) => raiz.elegir(n, esMenor)
            onSoltada: raiz.soltar()
        }
    }
}
