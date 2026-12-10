# SNJ OS

Distribution Linux basée sur **Debian 13 (trixie)**, avec :

- la **légèreté** de Linux : KDE Plasma allégé, zram, sans indexation de fichiers, effets coûteux coupés ;
- le **multitâche façon Windows** : barre des tâches en bas, ancrage des fenêtres sur les bords, Alt+Tab en miniatures, double-clic ;
- de quoi **ouvrir tous les fichiers** : LibreOffice, VLC + codecs, PDF, images (HEIC/WebP…), archives (7z, rar), disques NTFS/exFAT, et `.exe` via Wine ;
- le **jeu** : Steam, Proton, Wine, Vulkan 32/64 bits, GameMode, MangoHud ; Lutris/Heroic en un clic ;
- une interface **monochrome à points avec accent rouge** (thème SNJ Mono, police Doto) ;
- des **outils cyber comme Kali**, sans casser Debian (voir plus bas).

## Construire l'ISO (depuis Windows)

1. Installer Debian dans WSL (une seule fois) : `wsl --install -d Debian`
2. Ouvrir Debian, puis :
   ```bash
   cd /mnt/f/Projet/OS
   sudo ./build.sh
   ```
3. L'ISO arrive dans `out/`. La mettre sur clé USB avec [Ventoy](https://www.ventoy.net) ou Rufus (mode DD), ou la tester dans VirtualBox/VMware.

La construction se fait dans `/var/tmp/snj-build` (live-build ne marche pas sur un disque Windows). Il faut environ 20 Go libres et une bonne connexion. La fin du script liste les paquets qui n'ont pas pu être installés.

Session live : utilisateur `snj`, sans mot de passe. Pour installer sur le disque, utilise l'icône **Installer SNJ OS** (Calamares, aux couleurs SNJ). Dans l'installeur, le mot de passe est facultatif et la connexion automatique est cochée par défaut (`config/includes.chroot/etc/calamares/modules/users.conf`).

## Outils cyber : comment ça marche

- `config/includes.chroot/usr/share/snj/cyber-tools.list` : la liste des outils. Ajoute ou retire une ligne, c'est tout.
- Chaque outil est pris **dans Debian d'abord**, puis **dans Kali** s'il n'existe pas dans Debian (`paquet/kali-rolling`).
- Le dépôt Kali est **verrouillé** (priorité 50) : il ne remplace jamais un paquet Debian tout seul, donc le système reste stable pour le jeu.
- Si un outil Kali exige des bibliothèques trop récentes, il est ignoré au lieu de casser le système. Pour ceux-là, `snj-setup` → **Boîte Kali complète** crée un vrai Kali isolé (distrobox) : `distrobox enter kali`.

## Menu « Tools »

Dans le menu, à côté de Bureautique et Internet : un dossier **Tools**, avec des sous-dossiers Reconnaissance, Réseau & trafic, Web, Mots de passe, Wi-Fi, Exploitation & AD, Reverse & forensic, Anonymat & tunnels. Un clic sur un outil en ligne de commande ouvre Konsole avec son aide, prêt à taper. Les outils graphiques (Wireshark, Burp, Ghidra…) se lancent directement.

Les entrées viennent de `config/includes.chroot/usr/share/snj/tools-menu.list` : seuls les outils réellement installés apparaissent.

## SNJ Setup

Application graphique (menu → **SNJ Setup**), sans terminal, en 5 onglets :

