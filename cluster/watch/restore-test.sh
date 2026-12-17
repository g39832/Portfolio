#!/bin/bash
# Monthly restore test (Pi 5): restores the newest backup of one app from B2 into a temporary
# folder, checks every SQLite database in it opens and passes integrity_check, posts the result
# to Discord, then deletes the folder. A different app each month; `restore-test <app>` runs one now.
# Needs /etc/restore-test/env (B2_ACCOUNT_ID, B2_ACCOUNT_KEY, RESTIC_PASSWORD, B2_BUCKET) and
# /etc/minipc-watch/discord-url. Small downloads only (one app a month) so B2 stays free.
set -uo pipefail
. /etc/restore-test/env
HOOK=$(cat /etc/minipc-watch/discord-url 2>/dev/null)
APPS=(library ledger blog grafana pihole-pi2 pihole-pi5 crowdsec portainer minipc-docker kuma jellyfin cluster)
APP=${1:-${APPS[$(( (10#$(date +%m) - 1) % ${#APPS[@]} ))]}}
say() { [ -n "$HOOK" ] && curl -s -m 15 -H 'Content-Type: application/json' -d "$(printf '{"content":"%s"}' "$1")" "$HOOK" >/dev/null; echo "$1"; }
T=$(mktemp -d /var/tmp/restore-test.XXXX); trap 'rm -rf "$T"' EXIT
out=$(docker run --rm -e B2_ACCOUNT_ID -e B2_ACCOUNT_KEY -e RESTIC_PASSWORD -v "$T:/restore" \
      restic/restic:0.19.1 -r "b2:$B2_BUCKET:$APP" restore latest --target /restore 2>&1)
if [ $? -ne 0 ]; then say ":x: Restore test FAILED for **$APP**: $(echo "$out" | tail -1 | tr -d '"\\' | cut -c1-200)"; exit 1; fi
files=$(find "$T" -type f | wc -l); size=$(du -sh "$T" | cut -f1)
report=$(python3 - "$T" <<'PY'
import sqlite3, sys, os
good = bad = 0; why = []
for root, _, names in os.walk(sys.argv[1]):
    for n in names:
        p = os.path.join(root, n)
        try:
            with open(p, "rb") as f:
                if f.read(16) != b"SQLite format 3\x00": continue
            r = sqlite3.connect(f"file:{p}?mode=ro", uri=True).execute("pragma integrity_check").fetchone()[0]
        except Exception as e:
            r = str(e)
        if r == "ok": good += 1
        else: bad += 1; why.append(n + ": " + str(r)[:60])
print(good, bad, "; ".join(why)[:300])
PY
)
read -r good bad why <<<"$report"
if [ "$files" -eq 0 ] || [ "${bad:-0}" -gt 0 ]; then
  say ":x: Restore test for **$APP**: $files files ($size), databases ok $good, broken $bad. $why"; exit 1
fi
say ":white_check_mark: Monthly restore test: **$APP** backup restored from B2 ($files files, $size), $good database(s) pass integrity check."
