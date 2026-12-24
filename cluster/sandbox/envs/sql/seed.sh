#!/bin/bash
# SQL lab: a small homelab database to ask questions of, plus room for your own queries and scripts.
# The files live in envs/sql/files/. When you add or change one, bump this number so labs that were
# seeded before get the missing files too (prep.sh compares a fingerprint of this file): files v1
set -e
cd "$HOME"
mkdir -p answers queries scripts
cp -r "${SANDBOX:-/opt/sandbox}/envs/sql/files/." .
chmod +x bin/*
[ -f data/homelab.db ] || sqlite3 data/homelab.db < data/homelab.sql
printf 'SQL lab. Ask the database something: db "SELECT * FROM services". Save queries in ~/queries. Broke the data? db-reset\n' > README.txt
