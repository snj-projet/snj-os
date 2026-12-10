#!/usr/bin/env python3
"""SNJ Setup : centre de configuration graphique de SNJ OS.

Installe des applis (Flathub), des outils de jeu, les outils cyber, le pilote NVIDIA
et fait les mises à jour, sans passer par le terminal.
Les actions root passent par pkexec et /usr/local/lib/snj/snj-root (liste fermée d'actions).
"""
from __future__ import annotations

import json
import os
import pwd
import shutil
import unicodedata
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QByteArray, QObject, QProcess, QRectF, QStandardPaths, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QDesktopServices, QFont, QIcon, QImage, QKeySequence, QPainter, QPainterPath, QPixmap, QShortcut
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkDiskCache, QNetworkReply, QNetworkRequest
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

RED = "#D71921"
ROOT_HELPER = "/usr/local/lib/snj/snj-root"
TOOLS_LIST = "/usr/share/snj/cyber-tools.list"
LOGO = "/usr/share/snj/logo.svg"
FLATHUB_URL = "https://dl.flathub.org/repo/flathub.flatpakrepo"
FLATHUB_SEARCH = "https://flathub.org/api/v2/search"
FLATHUB_MAX = 12  # résultats Flathub affichés en plus de la liste
ICON_URL = "https://dl.flathub.org/repo/appstream/x86_64/icons/128x128/{}.png"
ICON_SIZE = 40
ICON_CACHE = Path.home() / ".cache/snj-setup/icons"
APP_UPDATE = "/usr/local/lib/snj/snj-app-update"
UPDATE_RESULT = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "snj/last-update.json"
WELCOME_DONE = Path.home() / ".config/snj/welcome-done"
GFN_URL = "https://play.geforcenow.com"
MOK_PUB = Path("/var/lib/dkms/mok.pub")
MOK_PASSWORD = "12345678"  # le même que snj-root


@dataclass(frozen=True)
class App:
    app_id: str
    name: str
    desc: str
    # Pas sur Flathub : paquet Debian installé par « snj-root app <nom> » (app_id = "snj:<nom>"),
    # depuis la source officielle (voir /usr/local/lib/snj/install-vpn et install-periph)
    deb: str = ""
    # Appli Flathub qui a besoin d'un réglage système en plus (règles udev…) : « snj-root app <setup> »
    # après son installation, « snj-root app-remove <setup> » après sa désinstallation
    setup: str = ""

    @property
    def root_name(self) -> str:
        return self.setup or self.app_id.removeprefix("snj:")


Section = tuple[str, list[App]]

# Identifiants vérifiés sur Flathub (API appstream) le 2026-12-08.
APPS: list[Section] = [
    ("Communication", [
        App("com.discordapp.Discord", "Discord", "Vocal et chat avec tes potes"),
        App("dev.vencord.Vesktop", "Vesktop", "Discord avec partage d'écran et son qui marchent mieux sous Linux"),
        App("com.rtosta.zapzap", "WhatsApp (ZapZap)", "WhatsApp sur le PC"),
        App("org.telegram.desktop", "Telegram", "Messagerie"),
        App("org.signal.Signal", "Signal", "Messagerie chiffrée"),
        App("com.viber.Viber", "Viber", "Appels et messages"),
        App("info.mumble.Mumble", "Mumble", "Vocal de groupe très léger, faible latence"),
        App("im.riot.Riot", "Element", "Messagerie Matrix, chiffrée et décentralisée"),
        App("com.github.IsmaelMartinez.teams_for_linux", "Teams", "Microsoft Teams (école, boulot)"),
        App("us.zoom.Zoom", "Zoom", "Visioconférence"),
        App("com.slack.Slack", "Slack", "Messagerie d'équipe"),
        App("org.mozilla.Thunderbird", "Thunderbird", "Mails (Gmail, Outlook…)"),
        App("me.proton.Mail", "Proton Mail", "Mails chiffrés de Proton"),
    ]),
    ("Navigateurs", [
        App("com.google.Chrome", "Google Chrome", "Navigateur web"),
        App("org.mozilla.firefox", "Firefox (dernière version)", "Le Firefox le plus récent (le système a déjà Firefox ESR)"),
        App("com.brave.Browser", "Brave", "Navigateur axé vie privée, bloque les pubs"),
        App("com.microsoft.Edge", "Microsoft Edge", "Le navigateur de Windows"),
        App("com.opera.Opera", "Opera", "Navigateur avec VPN intégré"),
        App("com.vivaldi.Vivaldi", "Vivaldi", "Navigateur très personnalisable"),
        App("app.zen_browser.zen", "Zen", "Navigateur moderne basé sur Firefox, onglets sur le côté"),
        App("org.chromium.Chromium", "Chromium", "La base libre de Chrome"),
        App("io.gitlab.librewolf-community", "LibreWolf", "Firefox sans pistage"),
        App("org.torproject.torbrowser-launcher", "Tor Browser", "Naviguer de façon anonyme"),
        App("net.mullvad.MullvadBrowser", "Mullvad Browser", "Navigateur anti-pistage"),
    ]),
    ("Musique et audio", [
        App("com.spotify.Client", "Spotify", "Musique en streaming"),
        App("com.mastermindzh.tidal-hifi", "TIDAL", "Musique en haute qualité"),
        App("de.haeckerfelix.Shortwave", "Shortwave", "Radios du monde entier"),
        App("org.strawberrymusicplayer.strawberry", "Strawberry", "Lecteur pour ta collection de musique"),
        App("io.bassi.Amberol", "Amberol", "Lecteur de musique tout simple"),
        App("com.github.wwmm.easyeffects", "Easy Effects", "Égaliseur, effets et réduction de bruit du micro"),
        App("org.audacityteam.Audacity", "Audacity", "Enregistrer et modifier du son"),
        App("io.lmms.LMMS", "LMMS", "Faire de la musique (type FL Studio)"),
        App("org.ardour.Ardour", "Ardour", "Studio d'enregistrement pro"),
        App("org.musescore.MuseScore", "MuseScore", "Écrire et jouer des partitions"),
    ]),
    ("Vidéo et streaming", [
        App("org.videolan.VLC", "VLC (Flathub)", "Lit toutes les vidéos (déjà installé en version système)"),
        App("io.mpv.Mpv", "mpv", "Lecteur vidéo léger et rapide"),
        App("io.github.celluloid_player.Celluloid", "Celluloid", "Lecteur vidéo simple"),
        App("com.stremio.Stremio", "Stremio", "Films et séries en streaming"),
        App("tv.plex.PlexDesktop", "Plex", "Tes films et séries, partout"),
        App("com.github.iwalton3.jellyfin-media-player", "Jellyfin", "Lecteur pour ton serveur Jellyfin"),
        App("tv.kodi.Kodi", "Kodi", "Centre multimédia pour la télé"),
        App("org.nickvision.tubeconverter", "Parabolic", "Télécharger vidéos et musiques du web"),
        App("com.obsproject.Studio", "OBS Studio", "Streamer et enregistrer l'écran"),
        App("org.kde.kdenlive", "Kdenlive", "Montage vidéo"),
        App("org.shotcut.Shotcut", "Shotcut", "Montage vidéo simple"),
        App("org.openshot.OpenShot", "OpenShot", "Montage vidéo pour débuter"),
        App("fr.handbrake.ghb", "HandBrake", "Convertir et compresser des vidéos"),
    ]),
    ("Photo, dessin et 3D", [
        App("org.gimp.GIMP", "GIMP", "Retouche photo (type Photoshop)"),
        App("com.github.PintaProject.Pinta", "Pinta", "Dessin et retouche simples (type Paint.NET)"),
        App("org.kde.kolourpaint", "KolourPaint", "Le Paint de toujours"),
        App("org.kde.krita", "Krita", "Dessin et peinture numérique"),
        App("org.inkscape.Inkscape", "Inkscape", "Dessin vectoriel, logos"),
        App("com.github.libresprite.LibreSprite", "LibreSprite", "Pixel art et animations"),
        App("org.darktable.Darktable", "darktable", "Développer tes photos RAW (type Lightroom)"),
        App("org.kde.digikam", "digiKam", "Ranger et retrouver tes photos"),
        App("org.upscayl.Upscayl", "Upscayl", "Agrandir une image sans flou (IA)"),
        App("org.blender.Blender", "Blender", "3D, animation, effets spéciaux"),
        App("org.freecad.FreeCAD", "FreeCAD", "Conception 3D de pièces"),
        App("com.ultimaker.cura", "Cura", "Préparer une impression 3D"),
    ]),
    ("Bureautique, notes et études", [
        App("org.onlyoffice.desktopeditors", "OnlyOffice", "Word, Excel, PowerPoint très compatibles"),
        App("org.libreoffice.LibreOffice", "LibreOffice (Flathub)", "Suite bureautique, dernière version"),
        App("md.obsidian.Obsidian", "Obsidian", "Prise de notes"),
        App("net.cozic.joplin_desktop", "Joplin", "Notes et listes, synchronisées"),
        App("com.logseq.Logseq", "Logseq", "Notes reliées entre elles"),
        App("com.github.xournalpp.xournalpp", "Xournal++", "Notes à la main, annoter des PDF"),
        App("net.ankiweb.Anki", "Anki", "Réviser avec des cartes mémoire"),
        App("org.geogebra.GeoGebra", "GeoGebra", "Maths : géométrie, graphiques"),
        App("org.stellarium.Stellarium", "Stellarium", "Planétarium : le ciel en direct"),
        App("org.zotero.Zotero", "Zotero", "Ranger tes sources et citer (mémoires)"),
        App("com.calibre_ebook.calibre", "calibre", "Gérer et convertir tes livres numériques"),
    ]),
    ("Code et développement", [
        App("com.visualstudio.code", "VS Code", "Éditeur de code"),
        App("com.vscodium.codium", "VSCodium", "VS Code sans pistage"),
        App("dev.zed.Zed", "Zed", "Éditeur de code très rapide"),
        App("com.sublimetext.three", "Sublime Text", "Éditeur de texte et de code"),
        App("com.jetbrains.IntelliJ-IDEA-Community", "IntelliJ IDEA", "Java et Kotlin"),
        App("com.jetbrains.PyCharm-Community", "PyCharm", "Python"),
        App("com.google.AndroidStudio", "Android Studio", "Créer des applis Android"),
        App("io.github.shiftey.Desktop", "GitHub Desktop", "Git sans ligne de commande"),
        App("com.getpostman.Postman", "Postman", "Tester des API"),
        App("rest.insomnia.Insomnia", "Insomnia", "Tester des API, open source"),
        App("io.dbeaver.DBeaverCommunity", "DBeaver", "Bases de données"),
        App("io.podman_desktop.PodmanDesktop", "Podman Desktop", "Conteneurs (type Docker Desktop)"),
        App("cc.arduino.IDE2", "Arduino IDE", "Programmer des cartes Arduino"),
    ]),
    ("Sécurité et vie privée", [
        App("com.bitwarden.desktop", "Bitwarden", "Gestionnaire de mots de passe"),
        App("me.proton.Pass", "Proton Pass", "Mots de passe de Proton"),
        App("org.keepassxc.KeePassXC", "KeePassXC", "Mots de passe, hors ligne"),
        App("org.cryptomator.Cryptomator", "Cryptomator", "Chiffrer tes fichiers dans le cloud"),
        App("com.github.tchx84.Flatseal", "Flatseal", "Gérer les permissions des applis"),
        # Pare-feu : installés sans être activés, chacun le règle à sa manière
        App("snj:firewall", "Pare-feu KDE", "Pare-feu (ufw) dans Paramètres › Pare-feu, à activer et régler toi-même",
            deb="plasma-firewall"),
        App("snj:gufw", "Gufw", "Pare-feu en une fenêtre : un interrupteur et des règles simples", deb="gufw"),
        App("snj:opensnitch", "OpenSnitch", "Te demande quand une appli veut aller sur internet (type Little Snitch)",
            deb="opensnitch"),
    ]),
    ("VPN", [
        App("com.protonvpn.www", "Proton VPN", "Gratuit sans limite de données, suisse"),
        App("snj:mullvad", "Mullvad VPN", "Anonyme : ni email ni nom pour s'inscrire", deb="mullvad-vpn"),
        App("snj:nordvpn", "NordVPN", "Le plus connu, serveurs dans plein de pays", deb="nordvpn"),
        App("snj:windscribe", "Windscribe", "10 Go gratuits par mois", deb="windscribe"),
        App("com.surfshark.Surfshark", "Surfshark", "Un seul compte pour tous tes appareils"),
    ]),
    ("Outils et système", [
        App("org.localsend.localsend_app", "LocalSend", "Envoyer des fichiers vers ton tél (type AirDrop)"),
        App("com.anydesk.Anydesk", "AnyDesk", "Prendre la main à distance"),
        App("com.rustdesk.RustDesk", "RustDesk", "Bureau à distance, open source"),
        App("org.qbittorrent.qBittorrent", "qBittorrent", "Téléchargement torrent"),
        App("io.missioncenter.MissionCenter", "Mission Center", "Gestionnaire des tâches (type Windows)"),
        App("org.kde.filelight", "Filelight", "Voir ce qui prend de la place sur le disque"),
        App("com.github.qarmin.czkawka", "Czkawka", "Trouver les doublons et faire le ménage"),
        App("io.github.peazip.PeaZip", "PeaZip", "Zip, RAR, 7z…"),
        App("org.gnome.Boxes", "Boxes", "Machines virtuelles (tester un autre système)"),
        App("org.raspberrypi.rpi-imager", "Raspberry Pi Imager", "Préparer une carte SD"),
        App("it.mijorus.gearlever", "Gear Lever", "Installer les AppImage proprement"),
        App("io.github.flattool.Warehouse", "Warehouse", "Gérer les applis Flathub installées"),
        App("com.dropbox.Client", "Dropbox", "Tes fichiers dans le cloud"),
        App("com.nextcloud.desktopclient.nextcloud", "Nextcloud", "Synchroniser avec ton Nextcloud"),
        App("com.borgbase.Vorta", "Vorta", "Sauvegardes automatiques"),
    ]),
]

