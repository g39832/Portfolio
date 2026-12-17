#!/bin/bash
# Nightly copy of the mini PC's app data onto its second SSD (/mnt/ssd2/appdata/<date>), so a dead
# main drive (as on 2026-12-17) loses at most a day, and getting it back is a local copy.
# - 7 days kept; unchanged files are hard links to the day before, so extra days cost little.
# - SQLite databases are re-copied with SQLite's own backup, so they're consistent even mid-write.
# - Skipped (rebuildable or big): Prometheus/Loki metrics + logs, Jellyfin cache, the old media copy.
# Runs from a systemd timer at 3:30 (before the 4:30+ off-site backups). Install: install-appdata-copy.sh
set -uo pipefail
SSD=/mnt/ssd2; DEST=$SSD/appdata; KEEP=7
HOOK=$(cat /etc/minipc-watch/discord-url 2>/dev/null)
SRC=(/opt /var/lib/rancher/k3s/storage /var/lib/rancher/k3s/server /etc /home/grayson)
EXCL=(--exclude=/opt/media-server/media/ --exclude=/opt/media-server/cache/ --exclude=/opt/library/pylib/
      --exclude='*prometheus*/' --exclude='*loki*/' --exclude=/home/grayson/.cache/ --exclude='*.sock'
      --exclude=/var/lib/rancher/k3s/server/db/etcd-tmp/)
say() { [ -n "$HOOK" ] && curl -s -m 15 -H 'Content-Type: application/json' -d "$(printf '{"content":"%s"}' "$1")" "$HOOK" >/dev/null; echo "$1"; }

mountpoint -q "$SSD" || { say ":x: App data copy skipped: the second SSD ($SSD) isn't mounted."; exit 1; }
use=$(df --output=pcent "$SSD" | tail -1 | tr -dc 0-9)
[ "$use" -lt 90 ] || { say ":x: App data copy skipped: the second SSD is ${use}% full."; exit 1; }

today=$(date +%F); mkdir -p "$DEST"
prev=$(ls -1d "$DEST"/20??-??-?? 2>/dev/null | grep -v "$today" | tail -1)
link=(); [ -n "$prev" ] && link=(--link-dest="$prev")
rsync -aHAX --delete --relative --numeric-ids "${EXCL[@]}" "${link[@]}" "${SRC[@]}" "$DEST/$today.part/"
rc=$?
if [ $rc -ne 0 ] && [ $rc -ne 24 ]; then  # 24 = some files vanished while copying, which is normal
  say ":x: App data copy to the SSD failed (rsync code $rc)."; rm -rf "$DEST/$today.part"; exit 1
fi

# make every SQLite database consistent: fresh copy via the backup API, written to a new file
# (never into a hard-linked one, which would change older days too), stale -wal/-shm removed
bad=$(python3 - "$DEST/$today.part" <<'PY'
import os, sqlite3, sys
base = sys.argv[1]; bad = []
for root, _, names in os.walk(base):
    for n in names:
        d = os.path.join(root, n)
        if n.endswith(("-wal", "-shm", "-journal")) or os.path.islink(d): continue
        try:
            with open(d, "rb") as f:
                if f.read(16) != b"SQLite format 3\x00": continue
        except OSError: continue
        src = "/" + os.path.relpath(d, base)
        tmp = d + ".sqlite-copy"
        try:
            s = sqlite3.connect(f"file:{src}?mode=ro", uri=True, timeout=30); t = sqlite3.connect(tmp)
            s.backup(t); t.close(); s.close()
            st = os.stat(src); os.chown(tmp, st.st_uid, st.st_gid); os.chmod(tmp, st.st_mode & 0o7777)
            os.replace(tmp, d)
            for x in ("-wal", "-shm"):
                if os.path.exists(d + x): os.remove(d + x)
        except Exception as e:
            bad.append(f"{src}: {e}"[:80])
            if os.path.exists(tmp): os.remove(tmp)
print("; ".join(bad)[:400])
PY
)
rm -rf "$DEST/$today"; mv "$DEST/$today.part" "$DEST/$today"
ls -1d "$DEST"/20??-??-?? | head -n -$KEEP | xargs -r rm -rf
size=$(du -sh "$DEST/$today" | cut -f1)
[ -n "$bad" ] && say ":warning: App data copy done ($size) but some databases couldn't be copied cleanly: $bad"
echo "app data copied to $DEST/$today ($size); kept: $(ls -1d "$DEST"/20??-??-?? | wc -l) days"
