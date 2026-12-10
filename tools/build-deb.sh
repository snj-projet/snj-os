#!/usr/bin/env bash
# Construit le paquet snj-os (tout ce que SNJ OS ajoute à Debian) : c'est lui qui apporte
# les mises à jour aux PC déjà installés.
# Usage : tools/build-deb.sh <dossier de sortie> [version]
#   version par défaut : date et heure UTC (AAAA.MM.JJ.HHMM), toujours croissante
# Appelé par : build.sh (paquet inclus dans l'ISO) et .github/workflows/release.yml (dépôt apt).
# Les fichiers générés (tools/assets.sh) doivent déjà être dans config/.
set -euo pipefail

SRC="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$1"
VER="${2:-$(date -u +%Y.%m.%d.%H%M)}"
INC="$SRC/config/includes.chroot"

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
PKG="$STAGE/snj-os"
mkdir -p "$PKG/DEBIAN"

# --- Fichiers ---
cp -a "$INC/." "$PKG/"
# Installeur de l'ISO seulement (Calamares est retiré du PC une fois installé)
rm -rf "$PKG/etc/calamares"
# Appartient à zram-tools : réglé une fois par postinst
rm -f "$PKG/etc/default/zramswap"
find "$PKG" -type d -name '__pycache__' -prune -exec rm -r {} +
echo "$VER" > "$PKG/usr/share/snj/version"

# Fins de ligne Windows (CRLF) retirées des fichiers texte
find "$PKG" -path "$PKG/DEBIAN" -prune -o -type f -print0 | while IFS= read -r -d '' f; do
	if grep -Iq . "$f"; then sed -i 's/\r$//' "$f"; fi
done
# Droits : 644 / 755, scripts exécutables
find "$PKG" -type d -exec chmod 755 {} +
find "$PKG" -type f -exec chmod 644 {} +
chmod 755 "$PKG"/usr/local/bin/* "$PKG"/usr/local/lib/snj/*
find "$PKG/usr/share/snj/migrations" -name '*.sh' -exec chmod 755 {} +

# --- Dépendances ---
# Obligatoires : ce sans quoi SNJ Setup et les mises à jour ne marchent pas.
# Recommandées : listes de paquets de l'ISO + jeu. apt installe celles qui apparaissent dans une
# nouvelle version (ajout dans une liste = installé chez tout le monde à la mise à jour), et
# l'utilisateur peut en désinstaller sans retirer SNJ OS.
list_pkgs() {
	grep -hv '^\s*#' "$@" | sed 's/#.*//; s/^\s*//; s/\s*$//' | grep -v '^$' \
		| grep -Ev '^(calamares|live-)' | sort -u
}
RECOMMENDS=$(list_pkgs "$SRC"/config/package-lists/*.list.chroot "$INC/usr/share/snj/gaming.list" \
	| paste -sd, | sed 's/,/, /g')

cat > "$PKG/DEBIAN/control" <<EOF
Package: snj-os
Version: $VER
Architecture: all
Maintainer: snj-projet <snj-projet@users.noreply.github.com>
Section: misc
Priority: optional
Depends: python3, python3-pyqt6, pkexec, flatpak, apt, systemd, curl, gpg
Recommends: $RECOMMENDS
Homepage: https://github.com/snj-projet/snj-os
Description: SNJ OS - thème, SNJ Setup, réglages et mises à jour
 Tout ce que SNJ OS ajoute à Debian 13 : thème Nothing, SNJ Setup, Lagon,
 réglages d'optimisation, scripts d'installation (jeu, pilotes, cyber).
 Les mises à jour de ce paquet sont proposées par la notification SNJ OS.
EOF

# Réglages dans /etc : si l'utilisateur les a modifiés, sa version est gardée
(cd "$PKG" && find etc -type f | sed 's|^|/|' | sort) > "$PKG/DEBIAN/conffiles"
[ -s "$PKG/DEBIAN/conffiles" ] || rm -f "$PKG/DEBIAN/conffiles"

install -m 755 "$SRC/packaging/postinst" "$PKG/DEBIAN/postinst"
install -m 755 "$SRC/packaging/postrm" "$PKG/DEBIAN/postrm"
sed -i 's/\r$//' "$PKG/DEBIAN/postinst" "$PKG/DEBIAN/postrm"

mkdir -p "$OUT"
DEB="$OUT/snj-os_${VER}_all.deb"
dpkg-deb --root-owner-group -Zxz --build "$PKG" "$DEB" >/dev/null
echo "$DEB"
