"""Progress you can see: XP and levels, missions, skills, achievements, bosses and today's quick missions.

It sits on top of the course and never decides what you may open. Everything is worked out from what you've
really finished, and kept in the same database as the degree program (/work/.course/academy.db):

  xp      one row per thing you did (kind, ref) with the XP it paid. A row is the proof that it's paid: doing the
          same thing again adds nothing. Your total, and each skill, is a sum over these rows.
  unlock  the moments: a level, a rank, a step in a skill, an achievement, a boss. `seen` is set once the page
          has shown it, so it's celebrated once, on whichever device you're on.

  missions.txt   a name and a result for every lesson, which is how the pages present it
  drills.yaml    the quick missions: 5 minutes, good on a phone, each explains what it needs

Level = how much you've done. Rank = what you've proved (bosses). Skills = how much of a subject you've finished.
server.py calls `pay` for every event and `view` for every page. Missing a day never costs anything.
"""
import os, random, time
from datetime import date, datetime

import yaml

import academy as A

HERE = os.path.dirname(os.path.abspath(__file__))
PROBLEMS = []

A.SCHEMA += """
create table if not exists xp(kind text, ref text, xp integer, skill text, at integer, primary key(kind, ref));
create index if not exists xp_at on xp(at);
create table if not exists unlock(kind text, id text, at integer, seen integer default 0, primary key(kind, id));
"""

# ---------- skills ----------

SKILLS = [("linux", "Linux and operating systems"), ("net", "Networking"), ("git", "Git and version control"), ("code", "Python and scripting"),
          ("docker", "Docker and containers"), ("k8s", "Kubernetes"), ("ci", "CI/CD"), ("cloud", "Cloud infrastructure"),
          ("iac", "Infrastructure as code"), ("observe", "Monitoring and observability"), ("security", "Security"), ("arch", "System architecture and data")]
SKILL_NAME = dict(SKILLS)
TIERS = [(0.0001, "Started"), (0.06, "Familiar"), (0.2, "Working"), (0.45, "Skilled"), (0.75, "Advanced"), (0.95, "Mastered")]   # share of the subject finished
MOD_SKILL = {"start": "linux", "devops": "arch", "linux": "linux", "bash": "code", "python": "code", "git": "git", "net": "net", "docker": "docker", "containers": "docker",
             "sql": "arch", "k8s": "k8s", "cloud": "cloud", "observe": "observe", "ci": "ci", "iac": "iac", "security": "security", "backups": "arch", "sre": "observe",
             "projects": "arch", "capstone": "arch",
             "projects/container": "docker", "projects/database": "arch", "projects/pipeline": "ci", "projects/cluster": "k8s", "projects/watch": "observe",
             "capstone/gitops": "ci", "capstone/metrics": "observe", "capstone/sealed": "security"}
COURSE_SKILL = {"linux1": {"": "linux", "scripting": "code", "network": "net"}}     # by module; "" is the rest of the course
CURRICULUM = ("lesson", "quiz", "task", "module", "challenge", "boss", "bossquiz", "academy")      # what a skill is measured by

# ---------- what it pays ----------

DRILL_XP, DAILY_XP, DAILY_ALL = 25, {"recall": 10, "drill": 10, "hands": 15}, 15
RECALL_AT = 8
S = None                     # server.py hands itself over in `mount`: its content and its rates


def level_of(xp):
    """-> level, XP into it, XP it takes. Each level takes 50 more than the one before."""
    level, need = 1, 100
    while xp >= need:
        xp -= need
        level += 1
        need = 100 + (level - 1) * 50
    return level, xp, need


def _topic_skill(key):
    return MOD_SKILL.get(key) or MOD_SKILL.get(key.split("/")[0])


def _course_skill(cid, mid):
    by = COURSE_SKILL.get(cid, {})
    return by.get(mid, by.get("", "linux"))


