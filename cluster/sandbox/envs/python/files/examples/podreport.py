#!/usr/bin/env python3
"""podreport.py: read `kubectl get pods -A -o json` from a pipe and count pods per namespace and phase."""
import json
import sys
from collections import Counter

pods = json.load(sys.stdin)["items"]
counts = Counter((p["metadata"]["namespace"], p["status"]["phase"]) for p in pods)
for (namespace, phase), n in sorted(counts.items()):
    print(f"{namespace:<20} {phase:<10} {n}")