GAMES: list[Section] = [
    ("Lanceurs", [
        App("com.heroicgameslauncher.hgl", "Heroic", "Epic Games, GOG et Amazon Games"),
        App("net.lutris.Lutris", "Lutris", "Tous tes jeux et lanceurs au même endroit"),
        App("io.itch.itch", "itch.io", "Jeux indépendants"),
        App("org.vinegarhq.Sober", "Sober (Roblox)", "Jouer à Roblox sous Linux"),
    ]),
    ("Minecraft", [
        App("com.mojang.Minecraft", "Minecraft Java", "Le launcher officiel de Mojang (ton compte Microsoft)"),
        App("com.lunarclient.LunarClient", "Lunar Client", "Minecraft Java en PvP : FPS en plus, mods intégrés"),
        App("io.mrarm.mcpelauncher", "Minecraft Bedrock", "La version Bedrock (celle du Microsoft Store)"),
        App("org.prismlauncher.PrismLauncher", "Prism Launcher", "Plusieurs versions de Minecraft Java, mods compris"),
        App("com.modrinth.ModrinthApp", "Modrinth", "Mods et modpacks en un clic"),
        App("net.labymod.LabyMod", "LabyMod", "Minecraft Java avec plein d'options intégrées"),
        App("com.atlauncher.ATLauncher", "ATLauncher", "Modpacks tout prêts"),
    ]),
    ("Jeux gratuits", [
        App("net.supertuxkart.SuperTuxKart", "SuperTuxKart", "Course de karts, en ligne aussi"),
        App("org.luanti.luanti", "Luanti", "Jeu de blocs façon Minecraft"),
        App("com.github.Anuken.Mindustry", "Mindustry", "Tower defense et usines"),
        App("com.play0ad.zeroad", "0 A.D.", "Stratégie historique (type Age of Empires)"),
        App("net.openra.OpenRA", "OpenRA", "Command & Conquer et Red Alert"),
        App("org.xonotic.Xonotic", "Xonotic", "FPS d'arène nerveux"),
        App("net.veloren.airshipper", "Veloren", "RPG en ligne en voxels"),
        App("org.openttd.OpenTTD", "OpenTTD", "Construire un empire de transport"),
        App("io.openrct2.OpenRCT2", "OpenRCT2", "RollerCoaster Tycoon 2 (avec tes fichiers du jeu)"),
        App("com.github.k4zmu2a.spacecadetpinball", "Space Cadet Pinball", "Le flipper de Windows XP"),
        App("sh.ppy.osu", "osu!", "Jeu de rythme"),
    ]),
    ("Émulateurs", [
        App("org.libretro.RetroArch", "RetroArch", "Émulateurs rétro (NES, SNES, PS1…)"),
        App("net.pcsx2.PCSX2", "PCSX2", "PlayStation 2"),
        App("net.rpcs3.RPCS3", "RPCS3", "PlayStation 3"),
        App("org.ppsspp.PPSSPP", "PPSSPP", "PSP"),
        App("org.DolphinEmu.dolphin-emu", "Dolphin", "GameCube et Wii"),
        App("info.cemu.Cemu", "Cemu", "Wii U"),
        App("org.azahar_emu.Azahar", "Azahar", "Nintendo 3DS"),
        App("io.github.ryubing.Ryujinx", "Ryujinx", "Nintendo Switch"),
    ]),
    ("Cloud et streaming", [
        App("io.github.unknownskl.greenlight", "Greenlight", "Xbox Cloud Gaming et Xbox à distance"),
        App("com.parsecgaming.parsec", "Parsec", "Jouer à distance sur un autre PC"),
        App("com.moonlight_stream.Moonlight", "Moonlight", "Streamer les jeux de ton PC NVIDIA/Sunshine"),
    ]),
    ("Outils de jeu", [
        App("net.davidotek.pupgui2", "ProtonUp-Qt", "Versions de Proton (GE…) en un clic"),
        App("com.vysp3r.ProtonPlus", "ProtonPlus", "Gérer les versions de Proton et Wine"),
        App("com.usebottles.bottles", "Bottles", "Lancer des programmes Windows (.exe)"),
        App("com.github.Matoking.protontricks", "Protontricks", "Réglages avancés des jeux Proton"),
        App("com.dec05eba.gpu_screen_recorder", "GPU Screen Recorder",
            "Clips de jeu comme Medal : une touche garde les 30 dernières secondes"),
        App("io.github.benjamimgois.goverlay", "GOverlay", "Régler l'affichage FPS (MangoHud)"),
        App("com.github.mtkennerly.ludusavi", "Ludusavi", "Sauvegarder les parties de tous tes jeux"),
        App("com.steamgriddb.steam-rom-manager", "Steam ROM Manager", "Ajouter tes émulateurs dans Steam"),
    ]),
    # G Hub, Synapse, iCUE, SteelSeries GG… n'existent pas sur Linux : voici ce qui les remplace
    ("Périphériques (remplacent les hubs des marques)", [
        App("snj:piper", "Piper", "Comme G Hub : DPI, boutons et LED des souris Logitech G, SteelSeries, Roccat…",
            deb="piper"),
        App("snj:solaar", "Solaar", "Logitech sans fil (Lightspeed, Unifying, Bolt) : batterie et réglages",
            deb="solaar"),
        App("snj:razer", "Razer (OpenRazer)", "Comme Synapse : DPI, éclairage et batterie (appli Polychromatic)",
            deb="openrazer-daemon"),
        App("snj:corsair", "Corsair (ckb-next)", "Comme iCUE : éclairage, macros et DPI des claviers et souris",
            deb="ckb-next"),
        App("org.openrgb.OpenRGB", "OpenRGB", "Tout le RGB au même endroit : SteelSeries, Corsair, Razer, carte mère, RAM…",
            setup="openrgb"),
        App("snj:input-remapper", "Input Remapper",
            "Change les boutons de n'importe quelle souris, clavier ou manette (Attack Shark aussi)",
            deb="input-remapper"),
    ]),
]

# Toutes les applis connues, pour reprendre nos textes en français dans les résultats Flathub
KNOWN_APPS: dict[str, App] = {a.app_id: a for _, apps in APPS + GAMES for a in apps}

# Ce qui marche sous SNJ OS (vérifié fin 2026 ; l'anti-triche décide, pas SNJ OS).
GAME_GUIDE = [
    ("●", "#F2F2F2", "Marche ici",
     "CS2, Dota 2, Elden Ring, Cyberpunk 2077, Baldur's Gate 3, Minecraft… "
     "et la plupart des jeux Steam et Epic (Proton)."),
    ("◐", "#8A8A8A", "En bêta",
     "Fortnite, depuis le 2 décembre 2026, avec le launcher Epic (sans les tournois). "
     "Vérifie ton PC ci-dessous. Sinon : gratuit en cloud avec Greenlight."),
    ("☁", "#8A8A8A", "En cloud",
     "Apex Legends, Rainbow Six Siege, PUBG, Destiny 2 : bloqués sur Linux par leur anti-triche, "
     "mais jouables en streaming avec GeForce NOW (bouton ci-dessous)."),
    ("✕", RED, "Windows seulement",
     "Valorant, League of Legends : leur anti-triche (Vanguard) bloque Linux. Installe SNJ OS à côté "
     "de Windows : tu choisis au démarrage."),
]
EPIC_PKG = "epic-games-launcher"
EPIC_BIN = "/usr/bin/EpicGamesLauncher"
SECUREBOOT_VAR = Path("/sys/firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-e0f6dbf2d4b9")
PROTONDB_URL = "https://www.protondb.com"
ANTICHEAT_URL = "https://areweanticheatyet.com"

