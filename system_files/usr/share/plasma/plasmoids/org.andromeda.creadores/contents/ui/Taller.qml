// SPDX-License-Identifier: GPL-2.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import org.andromeda.estilo

Rectangle {
    id: taller
    property var datos: ({})
    property bool ocupado: false
    property bool fallo: false
    property string aviso: ""
    property string confirmar: ""
    property string opcion: ""
    readonly property bool enProyecto: datos.valido === true
    readonly property color azul: "#74e5ec"
    readonly property color rosa: "#ffafd8"
    signal pedir(var args)
    signal estudio()

    function actualizar() {
        if (!ocupado) {
            ocupado = true;
            pedir(["estado"]);
        }
    }
    function ejecutar(...args) {
        if (ocupado) return;
        confirmar = "";
        fallo = false;
        ocupado = true;
        aviso = args[0] === "instalar"
            ? Estilo.t("Descargando y verificando los archivos. Mantén abierta la ventana.", "Downloading and verifying files. Keep this window open.")
            : Estilo.t("Procesando…", "Working…");
        pedir(args);
    }
    function recibir(orden, respuesta, codigo) {
        ocupado = false;
        if (!respuesta || codigo || respuesta.error) {
            fallo = true;
            aviso = (respuesta && respuesta.error) || Estilo.t("No se pudo completar.", "Could not complete this action.");
        } else if (orden === "estado") {
            datos = respuesta;
        } else {
            aviso = respuesta.mensaje || respuesta.recurso || Estilo.t("Proyecto elegido.", "Project selected.");
            actualizar();
        }
    }
    function autorizar(cual) {
        confirmar = cual;
        fallo = false;
        aviso = cual === "prisma" ? Estilo.t("Prisma con Blender 5.3.1 · 406 MB de descarga. Requiere 2.4 GiB libres.", "Prisma with Blender 5.3.1 · 406 MB download. Requires 2.4 GiB free.")
              : cual === "engine" ? Estilo.t("Compatibilidad con Engine · Descarga Godot 4.8 oficial (hasta 67 MB).", "Engine compatibility · Download official Godot 4.8 (up to 67 MB).")
              : Estilo.t("Se añadirá addons/andromeda_creacion al proyecto. Actívalo después en Plugins.", "Adds addons/andromeda_creacion to your project. Enable it later in Plugins.");
    }

    gradient: Gradient {
        GradientStop { position: 0; color: "#22213F" }
        GradientStop { position: 1; color: "#0C101D" }
    }
    focus: true
    Keys.onEscapePressed: { confirmar = ""; aviso = ""; }
    component Texto: Text {
        font.family: Estilo.letra
        font.pixelSize: 14
        color: "#f2edff"
        textFormat: Text.PlainText
        elide: Text.ElideRight
        Accessible.role: Accessible.StaticText
        Accessible.name: text
    }
    component Tecla: T.Button {
        id: tecla
        property color acento: "transparent"
        property bool posible: true
        property bool respuesta: false
        enabled: posible && !taller.ocupado && (respuesta || !taller.confirmar)
        implicitHeight: 34
        implicitWidth: Math.max(60, titulo.implicitWidth + 24)
        hoverEnabled: true
        focusPolicy: Qt.StrongFocus
        Accessible.name: text
        Accessible.role: Accessible.Button
        Keys.onReturnPressed: click()
        Keys.onEnterPressed: click()
        background: Rectangle {
            radius: 8
            border.width: tecla.activeFocus ? 2 : 1
            border.color: tecla.activeFocus || tecla.hovered ? "#ffffff" : "#615f82"
            color: tecla.down ? "#fbf2ff" : tecla.acento.a ? tecla.acento : tecla.hovered ? "#383d61" : "#191e34"
            opacity: tecla.enabled ? 1 : 0.45
        }
        contentItem: Texto {
            id: titulo
            text: tecla.text
            font.pixelSize: 13
            font.weight: Font.DemiBold
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            color: tecla.down || tecla.acento.a ? "#14132A" : tecla.enabled ? "#efeaff" : "#85859a"
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: 10
        }
    }
    component Editor: Rectangle {
        id: ficha
        required property string clave
        readonly property bool prisma: clave === "prisma"
        readonly property string nombre: prisma ? "Prisma" : "Engine"
        readonly property color linea: prisma ? taller.rosa : taller.azul
        readonly property string tipo: taller.datos["tipo_" + clave] || ""
        readonly property bool vinculo: tipo === "vinculado" || tipo === "perdido"
        readonly property bool lista: taller.datos[clave] === true
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        Layout.fillHeight: true
        Layout.minimumHeight: 174
        radius: 15
        border.color: prisma ? "#775774" : "#40697c"
        gradient: Gradient {
            GradientStop { position: 0; color: ficha.prisma ? "#3d284a" : "#183a4d" }
            GradientStop { position: 1; color: "#14182d" }
        }
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 15
            spacing: 6
            RowLayout {
                spacing: 9
                Rectangle { width: 10; height: 10; radius: 3; rotation: 45; color: ficha.linea }
                Texto {
                    Layout.fillWidth: true
                    text: ficha.nombre
                    color: ficha.linea
                    font.pixelSize: 23
                    font.bold: true
                }
                Texto {
                    text: ficha.tipo === "plantilla" ? "Blender 5.3.1" : ficha.tipo === "godot" ? "Godot 4.8"
                        : ficha.tipo === "perdido" ? Estilo.t("Sin archivo", "File missing")
                        : ficha.lista ? Estilo.t("Disponible", "Ready") : Estilo.t("Opcional", "Optional")
                    font.pixelSize: 12
                }
            }
            Texto {
                Layout.fillWidth: true
                Layout.fillHeight: true
                wrapMode: Text.WordWrap
                maximumLineCount: 4
                font.pixelSize: 13
                color: "#dbd9ec"
                text: ficha.prisma
                    ? Estilo.t("Modela, revisa mallas y crea tomas. Puedes instalar Prisma sobre Blender o vincular tu edición nativa.",
                               "Model, inspect meshes and create takes. Install Prisma on Blender or link your native edition.")
                    : Estilo.t("Vincula tu edición nativa de Engine o usa la integración con Godot 4.8 para montar y probar escenas.",
                               "Link your native Engine build or use the Godot 4.8 integration to assemble and play scenes.")
            }
            RowLayout {
                Layout.fillWidth: true
                Tecla {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    acento: ficha.linea
                    text: ficha.lista ? Estilo.t("Abrir ", "Open ") + (ficha.tipo === "godot" ? "Godot 4.8" : ficha.nombre)
                        : ficha.prisma ? Estilo.t("Instalar Prisma", "Install Prisma") : Estilo.t("Instalar Godot 4.8", "Install Godot 4.8")
                    posible: ficha.lista || (!ficha.vinculo && taller.datos["instalable_" + ficha.clave] === true)
                    onClicked: ficha.lista ? taller.ejecutar("abrir", ficha.clave) : taller.autorizar(ficha.clave)
                }
                Tecla {
                    text: ficha.vinculo ? Estilo.t("Desvincular", "Unlink") : Estilo.t("Vincular", "Link build")
                    onClicked: taller.ejecutar(ficha.vinculo ? "desvincular" : "vincular", ficha.clave)
                }
            }
            Tecla {
                Layout.fillWidth: true
                text: ficha.prisma ? Estilo.t("Abrir Blender", "Open Blender") : Estilo.t("Abrir Godot del sistema", "Open system Godot")
                posible: ficha.prisma ? !!taller.datos.blender : !!taller.datos.godot
                onClicked: taller.ejecutar("abrir", ficha.prisma ? "blender" : "godot")
            }
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 21
        spacing: 12
        RowLayout {
            Layout.fillWidth: true
            ColumnLayout {
                spacing: 3
                Texto {
                    text: Estilo.t("Creación 3D", "3D creation")
                    font.pixelSize: 27
                    font.bold: true
                }
                Texto {
                    Layout.fillWidth: true
                    color: "#c4c1dd"
                    text: Estilo.t("Editores, modelos y música en un proyecto local", "Editors, models and music in a local project")
                }
            }
            Item { Layout.fillWidth: true }
            Tecla {
                text: Estilo.t("Actualizar", "Refresh")
                onClicked: { taller.aviso = ""; taller.actualizar(); }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.maximumHeight: 235
            spacing: 14
            Editor { clave: "prisma" }
            Editor { clave: "engine" }
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 191
            border.color: "#504f70"
            color: "#191b32"
            radius: 15
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 15
                spacing: 9
                RowLayout {
                    Texto {
                        text: Estilo.t("Proyecto de destino", "Destination project")
                        font.pixelSize: 18
                        font.bold: true
                        Layout.fillWidth: true
                    }
                    Tecla {
                        text: Estilo.t("Elegir proyecto", "Choose project")
                        onClicked: taller.ejecutar("proyecto")
                    }
                    Tecla {
                        text: Estilo.t("Abrir proyecto", "Open project")
                        posible: taller.enProyecto && (taller.datos.engine || taller.datos.godot || false)
                        onClicked: taller.ejecutar("abrir", taller.datos.engine ? "engine" : "godot", "--proyecto")
                    }
                }
                Texto {
                    Layout.fillWidth: true
                    elide: Text.ElideMiddle
                    color: taller.enProyecto ? taller.azul : "#d0cce0"
                    text: taller.enProyecto ? taller.datos.proyecto : Estilo.t("Elige el archivo project.godot de un proyecto de confianza.", "Choose project.godot from a trusted project.")
                }
                Rectangle { Layout.fillWidth: true; height: 1; color: "#464968" }
                RowLayout {
                    Layout.fillWidth: true
                    Tecla {
                        Layout.fillWidth: true
                        text: Estilo.t("Enviar modelo", "Send model")
                        posible: taller.enProyecto
                        acento: taller.rosa
                        onClicked: taller.ejecutar("enviar")
                    }
                    Tecla {
                        Layout.fillWidth: true
                        text: Estilo.t("Música y FX", "Music and FX")
                        onClicked: taller.estudio()
                    }
                    Tecla {
                        Layout.fillWidth: true
                        text: taller.datos.complemento ? Estilo.t("Quitar exportador", "Disable exporter") : Estilo.t("Activar exportador", "Enable exporter")
                        onClicked: taller.ejecutar("complemento", "prisma", taller.datos.complemento ? "off" : "on")
                    }
                    Tecla {
                        Layout.fillWidth: true
                        text: Estilo.t("Plugin de Engine", "Engine plugin")
                        posible: taller.enProyecto
                        onClicked: taller.autorizar("plugin")
                    }
                }
                Texto {
                    Layout.fillWidth: true
                    font.pixelSize: 12
                    color: "#c1c4e1"
                    text: Estilo.t("El exportador añade Enviar a Engine o Godot en Archivo → Exportar de Prisma o Blender nativo.",
                                   "The exporter adds Send to Engine or Godot to File → Export in Prisma or native Blender.")
                    wrapMode: Text.WordWrap
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 52
            Texto {
                Layout.fillWidth: true
                Layout.fillHeight: true
                font.pixelSize: 13
                color: taller.fallo ? "#ffb79b" : "#d9deed"
                verticalAlignment: Text.AlignVCenter
                wrapMode: Text.WordWrap
                maximumLineCount: 3
                text: taller.aviso || Estilo.t("Las descargas son opcionales. Vincula solo ejecutables de confianza.", "Downloads are optional. Link trusted executables only.")
            }
            Tecla {
                visible: taller.confirmar !== ""
                respuesta: true
                text: Estilo.t("Cancelar", "Cancel")
                onClicked: { taller.confirmar = ""; taller.aviso = ""; }
            }
            Tecla {
                visible: taller.confirmar !== ""
                respuesta: true
                acento: taller.azul
                text: Estilo.t("Instalar", "Install")
                onClicked: taller.confirmar === "plugin" ? taller.ejecutar("complemento", "engine") : taller.ejecutar("instalar", taller.confirmar)
            }
        }
    }
}
