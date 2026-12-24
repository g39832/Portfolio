#!/usr/bin/env python3
"""checker.py: asks every service whether it's up, and prints the answers.

Settings come from the environment:
  SERVICES   what to check, like "web=http://web:8000/health blog=http://blog/"
  EVERY      seconds between rounds. 0 (the default) means: one round, then stop.

After a single round it exits 0 if everything is up, and 1 if something is down.
"""
import os
import sys
import time
import urllib.error
import urllib.request


def parse_services(text):
    """'web=http://web/ blog=http://blog/' -> {'web': 'http://web/', 'blog': 'http://blog/'}"""
    return dict(item.split("=", 1) for item in text.split())


def check(url, timeout=3):
    """Ask once. Returns (up, milliseconds)."""
    start = time.monotonic()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as reply:
            up = reply.status < 400
    except (urllib.error.URLError, OSError, ValueError):
        up = False
    return up, round((time.monotonic() - start) * 1000)


def one_round(services):
    """Check every service once. Returns True if all of them are up."""
    all_up = True
    for name, url in services.items():
        up, ms = check(url)
        print(f"{name:<12} {'up' if up else 'DOWN':<5} {ms} ms", flush=True)
        all_up = all_up and up
    return all_up


def main():
    services = parse_services(os.environ.get("SERVICES", ""))
    if not services:
        sys.exit("Nothing to check. Set SERVICES, like: SERVICES='web=http://web/'")
    every = float(os.environ.get("EVERY", "0"))
    while True:
        all_up = one_round(services)
        if not every:
            sys.exit(0 if all_up else 1)
        time.sleep(every)


if __name__ == "__main__":
    main()
