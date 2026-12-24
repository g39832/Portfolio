#!/usr/bin/env python3
"""inventory.py: JSON in, YAML out. Groups services by the machine they run on."""
import json

import yaml

with open("data/services.json") as f:
    services = json.load(f)["services"]

nodes = {}
for s in services:
    nodes.setdefault(s["node"], []).append(s["name"])

print(yaml.safe_dump({"nodes": nodes}), end="")
