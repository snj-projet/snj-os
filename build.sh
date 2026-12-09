#!/usr/bin/env bash
# Construit l'ISO de SNJ OS.
# À lancer dans Debian 13 (WSL Debian ou PC Debian), en root :  sudo ./build.sh
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
WORK="${SNJ_WORKDIR:-/var/tmp/snj-build}"
OUT="$SRC/out"

[[ $EUID -eq 0 ]] || { echo "Lance-moi avec sudo : sudo ./build.sh"; exit 1; }
if ! grep -q '^ID=debian' /etc/os-release; then
	echo "Il faut Debian (pas Ubuntu) : live-build d'Ubuntu ne sait pas construire Debian 13."
	echo "Sous Windows :  wsl --install -d Debian"
	exit 1
fi

echo "==> Outils de construction"
apt-get update
apt-get install -y live-build debootstrap librsvg2-bin python3 wget rsync ca-certificates gpg dpkg-dev

# live-build ne fonctionne pas sur un disque Windows (/mnt/c, /mnt/f...) :
# on construit dans le système de fichiers Linux, puis on rapatrie l'ISO.
echo "==> Copie du projet vers $WORK"
mkdir -p "$WORK"
rsync -a --delete \
	--exclude '/out/' --exclude '/.git/' \
	--exclude '/cache/' --exclude '/chroot/' --exclude '/binary/' --exclude '/.build/' \
	--exclude '__pycache__/' \
	"$SRC/" "$WORK/"
cd "$WORK"
# Caches Python d'anciennes copies (rsync ne supprime pas ce qu'il exclut)
find config -type d -name '__pycache__' -prune -exec rm -r {} +
# Au cas où des fins de ligne Windows (CRLF) se seraient glissées
find auto config tools packaging -type f \( -name '*.chroot' -o -name '*.sh' -o -path 'packaging/*' -o -name '*.binary' -o -name '*.cfg' -o -name '*.in' -o -name '*.txt' -o -name '*.script' -o -name '*.py' -o -name 'snj-setup' -o -path 'auto/*' -o -path 'config/includes.chroot/usr/local/lib/snj/*' -o -path 'config/includes.chroot/etc/systemd/*' \) \
	-exec sed -i 's/\r$//' {} +
# Droits propres (le disque Windows donne 777 à tout) : 644 fichiers, 755 dossiers et scripts
find config/includes.chroot config/bootloaders -type d -exec chmod 755 {} +
find config/includes.chroot config/bootloaders -type f -exec chmod 644 {} +
chmod +x auto/* config/hooks/normal/*.hook.* config/includes.chroot/usr/local/bin/* \
	config/includes.chroot/usr/local/lib/snj/* tools/*.sh packaging/*

# Fichiers générés (clé Kali, police, fonds d'écran, logos) : non versionnés, refaits à chaque fois
tools/assets.sh config

# Paquet snj-os : installé dans l'ISO, puis mis à jour sur chaque PC par le dépôt apt de SNJ OS
echo "==> Paquet snj-os"
rm -rf config/packages.chroot
tools/build-deb.sh config/packages.chroot

echo "==> Construction (30 min à 2 h selon la connexion)"
lb clean
lb config
lb build

mkdir -p "$OUT"
ISO="$OUT/snj-os-$(date +%Y%m%d)-amd64.iso"
cp live-image-amd64.hybrid.iso "$ISO"
cp build.log "$OUT/build.log"

echo
echo "==> Paquets non installés (à vérifier) :"
grep 'SNJ-FAIL' build.log || echo "aucun"
echo
echo "ISO prête : $ISO"
