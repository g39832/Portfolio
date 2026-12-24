#!/usr/bin/env python3
"""getjson.py URL: ask an API for JSON, with a timeout and a few retries."""
import json
import sys
import time
import urllib.error
import urllib.request


def get_json(url, tries=4, timeout=3):
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code < 500:              # 404, 401...: asking again won't help
                raise
            problem = f"HTTP {e.code}"
        except OSError as e:              # refused, timed out, no such host
            problem = str(e)
        if attempt == tries:
            raise SystemExit(f"gave up on {url} after {tries} tries: {problem}")
        wait = 0.5 * 2 ** (attempt - 1)   # 0.5 s, 1 s, 2 s...
        print(f"try {attempt}: {problem}, waiting {wait} s", file=sys.stderr)
        time.sleep(wait)


print(json.dumps(get_json(sys.argv[1]), indent=2))
