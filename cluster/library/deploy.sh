#!/bin/bash
# Put Book Scout up or update it after changing app.py / index.html / reader.html.
# Run on the mini PC (or anywhere with kubectl):   bash ~/Portfolio/cluster/library/deploy.sh
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
k8s="$here/../k8s"
KUBECTL="${KUBECTL:-kubectl}"

# Folders on the mini PC: database on the system disk (backed up), books on the second SSD.
if [ -d /mnt/ssd2 ]; then
  for d in /opt/library /mnt/ssd2/books; do
    [ -d "$d" ] || { sudo mkdir -p "$d" && sudo chown 1000:1000 "$d"; }
  done
fi

$KUBECTL apply -f "$k8s/66-library.yaml"
$KUBECTL -n library create configmap library-files \
  --from-file=app.py="$here/app.py" --from-file=index.html="$here/index.html" \
  --from-file=reader.html="$here/reader.html" --from-file=sw.js="$here/sw.js" \
  --from-file=audiobook.py="$here/audiobook.py" --from-file=accounts.py="$here/accounts.py" \
  --from-file=login.html="$here/login.html" --from-file=account.js="$here/account.js" \
  --from-file=monsters.json="$here/monsters.json" \
  --dry-run=client -o yaml > /tmp/library-files.yaml
# replace, not apply: apply keeps a copy of the whole ConfigMap in an annotation, which tops out at 256 KB
$KUBECTL replace -f /tmp/library-files.yaml 2>/dev/null || $KUBECTL create -f /tmp/library-files.yaml
rm -f /tmp/library-files.yaml

# Weekly Discord summary goes to the same channel as the backup alerts (skipped if that secret is missing).
if ! $KUBECTL -n library get secret library-discord >/dev/null 2>&1; then
  url="$($KUBECTL -n crowdsec get secret crowdsec-discord -o jsonpath='{.data.url}' 2>/dev/null | base64 -d || true)"
  [ -n "$url" ] && $KUBECTL -n library create secret generic library-discord --from-literal=url="$url"
fi

$KUBECTL -n library rollout restart deploy/library
$KUBECTL -n library rollout status deploy/library --timeout=120s
echo "Book Scout: https://raspberrypi.tail359496.ts.net  (also http://100.65.25.77:30460)"
