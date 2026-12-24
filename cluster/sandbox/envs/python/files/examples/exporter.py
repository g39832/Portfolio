#!/usr/bin/env python3
"""exporter.py: a tiny web service with the two pages every service needs in production.

/healthz  Kubernetes asks this: are you alive?
/metrics  Prometheus reads this: numbers over time
"""
import os
import shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8195"))
requests_total = 0


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global requests_total
        requests_total += 1
        if self.path == "/healthz":
            self.reply(200, "ok\n")
        elif self.path == "/metrics":
            free = shutil.disk_usage("/").free
            self.reply(200, f"# TYPE demo_requests_total counter\ndemo_requests_total {requests_total}\n"
                            f"# TYPE demo_disk_free_bytes gauge\ndemo_disk_free_bytes {free}\n")
        else:
            self.reply(404, "not found\n")

    def reply(self, status, text):
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print(f"listening on :{PORT}", flush=True)
    ThreadingHTTPServer(("", PORT), Handler).serve_forever()
