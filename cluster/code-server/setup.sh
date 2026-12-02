#!/usr/bin/env bash
# One-time: makes the password Secret for code-server. Safe to run again; an existing password
# is kept. On the Pi 5:
#   bash ~/Portfolio/cluster/code-server/setup.sh
set -euo pipefail
kubectl create namespace code --dry-run=client -o yaml | kubectl apply -f - >/dev/null
if ! kubectl -n code get secret code-server >/dev/null 2>&1; then
  kubectl -n code create secret generic code-server \
    --from-literal=password="$(head -c 18 /dev/urandom | base64 | tr -d '/+=')" >/dev/null
  echo "Made a new password."
fi
echo "Show it with:  kubectl -n code get secret code-server -o jsonpath='{.data.password}' | base64 -d; echo"