STYLE = f"""
QWidget {{ background: #000000; color: #F2F2F2; font-family: Inter; font-size: 10pt; }}
QLabel {{ background: transparent; }}
QWidget#sidebar {{ background: #080808; border-right: 1px solid #1A1A1A; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #2A2A2A; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {RED}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QLabel#brand {{ font-family: Doto; font-size: 26pt; font-weight: 900; background: transparent; }}
QLabel#brandDot {{ color: {RED}; font-size: 26pt; background: transparent; }}
QPushButton#nav {{ text-align: left; padding: 10px 16px; border: none; border-radius: 10px;
    color: #8F8F8F; background: transparent; font-size: 11pt; }}
QPushButton#nav:hover {{ color: #FFFFFF; background: #111111; }}
QPushButton#nav:checked {{ color: #FFFFFF; background: #171717; border-left: 3px solid {RED}; }}
QLabel#pageTitle {{ font-family: Doto; font-size: 24pt; font-weight: 800; }}
QLabel#subtitle {{ color: #8A8A8A; }}
QLabel#section {{ color: {RED}; font-weight: 700; font-size: 9pt; padding-top: 10px; }}
QFrame#card {{ background: #0D0D0D; border: 1px solid #1E1E1E; border-radius: 14px; }}
QFrame#card:hover {{ border-color: #3A3A3A; }}
QLabel#cardTitle {{ font-weight: 600; font-size: 11pt; background: transparent; }}
QLabel#cardDesc {{ color: #8A8A8A; background: transparent; }}
QLabel#badge {{ color: {RED}; background: transparent; font-weight: 600; }}
QLabel#tileIcon {{ font-size: 13pt; font-weight: 700; }}
QLabel#bigNumber {{ font-family: Doto; font-size: 40pt; font-weight: 900; background: transparent; }}
QPushButton#primary {{ background: {RED}; color: #FFFFFF; border: none; border-radius: 18px;
    padding: 9px 22px; font-weight: 600; }}
QPushButton#primary:hover {{ background: #E8333B; }}
QPushButton#primary:disabled {{ background: #3A1517; color: #8A8A8A; }}
QPushButton#secondary {{ background: transparent; color: #F2F2F2; border: 1px solid #3A3A3A;
    border-radius: 18px; padding: 9px 22px; }}
QPushButton#secondary:hover {{ border-color: #F2F2F2; }}
QPushButton#secondary:disabled {{ color: #555555; border-color: #222222; }}
QPushButton#mode {{ background: transparent; color: #F2F2F2; border: 1px solid #3A3A3A;
    border-radius: 18px; padding: 9px 18px; }}
QPushButton#mode:hover {{ border-color: #F2F2F2; }}
QPushButton#mode:checked {{ background: {RED}; border-color: {RED}; color: #FFFFFF; }}
QPushButton#mode:disabled {{ color: #555555; border-color: #222222; }}
QPushButton#link {{ background: transparent; border: none; color: #8A8A8A; text-decoration: underline; }}
QCheckBox {{ background: transparent; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border-radius: 9px; border: 1px solid #555555; background: #000000; }}
QCheckBox::indicator:checked {{ background: {RED}; border-color: {RED}; }}
QCheckBox::indicator:disabled {{ border-color: #2A2A2A; background: #1A1A1A; }}
QProgressBar {{ background: #141414; border: none; border-radius: 3px; max-height: 6px; }}
QProgressBar::chunk {{ background: {RED}; border-radius: 3px; }}
QPlainTextEdit {{ background: #050505; color: #BDBDBD; border: 1px solid #1A1A1A; border-radius: 10px;
    font-family: 'JetBrains Mono'; font-size: 9pt; }}
QScrollArea {{ border: none; }}
QLineEdit#search {{ background: #0D0D0D; border: 1px solid #2A2A2A; border-radius: 18px;
    padding: 9px 16px; font-size: 11pt; color: #F2F2F2; selection-background-color: {RED}; }}
QLineEdit#search:focus {{ border-color: {RED}; }}
"""


# --------------------------------------------------------------------------- état du système

def run_quiet(cmd: list[str]) -> str:
    """Lance une commande de lecture seule ; renvoie sa sortie, ou "" si elle est absente/échoue."""
    if not shutil.which(cmd[0]):
        return ""
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def installed_flatpaks() -> set[str]:
    return set(run_quiet(["flatpak", "list", "--app", "--columns=application"]).split())


def cyber_tools() -> list[str]:
    try:
        with open(TOOLS_LIST, encoding="utf-8") as f:
            lines = [ln.strip() for ln in f]
    except OSError:
        return []
    return [ln for ln in lines if ln and not ln.startswith("#")]


def installed_debs(pkgs: list[str]) -> set[str]:
    if not pkgs:  # sans argument, dpkg-query listerait tout le système
        return set()
    out =run_quiet(["dpkg-query", "-W", "-f=${Package} ${db:Status-Abbrev}\n", *pkgs])
    return {parts[0] for parts in (ln.split() for ln in out.splitlines()) if len(parts) > 1 and parts[1] == "ii"}


DISCORD_SETTINGS = Path.home() / ".var/app/com.discordapp.Discord/config/discord/settings.json"


def fix_discord() -> None:
    """Empêche Discord d'ouvrir le navigateur pour une « mise à jour » au lieu de se lancer.

    La version Flathub a souvent un peu de retard sur le site : sans SKIP_HOST_UPDATE,
    Discord renvoie vers la page de téléchargement au lieu de démarrer.
    """
    if "com.discordapp.Discord" not in installed_flatpaks():
        return
    try:
        settings = json.loads(DISCORD_SETTINGS.read_text(encoding="utf-8"))
        if not isinstance(settings, dict):
            settings = {}
    except (OSError, ValueError):
        settings = {}
    if settings.get("SKIP_HOST_UPDATE") is True:
        return
    settings["SKIP_HOST_UPDATE"] = True
    try:
        DISCORD_SETTINGS.parent.mkdir(parents=True, exist_ok=True)
        DISCORD_SETTINGS.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    except OSError:
        pass  # dossier personnel en lecture seule : Discord demandera la mise à jour, rien de grave


def gpus() -> list[str]:
    out = run_quiet(["lspci"])
    return [ln.split(": ", 1)[-1] for ln in out.splitlines() if "VGA" in ln or "3D controller" in ln]


def read_text(path: str | Path) -> str:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def secure_boot_on() -> bool:
    try:
        data = SECUREBOOT_VAR.read_bytes()  # 4 octets d'attributs, puis la valeur
    except OSError:
        return False
    return len(data) >= 5 and data[4] == 1


def iommu_on() -> bool:
    try:
        return any(Path("/sys/class/iommu").iterdir())
    except OSError:
        return False


def fortnite_checks() -> list[tuple[str, bool, str]]:
    """Ce qu'Easy Anti-Cheat Linux v2 demande : (point, ok, comment le régler)."""
    lockdown = read_text("/sys/kernel/security/lockdown")
    return [
        ("Secure Boot activé", secure_boot_on(),
         "À activer dans le BIOS/UEFI du PC (onglet Boot ou Security)."),
        ("Puce TPM 2.0", read_text("/sys/class/tpm/tpm0/tpm_version_major") == "2",
         "À activer dans le BIOS : fTPM (AMD) ou PTT (Intel)."),
        ("IOMMU actif", iommu_on(),
         "À activer dans le BIOS : VT-d (Intel) ou IOMMU / AMD-Vi (AMD)."),
        ("Noyau verrouillé", "[integrity]" in lockdown or "[confidentiality]" in lockdown,
         "Se fait tout seul dès que Secure Boot est actif."),
        ("Sécurité BPF", "bpf" in read_text("/sys/kernel/security/lsm").split(","),
         "Fourni par SNJ OS : redémarre l'ordinateur."),
        ("kexec désactivé", read_text("/proc/sys/kernel/kexec_load_disabled") == "1",
         "Fourni par SNJ OS : redémarre l'ordinateur."),
        ("Launcher Epic installé", bool(installed_debs([EPIC_PKG])),
         "Clique sur « Installer le launcher Epic »."),
    ]


# --------------------------------------------------------------------------- photo de profil
# ~/.face.icon : lu par le menu KDE. AccountsService : lu par l'écran de connexion (SDDM),
# qui ne peut pas lire le dossier personnel. On écrit les deux, comme les Paramètres KDE.

FACE = Path.home() / ".face.icon"
ACCOUNTS_ICONS = Path("/var/lib/AccountsService/icons")
AVATAR_SIZE = 256


def user_names() -> tuple[str, str]:
    """(nom affiché, identifiant) de l'utilisateur courant."""
    entry = pwd.getpwuid(os.getuid())
    full = entry.pw_gecos.split(",")[0].strip()
    return (full or entry.pw_name, entry.pw_name)


def current_avatar() -> Path | None:
    for path in (FACE, ACCOUNTS_ICONS / user_names()[1]):
        if path.is_file():
            return path
    return None


