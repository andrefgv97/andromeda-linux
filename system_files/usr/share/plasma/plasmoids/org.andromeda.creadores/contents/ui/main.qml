// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.andromeda.estilo

PlasmoidItem {
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.icon: "andromeda-creadores"
    preferredRepresentation: fullRepresentation
    toolTipMainText: Estilo.t("Prisma y Engine", "Prisma and Engine")

    fullRepresentation: Taller {
        id: taller
        Layout.minimumWidth: 700
        Layout.minimumHeight: 570
        Layout.preferredWidth: 870
        Layout.preferredHeight: 640
        Llamada { nombre: "creadores"; ventana: taller.Window.window; onArgumento: taller.actualizar() }
        Ordenes { id: ordenes }
        onPedir: (args) => {
            ordenes.leer(["/usr/bin/andromeda-3d"].concat(args, ["--json"]), (datos, codigo) => {
                taller.recibir(args[0], datos, codigo);
            });
        }
        onEstudio: ordenes.pedir(["/usr/libexec/andromeda-ventana", "preparar", "engine"])
        Component.onCompleted: actualizar()
    }
}
