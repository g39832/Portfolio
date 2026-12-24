"""Diagrams for the SQL topic (modules/06b-sql.yaml)."""
from svg import Diagram, compare, flow


def fig_sql_tables():
    d = Diagram(760, 330, "The homelab database")
    n = d.box(20, 110, 170, 100, "nodes", "id\nname, arch, ram_gb", tone="purple", mono=True)
    s = d.box(290, 100, 180, 120, "services", "id\nname, port, public\nnode_id", tone="blue", mono=True)
    a = d.box(570, 14, 170, 88, "deploys", "service_id\nversion, status", tone="green", mono=True)
    b = d.box(570, 116, 170, 88, "incidents", "service_id\nminutes, cause", tone="red", mono=True)
    c = d.box(570, 218, 170, 88, "requests", "service_id\npath, status, ms", tone="amber", mono=True)
    d.arrow(s, n, "node_id")
    for x in (a, b, c):
        d.arrow(x, s)
    d.text(240, 280, "An arrow means: this table holds the id of a row over there.", size=13)
    return d


def fig_sql_select():
    d = Diagram(760, 270, "The parts of a query")
    rows = [("SELECT name, port", "which columns", "blue"), ("FROM services", "from which table", "purple"), ("WHERE public = 1", "only these rows", "green"),
            ("ORDER BY name", "sorted by this", "amber"), ("LIMIT 10;", "at most this many", "red")]
    for i, (q, w, tone) in enumerate(rows):
        y = 40 + i * 44
        d.text(110, y, q, size=17, mono=True, weight=600, tone=tone, anchor="start")
        d.line(370, y - 5, 450, y - 5, tone=tone, dashed=True)
        d.text(466, y, w, size=14, anchor="start")
    return d


def fig_sql_group():
    d = Diagram(760, 300, "GROUP BY status")
    rows = ["web   ok", "ledger   failed", "blog   ok", "web   failed", "blog   ok"]
    d.text(110, 26, "deploys", size=14, weight=600, tone="blue", mono=True)
    for i, r in enumerate(rows):
        d.box(20, 40 + i * 46, 180, 36, r, tone="green" if "ok" in r else "red", mono=True)
    a = d.box(300, 60, 180, 70, "pile: ok", "3 rows", tone="green")
    b = d.box(300, 180, 180, 70, "pile: failed", "2 rows", tone="red")
    x = d.box(570, 60, 170, 70, "ok  |  3", "one line", tone="green", mono=True)
    y = d.box(570, 180, 170, 70, "failed  |  2", "one line", tone="red", mono=True)
    d.arrow((204, 95), a, tone="green")
    d.arrow((204, 215), b, tone="red")
    d.arrow(a, x, "COUNT(*)", tone="green")
    d.arrow(b, y, "COUNT(*)", tone="red")
    return d


def fig_sql_joins():
    d = Diagram(760, 330, "JOIN and LEFT JOIN")
    d.text(105, 28, "services", size=14, weight=600, mono=True, tone="blue")
    d.text(300, 28, "nodes", size=14, weight=600, mono=True, tone="purple")
    s = [d.box(20, 42 + i * 74, 170, 56, n, t, tone="blue", mono=True) for i, (n, t) in enumerate([("web", "node_id 1"), ("pihole", "node_id 2"), ("old-wiki", "node_id NULL")])]
    n = [d.box(240, 42 + i * 74, 120, 56, a, t, tone="purple", mono=True) for i, (a, t) in enumerate([("pi5", "id 1"), ("pi2", "id 2")])]
    d.arrow(s[0], n[0], tone="green")
    d.arrow(s[1], n[1], tone="green")
    d.box(420, 42, 150, 204, "JOIN", "web, pi5\npihole, pi2\n \nold-wiki is gone", tone="amber", mono=True)
    d.box(590, 42, 150, 204, "LEFT JOIN", "web, pi5\npihole, pi2\nold-wiki, NULL", tone="green", mono=True)
    d.text(380, 290, "Use LEFT JOIN when \"nothing found\" is an answer you want to see.", size=13.5)
    return d


def fig_sql_transaction():
    d = Diagram(760, 270, "A transaction")
    b = d.box(20, 90, 110, 64, "BEGIN", tone="blue", mono=True)
    d.group(160, 40, 330, 164, "not final yet", tone="amber")
    u = d.box(180, 90, 135, 64, "UPDATE", "anna - 50", tone="amber", mono=True)
    v = d.box(335, 90, 135, 64, "UPDATE", "ben + 50", tone="amber", mono=True)
    c = d.box(570, 40, 170, 64, "COMMIT", "both are kept", tone="green", mono=True)
    r = d.box(570, 140, 170, 64, "ROLLBACK", "neither happened", tone="red", mono=True)
    d.arrow(b, u)
    d.arrow(u, v)
    d.arrow((490, 122), c, tone="green")
    d.arrow((490, 122), r, tone="red")
    d.text(380, 244, "A crash or a lost connection before COMMIT counts as ROLLBACK.", size=13.5)
    return d


