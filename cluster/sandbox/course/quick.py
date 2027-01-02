"""Quick study: 2 to 15 minutes on a phone, drawn from the same lessons and kept on the same record as the courses.

Most items make themselves from a course's lessons: words (flashcards), pieces of commands, quiz questions,
the idea of each lesson, and its short videos. course/academy/courses/<id>/quick.yaml adds scenarios and commands to type.
A new course gets all of this by existing.

What you know is a box per item. Right moves it up a box, and each box waits longer: a day, 3 days, a week, and so on.
Wrong puts it back to the start, and something you keep getting wrong also climbs in smaller steps.
Questions you miss in a lesson quiz, test or exam join the queue by themselves (see `missed`).
Exam questions that no lesson shows are never used here, so an exam stays an exam.
"""
import hashlib, os, random, time
from datetime import date, datetime

import yaml

import academy as A

GAPS = [600, 86400, 3 * 86400, 7 * 86400, 16 * 86400, 35 * 86400, 90 * 86400]   # wait after landing in box 0, 1, 2...
KNOWN = 4                      # from this box on, you've remembered it for over two weeks: "in long-term memory"
SHORT = 11 * 60                # a video segment up to this long counts as short
STREAK_AT = 5                  # this many answers make a day count for the streak
XP_DAY = 10
KINDS = ("card", "piece", "quiz", "command", "scenario", "idea")
MODES = {                      # what a session is made of: (kinds, how many)
    "five": (KINDS, 8), "review": (KINDS, 12), "cards": (("card",), 12), "quiz": (("quiz", "piece"), 6),
    "commands": (("command", "piece"), 8), "scenarios": (("scenario",), 3), "ideas": (("idea",), 4), "daily": (("quiz", "command", "scenario"), 1),
}

A.SCHEMA += """
create table if not exists quick(course text, item text, box integer, due integer, right integer default 0, wrong integer default 0, at integer, primary key(course, item));
create table if not exists quicklog(at integer, course text, item text, ok integer, mode text);
create index if not exists quicklog_at on quicklog(at);
"""


def _h(s):
    return hashlib.sha256(str(s).encode()).hexdigest()[:10]


def _choices(right, wrong, seed):
    out = [right] + wrong
    random.Random(_h(seed)).shuffle(out)
    return out, out.index(right)