def skill_of(kind, ref):
    try:
        if kind in ("lesson", "quiz", "task", "module", "boss", "bossquiz"):
            return _topic_skill(ref.split("#")[0])
        if kind == "challenge":
            return _topic_skill(S.CHALLENGE[ref]["module"])
        if kind == "card":
            return _topic_skill(S.CARDS[ref]["module"])
        if kind == "gym":
            return {"containers": "docker"}.get(ref.split("/")[0]) or _topic_skill(ref.split("/")[0])
        if kind == "drill":
            return DRILL[ref]["skill"]
        if kind == "academy":
            return _course_skill(ref.split("/")[0], _academy_module(ref))
    except (KeyError, IndexError, StopIteration):
        pass
    return None


def _academy_module(ref):
    """linux1/story/start, linux1/l:story#0, linux1/h:hw1#2, linux1/p#1, linux1/test/what, linux1/exam/final ... -> the module it belongs to"""
    cid, rest = ref.split("/", 1)
    c = A.COURSES[cid]
    if "#" in rest:
        kind, _, rid = rest.split("#")[0].partition(":")
        return A.LESSON[(cid, rid)][0]["id"] if kind == "l" else next(h["after"] for h in c["homework"] if h["id"] == rid) if kind == "h" else ""
    a, b = rest.split("/")
    if (cid, a) in A.LESSON and b in A.PARTS:
        return A.LESSON[(cid, a)][0]["id"]
    return b if a in ("test", "mastery") else ""


# ---------- missions ----------

def load_missions():
    out = {}
    for n, line in enumerate(open(os.path.join(HERE, "missions.txt"), encoding="utf-8"), 1):
        if line.strip() and not line.startswith("#"):
            p = [x.strip() for x in line.split("|")]
            if len(p) != 3 or not all(p) or p[0] in out:
                PROBLEMS.append(f"missions.txt:{n}: needs a new lesson key | name | result")
                continue
            out[p[0]] = {"name": p[1], "result": p[2]}
    return out


def _lesson_parts(key):
    """Everything that pays in a lesson: {(kind, ref): XP}."""
    if key in S.LESSONS:
        l = S.LESSONS[key][1]
        out = {("lesson", key): S.XP["lesson"]} | {("task", f"{key}#{t['id']}"): S.XP["task"] for t in l.get("tasks", [])}
        return out | ({("quiz", key): S.XP["question"] * len(l["quiz"])} if l.get("quiz") else {})
    cid, lid = key.split("/")
    l = A.LESSON[(cid, lid)][1]
    return {("academy", f"{cid}/{lid}/{p}"): A.XP["part"] for p in ("start", "watch", "read")} | {("academy", f"{cid}/{lid}/prove"): A.XP["quiz"]} \
        | {("academy", f"{cid}/l:{lid}#{t['id']}"): A.XP["lab"] for t in l["lab"]["tasks"]}


def mount(server):
    """Called once by server.py when the content is loaded."""
    global S, MISSIONS, PARTS_OF, POOL, DRILLS, DRILL
    S = server
    MISSIONS = load_missions()
    keys = list(S.LESSONS) + [f"{c}/{l}" for c, l in A.LESSON]
    PROBLEMS.extend(f"missions.txt: no line for lesson {k}" for k in keys if k not in MISSIONS)
    PROBLEMS.extend(f"missions.txt: there's no lesson {k}" for k in MISSIONS if k not in keys)
    PARTS_OF = {k: _lesson_parts(k) for k in keys}
    DRILLS = load_drills()
    DRILL = {d["id"]: d for d in DRILLS}
    pool = {}                                     # everything a skill is measured by, with what it pays
    for parts in PARTS_OF.values():
        pool.update(parts)
    pool |= {("module", m["id"]): S.XP["module"] for m in S.COURSE} | {("challenge", c["id"]): S.CH_XP[c["level"]] for c in S.CHALLENGES}
    for mid in S.BOSS_TASK:
        pool |= {("boss", mid): 150, ("bossquiz", mid): 50}
    for cid, c in A.COURSES.items():
        for m in c["modules"]:
            pool |= {("academy", f"{cid}/test/{m['id']}"): A.XP["test"], ("academy", f"{cid}/mastery/{m['id']}"): A.XP["mastery"]}
        pool |= {("academy", f"{cid}/h:{h['id']}#{t['id']}"): A.XP["homework"] for h in c["homework"] for t in h["tasks"]}
        pool |= {("academy", f"{cid}/report/{r['id']}"): A.XP["report"] for r in c["reports"]}
        pool |= {("academy", f"{cid}/p#{t['id']}"): A.XP["project"] for t in c["project"]["tasks"]}
        pool |= {("academy", f"{cid}/exam/{e['id']}"): A.XP["exam"] for e in c["exams"]}
        pool |= {("academy", f"{cid}/stage/{c['path']['test']['id']}"): A.XP["exam"]} if c["path"] else {}
        pool |= {("academy", f"{cid}/boss/{b['id']}"): A.XP["boss"] for b in c["bosses"]}
    POOL = {s: 0 for s in SKILL_NAME}
    for (kind, ref), xp in pool.items():
        s = skill_of(kind, ref)
        if s not in POOL:
            PROBLEMS.append(f"game: {kind} {ref} has no skill")
        else:
            POOL[s] += xp


