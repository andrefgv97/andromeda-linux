// Andromeda cósmico: barra arriba con el menú de la app, dock flotante abajo
// y la galaxia animada de fondo.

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

barra.addWidget("org.kde.plasma.appmenu");
barra.addWidget("org.kde.plasma.panelspacer");
barra.addWidget("org.kde.plasma.systemtray");

const reloj = barra.addWidget("org.kde.plasma.digitalclock");
reloj.currentConfigGroup = ["Appearance"];
reloj.writeConfig("showDate", true);
reloj.writeConfig("dateDisplayFormat", "BesideTime");
reloj.writeConfig("dateFormat", "custom");
reloj.writeConfig("customDateFormat", "ddd d MMM");

const dock = new Panel;
dock.location = "bottom";
dock.height = 2 * Math.round(gridUnit * 3.4 / 2);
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
    escritorio.wallpaperPlugin = "org.andromeda.cosmos";
    escritorio.currentConfigGroup = ["Wallpaper", "org.andromeda.cosmos", "General"];
    escritorio.writeConfig("Animacion", true);
}
