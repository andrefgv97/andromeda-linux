/*
    Despegue: la bienvenida de Andromeda.

    Se abre en su propia ventana (andromeda-ventana despegue) la primera vez que entra cada cuenta,
    desde el menú y, con cada versión nueva, para contar las novedades. Arranca con una
    intro (el disco-galaxia, un sonido y Sudo, el pingüino espacial) y sigue en cinco
    estaciones, unidas como una constelación: conoce Andromeda, tu look, tus apps, tu
    privacidad y ¡despegamos! Lo que toca el sistema lo hace /usr/libexec/andromeda-despegue.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

PlasmoidItem {
    id: raiz

    readonly property string ayudante: "/usr/libexec/andromeda-despegue"
    property var estado: ({})
    property var apps: []
    property string notaApps: ""
    property var instalando: ({})
    property string aviso: ""
    // -1: intro; 0 a 4: las estaciones; 10: novedades.
    property int paso: -1
    property bool decidido: false
    property int venia: 0                        // la última versión de Despegue que vio esta cuenta
    property bool contando: false
    property int cuenta: 3
    readonly property bool sinAceleracion: estado.aceleracion === "no"
    // Sin animaciones que se repiten: sin aceleración gráfica o con las animaciones de
    // Plasma apagadas (Configuración del sistema → Velocidad de animación).
    readonly property bool calma: sinAceleracion || Kirigami.Units.longDuration < 1
    property bool despidiendo: false
    // Hay una fiesta escondida (ver Fiesta.qml). «clave» es cuántas teclas van bien.
    property bool fiesta: false
    property int clave: 0
    readonly property var pasosFiesta: [Qt.Key_Up, Qt.Key_Up, Qt.Key_Down, Qt.Key_Down, Qt.Key_Left, Qt.Key_Right,
                                        Qt.Key_Left, Qt.Key_Right, Qt.Key_B, Qt.Key_A]

    function tecla(cual) {
        clave = cual === pasosFiesta[clave] ? clave + 1 : cual === Qt.Key_Up ? (clave === 2 ? 2 : 1) : 0;
        if (clave === pasosFiesta.length) {
            clave = 0;
            fiesta = !fiesta;
            if (fiesta) {
                sonido.item?.stop();
                paso = 1;
            }
        }
    }
    // La ventana, para cerrarla.
    property var ventanaQt: null

    function cerrar() {
        if (ventanaQt) {
            ventanaQt.close();
        } else {
            Qt.quit();
        }
    }
    readonly property var estaciones: [
        { es: "Conoce", en: "Meet" },
        { es: "Tu look", en: "Your look" },
        { es: "Tus apps", en: "Your apps" },
        { es: "Privacidad", en: "Privacy" },
        { es: "¡Despegamos!", en: "Lift off!" }
    ]
    readonly property var poses: ["piloto-saluda", "dj", "piloto", "superusuario", "piloto"]
    readonly property var dichos: [
        Estilo.t("¡Hola! Soy Sudo. Yo te guío.", "Hi! I'm Sudo. I'll show you around."),
        Estilo.t("¿Cuál va contigo? Tú pones el ritmo.", "Which one is you? You set the beat."),
        Estilo.t("Mi mochila tiene espacio para todo.", "My backpack has room for everything."),
        Estilo.t("Para lo serio, me pongo la capa.", "For serious stuff, I wear the cape."),
        Estilo.t("Abróchate: ¡vamos a despegar!", "Buckle up: we're lifting off!")
    ]

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "andromeda-logo"
    toolTipMainText: "Despegue"

    function comillas(texto) {
        return "'" + String(texto).replace(/'/g, "'\\''") + "'";
    }

    function pedir(...argumentos) {
        ordenes.connectSource([ayudante].concat(argumentos).map(comillas).join(" "));
    }

    function siguiente() {
        if (paso === -1) {
            paso = 0;
        } else if (paso >= 0 && paso < 4) {
            paso += 1;
        }
    }

    function atras() {
        if (paso > 0 && paso <= 4) {
            paso -= 1;
        }
    }

    function instalar(id) {
        if (instalando[id]) {
            return;
        }
        const nuevo = Object.assign({}, instalando);
        nuevo[id] = true;
        instalando = nuevo;
        aviso = "";
        if (id === "waydroid") {
            pedir("waydroid");
        } else {
            pedir("instalar", id);
        }
    }

    function cambiar(clave, valor) {
        const nuevo = Object.assign({}, estado);
        nuevo[clave] = valor;
        estado = nuevo;
    }

    // ¡Despegamos!: cuenta regresiva, Sudo se va volando y la ventana se cierra.
    function despegar() {
        if (contando) {
            return;
        }
        contando = true;
        cuenta = 3;
        reloj.start();
    }

    function recibir(datos) {
        if (datos.version !== undefined) {
            estado = datos;
            if (!decidido) {
                decidido = true;
                venia = datos.vista;
                // Alguien que ya vio una versión anterior ve primero las novedades.
                paso = (datos.vista > 0 && datos.vista < datos.version) ? 10 : -1;
                pedir("visto");
            }
            return;
        }
        if (datos.apps !== undefined) {
            apps = datos.apps;
            notaApps = datos.nota || "";
            return;
        }
        if (datos.id !== undefined) {
            const nuevo = Object.assign({}, instalando);
            delete nuevo[datos.id];
            instalando = nuevo;
            if (datos.error) {
                aviso = datos.error;
            }
            pedir("apps");
            return;
        }
        if (datos.abierto !== undefined) {
            const nuevo = Object.assign({}, instalando);
            delete nuevo.waydroid;
            instalando = nuevo;
        }
        if (datos.fondo !== undefined) {
            cambiar("fondo", datos.fondo);
        }
        if (datos.tema !== undefined) {
            cambiar("tema", datos.tema);
            // Con el tema cambió también el fondo.
            pedir("estado");
        }
        if (datos.animacion !== undefined) {
            cambiar("animacion", datos.animacion);
        }
        if (datos.suena !== undefined) {
            cambiar("suena", datos.suena);
        }
        if (datos.agujero !== undefined) {
            cambiar("agujero", datos.agujero);
        }
        if (datos.phantom !== undefined) {
            cambiar("phantom", datos.phantom);
        }
        if (datos.error) {
            aviso = datos.error;
        }
    }

    Component.onCompleted: {
        pedir("estado");
        pedir("apps");
    }

    P5Support.DataSource {
        id: ordenes
        engine: "executable"
        connectedSources: []
        onNewData: (fuente, datos) => {
            ordenes.disconnectSource(fuente);
            const salida = String(datos["stdout"] || "").trim();
            try {
                raiz.recibir(JSON.parse(salida || "{}"));
            } catch (e) {
                raiz.aviso = Estilo.t("Algo no respondió como esperaba.", "Something did not answer as expected.");
            }
        }
    }

    // Se trae cuando ya se dibujó el primer cuadro: la ventana no lo espera para verse.
    Loader {
        id: sonido
        property int cuadros: 0
        active: cuadros > 1
        source: "Sonido.qml"

        // La intro puede empezar antes que ese primer cuadro: entonces se trae en ese momento.
        function tocar() {
            cuadros = 2;
            item.play();
        }
    }
    FrameAnimation {
        running: sonido.cuadros < 2
        onTriggered: sonido.cuadros += 1
    }

    // Si el ayudante no contesta, la intro arranca de todos modos.
    Timer {
        interval: 1500
        running: !raiz.decidido
        onTriggered: raiz.decidido = true
    }

    Timer {
        id: reloj
        interval: 800
        repeat: true
        onTriggered: {
            if (raiz.cuenta > 1) {
                raiz.cuenta -= 1;
            } else {
                stop();
                raiz.cuenta = 0;
                sonido.item?.desdeElPrincipio();
                cierre.start();
            }
        }
    }

    // Sudo vuela, se lee «¡Buen viaje!» y la ventana se apaga junto con el sonido.
    Timer {
        id: cierre
        interval: 2300
        onTriggered: {
            raiz.despidiendo = true;
            apagar.start();
        }
    }

    NumberAnimation {
        id: apagar
        target: sonido.item ? sonido.item.audioOutput : null
        property: "volume"
        to: 0
        duration: 1300
        onFinished: raiz.cerrar()
    }

    fullRepresentation: Item {
        id: ventana

        Layout.preferredWidth: 1080
        Layout.preferredHeight: 700
        Layout.minimumWidth: 940
        Layout.minimumHeight: 640
        focus: true
        clip: true

        // plasmawindowed abre la ventana del tamaño mínimo; si cabe, se agranda al tamaño
        // pensado. Después recuerda el tamaño que le dejes.
        Component.onCompleted: agrandar.start()

        Timer {
            id: agrandar
            interval: 60
            onTriggered: {
                const w = ventana.Window.window;
                raiz.ventanaQt = w;
                if (w && w.width < 1080 && Screen.desktopAvailableWidth >= 1180 && Screen.desktopAvailableHeight >= 800) {
                    w.width = 1080;
                    w.height = 700;
                }
            }
        }

        Llamada {
            nombre: "despegue"
            ventana: raiz.ventanaQt
        }

        Keys.onPressed: (evento) => {
            raiz.tecla(evento.key);
            switch (evento.key) {
            case Qt.Key_Right:
                raiz.siguiente();
                break;
            case Qt.Key_Left:
                raiz.atras();
                break;
            case Qt.Key_Escape:
                raiz.cerrar();
                break;
            case Qt.Key_Return:
            case Qt.Key_Enter:
                raiz.paso === 4 ? raiz.despegar() : raiz.siguiente();
                break;
            default:
                return;
            }
            evento.accepted = true;
        }

        Fondo {
            anchors.fill: parent
            quieto: raiz.calma
            recorrido: raiz.paso === -1 ? 0 : 1
        }

        Loader {
            id: laFiesta
            anchors.fill: parent
            active: raiz.fiesta
            source: "Fiesta.qml"
            onLoaded: item.quieto = Qt.binding(() => raiz.calma)
        }

        Intro {
            anchors.fill: parent
            visible: raiz.paso === -1
            activa: raiz.paso === -1 && raiz.decidido
            quieto: raiz.calma
            onEmpezar: raiz.siguiente()
            onSonar: sonido.tocar()
        }

        Novedades {
            anchors.fill: parent
            visible: raiz.paso === 10
            quieto: raiz.calma
            despegue: raiz
            onRecorrido: raiz.paso = -1
            onListo: raiz.cerrar()
        }

        // El recorrido: la constelación arriba, Sudo a la izquierda y la estación en una tarjeta.
        Item {
            id: recorrido
            anchors.fill: parent
            visible: raiz.paso >= 0 && raiz.paso <= 4

            Constelacion {
                id: constelacion
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.leftMargin: 40
                anchors.rightMargin: 40
                anchors.topMargin: 18
                height: 76
                estaciones: raiz.estaciones
                actual: raiz.paso
                quieto: raiz.calma
                onElegida: (i) => { if (i < raiz.paso) raiz.paso = i; }
            }

            // En ventanas angostas Sudo se achica un poco para dejarle sitio a la tarjeta.
            Sudo {
                id: sudo
                x: 34
                y: parent.height - height - 92 - (laFiesta.item ? 16 * laFiesta.item.golpe : 0)
                width: ventana.width < 1040 ? 224 : 262
                height: width * 320 / 260
                pose: raiz.fiesta && !raiz.contando ? "dj" : raiz.poses[Math.max(0, Math.min(4, raiz.paso))]
                dicho: raiz.contando ? "" : raiz.fiesta ? Estilo.t("¡Se armó! Tú súbele, yo traigo los discos.", "It's on! You turn it up, I brought the records.")
                    : raiz.dichos[Math.max(0, Math.min(4, raiz.paso))]
                volando: raiz.contando && raiz.cuenta === 0
                quieto: raiz.calma
            }

            Tarjeta {
                id: tarjeta
                x: sudo.x + sudo.width + 22
                y: 104
                width: parent.width - x - 36
                height: parent.height - y - 88

                PasoConoce { anchors.fill: parent; visible: raiz.paso === 0; despegue: raiz }
                PasoLook { anchors.fill: parent; visible: raiz.paso === 1; despegue: raiz }
                PasoApps { anchors.fill: parent; visible: raiz.paso === 2; despegue: raiz }
                PasoPrivacidad { anchors.fill: parent; visible: raiz.paso === 3; despegue: raiz }
                PasoFinal { anchors.fill: parent; visible: raiz.paso === 4; despegue: raiz }
            }

            RowLayout {
                anchors.left: tarjeta.left
                anchors.right: tarjeta.right
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 30
                spacing: 10

                Text {
                    visible: raiz.paso < 4
                    text: Estilo.t("Saltar al final", "Skip to the end")
                    color: zonaSaltar.containsMouse ? Estilo.texto : Estilo.textoSuave
                    font.family: Estilo.letra
                    font.pixelSize: 13
                    font.underline: zonaSaltar.containsMouse

                    MouseArea {
                        id: zonaSaltar
                        anchors.fill: parent
                        anchors.margins: -8
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: raiz.paso = 4
                    }

                    Accessible.role: Accessible.Button
                    Accessible.name: text
                    Accessible.onPressAction: raiz.paso = 4
                }

                Text {
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignRight
                    visible: raiz.aviso !== ""
                    text: raiz.aviso
                    color: Estilo.rosa
                    font.family: Estilo.letra
                    font.pixelSize: 12
                    elide: Text.ElideRight
                }

                Item { Layout.fillWidth: raiz.aviso === "" }

                Boton {
                    visible: raiz.paso > 0 && !raiz.contando
                    texto: Estilo.t("Atrás", "Back")
                    implicitHeight: 38
                    onClicked: raiz.atras()
                }

                Boton {
                    visible: raiz.paso < 4
                    destacado: true
                    texto: Estilo.t("Siguiente", "Next")
                    implicitWidth: 140
                    implicitHeight: 38
                    onClicked: raiz.siguiente()
                }
            }
        }

        // Al despedirse, todo se apaga hacia el negro del espacio.
        Rectangle {
            anchors.fill: parent
            color: Estilo.noche
            opacity: raiz.despidiendo ? 1 : 0
            visible: opacity > 0

            Behavior on opacity { NumberAnimation { duration: 1200; easing.type: Easing.InQuad } }
        }
    }
}
