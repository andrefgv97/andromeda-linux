// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Layouts
import QtTest

Item {
    id: escena
    width: 400
    height: 300

    MouseArea {
        id: boton
        width: 60
        height: 60
        onClicked: globo.abierto = !globo.abierto
    }

    Globo {
        id: globo
        x: 80
        width: 300
        height: 240
        boton: boton
        enBarra: true
        abierto: false
        espera: 250
        sourceComponent: Item {
            Layout.minimumWidth: 220
            Layout.minimumHeight: 160
            Layout.preferredWidth: 300
            Layout.preferredHeight: 240
            Layout.maximumWidth: 400
            Layout.maximumHeight: 320
        }
    }

    Component {
        id: botonTemporal
        MouseArea { width: 50; height: 50 }
    }

    TestCase {
        name: "Globo"
        when: windowShown

        function test_barra() {
            verify(globo instanceof Item)
            compare(globo.item, null)
            mouseMove(boton, 10, 10)
            tryCompare(globo, "status", Loader.Ready)
            const primera = globo.item
            mouseClick(boton, 10, 10)
            verify(globo.abierto)
            compare(globo.item, primera)
            compare(globo.Layout.minimumWidth, 220)
            compare(globo.Layout.minimumHeight, 160)
            compare(globo.Layout.preferredWidth, 300)
            compare(globo.Layout.preferredHeight, 240)
            compare(globo.Layout.maximumWidth, 400)
            compare(globo.Layout.maximumHeight, 320)
            compare(globo.item.width, globo.width)
            compare(globo.item.height, globo.height)
            mouseClick(boton, 10, 10)
            verify(!globo.abierto)
            compare(globo.item, primera)
            mouseClick(boton, 10, 10)
            mouseMove(escena, 390, 290)
            wait(globo.espera + 100)
            compare(globo.item, primera)
            globo.abierto = false
            tryCompare(globo, "item", null)

            // Un atajo abre sin hover y sin esperar una carga asíncrona.
            globo.abierto = true
            compare(globo.status, Loader.Ready)
            verify(globo.item instanceof Item)
            globo.abierto = false
            tryCompare(globo, "item", null)

            // Se retira el botón compacto con el panel abierto. El cierre
            // y la siguiente apertura por teclado deben seguir funcionando.
            const temporal = botonTemporal.createObject(escena)
            globo.boton = temporal
            globo.abierto = true
            const anterior = globo.item
            temporal.destroy()
            tryCompare(globo, "boton", null)
            compare(globo.item, anterior)
            globo.abierto = false
            tryCompare(globo, "item", null)
            globo.abierto = true
            compare(globo.status, Loader.Ready)
            globo.abierto = false
            tryCompare(globo, "item", null)

            globo.enBarra = false
            compare(globo.status, Loader.Ready)
            wait(globo.espera + 100)
            verify(globo.item instanceof Item)
        }
    }
}
