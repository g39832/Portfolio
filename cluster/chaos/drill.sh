#!/usr/bin/env bash
# Chaos drill: take one Raspberry Pi out of the cluster on purpose and watch everything carry on.
#   bash ~/Portfolio/cluster/chaos/drill.sh pi2          (or raspberrypi)
# It never touches the mini PC (control plane + the site's data). Steps, each waiting for Enter so
# you can film it:
#   1. show the cluster and start a 1-request-per-second check of graysoncodes.org
#   2. drain the node (pods move off it, like a real failure but polite), or you pull its plug
#   3. watch pods reschedule and the site keep answering; Grafana/Discord show the alert
#   4. uncordon it and watch it come back
set -euo pipefail
NODE="${1:-}"
case "$NODE" in
  pi2|raspberrypi) ;;
  *) echo "Usage: $0 pi2|raspberrypi   (the mini PC is never drilled: it is the control plane)"; exit 1 ;;
esac
pause() { read -rp $'\n▶ '"$1"' (Enter) '; }
LOG="$(mktemp)"; PROBE=""
cleanup() {
  [ -n "$PROBE" ] && kill "$PROBE" 2>/dev/null || true
  if kubectl get node "$NODE" -o jsonpath='{.spec.unschedulable}' 2>/dev/null | grep -q true; then
    echo; echo "Putting $NODE back into service (uncordon)..."; kubectl uncordon "$NODE"
  fi
  ok=$(grep -c ' 200$' "$LOG" || true); all=$(wc -l < "$LOG")
  echo; echo "Site check during the drill: $ok of $all requests answered 200."
  rm -f "$LOG"
}
trap cleanup EXIT

kubectl get nodes -o wide
echo; echo "Pods on $NODE now:"; kubectl get pods -A --field-selector spec.nodeName="$NODE" --no-headers | awk '{print "  "$1"/"$2"  "$4}'
pause "Start the site check (1 request a second to https://graysoncodes.org)"
( while true; do printf '%s %s\n' "$(date +%T)" "$(curl -s -o /dev/null -m 5 -w '%{http_code}' https://graysoncodes.org/)" >> "$LOG"; sleep 1; done ) &
PROBE=$!
echo "Running. Watch it any time in another terminal:  tail -f $LOG"

pause "Drain $NODE (or pull its power now for the real thing, then press Enter)"
kubectl drain "$NODE" --ignore-daemonsets --delete-emptydir-data --timeout=180s || echo "(drain finished with warnings, carrying on)"
echo; echo "Watching pods move. Press Ctrl+C in a minute when it settles... (the drill keeps going after)"
timeout 90 kubectl get pods -A -o wide --watch-only 2>/dev/null | grep -v Completed || true
echo; tail -5 "$LOG"
pause "Bring $NODE back (uncordon; plug it back in first if you pulled it)"
kubectl uncordon "$NODE"
kubectl wait --for=condition=Ready node/"$NODE" --timeout=300s
kubectl get nodes
