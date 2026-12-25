/*
    Novedades: lo que ve quien ya conocía Despegue cuando sube su versión (VERSION en
    /usr/libexec/andromeda-despegue). Cuando la subas, cambia la lista de cambios.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

Item {
    id: novedades

    property bool quieto: false
    signal recorrido()
    signal listo()

    property var despegue
    // Cada una dice en qué versión llegó: solo se ven las que la persona no ha visto.
    readonly property var cambios: todos.filter((x) => x.version > (despegue ? despegue.venia : 0))
    readonly property var todos: [
        {
            version: 4,
            icono: "andromeda-ambiente",
            titulo: Estilo.t("Ambiente y música", "Ambience and music"),
            texto: Estilo.t("Cada tema tiene su lugar y su pieza, suave y lenta: lluvia, una chimenea, un arroyo… Un caracol y una cajita de música en la barra los encienden, y se callan solos cuando suena otra cosa.",
                            "Every theme has its place and its piece, soft and slow: rain, a fireplace, a brook… A shell and a music box on the bar turn them on, and they go quiet when something else plays."),
            suena: true
        },
        {
            version: 4,
            icono: "preferences-desktop-wallpaper",
            titulo: Estilo.t("24 fondos animados", "24 animated wallpapers"),
            texto: Estilo.t("Tres por tema: lluvia de código, un reloj por dentro, una grabadora de cinta que oye lo que suena… Se eligen en Ajustes o con clic derecho en el escritorio.",
                            "Three per theme: code rain, the inside of a watch, a tape machine that hears what you play… Pick them in Settings or by right-clicking the desktop.")
        },
        {
            version: 4,
            icono: "preferences-desktop-theme-global",
            titulo: Estilo.t("Los temas de Mercury", "The Mercury themes"),
            texto: Estilo.t("Uno oscuro, de tinta y oro, y uno claro, de pergamino. Ya son ocho.",
                            "A dark one in ink and gold, and a light one in parchment. That makes eight.")
        },
        {
            version: 3,
            icono: "andromeda-cubo",
            titulo: Estilo.t("El Cubo", "The Cube"),
            texto: Estilo.t("Seis escritorios en uno: Estudio, Cabinas, Phantom, Papel, Juegos y el de siempre. Se abre con Ctrl + Alt + C, y en su repisa caben cinco cubos más, con escritorios tuyos.",
                            "Six desktops in one: Studio, Booths, Phantom, Paper, Games and the usual one. It opens with Ctrl + Alt + C, and its shelf holds five more cubes, with desktops of your own.")
        },
        {
            version: 3,
            icono: "andromeda-actualizar",
            titulo: Estilo.t("Actualizar ahora", "Update now"),
            texto: Estilo.t("El botón de la barra baja la versión nueva en el momento, y te dice qué trae.",
                            "The button on the bar gets the new version right away, and tells you what is in it.")
        },
        {
            version: 3,
            icono: "andromeda-constelaciones",
            titulo: Estilo.t("Para tus canciones", "For your songs"),
            texto: Estilo.t("Constelaciones reabre una canción con todas sus ventanas. «¿Por qué no suena?» encuentra dónde se corta el sonido, y el Modo Escenario es para tocar en vivo.",
                            "Constellations reopens a song with all its windows. “Why is there no sound?” finds where it gets cut, and Stage Mode is for playing live.")
        },
        {
            version: 3,
            icono: "andromeda-agujero",
            titulo: Estilo.t("Más protección", "More protection"),
            texto: Estilo.t("Agujero Negro se traga los anuncios y rastreadores, Ecos guarda una copia cada hora y la Cuarentena también abre .exe, .rpm, .deb y Flatpak.",
                            "Black Hole swallows ads and trackers, Ecos keeps a copy every hour, and Quarantine also opens .exe, .rpm, .deb and Flatpak.")
        }
    ]

    Sudo {
        id: sudo
        x: 34
        y: novedades.height - height - 92
        width: novedades.width < 1040 ? 224 : 262
        height: width * 320 / 260
        pose: "piloto-saluda"
        dicho: novedades.visible ? Estilo.t("¡Volviste! Mira lo nuevo.", "You're back! See what's new.") : ""
        quieto: novedades.quieto
    }

    // La tarjeta mide lo que su contenido, centrada a lo alto.
    Tarjeta {
        x: sudo.x + sudo.width + 22
        width: parent.width - x - 36
        height: Math.min(parent.height - 80, lista.implicitHeight + 44)
        y: Math.max(40, (parent.height - height) / 2)

        ColumnLayout {
            id: lista
            anchors.fill: parent
            spacing: 14

            Encabezado {
                Layout.fillWidth: true
                Layout.bottomMargin: 6
                titulo: Estilo.t("Novedades", "What's new")
                detalle: Estilo.t("Lo que llegó a Andromeda desde la última vez.", "What came to Andromeda since last time.")
            }

            Repeater {
                model: novedades.cambios

                Hueco {
                    required property var modelData
                    Layout.fillWidth: true
                    implicitHeight: columna.implicitHeight + 26 + (pruebas.active ? pruebas.implicitHeight + 9 : 0)

                    Kirigami.Icon {
                        id: icono
                        anchors { left: parent.left; leftMargin: 13; top: parent.top; topMargin: 13 }
                        width: 38
                        height: 38
                        source: modelData.icono
                        fallback: "andromeda-logo"
                    }

                    // Lo que se puede probar aquí mismo: el lugar y la pieza del tema que tienes puesto.
                    Loader {
                        id: pruebas
                        active: modelData.suena === true
                        anchors { left: columna.left; right: columna.right; top: columna.bottom; topMargin: 9 }
                        sourceComponent: RowLayout {
                            spacing: 26

                            Repeater {
                                model: ["ambiente", "musica"]

                                Suena {
                                    required property string modelData
                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 10
                                    cual: modelData
                                    tema: novedades.despegue && novedades.despegue.estado.tema || ""
                                    despegue: novedades.despegue
                                }
                            }
                        }
                    }

                    Column {
                        id: columna
                        anchors { left: icono.right; right: parent.right; top: parent.top }
                        anchors.leftMargin: 13
                        anchors.rightMargin: 14
                        anchors.topMargin: 13
                        spacing: 3

                        Text {
                            width: parent.width
                            text: modelData.titulo
                            color: Estilo.texto
                            font.family: Estilo.letra
                            font.pixelSize: 15
                            font.weight: Font.DemiBold
                        }

                        Text {
                            width: parent.width
                            text: modelData.texto
                            color: Estilo.textoSuave
                            font.family: Estilo.letra
                            font.pixelSize: 13
                            wrapMode: Text.WordWrap
                        }
                    }
                }
            }

            Item { Layout.fillHeight: true }

            RowLayout {
                Layout.fillWidth: true
                Layout.topMargin: 8
                spacing: 10

                Item { Layout.fillWidth: true }

                Boton {
                    texto: Estilo.t("Ver el recorrido", "Take the tour")
                    implicitHeight: 38
                    onClicked: novedades.recorrido()
                }

                Boton {
                    texto: Estilo.t("Listo", "Done")
                    destacado: true
                    implicitWidth: 120
                    implicitHeight: 38
                    onClicked: novedades.listo()
                }
            }
        }
    }
}
