#!/bin/bash
# Projects lab: a small working program, ~/checker, and nothing else. The learner builds the rest.
# When you add or change a file in envs/projects/files/, bump this number (see envs/sql/seed.sh): files v1
set -e
cd "$HOME"
src="${SANDBOX:-/opt/sandbox}/envs/projects/files"
[ -d checker ] || { cp -r "$src/checker" checker; mv checker/dot-env checker/.env; }
git config --global init.defaultBranch main
git config --global user.name >/dev/null || git config --global user.name "Learner"
git config --global user.email >/dev/null || git config --global user.email "learner@example.com"
printf 'Projects lab. Your app is in ~/checker. The goals are in the course, under Projects. No recipe this time.\n' > README.txt
