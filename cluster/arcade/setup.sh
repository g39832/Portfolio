#!/bin/bash
# Retro Arcade first-time setup. Run on the mini PC BEFORE k8s/68-arcade.yaml is deployed:
#   bash ~/Portfolio/cluster/arcade/setup.sh
# Makes the folders and the random passwords (kept in the cluster secret "romm"). Safe to run again.
set -euo pipefail
sudo install -d -o 1000 -g 1000 /mnt/ssd2/games /mnt/ssd2/games/roms /opt/romm /opt/romm/assets /opt/romm/resources /opt/romm/redis
sudo install -d /opt/romm/postgres /opt/romm/dumps
kubectl get ns arcade >/dev/null 2>&1 || kubectl create ns arcade
kubectl -n arcade get secret romm >/dev/null 2>&1 || kubectl -n arcade create secret generic romm \
  --from-literal=db-password="$(openssl rand -hex 24)" --from-literal=auth-key="$(openssl rand -hex 32)"
echo "Arcade folders and secret are ready."