def fig_sql_constraints():
    d = Diagram(760, 290, "Rules that hold for everyone")
    t = d.box(560, 12, 180, 66, "certs", "only good rows get in", tone="green", mono=True)
    for i, (row, rule, ok) in enumerate([("web, a.example.org", "all fine", True), ("web, (no domain)", "NOT NULL says no", False),
                                         ("blog, a.example.org", "UNIQUE says no", False), ("service 999, b.example.org", "REFERENCES says no", False)]):
        y = 20 + i * 64
        b = d.box(20, y, 250, 50, row, tone="green" if ok else "red")
        if ok:
            d.arrow(b, t, rule, tone="green")
        else:
            d.arrow(b, (340, y + 25), tone="red")
            d.text(352, y + 30, rule, size=13.5, tone="red", anchor="start")
    return d


def fig_sql_index():
    return compare("The failed logins: 124 rows out of 60,000", ("SCAN", "red", ["reads row 1, row 2, row 3 ...", "60,000 rows read", "124 kept", "twice the data, twice the time"]),
                   ("SEARCH USING INDEX", "green", ["looks up /login in a sorted list", "goes straight to status 500", "124 rows read", "twice the data, almost the same time"]),
                   note="EXPLAIN tells you which of the two you're getting.")


def fig_sql_roles():
    d = Diagram(760, 290, "One role for each job")
    p = d.box(520, 90, 220, 110, "Postgres", "checks the role's rights\nfor every query", tone="blue")
    for y, n, s, lab, tone in ((14, "Dashboard", "logs in as reader", "SELECT", "green"), (110, "The app", "logs in as app", "SELECT, INSERT, UPDATE", "amber"),
                               (206, "You, with psql", "log in as postgres", "everything", "red")):
        d.arrow(d.box(20, y, 210, 66, n, s, tone=tone), p, lab, tone=tone)
    return d


def fig_sql_injection():
    d = Diagram(760, 300, "Someone types   x' OR '1'='1")
    d.group(20, 16, 720, 116, "glued in with an f-string", tone="red")
    d.text(380, 72, "WHERE name = 'x' OR '1'='1'", size=17, mono=True, weight=600, tone="red")
    d.text(380, 104, "OR '1'='1' is now part of the question, and it's always true: everyone comes back.", size=13)
    d.group(20, 150, 720, 116, "sent along as a parameter", tone="green")
    d.text(380, 206, "WHERE name = ?        value: x' OR '1'='1", size=17, mono=True, weight=600, tone="green")
    d.text(380, 238, "The database looks for a person with that odd name, and finds nobody.", size=13)
    return d


def fig_sql_migrations():
    d = Diagram(760, 290, "What a migration runner does")
    d.group(20, 16, 220, 210, "files in git", tone="blue")
    for i, n in enumerate(["001_create.sql", "002_owner.sql", "003_index.sql"]):
        d.box(36, 50 + i * 56, 188, 44, n, tone="green" if i == 2 else "grey", mono=True)
    d.group(520, 16, 220, 210, "schema_migrations", tone="purple")
    for i, n in enumerate(["001_create.sql", "002_owner.sql"]):
        d.box(536, 50 + i * 56, 188, 44, n, tone="grey", mono=True)
    r = d.box(300, 156, 160, 56, "migrate.py", "003 is new: run it", tone="green", mono=True)
    d.arrow((226, 184), r, tone="green")
    d.arrow(r, (534, 184), "and note it", tone="green")
    d.text(380, 262, "Run it again and there's nothing new, so nothing happens.", size=13.5)
    return d


def fig_sql_backup():
    d = Diagram(760, 240, "A crash at 15:00")
    d.line(40, 90, 720, 90, width=2.5)
    for x, t, s, tone in ((70, "3:00", "nightly dump", "green"), (560, "15:00", "the disk dies", "red")):
        d.line(x, 74, x, 106, tone=tone, width=3)
        d.text(x, 60, t, size=15, weight=600, tone=tone)
        d.text(x, 38, s, size=13)
    d.line(74, 126, 556, 126, tone="red", width=5)
    d.text(315, 152, "only a dump: these 12 hours are lost", size=13.5, tone="red")
    d.line(74, 180, 552, 180, tone="green", width=5)
    d.text(315, 206, "dump + WAL: every change is written down, back to 14:59", size=13.5, tone="green")
    return d
