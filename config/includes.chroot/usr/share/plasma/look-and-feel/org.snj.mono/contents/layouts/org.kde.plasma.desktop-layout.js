// Disposition par défaut de SNJ OS : une barre des tâches en bas, façon Windows.
// [menu] [applis épinglées + fenêtres ouvertes] ........ [zone de notif] [horloge] [bureau]

var panel = new Panel;
panel.location = "bottom";
panel.height = 2 * Math.floor(gridUnit * 2.5 / 2);
panel.floating = true;

var menu = panel.addWidget("org.kde.plasma.kickoff");
menu.currentConfigGroup = ["General"];
menu.writeConfig("icon", "/usr/share/snj/logo.svg");
// Favoris du menu (importés au premier lancement)
menu.writeConfig("favorites", [
    "applications:snj-setup.desktop",
    "preferred://browser",
    "applications:org.kde.dolphin.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:steam.desktop",
    "applications:org.kde.plasma-systemmonitor.desktop",
    "applications:systemsettings.desktop"
]);
menu.writeConfig("favoritesPortedToKAstats", false);

var tasks = panel.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "applications:org.kde.dolphin.desktop",
    "applications:firefox-esr.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:steam.desktop",
    "applications:snj-setup.desktop"
]);
tasks.writeConfig("groupingStrategy", 0);   // une icône par fenêtre, comme Windows
tasks.writeConfig("showOnlyCurrentDesktop", false);

panel.addWidget("org.kde.plasma.panelspacer");
panel.addWidget("org.kde.plasma.systemtray");

var clock = panel.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("autoFontAndSize", false);
clock.writeConfig("fontFamily", "Doto");
clock.writeConfig("boldText", true);
clock.writeConfig("dateDisplayFormat", "BesideTime");

panel.addWidget("org.kde.plasma.showdesktop");

var allDesktops = desktops();
for (var i = 0; i < allDesktops.length; i++) {
    var d = allDesktops[i];
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    d.writeConfig("Image", "file:///usr/share/wallpapers/SNJ/");
}