def load():
    """{course: {item id: item}} in the order of the course. The id holds the text's hash, so an edited item starts fresh."""
    out = {}
    for cid, c in A.COURSES.items():
        items = out[cid] = {}
        path = os.path.join(A.ROOT, "courses", cid, "quick.yaml")
        extra = (yaml.safe_load(open(path, encoding="utf-8")) if os.path.exists(path) else None) or {}
        pieces = [(m["id"], l["id"], s["run"], str(p[0]), str(p[1])) for m in c["modules"] for l in m["lessons"]
                  for s in l["steps"] if s.get("run") and "\n" not in s["run"] and len(s["run"]) < 70 for p in s.get("parts") or []]
        mods = [m["id"] for m in c["modules"]]
        known = (c["path"] or {}).get("known", [])      # nothing is asked from what you said you know
        for x in (extra.get("scenarios") or []) + (extra.get("commands") or []):
            if x.get("module") not in mods:
                A.PROBLEMS.append(f"{cid} quick.yaml: unknown module {x.get('module')} ({x.get('title') or x.get('ask')})")
        for m in [m for m in c["modules"] if m["id"] not in known]:
            base = {"module": m["id"], "topic": m["title"]}
            for l in m["lessons"]:
                b = base | {"lesson": l["id"], "from": l["title"]}
                items[f"idea|{l['id']}"] = b | {"kind": "idea", "title": l["title"], "big": l["big"], "like": l["like"], "remember": l["remember"]}
                for w, mean in l["words"]:
                    items[f"card|{l['id']}|{_h(w)}"] = b | {"kind": "card", "front": w, "back": mean}
                seen = set()
                for mid, lid, cmd, piece, mean in pieces:
                    if lid != l["id"] or piece in seen or piece == cmd:
                        continue
                    seen.add(piece)
                    rnd = random.Random(_h(cmd + piece))
                    near = [p[4] for p in pieces if p[0] == mid and p[4] != mean and p[3] != piece]
                    wrong = rnd.sample(sorted(set(near)), min(3, len(set(near))))
                    if len(wrong) == 3:
                        ch, i = _choices(mean, wrong, cmd + piece)
                        items[f"piece|{l['id']}|{_h(cmd + piece)}"] = b | {"kind": "piece", "cmd": cmd, "piece": piece, "q": f"What does `{piece}` do here?",
                                                                         "choices": ch, "answer": i, "why": f"`{piece}`: {mean}"}
                for q in l["quiz"]:
                    items[f"quiz|{l['id']}|{_h(q['q'])}"] = b | {"kind": "quiz"} | q
            last = m["lessons"][-1]
            tail = base | {"lesson": last["id"], "from": m["title"]}
            for x in extra.get("commands") or []:
                if x.get("module") == m["id"]:
                    it = tail | {"kind": "command", "q": x["ask"], "accept": x["accept"], "show": x["show"], "why": x["why"]}
                    A._prep_question(f"{cid} quick.yaml", it, A.PROBLEMS)
                    items[f"command|{m['id']}|{_h(x['ask'])}"] = it
            for x in extra.get("scenarios") or []:
                if x.get("module") == m["id"]:
                    ch, i = _choices(x["choices"][0], x["choices"][1:], x["title"] + x["q"])
                    items[f"scenario|{m['id']}|{_h(x['title'])}"] = tail | {"kind": "scenario", "title": x["title"], "setup": x["setup"], "q": x["q"],
                                                                          "choices": ch, "answer": i, "why": x["why"], "steps": x["steps"]}
    return out


ITEMS = load()


def _public(cid, iid, row=None, ahead=False):
    """What the page gets. Flashcards and ideas show their back at once: you mark those yourself."""
    it = ITEMS[cid][iid]
    out = {k: v for k, v in it.items() if k not in ("answer", "accept", "show", "why", "steps", "_mixed")}
    return out | {"id": iid, "typed": "accept" in it, "box": row["box"] if row else 0, "new": not row, "struggling": bool(row and _hard(row)), "ahead": ahead}


def _hard(r):
    return r["wrong"] >= 2 and r["box"] < KNOWN


def _rows(d, cid):
    return {r["item"]: r for r in d.execute("select * from quick where course=?", (cid,)) if r["item"] in ITEMS[cid]}


def _reached(d, cid):
    """Lessons you've begun, plus the one you're on. From those, new things come up by themselves."""
    parts = {}
    for r in d.execute("select lesson, part from part where course=?", (cid,)):
        parts.setdefault(r["lesson"], set()).add(r["part"])
    nxt = A._next(d, cid, {k: list(v) for k, v in parts.items()})
    here = nxt["ref"] if nxt and nxt["kind"] == "lesson" else None
    return parts, here


def _ok_new(it, parts, here):
    """Is it time for this one? Ideas, words and pieces from the lesson you're on; questions once you've read it."""
    l = it["lesson"]
    if it["kind"] in ("idea", "card"):
        return l in parts or l == here
    if it["kind"] == "piece":
        return "start" in parts.get(l, ())
    if it["kind"] == "quiz":
        return bool({"read", "prove"} & parts.get(l, set()))
    return "start" in parts.get(l, ())                    # commands and scenarios sit at the end of their module


def _today():
    return int(datetime.combine(date.today(), datetime.min.time()).timestamp())


def _mix(ids, n, kinds_of):
    """Take turns between kinds, so a session isn't eight flashcards in a row."""
    by, out = {}, []
    for i in ids:
        by.setdefault(kinds_of[i]["kind"], []).append(i)
    while len(out) < n and any(by.values()):
        for ks in by.values():
            if ks and len(out) < n:
                out.append(ks.pop(0))
    return out


