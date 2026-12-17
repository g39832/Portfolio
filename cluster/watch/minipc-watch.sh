#!/bin/bash
# Runs on the Pi 5 every minute (systemd timer). Tells Discord when the mini PC stops answering,
# reminds every 6 hours while it stays down, and says when it's back. The mini PC's own alerts
# (Grafana/Alertmanager) live on the mini PC, so they can't report the mini PC itself dying:
# that's how its drive failure on 2026-12-17 went unnoticed until apps were missing.
# Install: sudo bash install.sh (in this folder). Webhook URL in /etc/minipc-watch/discord-url.
HOST=${HOST:-192.168.1.39}
STATE=/var/lib/minipc-watch; mkdir -p "$STATE"
HOOK=$(cat /etc/minipc-watch/discord-url 2>/dev/null)

check() {  # the cluster's API answering (any HTTP reply, 401 is fine) AND the start page loading
  local api app
  api=$(curl -sk -m 8 -o /dev/null -w '%{http_code}' "https://$HOST:6443/readyz")
  app=$(curl -s -m 8 -o /dev/null -w '%{http_code}' "http://$HOST:30300/")
  [ "$api" != 000 ] && [ "$app" = 200 ] && return 0
  WHY="cluster API: ${api/000/no answer}, start page: ${app/000/no answer}"
  ping -c1 -W2 "$HOST" >/dev/null 2>&1 && WHY="$WHY (it still answers ping, so it's on but stuck)" || WHY="$WHY (no ping either: off or off the network)"
  return 1
}
say() { [ -n "$HOOK" ] && curl -s -m 15 -H 'Content-Type: application/json' -d "$(printf '{"content":"%s"}' "$1")" "$HOOK" >/dev/null; echo "$1"; }

fails=$(cat "$STATE/fails" 2>/dev/null || echo 0)
now=$(date +%s)
if check; then
  if [ -f "$STATE/down-since" ]; then
    mins=$(( (now - $(cat "$STATE/down-since")) / 60 ))
    say ":white_check_mark: Mini PC is back (down about $mins minutes)."
    rm -f "$STATE/down-since" "$STATE/last-told"
  fi
  echo 0 > "$STATE/fails"; exit 0
fi
fails=$((fails + 1)); echo "$fails" > "$STATE/fails"
[ "$fails" -lt 3 ] && exit 0                      # three misses in a row (3 minutes) before telling anyone
[ -f "$STATE/down-since" ] || echo $((now - 180)) > "$STATE/down-since"
last=$(cat "$STATE/last-told" 2>/dev/null || echo 0)
if [ $((now - last)) -ge 21600 ]; then            # first alert, then every 6 hours
  hrs=$(( (now - $(cat "$STATE/down-since")) / 3600 ))
  [ "$last" = 0 ] && say ":rotating_light: Mini PC is DOWN: $WHY. Apps on it (dashboard, Book Scout, course...) are offline. Fix: hold its power button until off, then press it again." \
                  || say ":rotating_light: Mini PC still down (about $hrs h): $WHY."
  echo "$now" > "$STATE/last-told"
fi
