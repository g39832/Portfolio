#!/bin/bash
# On the mini PC: sudo bash install-selfheal.sh
# 1) selfheal: restart by itself if the main drive drops out (root goes read-only).
# 2) systemd hardware watchdog: if the whole system freezes, the PC's watchdog chip restarts it.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
install -m 755 "$HERE/selfheal.sh" /usr/local/sbin/minipc-selfheal
cat > /etc/systemd/system/minipc-selfheal.service <<'U'
[Unit]
Description=Restart the mini PC if its main drive drops out
[Service]
ExecStart=/usr/local/sbin/minipc-selfheal
Restart=always
OOMScoreAdjust=-1000
[Install]
WantedBy=multi-user.target
U
mkdir -p /etc/systemd/system.conf.d
cat > /etc/systemd/system.conf.d/watchdog.conf <<'U'
[Manager]
RuntimeWatchdogSec=60s
RebootWatchdogSec=5min
U
systemctl daemon-reload; systemctl enable --now minipc-selfheal.service; systemctl daemon-reexec
ls /dev/watchdog* 2>/dev/null && echo "hardware watchdog present" || echo "no hardware watchdog device (selfheal still works)"
systemctl is-active minipc-selfheal
