/*
    El correo neumático: la versión nueva viaja en una cápsula por el tubo de vidrio, de lo
    publicado a tu equipo. En la pared, el aviso con lo que trae, el manómetro con la velocidad,
    el letrero que dice cómo va y el botón. Todo va en su lugar sobre 960 × 600; la pared y el
    tubo siguen más allá, para llenar una ventana de cualquier forma.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Templates as T
import org.andromeda.estilo

Item {
    id: escena

    // mirando · nueva · empezando · buscando · bajando · preparando · esperando · lista · al-dia · parada · fallo
    property string fase: "mirando"
    property var aviso: ({})                     // lo que contestó «buscar»: version, cuando, baja, novedades…
    property var avance: ({})                    // cómo va: porcentaje, bajado, total, velocidad, faltan, apps
    property string actual: ""                   // la versión de este equipo
    property real actualCuando: 0
    property var recientes: []                   // lo último que llegó a la versión de hoy
    property string advertencia: ""
    property string mensaje: ""                  // por qué no se pudo
    property bool puedeCerrarse: true
    property bool calma: false

    readonly property bool trabajando: ["empezando", "buscando", "bajando", "preparando", "esperando"].includes(fase)
    readonly property bool conNueva: aviso.version !== undefined && aviso.version !== "" && fase !== "al-dia"
    readonly property string maquina: "Courier Prime"
    readonly property color tintaNegra: "#241C38"
    readonly property color tintaVioleta: "#5A3FC4"

    signal actualizar()
    signal detener()
    signal reiniciar()
    signal cerrar()

    width: 960
    height: 600
    Keys.onEscapePressed: cerrar()

    // El teclado empieza en el botón grande; con la versión lista, en «Seguir en lo mío»: que un
    // Enter de más nunca reinicie el equipo.
    property real cambio: 0                      // cuándo cambió la fase: un clic que ya venía no cuenta
    function tomarFoco() {
        (fase === "lista" && enlace.visible ? enlace : boton).forceActiveFocus();
    }

    function peso(octetos) {
        const n = Number(octetos) || 0;
        return n >= 1e9 ? (n / 1e9).toLocaleString(Qt.locale(), "f", 1) + " GB" : n >= 1e6 ? Math.round(n / 1e6) + " MB" : Math.max(1, Math.round(n / 1e3)) + " kB";
    }

    // «hoy a las 12:23», «ayer» o «el 24 de diciembre».
    function dia(segundos) {
        const f = new Date(segundos * 1000);
        const hoy = new Date();
        const dias = Math.round((new Date(hoy.getFullYear(), hoy.getMonth(), hoy.getDate()) - new Date(f.getFullYear(), f.getMonth(), f.getDate())) / 86400000);
        if (dias === 0) {
            return Estilo.t("hoy a las ", "today at ") + f.toLocaleTimeString(Qt.locale(), Locale.ShortFormat);
        }
        return dias === 1 ? Estilo.t("ayer", "yesterday") : f.toLocaleDateString(Qt.locale(), Estilo.t("'el' d 'de' MMMM", "'on' MMMM d"));
    }

    // ── La cápsula: cuánto lleva recorrido por el centro del tubo ──
    readonly property real codo: 770
    readonly property real curva: 110 * Math.PI / 2
    readonly property real destino: {
        switch (fase) {
        case "bajando":
            return 72 + (codo - 72) * Math.min(1, avance.total ? avance.bajado / avance.total : 0);
        case "preparando":
            return codo + curva * Math.min(1, Math.max(0, (avance.porcentaje || 91) - 91) / 8);
        case "lista":
            return codo + curva;
        case "esperando":
        case "parada":
        case "fallo":
            return Math.max(conNueva ? 72 : -70, recorrido);
        case "mirando":
        case "al-dia":
            return -70;
        default:
            return 72;
        }
    }
    property real recorrido: -70
    property real caida: 0                       // 0, en el tubo; 1, acostada en la ventanilla
    property bool armada: false

    function acomodar() {
        if (!armada) {
            return;
        }
        if (fase === "lista") {
            if (caida === 1) {
                return;
            }
            if (calma || recorrido < codo) {     // ya estaba lista al abrir: no hace falta el viaje
                recorrido = codo + curva;
                caida = 1;
            } else {
                llegar.restart();
            }
            return;
        }
        llegar.stop();
        caida = 0;
        if (calma || (destino < recorrido && destino < 0)) {
            viaje.stop();
            recorrido = destino;
        } else {
            viaje.to = destino;
            viaje.duration = Math.min(1600, 300 + 5 * Math.abs(destino - recorrido));
            viaje.restart();
        }
    }
    onDestinoChanged: acomodar()
    onFaseChanged: {
        cambio = Date.now();
        acomodar();
        if (armada && !trabajando) {
            Qt.callLater(tomarFoco);
        }
    }
    Component.onCompleted: {
        armada = true;
        acomodar();
        sello.revisar();
    }

    NumberAnimation { id: viaje; target: escena; property: "recorrido"; easing.type: Easing.InOutSine }
    SequentialAnimation {
        id: llegar
        NumberAnimation { target: escena; property: "recorrido"; to: escena.codo + escena.curva; duration: 420; easing.type: Easing.InQuad }
        NumberAnimation { target: escena; property: "caida"; to: 1; duration: 620; easing.type: Easing.OutBounce }
        ScriptAction { script: escena.llego() }
    }
    signal llego()

    // ── La pared, y su reflejo a los lados por si la ventana es más ancha o más alta ──
    Repeater {
        model: 9
        Image {
            required property int index
            readonly property int columna: index % 3 - 1
            readonly property int fila: Math.floor(index / 3) - 1
            x: -160 + 1280 * columna
            y: -200 + 1000 * fila
            width: 1280
            height: 1000
            visible: index === 4 || escena.sobra.width > 160 && fila === 0 || escena.sobra.height > 200 && columna === 0
            source: visible ? Qt.resolvedUrl("../images/pared.webp") : ""
            mirror: columna !== 0
            mirrorVertically: fila !== 0
        }
    }
    property size sobra: Qt.size(0, 0)           // lo que sobra a cada lado, en estas medidas

    Pieza { x: -320; width: 1280; height: 220; imagen: "tubo-atras" }
    Pieza { x: 782; y: 188; width: 180; height: 206; imagen: "receptor-atras" }

    // ── El manómetro: megas por segundo, en una escala que se aprieta como las de verdad ──
    Item {
        id: manometro
        readonly property real megas: escena.fase === "bajando" ? (escena.avance.velocidad || 0) / 1e6 : 0
        function lugar(v) {
            const marcas = [0, 1, 3, 10, 30, 100];
            for (let i = 1; i < marcas.length; i++) {
                if (v <= marcas[i]) {
                    const a = marcas[i - 1];
                    return (i - 1 + (a === 0 ? v / marcas[i] : Math.log(v / a) / Math.log(marcas[i] / a))) / 5;
                }
            }
            return 1;
        }
        x: 538
        y: 102
        width: 124
        height: 168

        Pieza { anchors.fill: parent; imagen: "manometro" }

        Repeater {
            model: [0, 1, 3, 10, 30, 100]
            Text {
                required property int index
                required property int modelData
                readonly property real giro: (-220 + 52 * index) * Math.PI / 180
                x: 62 + 26.5 * Math.cos(giro) - width / 2
                y: 106 + 26.5 * Math.sin(giro) - height / 2
                text: modelData
                color: escena.tintaNegra
                font { family: Estilo.letra; pixelSize: 10; weight: Font.DemiBold }
            }
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 125
            text: "MB/s"
            color: escena.tintaNegra
            font { family: Estilo.letra; pixelSize: 10; weight: Font.Medium }
        }

        Image {
            x: 12
            y: 56
            width: 100
            height: 100
            source: Qt.resolvedUrl("../images/aguja.png")
            mipmap: true
            rotation: -130 + 260 * manometro.lugar(manometro.megas)
            Behavior on rotation { enabled: !escena.calma; SpringAnimation { spring: 2.2; damping: 0.24; epsilon: 0.2 } }
        }

        Pieza { anchors.fill: parent; imagen: "manometro-vidrio" }

        Accessible.role: Accessible.StaticText
        Accessible.name: escena.fase === "bajando" ? Math.round(megas) + " MB/s" : ""
    }

    // ── La cápsula ──
    Image {
        id: capsula
        readonly property real vuelta: Math.min(Math.PI / 2, Math.max(0, (escena.recorrido - escena.codo) / 110))
        readonly property real enX: escena.recorrido < escena.codo ? escena.recorrido : escena.codo + 110 * Math.sin(vuelta)
        readonly property real enY: escena.recorrido < escena.codo ? 74 : 184 - 110 * Math.cos(vuelta)
        width: 92
        height: 56
        x: enX + (872 - enX) * escena.caida - width / 2 + vaiven
        y: enY + (311 - enY) * escena.caida - height / 2
        rotation: vuelta * 180 / Math.PI * (1 - Math.max(0, escena.caida * 1.6 - 0.6))
        visible: escena.recorrido > -60
        source: Qt.resolvedUrl("../images/capsula.png")
        mipmap: true

        // Mientras espera a salir, el aire del tubo la mueve un poco.
        property real vaiven: 0
        SequentialAnimation on vaiven {
            running: escena.fase === "nueva" && !escena.calma && escena.visible
            loops: Animation.Infinite
            alwaysRunToEnd: true
            NumberAnimation { from: 0; to: 5; duration: 1100; easing.type: Easing.InOutSine }
            NumberAnimation { from: 5; to: 0; duration: 1500; easing.type: Easing.InOutSine }
        }
    }

    // El aire: unas rayas que pasan más rápido cuanto más rápido baja.
    Repeater {
        model: escena.fase === "bajando" && !escena.calma ? 5 : 0
        Rectangle {
            id: raya
            required property int index
            y: 58 + index * 7.6
            width: 34 + (index * 17) % 30
            height: 1.6
            radius: 1
            color: "#CFE9FF"
            opacity: 0.20
            NumberAnimation on x {
                from: -200
                to: 780
                duration: Math.max(900, 3600 - 26 * Math.min(100, manometro.megas)) + raya.index * 230
                loops: Animation.Infinite
            }
        }
    }

    Pieza { x: -320; width: 1280; height: 220; imagen: "tubo-frente" }
    Pieza { x: 782; y: 188; width: 180; height: 206; imagen: "receptor-frente" }

    // ── Los rótulos de las dos puntas ──
    Pieza { x: 30; y: 7; width: 118; height: 25; imagen: "chapa" }
    Text {
        x: 30
        y: 7
        width: 118
        height: 25
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        text: "ANDROMEDA"
        color: "#33200A"
        style: Text.Raised
        styleColor: Qt.rgba(1, 0.93, 0.72, 0.55)
        font { family: Estilo.letra; pixelSize: 13; weight: Font.Bold; letterSpacing: 0.6 }
    }
    Text {
        x: 822
        y: 347
        width: 80
        height: 19
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        text: Estilo.t("TU EQUIPO", "YOUR COMPUTER")
        color: "#FFE9B8"
        font { family: Estilo.letra; pixelSize: 13; weight: Font.DemiBold }
        fontSizeMode: Text.HorizontalFit
        minimumPixelSize: 9
    }

    // La luz de la ventanilla.
    Image {
        id: foco
        readonly property bool parpadea: escena.trabajando || escena.fase === "mirando"
        x: 901
        y: 339.5
        width: 34
        height: 34
        source: Qt.resolvedUrl("../images/foco-" + (escena.fase === "fallo" ? "rojo" : escena.fase === "lista" || escena.fase === "al-dia" ? "verde" : escena.fase === "nueva" || escena.fase === "parada" ? "cian" : "ambar") + ".png")
        mipmap: true
        SequentialAnimation on opacity {
            running: foco.parpadea && !escena.calma && escena.visible
            loops: Animation.Infinite
            alwaysRunToEnd: true
            NumberAnimation { from: 1; to: 0.35; duration: 620; easing.type: Easing.InOutSine }
            NumberAnimation { from: 0.35; to: 1; duration: 620; easing.type: Easing.InOutSine }
        }
    }

    // ── El aviso, colgado de su pinza ──
    Item {
        id: papel
        x: 44
        y: 136
        width: 456
        height: 432
        transformOrigin: Item.Top
        rotation: -0.6

        // Cuando le ponen un sello, se mece.
        SequentialAnimation {
            id: mecer
            NumberAnimation { target: papel; property: "rotation"; to: 0.5; duration: 90; easing.type: Easing.OutQuad }
            NumberAnimation { target: papel; property: "rotation"; to: -1.2; duration: 210; easing.type: Easing.InOutSine }
            NumberAnimation { target: papel; property: "rotation"; to: -0.3; duration: 240; easing.type: Easing.InOutSine }
            NumberAnimation { target: papel; property: "rotation"; to: -0.6; duration: 220; easing.type: Easing.InOutSine }
        }

        Image {
            x: -18
            y: -18
            width: 492
            height: 468
            source: Qt.resolvedUrl("../images/papel.webp")
            mipmap: true
        }

        Rotulo {
            x: 28
            y: 42
            text: escena.conNueva ? Estilo.t("VERSIÓN NUEVA", "NEW VERSION") : Estilo.t("TU VERSIÓN", "YOUR VERSION")
        }
        Text {
            x: 27
            y: 58
            width: 296
            text: (escena.conNueva ? escena.aviso.version : escena.actual) || "…"
            textFormat: Text.PlainText
            color: escena.tintaNegra
            renderType: Text.CurveRendering
            font { family: escena.maquina; pixelSize: 38; weight: Font.Bold }
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: 18
        }
        Escrito {
            x: 28
            y: 101
            width: 296
            text: {
                if (!escena.conNueva) {
                    return escena.actualCuando ? Estilo.t("Llegó ", "Arrived ") + escena.dia(escena.actualCuando) : "";
                }
                const cuando = escena.aviso.cuando ? Estilo.t("Salió ", "Released ") + escena.dia(escena.aviso.cuando) : "";
                return cuando + (escena.actual ? "\n" + Estilo.t("Tienes la ", "You have ") + escena.actual : "");
            }
        }

        // El timbre, con Sudo de piloto.
        Item {
            x: 344
            y: 34
            width: 78
            height: 92
            rotation: 3
            Pieza { anchors.fill: parent; imagen: "estampilla" }
            Item {
                anchors { fill: parent; leftMargin: 10; rightMargin: 10; topMargin: 9; bottomMargin: 9 }
                clip: true
                Image {
                    anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: -6 }
                    width: 74
                    height: 74
                    fillMode: Image.PreserveAspectFit
                    source: "file:///usr/share/plasma/plasmoids/org.andromeda.despegue/contents/images/sudo-piloto-saluda.png"
                    sourceSize: Qt.size(222, 222)
                    mipmap: true
                }
            }
        }
        Pieza { x: 272; y: 46; width: 150; height: 105; rotation: -5; imagen: "matasellos" }

        Rotulo {
            x: 28
            y: 162
            text: escena.conNueva ? Estilo.t("QUÉ TRAE", "WHAT IT BRINGS") : Estilo.t("LO ÚLTIMO QUE LLEGÓ", "WHAT ARRIVED LAST")
        }

        Column {
            id: lista
            readonly property var cosas: escena.conNueva ? escena.aviso.novedades || [] : escena.recientes
            x: 28
            y: 184
            width: 400
            spacing: 7

            Repeater {
                model: lista.cosas.slice(0, 3)
                Row {
                    required property string modelData
                    readonly property int corte: modelData.indexOf(":")
                    spacing: 8
                    Escrito { text: "—" }
                    Escrito {
                        width: 374
                        // El nombre en negritas y lo demás corrido.
                        textFormat: Text.StyledText
                        text: parent.corte > 0 && parent.corte < 34 ? "<b>" + limpio(parent.modelData.substring(0, parent.corte)) + "</b>:" + limpio(parent.modelData.substring(parent.corte + 1)) : limpio(parent.modelData)
                        function limpio(t) {
                            return String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;");
                        }
                        maximumLineCount: 3
                        elide: Text.ElideRight
                    }
                }
            }

            Escrito {
                visible: lista.cosas.length > 3
                x: 20
                text: lista.cosas.length === 4 ? Estilo.t("…y una cosa más.", "…and one more thing.") : Estilo.t("…y %1 cosas más.", "…and %1 more things.").arg(lista.cosas.length - 3)
            }
            Escrito {
                visible: escena.conNueva && lista.cosas.length === 0
                width: 380
                text: Estilo.t("Lo de siempre, por dentro: las correcciones y la seguridad más recientes de Fedora y Bazzite.", "The usual, under the hood: the latest fixes and security from Fedora and Bazzite.")
            }
        }

        // ── El sello de goma ──
        Image {
            id: sello
            readonly property string cual: escena.fase === "nueva" ? "nueva" : escena.fase === "lista" ? "lista" : escena.fase === "al-dia" ? "al-dia" : escena.fase !== "mirando" && escena.conNueva ? "nueva" : ""
            property string puesto: ""
            function revisar() {
                if (cual === puesto) {
                    return;
                }
                const antes = puesto;
                puesto = cual;
                if (cual !== "" && !escena.calma && escena.armada) {
                    golpe.restart();
                } else {
                    opacity = cual === "" ? 0 : 0.92;
                }
            }
            onCualChanged: revisar()
            anchors { right: parent.right; rightMargin: 24; bottom: parent.bottom; bottomMargin: 17 }
            source: puesto === "" ? "" : Qt.resolvedUrl("../images/sello-" + puesto + "-" + (Estilo.espanol ? "es" : "en") + ".png")
            width: sourceSize.width / 2
            height: 66
            rotation: -10
            opacity: 0
            mipmap: true

            SequentialAnimation {
                id: golpe
                PropertyAction { target: sello; property: "opacity"; value: 0 }
                PauseAnimation { duration: 160 }
                ParallelAnimation {
                    NumberAnimation { target: sello; property: "scale"; from: 1.9; to: 1; duration: 150; easing.type: Easing.InQuad }
                    NumberAnimation { target: sello; property: "opacity"; from: 0; to: 0.92; duration: 120 }
                }
                ScriptAction { script: mecer.restart() }
            }
        }

        Accessible.role: Accessible.StaticText
        Accessible.name: (escena.conNueva ? Estilo.t("Versión nueva ", "New version ") + escena.aviso.version : Estilo.t("Tienes la versión ", "You have version ") + escena.actual) + ". " + lista.cosas.slice(0, 3).join(". ")
    }
    Pieza { x: 220; y: 118; width: 104; height: 50; imagen: "pinza" }

    // ── El letrero: cómo va ──
    Pieza { x: 522; y: 373; width: 426; height: 110; imagen: "letrero" }
    Column {
        id: letrero
        readonly property var texto: escena.decir()
        x: 566
        y: 397
        width: 338
        height: 62
        topPadding: Math.max(0, (62 - titular.height - detalle.height - 2) / 2)
        spacing: 2

        Text {
            id: titular
            width: parent.width
            text: letrero.texto[0]
            textFormat: Text.PlainText
            color: "#FFF3D6"
            font { family: Estilo.letra; pixelSize: 18; weight: Font.DemiBold }
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: 13
            elide: Text.ElideRight
        }
        Text {
            id: detalle
            width: parent.width
            height: Math.min(implicitHeight, 37)
            text: letrero.texto[1]
            textFormat: Text.PlainText
            color: letrero.texto[2] ? "#FFD27A" : Qt.rgba(0.94, 0.92, 1, 0.82)
            wrapMode: Text.WordWrap
            lineHeight: 0.96
            font { family: Estilo.letra; pixelSize: 14 }
            fontSizeMode: Text.Fit
            minimumPixelSize: 11
        }

        Accessible.role: Accessible.StaticText
        Accessible.name: letrero.texto[0] + ". " + letrero.texto[1]
    }

    // [lo principal, el detalle, si el detalle es una advertencia]
    function decir() {
        const sigue = Estilo.t("Sigue en lo tuyo: nada cambia hasta que reinicies.", "Carry on: nothing changes until you reboot.");
        const ojo = advertencia !== "";
        switch (fase) {
        case "mirando":
            return [Estilo.t("Buscando una versión nueva…", "Looking for a new version…"), Estilo.t("Solo pregunto: no se manda nada tuyo.", "Just asking: nothing of yours is sent."), false];
        case "nueva":
            return [aviso.baja ? Estilo.t("Versión nueva: baja ", "New version: ") + peso(aviso.baja) : Estilo.t("Hay una versión nueva", "There is a new version"), ojo ? advertencia : sigue, ojo];
        case "empezando":
        case "buscando":
            return [Estilo.t("Preguntando por la nueva…", "Asking for the new one…"), ojo ? advertencia : sigue, ojo];
        case "bajando": {
            const falta = avance.faltan !== null && avance.faltan !== undefined ? Estilo.t(" · faltan ", " · left: ") + Estilo.minutos(avance.faltan) : "";
            return [avance.total ? (avance.total < 1e9 ? Math.round(avance.bajado / 1e6) : peso(avance.bajado)) + Estilo.t(" de ", " of ") + peso(avance.total) + falta : Estilo.t("Bajando…", "Downloading…"), ojo ? advertencia : sigue, ojo];
        }
        case "preparando":
            return [Estilo.t("Preparando la versión nueva…", "Preparing the new version…"), sigue, false];
        case "esperando":
            return [Estilo.t("Sin internet: lo intento otra vez", "No internet: trying again"), Estilo.t("En unos segundos. Lo que ya bajó se queda.", "In a few seconds. What was downloaded is kept."), true];
        case "lista":
            return [Estilo.t("Lista: entra al reiniciar", "Ready: it starts on reboot"), Estilo.t("Tus archivos no se tocan, y la versión de hoy queda guardada por si acaso.", "Your files are untouched, and today's version is kept just in case."), false];
        case "al-dia":
            return [Estilo.t("Ya tienes la más reciente", "You already have the latest"),
                    avance.apps === "en-marcha" ? Estilo.t("Poniendo al día las apps…", "Updating the apps…") : avance.apps === "listas" ? Estilo.t("Las apps también quedaron al día.", "The apps are up to date too.")
                    : avance.apps === "fallaron" ? Estilo.t("Alguna app no se pudo poner al día.", "Some app could not be updated.") : Estilo.t("Con el botón, también pongo al día las apps.", "The button also updates the apps."), avance.apps === "fallaron"];
        case "parada":
            return [Estilo.t("Quedó para después", "Left for later"), Estilo.t("Lo que ya bajó no se vuelve a bajar. Si no la traes, llega sola con la automática.", "What was downloaded is kept. If you do not get it, the automatic update will."), false];
        default:
            return [Estilo.t("Esta vez no se pudo", "It did not work this time"), mensaje, true];
        }
    }

    // ── El botón ──
    Botonazo {
        id: boton
        x: 540
        y: 478
        calma: escena.calma
        abajo: escena.trabajando
        girando: escena.trabajando || escena.fase === "mirando"
        prendido: escena.trabajando || escena.fase === "nueva" || escena.fase === "lista" || escena.fase === "parada"
        lleno: escena.trabajando ? (escena.avance.porcentaje || 0) / 100 : 1
        text: {
            switch (escena.fase) {
            case "empezando":
            case "buscando":
                return Estilo.t("Buscando…", "Looking…");
            case "bajando":
                return Estilo.t("Bajando · ", "Downloading · ") + Math.floor(escena.avance.porcentaje || 0) + " %";
            case "preparando":
                return Estilo.t("Preparando · ", "Preparing · ") + Math.floor(escena.avance.porcentaje || 0) + " %";
            case "esperando":
                return Estilo.t("Esperando internet…", "Waiting for internet…");
            case "lista":
                return Estilo.t("Reiniciar ahora", "Reboot now");
            case "fallo":
                return Estilo.t("Intentar otra vez", "Try again");
            default:
                return Estilo.t("Actualizar ahora", "Update now");
            }
        }
        onClicked: {
            if (escena.fase !== "lista") {
                escena.actualizar();
            } else if (Date.now() - escena.cambio > 900) {
                escena.reiniciar();
            }
        }
    }

    // Lo otro que se puede hacer, en chiquito.
    T.AbstractButton {
        id: enlace
        readonly property bool parar: escena.trabajando
        anchors { horizontalCenter: boton.horizontalCenter; top: boton.bottom; topMargin: 3 }
        width: Math.max(120, letras.implicitWidth + 24)
        height: 30
        visible: parar || (escena.fase === "lista" && escena.puedeCerrarse)
        focusPolicy: Qt.StrongFocus
        text: parar ? Estilo.t("Dejarla para después", "Leave it for later") : Estilo.t("Seguir en lo mío", "Carry on")
        onClicked: parar ? escena.detener() : escena.cerrar()
        Keys.onReturnPressed: click()
        Accessible.name: text
        contentItem: Text {
            id: letras
            text: enlace.text
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            color: enlace.hovered || enlace.visualFocus ? "#FFFFFF" : Qt.rgba(0.94, 0.92, 1, 0.80)
            font { family: Estilo.letra; pixelSize: 15; underline: true }
        }
        HoverHandler { cursorShape: Qt.PointingHandCursor }
    }

    // ── Piezas que se repiten ──
    component Pieza: Image {
        property string imagen
        source: Qt.resolvedUrl("../images/" + imagen + ".png")
        mipmap: true
    }
    component Rotulo: Text {
        color: escena.tintaVioleta
        textFormat: Text.PlainText
        renderType: Text.CurveRendering
        font { family: Estilo.letraTitulos; pixelSize: 11; weight: Font.Bold; letterSpacing: 1.2 }
    }
    component Escrito: Text {
        color: escena.tintaNegra
        textFormat: Text.PlainText
        wrapMode: Text.WordWrap
        renderType: Text.CurveRendering          // el papel está chueco: así las letras no salen con dientes
        font { family: escena.maquina; pixelSize: 15 }
    }
}
