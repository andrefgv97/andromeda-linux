/*
    La escena: tres pedales sobre su pedalera, los cables que los unen y el bafle. Todo va en
    su lugar sobre 1080 × 700, así que se agranda o se achica entero.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import org.andromeda.estilo
import "file:///usr/share/plasma/plasmoids/org.andromeda.despegue/contents/ui" as Despegue

Item {
    id: escena

    property var estado: ({})
    property bool listo: false
    property bool ocupado: false
    property string aviso: ""
    property var luces: [0, 0, 0, 0]
    property bool calma: false
    readonly property var estaciones: estado.estaciones || []
    readonly property var cables: estado.cables || []
    readonly property bool instrumento: estado.modo === "instrumento"
    readonly property var tipos: instrumento ? ["entrada", "programa", "equipo"] : ["programa", "suyo", "equipo"]
    readonly property string dondeCorta: estado.corte && estado.corte.arreglo ? estado.corte.lugar : ""

    signal elegir(string ident)
    signal arreglar()
    signal pisar(string estacion)
    signal volumen(string estacion, real valor)
    signal probar(int salida)
    signal usar(int salida)

    width: 1080
    height: 700

    function icono(tipo) {
        const o = (estado.opciones || []).find((x) => x.id === estado.elegido);
        if (tipo !== "programa") {
            return "";
        }
        if (!instrumento) {
            return o && estaciones[0] && estaciones[0].nodo ? o.icono : "";
        }
        // En el camino de un instrumento, el ícono es el del programa que lo toma.
        const quien = estaciones[1] ? String(estaciones[1].nombre).split(" → ")[0] : "";
        const suyo = (estado.opciones || []).find((x) => x.nombre === quien);
        return suyo ? suyo.icono : quien !== "" && estaciones[1].nodo ? quien.toLowerCase() : "";
    }

    // Hasta que llega la primera mirada, los pedales están ahí, apagados.
    function pieza(i) {
        return estaciones[i] || { estado: "apagada", luz: false, nombre: "", rotulo: "" };
    }

    function enciende(i) {
        return pieza(i).luz ? luces[i] || 0 : 0;
    }

    Despegue.Encabezado {
        x: 40
        y: 18
        width: 470
        titulo: Estilo.t("¿POR QUÉ NO SUENA?", "WHY NO SOUND?")
        detalle: Estilo.t("Sigue la luz: donde se apaga está el problema", "Follow the light: where it goes out is the problem")
    }

    // ── Qué se está siguiendo ──
    Row {
        id: opciones
        anchors { right: parent.right; rightMargin: 40 }
        y: 26
        spacing: 7
        layoutDirection: Qt.LeftToRight
        Repeater {
            model: (escena.estado.opciones || []).slice(0, 5)
            Boton {
                required property var modelData
                readonly property bool puesta: modelData.id === escena.estado.elegido || (modelData.tipo === "instrumento" && escena.instrumento && modelData.id.length > 2 && escena.estado.elegido === "e:")
                texto: modelData.nombre.length > 17 ? modelData.nombre.substring(0, 16) + "…" : modelData.nombre
                icono: modelData.tipo === "instrumento" ? "audio-input-microphone-symbolic" : "audio-volume-high-symbolic"
                descripcion: Estilo.t("Seguir ", "Follow ") + modelData.nombre
                destacado: puesta
                onClicked: escena.elegir(modelData.id)
            }
        }
    }

    // ── La pedalera ──
    Image {
        x: 36 - 20
        y: 132 - 20
        width: 810
        height: 412
        source: Qt.resolvedUrl("../images/tablero.png")
        mipmap: true
    }

    // El bafle va antes que los cables: el último entra por encima.
    Bafle {
        x: 838
        y: 240
        estacion: escena.pieza(3)
        luz: escena.pieza(3).luz === true
        fuerza: escena.enciende(3)
        calma: escena.calma
    }

    Repeater {
        model: 3
        Pedal {
            required property int index
            x: 98 + 230 * index
            y: 192
            tipo: escena.tipos[index]
            cinta: index + 1
            estacion: escena.pieza(index)
            icono: escena.icono(tipo)
            fuerza: escena.enciende(index)
            calma: escena.calma
            pide: escena.dondeCorta !== "" && escena.dondeCorta === estacion.id
            onPisar: escena.pisar(estacion.id)
            onGirar: (valor) => escena.volumen(estacion.id, valor)
        }
    }

    // ── Los cables ──
    // El de la guitarra, que viene de fuera.
    Cable {
        anchors.fill: parent
        visible: escena.instrumento
        sale: false
        desde: Qt.point(-14, 300)
        hasta: Qt.point(138, 136)
        alto: 92
        puesto: escena.pieza(0).nodo !== null && escena.pieza(0).nodo !== undefined
        luz: escena.pieza(0).luz === true
        fuerza: escena.enciende(0)
        calma: escena.calma
    }
    Repeater {
        model: 3
        Cable {
            required property int index
            readonly property var dato: escena.cables[index] || { puesto: true, luz: false, estado: "apagada" }
            anchors.fill: parent
            desde: Qt.point(98 + 230 * index + 146, 136)
            hasta: index < 2 ? Qt.point(98 + 230 * (index + 1) + 40, 136) : Qt.point(872, 184)
            alto: index < 2 ? 76 : 96
            puesto: dato.puesto
            luz: dato.luz === true
            estado: dato.estado
            fuerza: escena.enciende(index)
            calma: escena.calma
            onConectar: escena.arreglar()
        }
    }

    Letrero {
        x: 36
        y: 522
        estado: escena.estado
        listo: escena.listo
        ocupado: escena.ocupado
        aviso: escena.aviso
        calma: escena.calma
        onArreglar: escena.arreglar()
        onProbar: (salida) => escena.probar(salida)
        onUsar: (salida) => escena.usar(salida)
    }
}
