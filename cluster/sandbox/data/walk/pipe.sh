#!/bin/bash
set -euo pipefail
echo "== check the script"; shellcheck scripts/check.sh
echo "== check the settings"; jq empty data/services.json
echo "== all green"
