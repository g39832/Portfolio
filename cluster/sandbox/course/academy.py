"""The program: stages -> courses -> modules -> lessons -> activities.

  course/academy/programs/*.yaml          the plan: stages with their hours, milestones, projects, optional tracks
  course/academy/courses/<id>/course.yaml the syllabus: objectives, grading
  course/academy/courses/<id>/path.yaml   the part of the course that its stage asks for; the rest is optional
  course/academy/courses/<id>/NN-*.md     one file per module, with its lessons (format: lessonfile.py)
  course/academy/courses/<id>/assignments.md  homework, lab reports, exams and the final project
  course/academy/courses/<id>/bosses.md   optional: boss challenges, each at the end of a few modules (an act)
  /work/.course/academy.db                what you've done (SQLite): parts, tasks, attempts, reports

A course knows nothing about programs, so two programs can share one. Nothing here reads or changes
the older lessons' progress.json, except that finished work is added to its event list (streak and XP).
See academy/README.md for the file formats. Test every lab with ../test-academy.py.
"""
import glob, hashlib, json, os, random, re, sqlite3, subprocess, threading, time

import yaml

import lessonfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "academy")
SANDBOX = os.environ.get("SANDBOX", "/opt/sandbox")
WORK = os.environ.get("WORK", "/work")
DB = os.path.join(WORK, ".course", "academy.db")
LOCK = threading.RLock()
PARTS = ("start", "watch", "read", "do", "prove")
MAX_STEPS = 8
QUIZ_PASS, TEST_PASS = 0.8, 0.8
MASTERY_WAIT = 7 * 86400          # mastery is checked a week after the module test, so it's memory and not luck
RETRY_WAIT = (120, 600)           # seconds before a failed quiz opens again: after the first try, and after every later one
GRACE = 120                       # seconds after time's up that a submission still counts
# Looking pays a little, showing that you can do it pays the most.
XP = {"part": 5, "quiz": 20, "lab": 15, "homework": 40, "report": 30, "test": 50, "mastery": 75, "exam": 150, "project": 200, "boss": 200}
LETTERS = [(93, "A"), (90, "A-"), (87, "B+"), (83, "B"), (80, "B-"), (77, "C+"), (73, "C"), (70, "C-"), (60, "D"), (0, "F")]


# ---------- loading ----------

def _prep_question(where, q, problems):
    """Two kinds. choices + answer (an index), or accept: a list of patterns a typed answer must match."""
    if not q.get("q") or not q.get("why"):
        problems.append(f"{where}: a question needs q and why ({str(q.get('q'))[:50]!r})")
    if "accept" in q:
        for a in q["accept"]:
            try:
                re.compile(a)
            except re.error as e:
                problems.append(f"{where}: bad pattern {a!r}: {e}")
        if not q.get("show") or not typed_right(q, q["show"]):
            problems.append(f"{where}: `show` must be an answer that `accept` takes ({q.get('q', '')[:50]!r})")
    elif not (isinstance(q.get("choices"), list) and 0 <= q.get("answer", -1) < len(q["choices"])):
        problems.append(f"{where}: needs choices and an answer in range ({q.get('q', '')[:50]!r})")
    elif not q.get("_mixed"):
        right, order = q["choices"][q["answer"]], list(q["choices"])
        if len(set(map(str, order))) != len(order):
            problems.append(f"{where}: repeated choice ({q['q'][:50]!r})")
        random.Random(hashlib.sha256(q["q"].encode()).digest()).shuffle(order)
        q["choices"], q["answer"], q["_mixed"] = order, order.index(right), True


def typed_right(q, text):
    """Spaces are squeezed and the ends trimmed, so only the meaning counts. Case counts, as it does in Linux."""
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    return any(re.fullmatch(a, s) for a in q["accept"])


def _prep_task(where, t, problems):
    for k in ("title", "text", "check", "solve"):
        if not t.get(k):
            problems.append(f"{where}: needs {k}")
    t.setdefault("hints", [])
    t.setdefault("setup", "")
    t.setdefault("check", "no 'This task has no check yet.'")


