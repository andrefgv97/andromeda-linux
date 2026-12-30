/*
    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC
import org.andromeda.estilo

Rectangle {
    id: guia
    property int paso: 0
    property bool ocupado: false
    property var estado: ({})
    property string mensaje: ""
    property bool fallo: false
    readonly property var nombres: [Estilo.t("Audio", "Audio"), "MIDI", "Plugins", Estilo.t("Tocar", "Play"), "Engine"]
    readonly property var proyecto: estado.engine || ({ proyecto: "", valido: false })
    readonly property var propios: (estado.complementos || []).filter(x => (x.andromeda || []).length)
    signal pedir(var argumentos)
    signal aplicacion(string idApp)
    signal cerrar()

    function ejecutar(...args) {
        if (ocupado) return;
        ocupado = true;
        fallo = false;
        mensaje = args[0] === "midi" ? Estilo.t("Toca una tecla o mueve un control en los próximos 8 segundos…",
                                            "Play a key or move a control in the next 8 seconds…")
                  : ["vincular", "proyecto", "elegir-audio"].includes(args[0]) ? Estilo.t("Elige tu archivo en la ventana de selección.", "Choose your file in the picker.")
                  : Estilo.t("Comprobando…", "Checking…");
        pedir(args);
    }

    function actualizar() { ejecutar("estado"); }

    function recibir(accion, datos) {
        ocupado = false;
        if (accion === "estado" && !datos.error)
            estado = datos;
        if (accion !== "repasar" || datos.error) {
            fallo = !!datos.error;
            mensaje = datos.error || datos.aviso || "";
        } else {
            estado = datos;
        }
        if (["elegir", "vincular", "olvidar", "proyecto", "elegir-audio"].includes(accion)) {
            ocupado = true;
            pedir(["repasar"]);
        }
    }

    function ir(i) {
        paso = i;
        mensaje = "";
        fallo = false;
        pagina.contentY = 0;
    }

    Keys.onEscapePressed: cerrar()
    gradient: Gradient {
        GradientStop { position: 0; color: "#261d4c" }
        GradientStop { position: 0.42; color: "#14132c" }
        GradientStop { position: 1; color: "#0e0b20" }
    }

    component Rotulo: Text {
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        color: "#efedff"
        font.family: Estilo.letra
        font.pixelSize: 15
        Accessible.role: Accessible.StaticText
        Accessible.name: text
    }

    component Titulo: Rotulo {
        font.pixelSize: 18
        font.weight: Font.DemiBold
        color: "#8be6ff"
    }

    component Tecla: Boton {
        letra: 14
        implicitHeight: 36
        enabled: !guia.ocupado
        opacity: enabled ? 1 : 0.72
        onActiveFocusChanged: {
            if (!activeFocus) return;
            let contenedor = parent;
            while (contenedor && contenedor !== contenido) contenedor = contenedor.parent;
            if (!contenedor) return;
            const posicion = mapToItem(contenido, 0, 0).y;
            const vista = pagina;
            if (posicion < vista.contentY) vista.contentY = posicion;
            if (posicion + height > vista.contentY + vista.height)
                vista.contentY = posicion + height - vista.height;
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 22
        spacing: 14

        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            Image {
                source: "../../../org.andromeda.estudio/contents/images/joya-encendida.png"
                Layout.preferredWidth: 42
                Layout.preferredHeight: 42
                fillMode: Image.PreserveAspectFit
            }
            Rotulo {
                text: Estilo.t("Preparar el estudio", "Studio setup")
                font.family: Estilo.letraTitulos
                font.pixelSize: 21
                font.weight: Font.Bold
            }
            Tecla {
                texto: Estilo.t("Actualizar", "Refresh")
                icono: "view-refresh"
                onClicked: guia.actualizar()
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            Repeater {
                model: guia.nombres
                Tecla {
                    required property int index
                    required property string modelData
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    texto: "0" + (index + 1) + "   " + modelData
                    destacado: guia.paso === index
                    filo: destacado ? Estilo.cian : null
                    onClicked: guia.ir(index)
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            color: "#140f29"
            radius: 14
            border.color: "#504878"

            Flickable {
                id: pagina
                anchors.fill: parent
                anchors.margins: 16
                clip: true
                contentWidth: width
                contentHeight: contenido.implicitHeight
                QQC.ScrollBar.vertical: QQC.ScrollBar {
                    policy: pagina.contentHeight > pagina.height ? QQC.ScrollBar.AlwaysOn : QQC.ScrollBar.AlwaysOff
                }
                boundsBehavior: Flickable.StopAtBounds

                ColumnLayout {
                    id: contenido
                    width: Math.max(1, pagina.width - 18)
                    spacing: 15

                    ColumnLayout {
                        visible: guia.paso === 0
                        Layout.fillWidth: true
                        spacing: 12
                        Rotulo {
                            text: Estilo.t("Conecta la interfaz y baja el volumen. Usa sus entradas y salidas para grabar y escuchar con el mismo reloj. Pulsa Actualizar tras conectar un dispositivo.",
                                           "Connect the interface and lower the volume. Use its inputs and outputs to record and listen on the same clock. Refresh after connecting a device.")
                        }
                        Repeater {
                            model: ["entrada", "salida"]
                            ColumnLayout {
                                id: grupo
                                required property string modelData
                                readonly property var lista: guia.estado[modelData]
                                Layout.fillWidth: true
                                spacing: 8
                                Titulo { text: grupo.modelData === "entrada" ? Estilo.t("Entrada", "Input") : Estilo.t("Salida", "Output") }
                                Rotulo {
                                    visible: !guia.ocupado && (!grupo.lista || grupo.lista.length === 0)
                                    text: !grupo.lista ? Estilo.t("El servicio de audio no respondió.", "Audio service did not respond.")
                                                       : Estilo.t("Revisa el cable y el perfil en Preferencias de audio.", "Check the cable and the profile in Audio settings.")
                                }
                                Repeater {
                                    model: grupo.lista || []
                                    RowLayout {
                                        id: equipo
                                        required property var modelData
                                        Layout.fillWidth: true
                                        Rotulo {
                                            text: equipo.modelData.texto + (equipo.modelData.formato ? " · " + equipo.modelData.formato : "")
                                                + (equipo.modelData.silencio ? Estilo.t(" · En silencio", " · Muted") : "")
                                        }
                                        Tecla {
                                            texto: equipo.modelData.actual ? Estilo.t("Predeterminada", "Default") : Estilo.t("Elegir", "Use this")
                                            descripcion: texto + " · " + equipo.modelData.texto
                                            filo: equipo.modelData.actual ? Estilo.cian : null
                                            enabled: !guia.ocupado && !equipo.modelData.actual
                                            onClicked: guia.ejecutar("elegir", grupo.modelData, equipo.modelData.nombre)
                                        }
                                    }
                                }
                            }
                        }
                        Rotulo {
                            text: Estilo.t("Abre Modo Estudio y pulsa Probar antes de grabar. La latencia de ida y vuelta requiere un cable y un equipo físico. El botón de latencia muestra las instrucciones.",
                                           "Open Studio Mode and press Test before recording. Round-trip latency needs a cable and real hardware. The latency button shows instructions.")
                        }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 8
                            Tecla { texto: Estilo.t("Modo Estudio", "Studio Mode"); onClicked: guia.aplicacion("andromeda-estudio") }
                            Tecla { texto: Estilo.t("Latencia", "Latency"); onClicked: guia.ejecutar("abrir", "latencia") }
                            Tecla { texto: Estilo.t("¿Por qué no suena?", "Why no sound?"); onClicked: guia.aplicacion("andromeda-suena") }
                        }
                    }

                    ColumnLayout {
                        visible: guia.paso === 1
                        Layout.fillWidth: true
                        spacing: 14
                        Titulo { text: Estilo.t("Prueba tu teclado o controlador", "Test your keyboard or controller") }
                        Rotulo {
                            text: Estilo.t("Conecta el MIDI por USB o a tu interfaz y pulsa Actualizar. Elige un puerto y toca una tecla o mueve una perilla. La prueba solo escucha ese puerto durante 8 segundos como máximo. No guarda las notas.",
                                           "Connect MIDI over USB or through your interface and refresh. Pick a port, then play a key or turn a knob. The check listens to that port for up to 8 seconds and saves no notes.")
                        }
                        Rotulo {
                            visible: !guia.ocupado && !(guia.estado.midi || []).length
                            color: "#ffca8a"
                            text: !guia.estado.midi ? Estilo.t("El secuenciador ALSA no responde. Revisa los permisos y el controlador.", "ALSA sequencer unavailable. Check permissions and drivers.")
                                                   : Estilo.t("No hay puertos de origen. Revisa el cable y vuelve a buscar.", "No source ports. Check the cable and refresh.")
                        }
                        Repeater {
                            model: guia.estado.midi || []
                            RowLayout {
                                id: puerto
                                required property var modelData
                                Layout.fillWidth: true
                                Rotulo { text: puerto.modelData.id + "    " + puerto.modelData.nombre }
                                Tecla {
                                    texto: Estilo.t("Probar MIDI", "Test MIDI")
                                    descripcion: texto + " · " + puerto.modelData.nombre
                                    onClicked: guia.ejecutar("midi", puerto.modelData.id)
                                }
                            }
                        }
                        Rotulo {
                            text: Estilo.t("Para oír notas, abre una pista con un instrumento en Ardour. En qpwgraph une la salida de tu teclado a la entrada MIDI de la pista.",
                                           "To hear notes, open an instrument track in Ardour. In qpwgraph connect your keyboard output to the track’s MIDI input.")
                        }
                        RowLayout {
                            Tecla { texto: "Ardour"; onClicked: guia.aplicacion("ardour9") }
                            Tecla { texto: "qpwgraph"; onClicked: guia.aplicacion("org.rncbc.qpwgraph") }
                        }
                    }

                    ColumnLayout {
                        visible: guia.paso === 2
                        Layout.fillWidth: true
                        spacing: 12
                        Titulo { text: Estilo.t("Plugins de Andromeda", "Andromeda plug-ins") }
                        Rotulo {
                            text: guia.propios.length
                                ? Estilo.t("Coincidencias por nombre o fabricante. Comprueba su origen antes de usarlas en tu DAW.",
                                           "Matches by name or vendor. Check their source before using them in your DAW.")
                                : Estilo.t("No se han identificado plugins nativos de Andromeda.", "No native Andromeda plug-ins identified.")
                        }
                        Repeater {
                            model: guia.propios
                            Rotulo {
                                required property var modelData
                                text: modelData.tipo + "   ·   " + modelData.andromeda.join("   ·   ")
                                color: "#9ef2ee"
                            }
                        }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 8
                            Tecla { texto: Estilo.t("Abrir Ardour", "Open Ardour"); onClicked: guia.aplicacion("ardour9") }
                            Tecla { texto: Estilo.t("Instrumentos y FX", "Instruments and FX"); onClicked: guia.ir(3) }
                        }
                        Titulo { text: Estilo.t("Plugins de Linux", "Linux plugins") + " · " + (guia.estado.maquina || "") }
                        Rotulo {
                            text: Estilo.t("Consigue la versión para tu arquitectura y sigue las instrucciones de licencia del fabricante. Para instalar a mano, abre tu carpeta y copia el paquete entero. Pulsa Actualizar y vuelve a buscar plugins en tu DAW.",
                                           "Get the build for your architecture and follow the vendor’s licensing steps. For manual installation, open your folder and copy the entire bundle. Refresh here and rescan plugins in your DAW.")
                        }
                        Rotulo {
                            text: Estilo.t("Se revisan archivos y arquitectura sin cargar código. Confirma que tu DAW admita el formato. Los plugins de Mac o Windows necesitan otra versión.",
                                           "Files and architecture are checked without loading code. Check your DAW supports the format. Mac and Windows plugins require a different build.")
                            color: "#c9c4ec"
                        }
                        Repeater {
                            model: guia.estado.complementos || []
                            ColumnLayout {
                                id: tipo
                                required property var modelData
                                Layout.fillWidth: true
                                spacing: 4
                                RowLayout {
                                    Layout.fillWidth: true
                                    Rotulo {
                                        text: tipo.modelData.tipo + "   ·   " + tipo.modelData.nativos + Estilo.t(" nativos", " native")
                                            + "   ·   " + tipo.modelData.otros + Estilo.t(" por revisar", " unverified")
                                            + (tipo.modelData.parcial ? Estilo.t(" (parcial)", " (partial)") : "")
                                        color: Estilo.cian
                                    }
                                    Tecla {
                                        texto: Estilo.t("Abrir carpeta", "Open folder")
                                        descripcion: texto + " · " + tipo.modelData.tipo
                                        onClicked: guia.ejecutar("abrir", tipo.modelData.tipo)
                                    }
                                }
                                Rotulo {
                                    visible: tipo.modelData.otros > 0
                                    text: (tipo.modelData.revisar || []).join(" · ") + (tipo.modelData.otros > 6 ? " …" : "")
                                    color: "#ffca8a"
                                    font.pixelSize: 14
                                }
                                Rotulo {
                                    text: [tipo.modelData.personal].concat(tipo.modelData.rutas.filter(x => x !== tipo.modelData.personal)).join("   ·   ")
                                    font.pixelSize: 14
                                }
                            }
                        }
                    }

                    ColumnLayout {
                        visible: guia.paso === 3
                        Layout.fillWidth: true
                        spacing: 11
                        Titulo { text: Estilo.t("Instrumentos y efectos de Andromeda", "Andromeda instruments and effects") }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 8
                            Tecla {
                                texto: "Plugins   ·   " + guia.propios.reduce((n, formato) => n + formato.andromeda.length, 0)
                                descripcion: Estilo.t("Ver plugins nativos de Andromeda", "Show native Andromeda plug-ins")
                                onClicked: guia.ir(2)
                            }
                            Tecla {
                                texto: Estilo.t("Enviar música a Engine", "Send music to Engine")
                                onClicked: guia.ir(4)
                            }
                        }
                        Rotulo {
                            text: Estilo.t("Vincula tu copia HTML de confianza para usarla sin red. El enlace se guarda en tu cuenta. Usa audífonos y permite el micrófono en el navegador solo si vas a tocar.",
                                           "Link your trusted HTML copy for offline use. The link stays in your account. Use headphones and allow microphone access in the browser only when you play.")
                        }
                        Repeater {
                            model: guia.estado.apps || []
                            ColumnLayout {
                                id: app
                                required property var modelData
                                Layout.fillWidth: true
                                spacing: 8
                                Rotulo {
                                    text: app.modelData.nombre
                                    font.weight: Font.DemiBold
                                }
                                Rotulo {
                                    visible: app.modelData.archivo !== ""
                                    text: (app.modelData.disponible ? "" : Estilo.t("No se encuentra · ", "Not found · ")) + app.modelData.archivo
                                    color: app.modelData.disponible ? "#c9c4ec" : "#ffca8a"
                                    font.pixelSize: 14
                                }
                                Flow {
                                    Layout.fillWidth: true
                                    spacing: 8
                                    Tecla {
                                        visible: app.modelData.disponible
                                        texto: Estilo.t("Abrir", "Open")
                                        descripcion: texto + " · " + app.modelData.nombre
                                        destacado: true
                                        onClicked: guia.ejecutar("abrir", app.modelData.id)
                                    }
                                    Tecla {
                                        texto: Estilo.t("Elegir HTML", "Choose HTML")
                                        descripcion: texto + " · " + app.modelData.nombre
                                        onClicked: guia.ejecutar("vincular", app.modelData.id)
                                    }
                                    Tecla {
                                        visible: app.modelData.archivo !== ""
                                        texto: Estilo.t("Desvincular", "Unlink")
                                        descripcion: texto + " · " + app.modelData.nombre
                                        onClicked: guia.ejecutar("olvidar", app.modelData.id)
                                    }
                                    Tecla {
                                        visible: app.modelData.id === "fx"
                                        texto: Estilo.t("FX Lite en línea", "FX Lite online")
                                        onClicked: guia.ejecutar("abrir", "lite")
                                    }
                                }
                            }
                        }
                        Titulo { text: Estilo.t("De la primera idea al escenario", "From idea to stage") }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 8
                            Tecla { texto: "Guitarix"; onClicked: guia.aplicacion("gx_head") }
                            Tecla { texto: "Ardour"; onClicked: guia.aplicacion("ardour9") }
                            Tecla { texto: Estilo.t("Constelaciones", "Constellations"); onClicked: guia.aplicacion("andromeda-constelaciones") }
                            Tecla { texto: Estilo.t("Modo Escenario", "Stage Mode"); onClicked: guia.aplicacion("andromeda-escenario") }
                        }
                    }

                    ColumnLayout {
                        visible: guia.paso === 4
                        Layout.fillWidth: true
                        spacing: 12
                        Titulo { text: Estilo.t("Tu música en Andromeda Engine o Godot", "Your music in Andromeda Engine or Godot") }
                        Rotulo {
                            text: Estilo.t("Elige el archivo project.godot de tu juego. Creación 3D también usará esta carpeta para las escenas de Prisma.",
                                           "Select your game’s project.godot file. 3D Creation will use the same folder for scenes from Prisma.")
                        }
                        Rotulo {
                            color: guia.proyecto.valido ? "#9ef2ee" : "#ffca8a"
                            text: guia.proyecto.valido ? guia.proyecto.proyecto
                                : guia.proyecto.proyecto ? Estilo.t("Revisa la carpeta elegida y pulsa Actualizar.", "Check the selected folder and refresh.")
                                : Estilo.t("Aún no hay proyecto elegido.", "No project selected yet.")
                        }
                        Tecla {
                            texto: guia.proyecto.valido ? Estilo.t("Cambiar proyecto", "Change project") : Estilo.t("Elegir proyecto", "Choose project")
                            destacado: !guia.proyecto.valido
                            onClicked: guia.ejecutar("proyecto")
                        }
                        Rotulo {
                            text: Estilo.t("Exporta una pista WAV PCM u OGG Vorbis en mono o estéreo. Se guardará una copia en res://Musica/ con un nombre libre. En el editor, arrástrala a un AudioStreamPlayer.",
                                           "Export a mono or stereo PCM WAV or Ogg Vorbis track. A copy will be saved under a free name in res://Musica/. In the editor, drag it onto an AudioStreamPlayer.")
                        }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 8
                            Tecla {
                                texto: Estilo.t("Elegir y copiar pista", "Choose and copy track")
                                destacado: guia.proyecto.valido
                                enabled: !guia.ocupado && guia.proyecto.valido
                                onClicked: guia.ejecutar("elegir-audio", guia.proyecto.proyecto)
                            }
                            Tecla { texto: Estilo.t("Abrir Ardour", "Open Ardour"); onClicked: guia.aplicacion("ardour9") }
                        }
                    }
                }
            }
        }

        Rotulo {
            visible: guia.mensaje !== ""
            color: guia.fallo ? "#ffca8a" : "#9ef2ee"
            text: guia.mensaje
        }
        RowLayout {
            Layout.fillWidth: true
            Tecla { visible: guia.paso > 0; texto: Estilo.t("Atrás", "Back"); onClicked: guia.ir(guia.paso - 1) }
            Item { Layout.fillWidth: true }
            Tecla {
                destacado: true
                texto: guia.paso < 3 ? Estilo.t("Siguiente", "Next") : Estilo.t("Listo", "Done")
                onClicked: if (guia.paso < 3) guia.ir(guia.paso + 1); else guia.cerrar()
            }
        }
    }
}
