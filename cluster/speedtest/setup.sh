#!/usr/bin/env bash
# One-time: makes Speedtest Tracker's Secret (app key + admin password). Safe to run again;
# an existing Secret is kept. On the Pi 5:  bash ~/Portfolio/cluster/speedtest/setup.sh
set -euo pipefail
kubectl create namespace speedtest --dry-run=client -o yaml | kubectl apply -f - >/dev/null
if ! kubectl -n speedtest get secret speedtest >/dev/null 2>&1; then
  kubectl -n speedtest create secret generic speedtest \
    --from-literal=APP_KEY="base64:$(head -c 32 /dev/urandom | base64)" \
    --from-literal=ADMIN_PASSWORD="$(head -c 18 /dev/urandom | base64 | tr -d '/+=')" >/dev/null
  echo "Made the speedtest secret."
fi
echo "Admin password: kubectl -n speedtest get secret speedtest -o jsonpath='{.data.ADMIN_PASSWORD}' | base64 -d; echo"