def load():
    problems, courses, programs = [], {}, []
    for d in sorted(glob.glob(os.path.join(ROOT, "courses", "*", "course.yaml"))):
        c = yaml.safe_load(open(d, encoding="utf-8"))
        cid, seen, vids = c["id"], set(), {}
        c["modules"] = []
        try:
            extra = lessonfile.parse(open(os.path.join(os.path.dirname(d), "assignments.md"), encoding="utf-8").read(), "assignments.md")
            c.update({k: extra[k] for k in ("homework", "reports", "exams", "project")})
        except (OSError, lessonfile.FormatError) as e:
            problems.append(f"{cid}: {e}")
            continue                                  # a course without its assignments can't be graded, so leave it out
        c["bosses"], bp = [], os.path.join(os.path.dirname(d), "bosses.md")
        if os.path.exists(bp):
            try:
                c["bosses"] = lessonfile.parse(open(bp, encoding="utf-8").read(), "bosses.md")["bosses"]
            except lessonfile.FormatError as e:
                problems.append(f"{cid}: {e}")
        for path in sorted(glob.glob(os.path.join(os.path.dirname(d), "[0-9]*.md"))):
            try:
                m = lessonfile.parse(open(path, encoding="utf-8").read(), os.path.basename(path))["module"]
            except lessonfile.FormatError as e:
                problems.append(str(e))
                continue
            for l in m["lessons"]:
                where = f"{cid}/{l['id']}"
                if l["id"] in seen:
                    problems.append(f"{where}: repeated lesson id")
                seen.add(l["id"])
                l["module"] = m["id"]
                for k in ("title", "minutes", "goals", "big", "like", "words", "steps", "remember", "watch", "read", "lab", "quiz"):
                    if not l.get(k):
                        problems.append(f"{where}: needs {k}")
                if len(l.get("steps") or []) > MAX_STEPS:
                    problems.append(f"{where}: {len(l['steps'])} steps, keep it to {MAX_STEPS}")
                for i, s in enumerate(l.get("steps") or []):
                    if not s.get("say") or not s.get("title"):
                        problems.append(f"{where} step {i + 1}: needs title and say")
                    if any(len(p) != 2 for p in s.get("parts") or []):
                        problems.append(f"{where} step {i + 1}: each part needs [piece, meaning]")
                    if s.get("ask"):
                        _prep_question(f"{where} step {i + 1}", s["ask"], problems)
                if any(len(w) != 2 for w in l.get("words") or []):
                    problems.append(f"{where}: each word needs [word, meaning]")
                for v in l.get("watch") or []:
                    if not re.fullmatch(r"[\w-]{11}", v.get("yt", "")) or not all(v.get(k) for k in ("title", "by", "why", "look")):
                        problems.append(f"{where}: a video needs yt, title, by, why, look ({v.get('title')})")
                    if v.get("to") and v["to"] <= v.get("from", 0):
                        problems.append(f"{where}: video {v['yt']} ends before it starts")
                l["pages"] = _pages(l.get("read") or "")
                lab = l.get("lab") or {}
                l["base"] = _base(l) if all(l.get(k) for k in ("steps", "read", "lab", "quiz")) else l.get("minutes")
                for i, t in enumerate(lab.get("tasks") or []):
                    t["id"] = str(i)
                    _prep_task(f"{where} lab task {i + 1}", t, problems)
                if not lab.get("tasks"):
                    problems.append(f"{where}: the lab needs tasks")
                for q in l.get("quiz") or []:
                    _prep_question(where, q, problems)
            for q in m.get("exam") or []:
                _prep_question(f"{cid}/{m['id']} exam pool", q, problems)
            if m.get("solo"):
                _prep_task(f"{cid}/{m['id']} solo", m["solo"], problems)
            else:
                problems.append(f"{cid}/{m['id']}: needs a solo task")
            c["modules"].append(m)
        mods = [m["id"] for m in c["modules"]]
        for h in c.get("homework") or []:
            if h.get("after") not in mods:
                problems.append(f"{cid} homework {h.get('id')}: after must be a module id")
            for i, t in enumerate(h["tasks"]):
                t["id"] = str(i)
                _prep_task(f"{cid} homework {h['id']} task {i + 1}", t, problems)
        for r in c.get("reports") or []:
            if r.get("after") not in mods or not r.get("rubric") or not r.get("sample"):
                problems.append(f"{cid} report {r.get('id')}: needs after, rubric and sample")
        for e in c.get("exams") or []:
            if any(m not in mods for m in e["modules"]) or not e.get("practical"):
                problems.append(f"{cid} exam {e.get('id')}: unknown module, or no practical")
            for i, t in enumerate(e["practical"]["tasks"]):
                t["id"] = str(i)
                _prep_task(f"{cid} exam {e['id']} goal {i + 1}", t, problems)
        start = 0
        for b in c["bosses"]:                         # a boss closes an act: the modules since the boss before it
            if b["after"] not in mods[start:]:
                problems.append(f"{cid} boss {b['id']}: after must be a module later than the boss before it")
                b["modules"] = []
            else:
                end = mods.index(b["after"]) + 1
                b["modules"], start = mods[start:end], end
            for i, t in enumerate(b["tasks"]):
                t["id"] = str(i)
                _prep_task(f"{cid} boss {b['id']} goal {i + 1}", t, problems)
                if not t.get("why"):
                    problems.append(f"{cid} boss {b['id']} goal {i + 1}: needs why")
        if len({b["id"] for b in c["bosses"]}) != len(c["bosses"]):
            problems.append(f"{cid}: repeated boss id")
        for i, t in enumerate((c.get("project") or {}).get("tasks") or []):
            t["id"] = str(i)
            _prep_task(f"{cid} project goal {i + 1}", t, problems)
        _load_path(c, os.path.dirname(d), problems)
        if sum(g["weight"] for g in c["grading"]) != 100:
            problems.append(f"{cid}: the grading weights must add up to 100")
        courses[cid] = c
    for path in sorted(glob.glob(os.path.join(ROOT, "programs", "*.yaml"))):
        p = yaml.safe_load(open(path, encoding="utf-8"))
        problems += [f"program {p['id']}: {x}" for x in _plan_problems(p, courses)]
        programs.append(p)
    return programs, courses, problems


def _load_path(c, folder, problems):
    """path.yaml: which part of the course its stage asks for. Without one, all of it counts."""
    f = os.path.join(folder, "path.yaml")
    c["path"] = None
    if not os.path.exists(f):
        return
    p, cid = yaml.safe_load(open(f, encoding="utf-8")), c["id"]
    have = {"optional": {l["id"] for m in c["modules"] for l in m["lessons"]}, "homework": {h["id"] for h in c["homework"]}, "bosses": {b["id"] for b in c["bosses"]}}
    for k, ids in have.items():
        problems.extend(f"{cid} path: no {k} {x}" for x in p.get(k) or [] if x not in ids)
    t = p["test"]
    e = next((e for e in c["exams"] if e["id"] == t["from"]), None)
    if not e or any(not 0 <= i < len(e["practical"]["tasks"]) for i in t["goals"]):
        problems.append(f"{cid} path: the test takes its goals from an exam of this course")
        return
    p["core"] = have["optional"] - set(p["optional"])
    c["path"] = p


def _base(l):
    """Minutes for a lesson without its videos: reading, doing the steps, the lab and the quiz."""
    words = sum(len(x.split()) for s in l["steps"] for x in (s.get("say", ""), s.get("see", ""), *(m for _, m in s.get("parts") or [])))
    words += len(l["read"].split()) + sum(len(t["text"].split()) for t in l["lab"]["tasks"])
    return 5 * max(1, round((words / 130 + 0.75 * len(l["steps"]) + 5 * len(l["lab"]["tasks"]) + 0.8 * len(l["quiz"])) / 5))


def _plan_problems(p, courses):
    """The plan promises hours and stages. What it says has to add up."""
    out, at, total = [], {}, 0
    for s in p["stages"]:
        total += sum(s["hours"].values())
        at[s["id"]] = total
        if s.get("course") and (s["course"] not in courses or not courses[s["course"]]["path"]):
            out.append(f"stage {s['id']}: {s['course']} has no path")
    if total != p["hours"]:
        out.append(f"the stages take {total} hours, and the plan says {p['hours']}")
    for m in p["milestones"]:
        if at.get(m["after"]) != m["hours"]:
            out.append(f"milestone {m['title']}: {m['hours']} hours isn't the end of stage {m['after']}")
    for kind in ("stages", "projects", "tracks"):
        ids = [x["id"] for x in p[kind]]
        if len(ids) != len(set(ids)):
            out.append(f"{kind}: repeated id")
    out += [f"project {x['id']}: unknown stage" for x in p["projects"] if x["stage"] not in at]
    return out


def _pages(text):
    """The written part is split at each `## ` heading, so it reads one short page at a time."""
    out = []
    for chunk in re.split(r"(?m)^## ", text):
        if chunk.strip():
            title, _, body = chunk.partition("\n")
            out.append({"title": title.strip(), "body": body.strip()})
    return out


PROGRAMS, COURSES, PROBLEMS = load()
LESSON = {(cid, l["id"]): (m, l) for cid, c in COURSES.items() for m in c["modules"] for l in m["lessons"]}
MODULE = {(cid, m["id"]): m for cid, c in COURSES.items() for m in c["modules"]}


# ---------- what the page gets (never answers, checks or solutions) ----------

def _pub_q(q):
    return {"q": q["q"], "choices": q.get("choices"), "typed": "accept" in q}


def _pub_t(t, hints=True):
    out = {k: t.get(k) for k in ("id", "title", "text")}
    out["hints"] = t["hints"] if hints else []
    return out


def public_programs():
    return PROGRAMS


