#!/bin/bash
# Put Trail Watch up or update it after changing app.py / index.html. Run on the mini PC (or anywhere with kubectl).
#   bash ~/Portfolio/cluster/minecraft/watch/deploy.sh
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
k8s="$here/../../k8s"

# Where the play-time history is kept (only on the mini PC itself).
if [ -d /opt/minecraft ] && [ ! -d /opt/minecraft/watch ]; then
  sudo mkdir -p /opt/minecraft/watch && sudo chown 1000:1000 /opt/minecraft/watch
fi

kubectl -n minecraft create configmap minecraft-watch-files \
  --from-file=app.py="$here/app.py" --from-file=index.html="$here/index.html" \
  --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f "$k8s/65-minecraft-watch.yaml"
kubectl apply -f "$k8s/45-homepage.yaml"
kubectl -n minecraft rollout restart deploy/minecraft-watch
kubectl -n homepage rollout restart deploy/homepage
kubectl -n minecraft rollout status deploy/minecraft-watch --timeout=120s
echo "Trail Watch: http://100.65.25.77:30565"
