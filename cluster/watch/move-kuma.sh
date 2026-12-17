#!/bin/bash
# Move Uptime Kuma (plain Docker) from the mini PC to the Pi 5, so the status page and its Discord
# alerts keep working while the mini PC is down. Run from Grayson's PC (Git Bash) after the mini PC
# is back:  bash cluster/watch/move-kuma.sh
set -euo pipefail
MINI=grayson@100.65.25.77; PI=grayson@100.120.223.33
IMG=louislam/uptime-kuma:1.23.17
echo "== stop Kuma on the mini PC (kept, not deleted, and won't start again by itself)"
ssh $MINI 'docker stop uptime-kuma >/dev/null && docker update --restart=no uptime-kuma >/dev/null && echo stopped'
echo "== copy its data to the Pi 5"
ssh $PI 'sudo mkdir -p /opt/uptime-kuma/data && [ -z "$(sudo ls -A /opt/uptime-kuma/data)" ] || sudo mv /opt/uptime-kuma/data /opt/uptime-kuma/data.old-$(date +%s); sudo mkdir -p /opt/uptime-kuma/data'
ssh $MINI 'sudo tar -C /opt/uptime-kuma/data -cf - .' | ssh $PI 'sudo tar -C /opt/uptime-kuma/data -xf -'
echo "== start it on the Pi 5"
ssh $PI "docker pull -q $IMG >/dev/null; docker rm -f uptime-kuma >/dev/null 2>&1 || true
  docker run -d --name uptime-kuma --restart unless-stopped -p 3001:3001 -v /opt/uptime-kuma/data:/app/data $IMG >/dev/null
  for i in \$(seq 1 30); do curl -s -o /dev/null -m 3 http://127.0.0.1:3001 && break; sleep 3; done; curl -s -o /dev/null -w 'Kuma on Pi 5: HTTP %{http_code}\n' http://127.0.0.1:3001"
echo "Open http://100.120.223.33:3001 and check monitors that pointed at 'localhost' or 127.0.0.1 (they meant the mini PC; change them to 192.168.1.39)."