def public_course(cid):
    c = COURSES[cid]
    out = {k: v for k, v in c.items() if k not in ("modules", "homework", "reports", "exams", "project", "bosses", "path")}
    if c["path"]:
        p, t = c["path"], c["path"]["test"]
        out["path"] = {k: p[k] for k in ("stage", "optional", "homework", "bosses")} | {
            "test": {k: t[k] for k in ("id", "title", "about", "minutes", "pass")} | {"goals": len(t["goals"])}}
    out["modules"] = [{k: m.get(k) for k in ("id", "title", "about", "goals")} |
                      {"lessons": [{"id": l["id"], "title": l["title"], "minutes": l["minutes"], "base": l["base"], "goals": l["goals"],
                                    "watch": [{"title": v["title"], "by": v["by"]} for v in l["watch"]], "tasks": len(l["lab"]["tasks"])}
                                   for l in m["lessons"]]} for m in c["modules"]]
    out["homework"] = [{k: h.get(k) for k in ("id", "title", "after", "about", "minutes")} | {"tasks": [_pub_t(t, False) for t in h["tasks"]]} for h in c["homework"]]
    out["reports"] = [{k: r.get(k) for k in ("id", "title", "after", "about", "sections", "rubric", "words")} for r in c["reports"]]
    out["exams"] = [{k: e.get(k) for k in ("id", "title", "after", "about", "minutes", "questions", "pass", "modules")} |
                    {"goals": len(e["practical"]["tasks"])} for e in c["exams"]]
    out["bosses"] = [{k: b[k] for k in ("id", "title", "after", "about", "minutes", "act", "modules")} | {"goals": [t["title"] for t in b["tasks"]]} for b in c["bosses"]]
    pr = c["project"]
    out["project"] = {k: pr.get(k) for k in ("title", "about", "brief", "writeup")} | {"tasks": [_pub_t(t, False) for t in pr["tasks"]]}
    return out


def public_lesson(cid, lid):
    m, l = LESSON[(cid, lid)]
    out = {k: l[k] for k in ("id", "title", "minutes", "base", "goals", "big", "like", "words", "remember", "watch", "pages", "module")}
    out["needs"] = l.get("needs", "")
    out["steps"] = [s | ({"ask": s["ask"]} if s.get("ask") else {}) for s in l["steps"]]
    out["lab"] = {"about": l["lab"].get("about", ""), "tasks": [_pub_t(t) for t in l["lab"]["tasks"]]}
    out["quiz"] = [_pub_q(q) for q in l["quiz"]]
    return out


# ---------- the database ----------

SCHEMA = """
create table if not exists part(course text, lesson text, part text, at integer, primary key(course, lesson, part));
create table if not exists place(course text primary key, lesson text, part text, at integer);
create table if not exists step(course text, lesson text, pos integer, primary key(course, lesson));
create table if not exists task(course text, ref text, at integer, hints integer default 0, primary key(course, ref));
create table if not exists attempt(id integer primary key, course text, kind text, ref text, started integer, due integer,
  submitted integer, questions text, vars text, answers text, goals text default '{}', score real, detail text);
create index if not exists attempt_by on attempt(course, kind, ref);
create table if not exists flag(course text, lesson text, yt text, at integer, primary key(course, yt));
create table if not exists reread(course text, lesson text, at integer, primary key(course, lesson));
create table if not exists repo(project text primary key, url text, at integer);
create table if not exists report(course text, ref text, text text, marks text, at integer, handed integer, primary key(course, ref));
"""


def db():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    return c


class Store:
    """`with Store() as d:` one short transaction, always closed."""
    def __enter__(self):
        LOCK.acquire()
        try:
            self.c = db()
        except BaseException:
            LOCK.release()
            raise
        return self.c

    def __exit__(self, kind, *_):
        try:
            self.c.commit() if kind is None else self.c.rollback()
            self.c.close()
        finally:
            LOCK.release()


# ---------- the campus server: checks and setups run there as root ----------

# Small helpers every check and setup can use. no "text" stops the check and shows the learner the text.
PRELUDE = r"""
umask 022; W=$U/work
no() { echo "$*"; exit 1; }
f() { for x in "$@"; do [ -e "$x" ] || no "I can't find ${x/#$U/\~} yet."; done; }
is() { f "$1"; [ "$(tr -s '[:space:]' ' ' < "$1" | sed 's/^ //; s/ $//')" = "$(printf %s "$2" | tr -s '[:space:]' ' ' | sed 's/^ //; s/ $//')" ] || no "${1/#$U/\~} is there, but what's in it isn't right yet."; }
st() { runuser -u student -- env HOME=$U bash -lc "$1"; }
mk() { install -d -o student -g student "$@"; }
own() { chown -R student:student "$@"; }
"""


def campus(script, env=None, timeout=60, name=None):
    """Run a bash script on the campus server (a container in the lab's own Docker). -> (exit code, output)"""
    name = name or os.environ.get("CAMPUS_NAME", "campus")
    e = dict(os.environ, CAMPUS_NAME=name)
    tool = os.path.join(SANDBOX, "campus")
    try:
        up = subprocess.run(["bash", tool, "up", "-q"], env=e, capture_output=True, text=True, timeout=600)
        if up.returncode:
            return 125, "The campus server didn't start:\n" + (up.stdout + up.stderr)[-1500:]
        flags = [x for k, v in (env or {}).items() for x in ("-e", f"{k}={v}")]
        # Its own process group and `timeout` inside, so a check that hangs is stopped on the server too.
        r = subprocess.run(["docker", "exec", "-i", "-u", "root", "-w", "/home/student", *flags, "-e", "U=/home/student", name,
                            "timeout", "-k", "2", str(timeout), "bash", "-s"],
                           input=PRELUDE + script, env=e, capture_output=True, text=True, errors="replace", timeout=timeout + 15)
        return r.returncode, (r.stdout + r.stderr)[-4000:]
    except subprocess.TimeoutExpired:
        return 124, "(took too long)"
    except OSError as ex:
        return 125, str(ex)


# ---------- finding things ----------

def _group(cid, ref):
    """ref is l:<lesson> | h:<homework> | p | s:<module> -> (tasks, setup shared by all of them, xp kind)"""
    c, (kind, _, rid) = COURSES[cid], ref.partition(":")
    if kind == "l":
        lab = LESSON[(cid, rid)][1]["lab"]
        return lab["tasks"], lab.get("setup", ""), "lab"
    if kind == "h":
        h = next(h for h in c["homework"] if h["id"] == rid)
        return h["tasks"], h.get("setup", ""), "homework"
    if kind == "p":
        return c["project"]["tasks"], c["project"].get("setup", ""), "project"
    raise KeyError(ref)


def _exam(cid, eid):
    return next(e for e in COURSES[cid]["exams"] if e["id"] == eid)


def _pool(cid, mids):
    """Every question of these modules, by a name that survives edits elsewhere: <module>/<hash of the question>."""
    out = {}
    for m in COURSES[cid]["modules"]:
        if m["id"] in mids:
            qs = [q for l in m["lessons"] for q in l["quiz"]] + (m.get("exam") or [])
            for q in qs:
                out[f"{m['id']}/{hashlib.sha256(q['q'].encode()).hexdigest()[:10]}"] = q
    return out


