#!/usr/bin/env bash
# Génère les fichiers non versionnés de SNJ OS (voir .gitignore) dans un dossier config/ :
# clé Kali, police Doto, fond d'écran, logos, animation de démarrage, habillage de l'installeur.
# Usage : tools/assets.sh <dossier config>     (appelé par build.sh et tools/build-deb.sh)
# Besoin : wget, python3, librsvg2-bin (rsvg-convert), gpg
set -euo pipefail

CFG="$1"
TOOLS="$(cd "$(dirname "$0")" && pwd)"
INC="$CFG/includes.chroot"
DOTO_URL="https://github.com/google/fonts/raw/main/ofl/doto/Doto%5BROND,wght%5D.ttf"
KALI_KEY_URL="https://archive.kali.org/archive-keyring.gpg"

echo "==> Clé du dépôt Kali"
mkdir -p "$INC/usr/share/keyrings"
wget -qO "$INC/usr/share/keyrings/kali-archive-keyring.gpg" "$KALI_KEY_URL"
gpg --show-keys "$INC/usr/share/keyrings/kali-archive-keyring.gpg" || true

echo "==> Police Doto (dot-matrix, licence OFL)"
mkdir -p "$INC/usr/share/fonts/truetype/snj"
wget -qO "$INC/usr/share/fonts/truetype/snj/Doto.ttf" "$DOTO_URL" \
	|| echo "ATTENTION : Doto non téléchargée, l'horloge utilisera la police par défaut."

echo "==> Fond d'écran et logo"
python3 "$TOOLS/gen_art.py" "$INC/usr/share/snj"
IMG="$INC/usr/share/wallpapers/SNJ/contents/images"
mkdir -p "$IMG"
for res in 3840x2160 2560x1440 1920x1080; do
	rsvg-convert -w "${res%x*}" -h "${res#*x}" "$INC/usr/share/snj/wallpaper.svg" -o "$IMG/$res.png"
done
cp "$IMG/1920x1080.png" "$INC/usr/share/wallpapers/SNJ/contents/screenshot.png"

# Menu de démarrage de l'ISO (live-build le rend en 640x480 et 800x600)
mkdir -p "$CFG/bootloaders"
cp "$INC/usr/share/snj/splash.svg" "$CFG/bootloaders/splash.svg"
# Animation de chargement (Plymouth)
PLY="$INC/usr/share/plymouth/themes/snj"
rsvg-convert "$INC/usr/share/snj/bootlogo.svg" -o "$PLY/bootlogo.png"
rsvg-convert "$INC/usr/share/snj/dot.svg" -o "$PLY/dot.png"
# Installeur (Calamares)
CAL="$INC/etc/calamares/branding/snj"
rsvg-convert -w 128 -h 128 "$INC/usr/share/snj/logo.svg" -o "$CAL/logo.png"
cp "$PLY/bootlogo.png" "$CAL/welcome.png"
