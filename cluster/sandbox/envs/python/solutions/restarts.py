import json
import sys

rows = []
for p in json.load(sys.stdin)["items"]:
    n = sum(c["restartCount"] for c in p["status"].get("containerStatuses", []))
    if n:
        rows.append((n, f"{p['metadata']['namespace']}/{p['metadata']['name']}"))
for n, name in sorted(rows, reverse=True):
    print(n, name)