def public():
    """The part that never changes, for /api/course."""
    return {"missions": {k: m | {"xp": sum(PARTS_OF[k].values()), "skill": skill_of(*next(iter(PARTS_OF[k])))} for k, m in MISSIONS.items() if k in PARTS_OF}, "rates": A.XP, "drill_xp": DRILL_XP,
            "drills": [{k: d[k] for k in ("id", "skill", "title", "minutes", "story", "learn")} | {"steps": [_pub_step(s) for s in d["steps"]]} for d in DRILLS]}


# ---------- the ledger ----------

def _cap(kind, ref, xp):
    """The most one thing can ever pay. Most things pay once. A few pay in parts."""
    if kind == "quiz":
        return S.XP["question"] * len(S.LESSONS[ref][1].get("quiz", []))
    if kind == "vquiz":
        return S.XP["question"] * len(S.VIDEO[ref]["quiz"])
    if kind == "challenge":
        return S.CH_XP.get(S.CHALLENGE[ref]["level"], 30) + S.GOLD_BONUS
    return {"card": 10, "reps": 60}.get(kind, xp)        # reps: ref is the day


def _pay(d, kind, ref, xp, cap, at=None):
    have = d.execute("select xp from xp where kind=? and ref=?", (kind, ref)).fetchone()
    add = max(0, min(xp, cap - (have["xp"] if have else 0)))
    if add:
        d.execute("insert into xp values(?,?,?,?,?) on conflict(kind, ref) do update set xp=xp+excluded.xp", (kind, ref, add, skill_of(kind, ref), at or int(time.time())))
    return add


def pay(kind, ref, xp):
    """-> what it really paid: 0 if this was paid before."""
    if xp <= 0:
        return 0
    with A.Store() as d:
        return _pay(d, kind, ref, xp, _cap(kind, ref, xp))


def start(p):
    """Once per start of the server. The first time ever: take over the XP earned before the ledger existed.
    Every time: make sure that all finished work in the degree program is paid, at today's rates."""
    with A.Store() as d:
        if not d.execute("select 1 from unlock where kind='meta' and id='imported'").fetchone():
            old = {}
            for e in p["events"]:
                if e.get("xp", 0) > 0:
                    x = old.setdefault((e["kind"], e["ref"]), [0, e["t"]])
                    x[0] += e["xp"]
            for (kind, ref), (xp, at) in old.items():
                d.execute("insert or ignore into xp values(?,?,?,?,?)", (kind, ref, xp, skill_of(kind, ref), at))
            d.execute("insert into unlock values('meta', 'imported', ?, 1)", (int(time.time()),))
            lvl = level_of(sum(xp for xp, _ in old.values()))[0]        # you already had this level: nothing to celebrate
            d.execute("insert or ignore into unlock values('level', ?, ?, 1)", (str(lvl), int(time.time())))
        owed = []
        for r in d.execute("select * from part where part<>'do'").fetchall():      # "do" is paid by its lab tasks
            owed.append((f"{r['course']}/{r['lesson']}/{r['part']}", A.XP["quiz" if r["part"] == "prove" else "part"], r["at"]))
        for r in d.execute("select * from task").fetchall():
            owed.append((f"{r['course']}/{r['ref']}", A.XP[{"l": "lab", "h": "homework", "p": "project"}[r["ref"][0]]], r["at"]))
        for r in d.execute("select * from report where handed is not null").fetchall():
            owed.append((f"{r['course']}/report/{r['ref']}", A.XP["report"], r["handed"]))
        for r in d.execute("select * from attempt where submitted is not null and kind<>'quiz' order by id").fetchall():
            try:
                if (r["score"] or 0) >= A._spec(r["course"], r["kind"], r["ref"])["pass"]:
                    owed.append((f"{r['course']}/{r['kind']}/{r['ref']}", A.XP[r["kind"]], r["submitted"]))
            except (KeyError, StopIteration):
                pass                                # a module or boss that isn't in the course any more
        for ref, xp, at in owed:
            _pay(d, "academy", ref, xp, xp, at)


