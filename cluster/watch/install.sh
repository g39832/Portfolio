#!/bin/bash
# sudo bash install.sh [discord-webhook-url]   (on the Pi 5)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
install -m 755 "$HERE/minipc-watch.sh" /usr/local/bin/minipc-watch
mkdir -p /etc/minipc-watch; chmod 700 /etc/minipc-watch
[ -n "${1:-}" ] && { printf '%s' "$1" > /etc/minipc-watch/discord-url; chmod 600 /etc/minipc-watch/discord-url; }
cat > /etc/systemd/system/minipc-watch.service <<'U'
[Unit]
Description=Tell Discord when the mini PC stops answering
[Service]
Type=oneshot
ExecStart=/usr/local/bin/minipc-watch
U
cat > /etc/systemd/system/minipc-watch.timer <<'U'
[Unit]
Description=Check the mini PC every minute
[Timer]
OnBootSec=2min
OnUnitActiveSec=1min
[Install]
WantedBy=timers.target
U
systemctl daemon-reload; systemctl enable --now minipc-watch.timer
echo "minipc-watch installed; status: systemctl list-timers minipc-watch.timer"
