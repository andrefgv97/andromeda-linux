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

    readonly property var cambios: [
        {
            icono: "andromeda-cubo",
            titulo: Estilo.t("El Cubo", "The Cube"),
            texto: Estilo.t("Seis escritorios en uno: Estudio, Cabinas, Phantom, Papel, Juegos y el de siempre. Se abre con Ctrl + Alt + C, y en su repisa caben cinco cubos más, con escritorios tuyos.",
                            "Six desktops in one: Studio, Booths, Phantom, Paper, Games and the usual one. It opens with Ctrl + Alt + C, and its shelf holds five more cubes, with desktops of your own.")
        },
        {
            icono: "preferences-desktop-theme-global",
            titulo: Estilo.t("Ocho temas", "Eight themes"),
            texto: Estilo.t("Cuero, metal, papel, cristal, neón y los dos de Mercury, claro y oscuro: cambian las ventanas, las carpetas, el fondo, la letra y los sonidos.",
                            "Leather, metal, paper, crystal, neon and the two from Mercury, light and dark: they change windows, folders, wallpaper, type and sounds.")
        },
        {
            icono: "andromeda-actualizar",
            titulo: Estilo.t("Actualizar ahora", "Update now"),
            texto: Estilo.t("El botón de la barra baja la versión nueva en el momento, y te dice qué trae.",
                            "The button on the bar gets the new version right away, and tells you what is in it.")
        },
        {
            icono: "andromeda-constelaciones",
            titulo: Estilo.t("Para tus canciones", "For your songs"),
            texto: Estilo.t("Constelaciones reabre una canción con todas sus ventanas. «¿Por qué no suena?» encuentra dónde se corta el sonido, y el Modo Escenario es para tocar en vivo.",
                            "Constellations reopens a song with all its windows. “Why is there no sound?” finds where it gets cut, and Stage Mode is for playing live.")
        },
        {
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
                    implicitHeight: columna.implicitHeight + 26

                    Kirigami.Icon {
                        id: icono
                        anchors { left: parent.left; leftMargin: 13; verticalCenter: parent.verticalCenter }
                        width: 38
                        height: 38
                        source: modelData.icono
                        fallback: "andromeda-logo"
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
