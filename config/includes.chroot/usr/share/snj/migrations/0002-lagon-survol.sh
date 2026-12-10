#!/bin/sh
# Lagon 0.23.1 corrigé (2) : sous KDE, la carte ouverte ne se refermait plus quand la souris partait.
# Même numéro de version : on réinstalle celui livré avec SNJ OS, seulement si c'est bien la 0.23.1
# qui est installée (une version plus récente venue de GitHub est gardée).
set -e
DEB=/usr/local/share/snj/lagon/Lagon_0.23.1_amd64.deb
v=$(dpkg-query -W -f='${Version}' lagon 2>/dev/null || true)
if [ "$v" = "0.23.1" ] && [ -f "$DEB" ]; then
	dpkg -i "$DEB"
	echo "Lagon corrigé : il sera à jour au prochain lancement (ou à la prochaine session)."
else
	echo "Lagon ${v:-absent} : rien à faire."
fi
