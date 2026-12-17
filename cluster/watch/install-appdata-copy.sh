#!/bin/bash
# On the mini PC: sudo bash install-appdata-copy.sh [discord-webhook-url]
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
command -v rsync >/dev/null || apt-get install -y rsync
install -m 755 "$HERE/appdata-copy.sh" /usr/local/sbin/appdata-copy
mkdir -p /etc/minipc-watch; chmod 700 /etc/minipc-watch
[ -n "${1:-}" ] && { printf '%s' "$1" > /etc/minipc-watch/discord-url; chmod 600 /etc/minipc-watch/discord-url; }
cat > /etc/systemd/system/appdata-copy.service <<'U'
[Unit]
Description=Nightly copy of app data to the second SSD
RequiresMountsFor=/mnt/ssd2
[Service]
Type=oneshot
Nice=10
IOSchedulingClass=idle
ExecStart=/usr/local/sbin/appdata-copy
U
cat > /etc/systemd/system/appdata-copy.timer <<'U'
[Unit]
Description=App data copy at 3:30
[Timer]
OnCalendar=*-*-* 03:30
Persistent=true
[Install]
WantedBy=timers.target
U
systemctl daemon-reload; systemctl enable --now appdata-copy.timer
systemctl list-timers appdata-copy.timer --no-pager | sed -n 2p
