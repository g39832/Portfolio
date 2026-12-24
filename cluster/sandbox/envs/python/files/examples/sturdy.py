#!/usr/bin/env python3
"""sturdy.py FILE: the same job as fragile.py, but it says what's wrong and exits with a code."""
import json
import logging
import sys

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("sturdy")


def main():
    path = sys.argv[1]
    try:
        with open(path) as f:
            settings = json.load(f)
        port = settings["port"]
    except FileNotFoundError:
        log.error("no settings file at %s", path)
        return 2
    except json.JSONDecodeError as e:
        log.error("%s isn't valid JSON: %s", path, e)
        return 3
    except KeyError as e:
        log.error("%s has no %s setting", path, e)
        return 4
    log.info("settings loaded from %s", path)
    print("port:", port)
    return 0


sys.exit(main())
