#!/bin/sh
# Système plus léger : Samba, Tor, OpenVPN, Podman, smartd et CUPS ne démarrent plus d'office
# (ils restent installés ; l'impression démarre à la première impression).
# Une seule fois : si quelqu'un les réactive ensuite, on n'y touche plus.
set -e
/usr/local/lib/snj/snj-quiet-services
