#!/usr/bin/env python3
"""Checks for the SQL lab's missions: check.py <name>, run from the lab's home folder.

Exits 0 when the work is right; otherwise prints what's wrong and exits 1. Queries are tried on a fresh
copy of the database and again on a copy with changed data, so typing in the answer doesn't pass, and
whatever you did to your own data/homelab.db doesn't matter.
"""
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOMELAB = os.path.join(HERE, "files", "data", "homelab.sql")
CHANGES = """
INSERT INTO nodes VALUES (9, 'atlas', 'arm64', 4);
INSERT INTO services VALUES (20, 'api', 9, 8080, 1), (21, 'zoo', 9, 8081, 0), (22, 'cron', NULL, NULL, 0);
INSERT INTO deploys VALUES (90, 20, '9.9', 'rolled back', 999, '2026-06-30'), (91, 20, '9.8', 'failed', 500, '2026-07-01'),
  (92, 21, '9.7', 'failed', 5, '2026-06-30');
INSERT INTO incidents VALUES (90, 21, '2026-09-20', 500, NULL), (91, 21, '2026-09-21', 1, NULL);
"""


class Wrong(Exception):
    pass


def need(ok, why):
    if not ok:
        raise Wrong(why)


def sh(*cmd, stdin=None, timeout=40):
    try:
        return subprocess.run(cmd, input=stdin, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise Wrong(f"{cmd[0]} was still busy after {timeout} seconds.")


class Copy:
    """A fresh practice database in a temporary folder, with extra rows if changed=True."""
    def __init__(self, changed=False):
        self.changed = changed

    def __enter__(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "homelab.db")
        con = sqlite3.connect(self.path)
        with open(HOMELAB, encoding="utf-8") as f:
            con.executescript(f.read() + (CHANGES if self.changed else ""))
        con.close()
        return self

    def __exit__(self, *exc):
        shutil.rmtree(self.dir, ignore_errors=True)

    def run(self, sql):
        return sh("sqlite3", "-bail", "-noheader", "-separator", " | ", "-cmd", "PRAGMA foreign_keys = ON", self.path, stdin=sql)

    def rows(self, sql):
        con = sqlite3.connect(self.path)
        try:
            return con.execute(sql).fetchall()
        finally:
            con.close()


def yours(name):
    path = f"queries/{name}.sql"
    need(os.path.exists(path), f"There's no ~/{path} yet.")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    need(text.strip(), f"~/{path} is empty.")
    return text


def answer(name):
    """Your query and the solution must print the same rows, on the normal data and on changed data."""
    mine = yours(name)
    with open(os.path.join(HERE, "solutions", name + ".sql"), encoding="utf-8") as f:
        good = f.read()
    for changed in (False, True):
        with Copy(changed) as db:
            r, want = db.run(mine), db.run(good).stdout.strip()
        need(r.returncode == 0 and not r.stderr.strip(), f"The database didn't accept {name}.sql:\n{r.stderr.strip()[:400]}")
        got = r.stdout.strip()
        if got == want:
            continue
        if changed:
            raise Wrong(f"{name}.sql is right for today's data, but not after more rows were added. Did you write a value or a number of rows into it by hand?\n"
                        f"It printed:\n{got[:400]}\nExpected:\n{want[:400]}")
        same = sorted(got.splitlines()) == sorted(want.splitlines())
        raise Wrong(("The rows are right, but the order isn't.\n" if same else "") + f"{name}.sql printed:\n{got[:500] or '(nothing)'}\nExpected:\n{want[:500]}")


def move():
    sql = yours("move")
    need(re.search(r"\bBEGIN\b", sql, re.I) and re.search(r"\b(COMMIT|END)\b", sql, re.I), "Wrap it in one transaction: BEGIN; at the start and COMMIT; at the end.")
    for ids in ("", "UPDATE services SET node_id = NULL; DELETE FROM nodes; INSERT INTO nodes VALUES (11,'pi5','arm64',8),(12,'pi2','arm64',2),(13,'minipc','amd64',38);"
                    "UPDATE services SET node_id = 12 WHERE id IN (2,5); UPDATE services SET node_id = 11 WHERE id = 1;"):
        with Copy() as db:
            db.run(ids or "SELECT 1;")
            before = dict(db.rows("SELECT s.name, n.name FROM services s LEFT JOIN nodes n ON n.id = s.node_id"))
            r = db.run(sql)
            need(r.returncode == 0 and not r.stderr.strip(), f"The database stopped with:\n{r.stderr.strip()[:300]}")
            after = dict(db.rows("SELECT s.name, n.name FROM services s LEFT JOIN nodes n ON n.id = s.node_id"))
            need(after == {k: "minipc" if v == "pi2" else v for k, v in before.items()},
                 "Services ended up in the wrong place" + (" when the nodes have other id numbers. Look them up by name." if ids else f": {after}"))
            need(not db.rows("SELECT 1 FROM nodes WHERE name = 'pi2'"), "The node pi2 is still there.")
            need(len(db.rows("SELECT 1 FROM nodes")) == (2 if ids else 3), "Only pi2 should be deleted from nodes.")


def cleanup():
    sql = yours("cleanup")
    for changed in (False, True):
        with Copy(changed) as db:
            want = db.rows("SELECT id FROM deploys WHERE NOT (status = 'failed' AND deployed_at < '2026-07-01') ORDER BY id")
            total = len(db.rows("SELECT 1 FROM deploys"))
            r = db.run(sql)
            need(r.returncode == 0 and not r.stderr.strip(), f"The database stopped with:\n{r.stderr.strip()[:300]}")
            left = db.rows("SELECT id FROM deploys ORDER BY id")
            need(left == want, f"It deleted {total - len(left)} of {total} deploys. It should delete {total - len(want)}: failed, and before 2026-07-01.")


def certs():
    sql = yours("certs")
    with Copy() as db:
        r = db.run(sql)
        need(r.returncode == 0 and not r.stderr.strip(), f"The database didn't accept certs.sql:\n{r.stderr.strip()[:300]}")
        cols = {c[1]: c for c in db.rows("PRAGMA table_info(certs)")}
        for c in ("id", "service_id", "domain", "expires_on"):
            need(c in cols, f"The table certs has no column {c}.")
        need(cols["id"][5], "id should be the PRIMARY KEY.")

        def insert(service, domain, expires):
            return db.run(f"INSERT INTO certs (service_id, domain, expires_on) VALUES ({service}, {domain}, {expires});").returncode == 0
        need(insert(1, "'example.org'", "'2027-01-01'"), "A perfectly good certificate was refused.")
        need(not insert(1, "NULL", "'2027-01-01'"), "It accepted a certificate without a domain. Add NOT NULL.")
        need(not insert(2, "'example.org'", "'2027-01-01'"), "It accepted the same domain twice. Add UNIQUE.")
        need(not insert(1, "'b.example.org'", "NULL"), "It accepted a certificate without an expiry date. Add NOT NULL.")
        need(not insert(999, "'c.example.org'", "'2027-01-01'"), "It accepted service 999, which doesn't exist. Add REFERENCES services(id).")


def index():
    sql = yours("index")
    q = "EXPLAIN QUERY PLAN SELECT * FROM requests WHERE service_id = 2 AND at >= '2026-09-29'"
    with Copy() as db:
        r = db.run(sql)
        need(r.returncode == 0 and not r.stderr.strip(), f"The database didn't accept index.sql:\n{r.stderr.strip()[:300]}")
        made = db.rows("SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'requests'")
        need(len(made) == 1, f"Create exactly one index on requests. There are {len(made)}.")
        plan = db.rows(q)[0][3]
        need("USING" in plan and "INDEX" in plan, f"The database still doesn't use an index. Its plan: {plan}")
        need("service_id=?" in plan and "at>?" in plan, f"The index helps with only one of the two conditions. Its plan: {plan}\nPut both columns in the index, the one compared with = first.")


def psql(sql, db="homelab", user="postgres"):
    return sh("docker", "exec", "sql-pg", "psql", "-U", user, "-d", db, "-tAc", sql)


def postgres():
    r = sh("docker", "inspect", "-f", "{{.State.Running}} {{.Config.Image}}", "sql-pg")
    need(r.returncode == 0, "There's no container named sql-pg yet.")
    need(r.stdout.startswith("true"), "sql-pg isn't running. What does docker logs sql-pg say?")
    need("postgres:17" in r.stdout, f"sql-pg runs {r.stdout.split()[-1]}, not postgres:17-alpine.")
    r = psql("SELECT count(*), count(name), count(port), count(id) FROM services")
    need(r.returncode == 0, "Asking for services in the homelab database gave:\n" + r.stderr.strip()[-300:])
    need(int(r.stdout.split("|")[0]) >= 3, "The table services needs at least 3 rows.")


def reader():
    postgres()
    r = psql("SELECT rolcanlogin, rolsuper FROM pg_roles WHERE rolname = 'reader'")
    need(r.stdout.strip(), "There's no user called reader yet.")
    need(r.stdout.strip() == "t|f", "reader should be allowed to log in, and shouldn't be a superuser.")
    r = psql("SELECT has_table_privilege('reader','services','SELECT'), has_table_privilege('reader','services','INSERT') OR "
             "has_table_privilege('reader','services','UPDATE') OR has_table_privilege('reader','services','DELETE')").stdout.strip()
    need(r.startswith("t"), "reader can't read services yet. GRANT SELECT.")
    need(r == "t|f", "reader can change services. Only SELECT should be granted.")


def restore():
    p = "answers/homelab-pg.sql"
    need(os.path.exists(p) and os.path.getsize(p), "~/answers/homelab-pg.sql isn't there, or it's empty.")
    with open(p, encoding="utf-8") as f:
        need("PostgreSQL database dump" in f.read(), "answers/homelab-pg.sql doesn't look like something pg_dump made.")
    q = "SELECT count(*), md5(string_agg(s::text, ',' ORDER BY id)) FROM services s"
    a, b = psql(q), psql(q, db="restore_test")
    need(a.returncode == 0, "Can't read services in homelab any more:\n" + a.stderr[-200:])
    need(b.returncode == 0, "The database restore_test doesn't have the data yet:\n" + b.stderr.strip()[-200:])
    need(a.stdout == b.stdout, "restore_test has different rows in services than homelab.")


def safe():
    s = os.path.abspath("scripts/deploys.py")
    need(os.path.exists(s), "There's no ~/scripts/deploys.py yet.")
    with Copy(True) as db:
        os.mkdir(os.path.join(db.dir, "data"))
        shutil.move(db.path, os.path.join(db.dir, "data", "homelab.db"))
        for name, want in (("ledger", "8"), ("api", "2"), ("old-wiki", "0"), ("x' OR '1'='1", "0"), ("O'Brien", "0")):
            r = subprocess.run(["python3", s, name], cwd=db.dir, env=dict(os.environ, HOME=db.dir), capture_output=True, text=True, timeout=20)
            need(r.returncode == 0, f"With the name {name!r} it crashed:\n{r.stderr.strip()[-300:]}")
            need(r.stdout.strip() == want, f"With the name {name!r} it printed {r.stdout.strip()[:80]!r}. Expected {want}.")


def migrate():
    need(os.path.exists("migrate/migrate.py"), "There's no ~/migrate/migrate.py yet.")
    with tempfile.TemporaryDirectory() as t:
        m = os.path.join(t, "migrate")
        shutil.copytree(os.path.join(HERE, "files", "migrate"), m)
        shutil.copy("migrate/migrate.py", m)
        db = os.path.join(t, "test.db")

        def go():
            return sh("python3", os.path.join(m, "migrate.py"), db)

        def rows(q):
            con = sqlite3.connect(db)
            try:
                return con.execute(q).fetchall()
            except sqlite3.Error as e:
                raise Wrong(f"After your script ran, the database says: {e}")
            finally:
                con.close()

        def add(name, sql):
            with open(os.path.join(m, "migrations", name), "w") as f:
                f.write(sql)
        r = go()
        need(r.returncode == 0, f"The first run failed:\n{(r.stderr or r.stdout).strip()[-400:]}")
        need(rows("SELECT name, owner FROM services ORDER BY id") == [("web", "nobody yet"), ("blog", "nobody yet")], "After the first run, services isn't what 001 and 002 should make.")
        need(len(rows("SELECT * FROM schema_migrations")) == 2, "schema_migrations should have one row for each file that ran.")
        r = go()
        need(r.returncode == 0, f"The second run should do nothing, but it failed:\n{(r.stderr or r.stdout).strip()[-300:]}")
        add("010_more.sql", "INSERT INTO services (name) VALUES ('later');\n")
        add("009_rename.sql", "UPDATE services SET name = 'site' WHERE name = 'web';\n")
        need(go().returncode == 0, "It failed after two new files were added.")
        need(rows("SELECT count(*) FROM services WHERE name IN ('site', 'later')") == [(2,)], "Two new files were added, but they didn't both run.")
        add("011_bad.sql", "INSERT INTO services (name) VALUES ('half');\nINSERT INTO nowhere VALUES (1);\n")
        need(go().returncode != 0, "One file has an error in it, and your script still exited 0.")
        need(len(rows("SELECT * FROM schema_migrations")) == 4, "The file that failed was marked as done.")
        need(rows("SELECT count(*) FROM services WHERE name = 'half'") == [(0,)], "Half of the failed file stayed in the database. Run each file in a transaction.")


ANSWERS = ("public", "slowest", "results", "busy", "where", "quiet", "downtime")
CHECKS = {f.__name__: f for f in (move, cleanup, certs, index, postgres, reader, restore, safe, migrate)}

if __name__ == "__main__":
    name = sys.argv[1]
    try:
        answer(name) if name in ANSWERS else CHECKS[name]()
    except Wrong as e:
        print(e)
        sys.exit(1)
