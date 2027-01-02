#!/usr/bin/env python3
"""The DevOps course: lessons, quizzes, auto-checked tasks and your progress, next to the terminals.

Runs inside the practice-terminal pod (see start.sh) on 127.0.0.1:7700; nginx in front of it
asks for the login and sends /term/ to the terminals (ttyd).

  course/modules/*.yaml   the course itself (one file per module, in order)
  envs/<lab>/missions.md  missions a task can point at with `mission: <title>` (same checks as `learn`)
  course/feed/*.yaml      the Feed: short cards to scroll on a phone (see README.md)
  course/videos.yaml      Watch-alongs: the videos on the plan, a self-check, and practice for each
  course/roadmap.yaml     the Roadmap: stages, which modules belong to each, and homelab milestones
  /work/.course/progress.json   what you've done (on the lab volume, so it survives restarts)

Checks and "on your cluster" panels only run commands written in the course files, never
anything sent by the browser. They run as the terminal's own user with the lab's environment,
so they can't do anything you couldn't do in that lab's terminal.
"""
import collections, glob, hashlib, json, os, random, shutil, subprocess, sys, threading, time
import academy  # the degree program (course/academy.py)
import quick  # short study on a phone, from the same courses (course/quick.py)
import game  # XP, levels, missions, skills, achievements (course/game.py)
import lessonfile  # the small parts of a step (course/lessonfile.py)
import gym  # Docker gym drills (course/gym.py), page static/gym.html
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

import yaml

SANDBOX = os.environ.get("SANDBOX", "/opt/sandbox")
WORK = os.environ.get("WORK", "/work")
HERE = os.path.dirname(os.path.abspath(__file__))
PROGRESS = os.path.join(WORK, ".course", "progress.json")
LOCK = threading.Lock()
XP = {"task": 15, "question": 5, "lesson": 25, "module": 100, "video": 10, "milestone": 20, "gym": 3}
REVIEW_GAPS = [0, 1, 3, 7]          # days until a missed question comes back, by box


# ---------- course content ----------

def parse_missions(lab):
    """envs/<lab>/missions.md -> {title: {text, hints, check}} (the same format `learn` reads)."""
    path = os.path.join(SANDBOX, "envs", lab, "missions.md")
    out, cur = {}, None
    if not os.path.exists(path):
        return out
    for line in open(path, encoding="utf-8").read().splitlines():
        if line.startswith("## "):
            cur = {"title": line[3:].strip(), "text": [], "hints": [], "check": ""}
            out[cur["title"]] = cur
        elif cur is None:
            continue
        elif line.startswith("hint:"):
            cur["hints"].append(line[5:].strip())
        elif line.startswith("check:"):
            cur["check"] = line[6:].strip()
        elif line.startswith("solve:"):
            continue            # the answer, only for test-labs.py
        else:
            cur["text"].append(line)
    for m in out.values():
        m["text"] = "\n".join(m["text"]).strip()
    return out


MISSIONS = {}


def prep_tasks(where, tasks, lab, problems):
    """Fill in tasks that point at a mission (`mission: <title>`), give each an id, default its lab."""
    for i, t in enumerate(tasks):
        t.setdefault("lab", lab)
        if "mission" in t:
            ms = MISSIONS.setdefault(t["lab"], parse_missions(t["lab"]))
            m = ms.get(t["mission"])
            if not m:
                problems.append(f"{where}: no mission {t['mission']!r} in {t['lab']}")
                continue
            t.setdefault("title", m["title"])
            t.setdefault("text", m["text"])
            t.setdefault("hints", m["hints"])
            t.setdefault("check", m["check"])
        t["id"] = str(i)
        if not t.get("check"):
            problems.append(f"{where} task {i}: no check")


def prep_quiz(where, quiz, problems):
    for q in quiz:
        if not 0 <= q["answer"] < len(q["choices"]):
            problems.append(f"{where}: answer out of range in {q['q']!r}")
            continue
        # Shuffle the choices so the right one isn't always in the same spot. Seeded by the
        # question, so the order stays the same between restarts (and in Review).
        right = q["choices"][q["answer"]]
        order = list(q["choices"])
        random.Random(hashlib.sha256(q["q"].encode()).digest()).shuffle(order)
        q["choices"], q["answer"] = order, order.index(right)


def load_course():
    modules, problems = [], []
    for path in sorted(glob.glob(os.path.join(HERE, "modules", "*.yaml"))):
        mod = yaml.safe_load(open(path, encoding="utf-8"))
        for lesson in mod["lessons"]:
            lesson["key"] = f"{mod['id']}/{lesson['id']}"
            prep_tasks(lesson["key"], lesson.get("tasks", []), mod["lab"], problems)
            prep_quiz(lesson["key"], lesson.get("quiz", []), problems)
        modules.append(mod)
    load_walks(modules, problems)
    return modules, problems


MAX_STEPS = 8          # more than this isn't a small lesson anymore


def load_walks(modules, problems):
    """walks/<module>.yaml: the easy lesson: the big idea, a comparison, new words, short steps
    (say, run, parts, see, check, ask) and what to remember. Kept apart from the module files so
    lesson ids and saved progress never move."""
    by_id = {m["id"]: m for m in modules}
    for path in sorted(glob.glob(os.path.join(HERE, "walks", "*.yaml"))):
        doc = yaml.safe_load(open(path, encoding="utf-8")) or {}
        mod = by_id.get(doc.get("module"))
        if not mod:
            problems.append(f"{os.path.basename(path)}: no module {doc.get('module')!r}")
            continue
        lessons = {l["id"]: l for l in mod["lessons"]}
        for lid, easy in (doc.get("lessons") or {}).items():
            where = f"walk {mod['id']}/{lid}"
            if lid not in lessons:
                problems.append(f"{where}: no such lesson")
                continue
            steps = []
            for st in easy.get("steps") or []:      # `then` holds the next small parts of the same step
                steps += [st, *(x | {"more": True} for x in st.pop("then", []))]
            easy["steps"] = lessonfile.number(steps)
            for k in ("big", "like", "words", "steps", "remember"):
                if not easy.get(k):
                    problems.append(f"{where}: needs {k}")
                if k != "steps":
                    lessons[lid][k] = easy.get(k) or []
            if steps and steps[-1]["groups"] > MAX_STEPS:
                problems.append(f"{where}: {steps[-1]['groups']} steps, keep it to {MAX_STEPS}")
            if any(len(w) != 2 for w in easy.get("words") or []):
                problems.append(f"{where}: each word needs [word, meaning]")
            for i, st in enumerate(steps or []):
                if not st.get("say"):
                    problems.append(f"{where} step {i + 1}: needs say")
                if any(len(pt) != 2 for pt in st.get("parts") or []):
                    problems.append(f"{where} step {i + 1}: each part needs [piece, meaning]")
                if st.get("check") and not st.get("run"):
                    problems.append(f"{where} step {i + 1}: a check needs a run")
                if st.get("ask"):
                    a = st["ask"]
                    if not (a.get("q") and a.get("choices") and 0 <= a.get("answer", -1) < len(a["choices"]) and a.get("why")):
                        problems.append(f"{where} step {i + 1}: ask needs q, choices, answer in range, why")
                    else:
                        prep_quiz(where, [a], problems)
                st.setdefault("lab", mod["lab"])
            lessons[lid]["walk"] = steps or []


COURSE, PROBLEMS = load_course()
LESSONS = {l["key"]: (m, l) for m in COURSE for l in m["lessons"]}
quick.add_topics(COURSE)


# ---------- watch-alongs (videos.yaml) ----------

def load_videos():
    path, problems = os.path.join(HERE, "videos.yaml"), []
    if not os.path.exists(path):
        return [], problems
    vids, seen = yaml.safe_load(open(path, encoding="utf-8")).get("videos", []), set()
    for v in vids:
        where = f"video {v.get('id')}"
        if v.get("id") in seen or not v.get("id"):
            problems.append(f"{where}: missing or repeated id")
        seen.add(v.get("id"))
        if not v.get("links"):
            problems.append(f"{where}: needs at least one link")
        for k in v.setdefault("practice", []):
            if k not in LESSONS:
                problems.append(f"{where}: practice lesson {k!r} doesn't exist")
        prep_tasks(where, v.setdefault("tasks", []), v.get("lab", "linux"), problems)
        prep_quiz(where, v.setdefault("quiz", []), problems)
    return vids, problems


VIDEOS, VIDEO_PROBLEMS = load_videos()
PROBLEMS += VIDEO_PROBLEMS
VIDEO = {v["id"]: v for v in VIDEOS}


# ---------- the Roadmap (roadmap.yaml) ----------

def load_roadmap():
    path, problems = os.path.join(HERE, "roadmap.yaml"), []
    if not os.path.exists(path):
        return [], problems
    stages, mods, seen = yaml.safe_load(open(path, encoding="utf-8")).get("stages", []), {m["id"] for m in COURSE}, set()
    used = set()
    for st in stages:
        where = f"roadmap stage {st.get('id')}"
        for m in st.setdefault("modules", []):
            if m not in mods:
                problems.append(f"{where}: module {m!r} doesn't exist")
            used.add(m)
        for ms in st.setdefault("milestones", []):
            if not ms.get("id") or ms["id"] in seen:
                problems.append(f"{where}: milestone id missing or repeated ({ms.get('id')})")
            seen.add(ms.get("id"))
        st.setdefault("ready", [])
    for m in sorted(mods - used):
        problems.append(f"roadmap: module {m!r} isn't in any stage")
    return stages, problems


