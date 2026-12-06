#!/usr/bin/env bash
# Makes a new Campaign Ledger DM link and puts it behind the Campaign Ledger tile on Homepage and
# the start page (:30300), so tapping the tile opens the app as the DM.
#   ssh grayson@192.168.1.35 "bash ~/Portfolio/cluster/ledger-dm-homepage.sh"
# The old DM link stops working; each DM device taps the tile once to sign in again.
# The link is a password: it lives only in the secret homepage-ledger-dm, never in git.
set -euo pipefail
url=$(kubectl -n ledger exec -i deploy/ledger -- python - <<'PY'
import json, urllib.request as u
req = u.Request("http://127.0.0.1:5050/api/dm-key", data=b"{}",
                headers={"Content-Type": "application/json"}, method="POST")
print("https://dnd.graysoncodes.org/dm-login?key=" + json.load(u.urlopen(req))["key"])
PY
)
[ -n "$url" ] || { echo "No DM link came back" >&2; exit 1; }
kubectl -n homepage create secret generic homepage-ledger-dm --from-literal=url="$url" \
  --dry-run=client -o yaml | kubectl apply -f - >/dev/null
kubectl -n homepage rollout restart deployment homepage >/dev/null
kubectl -n homepage rollout status deployment homepage --timeout=180s
echo "Done: the Campaign Ledger tile now opens the app as the DM."
