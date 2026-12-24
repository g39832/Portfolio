#!/usr/bin/env python3
"""fragile.py FILE: prints the port from a JSON settings file. Falls over at the first problem."""
import json
import sys

with open(sys.argv[1]) as f:
    settings = json.load(f)
print("port:", settings["port"])