def square_image(src: str, size: int = AVATAR_SIZE) -> QImage | None:
    """Recadre l'image au centre en carré, puis la réduit à size x size."""
    img = QImage(src)
    if img.isNull():
        return None
    side = min(img.width(), img.height())
    img = img.copy((img.width() - side) // 2, (img.height() - side) // 2, side, side)
    return img.scaled(size, size, Qt.AspectRatioMode.IgnoreAspectRatio,
                      Qt.TransformationMode.SmoothTransformation)


def accounts_set_icon(path: str) -> bool:
    """Donne la photo à AccountsService (il la copie lui-même) ; "" la retire. Sans mot de passe."""
    if not shutil.which("busctl"):
        return False
    base = ["busctl", "call", "org.freedesktop.Accounts"]
    try:
        found = subprocess.run(base + ["/org/freedesktop/Accounts", "org.freedesktop.Accounts",
                                       "FindUserById", "x", str(os.getuid())],
                               capture_output=True, text=True, timeout=10)
        if found.returncode != 0 or '"' not in found.stdout:
            return False
        user_path = found.stdout.split('"')[1]  # réponse : o "/org/freedesktop/Accounts/User1000"
        done = subprocess.run(base + [user_path, "org.freedesktop.Accounts.User", "SetIconFile", "s", path],
                              capture_output=True, text=True, timeout=10)
        return done.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def set_avatar(src: str) -> str:
    """Installe src comme photo de profil ; renvoie le message à afficher."""
    img = square_image(src)
    if img is None:
        return "Cette image n'a pas pu être ouverte."
    if not img.save(str(FACE), "PNG"):
        return "Impossible d'enregistrer la photo dans ton dossier personnel."
    if accounts_set_icon(str(FACE)):
        return "Photo mise à jour ✓"
    return "Photo mise à jour dans le menu. L'écran de connexion n'a pas pu être mis à jour."


def remove_avatar() -> str:
    try:
        FACE.unlink(missing_ok=True)
    except OSError:
        return "Impossible de retirer la photo."
    accounts_set_icon("")
    return "Photo retirée."


def round_avatar(size: int) -> QPixmap:
    """La photo actuelle en rond, ou un rond avec l'initiale."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    clip = QPainterPath()
    clip.addEllipse(QRectF(0, 0, size, size))
    p.setClipPath(clip)
    src = current_avatar()
    img = square_image(str(src), size) if src else None
    if img is not None:
        p.drawImage(QRectF(0, 0, size, size), img)
    else:
        p.fillRect(0, 0, size, size, QColor("#171717"))
        p.setPen(QColor(RED))
        p.setFont(QFont("Doto", size // 3, QFont.Weight.Black))
        p.drawText(QRectF(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, user_names()[0][:1].upper())
    p.end()
    return pm


# --------------------------------------------------------------------------- exécution des actions

class Runner(QObject):
    """Exécute une suite de commandes, l'une après l'autre ; s'arrête à la première erreur."""

    output = pyqtSignal(str)
    finished = pyqtSignal(bool)

    def __init__(self) -> None:
        super().__init__()
        self.queue: list[list[str]] = []
        self.proc: QProcess | None = None
        self.ok = True

    def busy(self) -> bool:
        return self.proc is not None

    def run(self, steps: list[list[str]]) -> None:
        self.queue = [list(s) for s in steps]
        self.ok = True
        self._next()

    def _next(self) -> None:
        if not self.queue or not self.ok:
            self.proc = None
            self.finished.emit(self.ok)
            return
        cmd = self.queue.pop(0)
        self.output.emit("$ " + " ".join(cmd))
        proc = QProcess(self)
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        proc.readyReadStandardOutput.connect(lambda: self._read(proc))
        proc.finished.connect(self._done)
        proc.errorOccurred.connect(self._error)
        self.proc = proc
        proc.start(cmd[0], cmd[1:])

    def _read(self, proc: QProcess) -> None:
        text = bytes(proc.readAllStandardOutput()).decode(errors="replace").replace("\r", "\n")
        lines = [ln for ln in text.splitlines() if ln.strip()]
        if lines:
            self.output.emit("\n".join(lines))

    def _done(self, code: int, status: QProcess.ExitStatus) -> None:
        if code != 0 or status != QProcess.ExitStatus.NormalExit:
            self.ok = False
            self.output.emit(f"Échec (code {code}).")
        self._next()

    def _error(self, err: QProcess.ProcessError) -> None:
        if err == QProcess.ProcessError.FailedToStart:
            self.ok = False
            self.output.emit("Impossible de lancer la commande.")
            self._next()


# --------------------------------------------------------------------------- widgets

def ask(parent: QWidget, title: str, text: str, *choices: str) -> int:
    """Petite fenêtre de question en français ; renvoie l'indice du bouton choisi (-1 : fermée)."""
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(text)
    box.setTextFormat(Qt.TextFormat.RichText)
    buttons = [box.addButton(c, QMessageBox.ButtonRole.AcceptRole if i == 0 else QMessageBox.ButtonRole.RejectRole)
               for i, c in enumerate(choices)]
    box.exec()
    return buttons.index(box.clickedButton()) if box.clickedButton() in buttons else -1


def placeholder_icon(name: str) -> QPixmap:
    """En attendant l'icône (ou sans internet) : l'initiale dans un carré arrondi."""
    pm = QPixmap(ICON_SIZE, ICON_SIZE)
    pm.fill(QColor(0, 0, 0, 0))
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("#1A1A1A"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(QRectF(0, 0, ICON_SIZE, ICON_SIZE), 10, 10)
    p.setPen(QColor("#8A8A8A"))
    font = QFont("Inter", 14)
    font.setBold(True)
    p.setFont(font)
    p.drawText(QRectF(0, 0, ICON_SIZE, ICON_SIZE), Qt.AlignmentFlag.AlignCenter, (name[:1] or "?").upper())
    p.end()
    return pm


class Icons(QObject):
    """Icônes des applis, téléchargées chez Flathub et gardées en cache sur le disque."""

    def __init__(self) -> None:
        super().__init__()
        self.net = QNetworkAccessManager(self)
        cache = QNetworkDiskCache(self)
        cache.setCacheDirectory(str(ICON_CACHE))
        cache.setMaximumCacheSize(60 * 1024 * 1024)
        self.net.setCache(cache)
        self.memory: dict[str, QPixmap] = {}

    def load(self, url: str, target: QLabel) -> None:
        if url in self.memory:
            target.setPixmap(self.memory[url])
            return
        req = QNetworkRequest(QUrl(url))
        req.setAttribute(QNetworkRequest.Attribute.CacheLoadControlAttribute,
                         QNetworkRequest.CacheLoadControl.PreferCache)
        req.setTransferTimeout(15000)
        reply = self.net.get(req)
        reply.finished.connect(lambda: self._loaded(reply, url, target))

    def _loaded(self, reply: QNetworkReply, url: str, target: QLabel) -> None:
        reply.deleteLater()
        if reply.error() != QNetworkReply.NetworkError.NoError:
            return
        img = QImage()
        if not img.loadFromData(bytes(reply.readAll())):
            return
        pm = QPixmap.fromImage(img.scaled(ICON_SIZE * 2, ICON_SIZE * 2, Qt.AspectRatioMode.KeepAspectRatio,
                                          Qt.TransformationMode.SmoothTransformation))
        pm.setDevicePixelRatio(2)
        self.memory[url] = pm
        try:
            target.setPixmap(pm)
        except RuntimeError:  # la carte a disparu entre-temps
            pass


_ICONS: list[Icons] = []


def icons() -> Icons:
    if not _ICONS:
        _ICONS.append(Icons())
    return _ICONS[0]


def label(text: str, name: str = "", wrap: bool = False) -> QLabel:
    lbl = QLabel(text)
    if name:
        lbl.setObjectName(name)
    lbl.setWordWrap(wrap)
    return lbl


def button(text: str, name: str = "primary") -> QPushButton:
    btn = QPushButton(text)
    btn.setObjectName(name)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    return btn


class AppCard(QFrame):
    """Carte d'une appli : icône, nom, description, case à cocher, ou « Installé » et Désinstaller."""

    uninstall = pyqtSignal(object)

    def __init__(self, app: App, icon_url: str = "") -> None:
        super().__init__()
        self.app = app
        self.setObjectName("card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(84)
        self.installed = False
        self.icon = QLabel()
        self.icon.setFixedSize(ICON_SIZE, ICON_SIZE)
        self.icon.setPixmap(placeholder_icon(app.name))
        if icon_url or not app.deb:  # hors Flathub : pas d'icône là-bas, on garde l'initiale
            icons().load(icon_url or ICON_URL.format(app.app_id), self.icon)
        self.check = QCheckBox()
        self.badge = label("● Installé", "badge")
        self.remove_btn = button("Désinstaller", "link")
        self.remove_btn.clicked.connect(lambda: self.uninstall.emit(self.app))
        top = QHBoxLayout()
        top.addWidget(label(app.name, "cardTitle"))
        top.addStretch()
        top.addWidget(self.badge)
        top.addWidget(self.remove_btn)
        top.addWidget(self.check)
        text = QVBoxLayout()
        text.addLayout(top)
        text.addWidget(label(app.desc, "cardDesc", wrap=True))
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 12, 16, 12)
        lay.setSpacing(12)
        lay.addWidget(self.icon, 0, Qt.AlignmentFlag.AlignTop)
        lay.addLayout(text, 1)

    def set_installed(self, installed: bool) -> None:
        self.installed = installed
        self.remove_btn.setVisible(installed)
        self.badge.setVisible(installed)
        self.check.setVisible(not installed)
        if installed:
            self.check.setChecked(False)

    def mousePressEvent(self, event) -> None:  # noqa: N802 (API Qt)
        if not self.installed:
            self.check.toggle()
        super().mousePressEvent(event)


class Page(QWidget):
    """Page avec titre, sous-titre et contenu."""

    def __init__(self, title: str, subtitle: str) -> None:
        super().__init__()
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(36, 28, 36, 20)
        self.body.setSpacing(6)
        self.body.addWidget(label(title, "pageTitle"))
        self.body.addWidget(label(subtitle, "subtitle", wrap=True))
        self.body.addSpacing(14)

    def refresh(self) -> None:
        """Relit l'état du système (à surcharger)."""

    def set_busy(self, busy: bool) -> None:
        """Désactive les boutons d'action pendant une installation (à surcharger)."""


def open_url(url: str) -> None:
    QDesktopServices.openUrl(QUrl(url))


class GamesIntro(QWidget):
    """En tête de la page Jeux : ce qui marche, puis le launcher Epic et la vérification Fortnite."""

    def __init__(self, window: "MainWindow") -> None:
        super().__init__()
        self.window = window
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(games_guide())
        lay.addWidget(label("EPIC GAMES ET FORTNITE", "section"))
        box = QFrame()
        box.setObjectName("card")
        b = QVBoxLayout(box)
        b.setContentsMargins(16, 12, 16, 14)
        self.epic_state = label("", "cardTitle")
        b.addWidget(self.epic_state)
        b.addWidget(label("Le launcher officiel d'Epic pour Linux (version Preview) : Fortnite en bêta "
                          "et les jeux Epic, via Proton.", "cardDesc", wrap=True))
        row = QHBoxLayout()
        self.epic_btn = button("Installer le launcher Epic")
        self.epic_btn.clicked.connect(self._epic)
        check_btn = button("Vérifier mon PC pour Fortnite", "secondary")
        check_btn.clicked.connect(self._check)
        row.addWidget(self.epic_btn)
        row.addWidget(check_btn)
        row.addStretch()
        b.addSpacing(6)
        b.addLayout(row)
        self.report = label("", "cardDesc", wrap=True)
        self.report.setTextFormat(Qt.TextFormat.RichText)
        self.report.hide()
        b.addWidget(self.report)
        lay.addWidget(box)

    def _installed(self) -> bool:
        return bool(installed_debs([EPIC_PKG]))

    def _epic(self) -> None:
        if self._installed():
            QProcess.startDetached(EPIC_BIN, [])
        else:
            self.window.start("Launcher Epic Games", [["pkexec", ROOT_HELPER, "epic"]])

    def _check(self) -> None:
        results = fortnite_checks()
        lines = []
        for name, ok, hint in results:
            if ok:
                lines.append(f"<span style='color:#F2F2F2'>✓ {name}</span>")
            else:
                lines.append(f"<span style='color:{RED}'>✕ {name}</span> — {hint}")
        todo = sum(1 for _, ok, _ in results if not ok)
        verdict = ("<b style='color:#F2F2F2'>Ton PC est prêt pour Fortnite.</b>" if not todo
                   else f"<b style='color:#F2F2F2'>{todo} point(s) à régler avant de jouer à Fortnite :</b>")
        self.report.setText(verdict + "<br>" + "<br>".join(lines))
        self.report.show()

    def refresh(self) -> None:
        installed = self._installed()
        self.epic_state.setText("Launcher Epic Games  ● Installé" if installed else "Launcher Epic Games")
        self.epic_btn.setText("Ouvrir le launcher Epic" if installed else "Installer le launcher Epic")
        if self.report.isVisible():
            self._check()

    def set_busy(self, busy: bool) -> None:
        self.epic_btn.setEnabled(not busy or self._installed())


LAGON_PKG = "lagon"
LAGON_BIN = "/usr/bin/Lagon"
LAGON_URL = "https://github.com/linor240/lagon"


def deb_version(pkg: str) -> str:
    out = run_quiet(["dpkg-query", "-W", "-f=${Status}|${Version}", pkg])
    status, _, version = out.partition("|")
    return version.strip() if "ok installed" in status else ""


class LagonIntro(QWidget):
    """En tête de la page Applis : Lagon, la barre en haut de l'écran (installée d'office)."""

    def __init__(self, window: "MainWindow") -> None:
        super().__init__()
        self.window = window
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(label("LA BARRE EN HAUT DE L'ÉCRAN", "section"))
        box = QFrame()
        box.setObjectName("card")
        b = QVBoxLayout(box)
        b.setContentsMargins(16, 12, 16, 14)
        self.state = label("", "cardTitle")
        b.addWidget(self.state)
        b.addWidget(label("Lagon : la musique en cours (avec les paroles), le son de chaque appli, les stats "
                          "du PC, le temps d'écran et une petite tête quand rien ne joue. S'ouvre tout seul "
                          "et se met à jour tout seul ; ses réglages sont dans la barre (roue dentée).",
                          "cardDesc", wrap=True))
        row = QHBoxLayout()
        self.install_btn = button("Installer Lagon")
        self.install_btn.clicked.connect(self._install)
        self.open_btn = button("Ouvrir Lagon", "secondary")
        self.open_btn.clicked.connect(lambda: QProcess.startDetached(LAGON_BIN, []))
        site = button("Site de Lagon", "link")
        site.clicked.connect(lambda: open_url(LAGON_URL))
        row.addWidget(self.install_btn)
        row.addWidget(self.open_btn)
        row.addWidget(site)
        row.addStretch()
        b.addSpacing(6)
        b.addLayout(row)
        lay.addWidget(box)

    def _install(self) -> None:
        self.window.start("Lagon", [["pkexec", ROOT_HELPER, "lagon"]])

    def refresh(self) -> None:
        version = deb_version(LAGON_PKG)
        self.state.setText(f"Lagon {version}  ● Installé" if version else "Lagon")
        self.install_btn.setText("Chercher une mise à jour" if version else "Installer Lagon")
        self.open_btn.setVisible(bool(version))

    def set_busy(self, busy: bool) -> None:
        self.install_btn.setEnabled(not busy)


def games_guide() -> QWidget:
    """Encadré « ce qui marche » en tête de la page Jeux."""
    host = QWidget()
    lay = QVBoxLayout(host)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.addWidget(label("COMPATIBILITÉ", "section"))
    tiles = QHBoxLayout()
    tiles.setSpacing(12)
    for icon, color, title, text in GAME_GUIDE:
        tile = QFrame()
        tile.setObjectName("card")
        t = QVBoxLayout(tile)
        t.setContentsMargins(16, 12, 16, 12)
        head = QHBoxLayout()
        sym = label(icon, "tileIcon")
        sym.setStyleSheet(f"color: {color};")
        head.addWidget(sym)
        head.addWidget(label(title, "cardTitle"))
        head.addStretch()
        t.addLayout(head)
        t.addWidget(label(text, "cardDesc", wrap=True))
        t.addStretch()
        tiles.addWidget(tile, 1)
    lay.addLayout(tiles)
    links = QHBoxLayout()
    for text, url in (("Vérifier un jeu Steam (ProtonDB)", PROTONDB_URL),
                      ("Liste des jeux avec anti-triche", ANTICHEAT_URL),
                      ("Jouer en cloud (GeForce NOW)", GFN_URL)):
        b = button(text, "link")
        b.clicked.connect(lambda _=False, u=url: open_url(u))
        links.addWidget(b)
    links.addStretch()
    lay.addLayout(links)
    return host


def fold(text: str) -> str:
    """Minuscules sans accents, pour chercher « telechargement » comme « Téléchargement »."""
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


class AppsPage(Page):
    """Catalogue d'applis Flathub avec recherche : la liste filtrée à chaque lettre, puis, à partir de
    2 lettres, les autres résultats de tout Flathub (API de recherche de flathub.org)."""

    def __init__(self, title: str, subtitle: str, sections: list[Section], window: "MainWindow",
                 note: str = "", intro: QWidget | None = None, placeholder: str = "Rechercher une appli") -> None:
        super().__init__(title, subtitle)
        self.window = window
        self.intro = intro
        self.cards: list[AppCard] = []
        self.sections: list[tuple[QLabel, list[AppCard]]] = []
        self.installed: set[str] = set()
        self.flathub_cards: dict[str, AppCard] = {}  # résultats Flathub déjà vus (gardent leur coche)
        self.flathub_ids: list[str] = []             # résultats de la recherche en cours
        self.flathub_state = ""                      # "", "loading", "done", "error"
        self.query = ""
        self.request_no = 0

        self.search = QLineEdit()
        self.search.setObjectName("search")
        self.search.setPlaceholderText(placeholder)
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._typed)
        self.body.addWidget(self.search)
        self.body.addSpacing(8)
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self.search.setFocus)
        QShortcut(QKeySequence("Escape"), self.search, activated=self.search.clear)

        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setContentsMargins(0, 0, 10, 0)
        self.grid.setSpacing(12)
        for name, apps in sections:
            header = label(name.upper(), "section")
            cards = [self._card(app) for app in apps]
            self.sections.append((header, cards))
        self.catalog_ids = {c.app.app_id for c in self.cards}
        self.flathub_header = label("AUTRES RÉSULTATS SUR FLATHUB", "section")
        self.flathub_note = label("", "cardDesc", wrap=True)
        self.empty = label("", "subtitle", wrap=True)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.grid_host)
        self.body.addWidget(self.scroll, 1)

        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(450)
        self.timer.timeout.connect(self._search_flathub)
        self.net = QNetworkAccessManager(self)

        footer = QHBoxLayout()
        if note:
            footer.addWidget(label(note, "subtitle", wrap=True), 1)
        else:
            footer.addStretch()
        self.install_btn = button("Installer")
        self.install_btn.clicked.connect(self._install)
        footer.addWidget(self.install_btn)
        self.body.addSpacing(10)
        self.body.addLayout(footer)
        self._relayout()

    def _card(self, app: App, icon_url: str = "") -> AppCard:
        card = AppCard(app, icon_url)
        card.check.toggled.connect(self._update_button)
        card.uninstall.connect(self._uninstall)
        card.set_installed(app.app_id in self.installed)
        self.cards.append(card)
        return card

    # ------------------------------------------------------------------ affichage

    def _matches(self, app: App, section: str) -> bool:
        hay = fold(f"{app.name} {app.desc} {app.app_id} {section}")
        return all(word in hay for word in fold(self.query).split())

    def _relayout(self) -> None:
        """Replace dans la grille ce qui correspond à la recherche, cache le reste."""
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget() is not None:
                item.widget().hide()
        row = 0

        def put(widget: QWidget, col: int = 0, span: int = 2) -> None:
            self.grid.addWidget(widget, row, col, 1, span)
            widget.show()

        searching = bool(self.query.strip())
        if self.intro is not None and not searching:
            put(self.intro)
            row += 1
        shown = 0
        for header, cards in self.sections:
            visible = [c for c in cards if not searching or self._matches(c.app, header.text())]
            if not visible:
                continue
            put(header)
            row += 1
            for i, card in enumerate(visible):
                self.grid.addWidget(card, row + i // 2, i % 2)
                card.show()
            row += (len(visible) + 1) // 2
            shown += len(visible)

        if searching:
            extra = [self.flathub_cards[i] for i in self.flathub_ids if i in self.flathub_cards]
            # une appli Flathub cochée reste visible même si la recherche a changé
            extra += [c for i, c in self.flathub_cards.items() if c.check.isChecked() and c not in extra]
            nothing = not shown and not extra and self.flathub_state == "done"
            if extra or self.flathub_state in ("loading", "error"):
                put(self.flathub_header)
                row += 1
            for i, card in enumerate(extra):
                self.grid.addWidget(card, row + i // 2, i % 2)
                card.show()
            row += (len(extra) + 1) // 2
            note = {"loading": "Recherche sur Flathub…",
                    "error": "Flathub ne répond pas (connexion internet ?).",
                    "done": "" if extra else "Rien d'autre sur Flathub."}.get(self.flathub_state, "")
            if note and self.flathub_state != "done":
                self.flathub_note.setText(note)
                put(self.flathub_note)
                row += 1
            if nothing:
                self.empty.setText(f"Aucune appli ne correspond à « {self.query.strip()} ».")
                put(self.empty)
                row += 1
        self.grid.setRowStretch(row, 1)

    # ------------------------------------------------------------------ recherche

    def _typed(self, text: str) -> None:
        self.query = text
        self.timer.stop()
        self.request_no += 1  # une réponse d'une ancienne recherche sera ignorée
        if len(text.strip()) >= 2:
            self.flathub_state = "loading"
            self.flathub_ids = []
            self.timer.start()
        else:
            self.flathub_state = ""
            self.flathub_ids = []
        self._relayout()
        self.scroll.verticalScrollBar().setValue(0)

    def _search_flathub(self) -> None:
        no = self.request_no
        req = QNetworkRequest(QUrl(FLATHUB_SEARCH))
        req.setHeader(QNetworkRequest.KnownHeaders.ContentTypeHeader, "application/json")
        req.setTransferTimeout(10000)
        body = QByteArray(json.dumps({"query": self.query.strip()}).encode())
        reply = self.net.post(req, body)
        reply.finished.connect(lambda: self._flathub_reply(reply, no))

    def _flathub_reply(self, reply: QNetworkReply, no: int) -> None:
        reply.deleteLater()
        if no != self.request_no:
            return
        if reply.error() != QNetworkReply.NetworkError.NoError:
            self.flathub_state = "error"
            self._relayout()
            return
        try:
            hits = json.loads(bytes(reply.readAll()).decode()).get("hits", [])
        except (ValueError, AttributeError):
            hits = []
        ids = []
        for hit in hits:
            app_id = hit.get("app_id") or ""
            if hit.get("type") not in (None, "desktop-application") or not app_id or app_id in self.catalog_ids:
                continue
            if app_id not in self.flathub_cards:
                app = KNOWN_APPS.get(app_id) or App(app_id, hit.get("name") or app_id, hit.get("summary") or "")
                self.flathub_cards[app_id] = self._card(app, hit.get("icon") or "")
            ids.append(app_id)
            if len(ids) >= FLATHUB_MAX:
                break
        self.flathub_ids = ids
        self.flathub_state = "done"
        self._relayout()

    # ------------------------------------------------------------------ installation

    def _selected(self) -> list[App]:
        return [c.app for c in self.cards if not c.installed and c.check.isChecked()]

    def _update_button(self) -> None:
        n = len(self._selected())
        self.install_btn.setText(f"Installer ({n})" if n else "Installer")
        self.install_btn.setEnabled(n > 0 and not self.window.runner.busy())

    def _install(self) -> None:
        apps = self._selected()
        ids = [a.app_id for a in apps if not a.deb]
        names = ", ".join(a.name for a in apps)
        steps: list[list[str]] = []
        if ids:
            steps += [
                ["flatpak", "remote-add", "--system", "--if-not-exists", "flathub", FLATHUB_URL],
                ["flatpak", "install", "--system", "-y", "--noninteractive", "flathub", *ids],
            ]
        # hors Flathub (ou réglage système en plus) : en arrière-plan aussi, depuis la source officielle
        steps += [["pkexec", ROOT_HELPER, "app", a.root_name] for a in apps if a.deb or a.setup]
        self.window.start(f"Installation : {names}", steps)

    def _uninstall(self, app: App) -> None:
        if self.window.runner.busy():
            return
        if ask(self, "Désinstaller", f"Désinstaller <b>{app.name}</b> ?<br>Tes fichiers et réglages sont gardés "
               "si tu la réinstalles plus tard.", "Désinstaller", "Annuler") != 0:
            return
        steps: list[list[str]] = []
        if not app.deb:
            steps.append(["flatpak", "uninstall", "--system", "-y", "--noninteractive", app.app_id])
        if app.deb or app.setup:
            steps.append(["pkexec", ROOT_HELPER, "app-remove", app.root_name])
        self.window.start(f"Désinstallation : {app.name}", steps)

    def refresh(self) -> None:
        debs = {c.app.deb: c.app.app_id for c in self.cards if c.app.deb}
        self.installed = installed_flatpaks() | {debs[p] for p in installed_debs(list(debs))}
        for card in self.cards:
            card.set_installed(card.app.app_id in self.installed)
        self._update_button()
        if isinstance(self.intro, (GamesIntro, LagonIntro)):
            self.intro.refresh()

    def set_busy(self, busy: bool) -> None:
        self._update_button()
        for card in self.cards:
            card.remove_btn.setEnabled(not busy)
        if isinstance(self.intro, (GamesIntro, LagonIntro)):
            self.intro.set_busy(busy)


class CyberPage(Page):
    def __init__(self, window: "MainWindow") -> None:
        super().__init__("Cyber", "Les outils de sécurité de SNJ OS. Ils sont aussi rangés dans le menu, dossier Tools.")
        self.window = window
        row = QHBoxLayout()
        self.count = label("–", "bigNumber")
        row.addWidget(self.count)
        row.addSpacing(16)
        self.count_text = label("", "subtitle", wrap=True)
        row.addWidget(self.count_text, 1)
        self.body.addLayout(row)
        self.missing = label("", "cardDesc", wrap=True)
        self.body.addWidget(self.missing)
        self.body.addSpacing(18)
        self.install_btn = button("Installer les outils manquants et tout mettre à jour")
        self.install_btn.clicked.connect(lambda: window.start("Outils cyber", [["pkexec", ROOT_HELPER, "cyber"]]))
        kali_btn = button("Ouvrir la boîte Kali complète", "secondary")
        kali_btn.clicked.connect(lambda: QProcess.startDetached("konsole", ["-e", "/usr/local/bin/snj-kali"]))
        for b in (self.install_btn, kali_btn):
            line = QHBoxLayout()
            line.addWidget(b)
            line.addStretch()
            self.body.addLayout(line)
        self.body.addWidget(label(
            "La boîte Kali est un vrai Kali isolé du système : Metasploit, NetExec, BloodHound… "
            "Le premier lancement prend 10 à 30 minutes.", "subtitle", wrap=True))
        self.body.addStretch()

    def refresh(self) -> None:
        tools = cyber_tools()
        ok = installed_debs(tools)
        missing = [t for t in tools if t not in ok]
        self.count.setText(f"{len(ok)}/{len(tools)}")
        self.count_text.setText("outils installés")
        self.missing.setText("Manquants : " + ", ".join(missing) if missing else "Tout est installé.")

    def set_busy(self, busy: bool) -> None:
        self.install_btn.setEnabled(not busy)


# Modes d'énergie (power-profiles-daemon), avec les noms de Windows 11
POWER_MODES = [
    ("power-saver", "Économie d'énergie", "Plus d'autonomie et moins de chauffe ; le PC est un peu moins rapide."),
    ("balanced", "Équilibré", "Le bon compromis : rapide quand il faut, économe le reste du temps."),
    ("performance", "Performances optimales", "Le processeur à fond en permanence : le mieux pour jouer, "
                                              "le ventilateur tourne plus."),
]


def power_profiles() -> tuple[str, list[str]]:
    """(mode actuel, modes possibles sur ce PC)"""
    current = run_quiet(["powerprofilesctl", "get"]).strip()
    listed = run_quiet(["powerprofilesctl", "list"])
    return current, [key for key, _, _ in POWER_MODES if f"{key}:" in listed]


def mok_state() -> str:
    """Secure Boot et pilotes ajoutés : "off", "none" (pas de pilote à signer), "enrolled", "pending", "todo"."""
    if not secure_boot_on():
        return "off"
    has_modules = any(Path("/var/lib/dkms").glob("*/*/*/*/module")) or bool(installed_debs(["nvidia-driver"]))
    if not has_modules:
        return "none"
    if MOK_PUB.exists():
        if "already enrolled" in run_quiet(["mokutil", "--test-key", str(MOK_PUB)]):
            return "enrolled"
        if run_quiet(["mokutil", "--list-new"]).strip():
            return "pending"
    return "todo"


def recent_kernel_state() -> str:
    """Noyau de trixie-backports : "no" (noyau Debian 13), "reboot" (installé, pas encore utilisé), "on"."""
    if "bpo" not in run_quiet(["dpkg-query", "-W", "-f=${Version}", "linux-image-amd64"]):
        return "no"
    return "on" if "bpo" in os.uname().release else "reboot"


# Réduction du bruit du micro : module « echo-cancel » de PipeWire (WebRTC), qui crée un micro
# « Micro sans bruit (SNJ) » nettoyé (bruit de fond, écho des haut-parleurs). Réglage de l'utilisateur.
NOISE_CONF = Path.home() / ".config/pipewire/pipewire.conf.d/snj-micro-sans-bruit.conf"
NOISE_SOURCE = "snj_micro_sans_bruit"
NOISE_TEXT = f"""# SNJ OS : micro sans bruit (SNJ Setup › Pilotes › Micro). Supprimer ce fichier pour l'enlever.
context.modules = [
  {{ name = libpipewire-module-echo-cancel
    args = {{
      library.name = aec/libspa-aec-webrtc
      monitor.mode = true
      aec.args = {{
        webrtc.noise_suppression = true
        webrtc.high_pass_filter = true
        webrtc.gain_control = true
        webrtc.voice_detection = true
        webrtc.extended_filter = false
        webrtc.delay_agnostic = true
      }}
      capture.props = {{ node.name = "snj_micro_capture" node.passive = true }}
      source.props = {{ node.name = "{NOISE_SOURCE}" node.description = "Micro sans bruit (SNJ)" }}
    }}
  }}
]
"""


def restart_audio() -> None:
    subprocess.run(["systemctl", "--user", "restart", "pipewire.service", "pipewire-pulse.service",
                    "wireplumber.service"], capture_output=True, check=False, timeout=30)


def card_box(title: QLabel, text: QLabel, buttons: list[QPushButton]) -> QFrame:
    box = QFrame()
    box.setObjectName("card")
    lay = QVBoxLayout(box)
    lay.setContentsMargins(16, 12, 16, 14)
    lay.addWidget(title)
    lay.addWidget(text)
    row = QHBoxLayout()
    for b in buttons:
        row.addWidget(b)
    row.addStretch()
    lay.addSpacing(6)
    lay.addLayout(row)
    return box


class DriversPage(Page):
    """Carte graphique (NVIDIA : pilote + Paramètres NVIDIA ; AMD : CoreCtrl), Secure Boot, manettes."""

    def __init__(self, window: "MainWindow") -> None:
        super().__init__("Pilotes", "Carte graphique, noyau, Secure Boot, micro et manettes : ce qu'il faut pour "
                         "tes jeux.")
        self.window = window
        self.vendor = ""
        host = QWidget()
        col = QVBoxLayout(host)
        col.setContentsMargins(0, 0, 10, 0)
        col.setSpacing(8)

        col.addWidget(label("CARTE GRAPHIQUE", "section"))
        self.gpu_title = label("", "cardTitle", wrap=True)
        self.gpu_text = label("", "cardDesc", wrap=True)
        self.gpu_btn = button("Installer")
        self.gpu_btn.clicked.connect(self._gpu_install)
        self.gpu_open = button("Ouvrir", "secondary")
        self.gpu_open.clicked.connect(self._gpu_open)
        col.addWidget(card_box(self.gpu_title, self.gpu_text, [self.gpu_btn, self.gpu_open]))

        col.addWidget(label("NOYAU ET PILOTES RÉCENTS", "section"))
        self.kernel_title = label("Matériel récent", "cardTitle")
        self.kernel_text = label("", "cardDesc", wrap=True)
        self.kernel_btn = button("Installer le noyau récent", "secondary")
        self.kernel_btn.clicked.connect(self._backports)
        col.addWidget(card_box(self.kernel_title, self.kernel_text, [self.kernel_btn]))

        self.sb_section = label("SECURE BOOT", "section")
        col.addWidget(self.sb_section)
        self.sb_title = label("", "cardTitle", wrap=True)
        self.sb_text = label("", "cardDesc", wrap=True)
        self.sb_btn = button("Autoriser les pilotes")
        self.sb_btn.clicked.connect(lambda: window.start("Secure Boot", [["pkexec", ROOT_HELPER, "mok"]]))
        self.sb_box = card_box(self.sb_title, self.sb_text, [self.sb_btn])
        col.addWidget(self.sb_box)

        col.addWidget(label("MODE D'ÉNERGIE", "section"))
        self.power_title = label("Mode d'énergie", "cardTitle")
        self.power_text = label("", "cardDesc", wrap=True)
        self.power_btns: dict[str, QPushButton] = {}
        power_group = QButtonGroup(self)
        for key, name, _ in POWER_MODES:
            b = button(name, "mode")
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, k=key: self._set_power(k))
            power_group.addButton(b)
            self.power_btns[key] = b
        self.power_box = card_box(self.power_title, self.power_text, list(self.power_btns.values()))
        col.addWidget(self.power_box)

        col.addWidget(label("MICRO", "section"))
        self.mic_title = label("Réduction du bruit du micro", "cardTitle")
        self.mic_text = label("", "cardDesc", wrap=True)
        self.mic_btn = button("Activer")
        self.mic_btn.clicked.connect(self._toggle_noise)
        col.addWidget(card_box(self.mic_title, self.mic_text, [self.mic_btn]))

        col.addWidget(label("MANETTES", "section"))
        self.pad_title = label("Manettes", "cardTitle")
        self.pad_text = label("", "cardDesc", wrap=True)
        self.pad_btn = button("Installer le dongle sans fil Xbox", "secondary")
        self.pad_btn.clicked.connect(self._dongle)
        col.addWidget(card_box(self.pad_title, self.pad_text, [self.pad_btn]))
        col.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(host)
        self.body.addWidget(scroll, 1)

    def _set_power(self, key: str) -> None:
        subprocess.run(["powerprofilesctl", "set", key], capture_output=True, check=False)
        self._refresh_power()

    def _refresh_power(self) -> None:
        current, available = power_profiles()
        if not available:
            self.power_text.setText("Les modes d'énergie ne sont pas disponibles sur ce PC.")
            for b in self.power_btns.values():
                b.hide()
            return
        for key, name, desc in POWER_MODES:
            b = self.power_btns[key]
            b.setVisible(key in available)
            b.setChecked(key == current)
        detail = next((desc for key, _, desc in POWER_MODES if key == current), "")
        missing = "" if "performance" in available else (
            " Ce processeur ne propose pas « Performances optimales » : « Équilibré » est son maximum.")
        self.power_text.setText(
            detail + missing + " Sur un portable : Performances optimales sur secteur, Équilibré sur "
            "batterie, Économie quand elle est faible (automatique, comme Windows). Pendant un jeu, "
            "GameMode passe tout seul en Performances optimales.")

    def _backports(self) -> None:
        if ask(self, "Noyau et pilotes récents",
               "Installe le <b>noyau Linux</b>, les <b>pilotes graphiques</b> (Mesa) et les <b>firmwares</b> "
               "les plus récents publiés par Debian (dépôt officiel « backports »).<br><br>"
               "Utile pour le matériel sorti après Debian 13 : cartes graphiques récentes (RTX 50, "
               "Radeon RX 9000…), Wi-Fi, cartes mères. Sur un PC qui marche déjà bien, ce n'est pas nécessaire."
               "<br><br>Ils suivront ensuite les nouvelles versions à chaque mise à jour. L'ancien noyau reste "
               "installé : en cas de souci, choisis-le au démarrage (menu › Options avancées).",
               "Installer", "Annuler") == 0:
            self.window.start("Noyau et pilotes récents", [["pkexec", ROOT_HELPER, "backports"]])

    def _toggle_noise(self) -> None:
        if NOISE_CONF.exists():
            NOISE_CONF.unlink()
            restart_audio()
        else:
            NOISE_CONF.parent.mkdir(parents=True, exist_ok=True)
            NOISE_CONF.write_text(NOISE_TEXT)
            restart_audio()
            # le nouveau micro apparaît une fois le son relancé : il devient le micro par défaut
            QTimer.singleShot(3000, lambda: subprocess.run(
                ["pactl", "set-default-source", NOISE_SOURCE], capture_output=True, check=False))
        QTimer.singleShot(3500, self._refresh_noise)

    def _refresh_noise(self) -> None:
        on = NOISE_CONF.exists()
        self.mic_btn.setText("Désactiver" if on else "Activer")
        self.mic_btn.setObjectName("secondary" if on else "primary")
        self.mic_btn.style().unpolish(self.mic_btn)
        self.mic_btn.style().polish(self.mic_btn)
        self.mic_text.setText(
            ("✓ Activée : choisis « Micro sans bruit (SNJ) » dans Discord, OBS ou ton jeu (c'est déjà le micro "
             "par défaut). " if on else
             "Enlève le bruit de fond (clavier, ventilateur, rue) et l'écho de tes haut-parleurs, pour Discord, "
             "les jeux et les appels. Ça crée un micro « Micro sans bruit (SNJ) ». ")
            + "Le son se coupe une seconde au moment du changement.")

    def _gpu_install(self) -> None:
        if self.vendor == "nvidia":
            self.window.start("Pilote NVIDIA", [["pkexec", ROOT_HELPER, "nvidia"]])
        elif self.vendor == "amd":
            self.window.start("CoreCtrl", [["pkexec", ROOT_HELPER, "amd"]])

    def _gpu_open(self) -> None:
        QProcess.startDetached("nvidia-settings" if self.vendor == "nvidia" else "corectrl", [])

    def _dongle(self) -> None:
        if ask(self, "Dongle sans fil Xbox",
               "Installe le pilote du <b>dongle sans fil Xbox</b> (adaptateur USB) et son firmware, "
               "téléchargé chez Microsoft.<br><br>Il remplace le pilote standard : les manettes "
               "<b>Xbox 360</b> sans fil et quelques clés Wi-Fi (puce MediaTek MT76x2U) ne marcheront plus. "
               "Les manettes Xbox One / Series en câble ou en Bluetooth restent compatibles.",
               "Installer", "Annuler") == 0:
            self.window.start("Dongle sans fil Xbox", [["pkexec", ROOT_HELPER, "xone"]])

    def refresh(self) -> None:
        cards = gpus()
        names = " / ".join(cards) if cards else "non détectée"
        low = " ".join(cards).lower()
        self.vendor = "nvidia" if "nvidia" in low else "amd" if any(w in low for w in ("amd", "ati ", "radeon")) else ""
        self.gpu_title.setText(names)
        if self.vendor == "nvidia":
            ready = bool(installed_debs(["nvidia-driver"]))
            self.gpu_text.setText(
                ("✓ Pilote NVIDIA installé. " if ready else "Installe le pilote officiel NVIDIA, puis redémarre. ")
                + "L'appli NVIDIA de Windows n'existe pas sur Linux : ici, c'est « Paramètres NVIDIA » "
                "(résolution, G-Sync, réglages 3D). Les FPS en jeu : MangoHud (déjà là, réglable avec GOverlay).")
            self.gpu_btn.setText("Installer le pilote NVIDIA")
            self.gpu_btn.setVisible(not ready)
            self.gpu_open.setText("Ouvrir Paramètres NVIDIA")
            self.gpu_open.setVisible(ready)
        elif self.vendor == "amd":
            ready = bool(installed_debs(["corectrl"]))
            self.gpu_text.setText(
                "✓ Le pilote AMD est déjà dans le système, rien à installer. AMD Software (Adrenalin) n'existe "
                "pas sur Linux : CoreCtrl fait la même chose (fréquences, ventilateurs, profils par jeu).")
            self.gpu_btn.setText("Installer CoreCtrl")
            self.gpu_btn.setVisible(not ready)
            self.gpu_open.setText("Ouvrir CoreCtrl")
            self.gpu_open.setVisible(ready)
        else:
            self.gpu_text.setText("✓ Le pilote est déjà dans le système : rien à installer.")
            self.gpu_btn.hide()
            self.gpu_open.hide()

        self._refresh_power()
        self._refresh_noise()
        kernel = recent_kernel_state()
        self.kernel_btn.setVisible(kernel == "no")
        self.kernel_text.setText({
            "no": f"Noyau {os.uname().release.split('-')[0]} (celui de Debian 13). Si ta carte graphique, ton Wi-Fi "
                  "ou ta carte mère sont très récents et marchent mal, installe le noyau et les pilotes récents.",
            "reboot": "✓ Noyau et pilotes récents installés : redémarre le PC pour les utiliser.",
            "on": f"✓ Noyau récent utilisé ({os.uname().release.split('-')[0]}), mis à jour avec le système.",
        }[kernel])
        state = mok_state()
        self.sb_section.setVisible(state != "off")
        self.sb_box.setVisible(state != "off")
        self.sb_btn.setVisible(state == "todo")
        self.sb_title.setText("Secure Boot est activé")
        self.sb_text.setText({
            "none": "✓ Rien à faire : aucun pilote ajouté n'a besoin d'être autorisé.",
            "enrolled": "✓ Les pilotes ajoutés (NVIDIA, manettes) sont autorisés.",
            "pending": f"Redémarre le PC : un écran bleu s'affiche. Choisis Enroll MOK › Continue › Yes, tape le "
                       f"mot de passe {MOK_PASSWORD} (chiffres de la rangée du haut, sans Maj), puis Reboot.",
            "todo": "Les pilotes ajoutés (NVIDIA, manettes) doivent être autorisés une fois par Secure Boot, "
                    "sinon ils ne se chargent pas. Un clic, puis une confirmation au redémarrage.",
        }.get(state, ""))

        xpadneo = any(Path("/usr/src").glob("hid-xpadneo-*"))
        xone = any(Path("/usr/src").glob("xone-*"))
        self.pad_text.setText(
            "✓ PlayStation 4 / 5, Switch Pro et Xbox en câble : branchées, elles marchent.\n"
            + ("✓ Xbox One / Series en Bluetooth : prêtes (appuie longtemps sur le bouton d'appairage)."
               if xpadneo else "Xbox en Bluetooth : pilote absent.")
            + ("\n✓ Dongle sans fil Xbox : prêt." if xone else ""))
        self.pad_btn.setVisible(not xone)

    def set_busy(self, busy: bool) -> None:
        for b in (self.gpu_btn, self.sb_btn, self.pad_btn, self.kernel_btn):
            b.setEnabled(not busy)


class AccountPage(Page):
    def __init__(self) -> None:
        super().__init__("Compte", "Ta photo de profil s'affiche à l'écran de connexion et dans le menu.")
        row = QHBoxLayout()
        self.avatar = QLabel()
        self.avatar.setFixedSize(128, 128)
        row.addWidget(self.avatar)
        row.addSpacing(24)
        info = QVBoxLayout()
        self.full_name = label("", "cardTitle")
        self.login = label("", "subtitle")
        info.addStretch()
        info.addWidget(self.full_name)
        info.addWidget(self.login)
        info.addStretch()
        row.addLayout(info, 1)
        self.body.addLayout(row)
        self.body.addSpacing(18)
        pick = button("Choisir une photo")
        pick.clicked.connect(self._pick)
        self.remove_btn = button("Retirer la photo", "secondary")
        self.remove_btn.clicked.connect(lambda: self._show(remove_avatar()))
        line = QHBoxLayout()
        line.addWidget(pick)
        line.addWidget(self.remove_btn)
        line.addStretch()
        self.body.addLayout(line)
        self.message = label("", "subtitle", wrap=True)
        self.body.addWidget(self.message)
        self.body.addSpacing(10)
        more = button("Autres réglages du compte (nom, mot de passe…)", "link")
        more.clicked.connect(lambda: QProcess.startDetached("systemsettings", ["kcm_users"]))
        line2 = QHBoxLayout()
        line2.addWidget(more)
        line2.addStretch()
        self.body.addLayout(line2)
        self.body.addStretch()

    def _pick(self) -> None:
        start = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation)
        path, _ = QFileDialog.getOpenFileName(self, "Choisir une photo", start,
                                              "Images (*.png *.jpg *.jpeg *.webp *.bmp *.gif)")
        if path:
            self._show(set_avatar(path))

    def _show(self, message: str) -> None:
        self.message.setText(message)
        self.refresh()

    def refresh(self) -> None:
        full, login = user_names()
        self.full_name.setText(full)
        self.login.setText(login)
        self.avatar.setPixmap(round_avatar(128))
        self.remove_btn.setEnabled(current_avatar() is not None)


