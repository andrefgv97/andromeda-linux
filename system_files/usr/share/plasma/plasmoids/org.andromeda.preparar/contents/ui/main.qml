/*
    Preparar el estudio. Las acciones y las lecturas se hacen por separado.
    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.andromeda.estilo

PlasmoidItem {
    id: raiz
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.icon: "andromeda-estudio"
    preferredRepresentation: fullRepresentation
    toolTipMainText: Estilo.t("Preparar el estudio", "Studio setup")

    fullRepresentation: Guia {
        id: guia
        Layout.minimumWidth: 660
        Layout.minimumHeight: 480
        Layout.preferredWidth: 850
        Layout.preferredHeight: 610
        focus: true

        Llamada {
            nombre: "preparar"
            ventana: guia.Window.window
            onArgumento: (valor) => {
                if (valor === "tocar" || valor === "engine") {
                    guia.ir(valor === "tocar" ? 3 : 4);
                    if (!guia.ocupado) guia.actualizar();
                }
            }
        }
        Ordenes { id: ordenes }

        onPedir: (argumentos) => {
            const args = argumentos[0] === "repasar" ? ["estado"] : argumentos;
            ordenes.leer(["/usr/bin/andromeda-preparar"].concat(args), (datos) => {
                guia.recibir(argumentos[0], datos);
            });
        }
        onAplicacion: (idApp) => {
            ordenes.pedir(["kstart", "--application", idApp], (salida, codigo) => {
                if (codigo !== 0)
                    guia.recibir("app", {error: Estilo.t("No se pudo abrir la aplicación.", "Cannot open the application.")});
            });
        }
        onCerrar: if (guia.Window.window) guia.Window.window.close()
        Component.onCompleted: {
            actualizar();
            ajustar.start();
        }
        Timer {
            id: ajustar
            interval: 80
            onTriggered: {
                const ventana = guia.Window.window;
                if (ventana && ventana.width <= 660 && Screen.desktopAvailableWidth >= 900 && Screen.desktopAvailableHeight >= 690) {
                    ventana.width = 850;
                    ventana.height = 610;
                }
            }
        }
    }
}
