#!/bin/bash
# solve.sh repo|image|stack: puts the worked example in ~/checker, as far as that step needs (for test-labs.py).
set -e
cd "$HOME/checker"
cp -r "$SANDBOX/envs/projects/solutions/checker/." .
git init -q 2>/dev/null; git add -A; git commit -qm "Worked example" || true
case "$1" in
  image) docker build -q -t checker:1 . ;;
  stack) docker compose up -d --build --quiet-pull 2>&1 | tail -2 ;;
esac
