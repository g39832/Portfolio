# Repo shortcuts for the VS Code terminal (code-server). Loaded from ~/.bashrc.
# Every GitHub repo lives in ~/workspace (/config/workspace), which VS Code opens by default.

# newrepo <name> [--public]
#   Makes a new repo on GitHub (private unless --public), with a README, clones it into
#   ~/workspace and goes into it. It shows up in the Explorer and Source Control right away.
newrepo() {
  if [ -z "$1" ]; then echo "Usage: newrepo <name> [--public]"; return 1; fi
  local vis="--private"; [ "$2" = "--public" ] && vis="--public"
  cd "$HOME/workspace" || return 1
  gh repo create "$1" "$vis" --add-readme --clone && cd "$1" && echo "Ready: ~/workspace/$1 (on GitHub as g39832/$1)"
}

# sync-repos
#   Clones any GitHub repo that isn't in ~/workspace yet (made on another computer), and pulls
#   the latest for every repo that has no unsaved changes.
sync-repos() {
  cd "$HOME/workspace" || return 1
  for r in $(gh repo list g39832 --limit 200 --json name -q '.[].name'); do
    [ -d "$r/.git" ] || { gh repo clone "g39832/$r" -- -q && echo "cloned  $r"; }
  done
  for d in */.git; do
    r="${d%/.git}"
    if [ -z "$(git -C "$r" status --porcelain)" ]; then
      git -C "$r" pull -q --ff-only 2>/dev/null && echo "updated $r" || echo "skipped $r (couldn't fast-forward)"
    else
      echo "skipped $r (has unsaved changes)"
    fi
  done
}