def _draw(cid, mids, n, avoid=(), exam_first=False):
    """n questions, spread evenly over the modules. Ones you had last time are only used when there's nothing else."""
    pool, picked = _pool(cid, mids), []
    exam_only = {hashlib.sha256(q["q"].encode()).hexdigest()[:10] for m in COURSES[cid]["modules"] for q in m.get("exam") or []}
    by = {}
    for k in pool:
        by.setdefault(k.split("/")[0], []).append(k)
    for ks in by.values():
        random.shuffle(ks)
        ks.sort(key=lambda k: (k in avoid, exam_first and k.split("/")[1] not in exam_only))
    while len(picked) < min(n, len(pool)):
        for ks in by.values():
            if ks and len(picked) < n:
                picked.append(ks.pop(0))
    random.shuffle(picked)
    return picked


def _mark(q, a):
    return typed_right(q, a) if "accept" in q else a == q["answer"]


def _reveal(q, a):
    return {"right": _mark(q, a), "answer": q.get("answer"), "show": q.get("show"), "why": q["why"]}


# ---------- progress and grades ----------

def _attempts(d, cid, kind=None):
    q, a = "select * from attempt where course=?", [cid]
    if kind:
        q, a = q + " and kind=?", a + [kind]
    return d.execute(q + " order by id", a).fetchall()


def grades(d, cid):
    """Best result per item. `now` counts only what you've handed in, `final` counts the rest as zero."""
    c = COURSES[cid]
    done = {r["ref"] for r in d.execute("select ref from task where course=?", (cid,))}
    best = {}
    for r in _attempts(d, cid):
        if r["submitted"] and r["score"] is not None:
            k = (r["kind"], r["ref"])
            best[k] = max(best.get(k, 0), r["score"])
    reports = {r["ref"]: json.loads(r["marks"] or "[]") for r in d.execute("select * from report where course=? and handed is not null", (cid,))}

    def tasks(ref):
        ts = _group(cid, ref)[0]
        n = sum(f"{ref}#{t['id']}" in done for t in ts)
        return n / len(ts) if n else None

    items = {
        "quizzes": [(l["title"], best.get(("quiz", l["id"]))) for m in c["modules"] for l in m["lessons"]],
        "tests": [(m["title"], best.get(("test", m["id"]))) for m in c["modules"]],
        "labs": [(l["title"], tasks(f"l:{l['id']}")) for m in c["modules"] for l in m["lessons"]],
        "homework": [(h["title"], tasks(f"h:{h['id']}")) for h in c["homework"]],
        "reports": [(r["title"], (sum(reports[r["id"]]) / sum(x["points"] for x in r["rubric"])) if r["id"] in reports else None) for r in c["reports"]],
        "project": [(c["project"]["title"], tasks("p"))],
    }
    for e in c["exams"]:
        items[e["id"]] = [(e["title"], best.get(("exam", e["id"])))]
    rows, got, out_of, final = [], 0, 0, 0
    for g in c["grading"]:
        its = items[g["id"]]
        have = [s for _, s in its if s is not None]
        now = sum(have) / len(have) if have else None
        full = sum(have) / len(its)
        rows.append({"id": g["id"], "title": g["title"], "weight": g["weight"], "done": len(have), "of": len(its),
                     "now": now, "full": full, "items": [{"title": t, "score": s} for t, s in its]})
        final += g["weight"] * full
        if now is not None:
            got, out_of = got + g["weight"] * now, out_of + g["weight"]
    now = got / out_of * 100 if out_of else None
    exams = {e["id"]: best.get(("exam", e["id"])) for e in c["exams"]}
    last = c["exams"][-1]
    exam_ok = (exams[last["id"]] or 0) >= last["pass"]
    # Testing out: both exams at 90% shows you already know it, without doing the rest.
    tested_out = all((s or 0) >= 0.9 for s in exams.values())
    passed = (final >= c["pass"] and exam_ok) or tested_out
    letter = lambda x: next(n for lo, n in LETTERS if x >= lo - 0.5)
    return {"rows": rows, "now": now, "letter_now": letter(now) if now is not None else None, "final": final,
            "passed": passed, "tested_out": tested_out and not (final >= c["pass"] and exam_ok),
            "letter": letter(final if final >= c["pass"] else 90) if passed else None, "exams": exams}


def module_state(d, cid):
    """studied: watched, read and quizzed. practiced: every lab done. mastered: proved again a week later, no help."""
    parts = {}
    for r in d.execute("select lesson, part from part where course=?", (cid,)):
        parts.setdefault(r["lesson"], set()).add(r["part"])
    tests, masters = {}, {}
    for r in _attempts(d, cid):
        if r["submitted"] and r["score"] is not None:
            if r["kind"] == "test" and r["score"] >= TEST_PASS:
                tests.setdefault(r["ref"], r["submitted"])
            if r["kind"] == "mastery" and r["score"] >= TEST_PASS:
                masters.setdefault(r["ref"], r["submitted"])
    out = {}
    for m in COURSES[cid]["modules"]:
        ls = [parts.get(l["id"], set()) for l in m["lessons"]]
        need = [parts.get(l["id"], set()) for l in m["lessons"] if _core(cid, l["id"])]
        t = tests.get(m["id"])
        out[m["id"]] = {"core": sum(not _left(p) for p in need), "core_of": len(need), "lessons": sum(not _left(p) for p in ls), "of": len(ls),
                        "studied": all({"read", "prove"} <= p for p in need), "practiced": all("do" in p for p in need),
                        "test": t, "mastered": masters.get(m["id"]), "mastery_from": t + MASTERY_WAIT if t else None}
    return out


def course_state(cid):
    c = COURSES[cid]
    with Store() as d:
        parts = {}
        for r in d.execute("select lesson, part from part where course=?", (cid,)):
            parts.setdefault(r["lesson"], []).append(r["part"])
        place = d.execute("select * from place where course=?", (cid,)).fetchone()
        atts = _attempts(d, cid)
        return {
            "flags": [dict(r) for r in d.execute("select lesson, yt, at from flag where course=?", (cid,))],
            "parts": parts, "place": dict(place) if place else None,
            "steps": {r["lesson"]: r["pos"] for r in d.execute("select * from step where course=?", (cid,))},
            "tasks": {r["ref"]: r["at"] for r in d.execute("select * from task where course=?", (cid,))},
            "reports": {r["ref"]: {"text": r["text"], "marks": json.loads(r["marks"] or "[]"), "handed": r["handed"]}
                        for r in d.execute("select * from report where course=?", (cid,))},
            "attempts": [{"id": r["id"], "kind": r["kind"], "ref": r["ref"], "started": r["started"], "due": r["due"], "submitted": r["submitted"], "score": r["score"]}
                         for r in atts if r["kind"] != "quiz"],
            "quiz": {l["id"]: max((r["score"] for r in atts if r["kind"] == "quiz" and r["ref"] == l["id"]), default=None)
                     for m in c["modules"] for l in m["lessons"]},
            "modules": module_state(d, cid), "grades": grades(d, cid), "next": _next(d, cid, parts), "now": int(time.time()),
            "path": path_state(d, cid, parts) if c["path"] else None,
            "hold": {lid: h for lid in {r["ref"] for r in atts if r["kind"] == "quiz"} if (cid, lid) in LESSON for h in [_hold(d, cid, lid)] if h}}


