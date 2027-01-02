#!/usr/bin/env python3
"""Checks XP, levels, missions, achievements, bosses and quick missions against a fresh, temporary database.

    python test-game.py                       run everything (a few seconds; the lab itself isn't needed)
    python test-game.py --copy DIR            also take over a copy of real progress (DIR has progress.json and academy.db)
                                              and check that nothing got lost. Only a copy of the copy is changed.
"""
import json, os, pathlib, shutil, sqlite3, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = tempfile.mkdtemp(prefix="test-game-")
os.environ |= {"SANDBOX": HERE, "WORK": WORK}
sys.path.insert(0, os.path.join(HERE, "course"))
COPY = sys.argv[sys.argv.index("--copy") + 1] if "--copy" in sys.argv else None
DATA = pathlib.Path(WORK, ".course")
DATA.mkdir(exist_ok=True)
DAY = 86400
if COPY:
    for f in ("progress.json", "academy.db"):
        shutil.copy(os.path.join(COPY, f), DATA / f)
else:                                             # progress from before the ledger: it has to survive
    t = int(time.time()) - 9 * DAY
    (DATA / "progress.json").write_text(json.dumps({"lessons": {}, "events": [
        {"t": t, "kind": "task", "ref": "linux/perms#old", "xp": 15}, {"t": t + 5, "kind": "card", "ref": "old-card", "xp": 3},
        {"t": t + 9, "kind": "card", "ref": "old-card", "xp": 5}]}))
before = json.loads((DATA / "progress.json").read_text(encoding="utf-8"))

import academy as A, game as G, server as S                    # noqa: E402

bad = []
def ok(what, cond, more=""):
    print(("ok   " if cond else "FAIL ") + what + (f"   ({more})" if more != "" else ""))
    if not cond: bad.append(what)

def xp(): return S.state()["stats"]["xp"]
def game(): return S.state()["game"]
def gain(fn, *a):
    x = xp(); r = fn(*a); return xp() - x, r
def ach(i): return next(a for a in game()["achievements"] if a["id"] == i)
def direct(kind, ref, n):
    with S.LOCK:
        p = S.load_progress(); got = S.event(p, kind, ref, n); S.save_progress(p)
    return got

