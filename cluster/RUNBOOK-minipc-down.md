# When the mini PC goes down

The mini PC (192.168.1.39, Tailscale 100.65.25.77) runs the k3s server and most apps, so when it
dies the dashboard, Book Scout, the course, Minecraft, Campaign Ledger and Grafana all go with it.
The Pi 5 (192.168.1.35 / 100.120.223.33) and pi2 keep running. Written after the 2026-12-17
outage, when the mini PC's NVMe drive dropped out at 11:54 and Linux put the root drive into
read-only mode.

## 1. Is it really down, and how?

You'll normally hear first from Discord: the Pi 5 checks every minute (`minipc-watch`) and posts
"Mini PC is DOWN" after 3 minutes. From a PC on the tailnet:

```bash
ssh grayson@100.120.223.33 'ping -c2 192.168.1.39; ssh -o ConnectTimeout=8 grayson@192.168.1.39 "grep \" / \" /proc/mounts"'
```

| What you see | Meaning |
|---|---|
| no ping | off, or off the network: check the power and the cable |
| ping, but ssh hangs or commands give `Input/output error` | the main drive has dropped out |
| `/proc/mounts` shows `/ ... emergency_ro` or `ro,` | same: root drive read-only, nothing can load from it |

With the drive gone, only programs already in memory still work (bash, and that day also cat,
python3 and sudo). `selfheal` (below) restarts the mini PC by itself in this state once installed.

## 2. Fix: power-cycle it

Remote `sudo reboot` doesn't work when the drive is gone (the reboot program can't be loaded).
Hold the power button until it turns off, wait 10 s, press it again. The BIOS is set to power on
after power loss, so pulling the plug for 10 s also works. Apps come back by themselves in
about 5 minutes and Discord says "Mini PC is back".

## 3. Your data

- Nothing is lost while it's down: a read-only drive keeps everything as it was.
- Second SSD `/mnt/ssd2` (separate drive): books, Jellyfin media, `/mnt/ssd2/backups/restic` (local
  copy of every B2 backup) and `/mnt/ssd2/appdata/<date>` (nightly copy of all app data, 7 days).
- Off-site: Backblaze B2 bucket `gman-pi-backups`, one restic repository per app
  (`b2:gman-pi-backups:<app>`), nightly 4:30-6:00.
- **The restic password** is in the `offsite-backup` secret inside the cluster (unreachable when
  the mini PC is down) and in `~/.restic-env` on the Pi 5. Keep a copy in your password manager.
- B2 is on a $0 cap: if downloads say `download_cap_exceeded`, the free daily allowance is used up;
  it resets at midnight UTC (6pm Chicago). The backup jobs keep a restic cache between runs and
  only prune/check on Sundays, so this shouldn't happen any more.

## 4. Keep an app running on the Pi 5 meanwhile (Book Scout example)

Book Scout is plain Python, so it runs on the Pi with no cluster:

1. Copy its database and books off the mini PC. If the mini PC still answers ssh, programs already in
   memory can stream files out (`ssh minipc "sudo python3 -" < send.py | python3 recv.py`, as done
   on 2026-12-17), or take them from `/mnt/ssd2/appdata/<newest>/opt/library` after a restart, or
   restore from B2: `restic -r b2:gman-pi-backups:library restore latest --target ~/restore`.
2. On the Pi: `DB=~/bookscout-temp/data/library.db BOOKS=~/bookscout-temp/books PORT=30461 python3 app.py`
3. Point the https address at it: `sudo tailscale serve --bg http://127.0.0.1:30461`
   (back to normal: `sudo tailscale serve --bg http://127.0.0.1:30460`).
4. Moving back afterwards: `~/bookscout-voice/move-home.sh` on Grayson's PC copies notes and reading
   progress made meanwhile back to the mini PC.

Don't put `pkill -f "<words>"` inside an `ssh '...'` command: it matches and kills the ssh
command itself. Use `pgrep -f "^python3 app.py"` or a script file.

## 5. After it's back

1. Check the drive: `sudo smartctl -a /dev/nvme0n1` (install `smartmontools`) and
   `journalctl -k -b -1 | grep -i nvme` (what happened just before it died).
   Healthy drive + "controller is down" / "resetting" lines = power saving (APST) problem:
   add `nvme_core.default_ps_max_latency_us=0` to `GRUB_CMDLINE_LINUX_DEFAULT` in
   `/etc/default/grub`, `sudo update-grub`, reboot. Media errors or high wear = replace the drive.
2. `sudo k3s kubectl get pods -A | grep -v Running` and fix anything stuck.
3. Run any backup that was missed: `kubectl -n <ns> create job --from=cronjob/<name> now`.

## Self-healing and alerts (cluster/watch)

| Piece | Where | What |
|---|---|---|
| `minipc-watch` | Pi 5, every minute | Discord alert when the mini PC stops answering, every 6 h while down, "back" message |
| `selfheal` + hardware watchdog | mini PC | restarts it by itself if the root drive goes read-only, or if it freezes completely |
| `appdata-copy` | mini PC, 3:30 nightly | app data to `/mnt/ssd2/appdata/<date>`, SQLite-safe, 7 days |
| `restore-test` | Pi 5, 3rd of each month | restores one app's B2 backup, checks the databases, reports to Discord |
| Uptime Kuma | Pi 5 `:3001` | status page; on the Pi so it survives a mini PC outage |