def _left(have, place=None):
    """The parts still to do, in order. A video you've gone past is skipped, not in the way: it waits in the catch-up list."""
    past = any(p in have for p in PARTS[2:]) or place in PARTS[2:]
    return [p for p in PARTS if p not in have and not (p == "watch" and past)]


def _core(cid, lid):
    p = COURSES[cid]["path"]
    return not p or lid not in p["optional"]


def path_items(d, cid, parts):
    """What the stage asks for, in order: lessons, homework and bosses where they fit, and the stage test at the end."""
    c, p = COURSES[cid], COURSES[cid]["path"]
    refs = {r["ref"] for r in d.execute("select ref from task where course=?", (cid,))}
    won = {(r["kind"], r["ref"]) for r in _attempts(d, cid) if r["submitted"] and r["kind"] in ("boss", "stage") and (r["score"] or 0) >= (1 if r["kind"] == "boss" else p["test"]["pass"] / 100)}
    out = []
    for m in c["modules"]:
        out += [{"kind": "lesson", "ref": l["id"], "title": l["title"], "module": m["title"], "minutes": l["base"], "done": not _left(parts.get(l["id"], []))}
                for l in m["lessons"] if l["id"] in p["core"]]
        out += [{"kind": "homework", "ref": h["id"], "title": f"Homework: {h['title']}", "module": m["title"], "minutes": h["minutes"],
                 "done": all(f"h:{h['id']}#{t['id']}" in refs for t in h["tasks"])} for h in c["homework"] if h["after"] == m["id"] and h["id"] in p["homework"]]
        out += [{"kind": "boss", "ref": b["id"], "title": f"Boss: {b['title']}", "module": m["title"], "minutes": b["minutes"], "done": ("boss", b["id"]) in won}
                for b in c["bosses"] if b["after"] == m["id"] and b["id"] in p["bosses"]]
    t = p["test"]
    return out + [{"kind": "stage", "ref": t["id"], "title": t["title"], "module": "The end of the stage", "minutes": t["minutes"], "done": ("stage", t["id"]) in won}]


def path_state(d, cid, parts):
    """How far you are in the stage. Passing its test finishes it, also when you skipped ahead."""
    its = path_items(d, cid, parts)
    ls, passed = [i for i in its if i["kind"] == "lesson"], its[-1]["done"]
    return {"lessons": len(ls), "lessons_done": sum(i["done"] for i in ls), "items": len(its), "items_done": sum(i["done"] for i in its), "passed": passed,
            "share": 1 if passed else sum(i["minutes"] for i in its if i["done"]) / sum(i["minutes"] for i in its)}


def _next_on_path(d, cid, parts):
    place = d.execute("select * from place where course=?", (cid,)).fetchone()
    here, its = _last_lesson(d, cid, parts, place), path_items(d, cid, parts)
    if its[-1]["done"]:
        return None
    # An optional lesson you're in the middle of may be finished first. It never comes up by itself.
    if here and not _core(cid, here) and _left(parts.get(here, [])) and place and place["lesson"] == here:
        m, l = LESSON[(cid, here)]
        left = _left(parts.get(here, []), place["part"])
        return {"kind": "lesson", "ref": here, "part": place["part"] if place["part"] in left else left[0], "title": l["title"], "module": m["title"], "started": True}
    at = next((i for i, x in enumerate(its) if x["kind"] == "lesson" and x["ref"] == here), 0)
    x = next((x for x in its[at:-1] if not x["done"]), None) or next((x for x in its if not x["done"]), None)
    if x["kind"] == "lesson":
        have, spot = parts.get(x["ref"], []), place["part"] if place and place["lesson"] == x["ref"] else None
        left = _left(have, spot)
        if not left:                                            # only its video is open, and that never holds you back
            left = _left(have)
        return {k: x[k] for k in ("kind", "ref", "title", "module")} | {"part": spot if spot in left else left[0], "started": bool(have) or x["ref"] == here}
    return {k: x[k] for k in ("kind", "ref", "title", "module")}


def _last_lesson(d, cid, parts, place):
    """The lesson you worked on last. Looking around in another lesson, or catching up on a video, doesn't move it."""
    last = d.execute("select lesson, at from part where course=? and part<>'watch' order by at desc, rowid desc limit 1", (cid,)).fetchone()
    if place and (cid, place["lesson"]) in LESSON and (not last or place["at"] >= last["at"]):
        lid = place["lesson"]
        begun = parts.get(lid) or d.execute("select 1 from step where course=? and lesson=?", (cid, lid)).fetchone()
        if begun and _left(parts.get(lid, []), place["part"]):
            return lid
    return last["lesson"] if last and (cid, last["lesson"]) in LESSON else None


def _next(d, cid, parts):
    """The one thing to do next: on from the lesson you worked on last, with the test, homework, report and exam in
    their places. What you left out before that comes back at the end, before the final project."""
    c = COURSES[cid]
    if c["path"]:
        return _next_on_path(d, cid, parts)
    best, refs = {}, {r["ref"] for r in d.execute("select ref from task where course=?", (cid,))}
    for r in _attempts(d, cid):
        if r["submitted"] and r["score"] is not None:
            best[(r["kind"], r["ref"])] = max(best.get((r["kind"], r["ref"]), 0), r["score"])
    handed = {r["ref"] for r in d.execute("select ref from report where course=? and handed is not null", (cid,))}
    place = d.execute("select * from place where course=?", (cid,)).fetchone()
    here, todo, at = _last_lesson(d, cid, parts, place), [], 0
    for m in c["modules"]:
        for l in m["lessons"]:
            if l["id"] == here:
                at = len(todo)
            have, spot = parts.get(l["id"], []), place["part"] if place and place["lesson"] == l["id"] else None
            left = _left(have, spot)
            if left:
                todo.append({"kind": "lesson", "ref": l["id"], "part": spot if spot in left else left[0], "title": l["title"],
                             "module": m["title"], "started": bool(have) or l["id"] == here})
        if best.get(("test", m["id"]), 0) < TEST_PASS:
            todo.append({"kind": "test", "ref": m["id"], "title": f"Module test: {m['title']}", "module": m["title"]})
        for h in c["homework"]:
            if h["after"] == m["id"] and any(f"h:{h['id']}#{t['id']}" not in refs for t in h["tasks"]):
                todo.append({"kind": "homework", "ref": h["id"], "title": f"Homework: {h['title']}", "module": m["title"]})
        for r in c["reports"]:
            if r["after"] == m["id"] and r["id"] not in handed:
                todo.append({"kind": "report", "ref": r["id"], "title": f"Lab report: {r['title']}", "module": m["title"]})
        for e in c["exams"][:-1]:
            if e["after"] == m["id"] and best.get(("exam", e["id"]), 0) < e["pass"]:
                todo.append({"kind": "exam", "ref": e["id"], "title": e["title"], "module": m["title"]})
    if todo:
        return todo[at] if at < len(todo) else todo[0]
    if any(f"p#{t['id']}" not in refs for t in c["project"]["tasks"]):
        return {"kind": "project", "ref": "", "title": f"Final project: {c['project']['title']}", "module": "The end of the course"}
    e = c["exams"][-1]
    if best.get(("exam", e["id"]), 0) < e["pass"]:
        return {"kind": "exam", "ref": e["id"], "title": e["title"], "module": "The end of the course"}
    return None


