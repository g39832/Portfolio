import json
import sys

bad = set()
for p in json.load(sys.stdin)["items"]:
    for c in p["spec"]["containers"]:
        tag = c["image"].rsplit("/", 1)[-1].partition(":")[2]
        if tag in ("", "latest"):
            bad.add(c["image"])
print("\n".join(sorted(bad)))
sys.exit(1 if bad else 0)
