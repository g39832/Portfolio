#!/usr/bin/env bash
# Gets a copy of a backup back from B2 and checks it. Does NOT touch the running app.
# Run on the Pi 5:   bash ~/Portfolio/cluster/backup/restore.sh ledger      (or any app in the list below)
#                    bash ~/Portfolio/cluster/backup/restore.sh ledger <snapshot-id>
# Without an id it takes the newest. The files land in ~/restores/<app>-<date>/ on this Pi,
# and each database gets an integrity check. Copy them to your PC with (from the PC):
#   scp -r grayson@192.168.1.35:restores/<folder> .
set -euo pipefail
APP="${1:-}"; SNAP="${2:-latest}"
# app -> namespace that holds its backup secret. Apps other than ledger/blog/cluster keep their
# own folder in the bucket (REPO_NAME in 92-app-backups.yaml).
case "$APP" in
  ledger) NS=ledger ;;
  blog)   NS=graysoncodes ;;
  cluster) NS=cluster-backup ;;
  grafana) NS=monitoring ;;
  portainer) NS=portainer ;;
  crowdsec) NS=crowdsec ;;
  pihole-pi2|pihole-pi5) NS=pihole ;;
  jellyfin) NS=media ;;
  minipc-docker) NS=cluster-backup ;;
  *) echo "Usage: bash $0 ledger|blog|cluster|grafana|portainer|crowdsec|pihole-pi2|pihole-pi5|jellyfin|minipc-docker [snapshot-id]"; exit 1 ;;
esac
REPO_ENV=""
case "$APP" in ledger|blog|cluster) ;; *)
  BASE=$(kubectl -n "$NS" get secret offsite-backup -o jsonpath='{.data.RESTIC_REPOSITORY}' | base64 -d)
  REPO_ENV="{name: RESTIC_REPOSITORY, value: \"${BASE%:*}:$APP\"}, " ;;
esac
POD="restore-$APP-$(date +%H%M%S)"
OUT="$HOME/restores/$APP-$(date +%Y%m%d-%H%M%S)"

cleanup() { kubectl -n "$NS" delete pod "$POD" --wait=false >/dev/null 2>&1 || true; }
trap cleanup EXIT

kubectl -n "$NS" apply -f - >/dev/null <<EOF
apiVersion: v1
kind: Pod
metadata: {name: $POD, namespace: $NS}
spec:
  restartPolicy: Never
  nodeSelector: {kubernetes.io/hostname: raspberrypi}   # same machine as this script: the copy never crosses Wi-Fi
  containers:
    - name: restic
      image: restic/restic:0.19.1
      command: [sleep, "900"]
      envFrom: [{secretRef: {name: offsite-backup}}]
      env: [${REPO_ENV}{name: HOME, value: /tmp}]
EOF
kubectl -n "$NS" wait --for=condition=Ready "pod/$POD" --timeout=180s >/dev/null

echo "Copies of $APP in B2:"
kubectl -n "$NS" exec "$POD" -- restic snapshots --host "$APP" --compact
echo
echo "Downloading $SNAP..."
kubectl -n "$NS" exec "$POD" -- restic restore "$SNAP" --host "$APP" --target /tmp/restore
mkdir -p "$OUT"
kubectl -n "$NS" cp "$POD:/tmp/restore/snapshot/data" "$OUT" >/dev/null

echo
echo "Checking it:"
files=$(find "$OUT" -type f | wc -l); size=$(du -sh "$OUT" | cut -f1)
echo "  $files files, $size, in $OUT"
ok=1
while IFS= read -r db; do
  # Only real SQLite files (Portainer's portainer.db is BoltDB, kept as a plain file).
  if [ "$(head -c 15 "$db")" != "SQLite format 3" ]; then echo "  ${db#"$OUT"/}: not SQLite, kept as a plain file"; continue; fi
  r="$(python3 -c 'import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute("PRAGMA integrity_check").fetchone()[0])' "$db" 2>&1)"
  t="$(python3 -c 'import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute("select count(*) from sqlite_master where type=\"table\"").fetchone()[0])' "$db" 2>&1)"
  echo "  ${db#"$OUT"/}: integrity $r, $t tables"
  [ "$r" = "ok" ] || ok=0
done < <(find "$OUT" -type f \( -name '*.sqlite3' -o -name '*.sqlite' -o -name '*.db' \))
echo
if [ "$ok" = 1 ] && [ "$files" -gt 0 ]; then echo "Restore test PASSED."; else echo "Restore test FAILED. Paste this output to Claude."; exit 1; fi
