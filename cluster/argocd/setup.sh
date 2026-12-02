#!/usr/bin/env bash
# Installs/updates Argo CD and the "homelab" Application. Run on the Pi 5:
#   bash ~/Portfolio/cluster/argocd/setup.sh            (prints the admin password at the end)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
kubectl apply -f "$here/../k8s/95-argocd.yaml"
echo "Waiting for Argo CD to start (first time: a few minutes)..."
for _ in $(seq 1 60); do kubectl get crd applications.argoproj.io >/dev/null 2>&1 && break; sleep 5; done
kubectl -n argocd rollout status deployment argocd-server --timeout=600s
kubectl -n argocd rollout status deployment argocd-repo-server --timeout=600s
kubectl apply -f "$here/homelab-app.yaml"
echo
echo "Argo CD: http://$(hostname -I | awk '{print $1}'):30800   (or http://100.120.223.33:30800 over Tailscale)"
if kubectl -n argocd get secret argocd-initial-admin-secret >/dev/null 2>&1; then
  echo "Login: admin / $(kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d)"
  echo "(Change it in the UI: User Info > Update Password. Then: kubectl -n argocd delete secret argocd-initial-admin-secret)"
fi
