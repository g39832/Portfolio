# Mini PC (`minipc`, 192.168.1.39, Tailscale 100.65.25.77)

Lenovo mini PC, Ryzen 3, 256 GB SSD, Ubuntu Server 26.04. Joined k3s 2026-12-01 and became the
**k3s server (control plane)** on 2026-12-02; the Pi 5 and pi2 are now agents.

- The server is reached at `https://100.65.25.77:6443` (Tailscale IP, so a DHCP change at home can't
  break the cluster). Agents have `K3S_URL` set to that in `/etc/systemd/system/k3s-agent.service.env`.
- `kubectl` still works on the Pi 5 as before: its `/etc/rancher/k3s/k3s.yaml` points here.
- Join token: `sudo cat /var/lib/rancher/k3s/server/node-token` on this machine.
- The old server state is still on the Pi 5 (k3s.service there is disabled). Never start both.
- Ubuntu 26.04 needs `kernel.apparmor_restrict_unprivileged_unconfined = 0`
  (`/etc/sysctl.d/60-k3s-apparmor.conf`), or processes inside containers can't signal each other.

## Web dashboard (Cockpit)

**https://minipc.tail359496.ts.net:10000**: log in as `grayson` with the mini PC's Linux password.
CPU/memory/disk graphs, services, logs, storage, a terminal, and **Files** (upload, download, move,
edit files anywhere on the machine). Tailscale devices only.

- Installed minimal (`apt install --no-install-recommends cockpit-ws cockpit-system cockpit-bridge
  cockpit-storaged cockpit-files`). NOT `cockpit-networkmanager`: it pulls in NetworkManager, which
  could take the Wi-Fi away from netplan/networkd.
- Listens on 127.0.0.1:9090 only (`/etc/systemd/system/cockpit.socket.d/listen.conf`); Tailscale
  serves it: `sudo tailscale serve --bg --https=10000 http://127.0.0.1:9090`.
  `/etc/cockpit/cockpit.conf` allows that origin (Origins, ProtocolHeader, AllowUnencrypted).
- Tailscale serve on this machine: :443 VS Code, :8443 ntfy, :10000 Cockpit (the only three HTTPS
  ports Tailscale serve allows).
- Proxmox would need wiping this machine (it's a whole OS), so Cockpit is the dashboard instead.

## What runs where

**In the cluster (pinned here because the SSD outlasts the Pis' SD cards):**
Campaign Ledger, blog, Portainer, CrowdSec's LAPI, and all of monitoring (Prometheus, Grafana, Loki, Alertmanager).
Jellyfin and the practice-lab sandbox stay on the Pi 5 until this machine gets more RAM.
Their saved data lives in `/var/lib/rancher/k3s/storage/` on this machine.

**Plain Docker, outside the cluster on purpose.** These keep working when the cluster is down:

| What | Address | Data |
|---|---|---|
| Pi-hole #3 (Tailscale's third DNS server) | DNS `:53`, admin `http://100.65.25.77:8082/admin` | `/opt/pihole/etc` |
| Uptime Kuma (Discord alerts) | moved to the Pi 5 (`http://100.120.223.33:3001`, `/opt/uptime-kuma/data` there) by `watch/move-kuma.sh` | |

How they were started (re-run to recreate them; the data folders are reused):

```bash
# systemd-resolved's stub listener would hold port 53, so it is off:
#   /etc/systemd/resolved.conf.d/no-stub.conf  ->  [Resolve] DNSStubListener=no
docker run -d --name pihole --restart unless-stopped \
  -p 53:53/tcp -p 53:53/udp -p 8082:80/tcp \
  -e TZ=America/Chicago -e FTLCONF_dns_listeningMode=all -e "FTLCONF_dns_upstreams=1.1.1.1;9.9.9.9" \
  -v /opt/pihole/etc:/etc/pihole pihole/pihole:2026.10.1

docker run -d --name uptime-kuma --restart unless-stopped \
  -p 3001:3001 -v /opt/uptime-kuma/data:/app/data louislam/uptime-kuma:1.23.17
```

Pi-hole settings match the other two (privacy level 2 + the allowlist in `../pihole-house-setup.sh`):
`docker exec pihole pihole-FTL --config misc.privacylevel 2`, then `docker exec pihole pihole allow <domains...>`.
Admin password: `docker exec -it pihole pihole setpassword`.

## Moving an app's data to another machine

`move-volume.sh` (run on the Pi 5) copies a local-path volume to another node and swaps the claim
over, keeping the old copy as a backup. Stop the app first:

```bash
kubectl -n ledger scale deploy ledger --replicas=0
bash ~/Portfolio/cluster/minipc/move-volume.sh ledger ledger-data minipc
# then set the app's nodeSelector to the new machine and scale it back to 1
```

Helm-managed volumes (Grafana) are special: if Helm ever reinstalls the release it deletes and
recreates them. Keep a copy before touching the monitoring HelmChart.

## Joining the cluster

`join.sh` (see the comments at the top).