def summary():
    """For Home and the program page: each open course's progress, and what's next."""
    out = {}
    for cid, c in COURSES.items():
        with Store() as d:
            parts = {}
            for r in d.execute("select lesson, part from part where course=?", (cid,)):
                parts.setdefault(r["lesson"], []).append(r["part"])
            g, ms = grades(d, cid), module_state(d, cid)
            place = d.execute("select at from place where course=?", (cid,)).fetchone()
            n = sum(len(m["lessons"]) for m in c["modules"])
            out[cid] = {"title": c["title"], "code": c["code"], "credits": c["credits"], "lessons": n,
                        "done": sum(not _left(p) for p in parts.values()), "started": bool(parts), "last": place["at"] if place else None,
                        "path": path_state(d, cid, parts) if c["path"] else None,
                        "parts": sum(len(p) for p in parts.values()), "now": g["now"], "letter_now": g["letter_now"], "passed": g["passed"], "letter": g["letter"],
                        "tested_out": g["tested_out"], "next": _next(d, cid, parts),
                        "modules": [{"id": m["id"], "title": m["title"]} | ms[m["id"]] for m in c["modules"]]}
    return out


# ---------- actions ----------

LOG = None            # server.py sets this to add an event (streak + XP) to the main progress
MISSED = None         # quick.py sets this: questions you got wrong come back in quick study


def _log(kind, ref, xp):
    if LOG:
        LOG(kind, ref, xp)


def _mark_part(d, cid, lid, part):
    cur = d.execute("insert or ignore into part values(?,?,?,?)", (cid, lid, part, int(time.time())))
    return cur.rowcount > 0


def act_place(b):
    cid, lid = b["course"], b["lesson"]
    LESSON[(cid, lid)]
    part = b.get("part", "start")
    if part not in PARTS:
        raise KeyError(part)
    with Store() as d:
        d.execute("insert into place values(?,?,?,?) on conflict(course) do update set lesson=excluded.lesson, part=excluded.part, at=excluded.at",
                  (cid, lid, part, int(time.time())))
        if part in ("start", "read"):            # opens a quiz again after a failed try
            d.execute("insert or replace into reread values(?,?,?)", (cid, lid, int(time.time())))
    return {"ok": True}


def act_step(b):
    cid, lid, i = b["course"], b["lesson"], int(b["step"])
    steps = LESSON[(cid, lid)][1]["steps"]
    if not 0 <= i < len(steps):
        raise IndexError(i)
    new = False
    with Store() as d:
        d.execute("insert into step values(?,?,?) on conflict(course, lesson) do update set pos=max(pos, excluded.pos)", (cid, lid, i + 1))
        pos = d.execute("select pos from step where course=? and lesson=?", (cid, lid)).fetchone()[0]
        if pos >= len(steps):
            new = _mark_part(d, cid, lid, "start")
    if new:
        _log("academy", f"{cid}/{lid}/start", XP["part"])
    return {"pos": pos, "done": pos >= len(steps)}


def act_part(b):
    """Watched, or read. (The other three parts are earned: steps, lab checks, quiz.)"""
    cid, lid, part = b["course"], b["lesson"], b["part"]
    LESSON[(cid, lid)]
    if part not in ("watch", "read"):
        raise KeyError(part)
    with Store() as d:
        if b.get("undo"):                    # "I haven't watched it yet"
            if part == "watch":
                d.execute("delete from part where course=? and lesson=? and part='watch'", (cid, lid))
            return {"ok": True, "new": False}
        new = _mark_part(d, cid, lid, part)
    if new:
        _log("academy", f"{cid}/{lid}/{part}", XP["part"])
    return {"ok": True, "new": new}


def act_flag(b):
    """A video that's gone or no good. The list is on the course's state, for whoever replaces it."""
    cid, lid, yt = b["course"], b["lesson"], b["yt"]
    next(v for v in LESSON[(cid, lid)][1]["watch"] if v["yt"] == yt)
    with Store() as d:
        d.execute("insert or replace into flag values(?,?,?,?)", (cid, lid, yt, int(time.time())))
    return {"ok": True}


def act_setup(b):
    """Get a lab, homework or project ready on the campus server. Safe to press again: setups never undo your work."""
    tasks, setup, _ = _group(b["course"], b["ref"])
    code, out = campus("\n".join([setup] + [t["setup"] for t in tasks]) or "true", timeout=90)
    return {"ok": code == 0, "out": "" if code == 0 else out[-800:]}


def act_check(b):
    cid, ref, tid = b["course"], b["ref"], str(b["task"])
    tasks, _, kind = _group(cid, ref)
    t = next(t for t in tasks if t["id"] == tid)
    code, out = campus(t["check"], timeout=t.get("timeout", 30))
    if code in (124, 125):
        return {"ok": False, "out": out}
    new, part = False, False
    if code == 0:
        with Store() as d:
            new = d.execute("insert or ignore into task values(?,?,?,?)", (cid, f"{ref}#{tid}", int(time.time()), int(b.get("hints", 0)))).rowcount > 0
            if kind == "lab":
                have = {r["ref"] for r in d.execute("select ref from task where course=?", (cid,))}
                if all(f"{ref}#{x['id']}" in have for x in tasks):
                    part = _mark_part(d, cid, ref[2:], "do")
        if new:
            _log("academy", f"{cid}/{ref}#{tid}", XP[kind])
    # What the check printed is a pointer ("the file isn't there yet"), written for the learner to read.
    return {"ok": code == 0, "new": new, "part": part, "out": "" if code == 0 else out.strip()[-400:]}


def _hold(d, cid, lid):
    """After a failed quiz: look at the lesson again first, and give it a moment. Trying answers until one fits teaches
    nothing. -> None when the quiz is open, or {until, reread, missed, tries}. A quiz you've passed is always open."""
    if d.execute("select 1 from part where course=? and lesson=? and part='prove'", (cid, lid)).fetchone():
        return None
    rows = d.execute("select * from attempt where course=? and kind='quiz' and ref=? order by id desc", (cid, lid)).fetchall()
    if not rows or rows[0]["score"] >= QUIZ_PASS:
        return None
    last, qs = rows[0], LESSON[(cid, lid)][1]["quiz"]
    look = d.execute("select at from reread where course=? and lesson=?", (cid, lid)).fetchone()
    given = json.loads(last["answers"] or "[]")
    out = {"until": last["submitted"] + RETRY_WAIT[min(len(rows), len(RETRY_WAIT)) - 1], "reread": bool(look and look["at"] >= last["submitted"]),
           "missed": [i for i, q in enumerate(qs) if not _mark(q, given[i] if i < len(given) else None)], "tries": len(rows)}
    return None if out["reread"] and time.time() >= out["until"] else out


