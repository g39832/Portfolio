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
  forgejo) NS=forgejo ;;
  code-server) NS=code ;;
  speedtest) NS=speedtest ;;
  minecraft) NS=minecraft ;;
  minipc-docker) NS=cluster-backup ;;
  library) NS=cluster-backup ;;
  arcade) NS=cluster-backup ;;
  course|campus) NS=cluster-backup ;;
  *) echo "Usage: bash $0 ledger|blog|cluster|grafana|portainer|crowdsec|pihole-pi2|pihole-pi5|jellyfin|minipc-docker|forgejo|code-server|speedtest|minecraft|library|arcade|course|campus [snapshot-id]"; exit 1 ;;
esac
# The B2 settings come from the namespace's secret; restic runs right here in Docker, so the
# download goes straight from B2 to this Pi (no streaming through the cluster over Wi-Fi).
ENVF=$(umask 077; mktemp)
trap 'rm -f "$ENVF"' EXIT
kubectl -n "$NS" get secret offsite-backup -o json | python3 -c '
import base64, json, sys
app = sys.argv[1]
for k, v in json.load(sys.stdin)["data"].items():
    v = base64.b64decode(v).decode()
    if k == "RESTIC_REPOSITORY" and app not in ("ledger", "blog", "cluster"):
        v = v.rsplit(":", 1)[0] + ":" + app      # this app has its own folder in the bucket
    print(f"{k}={v}")' "$APP" > "$ENVF"
OUT="$HOME/restores/$APP-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$OUT"
restic() { docker run --rm --env-file "$ENVF" -e HOME=/tmp -v "$OUT:/out" restic/restic:0.19.1 "$@"; }

echo "Copies of $APP in B2:"
restic snapshots --host "$APP" --compact
echo
echo "Downloading $SNAP..."
restic restore "$SNAP" --host "$APP" --target /out/tmp
# restic writes as root inside Docker: hand the files to you, and drop the wrapper folders.
docker run --rm -v "$OUT:/out" --entrypoint sh restic/restic:0.19.1 -c   "cp -a /out/tmp/snapshot/data/. /out/ && rm -rf /out/tmp && chown -R $(id -u):$(id -g) /out"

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
