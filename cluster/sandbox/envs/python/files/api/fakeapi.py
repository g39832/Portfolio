#!/usr/bin/env python3
"""fakeapi.py: a pretend API to practise on. Port 8195, or $PORT.

/health    always fine            /flaky   fails twice with 503, works the third time
/services  a list, as JSON        /slow    takes 30 seconds to answer
"""
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SERVICES = [{"name": "web", "replicas": 2, "ready": 2}, {"name": "blog", "replicas": 1, "ready": 1},
            {"name": "ledger", "replicas": 2, "ready": 1}]
flaky_calls = 0


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global flaky_calls
        if self.path == "/health":
            self.reply(200, {"status": "ok"})
        elif self.path == "/services":
            self.reply(200, SERVICES)
        elif self.path == "/flaky":
            flaky_calls += 1
            if flaky_calls % 3:
                self.reply(503, {"error": "try again"})
            else:
                self.reply(200, {"status": "ok", "calls": flaky_calls})
        elif self.path == "/slow":
            time.sleep(30)
            self.reply(200, {"status": "finally"})
        else:
            self.reply(404, {"error": "no such page"})

    def reply(self, status, data):
        body = json.dumps(data).encode()
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except OSError:
            pass            # the caller stopped waiting

    def log_message(self, *args):
        pass


ThreadingHTTPServer(("", int(os.environ.get("PORT", "8195"))), Handler).serve_forever()
