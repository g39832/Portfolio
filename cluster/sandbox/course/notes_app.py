"""notes: the small Python web API the practice gyms ship. The Docker gym containerizes it;
the CI/CD gym (gym_labs.py) builds a pipeline for it. One copy of the app, shared by both."""

APP_PY = r'''"""notes: a small web API. Every setting comes from an environment variable."""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

MESSAGE = "hello from notes"
VERSION = os.environ.get("APP_VERSION", "dev")
GREETING = os.environ.get("GREETING", MESSAGE)
REDIS_HOST = os.environ.get("REDIS_HOST")      # set it to count visits in Redis


def hits():
    if not REDIS_HOST:
        return None
    import redis                                # only needed when Redis is in use
    return redis.Redis(host=REDIS_HOST, port=6379, socket_timeout=2).incr("hits")


def answer(path):
    if path == "/health":
        return 200, {"status": "ok"}
    if path == "/":
        return 200, {"app": "notes", "message": GREETING, "version": VERSION, "hits": hits()}
    return 404, {"error": "not found"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        code, data = answer(self.path)
        body = (json.dumps(data) + "\n").encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):         # log to stdout, where docker logs reads it
        print(f"{self.address_string()} {fmt % args}", flush=True)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"notes {VERSION} listening on port {port}", flush=True)
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
'''

TEST_PY = r'''import unittest

import app


class TestNotes(unittest.TestCase):
    def test_health(self):
        self.assertEqual(app.answer("/health"), (200, {"status": "ok"}))

    def test_home(self):
        code, data = app.answer("/")
        self.assertEqual(code, 200)
        self.assertEqual(data["app"], "notes")

    def test_missing(self):
        self.assertEqual(app.answer("/nope")[0], 404)


if __name__ == "__main__":
    unittest.main()
'''

FILES = {"app.py": APP_PY, "test_app.py": TEST_PY, "requirements.txt": "redis==5.2.1\n",
         ".gitignore": ".env\nscratch/\n__pycache__/\n*.env\n",
         ".env": "# Local secrets. Never commit this, never ship it.\nAPI_KEY=sk_live_demo_0000000000_not_real\n",
         "README.md": "# notes\n\nA small web API. `python app.py`, then `curl localhost:8000/`.\nTests: `python -m unittest`.\n"}




def make(extra=None, scratch=False):
    """Shell that writes the app into ~/gym/notes-app once and commits it (a repo, like real work)."""
    files = dict(FILES, **(extra or {}))
    lines = ["[ -f gym/notes-app/app.py ] && exit 0", "mkdir -p gym/notes-app && cd gym/notes-app"]
    for name, text in files.items():
        d = name.rsplit("/", 1)[0] if "/" in name else ""
        if d:
            lines.append(f"mkdir -p {d}")
        lines.append(f"cat > {name} <<'GYMEOF'\n{text.rstrip(chr(10))}\nGYMEOF")
        if name.endswith(".sh"):
            lines.append(f"chmod +x {name}")
    if scratch:
        lines += ["mkdir -p scratch", "head -c 30000000 /dev/zero > scratch/old-db-dump.sql"]
    lines += ["git init -q -b main . && git config user.name 'You' && git config user.email 'you@lab.local'",
              "git add -A && git commit -qm 'notes: first version'", "true"]
    return "\n".join(lines) + "\n"
