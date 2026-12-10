#!/bin/sh
# Lagon 0.23.1 corrigé : sans carte graphique (VirtualBox…), la barre disparaissait au premier survol.
# Même numéro de version que l'ancien : on réinstalle celui livré avec SNJ OS, seulement si c'est
# bien la 0.23.1 qui est installée (une version plus récente venue de GitHub est gardée).
set -e
DEB=/usr/local/share/snj/lagon/Lagon_0.23.1_amd64.deb
v=$(dpkg-query -W -f='${Version}' lagon 2>/dev/null || true)
if [ "$v" = "0.23.1" ] && [ -f "$DEB" ]; then
	dpkg -i "$DEB"
	echo "Lagon corrigé : il sera à jour au prochain lancement (ou à la prochaine session)."
else
	echo "Lagon ${v:-absent} : rien à faire."
fi
