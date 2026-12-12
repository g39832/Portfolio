# Minecraft: The Trail

Forge 1.20.1 modpack server for up to ~5 friends, on the mini PC (`k8s/63-minecraft.yaml`).

| What | Where |
|---|---|
| Join from home / Tailscale | `192.168.1.39` or `100.65.25.77` |
| Join from friends' houses | `cheerleader-options.tun.ply.gg` (playit.gg free tunnel) |
| Server files | mini PC `/opt/minecraft/data` (world in `world/`) |
| Backups | B2 `minecraft` folder, nightly 5:50am, `bash ~/Portfolio/cluster/backup/restore.sh minecraft` |
| Memory | 6 GB Java heap, 8 GB hard limit |

## Players

Everyone installs **The Trail** zip in the CurseForge app (Create Custom Profile → Import → the zip), then
Multiplayer → Add Server → the address. The client and server must use the same zip version.

The server is whitelist-only. Add someone (their exact Java username):

```sh
ssh grayson@192.168.1.39
kubectl -n minecraft exec deploy/minecraft -- rcon-cli whitelist add NAME
kubectl -n minecraft exec deploy/minecraft -- rcon-cli op NAME        # admin, optional
```

## Everyday

```sh
kubectl -n minecraft logs -f deploy/minecraft                 # watch the server
kubectl -n minecraft exec -it deploy/minecraft -- rcon-cli     # console (type commands, Ctrl+D to leave)
kubectl -n minecraft rollout restart deploy/minecraft          # restart (saves first)
kubectl -n minecraft scale deploy/minecraft --replicas=0       # turn off (frees ~7 GB RAM); --replicas=1 to turn on
```

## Pre-generating the world (Chunky)

Making new land is the slowest thing on the Ryzen 3, so the area around spawn is generated ahead of time.
Chunky is a server-only mod (`/opt/minecraft/data/mods/Chunky-*.jar`, players don't need it).

```sh
kubectl -n minecraft exec deploy/minecraft -- rcon-cli chunky radius 2000
kubectl -n minecraft exec deploy/minecraft -- rcon-cli chunky start
kubectl -n minecraft exec deploy/minecraft -- rcon-cli chunky progress
kubectl -n minecraft exec deploy/minecraft -- rcon-cli chunky pause      # / chunky continue
```

## Updating the pack

1. Put the new zip in Downloads and ask Claude, or by hand: download the mods listed in `manifest.json`,
   leave out client-only mods (Embeddium, Better FPS Render Distance, Simply Tooltips), keep Chunky.
2. Scale to 0, swap `/opt/minecraft/data/mods` and `config`, scale to 1.
3. Back up first (`kubectl -n minecraft create job --from=cronjob/offsite-backup backup-now`).

## playit.gg (friends outside the house)

A free tunnel: friends get one fixed address, nothing is opened on the Orbi and the home IP stays hidden.
The agent runs in the cluster (`k8s/64-playit.yaml`) with its secret in Secret `minecraft/playit`.
The tunnel's origin in the playit.gg dashboard (tunnel "Minecraft Java", agent "minipc-minecraft") is
`192.168.1.39:25565`; the default `127.0.0.1` does NOT work from the agent pod. Free plan: random public
port 64944 behind the name (Minecraft finds it through DNS). New key: `ssh -t grayson@192.168.1.39 /opt/minecraft/playit-setup.sh`.