ROADMAP, ROADMAP_PROBLEMS = load_roadmap()
PROBLEMS += ROADMAP_PROBLEMS
MILESTONES = {ms["id"] for st in ROADMAP for ms in st["milestones"]}


# ---------- break/fix challenges (challenges.yaml) and outside resources (resources.yaml) ----------

LABS = {"linux", "bash", "python", "sql", "git", "k8s", "net", "containers", "docker", "security", "backups", "ci", "iac", "projects", "pi", "campus"}
CH_XP = {1: 30, 2: 50, 3: 80}       # first solve, by level
GOLD_BONUS = 20                     # first time under par
HINT_PENALTY = 60                   # seconds added to your time per hint you open
CH_PUBLIC = ("id", "module", "title", "level", "boss", "par", "lab", "alert", "story", "first", "plain", "learn", "hints")


def load_challenges():
    path, problems = os.path.join(HERE, "challenges.yaml"), []
    if not os.path.exists(path):
        return [], problems
    mods, out, seen, bosses = {m["id"] for m in COURSE}, [], set(), set()
    for c in yaml.safe_load(open(path, encoding="utf-8")).get("challenges", []):
        where = f"challenge {c.get('id')}"
        if not c.get("id") or c["id"] in seen:
            problems.append(f"{where}: missing or repeated id")
            continue
        seen.add(c["id"])
        if c.get("module") not in mods:
            problems.append(f"{where}: no course module {c.get('module')!r}")
        if c.get("lab") not in LABS:
            problems.append(f"{where}: unknown lab {c.get('lab')!r}")
        for k in ("title", "story", "plain", "learn", "setup", "check", "fix"):
            if not c.get(k):
                problems.append(f"{where}: needs {k}")
        for k in c.get("first", []):
            if k not in LESSONS:
                problems.append(f"{where}: no lesson {k!r}")
        c["level"] = int(c.get("level", 1))
        c["par"] = int(c.get("par", 10))
        c["boss"] = bool(c.get("boss"))
        c.setdefault("hints", [])
        if c["boss"]:
            if c.get("module") in bosses:
                problems.append(f"{where}: {c['module']} already has a boss challenge")
            bosses.add(c.get("module"))
        out.append(c)
    return out, problems


CHALLENGES, CH_PROBLEMS = load_challenges()
PROBLEMS += CH_PROBLEMS
CHALLENGE = {c["id"]: c for c in CHALLENGES}
BOSS_TASK = {c["module"]: c["id"] for c in CHALLENGES if c["boss"]}


def load_resources():
    path, problems = os.path.join(HERE, "resources.yaml"), []
    if not os.path.exists(path):
        return {}, problems
    mods, res = {m["id"] for m in COURSE}, yaml.safe_load(open(path, encoding="utf-8")).get("modules", {})
    for mid, items in res.items():
        if mid not in mods:
            problems.append(f"resources: no course module {mid!r}")
        for r in items:
            if not (r.get("title") and str(r.get("url", "")).startswith("https://")):
                problems.append(f"resources {mid}: needs a title and an https url ({r})")
    return res, problems


RESOURCES, RES_PROBLEMS = load_resources()


def load_certs():
    path, problems = os.path.join(HERE, "certs.yaml"), []
    if not os.path.exists(path):
        return [], problems
    certs = yaml.safe_load(open(path, encoding="utf-8")).get("certs") or []
    for c in certs:
        for x in [c] + (c.get("links") or []):
            if not (x.get("title") and str(x.get("url", "")).startswith("https://")):
                problems.append(f"certs: needs a title and an https url ({x})")
    return certs, problems


CERTS, CERT_PROBLEMS = load_certs()
PROBLEMS += CERT_PROBLEMS
CERT_URLS = {c["url"] for c in CERTS}


# ---------- the time-boxed event (event.yaml): the Event tab and the Discord reminder ----------

SPRINT_XP = {"learn": 25, "project": 50}


def load_event():
    path, problems = os.path.join(HERE, "event.yaml"), []
    if not os.path.exists(path):
        return None, problems
    ev = yaml.safe_load(open(path, encoding="utf-8"))
    ev["start"], ev["end"] = str(ev["start"]), str(ev["end"])
    seen = set()
    for tr in ev.get("tracks", []):
        for q in tr.get("quests", []):
            where = f"event quest {q.get('id')}"
            if not q.get("id") or q["id"] in seen:
                problems.append(f"{where}: id missing or repeated")
            seen.add(q.get("id"))
            q["day"] = str(q.get("day", ev["start"]))
            if not ev["start"] <= q["day"] <= ev["end"]:
                problems.append(f"{where}: day {q['day']} is outside the event")
            if q.get("kind") not in SPRINT_XP:
                problems.append(f"{where}: kind must be learn or project")
            for k in q.setdefault("lessons", []):
                if k not in LESSONS:
                    problems.append(f"{where}: lesson {k!r} doesn't exist")
            q.setdefault("links", [])
            q.setdefault("hints", [])
            if q.get("check") and q.get("lab") not in LABS:
                problems.append(f"{where}: a check needs a lab")
    return ev, problems


EVENT, EV_PROBLEMS = load_event()
PROBLEMS += EV_PROBLEMS
PROBLEMS += academy.PROBLEMS
for _p in academy.PROGRAMS:                       # the plan points at topics and lessons by name
    _tops = {m["id"] for m in COURSE}
    PROBLEMS += [f"program {_p['id']}: {x['id']}: no topic {t}" for k in ("stages", "tracks") for x in _p[k] for t in x.get("topics") or [] if t not in _tops]
    PROBLEMS += [f"program {_p['id']}: {x['id']}: no lesson {t}" for k in ("projects", "tracks") for x in _p[k] for t in x.get("lessons") or [] if t not in LESSONS]
EV_QUESTS = {q["id"]: q for tr in (EVENT or {}).get("tracks", []) for q in tr["quests"]}


def public_event():
    if not EVENT:
        return None
    return {k: v for k, v in EVENT.items() if k != "tracks"} | {"tracks": [
        {k: v for k, v in tr.items() if k != "quests"} | {"quests": [{k: v for k, v in q.items() if k != "check"} | {"checked": bool(q.get("check"))}
                                                                   for q in tr["quests"]]} for tr in EVENT["tracks"]]}


def sprint_of(p):
    return p.setdefault("sprint", {"done": {}, "remind": True})


