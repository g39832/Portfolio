#!/usr/bin/env python3
# services.py: a list of dictionaries, the shape almost every API and config file gives you.
services = [
    {"name": "web", "port": 30080, "up": True},
    {"name": "blog", "port": 5080, "up": False},
    {"name": "jellyfin", "port": 30096, "up": True},
]

down = 0
for s in services:
    if s["up"]:
        print(f"{s['name']} is up on port {s['port']}")
    else:
        print(f"{s['name']} is DOWN")
        down += 1

print(f"{down} of {len(services)} services down")
