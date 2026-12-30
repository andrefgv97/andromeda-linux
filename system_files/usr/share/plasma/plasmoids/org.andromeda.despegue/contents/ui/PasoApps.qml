/*
    Estación 3, «Tus apps»: juegos, Android y creatividad, para instalar con un botón
    desde Flathub (Waydroid se configura en la terminal, como manda Bazzite). Los editores 3D tienen su propio instalador opcional.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes
import org.kde.kirigami as Kirigami
import org.andromeda.estilo

Item {
    id: paso

    property var despegue

    readonly property var datos: ({
        "steam": { nombre: "Steam", icono: "steam", es: "Tu biblioteca de juegos", en: "Your game library" },
        "com.heroicgameslauncher.hgl": { nombre: "Heroic", icono: "com.heroicgameslauncher.hgl", es: "Epic, GOG y Amazon", en: "Epic, GOG and Amazon" },
        "net.lutris.Lutris": { nombre: "Lutris", icono: "net.lutris.Lutris", es: "Otras tiendas y emuladores", en: "Other stores and emulators" },
        "waydroid": { nombre: "Waydroid", icono: "waydroid", es: "Apps de Android", en: "Android apps" },
        "org.kde.krita": { nombre: "Krita", icono: "org.kde.krita", es: "Pintura digital", en: "Digital painting" },
        "org.blender.Blender": { nombre: "Blender", icono: "org.blender.Blender", es: "3D y animación", en: "3D and animation" },
        "com.obsproject.Studio": { nombre: "OBS Studio", icono: "com.obsproject.Studio", es: "Grabar y transmitir", en: "Record and stream" },
        "org.kde.kdenlive": { nombre: "Kdenlive", icono: "org.kde.kdenlive", es: "Edición de video", en: "Video editing" },
        "org.gimp.GIMP": { nombre: "GIMP", icono: "org.gimp.GIMP", es: "Edición de fotos", en: "Photo editing" },
        "org.inkscape.Inkscape": { nombre: "Inkscape", icono: "org.inkscape.Inkscape", es: "Dibujo vectorial", en: "Vector drawing" }
    })

    readonly property var grupos: [
        { categorias: ["juegos", "android"], es: "Juegos y Android", en: "Games and Android" },
        { categorias: ["creatividad"], es: "Creatividad", en: "Creativity" }
    ]

    function delGrupo(grupo) {
        const lista = despegue ? despegue.apps : [];
        return lista.filter(a => grupo.categorias.indexOf(a.categoria) >= 0 && datos[a.id] !== undefined);
    }

    readonly property string nota: {
        if (!despegue) {
            return "";
        }
        if (despegue.notaApps === "arm") {
            return Estilo.t("En ARM no hay Steam ni juegos de Windows; las apps creativas sí.",
                            "On ARM there is no Steam or Windows games; the creative apps are here.");
        }
        if (despegue.notaApps === "nvidia") {
            return Estilo.t("Con tarjeta NVIDIA, Waydroid puede no funcionar.",
                            "With an NVIDIA card, Waydroid may not work.");
        }
        return "";
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        Encabezado {
            Layout.fillWidth: true
            titulo: Estilo.t("Tus apps", "Your apps")
            detalle: Estilo.t("Elige tus apps de Flathub y configura Prisma y Engine por separado.",
                              "Choose apps from Flathub and set up Prisma and Engine separately.")
        }

        Text {
            visible: paso.despegue && paso.despegue.apps.length === 0
            text: Estilo.t("Buscando tus apps…", "Looking for your apps…")
            color: Estilo.textoSuave
            font.family: Estilo.letra
            font.pixelSize: 14
        }

        Repeater {
            model: paso.grupos

            ColumnLayout {
                id: grupo
                required property var modelData
                Layout.fillWidth: true
                spacing: 8
                visible: paso.delGrupo(modelData).length > 0

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12

                    Text {
                        text: Estilo.t(grupo.modelData.es, grupo.modelData.en)
                        color: Estilo.texto
                        font.family: Estilo.letra
                        font.pixelSize: 14
                        font.weight: Font.DemiBold
                        Accessible.role: Accessible.Heading
                    }

                    Text {
                        Layout.fillWidth: true
                        visible: grupo.modelData.categorias.indexOf("juegos") >= 0 && paso.nota !== ""
                        text: paso.nota
                        color: Estilo.rosa
                        font.family: Estilo.letra
                        font.pixelSize: 12
                        elide: Text.ElideRight
                    }
                }

                GridLayout {
                    Layout.fillWidth: true
                    columns: 2
                    rowSpacing: 8
                    columnSpacing: 10

                    Repeater {
                        model: paso.delGrupo(grupo.modelData)

                        Hueco {
                            id: app
                            required property var modelData
                            readonly property var info: paso.datos[modelData.id]
                            readonly property bool instalando: paso.despegue.instalando[modelData.id] === true
                            readonly property string accion: {
                                if (!modelData.disponible || (modelData.id === "steam" && !modelData.instalada)) {
                                    return "no";
                                }
                                if (modelData.instalada) {
                                    return "lista";
                                }
                                if (instalando) {
                                    return "instalando";
                                }
                                return modelData.id === "waydroid" ? "configurar" : "instalar";
                            }
                            Layout.fillWidth: true
                            implicitHeight: paso.height < 430 ? 44 : 52
                            radius: 12
                            opacity: accion === "no" ? 0.55 : 1

                            Kirigami.Icon {
                                id: icono
                                anchors.left: parent.left
                                anchors.leftMargin: 12
                                anchors.verticalCenter: parent.verticalCenter
                                width: 30
                                height: 30
                                source: app.info.icono
                                fallback: app.modelData.categoria === "creatividad" ? "applications-graphics" : "applications-games"
                            }

                            Column {
                                anchors.left: icono.right
                                anchors.leftMargin: 10
                                anchors.right: lado.left
                                anchors.rightMargin: 8
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 1

                                Text {
                                    width: parent.width
                                    text: app.info.nombre
                                    color: Estilo.texto
                                    font.family: Estilo.letra
                                    font.pixelSize: 14
                                    font.weight: Font.DemiBold
                                    elide: Text.ElideRight
                                }

                                Text {
                                    width: parent.width
                                    text: Estilo.t(app.info.es, app.info.en)
                                    color: Estilo.textoSuave
                                    font.family: Estilo.letra
                                    font.pixelSize: 12
                                    elide: Text.ElideRight
                                }
                            }

                            // A la derecha: el botón o cómo va.
                            Item {
                                id: lado
                                anchors.right: parent.right
                                anchors.rightMargin: 10
                                anchors.verticalCenter: parent.verticalCenter
                                width: botonApp.visible ? botonApp.implicitWidth : estadoApp.implicitWidth
                                height: 30

                                Boton {
                                    id: botonApp
                                    anchors.right: parent.right
                                    anchors.verticalCenter: parent.verticalCenter
                                    visible: app.accion === "instalar" || app.accion === "configurar"
                                    texto: app.accion === "configurar" ? Estilo.t("Configurar", "Set up") : Estilo.t("Instalar", "Install")
                                    descripcion: texto + " " + app.info.nombre
                                    implicitHeight: 30
                                    onClicked: paso.despegue.instalar(app.modelData.id)
                                }

                                Row {
                                    id: estadoApp
                                    anchors.right: parent.right
                                    anchors.verticalCenter: parent.verticalCenter
                                    visible: app.accion === "lista" || app.accion === "instalando" || app.accion === "no"
                                    spacing: 6

                                    Palomita {
                                        visible: app.accion === "lista"
                                        anchors.verticalCenter: parent.verticalCenter
                                        width: 13
                                        height: 13
                                    }

                                    // Un arco que gira mientras se instala.
                                    Shape {
                                        visible: app.accion === "instalando"
                                        anchors.verticalCenter: parent.verticalCenter
                                        width: 14
                                        height: 14
                                        preferredRendererType: Shape.CurveRenderer

                                        ShapePath {
                                            strokeColor: Estilo.cian
                                            strokeWidth: 2
                                            fillColor: "transparent"
                                            capStyle: ShapePath.RoundCap
                                            PathAngleArc { centerX: 7; centerY: 7; radiusX: 5.5; radiusY: 5.5; startAngle: 0; sweepAngle: 270 }
                                        }

                                        RotationAnimation on rotation {
                                            running: app.accion === "instalando"
                                            from: 0
                                            to: 360
                                            duration: 900
                                            loops: Animation.Infinite
                                        }
                                    }

                                    Text {
                                        anchors.verticalCenter: parent.verticalCenter
                                        text: app.accion === "lista" ? Estilo.t("Instalada", "Installed")
                                            : (app.accion === "instalando" ? Estilo.t("Instalando…", "Installing…")
                                                                           : Estilo.t("No disponible", "Not available"))
                                        color: app.accion === "lista" ? Estilo.cian : Estilo.textoSuave
                                        font.family: Estilo.letra
                                        font.pixelSize: 12
                                    }
                                }
                            }

                            Accessible.role: Accessible.StaticText
                            Accessible.name: info.nombre + ". " + Estilo.t(info.es, info.en)
                        }
                    }
                }
            }
        }

        Item { Layout.fillHeight: true }

        RowLayout {
            Layout.fillWidth: true
            Ordenes { id: abrir }
            Text {
                Layout.fillWidth: true
                text: Estilo.t("Creación 3D · Instalación opcional o vínculo local", "3D creation · Optional installation or local build")
                color: Estilo.textoSuave
                font.family: Estilo.letra
                font.pixelSize: 13
                elide: Text.ElideRight
            }
            Boton {
                texto: Estilo.t("Prisma y Engine", "Prisma and Engine")
                icono: "andromeda-creadores"
                destacado: true
                onClicked: abrir.pedir(["kstart", "--application", "andromeda-creadores"])
            }
        }
    }
}
