/*
    La boleta: cómo les fue a tus agentes en el examen, un renglón por encargo y una columna para cada quien. Desde
    aquí se le pide a uno que lo haga; mientras va, se llena sola.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo

Item {
    id: boleta

    required property QtObject luz
    property var datos: null                     // lo de examen.boleta(): las tareas, una columna por agente y el que va
    property var pilotos: []
    property bool quieto: false
    property string preguntando: ""              // a quién le vas a pedir el examen
    readonly property bool abierta: datos !== null
    readonly property color tinta: "#22302b"
    readonly property color verde: "#1f7a4d"
    readonly property color rojo: "#b0231a"
    readonly property var va: datos && datos.va && !datos.va.fallo ? datos.va : null
    // El que va se pone en su lugar: si ya tenía uno, lo reemplaza mientras tanto.
    readonly property var columnas: {
        const hechas = datos ? datos.columnas : [];
        if (!va) {
            return hechas;
        }
        const suya = { piloto: va.piloto, tareas: va.tareas, cifras: null, version: "", modelo: "", cuando: "" };
        return hechas.some((c) => c.piloto === va.piloto) ? hechas.map((c) => c.piloto === va.piloto ? suya : c) : hechas.concat([suya]).slice(-3);
    }
    readonly property var faltas: {
        const salida = [];
        for (const c of columnas) {
            for (const x of datos ? datos.tareas : []) {
                const suya = c.tareas[x.clave];
                if (suya && !suya.bien) {
                    salida.push({ que: x.titulo, quien: nombre(c.piloto), por: suya.motivo });
                }
            }
        }
        return salida;
    }
    readonly property real ancho: columnas.length > 2 ? 96 : 118
    signal pedida(string cual)
    signal parada()
    signal cerrada()
    signal golpe()

    visible: opacity > 0
    opacity: abierta ? 1 : 0
    Behavior on opacity { NumberAnimation { duration: boleta.quieto ? 0 : 160 } }
    onAbiertaChanged: {
        preguntando = "";
        if (abierta) {
            cierra.forceActiveFocus();
        }
    }

    function atras() {
        if (preguntando && !va) {
            preguntando = "";
        } else {
            cerrada();
        }
    }
    // Los sellos cambian: el teclado se va con el que sigue.
    onPreguntandoChanged: (preguntando ? empieza : cierra).forceActiveFocus()

    function nombre(cual) {
        const p = pilotos.find((x) => x.id === cual);
        return p ? p.nombre : cual;
    }

    // Como las pone quien califica: a mano y con plumón.
    component Marca: Item {
        property bool bien: true
        width: 24
        height: 22
        Rectangle { visible: parent.bien; x: 1; y: 12; width: 10; height: 3.4; radius: 1.7; rotation: 50; antialiasing: true; color: boleta.verde }
        Rectangle { visible: parent.bien; x: 5; y: 9; width: 19; height: 3.4; radius: 1.7; rotation: -57; antialiasing: true; color: boleta.verde }
        Rectangle { visible: !parent.bien; x: 2; y: 10; width: 19; height: 3.4; radius: 1.7; rotation: 47; antialiasing: true; color: boleta.rojo }
        Rectangle { visible: !parent.bien; x: 2; y: 10; width: 19; height: 3.4; radius: 1.7; rotation: -52; antialiasing: true; color: boleta.rojo }
    }

    Rectangle { anchors.fill: parent; color: "#a0050908" }
    MouseArea { anchors.fill: parent; hoverEnabled: true; onClicked: boleta.cerrada(); onWheel: (r) => r.accepted = true }

    Item {
        id: hoja
        readonly property real k: Math.min(1, (boleta.height - 40) / 805)

        anchors { horizontalCenter: parent.horizontalCenter; verticalCenter: parent.verticalCenter; verticalCenterOffset: boleta.abierta ? 0 : 60 }
        width: 650
        height: 805
        scale: k
        rotation: 0.5
        antialiasing: true
        Behavior on anchors.verticalCenterOffset { NumberAnimation { duration: boleta.quieto ? 0 : 260; easing.type: Easing.OutCubic } }

        Pieza { anchors.fill: parent; cual: "tabla"; luz: boleta.luz; donde: Qt.vector2d((boleta.width - 650) / 2, (boleta.height - 805) / 2); sombra: 0.6; despega: 0.8 }

        Rectangle {
            id: papel
            x: 48
            y: 74
            width: 554
            height: 702
            color: boleta.luz.tinta(Qt.rgba(0.965, 0.955, 0.915, 1), 0.7)
            antialiasing: true
            Image { anchors.fill: parent; source: "../papel/imagenes/papel-crema.webp"; fillMode: Image.Tile; opacity: 0.6 }
            Rectangle { anchors { left: parent.left; right: parent.right; top: parent.bottom } height: 5; gradient: Gradient { GradientStop { position: 0; color: "#50000000" } GradientStop { position: 1; color: "#00000000" } } }
            MouseArea { anchors.fill: parent }

            Text { x: 28; y: 24; text: Estilo.t("Examen para agentes", "Exam for agents"); color: boleta.tinta; font { family: "B612"; pixelSize: 23; bold: true } }
            Text { x: 28; y: 55; width: parent.width - 56; text: Estilo.t("Diez encargos iguales para todos. Los califican unas cuentas, no otra IA.", "Ten requests, the same for everyone, graded with sums and not by an AI."); wrapMode: Text.WordWrap; color: Qt.alpha(boleta.tinta, 0.75); font { family: "B612"; pixelSize: 13 } }

            // De quién es cada columna.
            Row {
                anchors { right: parent.right; rightMargin: 22; top: parent.top; topMargin: 84 }
                Repeater {
                    model: boleta.columnas
                    Column {
                        required property var modelData
                        width: boleta.ancho
                        Text { width: parent.width - 6; text: boleta.nombre(modelData.piloto); textFormat: Text.PlainText; elide: Text.ElideRight; color: boleta.tinta; font { family: "B612"; pixelSize: 14; bold: true } }
                        Text { width: parent.width - 6; text: modelData.cifras === null ? Estilo.t("ahora mismo", "right now") : modelData.modelo || modelData.version; textFormat: Text.PlainText; elide: Text.ElideRight; color: Qt.alpha(boleta.tinta, 0.75); font { family: "B612"; pixelSize: 11 } }
                        Text { width: parent.width - 6; text: modelData.cuando; textFormat: Text.PlainText; elide: Text.ElideRight; color: Qt.alpha(boleta.tinta, 0.75); font { family: "B612"; pixelSize: 11 } }
                    }
                }
            }
            Rectangle { x: 28; y: 133; width: parent.width - 56; height: 1.2; antialiasing: true; color: Qt.alpha(boleta.tinta, 0.4) }

            Flickable {
                id: rollo
                x: 28
                y: 136
                width: parent.width - 50
                height: parent.height - y - pie.height - 34
                contentHeight: todo.implicitHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds

                Column {
                    id: todo
                    width: rollo.width

                    Repeater {
                        model: boleta.datos ? boleta.datos.tareas : []
                        Item {
                            id: renglon
                            required property var modelData
                            required property int index
                            readonly property bool aqui: boleta.va !== null && boleta.va.clave === modelData.clave
                            width: todo.width
                            height: 32

                            Rectangle { anchors { fill: parent; rightMargin: 6; topMargin: 2; bottomMargin: 2 } visible: renglon.aqui; radius: 3; color: "#70ffe14d" }
                            Rectangle { anchors { left: parent.left; right: parent.right; rightMargin: 6; bottom: parent.bottom } height: 1.2; antialiasing: true; color: Qt.alpha(boleta.tinta, 0.13) }
                            Text { width: 20; anchors.verticalCenter: parent.verticalCenter; horizontalAlignment: Text.AlignRight; text: renglon.index + 1; color: Qt.alpha(boleta.tinta, 0.6); font { family: "B612"; pixelSize: 12 } }
                            Column {
                                x: 30
                                anchors.verticalCenter: parent.verticalCenter
                                width: parent.width - 30 - boleta.columnas.length * boleta.ancho - 8
                                spacing: -2
                                Text { width: parent.width; text: renglon.modelData.titulo; textFormat: Text.PlainText; elide: Text.ElideRight; color: boleta.tinta; font { family: "B612"; pixelSize: 14 } }
                                Text { width: parent.width; text: renglon.modelData.mide; textFormat: Text.PlainText; elide: Text.ElideRight; color: Qt.alpha(boleta.tinta, 0.68); font { family: "B612"; pixelSize: 11 } }
                            }
                            Row {
                                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                                Repeater {
                                    model: boleta.columnas
                                    Item {
                                        id: celda
                                        required property var modelData
                                        required property int index
                                        readonly property var suya: modelData.tareas[renglon.modelData.clave] || null
                                        width: boleta.ancho
                                        height: 30
                                        Marca { y: 3; visible: celda.suya !== null; bien: celda.suya !== null && celda.suya.bien; rotation: (renglon.index * 7 + celda.index * 5) % 9 - 4 }
                                        Text { x: 32; anchors.verticalCenter: parent.verticalCenter; text: celda.suya ? celda.suya.tiempo : renglon.aqui && boleta.va.piloto === celda.modelData.piloto ? "…" : ""; color: boleta.tinta; font { family: "Kalam"; pixelSize: 18 } }
                                        Accessible.role: Accessible.StaticText
                                        Accessible.name: celda.suya ? renglon.modelData.titulo + ", " + boleta.nombre(celda.modelData.piloto) + ": " + (celda.suya.bien ? Estilo.t("bien", "right") : celda.suya.motivo) : ""
                                    }
                                }
                            }
                        }
                    }

                    Text {
                        x: 30
                        width: todo.width - 60
                        topPadding: 22
                        visible: boleta.abierta && boleta.columnas.length === 0
                        text: Estilo.t("Todavía nadie lo ha hecho. Pídeselo a uno y esta hoja se va llenando.", "Nobody has taken it yet. Ask one of them and this sheet fills in as it goes.")
                        wrapMode: Text.WordWrap
                        lineHeight: 1.1
                        color: "#4d4a45"
                        font { family: "Kalam"; pixelSize: 19 }
                    }

                    // La calificación, encerrada en rojo.
                    Item {
                        width: todo.width
                        height: 82
                        visible: boleta.columnas.length > 0
                        Column {
                            x: 30
                            y: 14
                            spacing: 5
                            Text { height: 24; verticalAlignment: Text.AlignVCenter; text: Estilo.t("Quedaron bien", "Done right"); color: boleta.tinta; font { family: "B612"; pixelSize: 14; bold: true } }
                            Text { text: Estilo.t("Tiempo y pasos", "Time and steps"); color: Qt.alpha(boleta.tinta, 0.75); font { family: "B612"; pixelSize: 12 } }
                        }
                        Row {
                            anchors { right: parent.right; top: parent.top; topMargin: 10 }
                            Repeater {
                                model: boleta.columnas
                                Item {
                                    id: total
                                    required property var modelData
                                    width: boleta.ancho
                                    height: 66
                                    Rectangle { x: -7; y: 1; width: nota.implicitWidth + 15; height: 32; radius: 16; rotation: -3; antialiasing: true; visible: total.modelData.cifras !== null; color: "transparent"; border { width: 2.4; color: Qt.alpha(boleta.rojo, 0.85) } }
                                    Text { id: nota; y: 1; height: 32; verticalAlignment: Text.AlignVCenter; text: total.modelData.cifras ? total.modelData.cifras.bien : ""; color: boleta.rojo; font { family: "Kalam"; pixelSize: 21; bold: true } }
                                    Text { y: 38; width: parent.width - 6; text: total.modelData.cifras ? total.modelData.cifras.tiempo + "  ·  " + total.modelData.cifras.pasos : ""; elide: Text.ElideRight; color: boleta.tinta; font { family: "Kalam"; pixelSize: 16 } }
                                }
                            }
                        }
                    }
                    Repeater {
                        model: boleta.faltas
                        Text {
                            required property var modelData
                            x: 30
                            width: todo.width - 44
                            bottomPadding: 5
                            text: modelData.que + (boleta.columnas.length > 1 ? " (" + modelData.quien + ")" : "") + ": " + modelData.por
                            textFormat: Text.PlainText
                            wrapMode: Text.WordWrap
                            color: boleta.rojo
                            font { family: "B612"; pixelSize: 12 }
                        }
                    }
                }
            }
            Rectangle { x: papel.width - 14; y: rollo.y + rollo.visibleArea.yPosition * rollo.height; width: 4; height: rollo.visibleArea.heightRatio * rollo.height; radius: 2; color: Qt.alpha(boleta.tinta, 0.35); visible: rollo.visibleArea.heightRatio < 1 }

            // Lo que se puede hacer.
            Column {
                id: pie
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 28; rightMargin: 28; bottomMargin: 22 }
                spacing: 10

                Text {
                    width: parent.width
                    visible: text !== ""
                    horizontalAlignment: Text.AlignHCenter
                    text: boleta.va ? (boleta.va.n ? Estilo.t("%1 va en el %2 de %3. Puedes salir de aquí: sigue solo.", "%1 is on %2 of %3. You can leave: it carries on by itself.").arg(boleta.nombre(boleta.va.piloto)).arg(boleta.va.n).arg(boleta.va.de) : Estilo.t("Llamando a %1…", "Calling %1…").arg(boleta.nombre(boleta.va.piloto)))
                        : boleta.preguntando ? Estilo.t("Son diez encargos y los hace %1 con tu cuenta: gasta lo que gaste ahí. No toca tus archivos ni tus cabinas.", "That is ten requests, done by %1 with your account: it spends whatever it spends there. It does not touch your files or your booths.").arg(boleta.nombre(boleta.preguntando))
                        : boleta.datos && boleta.datos.va ? boleta.datos.va.fallo
                        : !boleta.pilotos.some((p) => p.hay) ? Estilo.t("Para hacerlo hace falta un agente que la cabina sepa despertar: %1.", "It takes an agent the booth knows how to wake up: %1.").arg(boleta.pilotos.map((p) => p.nombre).join(Estilo.t(" o ", " or "))) : ""
                    textFormat: Text.PlainText
                    wrapMode: Text.WordWrap
                    lineHeight: 1.12
                    color: !boleta.va && !boleta.preguntando && boleta.datos && boleta.datos.va ? boleta.rojo : boleta.tinta
                    font { family: "B612"; pixelSize: 14 }
                }
                Row {
                    anchors.horizontalCenter: parent.horizontalCenter
                    spacing: 12
                    Repeater {
                        model: boleta.va || boleta.preguntando ? [] : boleta.pilotos.filter((p) => p.hay)
                        Sello {
                            required property var modelData
                            required property int index
                            width: 28 + texto.length * 9.6
                            texto: Estilo.t("EXAMEN A %1", "EXAM FOR %1").arg(modelData.nombre.split(" ")[0].toUpperCase())
                            tinta: "#1d3a7a"
                            giro: index % 2 ? 1.6 : -2
                            onTocado: boleta.preguntando = modelData.id
                        }
                    }
                    Sello { id: empieza; visible: boleta.preguntando !== "" && !boleta.va; texto: Estilo.t("EMPEZAR", "START"); tinta: boleta.verde; giro: -2; onTocado: { boleta.golpe(); boleta.pedida(boleta.preguntando); boleta.preguntando = ""; } }
                    Sello { visible: boleta.preguntando !== "" && !boleta.va; texto: Estilo.t("AHORA NO", "NOT NOW"); tinta: "#9a6206"; giro: 1.5; onTocado: boleta.preguntando = "" }
                    Sello { visible: boleta.va !== null; texto: Estilo.t("PARARLO", "STOP IT"); tinta: boleta.rojo; giro: -1.6; onTocado: { boleta.golpe(); boleta.parada(); } }
                    Sello { id: cierra; visible: boleta.preguntando === "" || boleta.va !== null; width: 122; texto: Estilo.t("CERRAR", "CLOSE"); tinta: "#3b4a44"; giro: 1; onTocado: boleta.cerrada() }
                }
            }
        }
    }
    Keys.onEscapePressed: atras()
}
