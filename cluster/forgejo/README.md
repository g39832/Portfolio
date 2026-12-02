# Forgejo (home mirrors of GitHub)

Web: http://100.65.25.77:30330 (Tailscale/LAN). Runs on the mini PC; deployed by Argo CD from
`k8s/57-forgejo.yaml`. Every repo is a private **pull mirror** of GitHub, refreshed every 8 hours.

- Sign in as `grayson`. Password (on the Pi 5):
  `kubectl -n forgejo get secret forgejo-admin -o jsonpath='{.data.password}' | base64 -d; echo`
  You can change it in Settings, but this Secret then goes stale (it's only used to show it).
- Add new repos (made on GitHub since the last run): `python3 ~/Portfolio/cluster/forgejo/mirror-github.py`
  (`--private` to include private repos; asks for a read-only GitHub token).
- Force a refresh now: open the repo > Settings > "Synchronize now".
- If GitHub is ever gone: clone from here (`git clone http://100.65.25.77:30330/grayson/<repo>.git`),
  or in the repo's Settings turn the mirror into a normal repo.
- Backups: Forgejo's database goes to B2 nightly (`restore.sh forgejo`); the repo copies don't,
  since GitHub and your PC have them too.