def session(cid, mode, module=None):
    kinds, n = MODES[mode]
    items, now = ITEMS[cid], int(time.time())
    if module and (cid, module) not in A.MODULE:
        raise KeyError(module)
    with A.Store() as d:
        rows = _rows(d, cid)
        parts, here = _reached(d, cid)
        done_daily = _daily_done(d, cid)
    pool = [i for i, it in items.items() if it["kind"] in kinds and (not module or it["module"] == module)]
    if mode == "daily":
        iid = daily(cid, parts, here)
        return {"items": [] if done_daily or not iid else [_public(cid, iid, rows.get(iid), not _ok_new(items[iid], parts, here))], "mode": mode}
    due = sorted((i for i in pool if i in rows and rows[i]["due"] <= now), key=lambda i: (not _hard(rows[i]), rows[i]["box"], rows[i]["due"]))
    # A topic you picked yourself is open completely. Otherwise only what you've reached.
    new = [i for i in pool if i not in rows and (module or _ok_new(items[i], parts, here))]
    if mode == "review":
        out = _mix(due, n, items)
    else:
        first = _mix(due, n - min(len(new), n // 2), items)
        out = first + _mix(new, n - len(first), items)
        if len(out) < n and mode in ("commands", "scenarios", "quiz") and not module:
            # Near the start there's little to ask yet, so look a bit ahead, in the order of the course.
            out += [i for i in pool if i not in rows and i not in out][: n - len(out)]
        if len(out) < min(n, 4):
            rest = sorted((i for i in pool if i in rows and i not in out), key=lambda i: rows[i]["due"])
            out += rest[: n - len(out)]
    if mode == "five":                                     # a new idea opens the session, before questions about it
        out.sort(key=lambda i: items[i]["kind"] != "idea")
    ahead = lambda i: i not in rows and not module and not _ok_new(items[i], parts, here)
    return {"items": [_public(cid, i, rows.get(i), ahead(i)) for i in out], "mode": mode}


def daily(cid, parts, here):
    """One question per day, the same one all day."""
    pool = [i for i, it in ITEMS[cid].items() if it["kind"] in MODES["daily"][0]]
    open_ = [i for i in pool if _ok_new(ITEMS[cid][i], parts, here)] or [i for i in pool if ITEMS[cid][i]["module"] == ITEMS[cid][pool[0]]["module"]]
    return min(open_, key=lambda i: _h(date.today().isoformat() + i)) if open_ else None


def _daily_done(d, cid):
    return bool(d.execute("select 1 from quicklog where course=? and mode='daily' and at>=?", (cid, _today())).fetchone())


def _store(d, cid, iid, ok, now):
    r = d.execute("select * from quick where course=? and item=?", (cid, iid)).fetchone()
    box, wrong, right = (r["box"], r["wrong"], r["right"]) if r else (0, 0, 0)
    if not ok:
        box, wrong = 0, wrong + 1
    else:
        right += 1
        # Seen again before it was due: nice, but it proves little, so it doesn't climb.
        if not r or now >= r["due"]:
            box = min(len(GAPS) - 1, box + 1)
    keep = bool(r and ok and now < r["due"])
    gap = GAPS[box] // (2 if ok and wrong >= 2 and box > 0 else 1)
    due = r["due"] if keep else now + gap
    d.execute("insert into quick values(?,?,?,?,?,?,?) on conflict(course, item) do update set box=excluded.box, due=excluded.due, "
              "right=excluded.right, wrong=excluded.wrong, at=excluded.at", (cid, iid, box, due, right, wrong, now))
    return box, due


def missed(cid, questions):
    """Called with the questions got wrong in a quiz, test or exam. The ones that lessons show come up for review."""
    now, want = int(time.time()), {_h(q["q"]) for q in questions}
    ids = [i for i, it in ITEMS.get(cid, {}).items() if it["kind"] == "quiz" and i.rsplit("|", 1)[1] in want]
    if ids:
        with A.Store() as d:
            for i in ids:
                _store(d, cid, i, False, now)


A.MISSED = missed


def act_answer(b):
    cid, iid, mode = b["course"], b["item"], b.get("mode", "")
    it, now = ITEMS[cid][iid], int(time.time())
    if mode not in MODES:
        raise ValueError(mode)
    if it["kind"] in ("card", "idea"):
        ok, out = bool(b["known"]), {}
    else:
        ok = A._mark(it, b.get("answer"))
        out = {"answer": it.get("answer"), "show": it.get("show"), "why": it["why"], "steps": it.get("steps")}
    with A.Store() as d:
        box, due = _store(d, cid, iid, ok, now)
        d.execute("insert into quicklog values(?,?,?,?,?)", (now, cid, iid, int(ok), mode))
        n = d.execute("select count(*) from quicklog where at>=?", (_today(),)).fetchone()[0]
    if n == STREAK_AT:
        A._log("quick", f"{cid}/{date.today().isoformat()}", XP_DAY)
    return out | {"ok": ok, "box": box, "due": due, "today": n, "streak_now": n == STREAK_AT}


def listen(cid, module=None):
    """Short texts to have read aloud: the idea of each lesson, what it's like, and what to remember."""
    with A.Store() as d:
        parts, here = _reached(d, cid)
    out = []
    for m in A.COURSES[cid]["modules"]:
        for l in m["lessons"]:
            if (m["id"] == module) if module else (l["id"] in parts or l["id"] == here):
                out.append({"lesson": l["id"], "title": l["title"], "topic": m["title"], "text": [l["big"], l["like"], *l["remember"]]})
    return {"items": out if module else out[::-1]}                # without a topic: the newest first


def videos(cid, module=None):
    with A.Store() as d:
        parts, here = _reached(d, cid)
    out, seen = [], set()
    for m in A.COURSES[cid]["modules"]:
        for l in m["lessons"]:
            for v in l["watch"]:
                n, key = (v["to"] - v.get("from", 0)) if v.get("to") else None, (v["yt"], v.get("from", 0))
                if n and n <= SHORT and key not in seen and (not module or m["id"] == module):
                    seen.add(key)
                    out.append({k: v.get(k) for k in ("yt", "title", "by", "from", "to", "why")} | {"secs": n, "lesson": l["id"], "from_lesson": l["title"], "topic": m["title"],
                               "module": m["id"], "reached": l["id"] in parts or l["id"] == here})
    out.sort(key=lambda v: not v["reached"])
    return {"items": out}


def coming(d, cid):
    """What's open to hand in now, and the next tests and exams, with how many lessons are left before each."""
    c = A.COURSES[cid]
    if c["path"]:
        ps = {}
        for r in d.execute("select lesson, part from part where course=?", (cid,)):
            ps.setdefault(r["lesson"], []).append(r["part"])
        left, out = 0, []
        for x in A.path_items(d, cid, ps):
            if x["kind"] == "lesson":
                left += not x["done"]
            elif not x["done"]:
                out.append({k: x[k] for k in ("kind", "ref", "title")} | {"left": left})
        return {"now": [x for x in out if not x["left"]], "next": [x for x in out if x["left"]][:3]}
    tasks = {r["ref"] for r in d.execute("select ref from task where course=?", (cid,))}
    handed = {r["ref"] for r in d.execute("select ref from report where course=? and handed is not null", (cid,))}
    best = {}
    for r in A._attempts(d, cid):
        if r["submitted"] and r["score"] is not None:
            best[(r["kind"], r["ref"])] = max(best.get((r["kind"], r["ref"]), 0), r["score"])
    parts = {}
    for r in d.execute("select lesson, part from part where course=?", (cid,)):
        parts.setdefault(r["lesson"], set()).add(r["part"])
    left, out = 0, []
    for m in c["modules"]:
        left += sum(bool(A._left(parts.get(l["id"], ()))) for l in m["lessons"])
        if best.get(("test", m["id"]), 0) < A.TEST_PASS:
            out.append({"kind": "test", "ref": m["id"], "title": f"Module test: {m['title']}", "left": left})
        for h in c["homework"]:
            n = sum(f"h:{h['id']}#{t['id']}" in tasks for t in h["tasks"])
            if h["after"] == m["id"] and n < len(h["tasks"]):
                out.append({"kind": "homework", "ref": h["id"], "title": f"Homework: {h['title']}", "left": left, "part": [n, len(h["tasks"])]})
        out += [{"kind": "report", "ref": r["id"], "title": f"Lab report: {r['title']}", "left": left} for r in c["reports"] if r["after"] == m["id"] and r["id"] not in handed]
        out += [{"kind": "exam", "ref": e["id"], "title": e["title"], "left": left} for e in c["exams"][:-1] if e["after"] == m["id"] and best.get(("exam", e["id"]), 0) < e["pass"]]
    if any(f"p#{t['id']}" not in tasks for t in c["project"]["tasks"]):
        out.append({"kind": "project", "ref": "", "title": f"Final project: {c['project']['title']}", "left": left})
    e = c["exams"][-1]
    if best.get(("exam", e["id"]), 0) < e["pass"]:
        out.append({"kind": "exam", "ref": e["id"], "title": e["title"], "left": left})
    return {"now": [x for x in out if not x["left"]], "next": [x for x in out if x["left"]][:3]}


def overview(cid):
    """For the phone's home page and the course page."""
    items, now = ITEMS[cid], int(time.time())
    with A.Store() as d:
        rows, day = _rows(d, cid), _today()
        parts, here = _reached(d, cid)
        n, ok = d.execute("select count(*), coalesce(sum(ok), 0) from quicklog where course=? and at>=?", (cid, day)).fetchone()
        week = d.execute("select date(at, 'unixepoch', 'localtime') d, count(*) n, sum(ok) ok from quicklog where course=? and at>=? group by d", (cid, day - 6 * 86400)).fetchall()
        came, done = coming(d, cid), _daily_done(d, cid)
    due = [i for i, r in rows.items() if r["due"] <= now]
    new = [i for i, it in items.items() if i not in rows and _ok_new(it, parts, here)]
    mem = {}
    for m in A.COURSES[cid]["modules"]:
        ids = [i for i, it in items.items() if it["module"] == m["id"]]
        mem[m["id"]] = {"seen": sum(i in rows for i in ids), "known": sum(i in rows and rows[i]["box"] >= KNOWN for i in ids), "of": len(ids)}
    hard = {}
    for i, r in rows.items():
        if _hard(r):
            hard.setdefault(items[i]["lesson"], []).append(i)
    hard = [{"lesson": l, "title": items[ids[0]]["from"], "module": items[ids[0]]["module"], "n": len(ids)} for l, ids in sorted(hard.items(), key=lambda x: -len(x[1]))[:3]]
    # The one thing to suggest: what's fading first, then something new, then a scenario to think about.
    if len(due) >= 5:
        pick = {"mode": "review", "title": "Bring back what's fading", "about": f"{len(due)} things are due again."}
    elif new:
        pick = {"mode": "five", "title": A.LESSON[(cid, here)][1]["title"] if here else "Five minutes, mixed", "about": "One idea, a few words and some questions from where you are."}
    else:
        pick = {"mode": "scenarios", "title": "What would you do?", "about": "Three short situations from real work."}
    later = sorted(r["due"] for r in rows.values() if r["due"] > now)
    return {"due": len(due), "new": len(new), "today": n, "today_ok": ok, "daily_done": done, "week": [dict(r) for r in week], "memory": mem, "hard": hard,
            "suggest": pick, "next_due": later[0] if later else None, "coming": came, "streak_at": STREAK_AT}


def get(path, q):
    """GET /api/quick/<course>[/session?mode=&module= | /listen?module= | /videos?module=]"""
    p = [x for x in path.split("/") if x]
    cid, module = p[0], (q.get("module") or [""])[0] or None
    ITEMS[cid]
    if len(p) == 1:
        return overview(cid)
    if p[1] == "session":
        return session(cid, (q.get("mode") or ["five"])[0], module)
    if p[1] == "listen":
        return listen(cid, module)
    if p[1] == "videos":
        return videos(cid, module)
    raise KeyError(path)


ACTIONS = {"quick-answer": act_answer}