# ---------- quick missions ----------

def load_drills():
    path, out, seen = os.path.join(HERE, "drills.yaml"), [], set()
    for d in yaml.safe_load(open(path, encoding="utf-8"))["drills"]:
        w = f"drill {d.get('id')}"
        if not d.get("id") or d["id"] in seen or d.get("skill") not in SKILL_NAME or not all(d.get(k) for k in ("title", "minutes", "story", "learn", "steps")):
            PROBLEMS.append(f"{w}: needs its own id, a skill, title, minutes, story, learn and steps")
            continue
        seen.add(d["id"])
        d["level"] = int(d.get("level", 1))
        for i, s in enumerate(d["steps"]):
            if not s.get("q") or not s.get("why"):
                PROBLEMS.append(f"{w} step {i + 1}: needs q and why")
            if s.get("lines"):
                s["lines"] = s["lines"].rstrip("\n").split("\n")
                if not 1 <= s.get("answer", 0) <= len(s["lines"]):
                    PROBLEMS.append(f"{w} step {i + 1}: answer is the number of a line")
            elif s.get("explain"):
                if len(s["explain"]) < 2:
                    PROBLEMS.append(f"{w} step {i + 1}: explain needs the points of a good answer")
            else:
                A._prep_question(f"{w} step {i + 1}", s, PROBLEMS)
        out.append(d)
    return out


def _pub_step(s):
    kind = "line" if s.get("lines") else "explain" if s.get("explain") else "type" if "accept" in s else "pick"
    return {"kind": kind, "q": s["q"]} | {k: s[k] for k in ("lines", "choices", "code") if s.get(k)}


def _step_ok(s, a):
    if s.get("explain"):
        return isinstance(a, str) and len(a.split()) >= 8
    return A._mark(s, a)


def act_drill_step(b):
    """Look at one answer. Wrong is fine: it explains, and you try again."""
    s = DRILL[b["id"]]["steps"][int(b["step"])]
    ok = _step_ok(s, b.get("answer"))
    if not ok:
        return {"ok": False, "why": "Write at least 8 words, as if you told a colleague." if s.get("explain") else s.get("nudge", "")}
    return {"ok": True, "why": s["why"], "points": s.get("explain"), "show": s.get("show")}


def act_drill_done(b):
    """All steps right: finished. The XP comes once, doing it again later is practice."""
    did, a = b["id"], list(b["answers"])
    steps = DRILL[did]["steps"]
    if len(a) != len(steps) or not all(_step_ok(s, x) for s, x in zip(steps, a)):
        raise ValueError("not finished")
    with S.LOCK:
        p = S.load_progress()
        xp = S.event(p, "drill", did, DRILL_XP)
        p.setdefault("drills", {})[did] = int(time.time())
        S.save_progress(p)
    return {"ok": True, "xp": xp}


def _midnight():
    return int(datetime.combine(date.today(), datetime.min.time()).timestamp())


def _todays_drill(p):
    """The same one all day. Easy ones first, and ones you haven't done. When all are done, the one from longest ago."""
    day, t = date.today().isoformat(), p.get("today") or {}
    if t.get("day") == day and t.get("drill") in DRILL:
        return t["drill"]
    done = p.get("drills", {})
    new = [d for d in DRILLS if d["id"] not in done]
    low = min((d["level"] for d in new), default=0)
    pick = random.Random(day).choice([d["id"] for d in new if d["level"] == low]) if new else min(DRILL, key=lambda i: done.get(i, 0))
    p["today"] = {"day": day, "drill": pick}
    return pick


