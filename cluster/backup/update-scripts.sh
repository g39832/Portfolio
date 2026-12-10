#!/bin/sh
# Push edited snapshot.py / backup.sh to every namespace that runs off-site backups,
# without touching the secrets (setup.sh would ask for the B2 key again).
# Run on any node with kubectl:  bash ~/Portfolio/cluster/backup/update-scripts.sh
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
for ns in $(kubectl get configmap -A --no-headers 2>/dev/null | awk '$2 == "offsite-backup-scripts" {print $1}'); do
  kubectl -n "$ns" create configmap offsite-backup-scripts \
    --from-file="$HERE/snapshot.py" --from-file="$HERE/backup.sh" \
    --dry-run=client -o yaml | kubectl apply -f - >/dev/null
  echo "updated: $ns"
done
