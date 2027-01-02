#!/usr/bin/env python3
"""Checks quick study: every stop on the path can be made, every exercise can be solved, and finishing a stop counts once.

    python test-quick.py            a few seconds; needs no server and no lab
    python test-quick.py --show     also print the exercises, to read them through
"""
import os, sys, tempfile, time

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

ok("the content loads without problems", S.PROBLEMS == [], S.PROBLEMS[:3])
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
    lessons = [l["id"] for u in p["units"] for l in u["lessons"]]
    known = (A.COURSES[cid]["path"] or {}).get("known", [])
    ok(f"{cid}: the path has every lesson that isn't known already", lessons == [l["id"] for m in A.COURSES[cid]["modules"] if m["id"] not in known for l in m["lessons"]], len(lessons))

    o = Q.get(cid, {})
    first = o["path"]["next"]
    ok(f"{cid}: there's a first stop", first and first["id"] in p["stops"], first and first["title"])
    xp = S.state()["stats"]["xp"]
    r = Q.act_stop({"course": cid, "stop": first["id"], "right": 3, "of": 4})
    paid = S.state()["stats"]["xp"] - xp
    Q.act_stop({"course": cid, "stop": first["id"], "right": 4, "of": 4})
    ok(f"{cid}: a stop pays once", paid == Q.STOP_XP and S.state()["stats"]["xp"] == xp + paid, paid)
    ok(f"{cid}: and the next one follows", r["next"]["id"] != first["id"] and Q.get(cid, {})["path"]["next"]["id"] == r["next"]["id"], r["next"]["title"])
    b = next(i for i, it in Q.ITEMS[cid].items() if it["kind"] == "build")
    Q.act_answer({"course": cid, "item": b, "mode": "stop", "known": False})
    with A.Store() as d:
        d.execute("update quick set due=? where item=?", (int(time.time()) - 1, b))
    ok(f"{cid}: what you missed is due again", [c["id"] for c in Q.get(cid + "/session", {"mode": ["review"]})["cards"]] == [b])
    t = next(i for i, it in Q.ITEMS[cid].items() if it["kind"] == "command")
    yes, no = (Q.act_answer({"course": cid, "item": t, "mode": "commands", "answer": a})["ok"] for a in (Q.ITEMS[cid][t]["show"], "nonsense"))
    ok(f"{cid}: typed answers are checked", yes and not no)
    for m in Q.MODES:
        cards = Q.session(cid, m, next(u["id"] for u in p["units"]) if m != "review" else None)["cards"]
        ok(f"{cid}: a round of {m}", (cards or m == "review") and not any(map(wrong, cards)), len(cards))
print(f"\n{len(bad)} failed" if bad else "\nAll good.")
sys.exit(bool(bad))