def act_quiz(b):
    cid, lid = b["course"], b["lesson"]
    qs = LESSON[(cid, lid)][1]["quiz"]
    with Store() as d:
        held = _hold(d, cid, lid)
    if held:
        return {"held": held, "now": int(time.time())}
    answers = list(b["answers"])[:len(qs)] + [None] * (len(qs) - len(b["answers"]))
    res = [_reveal(q, a) for q, a in zip(qs, answers)]
    score, now, new = sum(r["right"] for r in res) / len(qs), int(time.time()), False
    with Store() as d:
        d.execute("insert into attempt(course,kind,ref,started,submitted,answers,score) values(?,?,?,?,?,?,?)",
                  (cid, "quiz", lid, now, now, json.dumps(answers), score))
        if score >= QUIZ_PASS:
            new = _mark_part(d, cid, lid, "prove")
    if new:
        _log("academy", f"{cid}/{lid}/prove", XP["quiz"])
    if MISSED:
        MISSED(cid, [q for q, a in zip(qs, answers) if not _mark(q, a)])
    if score < QUIZ_PASS:                 # say which are wrong, not what's right: look it up, then try again
        res = [r if r["right"] else {"right": False} for r in res]
    with Store() as d:
        held = _hold(d, cid, lid)
    return {"results": res, "score": score, "passed": score >= QUIZ_PASS, "hold": held, "now": int(time.time())}


# ---- tests and exams: drawn questions, sometimes goals on the server, sometimes a clock ----

def _spec(cid, kind, ref):
    c = COURSES[cid]
    if kind == "exam":
        e = _exam(cid, ref)
        return {"mods": e["modules"], "n": e["questions"], "minutes": e["minutes"], "tasks": e["practical"]["tasks"], "setup": e["practical"]["setup"],
                "split": e.get("written", 0.6), "pass": e["pass"], "title": e["title"], "xp": XP["exam"]}
    if kind == "boss":
        b = next(b for b in c["bosses"] if b["id"] == ref)
        return {"mods": [], "n": 0, "minutes": None, "tasks": b["tasks"], "setup": b["setup"], "split": 0, "pass": 1, "title": b["title"], "xp": XP["boss"]}
    if kind == "stage":
        t = c["path"]["test"]
        if ref != t["id"]:
            raise KeyError(ref)
        e = _exam(cid, t["from"])["practical"]
        return {"mods": [], "n": 0, "minutes": t["minutes"], "tasks": [e["tasks"][i] for i in t["goals"]], "setup": e["setup"], "split": 0, "pass": t["pass"] / 100,
                "title": t["title"], "xp": XP["exam"]}
    MODULE[(cid, ref)]
    ids = [m["id"] for m in c["modules"]]
    if kind == "test":
        return {"mods": [ref], "earlier": ids[:ids.index(ref)], "n": 10, "minutes": None, "tasks": [], "setup": "", "split": 1, "pass": TEST_PASS,
                "title": f"Module test: {MODULE[(cid, ref)]['title']}", "xp": XP["test"]}
    if kind == "mastery":
        s = MODULE[(cid, ref)]["solo"] | {"id": "0"}
        return {"mods": [ref], "n": 6, "minutes": None, "tasks": [s], "setup": "", "split": 0.5, "pass": TEST_PASS,
                "title": f"Mastery check: {MODULE[(cid, ref)]['title']}", "xp": XP["mastery"]}
    raise KeyError(kind)


def _fill(text, vars_):
    return re.sub(r"\{([A-Z][A-Z0-9_]*)\}", lambda m: vars_.get(m.group(1), m.group(0)), text)


def _pub_attempt(r):
    cid, sp = r["course"], _spec(r["course"], r["kind"], r["ref"])
    pool, vars_ = _pool(cid, {k.split("/")[0] for k in json.loads(r["questions"])}), json.loads(r["vars"] or "{}")
    ks = [k for k in json.loads(r["questions"]) if k in pool]
    goals = json.loads(r["goals"] or "{}")
    out = {"id": r["id"], "course": cid, "kind": r["kind"], "ref": r["ref"], "title": sp["title"], "started": r["started"], "due": r["due"], "pass": sp["pass"],
           "submitted": r["submitted"], "score": r["score"], "now": int(time.time()), "questions": [_pub_q(pool[k]) for k in ks],
           "goals": [{"id": t["id"], "title": _fill(t["title"], vars_), "text": _fill(t["text"], vars_), "done": bool(goals.get(t["id"]))} for t in sp["tasks"]]}
    if r["submitted"]:
        ans = json.loads(r["answers"] or "[]")
        out["answers"] = ans
        out["results"] = [_reveal(pool[k], ans[i] if i < len(ans) else None) for i, k in enumerate(ks)]
        out["detail"] = json.loads(r["detail"] or "{}")
        if r["kind"] == "boss":                  # the lesson in each goal, now that it can't spoil anything
            for g, t in zip(out["goals"], sp["tasks"]):
                g["why"] = _fill(t["why"], vars_)
    return out


def attempt(aid):
    with Store() as d:
        r = d.execute("select * from attempt where id=? and kind<>'quiz'", (aid,)).fetchone()
        if not r:
            raise KeyError(aid)
        return _pub_attempt(r)


def act_begin(b):
    cid, kind, ref = b["course"], b["kind"], b["ref"]
    sp, now = _spec(cid, kind, ref), int(time.time())
    with Store() as d:
        openone = d.execute("select * from attempt where course=? and kind=? and ref=? and submitted is null order by id desc", (cid, kind, ref)).fetchone()
        if openone and (not openone["due"] or openone["due"] + GRACE > now):
            return {"id": openone["id"]}                       # carry on with the one you started
        if kind == "mastery":
            ms = module_state(d, cid)[ref]
            if not ms["mastery_from"] or now < ms["mastery_from"]:
                return {"error": "The mastery check opens a week after you pass the module test."}
        last = d.execute("select questions from attempt where course=? and kind=? and ref=? order by id desc", (cid, kind, ref)).fetchone()
    avoid = set(json.loads(last["questions"])) if last else set()
    if sp.get("earlier"):                                      # 7 on this module, 3 on earlier ones, so nothing fades
        qs = _draw(cid, sp["mods"], 7, avoid) + _draw(cid, sp["earlier"], 3, avoid)
    else:
        qs = _draw(cid, sp["mods"], sp["n"], avoid, exam_first=kind == "exam")
    vars_ = {}
    if sp["tasks"]:
        code, out = campus("\n".join([sp["setup"]] + [t["setup"] for t in sp["tasks"]]), {"SEED": random.randrange(10 ** 6)}, timeout=120)
        if code:
            return {"error": "The server part couldn't be set up. Nothing was started. Try again in a moment.", "out": out[-600:]}
        vars_ = dict(re.findall(r"(?m)^SET ([A-Z][A-Z0-9_]*)=(.*)$", out))
    now = int(time.time())                                     # the clock starts after the setup
    with Store() as d:
        cur = d.execute("insert into attempt(course,kind,ref,started,due,questions,vars) values(?,?,?,?,?,?,?)",
                        (cid, kind, ref, now, now + sp["minutes"] * 60 if sp["minutes"] else None, json.dumps(qs), json.dumps(vars_)))
        return {"id": cur.lastrowid}


