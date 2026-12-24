/*
    Estilo de los widgets de Andromeda: colores, letras e imágenes comunes.

    En el escritorio los widgets se visten con el tema que esté puesto: sus tarjetas, botones e
    interruptores salen del estilo de Plasma de ese tema, y aquí están sus colores y sus letras.
    Las ventanas grandes (Despegue, Cabinas, Agujero Negro…) corren cada una por su cuenta y
    conservan su propio mundo, el violeta.

    Las imágenes salen de assets/widgets/generar.py y de assets/temas/objetos.py.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

pragma Singleton

import QtQuick
import org.kde.ksvg as KSvg

QtObject {
    id: estilo

    // El nombre del estilo de Plasma: andromeda-lino → lino. Cambia solo al cambiar de tema.
    readonly property string puesto: Qt.application.name === "plasmashell" ? String(KSvg.ImageSet.imageSetName) : ""
    property string deplasma: ""
    readonly property string tema: {
        const corto = deplasma.replace("andromeda-", "");
        return vestidos[corto] !== undefined ? corto : "cosmico";
    }
    // Vestidos, los widgets usan las piezas de ese estilo: su tarjeta, sus botones, su interruptor.
    // Con un estilo ajeno, y en las ventanas propias, el cristal violeta que dibujan ellos mismos.
    readonly property bool vestido: deplasma === "andromeda-" + tema
    readonly property var este: tema === "cosmico" ? vestidos.cosmico : Object.assign({}, vestidos.cosmico, vestidos[tema])

    // KSvg reconoce un marco por su nombre, su tamaño y la fecha de su archivo, y en un sistema de imagen todos llevan
    // la misma: al cambiar de tema da por buenas las medidas del anterior. Por un instante no se dibuja ninguno, para
    // que las olvide, y el tema nuevo se estrena hasta que KSvg ya terminó de cambiar.
    property bool mudando: false
    onPuestoChanged: {
        if (deplasma === "") {
            deplasma = puesto;
            return;
        }
        mudando = true;
        Qt.callLater(estrenar);
    }
    function estrenar() {
        deplasma = puesto;
        mudando = false;
    }

    // La letra del sistema en este momento, y las que ha habido en esta sesión. Plasma no avisa cuando cambia: una
    // pieza recién hecha nace con la de ahora, y así se sabe. Con ella, Letra.qml pone al día lo que ya estaba.
    property string letraDelSistema: ""
    property var letrasDeAntes: []
    readonly property Component muestra: Component {
        Text {}
    }
    readonly property Timer oido: Timer {
        property int veces: 0

        interval: 250
        repeat: true
        onTriggered: {
            // Diez segundos: puede cambiar dos veces, si la persona escogió otra letra para ese tema.
            estilo.oirLetra();
            if (++veces > 40) {
                stop();
            }
        }
    }

    function oirLetra() {
        const una = muestra.createObject(null);
        const hay = una.font.family;
        una.destroy();
        if (hay === letraDelSistema) {
            return;
        }
        if (letraDelSistema !== "" && letrasDeAntes.indexOf(letraDelSistema) < 0) {
            letrasDeAntes = letrasDeAntes.concat(letraDelSistema);
        }
        letraDelSistema = hay;
    }
    onDeplasmaChanged: {
        oido.veces = 0;
        oido.restart();
    }
    // En el escritorio hay una Letra en el fondo y otra en cada tarjeta: con el repaso de una basta.
    property var repaso: ({ raiz: null, letra: "", hora: 0 })
    function falta(raiz) {
        if (repaso.raiz === raiz && repaso.letra === letraDelSistema && Date.now() - repaso.hora < 1000) {
            return false;
        }
        repaso = { raiz: raiz, letra: letraDelSistema, hora: Date.now() };
        return true;
    }
    Component.onCompleted: {
        deplasma = puesto;
        oirLetra();
    }

    // Cada tema dice solo lo que cambia. «violeta», «cian» y «rosa» son los nombres de siempre:
    // lo principal, lo que está bien o encendido, y lo que llama la atención.
    readonly property var vestidos: ({
        "cosmico": {
            "texto": "#E8E6FF", "suave": 0.64, "tenue": 0.45, "principal": "#8B5CF6", "bien": "#22D3EE", "alerta": "#F472B6", "noche": "#0B0B1E",
            "hueco": "#12E8E6FF", "filo": "#1FE8E6FF", "aguja": "#F4F2FF", "pendulo": "#E8E6FF", "pesa": "#22D3EE", "eje": ["#B49BFF", "#6D3FE0"], "dial": "#1A1545",
            "titulos": "Syncopate", "letra": "Tomorrow", "etiqueta": "Tomorrow", "etiquetaPuntos": 12, "mayusculas": false, "relieve": "",
            "numero": "#E8E6FF", "placa": null, "imagenes": []
        },
        "lino": {
            "texto": "#F2EBE0", "suave": 0.72, "tenue": 0.56, "principal": "#5F92E0", "bien": "#F0CF8E", "alerta": "#F08A78", "noche": "#1D110A",
            "hueco": "#48000000", "filo": "#3DF0D9B0", "aguja": "#F6EFE4", "pendulo": "#5A4A3C", "pesa": "#D9B266", "eje": ["#F3DFAE", "#8A6A34"], "dial": "#2A1A10",
            "titulos": "Alfa Slab One", "letra": "Noto Sans", "etiqueta": "Martian Mono", "etiquetaPuntos": 10, "mayusculas": true, "relieve": "#B4000000",
            "numero": "#EDD9AE", "placa": { "texto": "#2A1A10", "relieve": "#90FFF3D6" },
            "imagenes": ["metronomo", "vinilo", "etiqueta", "grabar", "cielo", "esfera"]
        },
        "metal": {
            "texto": "#1B1E22", "suave": 0.76, "tenue": 0.62, "principal": "#C75E06", "bien": "#1E7A3C", "alerta": "#C22F16", "noche": "#0E1114",
            "hueco": "#1C14181D", "filo": "#4014181D", "aguja": "#1B1E22", "pendulo": "#D9DDE1", "pesa": "#F5861C", "eje": ["#F7F9FA", "#8F969F"], "dial": "#14181D",
            "titulos": "Bricolage Grotesque", "pesoTitulos": 800, "letra": "Hanken Grotesk", "etiqueta": "Hanken Grotesk", "etiquetaPuntos": 11, "mayusculas": true, "relieve": "#C8FFFFFF",
            "numero": "#1B1E22", "placa": { "texto": "#F2EFE8", "relieve": "#D0000000" }, "sobrePrincipal": "#1F1002",
            "imagenes": ["metronomo", "vinilo", "etiqueta", "grabar", "cielo", "esfera"]
        },
        "papel": {
            "texto": "#2A1D12", "suave": 0.80, "tenue": 0.66, "principal": "#1F47A8", "bien": "#2F6627", "alerta": "#A81F16", "noche": "#0F1F45",
            "hueco": "#1A6B4D2A", "filo": "#526B4D2A", "aguja": "#2A1D12", "pendulo": "#D8DAD8", "pesa": "#D9AC52", "eje": ["#F6E2AC", "#8A6426"], "dial": "#2A1D12",
            "titulos": "Young Serif", "letra": "Newsreader", "etiqueta": "Newsreader", "etiquetaPuntos": 12, "mayusculas": false, "relieve": "",
            "numero": "#2A1D12", "placa": { "texto": "#F3DDA6", "relieve": "#C0000000" }, "sobrePrincipal": "#FFFDF4",
            "imagenes": ["metronomo", "vinilo", "etiqueta", "grabar", "cielo", "esfera"]
        },
        "cristal": {
            "texto": "#F2F9FF", "suave": 0.80, "tenue": 0.66, "principal": "#7FE0FF", "bien": "#7CF0C0", "alerta": "#FFA3A3", "noche": "#03152E",
            "hueco": "#2EBFE6FF", "filo": "#4DCFEFFF", "aguja": "#FFFFFF", "pendulo": "#EAF6FF", "pesa": "#38C6F4", "eje": ["#FFFFFF", "#7FB0D4"], "dial": "#062038",
            "titulos": "Instrument Serif", "talla": 1.32, "letra": "Instrument Sans", "etiqueta": "Instrument Sans", "etiquetaPuntos": 12, "mayusculas": false, "relieve": "",
            "numero": "#FFFFFF", "placa": null, "sobrePrincipal": "#04233F",
            "imagenes": ["metronomo", "vinilo", "etiqueta", "grabar", "cielo", "esfera"]
        },
        "consola": {
            "texto": "#EBFFE0", "suave": 0.76, "tenue": 0.60, "principal": "#A3E635", "bien": "#4ADE80", "alerta": "#FB7185", "noche": "#020602",
            "hueco": "#24A3E635", "filo": "#59A3E635", "aguja": "#F2FFDC", "pendulo": "#D9FF9A", "pesa": "#A3E635", "eje": ["#D9FF9A", "#5C8F1A"], "dial": "#F2FFDC",
            "titulos": "Chakra Petch", "pesoTitulos": 700, "letra": "Red Hat Text", "etiqueta": "Chakra Petch", "etiquetaPuntos": 11, "mayusculas": true, "relieve": "",
            "numero": "#D9FF9A", "placa": null, "sobrePrincipal": "#0A1A04",
            "imagenes": ["metronomo", "vinilo", "etiqueta", "grabar", "cielo", "esfera"]
        },
        "mercury": {
            "texto": "#EDE6D6", "suave": 0.76, "tenue": 0.60, "principal": "#D9B46A", "bien": "#8FC79A", "alerta": "#F47362", "noche": "#0B0C0E",
            "hueco": "#99090A0C", "filo": "#47D9B46A", "aguja": "#F0DCA6", "pendulo": "#E9CF8F", "pesa": "#D5322A", "eje": ["#F7E6B8", "#A87A30"], "dial": "#1D1710",
            "titulos": "Marcellus SC", "numeros": "Alegreya Sans Andromeda", "letra": "Alegreya Sans Andromeda", "etiqueta": "Marcellus SC", "etiquetaPuntos": 11, "mayusculas": true, "relieve": "",
            "numero": "#F0DCA6", "placa": null, "sobrePrincipal": "#1A1407",
            "imagenes": ["metronomo", "vinilo", "etiqueta", "grabar", "cielo", "esfera"]
        },
        "mercuryclaro": {
            "texto": "#19150F", "suave": 0.78, "tenue": 0.66, "principal": "#8E6A1E", "bien": "#2E6A3A", "alerta": "#A3291D", "noche": "#10131C",
            "hueco": "#1A966E1E", "filo": "#52966E1E", "aguja": "#19150F", "pendulo": "#C79F4D", "pesa": "#B8271F", "eje": ["#F7E6B8", "#A87A30"], "dial": "#19150F",
            "titulos": "Marcellus SC", "numeros": "Alegreya Sans Andromeda", "letra": "Alegreya Sans Andromeda", "etiqueta": "Marcellus SC", "etiquetaPuntos": 11, "mayusculas": true, "relieve": "",
            "numero": "#6B4C0C", "placa": null, "sobrePrincipal": "#1A1407",
            "imagenes": ["metronomo", "vinilo", "etiqueta", "grabar", "cielo", "esfera"]
        }
    })

    readonly property color texto: este.texto
    readonly property color textoSuave: velo(este.suave)
    readonly property color textoTenue: velo(este.tenue)
    readonly property color violeta: este.principal
    readonly property color cian: este.bien
    readonly property color rosa: este.alerta
    readonly property color noche: este.noche
    readonly property color hueco: este.hueco
    readonly property color filo: este.filo
    readonly property color aguja: este.aguja
    readonly property color pendulo: este.pendulo
    readonly property color pesa: este.pesa
    readonly property color numero: este.numero
    readonly property var eje: este.eje

    // Letras: títulos y números grandes, texto, y los rotulitos de cada tarjeta.
    readonly property string letraTitulos: este.titulos
    readonly property string letraNumeros: este.numeros || este.titulos       // si en la de títulos el 1 parece una I
    readonly property string letra: este.letra

    readonly property bool espanol: Qt.locale().name.startsWith("es")

    function t(es, en) {
        return espanol ? es : en;
    }

    // El color del texto, casi transparente: para líneas, huecos y lo que está bajo el puntero.
    function velo(cuanto) {
        const c = Qt.color(este.texto);
        return Qt.rgba(c.r, c.g, c.b, cuanto);
    }

    // Las letras van grabadas en el material: el filo de luz siempre queda abajo. En lo oscuro se
    // logra con una sombra arriba de la letra; en lo claro, con un reflejo debajo.
    function grabado(tinta) {
        return !este.relieve ? Text.Normal : Qt.color(tinta).hslLightness > 0.5 ? Text.Sunken : Text.Raised;
    }

    // Un color con esa opacidad.
    function conAlfa(color, cuanto) {
        const c = Qt.color(color);
        return Qt.rgba(c.r, c.g, c.b, cuanto);
    }

    // Ruta de una imagen del estilo; con pantallas de alta densidad Qt usa la @2x.
    function imagen(nombre) {
        return Qt.resolvedUrl((este.imagenes.indexOf(nombre) >= 0 ? tema + "/" : "") + nombre + ".png");
    }

    // 3:48 a partir de segundos.
    function minutos(segundos) {
        const s = Math.max(0, Math.floor(segundos));
        return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
    }
}
