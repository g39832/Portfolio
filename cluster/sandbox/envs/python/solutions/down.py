#!/usr/bin/env python3
# down.py should print the names of the services that are down, one per line.
services = [
    {"name": "web", "up": True},
    {"name": "blog", "up": False},
    {"name": "jellyfin", "up": True},
    {"name": "backup", "up": False},
]

for s in services:
    if not s["up"]:
        print(s["name"])
