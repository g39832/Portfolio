#!/bin/bash
# On the Pi 5: sudo bash install-restore-test.sh /path/to/env-file
# The env file holds export B2_ACCOUNT_ID=... B2_ACCOUNT_KEY=... RESTIC_PASSWORD=... (and B2_BUCKET=...).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
install -m 755 "$HERE/restore-test.sh" /usr/local/bin/restore-test
mkdir -p /etc/restore-test; chmod 700 /etc/restore-test
[ -n "${1:-}" ] && { install -m 600 "$1" /etc/restore-test/env; }
cat > /etc/systemd/system/restore-test.service <<'U'
[Unit]
Description=Monthly test that a backup really restores
After=network-online.target docker.service
[Service]
Type=oneshot
ExecStart=/usr/local/bin/restore-test
U
cat > /etc/systemd/system/restore-test.timer <<'U'
[Unit]
Description=Restore test on the 3rd of each month
[Timer]
OnCalendar=*-*-03 14:00
Persistent=true
[Install]
WantedBy=timers.target
U
systemctl daemon-reload; systemctl enable --now restore-test.timer
systemctl list-timers restore-test.timer --no-pager | sed -n 2p
