# VS Code in the browser (code-server)

Open **https://minipc.tail359496.ts.net** (or the "VS Code" tile on the start page). In Chrome you can
install it as an app (install icon at the right of the address bar) so it gets its own window and
shortcuts like Ctrl+W work like the desktop. Plain-http fallback: http://100.65.25.77:30440. Runs on the mini PC,
deployed by Argo CD from `k8s/58-code-server.yaml`.

No password: it only opens on your Tailscale devices (PC, phone); other devices on the home Wi-Fi are refused.
`sudo` in its terminal asks for a password (on the Pi 5): `kubectl -n code get secret code-server -o jsonpath='{.data.password}' | base64 -d; echo`

## First time: connect GitHub

Open the terminal in VS Code (menu > Terminal > New Terminal) and run:

```bash
gh auth login        # GitHub.com > HTTPS > Yes (authenticate Git) > Login with a web browser
                     # it shows a code: open https://github.com/login/device and type it in
gh auth setup-git
git config --global user.name  "Your Name"
git config --global user.email "the email on your GitHub account"
```

Then get any repo and open it:

```bash
cd ~/workspace
gh repo clone g39832/Portfolio      # any repo; `gh repo list` shows them all
```

File > Open Folder > `/config/workspace/Portfolio`. Edit, then commit and push from the
Source Control panel (the branch icon) or the terminal (`git add -A && git commit -m "..." && git push`).

New project: make a folder in `~/workspace`, `git init`, then `gh repo create` to put it on GitHub.

## All your repos

Every GitHub repo is cloned into `~/workspace`, which VS Code opens by default: they're all in the
Explorer, and Source Control lists each one separately. Shortcuts in the terminal
(`bashrc-repos.sh`, loaded from `~/.bashrc`):

- `newrepo my-idea` makes a private repo on GitHub (`--public` for public), clones it into
  `~/workspace` and opens a terminal in it.
- `sync-repos` clones repos made elsewhere and pulls the latest for every repo without unsaved changes.

## Notes

- Saved on the mini PC's SSD: projects, settings, extensions and the GitHub sign-in survive restarts.
  Backed up nightly to B2 (not `node_modules`, `.venv`, caches or extensions). Push to GitHub too.
- `sudo` uses the same password. Packages installed with `sudo apt` vanish on restart; add them to
  `INSTALL_PACKAGES` in the yaml instead (separated by `|`).
- Pushing to `cluster/k8s` in the Portfolio repo deploys to the cluster through Argo CD, so you can
  run your whole homelab from this page.