- **Applis** : en tête, Lagon (la barre en haut de l'écran : installé ou non, version, Installer / Chercher une mise à jour, Ouvrir), puis environ 100 applis par rubriques (Communication, Navigateurs, Musique et audio, Vidéo et streaming, Photo/dessin/3D, Bureautique/notes/études, Code, Sécurité, Outils et système). Barre de recherche (Ctrl+F) : filtre la liste à chaque lettre (sans tenir compte des accents) et, dès 2 lettres, montre aussi les autres résultats de tout Flathub (API de recherche de flathub.org). On coche, puis Installer (Flathub).
- **Jeux** : encadré de compatibilité (marche ici / en bêta / en cloud avec GeForce NOW / Windows seulement), launcher Epic officiel (installé d'office, mis à jour avec le système, script `usr/local/lib/snj/install-epic`), bouton « Vérifier mon PC pour Fortnite » (Secure Boot, TPM 2.0, IOMMU, verrouillage du noyau, BPF, kexec), puis Lanceurs (Heroic, Lutris, Roblox via Sober…), Minecraft (Java officiel, Lunar Client, Bedrock, Prism, Modrinth, LabyMod, ATLauncher), Jeux gratuits, Émulateurs (PS2, PS3, Switch, Wii…), Cloud et streaming, Outils de jeu ; même barre de recherche.
- **Cyber** : nombre d'outils installés, installation des manquants, boîte Kali complète.
- **Pilotes** : carte graphique (NVIDIA : pilote + « Paramètres NVIDIA », l'appli NVIDIA de Windows n'existant pas sur Linux ; AMD : pilote déjà là + CoreCtrl à la place d'AMD Software), Secure Boot (les pilotes ajoutés sont signés avec une clé propre au PC, autorisée une fois au redémarrage : écran bleu MOK, mot de passe 12345678), manettes (Xbox en Bluetooth avec xpadneo installé d'office ; dongle sans fil Xbox avec xone à la demande, firmware Microsoft téléchargé à ce moment-là).
- **Compte** : photo de profil (recadrée en carré, visible dans le menu et à l'écran de connexion), lien vers les réglages du compte.
- **Mises à jour** : système, applis et Lagon en un clic. Chaque appli Flathub est mise à jour seule, avec un point de retour (sa version d'avant) et une vérification après ; en cas de problème elle est remise comme avant et SNJ Setup propose « Réessayer » ou « Annuler et attendre la suivante » (script `usr/local/lib/snj/snj-app-update`). Lagon aussi est vérifié et remis comme avant si besoin.
- **Applis** : chaque appli a son icône (Flathub, gardée en cache) et, une fois installée, un bouton « Désinstaller ».
- **VPN** : Proton VPN et Surfshark viennent de Flathub. Mullvad, NordVPN et Windscribe n'y sont pas : SNJ Setup lance en arrière-plan `snj-root app <nom>`, qui appelle `usr/local/lib/snj/install-vpn`. Pour Mullvad et NordVPN, le script ajoute le dépôt officiel après avoir vérifié l'empreinte de sa clé. Pour Windscribe, il télécharge le `.deb` de la dernière version GitHub et vérifie son sha256 ; la mise à jour système le tient à jour. La suppression se fait avec `app-remove`, qui retire aussi le dépôt.
- **Périphériques** (page Jeux) : G Hub, Synapse, iCUE et SteelSeries GG n'existent pas sur Linux. Voici ce qui les remplace :
  - Piper : souris Logitech G et SteelSeries ;
  - Solaar : Logitech sans fil ;
  - OpenRazer + Polychromatic : Razer ;
  - ckb-next : Corsair ;
  - OpenRGB : le RGB de toutes les marques ;
  - Input Remapper : boutons de n'importe quel périphérique.
  
  Chacun a besoin d'un réglage système (pilote, service, règles udev ou groupe). SNJ Setup le fait en arrière-plan avec `usr/local/lib/snj/install-periph`. Le pilote Razer est compilé sur le PC : il passe par la même autorisation Secure Boot (MOK) que NVIDIA.
- **Clips de jeu** : GPU Screen Recorder (Flathub), dans « Outils de jeu », est l'équivalent de Medal, qui n'existe pas sous Linux.
- **Pare-feu** (Applis › Sécurité et vie privée) : Pare-feu KDE (plasma-firewall + ufw), Gufw et OpenSnitch. Ils sont installés à la demande, **sans être activés** : chacun le règle à sa manière (`usr/local/lib/snj/install-deb-app`).
- **Points de restauration** (Mises à jour) : avant chaque mise à jour du système, Timeshift crée un point de restauration (`usr/local/lib/snj/snj-snapshot`).
  - Il utilise le mode rsync, sur le disque du système. Seuls les 3 derniers points créés par SNJ OS sont gardés.
  - `/home` et les applis Flathub n'en font pas partie : les applis Flathub ont déjà leur propre retour en arrière.
  - Le premier point est sauté s'il n'y a pas assez de place.
  - Le bouton « Points de restauration » ouvre Timeshift, pour revenir en arrière.
- **Noyau et pilotes récents** (Pilotes) : le noyau, Mesa (64 et 32 bits) et les firmwares de `trixie-backports`, le dépôt officiel de Debian.
  - C'est fait pour le matériel sorti après Debian 13 (`usr/local/lib/snj/install-backports`). Le pilote NVIDIA suit le nouveau noyau, et les pilotes DKMS sont signés pour Secure Boot.
  - L'ancien noyau reste disponible dans GRUB › Options avancées.
- **Micro sans bruit** (Pilotes › Micro) : le module echo-cancel de PipeWire (WebRTC) ajoute un micro « Micro sans bruit (SNJ) », qui supprime le bruit de fond et l'écho.
  - C'est un réglage propre à chaque utilisateur : `~/.config/pipewire/pipewire.conf.d/snj-micro-sans-bruit.conf`.
- **Mode jeu** : pendant un jeu, GameMode passe en « Performances optimales », puis remet le mode d'avant (`etc/gamemode.ini`, `usr/local/lib/snj/snj-gamemode`).
  - Steam ne prévient pas GameMode tout seul. `snj-gamewatch` (démarré avec la session) repère les jeux Steam toutes les 10 s et les déclare à GameMode.
  - Lutris et Heroic préviennent GameMode eux-mêmes.
- **Système léger** : Samba, Tor, OpenVPN, le réseau de Podman, smartd et CUPS ne démarrent pas d'office. Ils restent installés, et CUPS démarre à la première impression (`usr/local/lib/snj/snj-quiet-services`).
  - Ce réglage s'applique à l'ISO (hook 0900), aux PC déjà installés (migration 0003) et après chaque « Installer les outils cyber ». Un service que tu as activé toi-même n'est pas touché.
  - Pour relancer un service : `sudo systemctl enable --now tor` (par exemple).
- **Accueil** : au premier démarrage du système installé, SNJ Setup s'ouvre avec un mot de bienvenue (une seule fois).

Les mises à jour ne sont jamais forcées : une icône apparaît en bas à droite (zone de notification) quand il y en a (`snj-update-notifier`, vérifie 3 min après l'ouverture de session puis toutes les 4 h), un clic ouvre SNJ Setup › Mises à jour. La liste des paquets est rafraîchie chaque jour (`etc/apt/apt.conf.d/20snj-periodic`), rien n'est installé tout seul ; la notification de Discover est coupée pour ne pas faire doublon.

Windows installé à côté apparaît dans le menu de démarrage (`os-prober`, `GRUB_DISABLE_OS_PROBER=false`). Imprimantes (CUPS, HP, Gutenprint, imprimantes réseau/USB sans pilote) et mises à jour du BIOS et des périphériques (fwupd, dans Discover) sont prêtes.

Un double-clic sur un `.exe` / `.msi` le lance avec Wine (`usr/share/applications/snj-wine.desktop` + `etc/xdg/mimeapps.list`).

Pour un administrateur assis devant le PC, aucun mot de passe n'est demandé (règle `etc/polkit-1/rules.d/49-snj.rules`, limitée à SNJ Setup et Flatpak). Ailleurs, c'est une fenêtre KDE standard (pkexec). Les actions root passent par `/usr/local/lib/snj/snj-root`, qui n'accepte que `update`, `nvidia`, `amd`, `xone`, `mok`, `backports`, `cyber`, `epic`, `lagon`, et `app` / `app-remove` suivis d'un nom pris dans une liste fermée (VPN, périphériques, pare-feu). Code : `config/includes.chroot/usr/local/lib/snj/snj-setup.py` (Python + Qt 6).

## Optimisations

- Mémoire : zram (swap compressé zstd, 50 % de la RAM), earlyoom (ferme l'appli qui sature la RAM au lieu de geler le PC), cache des fichiers gardé plus longtemps (`vm.vfs_cache_pressure=50`).
- Disques : ordonnanceur selon le type (NVMe : aucun, SSD : mq-deadline, disque dur : bfq, `etc/udev/rules.d/60-snj-ioscheduler.rules`), TRIM des SSD chaque semaine (`fstrim.timer`), copies vers clé USB sans gel en fin de copie (`vm.dirty_bytes`).
- Jeux : `vm.max_map_count` de SteamOS, pas de ralentissement « split lock » (Intel), caches de shaders de 10 Go (Mesa et NVIDIA, `etc/environment.d/90-snj-gaming.conf`), GameMode et MangoHud.
- Réseau : BBR + fq (débit et ping plus stables).
- Vidéo : décodage par la carte graphique (VA-API / VDPAU : `va-driver-all`, `vdpau-driver-all`).
- Énergie : modes « Économie d'énergie / Équilibré / Performances optimales » comme Windows 11 (`power-profiles-daemon`), au choix dans SNJ Setup › Pilotes ; automatiques par défaut (`etc/xdg/powerdevilrc` : Performances optimales sur secteur et PC fixe, Équilibré sur batterie, Économie batterie faible) ; GameMode passe en Performances optimales pendant un jeu. Moins de réveils du processeur (`nmi_watchdog=0`).
- Démarrage et arrêt : pas d'attente du réseau, services bloqués arrêtés au bout de 10 s au lieu de 90, ModemManager et cups-browsed coupés.
- Bureau : la recherche KDE (Baloo) indexe les noms de fichiers, pas leur contenu ; journaux système limités à 200 Mo.

Tout est dans `config/includes.chroot/etc/` (sysctl.d, udev, systemd, environment.d, xdg) et le hook `0900-snj-tuning`.

## Lagon (la barre en haut de l'écran)

[Lagon](https://github.com/linor240/lagon), la « dynamic island » d'un ami (licence MIT, port Linux/KDE fait avec son accord), est installé d'office et s'ouvre à l'ouverture de session (`etc/xdg/autostart/lagon.desktop` ; se coupe dans ses Réglages › Général).

- Installation et mises à jour : `usr/local/lib/snj/install-lagon` prend le `.deb` de la dernière version GitHub et vérifie sa signature (minisign, clé publique de Lagon) avant de l'installer. Sans `.deb` Linux publié, il installe celui livré dans `usr/local/share/snj/lagon/`.
- Mises à jour proposées, jamais forcées : la notification SNJ (en bas à droite), l'onglet Mises à jour (`snj-root update`) et le bouton « Installer » de Lagon lui-même (`pkexec snj-root lagon`, sans mot de passe). Après installation Lagon est vérifié ; en cas de problème la version d'avant (`/var/cache/snj/lagon`) est remise.

## Mises à jour du système (GitHub)

Tout ce que SNJ OS ajoute à Debian est dans un paquet, `snj-os`. À chaque push sur `main` qui touche `config/`, `packaging/` ou `tools/`, GitHub Actions (`.github/workflows/release.yml`) le reconstruit, le signe et le publie dans un dépôt apt : `https://snj-projet.github.io/snj-os`. Les PC installés le voient dans la journée ; la notification en bas à droite propose la mise à jour, l'utilisateur choisit quand l'installer (SNJ Setup › Mises à jour). Rien n'est forcé.

- **Modifier un fichier** de `config/includes.chroot/` : il est remplacé chez tout le monde. Exception : un réglage de `/etc` que l'utilisateur a modifié lui-même est gardé (la nouvelle version est posée à côté en `.dpkg-dist`).
- **Ajouter un paquet Debian** dans `config/package-lists/*.list.chroot` ou `usr/share/snj/gaming.list` : il est installé à la mise à jour suivante.
- **Faire une action** (activer un service, installer un logiciel hors dépôt…) : ajouter un script dans `config/includes.chroot/usr/share/snj/migrations/` (voir son README). Il est lancé une fois par PC après la mise à jour.
- Version = date et heure de publication (`2026.12.09.1830`), visible dans « À propos de ce système ».
- Seuls les PC installés avec un ISO récent (qui contient `etc/apt/sources.list.d/snj.sources`) reçoivent ces mises à jour. L'ISO, trop gros pour GitHub (6,5 Go), se construit en local avec `build.sh`.

## Arborescence

```
build.sh                     construit l'ISO (point d'entrée)
auto/config                  options live-build (Debian 13, dépôts, démarrage en français)
config/package-lists/        paquets de base et du bureau
config/hooks/normal/         scripts lancés dans le système en construction
  0400-snj-gaming            i386, Steam, Wine, Vulkan, GameMode, Epic, manettes Xbox Bluetooth
  0450-snj-lagon             Lagon
  0500-snj-cyber             outils cyber Debian puis Kali
  0900-snj-tuning            zram, services, initramfs
config/includes.chroot/      fichiers de l'OS (thème, réglages, SNJ Setup) : contenu du paquet snj-os
packaging/                   scripts du paquet snj-os (postinst : nom de l'OS, services ; postrm)
tools/build-deb.sh           construit le paquet snj-os
tools/assets.sh              génère police, fonds d'écran, logos (non versionnés)
tools/gen_art.py             dessine fond d'écran et logo en points
.github/workflows/release.yml  publie les mises à jour à chaque push
```