def _row(d, aid):
    r = d.execute("select * from attempt where id=? and submitted is null and kind<>'quiz'", (int(aid),)).fetchone()
    if not r:
        raise KeyError(aid)
    return r


def act_goal(b):
    """Check one goal. An exam says pass or not yet, and nothing else. A boss also says what it still sees wrong."""
    with Store() as d:
        r = _row(d, b["id"])
    if r["due"] and time.time() > r["due"] + GRACE:
        return {"ok": False, "late": True}
    t = next(t for t in _spec(r["course"], r["kind"], r["ref"])["tasks"] if t["id"] == str(b["goal"]))
    code, said = campus(t["check"], json.loads(r["vars"] or "{}"), timeout=t.get("timeout", 30))
    with Store() as d:
        goals = json.loads(_row(d, b["id"])["goals"] or "{}")
        goals[t["id"]] = code == 0
        d.execute("update attempt set goals=? where id=?", (json.dumps(goals), r["id"]))
    return {"ok": code == 0, "out": said.strip()[-400:] if code and r["kind"] == "boss" else ""}


def act_submit(b):
    with Store() as d:
        r = _row(d, b["id"])
    sp, now = _spec(r["course"], r["kind"], r["ref"]), int(time.time())
    late = bool(r["due"] and now > r["due"] + GRACE)
    ks = json.loads(r["questions"])
    pool = _pool(r["course"], {k.split("/")[0] for k in ks})
    ks = [k for k in ks if k in pool]
    answers = list(b["answers"])[:len(ks)] + [None] * (len(ks) - len(b["answers"]))
    written = sum(_mark(pool[k], a) for k, a in zip(ks, answers)) / len(ks) if ks else 0
    goals = json.loads(r["goals"] or "{}")
    if sp["tasks"] and not late:                               # look at everything one last time, as it is now
        vars_ = json.loads(r["vars"] or "{}")
        goals = {t["id"]: campus(t["check"], vars_, timeout=t.get("timeout", 30))[0] == 0 for t in sp["tasks"]}
    practical = sum(bool(goals.get(t["id"])) for t in sp["tasks"]) / len(sp["tasks"]) if sp["tasks"] else None
    score = written if practical is None else written * sp["split"] + practical * (1 - sp["split"])
    if r["kind"] == "mastery" and practical < 1:               # mastery means you can do it, not only answer about it
        score = min(score, TEST_PASS - 0.01)
    if late:
        score = 0
    with Store() as d:
        _row(d, r["id"])
        before = d.execute("select max(score) from attempt where course=? and kind=? and ref=? and submitted is not null", (r["course"], r["kind"], r["ref"])).fetchone()[0]
        d.execute("update attempt set submitted=?, answers=?, goals=?, score=?, detail=? where id=?",
                  (now, json.dumps(answers), json.dumps(goals), score, json.dumps({"written": written, "practical": practical, "late": late}), r["id"]))
        out = _pub_attempt(d.execute("select * from attempt where id=?", (r["id"],)).fetchone())
    if score >= sp["pass"] and (before or 0) < sp["pass"]:
        _log("academy", f"{r['course']}/{r['kind']}/{r['ref']}", sp["xp"])
    if MISSED:
        MISSED(r["course"], [pool[k] for k, a in zip(ks, answers) if not _mark(pool[k], a)])
    return out


def act_report(b):
    """Save a draft, or hand it in with your own marks against the rubric. The sample report shows after that."""
    cid, ref = b["course"], b["ref"]
    rep = next(r for r in COURSES[cid]["reports"] if r["id"] == ref)
    text, now = str(b.get("text", ""))[:40000], int(time.time())
    if not b.get("hand"):
        with Store() as d:
            d.execute("insert into report(course,ref,text,at) values(?,?,?,?) on conflict(course, ref) do update set text=excluded.text, at=excluded.at", (cid, ref, text, now))
        return {"ok": True}
    if len(text.split()) < rep["words"]:
        return {"ok": False, "error": f"It needs at least {rep['words']} words. You have {len(text.split())}."}
    marks = [max(0, min(int(m), x["points"])) for m, x in zip(b["marks"], rep["rubric"])]
    if len(marks) != len(rep["rubric"]):
        raise ValueError("marks")
    with Store() as d:
        first = not d.execute("select 1 from report where course=? and ref=? and handed is not null", (cid, ref)).fetchone()
        d.execute("insert into report values(?,?,?,?,?,?) on conflict(course, ref) do update set text=excluded.text, marks=excluded.marks, at=excluded.at, handed=excluded.handed",
                  (cid, ref, text, json.dumps(marks), now, now))
    if first:
        _log("academy", f"{cid}/report/{ref}", XP["report"])
    return {"ok": True, "sample": rep["sample"]}


def sample(cid, ref):
    with Store() as d:
        if not d.execute("select 1 from report where course=? and ref=? and handed is not null", (cid, ref)).fetchone():
            raise KeyError(ref)
    return {"sample": next(r for r in COURSES[cid]["reports"] if r["id"] == ref)["sample"]}


def act_repo(b):
    """The GitHub repository of a portfolio project. It's a link for you, and it doesn't mark the project as done."""
    pid, url = b["project"], str(b.get("url") or "").strip().rstrip("/")
    if not any(x["id"] == pid for p in PROGRAMS for x in p["projects"]):
        raise KeyError(pid)
    if url and not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+", url):
        return {"ok": False, "error": "It should look like https://github.com/you/project"}
    with Store() as d:
        if url:
            d.execute("insert or replace into repo values(?,?,?)", (pid, url, int(time.time())))
        else:
            d.execute("delete from repo where project=?", (pid,))
    return {"ok": True, "url": url}


def repos():
    with Store() as d:
        return {r["project"]: r["url"] for r in d.execute("select * from repo")}


ACTIONS = {"academy-" + k: f for k, f in {"repo": act_repo, "place": act_place, "step": act_step, "part": act_part, "flag": act_flag, "setup": act_setup, "check": act_check, "quiz": act_quiz,
                                          "begin": act_begin, "goal": act_goal, "submit": act_submit, "report": act_report}.items()}


def get(path):
    """GET /api/academy[/course/<id> | /state/<id> | /lesson/<id>/<lesson> | /attempt/<n> | /sample/<id>/<report>]"""
    p = [x for x in path.split("/") if x]
    if not p:
        return {"programs": public_programs(), "courses": summary(), "repos": repos()}
    if p[0] == "course":
        return public_course(p[1])
    if p[0] == "state":
        return course_state(p[1])
    if p[0] == "lesson":
        return public_lesson(p[1], p[2])
    if p[0] == "attempt":
        return attempt(int(p[1]))
    if p[0] == "sample":
        return sample(p[1], p[2])
    raise KeyError(path)