class UpdatesPage(Page):
    """Système, applis et Lagon. Chaque appli est vérifiée et remise comme avant si besoin."""

    def __init__(self, window: "MainWindow") -> None:
        super().__init__("Mises à jour", "Le système, les applis et Lagon, en une fois. Chaque appli est "
                         "vérifiée après sa mise à jour : en cas de problème, elle est remise comme avant.")
        self.window = window
        self.update_btn = button("Tout mettre à jour")
        self.update_btn.clicked.connect(self._update)
        self.restore_btn = button("Points de restauration", "secondary")
        self.restore_btn.clicked.connect(lambda: QProcess.startDetached("timeshift-launcher", []))
        line = QHBoxLayout()
        line.addWidget(self.update_btn)
        line.addWidget(self.restore_btn)
        line.addStretch()
        self.body.addLayout(line)
        self.summary = label("", "subtitle", wrap=True)
        self.body.addWidget(self.summary)
        self.body.addWidget(label(
            "Avant chaque mise à jour du système, un point de restauration est créé (les 3 derniers sont "
            "gardés ; tes fichiers personnels n'en font pas partie). Si une mise à jour casse quelque chose : "
            "Points de restauration › choisis celui d'avant › Restaurer.", "cardDesc", wrap=True))
        self.body.addStretch()

    def _update(self) -> None:
        UPDATE_RESULT.unlink(missing_ok=True)
        self.window.start("Mises à jour", [
            ["pkexec", ROOT_HELPER, "update"],
            ["python3", "-I", APP_UPDATE],
        ], on_done=self._done)

    def _retry(self, refs: list[str]) -> None:
        UPDATE_RESULT.unlink(missing_ok=True)
        self.window.start("Nouvel essai", [["python3", "-I", APP_UPDATE, "--only", *refs]], on_done=self._done)

    def _done(self, ok: bool) -> None:
        try:
            result = json.loads(UPDATE_RESULT.read_text())
        except (OSError, ValueError):
            return
        updated, failed, skipped = result.get("updated", []), result.get("failed", []), result.get("skipped", [])
        parts = [f"{len(updated)} appli(s) mise(s) à jour."] if updated else []
        if skipped:
            parts.append(f"{len(skipped)} version(s) sautée(s) : elles attendent la mise à jour suivante.")
        self.summary.setText(" ".join(parts))
        if not failed:
            return
        names = ", ".join(f["name"] for f in failed)
        safe = all(f.get("restored") for f in failed)
        text = (f"La mise à jour de <b>{names}</b> a eu un problème.<br><br>"
                + ("Rien n'est cassé : la version d'avant a été remise." if safe
                   else "La version d'avant n'a pas pu être remise partout : réessaie.")
                + "<br><br>Tu peux réessayer maintenant, ou annuler : cette version sera sautée et "
                  "la mise à jour d'après te sera proposée.")
        choice = ask(self, "Mise à jour à revoir", text, "Réessayer", "Annuler et attendre la suivante")
        if choice == 0:
            self._retry([f["ref"] for f in failed])
        elif choice == 1:
            for f in failed:
                subprocess.run(["python3", "-I", APP_UPDATE, "--skip", f["ref"], f["commit"]], check=False)
            self.summary.setText(self.summary.text() + f" Sautée(s) : {names}.")

    def set_busy(self, busy: bool) -> None:
        self.update_btn.setEnabled(not busy)
        self.restore_btn.setEnabled(not busy and shutil.which("timeshift-launcher") is not None)