def today(p):
    """Three optional things for a short session, and what's done of them. Pays each once a day."""
    day, t0, was = date.today().isoformat(), _midnight(), p.get("today")
    drill = _todays_drill(p)
    with A.Store() as d:
        recall = d.execute("select count(*) from quicklog where at>=?", (t0,)).fetchone()[0]
        reps = S.reps_today(p)
        recall = max(recall, (reps or {}).get("n", 0) // 2)
        hands = d.execute("select 1 from xp where at>=? and (kind in ('task','vtask','challenge') or (kind='academy' and (ref like '%#%' or ref like '%/boss/%')))", (t0,)).fetchone() \
            or d.execute("select count(*) from xp where at>=? and kind='gym'", (t0,)).fetchone()[0] >= 5
        paid = {r["ref"] for r in d.execute("select ref from xp where kind='daily' and ref like ?", (day + "/%",))}
    ok = {"recall": recall >= RECALL_AT, "drill": p.get("drills", {}).get(drill, 0) >= t0, "hands": bool(hands)}
    got = 0
    for k, xp in DAILY_XP.items():
        if ok[k] and f"{day}/{k}" not in paid:
            got += S.event(p, "daily", f"{day}/{k}", xp)
    if all(ok.values()) and f"{day}/all" not in paid:
        got += S.event(p, "daily", f"{day}/all", DAILY_ALL)
    return {"drill": drill, "done": ok, "recall": min(recall, RECALL_AT), "recall_of": RECALL_AT, "xp": DAILY_XP, "all_xp": DAILY_ALL}, bool(got) or p["today"] != was


# ---------- achievements ----------

def _achievements(p, d, rows, skills, bosses, stats):
    """(id, group, name, how you get it, how far you are, how far it is)"""
    refs = {}
    for r in rows:
        refs.setdefault(r["kind"], set()).add(r["ref"])
    a, tasks, drills = refs.get("academy", set()), refs.get("task", set()), refs.get("drill", set())
    one = lambda *pre: int(any(t.startswith(pre) for t in tasks))
    course_lab = lambda *ls: int(any(x.startswith(tuple(f"linux1/l:{l}#" for l in ls)) for x in a))
    count = lambda sql: d.execute(sql).fetchone()[0]
    days, back = sorted(stats["days"]), 0
    for x, y in zip(days, days[1:]):
        back = back or int((date.fromisoformat(y) - date.fromisoformat(x)).days >= 7)
    tier = {s["id"]: s["tier"] for s in skills}
    linux_bosses = [b for b in bosses if b["course"] == "linux1"]
    beaten = [b for b in linux_bosses if b["beaten"]]
    both = lambda *ms: sum(bool(stats["bosses"].get(m, {}).get("beaten")) for m in ms) + sum(m in (p.get("modules_done") or {}) for m in ms)
    return [
        ("command", "Firsts", "First terminal command", "Finish a lab task on a real server.", int(bool(tasks) or any("#" in x for x in a)), 1),
        ("script", "Firsts", "First script", "Write a script that the course has checked.", max(course_lab("exitcodes", "first", "decisions"), one("bash/first", "linux/perms", "python/first")), 1),
        ("service", "Firsts", "First service", "Put a program of your own into service.", max(course_lab("units"), one("python/service")), 1),
        ("commit", "Firsts", "First Git commit", "Save your work in a repository.", one("git/"), 1),
        ("container", "Firsts", "First container", "Run a container.", one("docker/", "containers/", "projects/container"), 1),
        ("pipeline", "Firsts", "First CI/CD pipeline", "Write a pipeline that checks your code.", one("ci/why", "ci/actions", "ci/pipeline", "projects/pipeline"), 1),
        ("deploy", "Firsts", "First deployment", "Run an app of your own on the cluster.", one("k8s/desired", "k8s/services", "containers/ship", "projects/cluster"), 1),
        ("infra", "Firsts", "First infrastructure as code", "Build something from a file instead of by hand.", one("iac/"), 1),
        ("incident", "Firsts", "First incident resolved", "Fix something the course broke.", min(1, stats["challenges_solved"]), 1),
        ("act1", "Linux", "Found your feet", "Beat the first boss of Linux 1.", int(any(b["beaten"] for b in linux_bosses[:1])), 1),
        ("acts", "Linux", "Nobody left to call", "Beat all four bosses of Linux 1.", len(beaten), max(1, len(linux_bosses))),
        ("midterm", "Linux", "Halfway", "Pass the midterm exam of Linux 1.", int("linux1/exam/midterm" in a), 1),
        ("final", "Linux", "Linux 1 complete", "Pass the final exam of Linux 1.", int("linux1/exam/final" in a), 1),
        ("stage1", "Linux", "Stage 1 done", "Pass the Stage 1 test on your server.", int("linux1/stage/linux" in a), 1),
        ("linux", "Linux", "Linux mastery", "Bring the Linux skill to Mastered.", tier["linux"], len(TIERS)),
        ("containers", "Specialist", "Containerization specialist", "Finish both container courses and beat their bosses.", both("docker", "containers"), 4),
        ("cluster", "Specialist", "Cluster operator", "Finish the Kubernetes course and beat its boss.", both("k8s"), 2),
        ("automation", "Specialist", "Automation engineer", "Finish CI/CD and Infrastructure as code, and beat their bosses.", both("ci", "iac"), 4),
        ("builder", "Specialist", "Built it yourself", "Finish all five projects.", sum(bool((p["lessons"].get(f"projects/{x}") or {}).get("done")) for x in ("container", "database", "pipeline", "cluster", "watch")), 5),
        ("perfect", "Craft", "Nothing missed", "Get 100% on a module test.", count("select count(*)>0 from attempt where kind='test' and submitted is not null and score>=1"), 1),
        ("nohints", "Craft", "On your own", "Solve 25 lab tasks without opening a hint.", min(25, count("select count(*) from task where ref like 'l:%' and hints=0")), 25),
        ("underpar", "Craft", "Cool head", "Fix three incidents under par.", min(3, stats["golds"]), 3),
        ("stuck", "Craft", "It stayed", "Pass a mastery check, a week after the test.", int(any("/mastery/" in x for x in a)), 1),
        ("memory", "Craft", "Long-term memory", "Still know 50 quick study items after more than two weeks.", min(50, count("select count(*) from quick where box>=4")), 50),
        ("drills", "Craft", "Quick thinker", "Finish 10 quick missions.", min(10, len(drills)), 10),
        ("days10", "Showing up", "Ten days", "Study on 10 days. They don't have to be in a row.", min(10, len(days)), 10),
        ("days50", "Showing up", "Fifty days", "Study on 50 days.", min(50, len(days)), 50),
        ("back", "Showing up", "Back at it", "Come back after a week or more away.", back, 1),
    ]


# ---------- everything for the pages ----------

def _skills(rows):
    have = {s: 0 for s in SKILL_NAME}
    for r in rows:
        if r["kind"] in CURRICULUM and r["skill"] in have:
            have[r["skill"]] += r["xp"]
    out = []
    for sid, name in SKILLS:
        of, xp = POOL[sid], min(have[sid], POOL[sid])
        share = xp / of if of else 0
        tier = sum(share >= t for t, _ in TIERS)
        lo, hi = (TIERS[tier - 1][0] if tier else 0), (TIERS[tier][0] if tier < len(TIERS) else 1)
        out.append({"id": sid, "name": name, "xp": xp, "of": of, "tier": tier, "tiers": len(TIERS), "title": TIERS[tier - 1][1] if tier else "Not started",
                    "next": TIERS[tier][1] if tier < len(TIERS) else None, "left": max(1, int(hi * of - xp + 0.999)) if tier < len(TIERS) else 0,
                    "into": (share - lo) / (hi - lo) if tier < len(TIERS) else 1})
    return out


def course_bosses(d):
    out = []
    for cid, c in A.COURSES.items():
        if not c["bosses"]:
            continue
        ms, tries = A.module_state(d, cid), {}
        for r in A._attempts(d, cid, "boss"):
            tries.setdefault(r["ref"], []).append(r)
        for i, b in enumerate(c["bosses"]):
            rs = tries.get(b["id"], [])
            won = [r for r in rs if r["submitted"] and (r["score"] or 0) >= 1]
            out.append({"course": cid, "id": b["id"], "title": b["title"], "act": b["act"], "n": i + 1, "modules": b["modules"], "minutes": b["minutes"], "goals": len(b["tasks"]), "xp": A.XP["boss"],
                        "plan": not c["path"] or b["id"] in c["path"]["bosses"],
                        "done": sum(ms[m]["core"] for m in b["modules"]), "of": sum(ms[m]["core_of"] for m in b["modules"]),
                        "beaten": won[0]["submitted"] if won else None, "open": next((r["id"] for r in rs if not r["submitted"]), None),
                        "best": max((r["score"] for r in rs if r["score"] is not None), default=None)})
    return out


def rank(stats, n_course, of_course):
    """Rank counts every boss you've beaten: of the topics, and of the full courses."""
    n = stats["topic_bosses"] + n_course
    title, nxt = S.rank_of(n)
    return {"rank": title, "next_rank": nxt, "bosses_beaten": n, "bosses_total": len(S.BOSS_TASK) + of_course}


def view(p, stats):
    """-> (what the pages show, did this change progress.json?)"""
    day, paid = today(p)
    with A.Store() as d:
        rows = d.execute("select * from xp").fetchall()
        bosses = course_bosses(d)
        skills = _skills(rows)
        xp = sum(r["xp"] for r in rows)
        level, into, need = level_of(xp)
        stats |= {"xp": xp, "level": level, "level_xp": into, "level_need": need} | rank(stats, sum(bool(b["beaten"]) for b in bosses), len(bosses))
        ach = [dict(zip(("id", "group", "name", "how", "n", "of"), x)) for x in _achievements(p, d, rows, skills, bosses, stats)]
        now = int(time.time())
        reached = [("level", str(level))] * (level > 1) + [("rank", stats["rank"])] * (stats["bosses_beaten"] > 0) + [("skill", f"{s['id']}:{s['tier']}") for s in skills if s["tier"] > 1] \
            + [("ach", x["id"]) for x in ach if x["n"] >= x["of"]] + [("boss", f"{b['course']}/{b['id']}") for b in bosses if b["beaten"]]
        d.executemany("insert or ignore into unlock values(?,?,?,0)", [(k, i, now) for k, i in reached])
        un = d.execute("select * from unlock where kind<>'meta' order by at").fetchall()
        when = {r["id"]: r["at"] for r in un if r["kind"] == "ach"}
        got = {(r["kind"], r["ref"]): r["xp"] for r in rows}
        recent = [{"kind": r["kind"], "id": r["id"], "at": r["at"]} for r in un]
        t0 = _midnight()
        return {"quick": day, "skills": skills, "bosses": bosses, "achievements": [x | {"at": when.get(x["id"])} for x in ach],
                "fresh": [{"kind": r["kind"], "id": r["id"]} for r in un if not r["seen"]], "recent": recent[-12:][::-1],
                "xp_today": sum(e.get("xp", 0) for e in p["events"] if e["t"] >= t0),
                "earned": {k: v for k, v in ((k, sum(min(got.get(x, 0), of) for x, of in parts.items())) for k, parts in PARTS_OF.items()) if v}}, paid


def gym_done(lab):
    with A.Store() as d:
        return [r["ref"].split("/", 1)[1] for r in d.execute("select ref from xp where kind='gym' and ref like ?", (lab + "/%",))]


def act_seen(b):
    """The page has shown these moments."""
    with A.Store() as d:
        d.executemany("update unlock set seen=1 where kind=? and id=?", [(str(x["kind"]), str(x["id"])) for x in b["items"][:200]])
    return {"ok": True}


ACTIONS = {"drill-step": act_drill_step, "drill-done": act_drill_done, "game-seen": act_seen}