ok("the content loads without problems", S.PROBLEMS == [], S.PROBLEMS[:3])
old = sum(e.get("xp", 0) for e in before["events"])
s0 = S.state()
if COPY:
    ok("no XP is lost when real progress is taken over", s0["stats"]["xp"] >= old, f"{old} before, {s0['stats']['xp']} now")
    now = s0["progress"]
    ok("lessons, settings and the log are as they were", all(now[k] == v for k, v in before.items() if k not in ("events", "today", "seen")) and now["events"][:len(before["events"])] == before["events"])
    src, new = sqlite3.connect(os.path.join(COPY, "academy.db")), sqlite3.connect(DATA / "academy.db")
    tabs = [r[0] for r in src.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%' and name not in ('xp','unlock')")]
    diff = [n for n in tabs if src.execute(f"select * from {n}").fetchall() != new.execute(f"select * from {n}").fetchall()]
    ok("every table of the degree program is as it was", not diff, f"{len(tabs)} tables {diff}")
    src.close(); new.close()
else:
    ok("XP from before the ledger is taken over", s0["stats"]["xp"] == 23, s0["stats"]["xp"])
ok("a level from before isn't celebrated again", s0["stats"]["level"] > G.level_of(old)[0] or not any(f["kind"] == "level" for f in s0["game"]["fresh"]))
S.STARTED = False
ok("a restart doesn't pay again", xp() == s0["stats"]["xp"])

# levels
ok("levels: 0, 99, 100, 249, 250 XP", [G.level_of(n)[0] for n in (0, 99, 100, 249, 250)] == [1, 1, 2, 2, 3], [G.level_of(n) for n in (0, 99, 100, 249, 250)])

# quick missions
d, n_bad = G.DRILLS[0], len(bad)
right = [st["answer"] if "answer" in st else st["show"] if "show" in st else "this is a long enough answer with more than eight words" for st in d["steps"]]
for dd in G.DRILLS:
    for i, st in enumerate(dd["steps"]):
        a = st["answer"] if "answer" in st else st["show"] if "show" in st else "one two three four five six seven eight nine"
        if not G._step_ok(st, a): ok(f"{dd['id']} step {i + 1}: its own answer is right", False, a)
        wrong = (st["answer"] + 1) if "answer" in st else "no"
        if G._step_ok(st, wrong): ok(f"{dd['id']} step {i + 1}: a wrong answer is wrong", False)
ok("quick missions: right answers pass, wrong ones don't", len(bad) == n_bad, f"{len(G.DRILLS)} missions")
pub = json.dumps(G.public()["drills"])
ok("the page isn't sent the answers", '"answer"' not in pub and '"accept"' not in pub and '"why"' not in pub and '"show"' not in pub)
try:
    G.act_drill_done({"id": d["id"], "answers": [None] * len(right)}); ok("unfinished missions are refused", False)
except ValueError: ok("unfinished missions are refused", True)
before_daily = game()["quick"]["drill"]
g, r = gain(G.act_drill_done, {"id": d["id"], "answers": right})
ok("a quick mission pays", r["xp"] == G.DRILL_XP and g == G.DRILL_XP + (G.DAILY_XP["drill"] if before_daily == d["id"] else 0), (g, r["xp"]))
g, r = gain(G.act_drill_done, {"id": d["id"], "answers": right})
ok("the same one again pays nothing", r["xp"] == 0 and g == 0, g)

# today's three
td = G.DRILL[game()["quick"]["drill"]]
ans = [st["answer"] if "answer" in st else st["show"] if "show" in st else "one two three four five six seven eight nine" for st in td["steps"]]
G.act_drill_done({"id": td["id"], "answers": ans})
ok("today's mission is ticked", game()["quick"]["done"]["drill"])
ok("today's mission stays the same all day", game()["quick"]["drill"] == td["id"])

# lessons: a topic lesson, twice, and after a reset
key = next(k for k, (m, l) in S.LESSONS.items() if l.get("tasks") and l.get("quiz"))
task = S.LESSONS[key][1]["tasks"][0]["id"]
a, b = direct("task", f"{key}#{task}", 15), direct("task", f"{key}#{task}", 15)
ok("a lab task pays once", (a, b) == (15, 0), (a, b))
ok("... and it counts as hands-on for today", game()["quick"]["done"]["hands"])
ok("the first lab task unlocks an achievement", ach("command")["at"])
ok("... and it waits to be shown", {"kind": "ach", "id": "command"} in game()["fresh"])
G.act_seen({"items": game()["fresh"]})
ok("... once", game()["fresh"] == [])

# the degree program
cid, lid = "linux1", A.COURSES["linux1"]["modules"][-1]["lessons"][-1]["id"]
with A.Store() as q: had = q.execute("select count(*) from part where course=? and lesson=?", (cid, lid)).fetchone()[0]
if not had:
    for n in ("first", "again"):
        x = direct("academy", f"{cid}/{lid}/prove", A.XP["quiz"])
        ok(f"a passed quiz, {n} time", x == (A.XP["quiz"] if n == "first" else 0), x)
ok("watching pays less than proving", A.XP["part"] < A.XP["quiz"] < A.XP["test"] < A.XP["boss"])

# a boss, with the lab replaced by our own answers
bosses = game()["bosses"]
ok("four bosses, not beaten", [b["beaten"] for b in bosses] == [None] * 4)
bo = bosses[0]
misses = set()                                     # goals our pretend server says no to
A.campus = lambda script, vars_=None, **kw: (1, "still wrong") if script in misses else (0, "")
def fight(win):
    """Start a boss, check a goal, hand it in: the same functions the page uses."""
    misses.clear()
    spec = A._spec(cid, "boss", bo["id"])
    if not win: misses.add(spec["tasks"][-1]["check"])
    a = A.act_begin({"course": cid, "kind": "boss", "ref": bo["id"]})
    r = A.act_goal({"id": a["id"], "goal": spec["tasks"][-1]["id"]})
    if not win: ok("a boss says what it still sees wrong", not r["ok"] and r["out"] == "still wrong")
    out = A.act_submit({"id": a["id"], "answers": []})
    ok("... and explains every goal at the end", all(g.get("why") for g in out["goals"]), f"{out['score']:.0%}")
n0 = S.state()["stats"]; fight(False)
ok("a lost boss pays nothing and doesn't count", S.state()["stats"]["xp"] == n0["xp"] and S.state()["stats"]["bosses_beaten"] == n0["bosses_beaten"])
fight(True); n1 = S.state()["stats"]
ok("a beaten boss pays and counts for the rank", n1["xp"] - n0["xp"] == A.XP["boss"] and n1["bosses_beaten"] == n0["bosses_beaten"] + 1, n1["rank"])
ok("the rank went up", n1["rank"] != n0["rank"])
fresh = {(f["kind"], f["id"]) for f in game()["fresh"]}
ok("level, rank, boss and achievement are ready to show", {"level", "rank", "boss", "ach"} <= {k for k, _ in fresh}, sorted(fresh))
fight(True)
ok("beating it again pays nothing", S.state()["stats"]["xp"] == n1["xp"] and S.state()["stats"]["bosses_beaten"] == n1["bosses_beaten"])
S.STARTED = False
ok("a restart still pays nothing", xp() == n1["xp"])

# the plan: what the stage asks for, and the way through it
plan = A.PROGRAMS[0]
ok("the plan has 6 stages and 236 hours", (len(plan["stages"]), sum(sum(x["hours"].values()) for x in plan["stages"])) == (6, 236))
ok("every lesson is still there, in the plan or as an extra", sum(len(m["lessons"]) for m in A.COURSES[cid]["modules"]) == 54 and len(S.LESSONS) == 118)
def parts_of(d):
    out = {}
    for r in d.execute("select lesson, part from part where course=?", (cid,)): out.setdefault(r["lesson"], []).append(r["part"])
    return out
opt = A.COURSES[cid]["path"]["optional"]
def walk_path():
    """Do whatever comes next, until nothing does. -> the order"""
    order = []
    for _ in range(200):
        with A.Store() as d:
            n = A._next(d, cid, parts_of(d))
            if not n: break
            order.append((n["kind"], n["ref"]))
            t = int(time.time())
            if n["kind"] == "lesson":
                for k in ("start", "read", "do", "prove"): d.execute("insert or ignore into part values(?,?,?,?)", (cid, n["ref"], k, t))
            elif n["kind"] == "homework":
                for k in range(len(next(h for h in A.COURSES[cid]["homework"] if h["id"] == n["ref"])["tasks"])): d.execute("insert or ignore into task values(?,?,?,0)", (cid, f"h:{n['ref']}#{k}", t))
            else:
                d.execute("insert into attempt(course,kind,ref,started,submitted,questions,score) values(?,?,?,?,?,'[]',1)", (cid, n["kind"], n["ref"], t, t))
    return order
with A.Store() as d: keep = {t: [tuple(r) for r in d.execute(f"select * from {t}")] for t in ("part", "task", "attempt", "place")}
order = walk_path()
ok("the way through never leads to an optional lesson", not [r for k, r in order if k == "lesson" and r in opt], len(order))
ok("... never twice to the same thing", len(order) == len(set(order)))
ok("... and ends with the stage test", order[-1] == ("stage", "linux"), order[-1])
with A.Store() as d: done = A.path_state(d, cid, parts_of(d))
ok("then the stage is done", done["passed"] and done["share"] == 1 and done["lessons_done"] == done["lessons"] == 44, done)
with A.Store() as d:
    for t, rows in keep.items():
        d.execute(f"delete from {t}"); [d.execute(f"insert into {t} values({','.join('?' * len(r))})", r) for r in rows]

# the stage test, with the lab replaced by our own answers
def stage(miss):
    misses.clear(); sp = A._spec(cid, "stage", "linux"); misses.update(t["check"] for t in sp["tasks"][:miss])
    return A.act_submit({"id": A.act_begin({"course": cid, "kind": "stage", "ref": "linux"})["id"], "answers": []})
r = stage(2); ok("two missed goals don't pass the stage test", r["score"] < r["pass"], f"{r['score']:.0%}")
g, r = gain(stage, 1); ok("one missed goal passes, and it pays", r["score"] >= r["pass"] and g == A.XP["exam"], (f"{r['score']:.0%}", g))
g, r = gain(stage, 0); ok("... once", g == 0)
ok("... and it unlocks its achievement", ach("stage1")["at"]); misses.clear()

# quizzes: a failed one sends you back to the lesson before the next try
lid2 = next(l["id"] for m in A.COURSES[cid]["modules"] for l in m["lessons"] if l["id"] in opt)
qs = A.LESSON[(cid, lid2)][1]["quiz"]
good = [q["show"] if "accept" in q else q["answer"] for q in qs]; wrong = [None] * len(qs)
quiz = lambda a: A.act_quiz({"course": cid, "lesson": lid2, "answers": a})
def back(sec):                                     # let time pass
    with A.Store() as d: d.execute("update attempt set submitted=submitted-? where course=? and kind='quiz' and ref=?", (sec, cid, lid2))
r = quiz(wrong)
ok("a failed quiz doesn't show the answers", not r["passed"] and all(set(x) == {"right"} for x in r["results"]))
ok("... and says what was missed", r["hold"]["missed"] == list(range(len(qs))))
ok("trying again at once isn't possible", "held" in quiz(good))
back(130); ok("waiting alone isn't enough", "held" in quiz(good))
A.act_place({"course": cid, "lesson": lid2, "part": "prove"}); ok("looking at the quiz page isn't either", "held" in quiz(good))
A.act_place({"course": cid, "lesson": lid2, "part": "read"}); r = quiz(wrong)
ok("after reading it again, the quiz is open", "results" in r)
back(130); A.act_place({"course": cid, "lesson": lid2, "part": "read"}); ok("the second time, the wait is longer", "held" in quiz(good))
back(600); g, r = gain(quiz, good); ok("a passed quiz pays as before", r["passed"] and g == A.XP["quiz"], g)
ok("a passed quiz can be taken again at any time", "results" in quiz(wrong) and "results" in quiz(good))
key3 = [k for k, (m, l) in S.LESSONS.items() if l.get("quiz") and not (S.load_progress()["lessons"].get(k, {}).get("quiz") or {}).get("passed")][-1]
qs = S.LESSONS[key3][1]["quiz"]; good = [q["answer"] for q in qs]
tq = lambda a: S.act_quiz({"lesson": key3, "answers": a})
def tback(sec):
    p = S.load_progress(); p["lessons"][key3]["quiz"]["failed"] -= sec; S.save_progress(p)
r = tq([-1] * len(qs)); ok("topic quizzes: no answers after a failed try, and it's held", all(set(x) == {"right"} for x in r["results"]) and r["hold"])
tback(130); ok("... waiting isn't enough", "held" in tq(good))
S.act_quiz_look({"lesson": key3}); r = tq(good); ok("... after looking at the steps it opens", r.get("passed"))

# project links
pid = plan["projects"][0]["id"]
ok("a project keeps its GitHub link", A.act_repo({"project": pid, "url": "https://github.com/me/app/"})["ok"] and A.repos()[pid] == "https://github.com/me/app")
ok("... and only a GitHub link", not A.act_repo({"project": pid, "url": "javascript:alert(1)"})["ok"] and A.repos()[pid] == "https://github.com/me/app")
A.act_repo({"project": pid, "url": ""}); ok("... which can be removed", pid not in A.repos())

# a hands-on lab and the reps
a, b = direct("gym", "x/y/z", 3), direct("gym", "x/y/z", 3)
ok("a step of a hands-on lab pays once", (a, b) == (3, 0))
day = time.strftime("%Y-%m-%d") + "-test"
got = [G.pay("reps", day, 25) for _ in range(4)]
ok("easy reps pay up to 60 a day", sum(got) == 60, got)

# skills and what can be earned
sk = game()["skills"]
ok("no skill goes past 100%", all(s["xp"] <= s["of"] for s in sk))
for s in G.SKILLS: ok(f"there's something to do for {s[1]}", G.POOL[s[0]] > 0 and any(x["skill"] == s[0] for x in G.DRILLS), G.POOL[s[0]])
with A.Store() as q:
    tot = sum(r[0] for r in q.execute("select xp from xp"))
ok("the level is made of exactly what's in the ledger", tot == xp(), tot)
ok("reading the page changes nothing", json.dumps(S.state()["stats"], sort_keys=True) == json.dumps(S.state()["stats"], sort_keys=True))

shutil.rmtree(WORK, ignore_errors=True)
print(f"\n{len(bad)} problems")
sys.exit(bool(bad))
