#!/bin/bash
# Full rescan that also reads the local gamelist.xml files (descriptions + covers), which RomM's
# automatic scan skips. Run after editing a gamelist.xml:  bash ~/Portfolio/cluster/arcade/rescan.sh
set -euo pipefail
kubectl -n arcade exec -i deploy/romm -- sh -c 'cd /backend && /src/.venv/bin/python -' < "$(dirname "$0")/scan.py" 2>&1 | tail -3