# --------------------------------------------------------------------------- fenêtre

class MainWindow(QMainWindow):
    def __init__(self, start_page: int = 0) -> None:
        super().__init__()
        self.on_done = None
        self.setWindowTitle("SNJ Setup")
        self.setWindowIcon(QIcon(LOGO))
        self.resize(980, 660)
        self.runner = Runner()
        self.runner.output.connect(self._log)
        self.runner.finished.connect(self._finished)

        self.pages: list[Page] = [
            AppsPage("Applis", "Coche ce que tu veux, puis Installer. Les applis viennent de Flathub, la logithèque officielle de Linux.",
                     APPS, self, intro=LagonIntro(self),
                     placeholder="Rechercher une appli : Spotify, montage vidéo, mots de passe…  (Ctrl+F)"),
            AppsPage("Jeux", "Steam est déjà installé. Voici ce qui marche ici, et la solution pour le reste.",
                     GAMES, self, intro=GamesIntro(self),
                     placeholder="Rechercher un jeu ou un outil : Minecraft, Lunar, Roblox, PS2, Proton…  (Ctrl+F)"),
            CyberPage(self),
            DriversPage(self),
            AccountPage(),
            UpdatesPage(self),
        ]
        nav_names = ["Applis", "Jeux", "Cyber", "Pilotes", "Compte", "Mises à jour"]

        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(210)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(14, 24, 14, 18)
        brand = QHBoxLayout()
        brand.addWidget(label("SNJ", "brand"))
        brand.addWidget(label("●", "brandDot"))
        brand.addStretch()
        side.addLayout(brand)
        side.addWidget(label("Setup", "subtitle"))
        side.addSpacing(22)
        self.stack = QStackedWidget()
        group = QButtonGroup(self)
        self.nav: list[QPushButton] = []
        for i, name in enumerate(nav_names):
            b = button(name, "nav")
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, idx=i: self.stack.setCurrentIndex(idx))
            group.addButton(b)
            side.addWidget(b)
            self.nav.append(b)
        side.addStretch()
        side.addWidget(label("SNJ OS 0.1", "subtitle"))
        for page in self.pages:
            self.stack.addWidget(page)

        # Barre d'état : progression, message, détails
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 0)
        self.progress.hide()
        self.status = label("", "subtitle")
        self.details_btn = button("Détails", "link")
        self.details_btn.clicked.connect(lambda: self.log.setVisible(not self.log.isVisible()))
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(170)
        self.log.hide()
        status_row = QHBoxLayout()
        status_row.addWidget(self.status, 1)
        status_row.addWidget(self.details_btn)
        bottom = QVBoxLayout()
        bottom.setContentsMargins(36, 0, 36, 16)
        bottom.addWidget(self.progress)
        bottom.addLayout(status_row)
        bottom.addWidget(self.log)

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.addWidget(self.stack, 1)
        right.addLayout(bottom)
        root = QWidget()
        lay = QHBoxLayout(root)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(sidebar)
        lay.addLayout(right, 1)
        self.setCentralWidget(root)
        self.show_page(start_page)
        self.refresh_all()

    def show_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        self.nav[index].setChecked(True)

    def refresh_all(self) -> None:
        fix_discord()
        for page in self.pages:
            page.refresh()
            page.set_busy(self.runner.busy())

    def start(self, title: str, steps: list[list[str]], on_done=None) -> None:
        if self.runner.busy():
            return
        self.on_done = on_done
        self.status.setText(f"{title}… (cela peut prendre quelques minutes)")
        self.progress.show()
        self.log.clear()
        self.runner.run(steps)
        for page in self.pages:
            page.set_busy(True)

    def _log(self, text: str) -> None:
        self.log.appendPlainText(text)

    def _finished(self, ok: bool) -> None:
        self.progress.hide()
        self.status.setText("Terminé ✓" if ok else "Ça n'a pas marché : clique sur Détails pour voir pourquoi.")
        if not ok:
            self.log.show()
        self.refresh_all()
        done, self.on_done = self.on_done, None
        if done is not None:
            done(ok)


