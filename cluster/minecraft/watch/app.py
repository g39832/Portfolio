"""Trail Watch: a read-only status page for the Minecraft server (63-minecraft.yaml).

Python standard library only (runs on the stock python image, no build step).
Every POLL seconds it asks the server who is online (RCON `list`), how it is running (`forge tps`)
and how far world pre-generation is (`chunky progress`), and remembers play sessions in SQLite.
It also follows logs/latest.log for joins, leaves, chat, deaths and advancements.

  GET /             the page (index.html next to this file)
  GET /api/status   everything as JSON
  GET /healthz      ok

Only fixed, read-only RCON commands are ever sent; the page cannot change anything.
"""
import json
import os
import re
import socket
import sqlite3
import struct
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
RCON_HOST = os.environ.get("RCON_HOST", "minecraft")
RCON_PORT = int(os.environ.get("RCON_PORT", "25575"))
RCON_PASSWORD = os.environ.get("RCON_PASSWORD", "")
DATA = os.environ.get("MC_DATA", "/mc")                 # the server's /data, read-only
DB = os.environ.get("STATE_DB", "/state/watch.db")
PROM = os.environ.get("PROMETHEUS", "http://monitoring-kube-prometheus-prometheus.monitoring.svc:9090")
POLL = int(os.environ.get("POLL_SECONDS", "15"))
ADDRESSES = [a.strip() for a in os.environ.get("ADDRESSES", "").split(",") if a.strip()]
ANSI = re.compile(r"\x1b\[[0-9;]*m|§.")

state = {"online": False, "players": [], "max": 0, "tps": None, "mspt": None, "dims": [],
         "chunky": None, "error": "starting up", "checked": 0, "world_mb": None, "mem": None,
         "mem_limit": None, "cpu": None, "started": None, "whitelist": []}
lock = threading.Lock()


# ---------- RCON (Source RCON protocol, what Minecraft speaks on 25575) ----------
class Rcon:
    def __init__(self):
        self.sock = None
        self.req = 0

    def _packet(self, kind, body):
        self.req += 1
        data = struct.pack("<ii", self.req, kind) + body.encode("utf-8") + b"\x00\x00"
        self.sock.sendall(struct.pack("<i", len(data)) + data)
        return self.req

    def _read(self):
        def exact(n):
            buf = b""
            while len(buf) < n:
                chunk = self.sock.recv(n - len(buf))
                if not chunk:
                    raise ConnectionError("rcon closed")
                buf += chunk
            return buf
        size = struct.unpack("<i", exact(4))[0]
        data = exact(size)
        rid, kind = struct.unpack("<ii", data[:8])
        return rid, kind, data[8:-2].decode("utf-8", "replace")

    def connect(self):
        self.close()
        self.sock = socket.create_connection((RCON_HOST, RCON_PORT), timeout=10)
        rid = self._packet(3, RCON_PASSWORD)
        got, _, _ = self._read()
        if got == -1 or got != rid:
            self.close()
            raise PermissionError("rcon password refused")

    def cmd(self, text):
        for attempt in (1, 2):
            try:
                if not self.sock:
                    self.connect()
                self._packet(2, text)
                _, _, body = self._read()
                return ANSI.sub("", body)
            except (OSError, ConnectionError):
                self.close()
                if attempt == 2:
                    raise
        return ""

    def close(self):
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
        self.sock = None


# ---------- storage: play sessions + a player-count sample per minute ----------
def db():
    con = sqlite3.connect(DB, timeout=30)
    con.execute("PRAGMA journal_mode=WAL")
    return con


