#!/usr/bin/env python3
"""checker.py: asks every service whether it's up, remembers the answers, and shows them to Prometheus.

Settings come from the environment:
  SERVICES      what to check, like "web=http://web:8000/health blog=http://blog/"
  EVERY         seconds between rounds. 0 (the default) means: one round, then stop.
  DATABASE_URL  where to keep the answers. Without it, nothing is stored.
  PORT          /health and /metrics listen here while it keeps running (default 8000).

After a single round it exits 0 if everything is up, and 1 if something is down.
"""
import os
import signal
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

latest = {}          # name -> (up, ms)
last_round = 0.0     # when the last round finished
stop = threading.Event()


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


def save(url, rows):
    """Store one round. A database that's away is a warning, not a reason to stop checking."""
    import psycopg
    try:
        with psycopg.connect(url, connect_timeout=3) as con, con.cursor() as cur:
            cur.execute("CREATE TABLE IF NOT EXISTS checks (id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, service TEXT NOT NULL,"
                        " up BOOLEAN NOT NULL, ms INTEGER NOT NULL, at TIMESTAMPTZ NOT NULL DEFAULT now())")
            cur.executemany("INSERT INTO checks (service, up, ms) VALUES (%s, %s, %s)", rows)
    except psycopg.Error as e:
        print(f"couldn't save this round: {type(e).__name__}", file=sys.stderr, flush=True)


def one_round(services):
    """Check every service once. Returns True if all of them are up."""
    global last_round
    for name, url in services.items():
        latest[name] = up, ms = check(url)
        print(f"{name:<12} {'up' if up else 'DOWN':<5} {ms} ms", flush=True)
    if os.environ.get("DATABASE_URL"):
        save(os.environ["DATABASE_URL"], [(n, up, ms) for n, (up, ms) in latest.items()])
    last_round = time.time()
    return all(up for up, _ in latest.values())


def metrics():
    lines = ["# TYPE checker_up gauge"]
    lines += [f'checker_up{{service="{n}"}} {int(up)}' for n, (up, _) in latest.items()]
    lines += ["# TYPE checker_response_ms gauge"]
    lines += [f'checker_response_ms{{service="{n}"}} {ms}' for n, (_, ms) in latest.items()]
    return "\n".join(lines) + "\n"


class Web(BaseHTTPRequestHandler):
    def do_GET(self):
        fresh = time.time() - last_round < 60 + 3 * float(os.environ.get("EVERY", "0"))
        code, body = {"/health": (200 if fresh else 503, "ok\n" if fresh else "no recent round\n"), "/metrics": (200, metrics())}.get(self.path, (404, "not found\n"))
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; version=0.0.4")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args):
        pass


def main():
    services = parse_services(os.environ.get("SERVICES", ""))
    if not services:
        sys.exit("Nothing to check. Set SERVICES, like: SERVICES='web=http://web/'")
    every = float(os.environ.get("EVERY", "0"))
    if not every:
        sys.exit(0 if one_round(services) else 1)
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    server = ThreadingHTTPServer(("", int(os.environ.get("PORT", "8000"))), Web)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    while not stop.is_set():
        one_round(services)
        stop.wait(every)


if __name__ == "__main__":
    main()
