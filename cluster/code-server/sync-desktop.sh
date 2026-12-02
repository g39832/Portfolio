#!/usr/bin/env bash
# Makes code-server match the desktop VS Code: copies settings.json and installs every extension in
# extensions.txt (from Open VSX; Microsoft-only ones aren't there: extensions-extra.txt has stand-ins
# Pyright for Pylance, clangd for C/C++, Database Client for the Postgres client).
# On the Windows PC, refresh the two files first (Git Bash, in the Portfolio repo):
#   cp "$APPDATA/Code/User/settings.json" cluster/code-server/settings.json
#   code --list-extensions > cluster/code-server/extensions.txt
# Then on the Pi 5 (after git pull):  bash ~/Portfolio/cluster/code-server/sync-desktop.sh
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
POD=$(kubectl -n code get pod -l app=code-server -o jsonpath='{.items[0].metadata.name}')
run() { kubectl -n code exec "$POD" -- s6-setuidgid abc "$@"; }

run mkdir -p /config/data/User
# Desktop settings + browser-only fixes (settings-server.json): open folders in the same tab, and no
# "leave site?" prompt, which Chrome silently cancels so Open Folder did nothing.
python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); d.update(json.load(open(sys.argv[2]))); print(json.dumps(d, indent=4))'   "$here/settings.json" "$here/settings-server.json"   | kubectl -n code exec -i "$POD" -- s6-setuidgid abc sh -c 'cat > /config/data/User/settings.json'
echo "Settings copied."

ok=0; missing=""
while read -r ext; do
  ext="${ext%$'\r'}"; [ -n "$ext" ] || continue
  if run /app/code-server/bin/code-server --extensions-dir /config/extensions --install-extension "$ext" >/dev/null 2>&1; then
    ok=$((ok+1)); echo "  + $ext"
  else
    missing="$missing $ext"; echo "  - $ext (not on Open VSX)"
  fi
done < <(cat "$here/extensions.txt" "$here/extensions-extra.txt")
# Extensions that aren't on Open VSX, packed from the desktop copies (Material Theme, Pokemon pets...)
# and kept on the SSD in /config/extra-vsix.
run sh -c 'for f in /config/extra-vsix/*.vsix; do [ -e "$f" ] && /app/code-server/bin/code-server --extensions-dir /config/extensions --install-extension "$f" >/dev/null && echo "  + $(basename "$f")"; done' || true
echo "$ok installed.${missing:+ Not available:$missing}"
echo "Reload the VS Code tab to see them."