def live_session() -> bool:
    return "boot=live" in read_text("/proc/cmdline")


WELCOME = (
    "<h2>Bienvenue sur SNJ OS</h2>"
    "<p>Tout se règle ici, sans terminal :</p>"
    "<p><b>1. Pilotes</b> : vérifie ta carte graphique (NVIDIA : un clic) et tes manettes.<br>"
    "<b>2. Applis et Jeux</b> : coche ce que tu veux, ou cherche n'importe quelle appli (Ctrl+F).<br>"
    "<b>3. Compte</b> : ajoute ta photo de profil.</p>"
    "<p>Lagon (la barre en haut de l'écran) est déjà lancé. Les mises à jour sont proposées en bas à "
    "droite, à côté de la flèche : tu les installes quand tu veux.</p>"
    "<p>SNJ Setup est dans le menu si tu veux y revenir.</p>"
)


def main() -> int:
    args = sys.argv[1:]
    welcome = "--welcome" in args
    if welcome and (WELCOME_DONE.exists() or live_session()):
        return 0  # déjà accueilli (ou session live : l'installeur passe d'abord)
    app = QApplication(sys.argv)
    app.setApplicationName("SNJ Setup")
    app.setDesktopFileName("snj-setup")
    app.setStyleSheet(STYLE)
    win = MainWindow(start_page=5 if "--updates" in args else 0)
    win.show()
    if welcome:
        WELCOME_DONE.parent.mkdir(parents=True, exist_ok=True)
        WELCOME_DONE.touch()
        if ask(win, "Bienvenue", WELCOME, "C'est parti", "Commencer par les pilotes") == 1:
            win.show_page(3)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
