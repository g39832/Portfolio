#!/bin/bash
# Python lab: example scripts to read and run, data to work on, and a small fake API to call.
# The files live in envs/python/files/. When you add or change one, bump this number so labs that were
# seeded before get the missing files too (prep.sh compares a fingerprint of this file): files v1
set -e
cd "$HOME"
mkdir -p answers
cp -r "${SANDBOX:-/opt/sandbox}/envs/python/files/." .
chmod +x scripts/*.py examples/*.py api/*.py
printf 'Python lab. Read and run ~/examples, write your own in ~/scripts, data is in ~/data.\n' > README.txt
