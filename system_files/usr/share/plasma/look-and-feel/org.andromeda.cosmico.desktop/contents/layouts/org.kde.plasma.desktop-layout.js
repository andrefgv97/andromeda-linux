// Andromeda cósmico: barra arriba con el menú de la app, dock flotante abajo,
// la galaxia animada de fondo y los widgets de Andromeda en el escritorio.

const barra = new Panel;
barra.location = "top";
barra.height = 2 * Math.round(gridUnit * 1.9 / 2);
barra.floating = false;
barra.opacity = "translucent";

const menu = barra.addWidget("org.kde.plasma.kickoff");
menu.currentConfigGroup = ["General"];
menu.writeConfig("icon", "andromeda-logo");
menu.currentConfigGroup = ["Shortcuts"];
menu.writeConfig("global", "Alt+F1");

// El Cubo, chiquito: un clic lo abre en grande.
if (knownWidgetTypes.indexOf("org.andromeda.cubo") >= 0) {
    barra.addWidget("org.andromeda.cubo");
}
barra.addWidget("org.kde.plasma.appmenu");
barra.addWidget("org.kde.plasma.panelspacer");
barra.addWidget("org.kde.plasma.systemtray");
// El ambiente y la música del tema: un caracol y una cajita de música. Vienen apagados.
barra.addWidget("org.andromeda.ambiente");
// La luz del Modo Estudio: un clic y el equipo se dedica a grabar. Va después de la bandeja
// porque al encender aparecen íconos en ella y crece hacia la izquierda: así no se mueve.
barra.addWidget("org.andromeda.estudio");
// «Actualizar ahora»: gira mientras baja una versión y brilla cuando hay una lista.
barra.addWidget("org.andromeda.actualizar");

const reloj = barra.addWidget("org.kde.plasma.digitalclock");
reloj.currentConfigGroup = ["Appearance"];
reloj.writeConfig("showDate", true);
reloj.writeConfig("dateDisplayFormat", "BesideTime");
reloj.writeConfig("dateFormat", "custom");
// El espacio que no se corta separa el punto de la hora: uno normal, al final, no se dibujaría.
reloj.writeConfig("customDateFormat", "ddd d MMM '·\u00a0'");
// Un respiro para que la hora no toque la orilla de la pantalla.
const respiro = barra.addWidget("org.kde.plasma.panelspacer");
respiro.currentConfigGroup = ["General"];
respiro.writeConfig("expanding", false);
respiro.writeConfig("length", 6);

const dock = new Panel;
dock.location = "bottom";
// En puntos, y crece con la letra: la misma cuenta de python/andromeda/temas.py, que reconoce su alto.
dock.height = 2 * Math.round(62 * Math.max(1, gridUnit / 18) / 2);
dock.floating = true;
dock.lengthMode = "fit";
dock.alignment = "center";
dock.hiding = "dodgewindows";

const tareas = dock.addWidget("org.kde.plasma.icontasks");
tareas.currentConfigGroup = ["General"];
// Los que no estén instalados (Steam en ARM, por ejemplo) simplemente no aparecen.
tareas.writeConfig("launchers", [
    "applications:org.kde.dolphin.desktop",
    "preferred://browser",
    "applications:steam.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:io.github.kolunmi.Bazaar.desktop",
    "applications:andromeda-phantom-browser.desktop",
    "applications:systemsettings.desktop"
]);
dock.addWidget("org.kde.plasma.marginsseparator");
dock.addWidget("org.kde.plasma.trash");

const escritorios = desktops();
for (let i = 0; i < escritorios.length; ++i) {
    const escritorio = escritorios[i];
    escritorio.wallpaperPlugin = "org.andromeda.vivos";
    escritorio.currentConfigGroup = ["Wallpaper", "org.andromeda.vivos", "General"];
    escritorio.writeConfig("Escena", "galaxia");
    escritorio.writeConfig("Animacion", true);
}

// Widgets en la pantalla principal, debajo de la barra: a la izquierda sonando ahora,
// el afinador y la grabadora de ideas; a la derecha el metrónomo, los medidores del
// sistema y el cielo de esta noche. Los que no caben sobre el dock (pantallas bajas)
// se quedan en «Añadir widgets». (El mismo acomodo usa /usr/libexec/andromeda-tema-usuario
// para las cuentas que ya existían.)
for (let i = 0; i < escritorios.length; ++i) {
    const escritorio = escritorios[i];
    if (escritorio.screen !== 0) {
        continue;
    }
    const pantalla = screenGeometry(escritorio.screen);
    const ancho = 384;
    const orilla = Math.round(gridUnit * 1.5);
    const arriba = Math.round(gridUnit * 3);
    const hueco = Math.round(gridUnit / 2);
    const limite = pantalla.height - Math.round(gridUnit * 5);
    const derecha = pantalla.width - ancho - orilla;
    const columnas = [
        [orilla, [["org.andromeda.sonando", 198], ["org.andromeda.afinador", 258], ["org.andromeda.ideas", 248]]],
        [derecha, [["org.andromeda.metronomo", 262], ["org.andromeda.sistema", 182], ["org.andromeda.cielo", 214]]]
    ];
    for (const [x, lista] of columnas) {
        let y = arriba;
        for (const [tipo, alto] of lista) {
            if (y + alto > limite) {
                break;
            }
            escritorio.addWidget(tipo, x, y, ancho, alto);
            y += alto + hueco;
        }
    }
}
