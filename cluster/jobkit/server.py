"""Job Kit: tiny server for the job-hunt page. Python standard library only.

    GET  /                 the page (index.html next to this file)
    GET  /api/state        {"apps": [...], "answers": [...]}
    POST /api/apps         save one application (new if it has no id)
    POST /api/apps/delete  {"id": ...}
    POST /api/answers      replace the whole answer list
    POST /api/practice     {"key","text","rating"}  save one interview-practice answer
    GET  /dl/dev|devops|it   the resume PDF from graysoncodes.org as a real download (good file name)
    GET  /dl/letter?type=pdf|docx|rtf|txt&company=..&text=..   a cover letter as a file (letter.py)
    POST /api/finds/refresh  run the job finder now (finder.py; it also runs every 6 hours)
    POST /api/finds/dismiss  {"id": ...}  hide a found job for good
    POST /api/finds/take     {"id": ..., "app": {...}}  turn a found job into a Ready-to-apply card

Everything lives in one JSON file (DATA, default /data/jobkit.json), written atomically.
Only reachable on the home network / Tailscale (NodePort), never through the public tunnel.
"""
import json, os, threading, time, urllib.parse, urllib.request, uuid
import finder, letter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("DATA", "/data/jobkit.json")
PAGE = os.path.join(HERE, "index.html")
LOCK = threading.Lock()


def load():
    try:
        with open(DATA, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"apps": [], "answers": None}


def save(state):
    tmp = DATA + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, DATA)


class H(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def send_file(self, data, ctype, name):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Disposition", f'attachment; filename="{name}"')
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 2_000_000:
            raise ValueError("too big")
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(PAGE, "rb") as f:
                return self.send(200, f.read(), "text/html; charset=utf-8")
        if self.path == "/healthz":
            return self.send(200, {"ok": True})
        if self.path.startswith("/dl/") and self.path[4:] in RESUME_PDF:
            url, name = RESUME_PDF[self.path[4:]]
            try:
                req = urllib.request.Request(url + "?t=" + str(int(time.time())), headers={"User-Agent": "jobkit"})
                pdf = urllib.request.urlopen(req, timeout=20).read()
            except Exception as e:
                return self.send(502, {"error": f"couldn't get the resume: {e}"})
            return self.send_file(pdf, "application/pdf", name)
        if self.path.startswith("/dl/letter?"):
            q = {k: v[0] for k, v in urllib.parse.parse_qs(self.path.split("?", 1)[1]).items()}
            kind, text = q.get("type", ""), letter.clean(q.get("text", ""))
            if kind not in letter.TYPES or not text:
                return self.send(400, {"error": "need a type (pdf, docx, rtf, txt) and the letter text"})
            return self.send_file(letter.make(kind, text), letter.TYPES[kind], letter.filename(q.get("company"), kind))
        if self.path == "/api/state":
            with LOCK:
                return self.send(200, load())
        self.send(404, {"error": "not found"})

    def do_POST(self):
        try:
            data = self.body()
        except Exception:
            return self.send(400, {"error": "bad json"})
        with LOCK:
            state = load()
            if self.path == "/api/apps":
                if not isinstance(data, dict):
                    return self.send(400, {"error": "bad app"})
                data["id"] = data.get("id") or uuid.uuid4().hex[:10]
                data["updated"] = time.strftime("%Y-%m-%d")
                state["apps"] = [a for a in state["apps"] if a.get("id") != data["id"]] + [data]
            elif self.path == "/api/apps/delete":
                state["apps"] = [a for a in state["apps"] if a.get("id") != data.get("id")]
            elif self.path == "/api/finds/refresh":
                if not RUNNING.locked():
                    threading.Thread(target=refresh, daemon=True).start()
                return self.send(200, {"started": True})
            elif self.path in ("/api/finds/dismiss", "/api/finds/take"):
                fid = data.get("id")
                state["finds"] = [f for f in state.get("finds", []) if f.get("id") != fid]
                state["seen"] = (state.get("seen", []) + [fid])[-5000:]
                if self.path == "/api/finds/take" and isinstance(data.get("app"), dict):
                    app = dict(data["app"], id=fid, updated=time.strftime("%Y-%m-%d"))
                    state["apps"] = [a for a in state["apps"] if a.get("id") != fid] + [app]
            elif self.path == "/api/answers":
                if not isinstance(data, list):
                    return self.send(400, {"error": "bad answers"})
                state["answers"] = data
            elif self.path == "/api/practice":
                key = data.get("key") if isinstance(data, dict) else None
                rating = data.get("rating", "") if key else ""
                if not isinstance(key, str) or not 0 < len(key) <= 80 or rating not in ("", "again", "ok", "solid"):
                    return self.send(400, {"error": "bad practice answer"})
                old = state.setdefault("practice", {}).get(key, {})
                state["practice"][key] = {
                    "text": str(data.get("text", ""))[:8000], "rating": rating or old.get("rating", ""),
                    "n": old.get("n", 0) + bool(rating), "last": time.strftime("%Y-%m-%d")}
            else:
                return self.send(404, {"error": "not found"})
            save(state)
            return self.send(200, state)

    def log_message(self, *a):
        pass


RESUME_PDF = {
    "dev": ("https://graysoncodes.org/resume.pdf", "Grayson Cox Resume - Developer.pdf"),
    "devops": ("https://graysoncodes.org/resume-devops.pdf", "Grayson Cox Resume - DevOps.pdf"),
    "it": ("https://graysoncodes.org/resume-it.pdf", "Grayson Cox Resume - IT Support.pdf"),
}

RUNNING = threading.Lock()


def refresh():
    with RUNNING:
        finder.run(load, save, LOCK, finder.ntfy)


def every_6_hours():
    time.sleep(20)
    while True:
        try:
            refresh()
        except Exception as e:
            print("finder failed:", e, flush=True)
        time.sleep(finder.EVERY_HOURS * 3600)


if __name__ == "__main__":
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    if os.environ.get("FINDER", "on") != "off":
        threading.Thread(target=every_6_hours, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), H).serve_forever()