def init_db():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (id INTEGER PRIMARY KEY, name TEXT, start REAL, end REAL);
        CREATE TABLE IF NOT EXISTS samples (t INTEGER PRIMARY KEY, players INTEGER, tps REAL);
        CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, t REAL, kind TEXT, name TEXT, text TEXT);
        CREATE INDEX IF NOT EXISTS sessions_name ON sessions(name);
        CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);
        """)
        # A restart of this app leaves sessions open; close them at the last time we saw anyone.
        con.execute("UPDATE sessions SET end = COALESCE((SELECT MAX(t) FROM samples), start) WHERE end IS NULL")


def track_sessions(names, now):
    with db() as con:
        open_rows = dict(con.execute("SELECT name, id FROM sessions WHERE end IS NULL").fetchall())
        for name in names:
            if name not in open_rows:
                con.execute("INSERT INTO sessions(name, start) VALUES (?, ?)", (name, now))
        for name, sid in open_rows.items():
            if name not in names:
                con.execute("UPDATE sessions SET end = ? WHERE id = ?", (now, sid))


def close_all(now):
    with db() as con:
        con.execute("UPDATE sessions SET end = ? WHERE end IS NULL", (now,))


def sample(players, tps, now):
    minute = int(now // 60 * 60)
    with db() as con:
        con.execute("INSERT OR REPLACE INTO samples VALUES (?, ?, ?)", (minute, players, tps))
        con.execute("DELETE FROM samples WHERE t < ?", (minute - 7 * 86400,))


# ---------- parsing server answers ----------
def parse_list(text):
    # "There are 2 of a max of 8 players online: Gman837293, Sekiro_2a7v"
    m = re.search(r"There are (\d+) of a max of (\d+) players online:?(.*)", text, re.S)
    if not m:
        return None, None, []
    names = [n.strip() for n in m.group(3).split(",") if n.strip()]
    return int(m.group(1)), int(m.group(2)), names


def parse_tps(text):
    dims, overall = [], (None, None)
    for line in text.splitlines():
        m = re.search(r"(?:Dim\s+)?(.+?)\s*(?:\(.*?\))?\s*:\s*Mean tick time:\s*([\d.]+)\s*ms\.\s*Mean TPS:\s*([\d.]+)", line)
        if not m:
            continue
        name, mspt, tps = m.group(1).strip(), float(m.group(2)), float(m.group(3))
        if name.lower().startswith("overall"):
            overall = (tps, mspt)
        else:
            dims.append({"name": name.replace("minecraft:", ""), "tps": tps, "mspt": mspt})
    return overall[0], overall[1], dims


def parse_chunky(text):
    m = re.search(r"Processed:\s*([\d,]+) chunks \(([\d.]+)%\), ETA:\s*([\d:]+), Rate:\s*([\d.]+)", text)
    if m:
        return {"running": True, "percent": float(m.group(2)), "eta": m.group(3), "rate": float(m.group(4)),
                "chunks": int(m.group(1).replace(",", ""))}
    if re.search(r"No tasks running", text, re.I):
        return {"running": False}
    return None


def parse_whitelist(text):
    m = re.search(r"whitelisted player\(s\):(.*)", text, re.S)
    return sorted((n.strip() for n in m.group(1).split(",") if n.strip()), key=str.lower) if m else []


# ---------- Prometheus: memory, CPU and uptime of the server's pod ----------
def prom(query):
    url = PROM + "/api/v1/query?" + urllib.parse.urlencode({"query": query})
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            res = json.load(r)["data"]["result"]
        return float(res[0]["value"][1]) if res else None
    except Exception:
        return None


def dir_size_mb(path):
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return round(total / 1048576)


# ---------- log follower: joins, leaves, chat, deaths, advancements ----------
# e.g. "[12Dec2026 00:06:03.275] [Server thread/INFO] [net.minecraft.server.MinecraftServer/]: <Gman837293> hi"
LOG_LINE = re.compile(r"^\[[^\]]+\] \[Server thread/INFO\] \[(?:net\.minecraft\.server\.MinecraftServer|minecraft/MinecraftServer)/?\]: (.*)$")
DEATH_WORDS = ("was slain", "was shot", "drowned", "fell", "burned", "blew up", "was blown up", "was killed",
               "hit the ground", "tried to swim in lava", "was squashed", "starved", "suffocated", "froze",
               "was pricked", "withered away", "went up in flames", "was impaled", "was fireballed",
               "was squished", "died", "walked into", "experienced kinetic energy", "was struck by lightning",
               "was stung", "was obliterated", "was poked", "discovered the floor was lava", "didn't want to live")


def classify(msg, players):
    m = re.match(r"^<([^>]+)> (.*)$", msg)
    if m:
        return "chat", m.group(1), m.group(2)
    m = re.match(r"^(\S+) joined the game$", msg)
    if m:
        return "join", m.group(1), "joined"
    m = re.match(r"^(\S+) left the game$", msg)
    if m:
        return "leave", m.group(1), "left"
    m = re.match(r"^(\S+) has (made the advancement|completed the challenge|reached the goal) \[(.+)\]$", msg)
    if m:
        return "advancement", m.group(1), m.group(3)
    first = msg.split(" ", 1)[0]
    if first in players and any(w in msg for w in DEATH_WORDS):
        return "death", first, msg[len(first) + 1:]
    return None


def follow_log():
    path = os.path.join(DATA, "logs", "latest.log")
    pos, inode = None, None
    known = set()
    while True:
        try:
            st = os.stat(path)
            if inode != st.st_ino or (pos is not None and st.st_size < pos):
                inode, pos = st.st_ino, (st.st_size if pos is None else 0)   # first run: start at the end
            if st.st_size > pos:
                with open(path, "rb") as f:
                    f.seek(pos)
                    chunk = f.read()
                cut = chunk.rfind(b"\n") + 1
                pos += cut
                with lock:
                    known |= set(state["whitelist"]) | {p["name"] for p in state["players"]}
                rows = []
                for raw in chunk[:cut].decode("utf-8", "replace").splitlines():
                    m = LOG_LINE.match(ANSI.sub("", raw))
                    if not m:
                        continue
                    ev = classify(m.group(1), known)
                    if ev:
                        rows.append((time.time(),) + ev)
                if rows:
                    with db() as con:
                        con.executemany("INSERT INTO events(t, kind, name, text) VALUES (?,?,?,?)", rows)
                        con.execute("DELETE FROM events WHERE id NOT IN (SELECT id FROM events ORDER BY id DESC LIMIT 500)")
        except FileNotFoundError:
            pass
        except Exception as e:
            print("log follower:", e, flush=True)
        time.sleep(2)


# ---------- the poller ----------
def poll():
    rcon = Rcon()
    last_slow = 0
    while True:
        now = time.time()
        try:
            count, maxp, names = parse_list(rcon.cmd("list"))
            if count is None:
                raise ValueError("unexpected answer to list")
            tps, mspt, dims = parse_tps(rcon.cmd("forge tps"))
            update = {"online": True, "max": maxp, "tps": tps, "mspt": mspt, "dims": dims, "error": None}
            if now - last_slow > 60:
                update["chunky"] = parse_chunky(rcon.cmd("chunky progress"))
                update["whitelist"] = parse_whitelist(rcon.cmd("whitelist list"))
            track_sessions(names, now)
            with db() as con:
                since = dict(con.execute("SELECT name, start FROM sessions WHERE end IS NULL").fetchall())
            update["players"] = [{"name": n, "since": since.get(n, now)} for n in names]
            sample(len(names), tps, now)
        except Exception as e:
            close_all(now)
            update = {"online": False, "players": [], "tps": None, "mspt": None, "dims": [],
                      "error": f"{type(e).__name__}: {e}"}
            sample(0, None, now)
        if now - last_slow > 60:
            last_slow = now
            pod = 'namespace="minecraft",container="minecraft"'
            update["mem"] = prom(f"sum(container_memory_working_set_bytes{{{pod}}})")
            update["mem_limit"] = prom(f"sum(kube_pod_container_resource_limits{{{pod},resource=\"memory\"}})")
            update["cpu"] = prom(f"sum(rate(container_cpu_usage_seconds_total{{{pod}}}[2m]))")
            update["started"] = prom('max(kube_pod_start_time{namespace="minecraft",pod=~"minecraft-[a-z0-9]+-[a-z0-9]+"})')  # not minecraft-watch-…
            update["world_mb"] = dir_size_mb(os.path.join(DATA, "world"))
        update["checked"] = now
        with lock:
            state.update(update)
        time.sleep(POLL)


def snapshot():
    now = time.time()
    with lock:
        s = dict(state)
    day_start = time.mktime(time.localtime(now)[:3] + (0, 0, 0, 0, 0, -1))
    with db() as con:
        people = {}
        for name, start, end in con.execute("SELECT name, start, COALESCE(end, ?) FROM sessions", (now,)):
            p = people.setdefault(name, {"name": name, "total": 0, "today": 0, "last": 0, "sessions": 0})
            p["total"] += end - start
            p["today"] += max(0, end - max(start, day_start))
            p["last"] = max(p["last"], end)
            p["sessions"] += 1
        hist = con.execute("SELECT t, players, tps FROM samples WHERE t >= ? ORDER BY t", (now - 86400,)).fetchall()
        events = con.execute("SELECT t, kind, name, text FROM events ORDER BY id DESC LIMIT 40").fetchall()
    online = {p["name"] for p in s["players"]}
    for name in s["whitelist"]:
        people.setdefault(name, {"name": name, "total": 0, "today": 0, "last": 0, "sessions": 0})
    roster = sorted(people.values(), key=lambda p: (p["name"] not in online, -p["last"], p["name"].lower()))
    for p in roster:
        p["online"] = p["name"] in online
        p["allowed"] = p["name"] in s["whitelist"] if s["whitelist"] else True
    s["roster"] = roster
    s["history"] = [{"t": t, "players": n, "tps": tps} for t, n, tps in hist]
    s["events"] = [{"t": t, "kind": k, "name": n, "text": x} for t, k, n, x in events]
    s["now"] = now
    s["addresses"] = ADDRESSES
    return s


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/":
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        elif path == "/api/status":
            self._send(200, json.dumps(snapshot()).encode(), "application/json")
        elif path == "/healthz":
            self._send(200, b"ok", "text/plain")
        else:
            self._send(404, b"not found", "text/plain")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    init_db()
    threading.Thread(target=poll, daemon=True).start()
    threading.Thread(target=follow_log, daemon=True).start()
    print("Trail Watch on :8080", flush=True)
    ThreadingHTTPServer(("", 8080), Handler).serve_forever()
