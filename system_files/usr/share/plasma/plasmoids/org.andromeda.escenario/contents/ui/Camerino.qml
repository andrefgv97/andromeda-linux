/*
    El camerino: la tapa de un estuche de gira con lo que se revisa antes de salir. El
    repertorio, escrito con plumón y pegado con cinta; el escenario en miniatura, con los
    visuales de verdad; un gobo para cada visual; las pantallas, y el botón.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.andromeda.estilo

Item {
    id: camerino

    property var modo
    readonly property string plumon: "Permanent Marker"
    property bool agregando: false
    readonly property var pantallas: Qt.application.screens
    readonly property int pendientes: modo.avisos.filter((a) => a.motivo === "al_tocar").length
    readonly property int faltan: modo.avisos.length - pendientes
    readonly property string informe: {
        if (modo.error) {
            return modo.error;
        }
        if (!modo.listo) {
            return Estilo.t("Revisando el repertorio…", "Checking the setlist…");
        }
        const datos = [];
        if (modo.audio.grabando) {
            datos.push(Estilo.t("Grabación en curso", "Recording in progress"));
        }
        if (modo.audio.salida === false) {
            datos.push(Estilo.t("Revisa la salida de audio", "Check audio output"));
        } else if (modo.faltaFuente) {
            datos.push(Estilo.t("Visuales sin señal", "Visuals offline"));
        }
        if (faltan) {
            datos.push(Estilo.t("Sin letra", "No lyrics") + " " + faltan);
        }
        if (pendientes) {
            datos.push(Estilo.t("Lectura al tocar", "Read on demand") + " " + pendientes);
        }
        if (!datos.length) {
            datos.push(Estilo.t("Letras en memoria", "Lyrics in memory") + " " + modo.canciones.length);
            datos.push(Estilo.t("Salida conectada", "Output connected"));
        }
        return datos.join("  ·  ");
    }
    readonly property bool hayTelon: {
        for (let i = 0; i < pantallas.length; ++i) {
            if (modo.papelDe(pantallas[i], pantallas) === "telon") {
                return true;
            }
        }
        return false;
    }

    width: 1080
    height: 700
    focus: true

    // En escena, esta ventana también obedece las teclas del atril.
    Keys.onPressed: (e) => { if (modo.enEscena && !agregando) { modo.tecla(e); } }
    Connections {
        target: camerino.modo
        function onEnEscenaChanged() { if (camerino.modo.enEscena) { camerino.forceActiveFocus(); } }
    }

    function img(nombre) {
        return Qt.resolvedUrl("../images/" + nombre);
    }

    function titulos() {
        return modo.canciones.map((c) => c.titulo);
    }

    Image {
        x: 20
        y: 20
        width: 1040
        height: 660
        source: camerino.img("estuche.webp")
    }

    // ── El repertorio ────────────────────────────────────────────────────────
    Item {
        id: hoja
        x: 56
        y: 58
        width: 364
        height: 566
        rotation: -0.7

        Image {
            x: -18
            y: -18
            width: 400
            height: 602
            source: camerino.img("papel.webp")
        }

        Text {
            id: rotulo
            x: 30
            y: 26
            text: Estilo.t("Repertorio", "Setlist")
            color: "#B3202E"
            font.family: camerino.plumon
            font.pixelSize: 32
            rotation: -1.2
        }
        Text {
            id: retomar
            x: 215
            y: 34
            width: 135
            visible: !!camerino.modo.pausa && !camerino.modo.enEscena
            text: visible ? Estilo.t("Retomar ", "Resume ") + (camerino.modo.pausa.numero + 1) : ""
            font.family: camerino.plumon
            font.pixelSize: 18
            color: activeFocus || retoma.containsMouse ? "#9A1421" : "#283783"
            font.underline: true
            activeFocusOnTab: visible
            function seguir() { camerino.modo.salir(true); }
            Keys.onReturnPressed: seguir()
            Keys.onSpacePressed: seguir()
            MouseArea {
                id: retoma
                anchors.fill: parent
                anchors.margins: -5
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: retomar.seguir()
            }
            Accessible.role: Accessible.Button
            Accessible.name: text
            Accessible.onPressAction: seguir()
        }

        // Subrayado a mano: dos trazos que no salen iguales.
        Repeater {
            model: [[31, 70, 1.04, -1.0], [38, 75, 0.88, -0.3]]
            Rectangle {
                required property var modelData
                x: modelData[0]; y: modelData[1]; width: modelData[2] * rotulo.contentWidth; height: 2.6; radius: 1.3
                rotation: modelData[3]
                color: "#B3202E"
                opacity: 0.85
                antialiasing: true
            }
        }

        ListView {
            id: lista
            x: 22
            y: 90
            width: 324
            height: 404
            clip: true
            model: camerino.modo.canciones
            boundsBehavior: Flickable.StopAtBounds
            interactive: contentHeight > height
            readonly property real renglon: Math.max(30, Math.min(46, height / Math.max(1, count)))
            property int llevo: -1               // la que se arrastra y dónde caería
            property int lugar: -1
            activeFocusOnTab: count > 0

            function mover(de, a) {
                if (a >= 0 && a < count && a !== de) {
                    const t = camerino.titulos();
                    t.splice(a, 0, t.splice(de, 1)[0]);
                    camerino.modo.ordenar(t);
                }
            }
            function quitar(cual) {
                const t = camerino.titulos();
                t.splice(cual, 1);
                camerino.modo.ordenar(t);
            }

            // Con el teclado: flechas para elegir, Ctrl y flechas para moverla, Supr para tacharla.
            Keys.onPressed: (e) => {
                const aqui = camerino.modo.numero, paso = e.key === Qt.Key_Down ? 1 : e.key === Qt.Key_Up ? -1 : 0;
                if (paso !== 0 && e.modifiers & Qt.ControlModifier) {
                    mover(aqui, aqui + paso);
                    camerino.modo.numero = Math.max(0, Math.min(count - 1, aqui + paso));
                } else if (paso !== 0) {
                    camerino.modo.ir(Math.max(0, Math.min(count - 1, aqui + paso)));
                } else if (e.key === Qt.Key_Delete) {
                    quitar(aqui);
                } else {
                    return;
                }
                e.accepted = true;
            }

            delegate: Item {
                id: cancion
                required property var modelData
                required property int index
                readonly property bool empieza: index === camerino.modo.numero
                readonly property bool pendiente: camerino.modo.avisos.some((a) => a.numero === index)
                width: lista.width
                height: lista.renglon
                z: arrastra.drag.active ? 5 : 0

                // Las demás le hacen lugar a la que se arrastra.
                transform: Translate {
                    y: lista.llevo < 0 || cancion.index === lista.llevo ? 0
                        : cancion.index > lista.llevo && cancion.index <= lista.lugar ? -lista.renglon
                        : cancion.index < lista.llevo && cancion.index >= lista.lugar ? lista.renglon : 0
                    Behavior on y { enabled: lista.llevo >= 0; NumberAnimation { duration: 130; easing.type: Easing.OutCubic } }
                }

                Item {
                    id: escrito
                    width: parent.width
                    height: parent.height
                    rotation: arrastra.drag.active ? 1.5 : [0.4, -0.5, 0.2, -0.3, 0.6, -0.2, 0.3][cancion.index % 7]
                    scale: arrastra.drag.active ? 1.04 : 1

                    // Con resaltador, por donde empieza el concierto.
                    Rectangle {
                        visible: cancion.empieza
                        border.width: lista.activeFocus ? 2 : 0
                        border.color: "#B3202E"
                        x: 2
                        y: parent.height * 0.24
                        width: Math.min(parent.width - 24, linea.x + linea.contentWidth + 12)
                        height: parent.height * 0.62
                        radius: 3
                        rotation: -0.4
                        color: "#FFE14D"
                        opacity: 0.62
                        antialiasing: true
                    }

                    Text {
                        id: linea
                        x: 10
                        anchors.verticalCenter: parent.verticalCenter
                        width: parent.width - 50
                        text: (cancion.index + 1) + ".  " + (cancion.pendiente ? "!  " : "") + cancion.modelData.titulo
                        textFormat: Text.PlainText
                        color: cancion.pendiente ? "#8A1A25" : "#211A2E"
                        font.family: camerino.plumon
                        font.pixelSize: Math.min(25, lista.renglon * 0.60)
                        fontSizeMode: Text.HorizontalFit
                        minimumPixelSize: 15
                        elide: Text.ElideRight
                    }
                }

                MouseArea {
                    id: arrastra
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: drag.active ? Qt.ClosedHandCursor : Qt.PointingHandCursor
                    drag.target: escrito
                    drag.axis: Drag.YAxis
                    drag.threshold: 6
                    onClicked: camerino.modo.ir(cancion.index)
                    onPositionChanged: {
                        if (drag.active) {
                            lista.llevo = cancion.index;
                            lista.lugar = Math.max(0, Math.min(lista.count - 1, cancion.index + Math.round(escrito.y / lista.renglon)));
                        }
                    }
                    onReleased: {
                        const a = lista.llevo === cancion.index ? lista.lugar : cancion.index;
                        lista.llevo = -1;
                        escrito.y = 0;
                        lista.mover(cancion.index, a);
                    }
                    onCanceled: { lista.llevo = -1; escrito.y = 0; }
                }

                // Tachar.
                Text {
                    anchors.right: parent.right
                    anchors.rightMargin: 8
                    anchors.verticalCenter: parent.verticalCenter
                    visible: arrastra.containsMouse || tacha.containsMouse
                    text: "✗"
                    color: "#B3202E"
                    font.pixelSize: 19
                    MouseArea {
                        id: tacha
                        anchors.fill: parent
                        anchors.margins: -9
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: lista.quitar(cancion.index)
                    }
                }

                Accessible.role: Accessible.ListItem
                Accessible.name: (index + 1) + ". " + modelData.titulo + (pendiente ? Estilo.t(", letra sin precargar", ", lyrics not preloaded") : "")
                Accessible.onPressAction: camerino.modo.ir(index)
            }
        }

        // Sin canciones: cómo se llena.
        Text {
            x: 30
            y: 112
            width: 300
            visible: camerino.modo.listo && camerino.modo.canciones.length === 0
            text: Estilo.t("Aquí van tus canciones.\n\nPon sus letras en Música/Letras, en .txt, .lrc o .cho (con acordes), y aparecen solas.", "Your songs go here.\n\nPut their lyrics in Music/Lyrics as .txt, .lrc or .cho (with chords) and they show up.")
            color: "#3A3348"
            font.family: camerino.plumon
            font.pixelSize: 19
            wrapMode: Text.WordWrap
        }

        Row {
            x: 28
            y: 508
            spacing: 22

            Repeater {
                model: [[Estilo.t("+ canción", "+ song"), () => { camerino.agregando = true; }], [Estilo.t("mis letras", "my lyrics"), () => { abre.pedir(["sh", "-c", "mkdir -p \"$1\" && xdg-open \"$1\"", "sh", camerino.modo.carpeta]); }]]

                Text {
                    id: accion
                    required property var modelData
                    text: modelData[0]
                    color: zona.containsMouse || activeFocus ? "#B3202E" : "#3D4FA8"
                    font.family: camerino.plumon
                    font.pixelSize: 19
                    font.underline: zona.containsMouse || activeFocus
                    activeFocusOnTab: true
                    MouseArea { id: zona; anchors.fill: parent; anchors.margins: -7; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: accion.modelData[1]() }
                    Keys.onReturnPressed: modelData[1]()
                    Keys.onSpacePressed: modelData[1]()
                    Accessible.role: Accessible.Button
                    Accessible.name: text
                    Accessible.onPressAction: modelData[1]()
                }
            }
        }
        Ordenes { id: abre }
    }

    // ── El letrero ───────────────────────────────────────────────────────────
    Item {
        x: 474
        y: 54
        width: 248
        height: 76

        Image { x: -18; y: -18; width: 284; height: 112; source: camerino.img("letrero.png") }
        Image {
            x: -18; y: -18; width: 284; height: 112
            source: camerino.img("letrero-luz.png")
            opacity: camerino.modo.enEscena ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 260 } }
        }
        Text {
            anchors.centerIn: parent
            text: Estilo.t("en escena", "on stage")
            color: camerino.modo.enEscena ? "#FFF6EA" : "#6E1B22"
            font.family: Estilo.letraTitulos
            font.weight: Font.Bold
            font.pixelSize: 21
            font.letterSpacing: 2
        }
    }

    ColumnLayout {
        x: 744
        y: 54
        width: 286
        height: 76
        spacing: 5

        RowLayout {
            Layout.fillWidth: true

            Text {
                Layout.fillWidth: true
                text: Estilo.t("Modo Escenario", "Stage Mode")
                color: "#FFFFFF"
                font.family: Estilo.letraTitulos
                font.weight: Font.Bold
                font.pixelSize: 14
            }
            Text {
                id: revisar
                visible: !camerino.modo.enEscena
                text: Estilo.t("Revisar", "Recheck")
                color: activeFocus || zonaRevisar.containsMouse ? "#FFFFFF" : "#94EBFF"
                font.underline: true
                font.family: Estilo.letra
                font.pixelSize: 14
                activeFocusOnTab: visible
                MouseArea {
                    id: zonaRevisar
                    anchors.fill: parent
                    anchors.margins: -6
                    cursorShape: Qt.PointingHandCursor
                    hoverEnabled: true
                    onClicked: camerino.modo.releer()
                }
                Keys.onReturnPressed: camerino.modo.releer()
                Keys.onSpacePressed: camerino.modo.releer()
                Accessible.role: Accessible.Button
                Accessible.name: Estilo.t("Volver a leer las letras y el repertorio", "Reload lyrics and setlist")
                Accessible.onPressAction: camerino.modo.releer()
            }
        }

        Text {
            Layout.fillWidth: true
            text: camerino.informe
            textFormat: Text.PlainText
            color: camerino.modo.error || camerino.modo.faltaFuente || camerino.modo.avisos.length || camerino.modo.audio.salida === false ? "#FFD593" : "#F5F4FC"
            font.family: Estilo.letra
            font.pixelSize: 14
            font.weight: Font.Medium
            maximumLineCount: 3
            elide: Text.ElideRight
            wrapMode: Text.WordWrap
        }
        Item { Layout.fillHeight: true }
    }

    // ── El escenario en miniatura ────────────────────────────────────────────
    // En escena, si esta ventana sigue a la vista, muestra lo mismo que ve el público.
    Telon {
        x: 474 + 13
        y: 146 + 13
        width: 530
        height: 302
        escena: camerino.modo.ajustes.escena
        pulso: camerino.modo.pulso
        onda: camerino.modo.onda
        nombre: camerino.modo.ajustes.nombre
        muestraNombre: camerino.modo.enEscena && camerino.modo.muestraNombre
        verso: camerino.modo.verso
        negro: camerino.modo.enEscena && camerino.modo.negro
        calma: camerino.modo.calma
        visible: !camerino.modo.enEscena || (camerino.modo.ventana !== null && camerino.modo.papelDe(camerino.modo.ventana.screen, camerino.pantallas) === "nada")
    }
    Image {
        x: 474 - 18
        y: 146 - 18
        width: 592
        height: 364
        source: camerino.img("boca.webp")
    }

    // ── Los gobos ────────────────────────────────────────────────────────────
    Repeater {
        model: [["galaxia", Estilo.t("Galaxia", "Galaxy")], ["luces", Estilo.t("Luces", "Lights")], ["surcos", Estilo.t("Surcos", "Grooves")]]

        Item {
            id: gobo
            required property var modelData
            required property int index
            readonly property bool puesto: camerino.modo.ajustes.escena === modelData[0]
            x: 468 + index * 86
            y: 482
            width: 84
            height: 100
            activeFocusOnTab: true

            Image { width: 84; height: 84; source: camerino.img("gobo-" + gobo.modelData[0] + ".png"); scale: tocado.pressed ? 0.96 : 1 }
            Image {
                width: 84; height: 84
                source: camerino.img("gobo-" + gobo.modelData[0] + "-luz.png")
                opacity: gobo.puesto ? 1 : tocado.containsMouse ? 0.35 : 0
                Behavior on opacity { NumberAnimation { duration: 240 } }
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                y: 81
                text: gobo.modelData[1]
                color: gobo.puesto ? "#FFFFFF" : "#E7E6EF"
                font.family: Estilo.letra
                font.weight: gobo.puesto ? Font.DemiBold : Font.Normal
                font.pixelSize: 13
            }
            Rectangle { anchors.fill: parent; anchors.margins: -2; radius: 10; color: "transparent"; border.width: 2; border.color: Estilo.cian; visible: gobo.activeFocus }
            MouseArea { id: tocado; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: camerino.modo.ajustar({ escena: gobo.modelData[0] }) }
            Keys.onSpacePressed: camerino.modo.ajustar({ escena: modelData[0] })
            Keys.onReturnPressed: camerino.modo.ajustar({ escena: modelData[0] })
            Accessible.role: Accessible.RadioButton
            Accessible.name: modelData[1]
            Accessible.checked: puesto
            Accessible.onPressAction: camerino.modo.ajustar({ escena: modelData[0] })
        }
    }

    // ── Quién toca ───────────────────────────────────────────────────────────
    Item {
        x: 474
        y: 590
        width: 246
        height: 36
        rotation: 0.5

        Image { x: -7; y: -7; width: 260; height: 52; source: camerino.img("cinta.png") }
        TextInput {
            id: quien
            anchors.fill: parent
            anchors.leftMargin: 14
            anchors.rightMargin: 14
            verticalAlignment: TextInput.AlignVCenter
            clip: true
            color: "#231B30"
            selectionColor: "#C9B6FF"
            selectedTextColor: "#231B30"
            font.family: camerino.plumon
            font.pixelSize: 20
            maximumLength: 60
            activeFocusOnTab: true
            onEditingFinished: { if (text !== camerino.modo.ajustes.nombre) { camerino.modo.ajustar({ nombre: text }); } focus = false; }
            Keys.onEscapePressed: { text = camerino.modo.ajustes.nombre; focus = false; }
            Accessible.name: Estilo.t("Nombre de quien toca", "Name of the act")
            Connections {
                target: camerino.modo
                function onAjustesChanged() { if (!quien.activeFocus) { quien.text = camerino.modo.ajustes.nombre; } }
            }
            Component.onCompleted: text = camerino.modo.ajustes.nombre
        }
        Text {
            anchors.fill: quien
            verticalAlignment: Text.AlignVCenter
            visible: quien.text === "" && !quien.activeFocus
            text: Estilo.t("¿quién toca?", "who’s playing?")
            color: "#7A7288"
            font: quien.font
        }
    }

    // De dónde oyen los visuales. Un clic pasa a la siguiente.
    Text {
        id: oye
        readonly property var oidos: camerino.modo.fuentes
        readonly property int cual: oidos.findIndex((f) => f.id === camerino.modo.ajustes.fuente)
        readonly property bool elegible: oidos.length > 1 || (cual < 0 && oidos.length > 0)
        function siguiente() {
            if (elegible) {
                const f = oidos[(cual + 1) % oidos.length].id;
                camerino.modo.ajustar({ fuente: f });
                camerino.modo.fuente(f);
            }
        }
        x: 478
        y: 636
        width: 262
        text: cual < 0 ? Estilo.t("Esperando la entrada elegida", "Waiting for the selected input")
              : oidos[cual].id === "salida" ? Estilo.t("Visuales · Salida del equipo", "Visuals · Computer output")
              : Estilo.t("Visuales · ", "Visuals · ") + oidos[cual].nombre
        textFormat: Text.PlainText
        color: cual < 0 ? "#FFD593" : zonaOye.containsMouse || activeFocus ? "#FFFFFF" : "#E7E6EF"
        font.family: Estilo.letra
        font.pixelSize: 13
        font.underline: elegible
        elide: Text.ElideRight
        activeFocusOnTab: elegible
        MouseArea { id: zonaOye; anchors.fill: parent; anchors.margins: -6; hoverEnabled: true; enabled: oye.elegible; cursorShape: Qt.PointingHandCursor; onClicked: oye.siguiente() }
        Keys.onReturnPressed: siguiente()
        Keys.onSpacePressed: siguiente()
        Accessible.role: Accessible.Button
        Accessible.name: text
        Accessible.onPressAction: siguiente()
    }

    // ── Las pantallas ────────────────────────────────────────────────────────
    Row {
        id: monitores
        readonly property int cuantas: camerino.pantallas.length
        x: 744
        y: 478
        spacing: 6

        Repeater {
            model: camerino.pantallas

            Item {
                id: monitor
                required property var modelData
                required property int index
                readonly property string papel: camerino.modo.papelDe(modelData, camerino.pantallas)
                function siguiente() {
                    const orden = ["atril", "telon", "nada"], p = Object.assign({}, camerino.modo.ajustes.pantallas);
                    p[modelData.name] = orden[(orden.indexOf(papel) + 1) % 3];
                    camerino.modo.ajustar({ pantallas: p });
                }
                width: 116 * k
                height: 92 * k
                readonly property real k: Math.min(0.80, 288 / (monitores.cuantas * 122))
                activeFocusOnTab: true

                Image { anchors.fill: parent; source: camerino.img("monitor.png") }
                Item {
                    x: 10 * monitor.k; y: 8 * monitor.k; width: 96 * monitor.k; height: 57 * monitor.k
                    clip: true

                    // La letra: unos renglones, con el que toca encendido.
                    Column {
                        visible: monitor.papel === "atril"
                        x: parent.width * 0.12
                        y: parent.height * 0.16
                        spacing: parent.height * 0.075
                        Repeater {
                            model: [0.52, 0.70, 0.44, 0.62]
                            Rectangle { required property real modelData; required property int index; width: 96 * monitor.k * modelData; height: 5.5 * monitor.k; radius: 1; color: index === 1 ? "#FFFFFF" : Qt.rgba(1, 1, 1, 0.34) }
                        }
                    }
                    Image {
                        visible: monitor.papel === "telon"
                        anchors.centerIn: parent
                        width: parent.height * 1.35
                        height: width
                        source: camerino.img("gobo-" + camerino.modo.ajustes.escena + "-luz.png")
                    }
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: parent.height - 3
                    text: monitor.papel === "atril" ? Estilo.t("La letra", "Lyrics") : monitor.papel === "telon" ? Estilo.t("Visuales", "Visuals") : Estilo.t("Nada", "Nothing")
                    color: zonaM.containsMouse || monitor.activeFocus ? "#FFFFFF" : "#E7E6EF"
                    font.family: Estilo.letra
                    font.pixelSize: 13
                    font.underline: zonaM.containsMouse || monitor.activeFocus
                }
                MouseArea { id: zonaM; anchors.fill: parent; anchors.bottomMargin: -14; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: monitor.siguiente() }
                Keys.onReturnPressed: siguiente()
                Keys.onSpacePressed: siguiente()
                Accessible.role: Accessible.Button
                Accessible.name: Estilo.t("Pantalla ", "Screen ") + (index + 1) + " (" + modelData.name + "): " + papel
                Accessible.onPressAction: siguiente()
            }
        }
    }

    // Con una sola pantalla no hay público que los vea: se dice cómo.
    Text {
        x: 850
        y: 482
        width: 182
        visible: monitores.cuantas < 2 && !camerino.hayTelon
        text: Estilo.t("Conecta un proyector o una tele y ahí saldrán los visuales.", "Plug in a projector or a TV and the visuals go there.")
        color: "#E7E6EF"
        font.family: Estilo.letra
        font.pixelSize: 13
        lineHeight: 1.1
        wrapMode: Text.WordWrap
    }

    // Con visuales, que el público también la cante.
    Row {
        x: 746
        y: 574
        spacing: 9
        visible: camerino.hayTelon

        Interruptor {
            id: canta
            width: 35
            height: 20
            encendido: camerino.modo.ajustes.letra_publico
            descripcion: letrero.text
            onCambiado: (v) => camerino.modo.ajustar({ letra_publico: v })
        }
        Text {
            id: letrero
            height: canta.height
            verticalAlignment: Text.AlignVCenter
            text: Estilo.t("El verso, también para el público", "The line, for the audience too")
            color: "#E7E6EF"
            font.family: Estilo.letra
            font.pixelSize: 13
            MouseArea { anchors.fill: parent; onClicked: canta.alternar() }
        }
    }

    // ── El botón ─────────────────────────────────────────────────────────────
    Item {
        id: boton
        x: 736
        y: 601
        width: 300
        height: 56
        activeFocusOnTab: true
        opacity: camerino.modo.ocupado ? 0.75 : 1
        readonly property string rotulo: camerino.modo.enEscena ? Estilo.t("Volver", "Come back")
            : camerino.modo.confirmarToma ? Estilo.t("Cambiar de todos modos", "Switch anyway")
            : camerino.modo.ocupado ? Estilo.t("Preparando…", "Preparing…")
            : Estilo.t("Salir a escena", "Go on stage")
        function tocar() {
            if (camerino.modo.enEscena) {
                camerino.modo.volver();
            } else {
                camerino.modo.salir();
            }
        }

        Image { x: -18; y: -18; width: 336; height: 92; source: camerino.img("boton.png"); scale: pisado.pressed ? 0.985 : 1 }
        Image {
            x: -18; y: -18; width: 336; height: 92
            source: camerino.img("boton-luz.png")
            opacity: camerino.modo.enEscena ? 1 : pisado.containsMouse || boton.activeFocus ? 0.55 : 0
            Behavior on opacity { NumberAnimation { duration: 220 } }
        }
        Text {
            anchors.centerIn: parent
            text: boton.rotulo
            color: "#FFFFFF"
            font.family: Estilo.letra
            font.weight: Font.DemiBold
            font.pixelSize: camerino.modo.confirmarToma ? 16 : 21
        }
        MouseArea { id: pisado; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: boton.tocar() }
        Keys.onReturnPressed: (event) => { if (!event.isAutoRepeat) { tocar(); } }
        Keys.onSpacePressed: (event) => { if (!event.isAutoRepeat) { tocar(); } }
        Accessible.role: Accessible.Button
        Accessible.name: boton.rotulo
        Accessible.onPressAction: tocar()
    }

    // ── Agregar una canción ──────────────────────────────────────────────────
    MouseArea {
        anchors.fill: parent
        visible: camerino.agregando
        onClicked: camerino.agregando = false

        Rectangle { anchors.fill: parent; color: Qt.rgba(0.02, 0.01, 0.07, 0.55) }

        // Una ficha rayada.
        Rectangle {
            x: 300
            y: 150
            width: 400
            height: 400
            radius: 4
            rotation: 0.8
            color: "#F4EEDC"
            border.color: Qt.rgba(0, 0, 0, 0.18)
            antialiasing: true

            Repeater { model: 12; Rectangle { required property int index; x: 0; y: 62 + index * 27; width: 400; height: 1; color: index === 0 ? "#D0525E" : "#A9C2DE" } }
            MouseArea { anchors.fill: parent }

            TextInput {
                id: nueva
                x: 22; y: 18; width: 356; height: 38
                verticalAlignment: TextInput.AlignVCenter
                clip: true
                color: "#211A2E"
                font.family: camerino.plumon
                font.pixelSize: 22
                focus: camerino.agregando
                onVisibleChanged: if (visible) { text = ""; forceActiveFocus(); }
                onAccepted: { if (text.trim() !== "") { camerino.modo.ordenar(camerino.titulos().concat([text.trim()])); camerino.agregando = false; } }
                Keys.onEscapePressed: camerino.agregando = false
                Accessible.name: Estilo.t("Nombre de la canción", "Song name")
                Text {
                    anchors.fill: parent
                    verticalAlignment: Text.AlignVCenter
                    visible: nueva.text === ""
                    text: Estilo.t("escribe el nombre y Enter…", "type the name and Enter…")
                    color: "#8A8296"
                    font: nueva.font
                }
            }
            ListView {
                readonly property var puestas: camerino.titulos().map((x) => x.toLowerCase())
                x: 12; y: 64; width: 376; height: 324
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                model: camerino.modo.biblioteca.filter((c) => puestas.indexOf(c.titulo.toLowerCase()) < 0 && c.titulo.toLowerCase().includes(nueva.text.trim().toLowerCase()))
                delegate: Text {
                    id: otra
                    required property var modelData
                    width: ListView.view.width
                    height: 27
                    leftPadding: 12
                    verticalAlignment: Text.AlignVCenter
                    text: modelData.titulo
                    textFormat: Text.PlainText
                    color: zonaO.containsMouse ? "#B3202E" : "#2B2440"
                    font.family: camerino.plumon
                    font.pixelSize: 18
                    elide: Text.ElideRight
                    MouseArea { id: zonaO; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { camerino.modo.ordenar(camerino.titulos().concat([otra.modelData.titulo])); camerino.agregando = false; } }
                    Accessible.role: Accessible.Button
                    Accessible.name: text
                    Accessible.onPressAction: zonaO.clicked(null)
                }
            }
        }
    }
}
