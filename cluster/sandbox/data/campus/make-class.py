#!/usr/bin/env python3
"""Makes /srv/class: the files the courses' lessons and labs work on. Same files every time (fixed seed)."""
import os, random, sys
root = sys.argv[1]
r = random.Random(1969)
def put(path, text, mode=0o644):
    p = os.path.join(root, path); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", newline="\n").write(text); os.chmod(p, mode)

ips = [f"203.0.113.{i}" for i in (4, 9, 15, 23, 42, 77, 101, 150)] + [f"198.51.100.{i}" for i in (3, 8, 19, 60)] + ["192.0.2.66"]
w = [30, 8, 5, 12, 3, 6, 9, 4, 20, 2, 7, 5, 11]
paths = ["/", "/blog", "/blog/linux", "/projects", "/favicon.ico", "/about", "/app.js", "/api/items", "/api/orders"]
bad = ["/wp-login.php", "/.env", "/admin.php"]
rows = []
for n in range(4000):
    ip = r.choices(ips, w)[0]
    probe = ip == "192.0.2.66" or r.random() < .02
    p = r.choice(bad) if probe else r.choice(paths)
    code = 404 if probe else r.choice([200] * 22 + [304, 304, 301, 500, 503])
    if p == "/api/orders" and 13 <= n // 167 <= 14: code = r.choice([500, 500, 503, 200])
    size = 0 if code == 304 else r.randint(180, 52000)
    t = n * 21
    agent = "curl/8.5.0" if probe else r.choice(["Mozilla/5.0 (X11; Linux x86_64)", "Mozilla/5.0 (iPhone)", "Mozilla/5.0 (Windows NT 10.0)"])
    rows.append(f'{ip} - - [14/Oct/2026:{t//3600:02d}:{t//60%60:02d}:{t%60:02d} +0000] "{"POST" if p == "/api/orders" and r.random() < .6 else "GET"} {p} HTTP/1.1" {code} {size} "-" "{agent}"')
put("logs/access.log", "\n".join(rows) + "\n")

users, out = ["root", "admin", "deploy", "maria", "sam", "oracle", "test", "guest"], []
for n in range(900):
    t = n * 95
    stamp = f"2026-10-14T{t//3600:02d}:{t//60%60:02d}:{t%60:02d}+00:00 web01 "
    pid = r.randint(900, 32000)
    k = r.random()
    if k < .55:
        u = r.choice(users); ip = r.choices(["192.0.2.66", "198.51.100.8", "203.0.113.77", "192.0.2.10"], [60, 20, 12, 8])[0]
        out.append(f"{stamp}sshd[{pid}]: Failed password for {'invalid user ' if u in ('admin', 'oracle', 'test', 'guest') else ''}{u} from {ip} port {r.randint(20000, 65000)} ssh2")
    elif k < .75:
        out.append(f"{stamp}sshd[{pid}]: Accepted publickey for {r.choice(['maria', 'sam', 'deploy'])} from {r.choice(['203.0.113.4', '203.0.113.9'])} port {r.randint(20000, 65000)} ssh2: ED25519 SHA256:{r.getrandbits(64):x}")
    elif k < .9:
        out.append(f"{stamp}CRON[{pid}]: pam_unix(cron:session): session opened for user root(uid=0) by (uid=0)")
    else:
        out.append(f"{stamp}sudo: {r.choice(['maria', 'sam'])} : TTY=pts/{r.randint(0, 4)} ; PWD=/home ; USER=root ; COMMAND=/usr/bin/{r.choice(['systemctl restart nginx', 'apt update', 'less /var/log/syslog', 'journalctl -u ssh'])}")
put("logs/auth.log", "\n".join(out) + "\n")

lines = []
for n in range(600):
    lvl = r.choices(["INFO", "WARN", "ERROR", "DEBUG"], [60, 12, 8, 20])[0]
    msg = {"INFO": ["order accepted", "worker started", "cache refreshed", "user signed in"], "WARN": ["slow query", "retrying payment", "disk 81% full"],
           "ERROR": ["payment timeout", "database refused connection", "order lost"], "DEBUG": ["heartbeat", "poll queue"]}[lvl]
    lines.append(f"2026-10-14 {n//60:02d}:{n%60:02d}:{r.randint(0, 59):02d} [{lvl}] {r.choice(['shop', 'billing', 'mailer'])}: {r.choice(msg)} ({r.randint(3, 4200)} ms)")
put("logs/app.log", "\n".join(lines) + "\n")

first = "Ada Alan Barbara Brian Dennis Donald Edsger Frances Grace Hedy Jean Joan John Karen Katherine Ken Leslie Linus Lynn Margaret Radia Rob Sophie Tim".split()
depts = ["ops", "web", "data", "security", "support"]
rows = ["id,name,department,city,salary,start"]
for i in range(1, 121):
    rows.append(f"{i},{r.choice(first)} {r.choice('ABCDEFGHJKLMNPRSTW')}.,{r.choice(depts)},{r.choice(['Louisville', 'Nashville', 'Chicago', 'Denver', 'Austin'])},{r.randrange(42, 165) * 1000},{r.randint(2009, 2026)}-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}")
put("data/staff.csv", "\n".join(rows) + "\n")
hosts = [f"{k}{i:02d}" for k, n in (("web", 6), ("db", 3), ("cache", 2), ("worker", 5)) for i in range(1, n + 1)]
put("data/servers.txt", "".join(f"{h}\t10.0.{ {'w': 1, 'd': 2, 'c': 3}[h[0]] }.{i + 10}\t{r.choice(['up'] * 7 + ['down'])}\t{r.randint(1, 98)}%\n" for i, h in enumerate(hosts)))
put("data/fruit.txt", "pear\napple\nfig\napple\nbanana\npear\napple\ncherry\nfig\nApple\n")
put("data/numbers.txt", "".join(f"{r.randint(1, 400)}\n" for _ in range(200)))
put("text/unix.txt", """The people who made Unix wanted small tools.
Each tool should do one thing, and do it well.
A tool should expect its output to become the input of another tool.
Text is the shared language, because every program can read it.

Ken Thompson and Dennis Ritchie worked at Bell Labs.
Doug McIlroy asked for a way to connect programs like garden hose.
One night in 1973 pipes were added, and the next day everybody was using them.

Brian Kernighan gave the system its name in 1970.
The grep tool came from an editor command: g/re/p.
It means: globally search for a regular expression and print.
""")
put("text/poem.txt", "One server up at break of day,\ntwo logs that rolled the night away,\nthree disks that hum, four fans that spin,\nfive users waiting to log in.\n")
put("config/app.conf", "# shop settings\nport = 8080\nhost = 0.0.0.0\ndebug = true\nworkers = 4\n\n# database\ndb_host = db01\ndb_port = 5432\n;old_db_host = db00\n")
put("config/sshd_sample", "#Port 22\nPermitRootLogin yes\n#MaxAuthTries 6\nPasswordAuthentication yes\nX11Forwarding yes\n")
put("site/index.html", "<!doctype html>\n<title>Campus shop</title>\n<h1>It works</h1>\n")
put("site/css/main.css", "body { font-family: sans-serif; }\n")
for i in range(1, 13):
    put(f"photos/IMG_{i:04d}.jpg", f"pretend photo {i}\n" * r.randint(1, 40))
for y in (2024, 2025, 2026):
    for q in range(1, 5):
        put(f"reports/{y}/q{q}.txt", f"Report {y} Q{q}\ntotal: {r.randint(1000, 9999)}\n")
        put(f"reports/{y}/q{q}.bak", "old copy\n")
