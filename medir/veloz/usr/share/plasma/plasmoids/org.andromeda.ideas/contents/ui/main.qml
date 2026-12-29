/*
    Grabadora de ideas de Andromeda.

    Un toque y graba del micrófono (FLAC de 24 bits en Música/Ideas, con
    /usr/libexec/andromeda-ideas); otro toque y la guarda. Las ideas recientes se
    escuchan con un clic; doble clic (o F2) les cambia el nombre y Supr las manda a la
    papelera. Abajo, la cinta de «Se me fue» (SeMeFue.qml) guarda lo último que tocaste
    aunque no estuvieras grabando. Nada sale del equipo.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

PlasmoidItem {
    id: raiz

    readonly property string ayudante: "/usr/libexec/andromeda-ideas"
    property bool grabando: false
    property bool esperando: false
    property real inicio: 0
    property real transcurrido: 0
    property var ideas: []
    property int total: 0
    property string carpeta: ""
    property string aviso: ""
    property string reproduciendo: ""
    property real avance: 0
    property string editando: ""

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "media-record"
    toolTipMainText: Estilo.t("Grabadora de ideas", "Idea recorder")
    toolTipSubText: grabando ? Estilo.t("Grabando…", "Recording…") : Estilo.t("Un toque para grabar", "One touch to record")

    // Comillas para la terminal: cada argumento va entre comillas simples.
    function comillas(texto) {
        return "'" + String(texto).replace(/'/g, "'\\''") + "'";
    }

    function pedir(...argumentos) {
        ordenes.connectSource([ayudante].concat(argumentos).map(comillas).join(" "));
    }

    function alternar() {
        if (esperando) {
            return;
        }
        esperando = true;
        aviso = "";
        if (grabando) {
            pedir("parar");
        } else {
            callar();
            pedir("grabar");
        }
    }

    function escuchar(idea) {
        if (grabando) {
            return;
        }
        if (reproduciendo === idea.ruta) {
            callar();
            return;
        }
        reproduciendo = idea.ruta;
        avance = 0;
        reproductor.active = true;
        reproductor.item.source = "file://" + idea.ruta.split("/").map(encodeURIComponent).join("/");
        reproductor.item.play();
    }

    function callar() {
        if (reproductor.item) {
            reproductor.item.stop();
        }
    }

    function mostrarAviso(texto) {
        aviso = texto;
        borrarAviso.restart();
    }

    function recibir(datos) {
        if (datos.error) {
            mostrarAviso(datos.error);
        }
        if (datos.ideas !== undefined) {
            ideas = datos.ideas;
            total = datos.total || 0;
            carpeta = datos.carpeta || "";
            const actual = datos.grabando;
            grabando = !!actual;
            if (actual) {
                inicio = actual.inicio;
            }
            return;
        }
        if (datos.grabando === true) {
            grabando = true;
            inicio = datos.inicio;
            transcurrido = Date.now() / 1000 - inicio;
        } else if (datos.grabando === false) {
            grabando = false;
            if (datos.descartada) {
                mostrarAviso(Estilo.t("Muy corta: no se guardó.", "Too short: not saved."));
            }
            pedir("lista", "3");
        } else if (datos.ruta !== undefined) {
            // Renombrada o en la papelera.
            pedir("lista", "3");
        }
    }

    Component.onCompleted: pedir("lista", "3")

    P5Support.DataSource {
        id: ordenes
        engine: "executable"
        connectedSources: []
        onNewData: (fuente, datos) => {
            ordenes.disconnectSource(fuente);
            raiz.esperando = false;
            try {
                raiz.recibir(JSON.parse(String(datos["stdout"] || "").trim() || "{}"));
            } catch (e) {
                raiz.mostrarAviso(Estilo.t("La grabadora no respondió.", "The recorder did not answer."));
            }
        }
    }

    Timer {
        interval: 250
        repeat: true
        running: raiz.grabando
        triggeredOnStart: true
        onTriggered: raiz.transcurrido = Math.max(0, Date.now() / 1000 - raiz.inicio)
    }

    // Por si se graban o borran ideas desde otro lado (el explorador de archivos).
    Timer {
        interval: 60000
        repeat: true
        running: !raiz.grabando
        onTriggered: raiz.pedir("lista", "3")
    }

    Timer {
        id: borrarAviso
        interval: 5000
        onTriggered: raiz.aviso = ""
    }

    Loader {
        id: reproductor
        active: false
        source: "Reproductor.qml"
    }

    Connections {
        target: reproductor.item
        function onAvanzo(cuanto) {
            raiz.avance = cuanto;
        }
        function onTermino() {
            raiz.reproduciendo = "";
            raiz.avance = 0;
        }
    }

    fullRepresentation: Item {
        Layout.preferredWidth: 384
        Layout.preferredHeight: 248
        Layout.minimumWidth: 330
        Layout.minimumHeight: 196

        Tarjeta {
            id: tarjeta
            anchors.fill: parent
            anchors.margins: 12
            anchors.bottomMargin: 18

            // Cuántas ideas caben sobre la cinta (los widgets puestos antes son más bajos).
            readonly property int caben: Math.max(1, Math.min(3, Math.floor((height - 2 * (6 + relleno) - cinta.height - 8 - 24) / 36)))

            SeMeFue {
                id: cinta
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                height: implicitHeight
                onGuardada: raiz.pedir("lista", "3")
            }

            RowLayout {
                anchors { left: parent.left; right: parent.right; top: parent.top; bottom: cinta.top; bottomMargin: 8 }
                spacing: 16

                ColumnLayout {
                    Layout.preferredWidth: 96
                    Layout.fillHeight: true
                    spacing: 6

                    // El botón: una gota que late al acercarse y mientras graba, cuando muestra el cuadro
                    // de parar. En reposo no se mueve nada: un latido sin fin tendría a la tarjeta de video
                    // redibujando el escritorio todo el día.
                    Item {
                        id: boton
                        readonly property bool late: raiz.grabando || area.containsMouse || activeFocus
                        Layout.preferredWidth: 80
                        Layout.preferredHeight: 80
                        Layout.alignment: Qt.AlignHCenter
                        activeFocusOnTab: true

                        Rectangle {
                            id: halo
                            anchors.centerIn: parent
                            width: 72
                            height: 72
                            radius: 36
                            color: "transparent"
                            border.width: 3
                            border.color: Estilo.rosa
                            visible: boton.late

                            SequentialAnimation on scale {
                                loops: Animation.Infinite
                                running: boton.late
                                NumberAnimation { from: 1; to: 1.3; duration: raiz.grabando ? 1000 : 1600; easing.type: Easing.OutCubic }
                                PauseAnimation { duration: raiz.grabando ? 0 : 400 }
                            }
                            SequentialAnimation on opacity {
                                loops: Animation.Infinite
                                running: boton.late
                                NumberAnimation { from: raiz.grabando ? 0.8 : 0.5; to: 0; duration: raiz.grabando ? 1000 : 1600; easing.type: Easing.OutCubic }
                                PauseAnimation { duration: raiz.grabando ? 0 : 400 }
                            }
                        }

                        Image {
                            anchors.centerIn: parent
                            width: 72
                            height: 72
                            source: Estilo.imagen("grabar")
                            scale: area.pressed ? 0.94 : (area.containsMouse ? 1.03 : 1)
                            Behavior on scale { NumberAnimation { duration: 120 } }
                        }

                        Rectangle {
                            anchors.centerIn: parent
                            width: 22
                            height: 22
                            radius: 5
                            visible: raiz.grabando
                            color: "#FFF5F2"
                            border.color: Qt.rgba(0.35, 0.04, 0.1, 0.4)
                        }

                        Rectangle {
                            anchors.fill: parent
                            anchors.margins: 2
                            radius: width / 2
                            color: "transparent"
                            border.width: 2
                            border.color: Estilo.cian
                            visible: boton.activeFocus
                        }

                        MouseArea {
                            id: area
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: raiz.alternar()
                        }

                        Keys.onSpacePressed: raiz.alternar()
                        Keys.onReturnPressed: raiz.alternar()
                        Accessible.role: Accessible.Button
                        Accessible.name: raiz.grabando ? Estilo.t("Parar y guardar la idea", "Stop and save the idea")
                                                       : Estilo.t("Grabar idea", "Record an idea")
                        Accessible.onPressAction: raiz.alternar()
                    }

                    Text {
                        Layout.alignment: Qt.AlignHCenter
                        text: raiz.grabando ? Estilo.t("Grabando…", "Recording…") : Estilo.t("Grabar idea", "Record idea")
                        color: raiz.grabando ? Estilo.rosa : Estilo.textoSuave
                        font.family: Estilo.letra
                        font.pixelSize: 12
                    }

                    Text {
                        Layout.alignment: Qt.AlignHCenter
                        text: {
                            const s = Math.floor(raiz.grabando ? raiz.transcurrido : 0);
                            return String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0");
                        }
                        color: Estilo.texto
                        font.family: Estilo.letra
                        font.pixelSize: 15
                        font.weight: Font.DemiBold
                        font.features: { "tnum": 1 }
                    }

                    Item { Layout.fillHeight: true }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    spacing: 6

                    RowLayout {
                        Layout.fillWidth: true

                        Etiqueta {
                            Layout.fillWidth: true
                            text: Estilo.t("Ideas recientes", "Recent ideas")
                        }

                        Boton {
                            icono: "folder-music-symbolic"
                            descripcion: Estilo.t("Abrir la carpeta de ideas", "Open the ideas folder")
                            redondo: true
                            implicitHeight: 24
                            color: "transparent"
                            visible: raiz.carpeta !== ""
                            onClicked: Qt.openUrlExternally("file://" + raiz.carpeta.split("/").map(encodeURIComponent).join("/"))
                        }
                    }

                    Repeater {
                        model: raiz.ideas.slice(0, tarjeta.caben)

                        Rectangle {
                            id: fila

                            required property var modelData
                            required property int index
                            readonly property bool sonando: raiz.reproduciendo === modelData.ruta
                            readonly property bool renombrando: raiz.editando === modelData.ruta

                            Layout.fillWidth: true
                            Layout.preferredHeight: 30
                            radius: 10
                            color: zona.containsMouse || activeFocus ? Estilo.velo(0.11) : Estilo.hueco
                            border.width: activeFocus ? 2 : 0
                            border.color: Estilo.cian
                            activeFocusOnTab: true
                            clip: true

                            function renombrar() {
                                raiz.editando = modelData.ruta;
                                campo.text = modelData.nombre;
                                campo.selectAll();
                                campo.forceActiveFocus();
                            }

                            // Lo que lleva sonando, en cian que pasa a violeta.
                            Rectangle {
                                visible: fila.sonando
                                width: parent.width * raiz.avance
                                height: parent.height
                                radius: parent.radius
                                opacity: 0.4
                                gradient: Gradient {
                                    orientation: Gradient.Horizontal
                                    GradientStop { position: 0; color: Estilo.cian }
                                    GradientStop { position: 1; color: Estilo.violeta }
                                }
                            }

                            Text {
                                anchors.left: parent.left
                                anchors.right: duracion.left
                                anchors.leftMargin: 10
                                anchors.rightMargin: 8
                                anchors.verticalCenter: parent.verticalCenter
                                visible: !fila.renombrando
                                text: fila.modelData.nombre
                                color: fila.sonando ? Estilo.cian : Estilo.texto
                                font.family: Estilo.letra
                                font.pixelSize: 13
                                elide: Text.ElideRight
                            }

                            TextInput {
                                id: campo
                                anchors.left: parent.left
                                anchors.right: duracion.left
                                anchors.leftMargin: 10
                                anchors.rightMargin: 8
                                anchors.verticalCenter: parent.verticalCenter
                                visible: fila.renombrando
                                color: Estilo.texto
                                selectionColor: Estilo.violeta
                                selectedTextColor: "white"
                                font.family: Estilo.letra
                                font.pixelSize: 13
                                maximumLength: 80
                                onAccepted: {
                                    if (text.trim() !== "" && text !== fila.modelData.nombre) {
                                        raiz.pedir("renombrar", fila.modelData.ruta, text);
                                    }
                                    raiz.editando = "";
                                }
                                onActiveFocusChanged: if (!activeFocus && fila.renombrando) raiz.editando = ""
                                Keys.onEscapePressed: raiz.editando = ""
                            }

                            Text {
                                id: duracion
                                anchors.right: parent.right
                                anchors.rightMargin: 10
                                anchors.verticalCenter: parent.verticalCenter
                                text: fila.modelData.segundos >= 0 ? Estilo.minutos(fila.modelData.segundos) : "—"
                                color: Estilo.textoSuave
                                font.family: Estilo.letra
                                font.pixelSize: 12
                                font.features: { "tnum": 1 }
                            }

                            MouseArea {
                                id: zona
                                anchors.fill: parent
                                enabled: !fila.renombrando
                                hoverEnabled: true
                                cursorShape: raiz.grabando ? Qt.ArrowCursor : Qt.PointingHandCursor
                                onClicked: raiz.escuchar(fila.modelData)
                                onDoubleClicked: fila.renombrar()
                            }

                            Keys.onSpacePressed: raiz.escuchar(modelData)
                            Keys.onReturnPressed: raiz.escuchar(modelData)
                            Keys.onPressed: (evento) => {
                                if (evento.key === Qt.Key_F2) {
                                    fila.renombrar();
                                    evento.accepted = true;
                                } else if (evento.key === Qt.Key_Delete) {
                                    if (fila.sonando) {
                                        raiz.callar();
                                    }
                                    raiz.pedir("papelera", modelData.ruta);
                                    evento.accepted = true;
                                }
                            }
                            Accessible.role: Accessible.Button
                            Accessible.name: modelData.nombre + ", " + duracion.text
                            Accessible.description: Estilo.t("Clic para escuchar. F2 para cambiar el nombre. Supr para mandarla a la papelera.",
                                                             "Click to listen. F2 to rename. Delete to move it to the trash.")
                            Accessible.onPressAction: raiz.escuchar(modelData)
                        }
                    }

                    Text {
                        Layout.fillWidth: true
                        visible: raiz.ideas.length === 0
                        text: Estilo.t("Toca el botón y canta, silba o toca: tus ideas quedan en Música/Ideas.",
                                       "Touch the button and sing, whistle or play: your ideas stay in Music/Ideas.")
                        color: Estilo.textoTenue
                        font.family: Estilo.letra
                        font.pixelSize: 12
                        wrapMode: Text.Wrap
                    }

                    Item { Layout.fillHeight: true }

                    Text {
                        Layout.fillWidth: true
                        readonly property int faltan: raiz.total - Math.min(raiz.ideas.length, tarjeta.caben)
                        visible: raiz.aviso !== "" || faltan > 0
                        text: raiz.aviso !== "" ? raiz.aviso
                                                : Estilo.t("y " + faltan + " más en la carpeta", "and " + faltan + " more in the folder")
                        color: raiz.aviso !== "" ? Estilo.rosa : Estilo.textoTenue
                        font.family: Estilo.letra
                        font.pixelSize: 11
                        elide: Text.ElideRight
                    }
                }
            }
        }
    }
}
