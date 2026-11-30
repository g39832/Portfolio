#!/usr/bin/env bash
# Puts monitoring on the cluster (or updates it): Prometheus, Grafana, Loki, Alloy,
# and alerts to Discord. Safe to run again. Run it on the Pi 5:
#   ssh grayson@192.168.1.35
#   cd ~/Portfolio && git pull && bash cluster/monitoring/setup.sh
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
ns=monitoring

kubectl create namespace "$ns" --dry-run=client -o yaml | kubectl apply -f -

# 1. Grafana login (made once, then kept).
if ! kubectl -n "$ns" get secret grafana-admin >/dev/null 2>&1; then
  pw="$(head -c 24 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 20)"
  kubectl -n "$ns" create secret generic grafana-admin \
    --from-literal=admin-user=grayson --from-literal=admin-password="$pw"
  echo "Made a Grafana login."
fi

# 2. Discord webhook for alerts: reuse the one CrowdSec already posts to.
if ! kubectl -n "$ns" get secret alertmanager-discord >/dev/null 2>&1; then
  url="$(kubectl -n crowdsec get secret crowdsec-discord -o jsonpath='{.data.url}' 2>/dev/null | base64 -d || true)"
  if [ -z "$url" ]; then
    read -rsp "Discord webhook URL for alerts (hidden): " url; echo
  fi
  printf '%s' "$url" > /tmp/discord-url && \
    kubectl -n "$ns" create secret generic alertmanager-discord --from-file=url=/tmp/discord-url
  rm -f /tmp/discord-url
  echo "Alerts will go to the same Discord channel as CrowdSec."
fi

# 3. The Homelab dashboard (Grafana picks up any ConfigMap labelled grafana_dashboard=1).
kubectl -n "$ns" create configmap homelab-dashboard \
  --from-file=homelab.json="$here/homelab-dashboard.json" --dry-run=client -o yaml \
  | kubectl label --local -f - grafana_dashboard=1 -o yaml | kubectl apply -f -

# 4. Everything else.
kubectl apply -f "$here/../k8s/85-monitoring.yaml"

echo "Installing the chart (first time takes a few minutes on a Pi)..."
for i in $(seq 1 90); do
  kubectl -n "$ns" get deploy monitoring-grafana >/dev/null 2>&1 && break
  sleep 5
done
kubectl -n "$ns" rollout status deploy/monitoring-grafana --timeout=600s
kubectl -n "$ns" rollout status deploy/loki --timeout=300s
kubectl -n "$ns" rollout status deploy/alloy --timeout=300s

# 5. Start page tiles.
kubectl apply -f "$here/../k8s/45-homepage.yaml"
kubectl -n homepage rollout restart deployment homepage

echo
echo "Grafana:    http://100.120.223.33:30030  (Homelab dashboard opens first)"
echo "Prometheus: http://100.120.223.33:30090"
echo "Login:      $(kubectl -n "$ns" get secret grafana-admin -o jsonpath='{.data.admin-user}' | base64 -d)" \
     "/ $(kubectl -n "$ns" get secret grafana-admin -o jsonpath='{.data.admin-password}' | base64 -d)"
echo "Save that password somewhere safe."
