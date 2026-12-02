#!/usr/bin/env bash
# One-time: creates the "grayson" admin account in Forgejo with a random password (kept in the
# forgejo-admin Secret) and an API token the mirror script uses. Safe to run again. On the Pi 5:
#   bash ~/Portfolio/cluster/forgejo/setup.sh
set -euo pipefail
NS=forgejo
kubectl -n $NS rollout status deploy/forgejo --timeout=300s >/dev/null
fj() { kubectl -n $NS exec deploy/forgejo -- forgejo "$@"; }

if ! kubectl -n $NS get secret forgejo-admin >/dev/null 2>&1; then
  PW=$(head -c 18 /dev/urandom | base64 | tr -d '/+=')
  fj admin user create --admin --username grayson --email grayson@homelab.local --password "$PW" --must-change-password=false >/dev/null
  TOKEN=$(fj admin user generate-access-token --username grayson --token-name mirror-script --scopes write:repository,read:user --raw)
  kubectl -n $NS create secret generic forgejo-admin --from-literal=password="$PW" --from-literal=api-token="$TOKEN" >/dev/null
  echo "Created the grayson account."
else
  echo "The grayson account already exists."
fi
echo "Sign in at http://100.65.25.77:30330 as grayson. Password:"
echo "  kubectl -n forgejo get secret forgejo-admin -o jsonpath='{.data.password}' | base64 -d; echo"