def write_reminder(p):
    """/work/.course/reminder.json: all the Discord reminder job (k8s/56-course-reminder.yaml) needs to know.
    It reads only this file, so it never has to understand progress.json."""
    if not EVENT:
        return
    sp = sprint_of(p)
    info = {"last_seen": p.get("seen"), "remind": sp.get("remind", True), "title": EVENT["title"],
            "start": EVENT["start"], "end": EVENT["end"],
            "quests": [{"id": q["id"], "title": q["title"], "day": q["day"], "done": q["id"] in sp["done"]} for q in EV_QUESTS.values()]}
    try:
        tmp = os.path.join(WORK, ".course", "reminder.json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(info, f, indent=1)
        os.replace(tmp, tmp[:-4])
    except OSError:
        pass


def act_sprint(body):
    """Tick a quest. One with a check is ticked only by its check passing in its lab; the rest you tick."""
    q = EV_QUESTS[body["id"]]
    out, ok = "", True
    if q.get("check"):
        code, out = run_in_lab(q["lab"], q["check"], timeout=90)
        ok = code == 0
    with LOCK:
        p = load_progress()
        done = sprint_of(p)["done"]
        on = body.get("on", True) if not q.get("check") else ok
        first = False
        if on and q["id"] not in done:
            done[q["id"]] = int(time.time())
            first = not any(e["kind"] == "sprint" and e["ref"] == q["id"] for e in p["events"])
            event(p, "sprint", q["id"], SPRINT_XP[q["kind"]] if first else 0)
        elif not on and not q.get("check"):
            done.pop(q["id"], None)
        if q.get("check") and not ok:
            event(p, "try", "sprint/" + q["id"], 0)
        save_progress(p)
        write_reminder(p)
    return {"ok": ok, "first": first, "xp": SPRINT_XP[q["kind"]] if first else 0, "out": "" if ok else out[-600:]}


def act_sprint_settings(body):
    with LOCK:
        p = load_progress()
        sprint_of(p)["remind"] = bool(body.get("remind", True))
        save_progress(p)
        write_reminder(p)
    return {"ok": True}
PROBLEMS += RES_PROBLEMS
RESOURCE_URLS = {r["url"] for items in RESOURCES.values() for r in items}

# Ranks: how many topic bosses you've beaten (quiz + boss challenge).
RANKS = [(0, "Intern"), (1, "Junior DevOps"), (3, "DevOps Engineer"), (6, "Senior DevOps"),
         (9, "Site Reliability Engineer"), (12, "Staff Engineer"), (14, "Platform Engineer")]
BOSS_QUESTIONS = 10                 # per topic; the capstone boss asks more, from every topic
BOSS_PASS = 0.8
BOSS_SECONDS_PER_Q = 45


# ---------- the Feed: short cards to scroll, like and save (feed/*.yaml) ----------

CARD_TYPES = {"concept", "command", "bug", "quiz", "scenario", "order"}
ANSWERABLE = {"bug", "quiz", "scenario", "order"}     # these stop the feed until you answer
LEVEL_NAMES = {1: "Basics", 2: "Working", 3: "Troubleshooting", 4: "Design"}
LEVEL_GATE = 0.6                    # share of a level you need before the next level (or module) opens
FEED_GAPS = [600, 86400, 3 * 86400, 7 * 86400]   # a missed card comes back after 10 min, 1, 3, 7 days


def load_feed():
    mods = {m["id"]: (i, m) for i, m in enumerate(COURSE)}
    cards, problems, seen = [], [], set()
    for path in sorted(glob.glob(os.path.join(HERE, "feed", "*.yaml"))):
        doc = yaml.safe_load(open(path, encoding="utf-8"))
        mid = doc.get("module")
        if mid not in mods:
            problems.append(f"{os.path.basename(path)}: no course module {mid!r}")
            continue
        mi, mod = mods[mid]
        lessons = {l["id"] for l in mod["lessons"]}
        for pos, c in enumerate(doc.get("cards", [])):
            cid = c.get("id", f"?{pos}")
            where = f"feed {mid}/{cid}"
            if cid in seen:
                problems.append(f"{where}: id used twice")
            seen.add(cid)
            c.update(module=mid, mi=mi, pos=pos, lab=c.get("lab", mod["lab"]))
            c.setdefault("level", 1)
            if c.get("type") not in CARD_TYPES:
                problems.append(f"{where}: type must be one of {sorted(CARD_TYPES)}")
                continue
            if c["level"] not in LEVEL_NAMES:
                problems.append(f"{where}: level must be 1-4")
            if c.get("lesson") and c["lesson"] not in lessons:
                problems.append(f"{where}: no lesson {c['lesson']!r} in {mid}")
            t = c["type"]
            if t in ("quiz", "scenario"):
                if not (c.get("q") and c.get("choices")) or not 0 <= c.get("answer", -1) < len(c["choices"]):
                    problems.append(f"{where}: needs q, choices and an answer in range")
                    continue
                right = c["choices"][c["answer"]]
                order = list(c["choices"])
                random.Random(hashlib.sha256(cid.encode()).digest()).shuffle(order)
                c["choices"], c["answer"] = order, order.index(right)
            elif t == "bug":
                lines = str(c.get("code", "")).rstrip("\n").split("\n")
                c["lines"] = lines
                if not 1 <= c.get("bad", 0) <= len(lines):
                    problems.append(f"{where}: bad must be a line number in code")
            elif t == "order":
                steps = c.get("steps") or []
                if len(steps) < 3:
                    problems.append(f"{where}: needs 3+ steps")
                    continue
                shown = list(range(len(steps)))
                rnd = random.Random(hashlib.sha256(cid.encode()).digest())
                while shown == sorted(shown):
                    rnd.shuffle(shown)
                c["shown"] = [steps[i] for i in shown]                       # what the page shows, mixed up
                c["correct"] = [shown.index(i) for i in range(len(steps))]  # positions in `shown`, in the right order
            elif t == "command":
                if not c.get("cmd") or not c.get("parts"):
                    problems.append(f"{where}: needs cmd and parts")
            if not c.get("title") and t not in ("quiz", "scenario"):
                problems.append(f"{where}: needs a title")
            if t in ANSWERABLE and not c.get("why"):
                problems.append(f"{where}: needs a why")
            cards.append(c)
    ids = {c["id"] for c in cards}
    for c in cards:
        for n in c.get("needs", []):
            if n not in ids:
                problems.append(f"feed {c['module']}/{c['id']}: needs unknown card {n!r}")
    return cards, problems


FEED, FEED_PROBLEMS = load_feed()
PROBLEMS += FEED_PROBLEMS
CARDS = {c["id"]: c for c in FEED}
PUBLIC_KEYS = ("id", "type", "level", "module", "lab", "title", "body", "deep", "lesson", "try", "cmd", "parts",
               "lines", "q", "choices", "shown", "setup", "needs")


def public_cards():
    """The cards without their answers (the page asks the server whether you're right)."""
    return [{k: c[k] for k in PUBLIC_KEYS if k in c} | {"answerable": c["type"] in ANSWERABLE} for c in FEED]


def public_videos():
    out = []
    for v in VIDEOS:
        vv = {k: v[k] for k in v if k not in ("tasks", "quiz")}
        vv["tasks"] = [{k: t.get(k) for k in ("id", "title", "text", "hints", "lab")} for t in v["tasks"]]
        vv["quiz"] = [{"q": q["q"], "choices": q["choices"]} for q in v["quiz"]]
        out.append(vv)
    return out


def public_challenges():
    return [{k: c[k] for k in CH_PUBLIC if k in c} for c in CHALLENGES]


def public_course():
    """The course without the check commands (the page never needs them)."""
    out = []
    for m in COURSE:
        mm = {k: v for k, v in m.items() if k != "lessons"}
        mm["lessons"] = []
        for l in m["lessons"]:
            ll = {k: v for k, v in l.items() if k not in ("tasks", "quiz", "live", "walk")}
            ll["walk"] = [{k: v for k, v in st.items() if k != "check"} | {"checked": bool(st.get("check"))}
                          for st in l.get("walk", [])]
            ll["tasks"] = [{k: t.get(k) for k in ("id", "title", "text", "learn", "hints", "lab")} for t in l.get("tasks", [])]
            ll["quiz"] = [{"q": q["q"], "choices": q["choices"]} for q in l.get("quiz", [])]
            ll["live"] = [{"title": x["title"], "note": x.get("note", "")} for x in l.get("live", [])]
            mm["lessons"].append(ll)
        out.append(mm)
    return out


# ---------- progress ----------

def blank():
    return {"lessons": {}, "events": [], "review": {}, "last": None, "unlock_all": True, "imported": False,
            "feed": blank_feed(), "videos": {}, "milestones": {}, "challenges": {}, "bosses": {}, "resources": {}}


def blank_feed():
    return {"learned": {}, "seen": {}, "answers": {}, "review": {}, "likes": {},
            "folders": {"Saved": [], "Try on the Pi": []}, "open_all": True}


def load_progress():
    try:
        p = json.load(open(PROGRESS, encoding="utf-8"))
    except (OSError, ValueError):
        p = blank()
    for k, v in blank().items():
        p.setdefault(k, v)
    for k, v in blank_feed().items():
        p["feed"].setdefault(k, v)
    if not p.get("free_roam"):
        # 2026-12-05: everything opens by default so you can jump to any topic.
        # The switches under Progress > Settings and Feed settings still bring the order back.
        p["unlock_all"] = True
        p["feed"]["open_all"] = True
        p["free_roam"] = True
    return p


def save_progress(p):
    os.makedirs(os.path.dirname(PROGRESS), exist_ok=True)
    tmp = PROGRESS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(p, f, indent=1)
    os.replace(tmp, PROGRESS)


def lp(p, key):
    return p["lessons"].setdefault(key, {"read": None, "quiz": None, "tasks": {}, "done": None})


STARTED = False


def start_ledger(p):
    """XP lives in the database (game.py). The events below are only the log of what happened when."""
    global STARTED
    if not STARTED:
        game.start(p)
        STARTED = True


def event(p, kind, ref, xp):
    """Write it in the log, and pay the XP. -> what it paid: 0 if this thing was paid before."""
    start_ledger(p)
    xp = game.pay(kind, ref, xp)
    p["events"].append({"t": int(time.time()), "kind": kind, "ref": ref, "xp": xp})
    p["events"] = p["events"][-5000:]
    return xp


def lesson_done(p, key):
    _, l = LESSONS[key]
    s = p["lessons"].get(key)
    if not s:
        return False
    if l.get("quiz"):                        # 2026-12-11: all quiz questions right = lesson complete
        return bool((s.get("quiz") or {}).get("passed"))
    if not s.get("read"):
        return False
    return all(t["id"] in s.get("tasks", {}) for t in l.get("tasks", []))


def settle(p, key):
    """Mark the lesson (and its module) done when everything in it is, and hand out the XP once."""
    if key not in LESSONS:
        return
    s = lp(p, key)
    if not s.get("done") and lesson_done(p, key):
        s["done"] = int(time.time())
        event(p, "lesson", key, XP["lesson"])
        mod = LESSONS[key][0]
        mods = p.setdefault("modules_done", {})
        if mod["id"] not in mods and all(lesson_done(p, l["key"]) for l in mod["lessons"]):
            mods[mod["id"]] = int(time.time())
            event(p, "module", mod["id"], XP["module"])


def import_learn(p):
    """Missions you already passed with `learn` in a terminal count here too (once, at first start)."""
    for m in COURSE:
        for l in m["lessons"]:
            for t in l.get("tasks", []):
                if "mission" not in t:
                    continue
                try:
                    done = set(json.load(open(os.path.join(WORK, t["lab"], ".learn-done"))))
                except (OSError, ValueError):
                    continue
                if t["mission"] in done:
                    s = lp(p, l["key"])
                    if t["id"] not in s["tasks"]:
                        s["tasks"][t["id"]] = int(time.time())
                        event(p, "task", f"{l['key']}#{t['id']}", XP["task"])
    p["imported"] = True


def unlocked(p):
    """Each lesson opens when the one before it is done (straight through the modules). A video's
    practice lessons also open as soon as you mark that video watched."""
    if p.get("unlock_all"):
        return {k: True for k in LESSONS}
    out, prev_done = {}, True
    for m in COURSE:
        for l in m["lessons"]:
            done = bool(lp(p, l["key"]).get("done")) if l["key"] in p["lessons"] else False
            out[l["key"]] = prev_done or done
            prev_done = done
    for vid, vs in p.get("videos", {}).items():
        if vs.get("watched") and vid in VIDEO:
            for k in VIDEO[vid]["practice"]:
                out[k] = True
    return out


def vp(p, vid):
    return p.setdefault("videos", {}).setdefault(vid, {"watched": None, "quiz": None, "tasks": {}})


def video_done(p, vid):
    v, s = VIDEO[vid], p.get("videos", {}).get(vid) or {}
    return bool(s.get("watched")) and (not v["quiz"] or bool((s.get("quiz") or {}).get("passed"))) \
        and all(t["id"] in s.get("tasks", {}) for t in v["tasks"])


def today():
    return date.today()


def stats(p):
    days = {}
    for e in p["events"]:
        d = datetime.fromtimestamp(e["t"]).date().isoformat()
        days[d] = days.get(d, 0) + max(1, e.get("xp", 0))
    streak, d = 0, today()
    if d.isoformat() not in days:
        d -= timedelta(days=1)          # today isn't over yet: a streak from yesterday still counts
    while d.isoformat() in days:
        streak += 1
        d -= timedelta(days=1)
    best, run, prev = 0, 0, None
    for k in sorted(days):
        cur = date.fromisoformat(k)
        run = run + 1 if prev and cur - prev == timedelta(days=1) else 1
        best, prev = max(best, run), cur
    total_tasks = sum(len(l.get("tasks", [])) for _, l in LESSONS.values())
    done_tasks = sum(len(s.get("tasks", {})) for s in p["lessons"].values())
    due = sum(1 for r in p["review"].values() if r["due"] <= time.time())
    f = p["feed"]
    return {"streak": streak, "best_streak": best,
            "days": days, "lessons_done": sum(1 for k in LESSONS if (p["lessons"].get(k) or {}).get("done")),
            "lessons_total": len(LESSONS), "tasks_done": done_tasks, "tasks_total": total_tasks, "review_due": due,
            "feed_learned": sum(1 for c in FEED if c["id"] in f["learned"]), "feed_total": len(FEED),
            "feed_due": sum(1 for r in f["review"].values() if r["due"] <= time.time()), "feed_levels": feed_levels(p),
            "videos_done": sum(1 for v in VIDEOS if video_done(p, v["id"])), "videos_total": len(VIDEOS),
            "milestones_done": sum(1 for m in MILESTONES if m in p.get("milestones", {})), "milestones_total": len(MILESTONES)} \
        | challenge_stats(p) | reps_stats(p)


def medal(c, s):
    """gold: under par, silver: under twice par, bronze: solved (or solved after giving up)."""
    if not s or not s.get("solved"):
        return None
    best = s.get("best")
    if best is None:
        return "bronze"
    return "gold" if best <= c["par"] * 60 else "silver" if best <= 2 * c["par"] * 60 else "bronze"


def boss_state(p, mid):
    """A topic's boss: the timed quiz (passed?) and its boss challenge (solved?). Both = beaten."""
    b = p.get("bosses", {}).get(mid) or {}
    cid = BOSS_TASK.get(mid)
    task = bool(cid and (p.get("challenges", {}).get(cid) or {}).get("solved"))
    return {"quiz": bool(b.get("passed")), "task": task, "beaten": bool(b.get("passed")) and task,
            "best": b.get("best"), "of": b.get("of"), "tries": b.get("tries", 0)}


def rank_of(beaten):
    title, nxt = RANKS[0][1], None
    for need, name in RANKS:
        if beaten >= need:
            title = name
        elif nxt is None:
            nxt = {"title": name, "need": need}
    return title, nxt


def challenge_stats(p):
    ch = p.get("challenges", {})
    medals = {c["id"]: medal(c, ch.get(c["id"])) for c in CHALLENGES}
    beaten = sum(1 for m in COURSE if m["id"] in BOSS_TASK and boss_state(p, m["id"])["beaten"])
    return {"challenges_solved": sum(1 for v in medals.values() if v), "challenges_total": len(CHALLENGES),
            "golds": sum(1 for v in medals.values() if v == "gold"), "medals": medals,
            "topic_bosses": beaten,                        # game.py adds the courses' bosses, and the rank
            "bosses": {m["id"]: boss_state(p, m["id"]) for m in COURSE},
            "resources_done": sum(1 for u in p.get("resources", {}) if u in RESOURCE_URLS), "resources_total": len(RESOURCE_URLS)}


def start_easy_lessons(p):
    """Once (2026-12-29): every lesson was rewritten in small steps, with a new 3-question quiz. The steps
    start from the beginning again. Finished lessons stay finished and XP stays. Old lesson questions are
    gone, so what was saved about them (Review, Easy reps, a running boss quiz) goes too."""
    if os.path.exists(PROGRESS):
        shutil.copy(PROGRESS, os.path.join(os.path.dirname(PROGRESS), "progress.before-easy.json"))
    for s in p["lessons"].values():
        s.pop("walk", None)
    p["review"] = {}
    reps = p.get("reps", {}).get("items", {})
    for ref in [r for r in reps if r.startswith("L|")]:
        del reps[ref]
    for b in p.get("bosses", {}).values():
        b.pop("active", None)
    p["easy_lessons"] = True


def state():
    with LOCK:
        p = load_progress()
        if not p["imported"]:
            import_learn(p)
            for k in LESSONS:
                settle(p, k)
            save_progress(p)
        if not p.get("quiz_completes"):      # once: lessons whose quiz was already passed count as done
            for k in LESSONS:
                settle(p, k)
            p["quiz_completes"] = True
            save_progress(p)
        if not p.get("easy_lessons"):
            start_easy_lessons(p)
            save_progress(p)
        now = int(time.time())
        if now - int(p.get("seen") or 0) > 60:          # "you opened the course today", for the reminder
            p["seen"] = now
            save_progress(p)
            write_reminder(p)
        start_ledger(p)
        st = stats(p)
        g, changed = game.view(p, st)
        if changed:
            save_progress(p)
        return {"progress": p, "unlocked": unlocked(p), "stats": st, "game": g}


# ---------- the Feed: what's open, what comes next ----------

def feed_status(p, learned=None):
    """card id -> "open" (yours to learn now), "stretch" (one step ahead, shown now and then) or None.

    Modules open in course order: the next one opens when 60% of this one's Basics are learned (or when
    you've finished its lessons in the course). Inside a module each level opens at 60% of the one
    before. A card's `needs` (cards from any module) must be learned first."""
    f = p["feed"]
    learned = f["learned"] if learned is None else learned
    if f.get("open_all"):
        return {c["id"]: "open" for c in FEED}
    frac = lambda cs: (sum(c["id"] in learned for c in cs) / len(cs)) if cs else 1.0
    out, prev_ok, peeked = {}, True, False
    for m in COURSE:
        cards = [c for c in FEED if c["module"] == m["id"]]
        is_open = prev_ok or m["id"] in p.get("modules_done", {})
        top = 1
        for lvl in (2, 3, 4):
            if frac([c for c in cards if c["level"] == lvl - 1]) >= LEVEL_GATE:
                top = lvl
            else:
                break
        for c in cards:
            needs_ok = all(n in learned for n in c.get("needs", []))
            if is_open and needs_ok and c["level"] <= top:
                out[c["id"]] = "open"
            elif needs_ok and ((is_open and c["level"] == top + 1) or (not is_open and not peeked and c["level"] == 1)):
                out[c["id"]] = "stretch"
            else:
                out[c["id"]] = None
        if not is_open and cards:
            peeked = True            # only the first closed module peeks through
        prev_ok = is_open and frac([c for c in cards if c["level"] == 1]) >= LEVEL_GATE
    return out


def feed_levels(p):
    """Per module: the highest open level, how many cards you've learned, and whether it's open."""
    st, learned = feed_status(p), p["feed"]["learned"]
    out = {}
    for m in COURSE:
        cards = [c for c in FEED if c["module"] == m["id"]]
        if not cards:
            continue
        open_lv = [c["level"] for c in cards if st[c["id"]] == "open"]
        out[m["id"]] = {"level": max(open_lv) if open_lv else 0, "learned": sum(c["id"] in learned for c in cards),
                        "total": len(cards), "open": bool(open_lv)}
    return out


def feed_batch(p, n=10, skip=(), module=None):
    """The next cards to scroll. Mostly new ones at your level, in file order so an idea comes before
    its question. Missed cards come back (and old ones you got right, after a few days), and the last
    one is sometimes a "stretch" card from the level above."""
    f, now = p["feed"], time.time()
    learned, review, seen = f["learned"], f["review"], f["seen"]
    used = set(skip)
    pool = [c for c in FEED if not module or c["module"] == module]
    order = lambda c: (c["mi"] + 2 * (c["level"] - 1), c["mi"], c["pos"])
    fresh = lambda c: c["id"] not in learned and c["id"] not in review and c["id"] not in used
    due = sorted((c for c in pool if c["id"] in review and review[c["id"]]["due"] <= now and c["id"] not in used),
                 key=lambda c: review[c["id"]]["due"])
    stale = [c for c in pool if c["id"] in learned and c["id"] not in review and c["id"] not in used
             and c["type"] in ANSWERABLE and now - seen.get(c["id"], 0) > 3 * 86400]
    random.shuffle(stale)
    back = due + stale[:3]
    # Cards picked for this batch count as learned when working out what opens next (an idea card is
    # learned by scrolling past it), so a question can come right after the idea it needs.
    sim, out, stretched = dict(learned), [], False
    for i in range(n):
        st = feed_status(p, sim)
        frontier = sorted((c for c in pool if st[c["id"]] == "open" and fresh(c)), key=order)
        stretch = [] if stretched else sorted((c for c in pool if st[c["id"]] == "stretch" and fresh(c)), key=order)
        if i in (3, 7) and back:
            pick = (back.pop(0), "review")
        elif i == n - 1 and stretch:
            pick = (stretch[0], "stretch")
        elif frontier:
            pick = (frontier[0], "new")
        elif back:
            pick = (back.pop(0), "review")
        elif stretch:
            pick = (stretch[0], "stretch")
        else:
            break
        c = pick[0]
        stretched = stretched or pick[1] == "stretch"
        used.add(c["id"])
        if c["type"] not in ANSWERABLE:
            sim[c["id"]] = 1
        out.append(pick)
    return [{"id": c["id"], "slot": slot} for c, slot in out]


def feed_next_due(p):
    r = [v["due"] for v in p["feed"]["review"].values()]
    return min(r) if r else None


# ---------- running checks ----------

def lab_env(lab):
    home = os.path.join(WORK, lab)
    env = dict(os.environ, LAB=lab, HOME=home, SANDBOX=SANDBOX, KUBECONFIG=os.path.join(WORK, ".kube", "config"))
    env["PATH"] = f"{home}/bin:" + env.get("PATH", "/usr/local/bin:/usr/bin:/bin")
    return env, home


def run_in_lab(lab, cmd, timeout=30):
    env, home = lab_env(lab)
    prep = os.path.join(SANDBOX, "prep.sh")
    if os.path.exists(prep):        # makes the lab's home + kubeconfig the first time, like opening its terminal
        subprocess.run(["bash", prep, lab], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    try:
        r = subprocess.run(["bash", "-c", cmd], cwd=home, env=env, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr)[-4000:]
    except subprocess.TimeoutExpired:
        return 124, "(took too long)"


LIVE_CACHE = {}


def live(key, n):
    _, l = LESSONS[key]
    item = l["live"][n]
    hit = LIVE_CACHE.get((key, n))
    if hit and time.time() - hit[0] < 20:
        return hit[1]
    code, out = run_in_lab(item.get("lab", LESSONS[key][0]["lab"]), item["cmd"], timeout=20)
    res = {"cmd": item["cmd"], "out": out.rstrip() or "(no output)", "ok": code == 0, "at": int(time.time())}
    LIVE_CACHE[(key, n)] = (time.time(), res)
    return res


# ---------- actions ----------

def act_read(body):
    key = body["lesson"]
    with LOCK:
        p = load_progress()
        s = lp(p, key)
        p["last"] = key
        if not s.get("read"):
            s["read"] = int(time.time())
            event(p, "read", key, 0)
        settle(p, key)
        save_progress(p)
    return {"ok": True}


def act_walk(body):
    """Move through a lesson's walk-through. A step with a check only counts once the check passes
    (or the learner chooses to skip it). Finishing the last step counts as reading the lesson."""
    key, i = body["lesson"], int(body["step"])
    _, l = LESSONS[key]
    steps = l.get("walk", [])
    if not 0 <= i < len(steps):
        return {"ok": False}
    st, out, ok = steps[i], "", True
    if st.get("check") and not body.get("skip"):
        try:
            code, out = run_in_lab(st["lab"], st["check"], timeout=20)
        except OSError as e:          # the lab's folder couldn't be made: count it as "not yet"
            code, out = 1, str(e)
        ok = code == 0
    with LOCK:
        p = load_progress()
        s = lp(p, key)
        p["last"] = key
        if ok:
            s["walk"] = max(s.get("walk", 0), i + 1)
            if s["walk"] >= len(steps) and not s.get("read"):
                s["read"] = int(time.time())
                event(p, "read", key, 0)
            settle(p, key)
        save_progress(p)
    return {"ok": ok, "pos": lp(p, key).get("walk", 0), "out": "" if ok else out[-600:]}


def act_open(body):
    with LOCK:
        p = load_progress()
        p["last"] = body["lesson"]
        save_progress(p)
    return {"ok": True}


def act_check(body):
    key, tid = body["lesson"], str(body["task"])
    _, l = LESSONS[key]
    t = next(t for t in l["tasks"] if t["id"] == tid)
    code, out = run_in_lab(t["lab"], t["check"])
    ok = code == 0
    with LOCK:
        p = load_progress()
        s = lp(p, key)
        first = ok and tid not in s["tasks"]
        if first:
            s["tasks"][tid] = int(time.time())
            event(p, "task", f"{key}#{tid}", XP["task"])
        elif not ok:
            event(p, "try", f"{key}#{tid}", 0)
        settle(p, key)
        save_progress(p)
    return {"ok": ok, "first": first, "already": ok and not first}


def review_add(p, ref):
    r = p["review"].setdefault(ref, {"box": 0, "due": 0, "misses": 0})
    r["box"], r["misses"], r["due"] = 0, r["misses"] + 1, time.time()


def review_right(p, ref):
    r = p["review"].get(ref)
    if not r:
        return
    r["box"] += 1
    if r["box"] >= len(REVIEW_GAPS):
        del p["review"][ref]
    else:
        r["due"] = time.time() + REVIEW_GAPS[r["box"]] * 86400 - 3600


def act_quiz(body):
    key, answers = body["lesson"], body["answers"]
    _, l = LESSONS[key]
    qs = l.get("quiz", [])
    results = []
    with LOCK:
        p = load_progress()
        s = lp(p, key)
        prev = s.get("quiz") or {}
        seen = set(prev.get("right", []))
        gained = 0
        for i, q in enumerate(qs):
            a = answers[i] if i < len(answers) else None
            right = a == q["answer"]
            results.append({"right": right, "answer": q["answer"], "why": q.get("why", "")})
            ref = f"{key}?{i}"
            if right:
                review_right(p, ref)
                if i not in seen:
                    seen.add(i)
                    gained += XP["question"]
            else:
                review_add(p, ref)
        score = sum(r["right"] for r in results)
        passed = score == len(qs)
        s["quiz"] = {"best": max(score, prev.get("best", 0)), "of": len(qs), "tries": prev.get("tries", 0) + 1,
                     "right": sorted(seen), "passed": prev.get("passed") or (int(time.time()) if passed else None)}
        if not s["quiz"]["passed"]:
            results = [r if r["right"] else {"right": False} for r in results]      # say which, not what: the steps have the answer
        event(p, "quiz", key, gained)
        settle(p, key)
        save_progress(p)
    return {"results": results, "score": score, "of": len(qs), "passed": passed}


def review_set(p, practice):
    now = time.time()
    if not practice:
        refs = [r for r, v in sorted(p["review"].items(), key=lambda kv: kv[1]["due"]) if v["due"] <= now]
    else:                                    # a mixed quiz from lessons you've finished
        refs = [f"{k}?{i}" for k, (_, l) in LESSONS.items() if (p["lessons"].get(k) or {}).get("done")
                for i in range(len(l.get("quiz", [])))]
        random.shuffle(refs)
    out = []
    for ref in refs[:10]:
        key, i = ref.rsplit("?", 1)
        if key not in LESSONS or int(i) >= len(LESSONS[key][1].get("quiz", [])):
            continue
        m, l = LESSONS[key]
        q = l["quiz"][int(i)]
        out.append({"ref": ref, "lesson": key, "module": m["title"], "lessonTitle": l["title"], "q": q["q"], "choices": q["choices"]})
    return out


def act_review_answer(body):
    ref, a = body["ref"], body["answer"]
    key, i = ref.rsplit("?", 1)
    qs = LESSONS[key][1].get("quiz", []) if key in LESSONS else []
    if int(i) >= len(qs):
        return {"right": True, "answer": 0, "why": "This question isn't in the course anymore."}
    q = qs[int(i)]
    right = a == q["answer"]
    with LOCK:
        p = load_progress()
        if right:
            review_right(p, ref)
        else:
            review_add(p, ref)
        event(p, "review", ref, 2 if right else 0)
        save_progress(p)
    return {"right": right, "answer": q["answer"], "why": q.get("why", "")}


# ---------- Reps: one-tap questions for when you're half listening (music, a podcast) ----------
# Every question in the course goes in one pool: lesson quizzes, the Feed's quiz and scenario cards,
# video self-checks, and "what does this part do?" for each piece of a Feed command card.
# A question counts as understood after 3 right answers in a row, spaced out a little so it isn't
# just short-term memory; a wrong answer starts it over. Understood ones come back after a week to check.

REPS_GAPS = [120, 300, 1800]            # seconds before the next try, by box (0 = new or missed)
REPS_CHECK = 7 * 86400                  # understood ones come back after a week
REPS_XP = {"right": 1, "understood": 5, "goal": 10}
REPS_GOALS = (10, 20, 40, 60)


def load_reps():
    items = {}
    for m in COURSE:
        for l in m["lessons"]:
            for i, q in enumerate(l.get("quiz", [])):
                items[f"L|{l['key']}|{i}"] = {"module": m["id"], "from": l["title"], "q": q["q"], "choices": q["choices"],
                                               "answer": q["answer"], "why": q.get("why", "")}
    for c in FEED:
        if c["type"] in ("quiz", "scenario"):
            q = (f"{c['setup']}\n\n" if c.get("setup") else "") + c["q"]
            items[f"F|{c['id']}"] = {"module": c["module"], "from": "the Feed", "q": q, "choices": c["choices"],
                                     "answer": c["answer"], "why": c.get("why", "")}
    for v in VIDEOS:
        mid = next((LESSONS[k][0]["id"] for k in v.get("practice", []) if k in LESSONS), None)
        for i, q in enumerate(v.get("quiz", [])):
            if mid:
                items[f"V|{v['id']}|{i}"] = {"module": mid, "from": v.get("title", "a video"), "q": q["q"],
                                              "choices": q["choices"], "answer": q["answer"], "why": q.get("why", "")}
    parts = [(c, i, str(pt[0]).strip(), str(pt[1]).strip().rstrip('.')) for c in FEED if c["type"] == "command"
             for i, pt in enumerate(c.get("parts", [])) if len(pt) == 2]
    for c, i, tok, mean in parts:
        rnd = random.Random(hashlib.sha256(f"{c['id']}|{i}".encode()).digest())
        same = [x[3] for x in parts if x[0]["module"] == c["module"] and x[3] != mean]
        other = [x[3] for x in parts if x[0]["module"] != c["module"] and x[3] != mean]
        rnd.shuffle(same), rnd.shuffle(other)
        wrong = list(dict.fromkeys(same + other))[:3]
        if len(wrong) < 3:
            continue
        choices = [mean] + wrong
        rnd.shuffle(choices)
        items[f"P|{c['id']}|{i}"] = {"module": c["module"], "from": c.get("title") or "the Feed",
                                     "q": f"In `{c['cmd']}`, what does `{tok}` do?", "choices": choices,
                                     "answer": choices.index(mean), "why": f"`{tok}`: {mean}."}
    order = {m["id"]: i for i, m in enumerate(COURSE)}
    return dict(sorted(items.items(), key=lambda kv: order.get(kv[1]["module"], 99)))


REPS = load_reps()


def blank_reps():
    return {"items": {}, "goal": 20, "auto": True}


def reps_state(p):
    return p.setdefault("reps", blank_reps())


def reps_today(p):
    """Today's reps live in one event per day, so a long session can't push older history out of the log."""
    d = today()
    for e in reversed(p["events"]):
        day = datetime.fromtimestamp(e["t"]).date()
        if day < d:
            return None
        if e["kind"] == "reps" and day == d:
            return e
    return None


def reps_stats(p):
    r, e = reps_state(p), reps_today(p)
    understood = {}
    for iid, s in r["items"].items():
        if s.get("box", 0) >= 3 and iid in REPS:
            understood[REPS[iid]["module"]] = understood.get(REPS[iid]["module"], 0) + 1
    totals = {}
    for it in REPS.values():
        totals[it["module"]] = totals.get(it["module"], 0) + 1
    return {"reps_today": (e or {}).get("n", 0), "reps_goal": r["goal"], "reps_understood": sum(understood.values()),
            "reps_total": len(REPS), "reps_by_module": {m: {"understood": understood.get(m, 0), "total": t} for m, t in totals.items()}}


def reps_batch(p, n, module, skip):
    """What to ask next: missed and half-learned ones that are due, then new ones in course order,
    then understood ones due for their weekly check. Never runs dry: if nothing is due it asks the
    ones coming up soonest."""
    now, items = time.time(), reps_state(p)["items"]
    pool = [i for i, it in REPS.items() if (not module or it["module"] == module) and i not in skip]
    learning = sorted((i for i in pool if i in items and items[i].get("box", 0) < 3 and items[i]["due"] <= now),
                      key=lambda i: (items[i].get("box", 0), items[i]["due"]))
    new = [i for i in pool if i not in items]
    check = sorted((i for i in pool if i in items and items[i].get("box", 0) >= 3 and items[i]["due"] <= now),
                   key=lambda i: items[i]["due"])
    out = []
    # Mix learning with a few new ones so a session keeps moving forward.
    while len(out) < n and (learning or new or check):
        if learning and (len(out) % 3 != 2 or not new):
            out.append(learning.pop(0))
        elif new:
            out.append(new.pop(0))
        elif check:
            out.append(check.pop(0))
    if len(out) < n:
        rest = sorted((i for i in pool if i in items and i not in out), key=lambda i: items[i]["due"])
        out += rest[: n - len(out)]
    res = []
    for i in out:
        it, s = REPS[i], items.get(i) or {}
        mod = next(m for m in COURSE if m["id"] == it["module"])
        res.append({"id": i, "module": it["module"], "topic": mod["title"], "from": it["from"], "q": it["q"],
                    "choices": it["choices"], "box": min(3, s.get("box", 0)), "new": i not in items})
    return res


def act_reps_answer(body):
    iid, a = body["id"], int(body["answer"])
    it = REPS[iid]
    right = a == it["answer"]
    now = time.time()
    with LOCK:
        p = load_progress()
        r = reps_state(p)
        s = r["items"].setdefault(iid, {"box": 0, "due": now, "right": 0, "wrong": 0})
        was = s["box"]
        if right:
            s["right"] += 1
            # Asked again before its wait was up (nothing else was left to ask): good, but it
            # doesn't move it closer to understood, so understood still means remembered over time.
            s["box"] = was if 0 < was < 3 and now < s["due"] else min(3, was + 1)
            s["due"] = now + (REPS_CHECK if s["box"] >= 3 else REPS_GAPS[s["box"]])
        else:
            s["wrong"] += 1
            s["box"] = 0
            s["due"] = now + REPS_GAPS[0]
        newly = right and was < 3 and s["box"] >= 3
        e = reps_today(p)
        if not e:
            e = {"t": int(now), "kind": "reps", "ref": today().isoformat(), "xp": 0, "n": 0, "understood": 0}
            p["events"].append(e)
            p["events"] = p["events"][-5000:]
        e["n"] += 1
        add = (REPS_XP["right"] if right else 0) + (REPS_XP["understood"] if newly else 0)
        e["understood"] = e.get("understood", 0) + (1 if newly else 0)
        goal_hit = e["n"] == r["goal"] and not e.get("goal")
        if goal_hit:
            e["goal"] = True
            add += REPS_XP["goal"]
        start_ledger(p)
        e["xp"] += game.pay("reps", e["ref"], add)        # a day's reps pay up to 60: after that it's for the practice
        save_progress(p)
        st = reps_stats(p)
    return {"right": right, "answer": it["answer"], "why": it["why"], "box": s["box"], "understood": newly,
            "goal_hit": goal_hit, "stats": st}


def act_reps_settings(body):
    with LOCK:
        p = load_progress()
        r = reps_state(p)
        if body.get("goal") in REPS_GOALS:
            r["goal"] = body["goal"]
        if "auto" in body:
            r["auto"] = bool(body["auto"])
        save_progress(p)
    return {"ok": True}


def act_settings(body):
    with LOCK:
        p = load_progress()
        if "unlock_all" in body:
            p["unlock_all"] = bool(body["unlock_all"])
        save_progress(p)
    return {"ok": True}


def act_reset_lesson(body):
    key = body["lesson"]
    with LOCK:
        p = load_progress()
        p["lessons"].pop(key, None)
        p.get("modules_done", {}).pop(LESSONS[key][0]["id"], None)
        save_progress(p)
    return {"ok": True}


# ---------- Feed actions ----------

def act_feed_seen(body):
    cid = body["id"]
    c = CARDS[cid]
    with LOCK:
        p = load_progress()
        f = p["feed"]
        f["seen"][cid] = int(time.time())
        gained = 0
        if c["type"] not in ANSWERABLE and cid not in f["learned"]:
            f["learned"][cid] = int(time.time())
            gained = 1
            event(p, "card", cid, gained)
        save_progress(p)
    return {"ok": True, "xp": gained}


def card_right(c, a):
    if c["type"] in ("quiz", "scenario"):
        return a == c["answer"], c["answer"]
    if c["type"] == "bug":
        return a == c["bad"], c["bad"]
    if c["type"] == "order":
        return list(a or []) == c["correct"], c["correct"]
    raise ValueError("not a question")


def act_feed_answer(body):
    cid = body["id"]
    c = CARDS[cid]
    right, answer = card_right(c, body.get("answer"))
    with LOCK:
        p = load_progress()
        f, now = p["feed"], time.time()
        f["seen"][cid] = int(now)
        a = f["answers"].setdefault(cid, {"right": 0, "wrong": 0})
        first_try = a["right"] + a["wrong"] == 0
        a["right" if right else "wrong"] += 1
        gained = 0
        if right:
            if cid not in f["learned"]:
                f["learned"][cid] = int(now)
                gained = 4 if first_try else 2
            r = f["review"].get(cid)
            if r:
                r["box"] += 1
                if r["box"] >= len(FEED_GAPS):
                    del f["review"][cid]
                else:
                    r["due"] = now + FEED_GAPS[r["box"]] - 3600
                gained = max(gained, 2)
        else:
            f["review"][cid] = {"box": 0, "due": now + FEED_GAPS[0]}
        gained = event(p, "card", cid, gained)
        save_progress(p)
    return {"right": right, "answer": answer, "why": c.get("why", ""), "xp": gained}


def act_feed_like(body):
    cid = body["id"]
    CARDS[cid]
    with LOCK:
        p = load_progress()
        if body.get("on"):
            p["feed"]["likes"][cid] = int(time.time())
        else:
            p["feed"]["likes"].pop(cid, None)
        save_progress(p)
    return {"ok": True}


def clean_folder(name):
    name = " ".join(str(name).split())[:40]
    if not name:
        raise ValueError("empty folder name")
    return name


def act_feed_save(body):
    cid, name = body["id"], clean_folder(body["folder"])
    CARDS[cid]
    with LOCK:
        p = load_progress()
        folder = p["feed"]["folders"].setdefault(name, [])
        if body.get("on") and cid not in folder:
            folder.insert(0, cid)
        elif not body.get("on") and cid in folder:
            folder.remove(cid)
        save_progress(p)
    return {"ok": True}


def act_feed_folder(body):
    name, what = clean_folder(body["name"]), body["action"]
    with LOCK:
        p = load_progress()
        folders = p["feed"]["folders"]
        if what == "add":
            folders.setdefault(name, [])
        elif what == "delete":
            folders.pop(name, None)
        elif what == "rename":
            to = clean_folder(body["to"])
            if name in folders and to not in folders:
                folders[to] = folders.pop(name)
        else:
            raise ValueError("unknown folder action")
        save_progress(p)
    return {"ok": True}


def act_feed_settings(body):
    with LOCK:
        p = load_progress()
        if "open_all" in body:
            p["feed"]["open_all"] = bool(body["open_all"])
        save_progress(p)
    return {"ok": True}


# ---------- watch-along actions ----------

def act_video_watched(body):
    vid = body["id"]
    VIDEO[vid]
    with LOCK:
        p = load_progress()
        s = vp(p, vid)
        if body.get("on", True):
            if not s.get("watched"):
                s["watched"] = int(time.time())
                event(p, "video", vid, XP["video"])
        else:
            s["watched"] = None
        save_progress(p)
    return {"ok": True}


def act_milestone(body):
    """Tick (or untick) a Roadmap milestone. These are real projects nothing can check, so you say."""
    mid = body["id"]
    if mid not in MILESTONES:
        raise KeyError(mid)
    with LOCK:
        p = load_progress()
        ms = p.setdefault("milestones", {})
        if body.get("on", True):
            if mid not in ms:
                ms[mid] = int(time.time())
                if not any(e["kind"] == "milestone" and e["ref"] == mid for e in p["events"]):
                    event(p, "milestone", mid, XP["milestone"])
        else:
            ms.pop(mid, None)
        save_progress(p)
    return {"ok": True}


def act_video_quiz(body):
    vid, answers = body["id"], body["answers"]
    qs = VIDEO[vid]["quiz"]
    results = []
    with LOCK:
        p = load_progress()
        s = vp(p, vid)
        prev = s.get("quiz") or {}
        seen, gained = set(prev.get("right", [])), 0
        for i, q in enumerate(qs):
            right = (answers[i] if i < len(answers) else None) == q["answer"]
            results.append({"right": right, "answer": q["answer"], "why": q.get("why", "")})
            if right and i not in seen:
                seen.add(i)
                gained += XP["question"]
        score = sum(r["right"] for r in results)
        passed = score == len(qs)
        s["quiz"] = {"best": max(score, prev.get("best", 0)), "of": len(qs), "right": sorted(seen),
                     "passed": prev.get("passed") or (int(time.time()) if passed else None)}
        event(p, "vquiz", vid, gained)
        save_progress(p)
    return {"results": results, "score": score, "of": len(qs), "passed": passed}


def act_video_check(body):
    vid, tid = body["id"], str(body["task"])
    t = next(t for t in VIDEO[vid]["tasks"] if t["id"] == tid)
    code, out = run_in_lab(t["lab"], t["check"])
    ok = code == 0
    with LOCK:
        p = load_progress()
        s = vp(p, vid)
        first = ok and tid not in s["tasks"]
        if first:
            s["tasks"][tid] = int(time.time())
            event(p, "vtask", f"{vid}#{tid}", XP["task"])
        elif not ok:
            event(p, "try", f"{vid}#{tid}", 0)
        save_progress(p)
    return {"ok": ok, "first": first, "already": ok and not first}


# ---------- break/fix challenge actions ----------

def cp(p, cid):
    return p.setdefault("challenges", {}).setdefault(cid, {"started": None, "hints": 0, "helped": False, "best": None,
                                                          "solved": None, "runs": 0, "times": []})


def act_challenge_start(body):
    """Break things (the challenge's setup), then start the clock. Starting again resets the incident."""
    c = CHALLENGE[body["id"]]
    code, out = run_in_lab(c["lab"], c["setup"], timeout=300)
    if code != 0:
        return {"ok": False, "out": out[-1500:]}
    with LOCK:
        p = load_progress()
        s = cp(p, c["id"])
        s.update(started=time.time(), hints=0, helped=False)
        event(p, "chstart", c["id"], 0)
        save_progress(p)
    return {"ok": True, "started": s["started"]}


def act_challenge_hint(body):
    c = CHALLENGE[body["id"]]
    with LOCK:
        p = load_progress()
        s = cp(p, c["id"])
        n = int(body.get("n", s["hints"] + 1))
        if s.get("started") and n > s["hints"]:
            s["hints"] = min(n, len(c["hints"]))
        save_progress(p)
    return {"hints": s["hints"], "penalty": HINT_PENALTY}


def act_challenge_check(body):
    c = CHALLENGE[body["id"]]
    code, out = run_in_lab(c["lab"], c["check"], timeout=150)
    ok = code == 0
    with LOCK:
        p = load_progress()
        s = cp(p, c["id"])
        res = {"ok": ok, "secs": None, "best": s.get("best"), "new_best": False, "xp": 0, "first": False}
        if not ok:
            event(p, "try", "ch:" + c["id"], 0)
            save_progress(p)
            return res
        if s.get("started"):
            secs = int(time.time() - s["started"]) + HINT_PENALTY * s.get("hints", 0)
            before = medal(c, s)
            first = not s.get("solved")
            s["runs"] = s.get("runs", 0) + 1
            s["solved"] = s.get("solved") or int(time.time())
            gained = CH_XP.get(c["level"], 30) // (2 if s.get("helped") else 1) if first else 0
            if not s.get("helped"):
                res["secs"] = secs
                s["times"] = (s.get("times", []) + [secs])[-10:]
                if s.get("best") is None or secs < s["best"]:
                    s["best"], res["new_best"] = secs, True
                if medal(c, s) == "gold" and before != "gold":
                    gained += GOLD_BONUS
            s["started"] = None
            gained = event(p, "challenge", c["id"], gained)
            res.update(best=s.get("best"), xp=gained, first=first, helped=s.get("helped", False))
            check_boss(p, c["module"])
            save_progress(p)
        res.update(medal=medal(c, s), fix=c["fix"] if s.get("solved") else None)
    return res


def act_challenge_giveup(body):
    """Show what was wrong. The run still counts as solved when you fix it, but without a time or medal."""
    c = CHALLENGE[body["id"]]
    with LOCK:
        p = load_progress()
        s = cp(p, c["id"])
        if s.get("started"):
            s["helped"] = True
        save_progress(p)
    return {"fix": c["fix"], "hints": c["hints"]}


def act_challenge_debrief(body):
    """The write-up, once you've solved it."""
    c = CHALLENGE[body["id"]]
    with LOCK:
        p = load_progress()
        solved = bool((p.get("challenges", {}).get(c["id"]) or {}).get("solved"))
    if not solved:
        raise KeyError("not solved yet")
    return {"fix": c["fix"]}


# ---------- boss levels: a timed quiz from the whole topic + its boss challenge ----------

def boss_pool(mid):
    """Every quiz question in the topic: lesson quizzes and the Feed's quiz/scenario cards. The capstone
    (which has few of its own) draws from every topic: it's the final exam."""
    mods = [m for m in COURSE if m["id"] == mid]
    if mid == "capstone":
        mods = COURSE
    refs = [f"L|{m['id']}/{l['id']}|{i}" for m in mods for l in m["lessons"] for i in range(len(l.get("quiz", [])))]
    ids = {m["id"] for m in mods}
    refs += [f"F|{c['id']}" for c in FEED if c["module"] in ids and c["type"] in ("quiz", "scenario")]
    return refs


def boss_q(ref):
    kind, *rest = ref.split("|")
    if kind == "L":
        m, l = LESSONS[rest[0]]
        q = l["quiz"][int(rest[1])]
        return {"q": q["q"], "choices": q["choices"], "answer": q["answer"], "why": q.get("why", ""), "from": l["title"]}
    c = CARDS[rest[0]]
    return {"q": c["q"], "choices": c["choices"], "answer": c["answer"], "why": c.get("why", ""), "from": "the Feed"}


def check_boss(p, mid):
    """Hand out the boss reward once, the moment both halves are done."""
    if mid not in BOSS_TASK:
        return
    b = p.setdefault("bosses", {}).setdefault(mid, {})
    if boss_state(p, mid)["beaten"] and not b.get("beaten"):
        b["beaten"] = int(time.time())
        event(p, "boss", mid, 150)


def act_boss_start(body):
    mid = body["module"]
    pool = boss_pool(mid)
    if mid not in BOSS_TASK or not pool:
        raise KeyError(mid)
    n = min(len(pool), 15 if mid == "capstone" else BOSS_QUESTIONS)
    refs = random.sample(pool, n)
    limit = n * BOSS_SECONDS_PER_Q
    with LOCK:
        p = load_progress()
        b = p.setdefault("bosses", {}).setdefault(mid, {})
        b["active"] = {"refs": refs, "started": time.time(), "limit": limit}
        save_progress(p)
    qs = [boss_q(r) for r in refs]
    return {"questions": [{"q": q["q"], "choices": q["choices"], "from": q["from"]} for q in qs], "limit": limit,
            "need": -(-n * 8 // 10)}


def act_boss_submit(body):
    mid, answers = body["module"], body["answers"]
    with LOCK:
        p = load_progress()
        b = p.setdefault("bosses", {}).setdefault(mid, {})
        act = b.pop("active", None)
        if not act:
            raise KeyError("no boss fight running")
        took = time.time() - act["started"]
        late = took > act["limit"] + 15            # a little grace for the network
        results, score = [], 0
        for i, ref in enumerate(act["refs"]):
            q = boss_q(ref)
            a = answers[i] if i < len(answers) else None
            right = a == q["answer"] and not late
            score += right
            results.append({"right": right, "answer": q["answer"], "why": q["why"]})
            if ref.startswith("L|") and a is not None and a != q["answer"]:
                review_add(p, ref.split("|")[1] + "?" + ref.split("|")[2])     # missed lesson questions go to Review
        n = len(act["refs"])
        need = -(-n * 8 // 10)
        passed = score >= need and not late
        b["tries"] = b.get("tries", 0) + 1
        b["best"] = max(score, b.get("best") or 0)
        b["of"] = n
        first = passed and not b.get("passed")
        if passed and not b.get("passed"):
            b["passed"] = int(time.time())
        event(p, "bossquiz", mid, 50 if first else 0)
        check_boss(p, mid)
        save_progress(p)
        st = boss_state(p, mid)
    return {"results": results, "score": score, "of": n, "need": need, "passed": passed, "late": late,
            "secs": int(took), "first": first, "boss": st}


def act_resource(body):
    url = body["url"]
    if url not in RESOURCE_URLS and url not in CERT_URLS:
        raise KeyError(url)
    with LOCK:
        p = load_progress()
        r = p.setdefault("resources", {})
        gained = 0
        if body.get("on", True):
            if url not in r:
                r[url] = int(time.time())
                if not any(e["kind"] == "resource" and e["ref"] == url for e in p["events"]):
                    gained = 5
                    event(p, "resource", url, gained)
        else:
            r.pop(url, None)
        save_progress(p)
    return {"ok": True, "xp": gained}


def log_academy(kind, ref, xp):
    with LOCK:
        p = load_progress()
        event(p, kind, ref, xp)
        save_progress(p)


def act_gym_check(body):
    """A step of a hands-on lab. Done steps are kept here too, so a lab carries on on another device."""
    r = gym.check(body, run_in_lab, lab_env)
    if r["ok"]:
        with LOCK:
            p = load_progress()
            r["xp"] = event(p, "gym", f"{gym.lab_of(body)}/{body['id']}", XP["gym"])
            save_progress(p)
    return r


academy.LOG = log_academy
game.mount(sys.modules[__name__])
PROBLEMS += game.PROBLEMS
ACTIONS = academy.ACTIONS | quick.ACTIONS | game.ACTIONS | {"read": act_read, "walk": act_walk, "open": act_open, "check": act_check, "quiz": act_quiz,
           "review-answer": act_review_answer, "settings": act_settings, "reset-lesson": act_reset_lesson,
           "feed-seen": act_feed_seen, "feed-answer": act_feed_answer, "feed-like": act_feed_like,
           "feed-save": act_feed_save, "feed-folder": act_feed_folder, "feed-settings": act_feed_settings,
           "video-watched": act_video_watched, "milestone": act_milestone, "video-quiz": act_video_quiz, "video-check": act_video_check,
           "challenge-start": act_challenge_start, "challenge-hint": act_challenge_hint, "challenge-check": act_challenge_check,
           "challenge-giveup": act_challenge_giveup, "challenge-debrief": act_challenge_debrief,
           "boss-start": act_boss_start, "boss-submit": act_boss_submit, "resource": act_resource,
           "reps-answer": act_reps_answer, "reps-settings": act_reps_settings,
           "sprint": act_sprint, "sprint-settings": act_sprint_settings,
           "gym-check": act_gym_check, "gym-mark": lambda b: gym.mark(b, lab_env), "gym-reset": lambda b: gym.reset(b, run_in_lab)}
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".svg": "image/svg+xml", ".png": "image/png", ".json": "application/json"}


def _version():
    """Changes when the pages or the lessons do, so a tab that's still open from before can tell."""
    h = hashlib.sha256()
    for root, dirs, files in os.walk(HERE):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for f in sorted(files):
            if f.endswith((".js", ".html", ".css", ".md", ".yaml", ".txt", ".py")):
                with open(os.path.join(root, f), "rb") as fh:
                    h.update(f.encode() + b"\0" + fh.read())
    return h.hexdigest()[:12]


VERSION = _version()
BY_POSITION = {"quiz", "academy-quiz"}       # answers are matched by place in the list, so they only fit the questions you were shown
_SEEN, _SEEN_LOCK = collections.OrderedDict(), threading.Lock()


def once(rid, fn, body):
    """Runs a request once. When the page sends the same one again (the reply got lost on the way), it gets the first reply."""
    if not rid:
        return fn(body)
    with _SEEN_LOCK:
        box = _SEEN.setdefault(rid, {"lock": threading.Lock()})
        while len(_SEEN) > 300:
            _SEEN.popitem(last=False)
    with box["lock"]:                        # a second copy waits here until the first one is done
        if "out" not in box:
            box["out"] = fn(body)            # an error isn't kept: the next copy may try for real
        return box["out"]


class Handler(BaseHTTPRequestHandler):
    server_version = "course"

    def log_message(self, fmt, *args):
        pass

    def send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Course", VERSION)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        try:
            if path == "/api/course":
                return self.send(200, {"modules": public_course(), "problems": PROBLEMS, "cards": public_cards(),
                                       "levels": LEVEL_NAMES, "videos": public_videos(),
                                       "roadmap": ROADMAP, "challenges": public_challenges(), "resources": RESOURCES, "certs": CERTS,
                                       "ranks": RANKS, "hint_penalty": HINT_PENALTY, "ch_xp": CH_XP,
                                       "boss_pools": {m: len(boss_pool(m)) for m in BOSS_TASK},
                                       "event": public_event(), "gyms": gym.summary()} | game.public())
            if path == "/api/feed":
                q = parse_qs(urlparse(self.path).query)
                with LOCK:
                    p = load_progress()
                skip = [x for x in q.get("skip", [""])[0].split(",") if x]
                n = max(1, min(30, int(q.get("n", ["10"])[0])))
                return self.send(200, {"cards": feed_batch(p, n, skip, q.get("module", [""])[0] or None),
                                       "next_due": feed_next_due(p)})
            if path == "/api/reps":
                q = parse_qs(urlparse(self.path).query)
                with LOCK:
                    p = load_progress()
                skip = {x for x in q.get("skip", [""])[0].split(",") if x}
                n = max(1, min(20, int(q.get("n", ["8"])[0])))
                return self.send(200, {"items": reps_batch(p, n, q.get("module", [""])[0] or None, skip)})
            if path.startswith("/api/quick/"):
                return self.send(200, quick.get(unquote(path[len("/api/quick/"):]), parse_qs(urlparse(self.path).query)))
            if path.startswith("/api/academy"):
                return self.send(200, academy.get(unquote(path[len("/api/academy"):])))
            if path == "/api/state":
                return self.send(200, state())
            if path == "/api/gym":
                lab = parse_qs(urlparse(self.path).query).get("lab", ["docker"])[0]
                return self.send(200, gym.public(gym.lab_of({"lab": lab}), run_in_lab) | {"done": game.gym_done(lab)})
            if path.startswith("/api/live/"):
                key, n = unquote(path[len("/api/live/"):]).rsplit("/", 1)
                return self.send(200, live(key, int(n)))
            if path.startswith("/api/review"):
                with LOCK:
                    p = load_progress()
                return self.send(200, {"questions": review_set(p, "practice" in path)})
            name = "index.html" if path in ("/", "") else "gym.html" if path.rstrip("/") in ("/docker", "/gym") or path.startswith("/gym/") else path.lstrip("/")
            full = os.path.normpath(os.path.join(HERE, "static", name))
            if not full.startswith(os.path.join(HERE, "static")) or not os.path.isfile(full):
                full = os.path.join(HERE, "static", "index.html")     # the page does its own routing
            ext = os.path.splitext(full)[1]
            return self.send(200, open(full, "rb").read(), TYPES.get(ext, "application/octet-stream"))
        except (KeyError, IndexError, ValueError, StopIteration):
            return self.send(404, {"error": "not found"})

    def do_POST(self):
        name = urlparse(self.path).path.removeprefix("/api/")
        fn = ACTIONS.get(name)
        if not fn:
            return self.send(404, {"error": "not found"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(min(n, 65536)) or b"{}")
            seen = self.headers.get("X-Course")
            if name in BY_POSITION and seen and seen != VERSION:
                return self.send(409, {"error": "the course was updated"})
            return self.send(200, once(self.headers.get("X-Request", "")[:64], fn, body))
        except (KeyError, IndexError, ValueError, StopIteration, TypeError):
            return self.send(400, {"error": "bad request"})


class Server(ThreadingHTTPServer):
    request_queue_size = 64      # a page asks for many files at once, and with the usual 5 some of them are turned away


if __name__ == "__main__":
    for msg in PROBLEMS:
        print("course problem:", msg, flush=True)
    addr = os.environ.get("COURSE_ADDR", "127.0.0.1")
    port = int(os.environ.get("COURSE_PORT", "7700"))
    print(f"course on {addr}:{port}: {len(COURSE)} modules, {len(LESSONS)} lessons, {len(FEED)} feed cards, "
          f"{len(VIDEOS)} videos, {len(ROADMAP)} roadmap stages, {len(CHALLENGES)} challenges, "
          f"{len(RESOURCE_URLS)} resources, {len(REPS)} reps", flush=True)
    Server((addr, port), Handler).serve_forever()
