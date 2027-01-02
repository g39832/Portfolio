#!/usr/bin/env python3
"""Checks quick study: every lesson has a quick version, every stop can be made, every exercise can be solved, finishing a stop
counts once, and nothing done in quick study changes the lessons.

    python test-quick.py            a few seconds; needs no server and no lab
    python test-quick.py --show     also print the exercises, to read them through
"""
import json, os, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ |= {"SANDBOX": HERE, "WORK": tempfile.mkdtemp(prefix="test-quick-")}
os.makedirs(os.path.join(os.environ["WORK"], ".course"))
sys.path.insert(0, os.path.join(HERE, "course"))
import academy as A, quick as Q, server as S                    # noqa: E402

bad = []
def ok(what, cond, more=""):
    print(("ok   " if cond else "FAIL ") + what + (f"   ({more})" if more != "" else ""))
    if not cond: bad.append(what)

def wrong(c):
    """-> what's wrong with one card, or None."""
    f = c["form"]
    if f in ("say", "run"):
        return None if c.get("text") or c.get("list") or c.get("cmd") else "empty"
    if c.get("id") and c["id"] not in Q.ITEMS[cid]:
        return "unknown item"
    if f in ("pick", "gap"):
        ch = c["choices"]
        if not 2 <= len(ch) <= 5 or len(set(ch)) != len(ch) or not 0 <= c["answer"] < len(ch):
            return f"choices {ch}"
        return None if f == "pick" or c["ask"] else "no question"
    if f == "tap":
        hits = [b for b, on in c["bits"] if on and b == c["answer"]]
        return None if len(hits) == 1 and sum(on for _, on in c["bits"]) >= 2 else "can't be tapped"
    if f == "build":
        own, left = Q.tokens(c["cmd"]), list(c["tiles"])
        for t in own:
            if t not in left: return f"tile {t} is missing"
            left.remove(t)
        return None if c["goal"] and " ".join(own) == c["cmd"] and not set(left) & set(own) else "tiles"
    if f == "match":
        a, b = [p[0] for p in c["pairs"]], [p[1] for p in c["pairs"]]
        return None if len(a) >= 3 and len(set(a)) == len(a) and len(set(b)) == len(b) else "pairs"
    return None if f == "type" and Q.ITEMS[cid][c["id"]].get("accept") else f"form {f}"

def lessons_state():
    """Everything the lessons keep: all but quick study's own tables and the XP it pays."""
    with A.Store() as d:
        tables = [r[0] for r in d.execute("select name from sqlite_master where type='table'")]
        own = {t: [tuple(r) for r in d.execute(f"select * from {t}")] for t in tables if t not in ("quick", "quickstop", "quicklog", "xp", "unlock")}
        paid = [tuple(r) for r in d.execute("select * from xp where kind not in ('quick', 'daily')")]
    p = S.load_progress()
    return json.dumps([own, paid, {k: v for k, v in p.items() if k not in ("events", "today")}, {k: v for k, v in A.get("/state/linux1").items() if k != "now"}], default=str, sort_keys=True)

ok("the content loads without problems", S.PROBLEMS == [], S.PROBLEMS[:3])
have = {(b, l) for b, l in Q.LESSON}
want = {(f"t-{m['id']}", l["id"]) for m in S.COURSE for l in m["lessons"]}
every = [(c, l["id"]) for c in A.COURSES for m in A.COURSES[c]["modules"] for l in m["lessons"]]
ok("every topic lesson has a quick version", want <= have, sorted(want - have)[:4] or len(want))
ok("every course lesson has one, on one path", all(((c, l) in have) + ((f"{c}-basics", l) in have) == 1 for c, l in every), len(every))
S.state(); before = lessons_state()
for cid, p in Q.PATH.items():
    faults, few, long_, n = [], [], [], 0
    for _ in range(4):                                  # the exercises are mixed anew each time
        for sid in p["stops"]:
            cards = Q.stop(cid, sid)["cards"]
            asked = [c for c in cards if c["form"] not in ("say", "run")]
            n += len(asked)
            faults += [(sid, c["form"], w) for c in cards if (w := wrong(c))]
            few += [(sid, p["stops"][sid]["title"])] if len(asked) < 2 else []
            long_ += [(sid, len(cards))] if len(cards) > 22 else []
            if "--show" in sys.argv and _ == 0:
                print(f"\n== {sid} {p['stops'][sid]['title']}")
                for c in cards: print("  ", {k: v for k, v in c.items() if k not in ("id", "lesson", "from", "hard", "why", "steps", "see")})
    ok(f"{cid}: every exercise can be solved", not faults, f"{n} looked at {faults[:3]}")
    ok(f"{cid}: every stop asks something", not few, few[:4])
    ok(f"{cid}: no stop is too long", not long_, long_[:4])

    o = Q.get(cid, {})
    first = o["path"]["next"]
    ok(f"{cid}: it starts at its first stop", first and first["id"] == p["units"][0]["lessons"][0]["stops"][0], first and first["title"])
    xp = S.state()["stats"]["xp"]
    r = Q.act_stop({"course": cid, "stop": first["id"], "right": 3, "of": 4})
    paid = S.state()["stats"]["xp"] - xp
    Q.act_stop({"course": cid, "stop": first["id"], "right": 4, "of": 4})
    ok(f"{cid}: a stop pays once", paid == Q.STOP_XP and S.state()["stats"]["xp"] == xp + paid, paid)
    ok(f"{cid}: and the next one follows", r["next"]["id"] != first["id"] and Q.get(cid, {})["path"]["next"]["id"] == r["next"]["id"], r["next"]["title"])
    b = next(i for i, it in Q.ITEMS[cid].items() if it["kind"] in ("build", "card"))
    Q.act_answer({"course": cid, "item": b, "mode": "stop", "known": False})
    with A.Store() as d:
        d.execute("update quick set due=? where item=?", (int(time.time()) - 1, b))
    ok(f"{cid}: what you missed is due again", [c["id"] for c in Q.get(cid + "/session", {"mode": ["review"]})["cards"]] == [b])
    t = next((i for i, it in Q.ITEMS[cid].items() if it["kind"] == "command"), None)
    if t:
        yes, no = (Q.act_answer({"course": cid, "item": t, "mode": "commands", "answer": a})["ok"] for a in (Q.ITEMS[cid][t]["show"], "nonsense"))
        ok(f"{cid}: typed answers are checked", yes and not no)
    for m in Q.MODES:
        cards = Q.session(cid, m, next(u["id"] for u in p["units"]) if m != "review" else None)["cards"]
        ok(f"{cid}: a round of {m}", (cards or m == "review" or not o["kinds"][m]) and not any(map(wrong, cards)), len(cards))
    *most, last = p["stops"]
    with A.Store() as d:                                # all but one are put in directly, which is quicker
        d.executemany("insert or ignore into quickstop values(?,?,?,1,1)", [(cid, s, int(time.time())) for s in most])
    Q.act_stop({"course": cid, "stop": last, "right": 1, "of": 1})
    ok(f"{cid}: the path has an end", Q.get(cid, {})["path"]["next"] is None)
S.state()
after = lessons_state()
ok("quick study changed nothing in the lessons", after == before, next((f"...{before[max(0, i - 80):i + 60]} | {after[max(0, i - 80):i + 60]}" for i, (x, y) in enumerate(zip(before, after)) if x != y), ""))
print(f"\n{len(bad)} failed" if bad else "\nAll good.")
sys.exit(bool(bad))
