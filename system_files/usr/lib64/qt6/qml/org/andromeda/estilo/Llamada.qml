/*
    Quién abrió la ventana, y con qué. andromeda-ventana deja en la sesión un archivo con el
    argumento (una carpeta, un archivo o nada); aquí se lee al abrirse y cada vez que alguien
    la vuelve a abrir. En ese caso, además, la ventana pasa al frente: sin esto, abrir desde
    el menú una ventana minimizada no hacía nada.

        Llamada { nombre: "ecos"; ventana: laVentana; onArgumento: (carpeta) => { … } }

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtCore
import QtQuick
import Qt.labs.folderlistmodel

Item {
    id: llamada

    property string nombre: ""
    property var ventana: null
    property real cuando: 0
    property real leido: -1

    signal argumento(string valor)

    visible: false

    function mirar() {
        const fecha = carpeta.count > 0 ? carpeta.get(0, "fileModified").getTime() : -1;
        if (fecha === leido || nombre === "") {
            return;
        }
        leido = fecha;
        ordenes.correr("cat \"${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/andromeda/ventana-" + nombre + ".json\" 2>/dev/null", (salida) => {
            let datos;
            try {
                datos = JSON.parse(salida);
            } catch (e) {
                return;  // Se abrió por otro lado, sin argumento.
            }
            const primera = llamada.cuando === 0;
            if (datos.cuando <= llamada.cuando) {
                return;
            }
            llamada.cuando = datos.cuando;
            if (!primera && llamada.ventana) {
                llamada.ventana.show();
                llamada.ventana.raise();
                llamada.ventana.requestActivate();
            }
            if (datos.argumento !== "" && (!primera || Date.now() / 1000 - datos.cuando < 30)) {
                llamada.argumento(datos.argumento);
            }
        });
    }

    Ordenes { id: ordenes }

    // El sistema avisa cuando cambia la carpeta: no hay que estar preguntando.
    FolderListModel {
        id: carpeta
        folder: StandardPaths.writableLocation(StandardPaths.RuntimeLocation) + "/andromeda"
        nameFilters: ["ventana-" + llamada.nombre + ".json"]
        showDirs: false
        onStatusChanged: llamada.mirar()
        onCountChanged: llamada.mirar()
        onDataChanged: llamada.mirar()
    }
}
