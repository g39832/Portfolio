"""Quick study: paths of short stops on a phone, drawn from the same lessons. Its progress is its own.

There's one path ("book") for each course, one for the modules of a course you said you know (<course>-basics), and one for each
topic (t-<module>). Finishing things here never marks a lesson, moves your place in it, or changes what's next there: this file
only writes the tables quick, quickstop and quicklog (test-quick.py checks that), and XP. Where you are on a path comes only from its stops.

The path (see `stops`) has the lessons of each module in order. A lesson is cut into stops of about 3 minutes: 2 or 3 of its
small steps, each explained first and then asked with things you tap. Every lesson ends with a check, every module with a mix.
Nothing is locked. What you got wrong comes back before the stop ends, and again on later days.

Everything makes itself from a course's lessons: words, pieces of commands, whole commands to put together, and quiz questions.
course/academy/courses/<id>/quick.yaml adds scenarios, commands to type, and the sign on each lesson's circle.
A new course gets all of this by existing.

What you know is a box per item. Right moves it up a box, and each box waits longer: a day, 3 days, a week, and so on.
Wrong puts it back to the start, and something you keep getting wrong also climbs in smaller steps.
Questions you miss in a lesson quiz, test or exam join the queue by themselves (see `missed`).
Exam questions that no lesson shows are never used here, so an exam stays an exam.
"""
import hashlib, os, random, re, time
from datetime import date, datetime

import yaml

import academy as A

GAPS = [600, 86400, 3 * 86400, 7 * 86400, 16 * 86400, 35 * 86400, 90 * 86400]   # wait after landing in box 0, 1, 2...
KNOWN = 4                      # from this box on, you've remembered it for over two weeks: "in long-term memory"
SHORT = 11 * 60                # a video segment up to this long counts as short
STREAK_AT = 5                  # this many answers make a day count for the streak
XP_DAY = 10
STOP_XP = 5                    # a finished stop, once
STEPS = 3                      # so many small steps of a lesson go into one stop
KINDS = ("card", "piece", "build", "quiz", "command", "scenario")
MODES = {                      # what a round of practice is made of: (kinds, how many)
    "review": (KINDS, 12), "cards": (("card",), 12), "quiz": (("quiz", "piece"), 8),
    "commands": (("build", "command", "piece"), 10), "scenarios": (("scenario",), 4),
}

A.SCHEMA += """
create table if not exists quick(course text, item text, box integer, due integer, right integer default 0, wrong integer default 0, at integer, primary key(course, item));
create table if not exists quickstop(course text, stop text, at integer, times integer default 1, best real, primary key(course, stop));
create table if not exists quicklog(at integer, course text, item text, ok integer, mode text);
create index if not exists quicklog_at on quicklog(at);
"""


def _h(s):
    return hashlib.sha256(str(s).encode()).hexdigest()[:10]


def _choices(right, wrong, seed):
    out = [right] + wrong
    random.Random(_h(seed)).shuffle(out)
    return out, out.index(right)


def tokens(cmd):
    """The command as tiles: cut at spaces, but never inside quotes or brackets."""
    out, cur, quote, depth, i = [], "", "", 0, 0
    while i < len(cmd):
        ch = cmd[i]
        if ch == "\\" and quote != "'" and i + 1 < len(cmd):
            cur += cmd[i:i + 2]
            i += 2
            continue
        if quote:
            quote = "" if ch == quote else quote
        elif ch in "'\"":
            quote = ch
        elif ch in "({":
            depth += 1
        elif ch in ")}":
            depth -= 1
        if ch == " " and not quote and depth <= 0:
            out += [cur] if cur else []
            cur = ""
        else:
            cur += ch
        i += 1
    return out + ([cur] if cur else [])


CHORE = re.compile(r"^(cd|mkdir|rm|cat|ls|touch)\b")          # getting ready or looking: shown, but not worth putting together


VALUE = {"--name", "-p", "-e", "-v", "-n", "-l", "-f", "-t", "-c", "--network", "--image", "--replicas", "--port", "--restart", "--memory", "--cpus", "--tail", "-o"}


def _pairs(cmd, parts):
    """Options that carry a value: `-d --name web` is as good as `--name web -d`, so the page needs to know what belongs together."""
    ts, told = tokens(cmd), {str(p) for p, _ in parts}
    return [[a, b] for a, b in zip(ts, ts[1:]) if a[0] == "-" and b[0] != "-" and (f"{a} {b}" in told or a in VALUE and ts[0] in ("docker", "kubectl"))]


def _can_build(s, skip=()):
    """A command to put together needs 3 to 8 tiles, and explanations that cover nearly all of it: they are the question."""
    cmd, parts = s["run"], s.get("parts") or []
    if "\n" in cmd or len(cmd) > 70 or CHORE.match(cmd) or cmd.startswith(tuple(skip)) or not 3 <= len(tokens(cmd)) <= 8:
        return False
    told = sum(len(str(p)) for p, _ in parts if str(p) in cmd)
    return told >= .55 * len(cmd) and all(str(p) in cmd for p, _ in parts) and not any(t in str(m) for t in tokens(cmd) if len(t) > 6 for _, m in parts)


def _extra(cid):
    path = os.path.join(A.ROOT, "courses", cid, "quick.yaml")
    return (yaml.safe_load(open(path, encoding="utf-8")) if os.path.exists(path) else None) or {}


BOOKS, LESSON, ITEMS, PATH = {}, {}, {}, {}


def _add(bid, title, kind, modules, src=None, optional=None, extra=None):
    """A path of its own. kind: course, basics or topic. src: the course it belongs to."""
    BOOKS[bid] = {"id": bid, "title": title, "kind": kind, "src": src, "modules": modules, "optional": optional or {}, "extra": extra or {}}
    LESSON.update({(bid, l["id"]): (m, l) for m in modules for l in m["lessons"]})
    ITEMS[bid] = _make_items(BOOKS[bid])
    PATH[bid] = _make_path(BOOKS[bid])


def _add_courses():
    for cid, c in A.COURSES.items():
        extra, p, mods = _extra(cid), c["path"] or {}, {m["id"] for m in c["modules"]}
        for x in (extra.get("scenarios") or []) + (extra.get("commands") or []):
            if x.get("module") not in mods:
                A.PROBLEMS.append(f"{cid} quick.yaml: unknown module {x.get('module')} ({x.get('title') or x.get('ask')})")
        for x in extra.get("signs") or {}:
            if (cid, x) not in A.LESSON:
                A.PROBLEMS.append(f"{cid} quick.yaml: a sign for an unknown lesson {x}")
        known = p.get("known", [])
        _add(cid, p.get("title") or c["title"], "course", [m for m in c["modules"] if m["id"] not in known], cid, p.get("optional"), extra)
        if known:
            _add(f"{cid}-basics", "Linux basics" if cid == "linux1" else f"{c['title']}: what you know", "basics", [m for m in c["modules"] if m["id"] in known], cid, None, extra)


def add_topics(modules):
    """server.py calls this with its topics: the same small steps, under other names."""
    for m in modules:
        ls = [{"id": l["id"], "title": l["title"], "big": l["big"], "like": l["like"], "words": l["words"], "steps": l["walk"], "remember": l["remember"],
               "quiz": l.get("quiz") or [], "watch": []} for l in m["lessons"] if l.get("walk")]
        if ls:
            _add(f"t-{m['id']}", m["title"], "topic", [{"id": m["id"], "title": m["title"], "lessons": ls}])


def _make_items(book):
    """{item id: item} in the order of the book. The id holds the text's hash, so an edited item starts fresh."""
    cid, extra, items = book["id"], book["extra"], {}
    pieces = [(m["id"], l["id"], s["run"], str(p[0]), str(p[1])) for m in book["modules"] for l in m["lessons"]
              for s in l["steps"] if s.get("run") and "\n" not in s["run"] and len(s["run"]) < 70 for p in s.get("parts") or []]
    for m in book["modules"]:
        base = {"module": m["id"], "topic": m["title"]}
        for l in m["lessons"]:
            b = base | {"lesson": l["id"], "from": l["title"]}
            for w, mean in l["words"]:
                w, mean = str(w), str(mean)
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
            for s in l["steps"]:
                if s.get("run") and _can_build(s, extra.get("no_build") or ()):
                    items.setdefault(f"build|{l['id']}|{_h(s['run'])}", b | {"kind": "build", "cmd": s["run"], "title": s["title"], "goal": [str(x) for _, x in s["parts"]], "pairs": _pairs(s["run"], s["parts"])})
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
    return items


def _near(cid, it, kind):
    """Other items of this kind, the ones of the same lesson first."""
    xs = [x for x in ITEMS[cid].values() if x["kind"] == kind and x is not it]
    return [x for x in xs if x["lesson"] == it["lesson"]], [x for x in xs if x["module"] == it["module"] and x["lesson"] != it["lesson"]]


def _pick(right, pools, n=3):
    """The right answer and up to n others, taken from the first pools that have some. -> (choices, place of the right one)"""
    out = []
    for pool in pools:
        pool = [x for x in dict.fromkeys(pool) if x != right and x not in out]
        out += random.sample(pool, min(n - len(out), len(pool)))
    out.append(right)
    random.shuffle(out)
    return out, out.index(right)


def _shape(t):
    """What kind of thing it is, roughly. Wrong answers should look as if they could be right."""
    first = t[:1]
    return ("-" if first == "-" else "q" if first in "'\"" else "$" if first == "$" or "=" in t.split(" ")[0] else "w" if first.isalnum() else "s", min(2, t.count(" ")))


def _alike(piece, others, n=3):
    """The n others that look most like it. Not the ones from getting ready, and nothing shortened with dots.
    The same letters in another order are left out: -oE and -Eo are both right."""
    xs = [o for o in dict.fromkeys(others) if sorted(o) != sorted(piece) and "..." not in o and not o.endswith(";") and not CHORE.match(o) and len(o) <= 32]
    random.shuffle(xs)
    a = _shape(piece)
    return sorted(xs, key=lambda o: (_shape(o)[0] != a[0], abs(_shape(o)[1] - a[1]), abs(len(o) - len(piece)) > 8))[:n]


def _tiles(cmd, pools):
    """The command's own tiles and two that don't belong, mixed."""
    own = tokens(cmd)
    pool = [t for p in pools for c in p for t in tokens(c) if t not in own and len(t) <= 20 and t + ";" not in own]
    pool = list(dict.fromkeys(pool))[:40]
    extra = []
    for like in random.sample(own, len(own)):
        got = [x for x in _alike(like, [t for t in pool if t not in extra], 1) if _shape(x)[0] == _shape(like)[0]]
        extra += got[: 2 - len(extra)]
    out = own + extra
    random.shuffle(out)
    return {"tiles": out, "cmd": " ".join(own)}


def _gap(cmd, piece, mean, others):
    """The command with a hole in it. None if the explanation gives the answer away, or there's nothing to choose from."""
    wrong = _alike(piece, [o for o in others if o not in cmd])
    if cmd.count(piece) != 1 or piece in mean or len(piece) > 32 or len(wrong) < 2 or CHORE.match(piece):
        return None
    ch, i = _pick(piece, [wrong])
    a, b = cmd.split(piece)
    return {"form": "gap", "ask": mean, "before": a, "after": b, "choices": ch, "answer": i, "why": f"`{piece}`: {mean}"}


def exercise(cid, iid, row=None):
    """One item as something to answer. Words and pieces change their form from time to time, so you learn them and not the picture."""
    it = ITEMS[cid][iid]
    base = {"id": iid, "lesson": it["lesson"], "from": it["from"], "hard": bool(row and _hard(row))}
    k = it["kind"]
    if k == "card":
        same, rest = _near(cid, it, "card")
        if it["front"].lower() not in it["back"].lower() and random.random() < .5:
            ch, i = _pick(it["front"], [[x["front"] for x in same], [x["front"] for x in rest]])
            return base | {"form": "pick", "label": "Which word is it?", "q": it["back"], "choices": ch, "answer": i, "why": f"**{it['front']}**: {it['back']}"}
        ch, i = _pick(it["back"], [[x["back"] for x in same], [x["back"] for x in rest]])
        return base | {"form": "pick", "label": "What does it mean?", "q": f"**{it['front']}**", "choices": ch, "answer": i, "why": f"**{it['front']}**: {it['back']}"}
    if k == "piece":
        mean = it["choices"][it["answer"]]
        same, rest = _near(cid, it, "piece")
        g = _gap(it["cmd"], it["piece"], mean, [x["piece"] for x in same]) if random.random() < .6 else None
        return base | (g or {"form": "pick", "label": "Read the command", "q": it["q"], "code": it["cmd"], "choices": it["choices"], "answer": it["answer"], "why": it["why"]})
    if k == "build":
        same, rest = _near(cid, it, "build")
        return base | {"form": "build", "title": it["title"], "goal": it["goal"], "pairs": it["pairs"]} | _tiles(it["cmd"], [[x["cmd"] for x in same], [x["cmd"] for x in rest]])
    if "accept" in it:
        return base | {"form": "type", "q": it["q"]}
    return base | {"form": "pick", "label": "What would you do?" if k == "scenario" else "", "title": it.get("title"), "setup": it.get("setup"), "q": it["q"],
                   "choices": it["choices"], "answer": it["answer"], "why": it["why"], "steps": it.get("steps")}


def _match(cid, ids):
    """Four words at once, to pair with what they mean."""
    return {"form": "match", "pairs": [[ITEMS[cid][i]["front"], ITEMS[cid][i]["back"], i] for i in ids]}


# ---------- the path ----------

def _cut(steps):
    """A lesson's small steps in stops of 2 or 3. Steps under one title stay together where that fits."""
    groups = {}
    for s in steps:
        groups.setdefault(s["group"], []).append(s)
    out = []
    for g in groups.values():
        n = -(-len(g) // STEPS)                                          # 4 is 2 + 2, and 7 is 3 + 2 + 2
        cuts = [g[len(g) * i // n: len(g) * (i + 1) // n] for i in range(n)]
        if out and len(cuts) == 1 and len(out[-1]) + len(g) <= STEPS:
            out[-1] = out[-1] + g
        else:
            out += cuts
    return out


def _make_path(book):
    signs, stops, units = book["extra"].get("signs") or {}, {}, []
    for m in book["modules"]:
        unit = {"id": m["id"], "title": m["title"], "lessons": []}
        for n, l in enumerate(m["lessons"], 1):
            ids = []
            for g in _cut([s for s in l["steps"] if s.get("run") or book["kind"] == "topic"]):      # topics also have steps to read only
                i = f"{l['id']}.{_h(g[0]['title'] + (g[0].get('run') or g[0]['say']))}"
                stops[i] = {"kind": "steps", "lesson": l["id"], "module": m["id"], "title": g[0]["title"], "steps": g, "first": not ids}
                ids.append(i)
            i = f"{l['id']}.check"
            stops[i] = {"kind": "check", "lesson": l["id"], "module": m["id"], "title": "Check what stuck"}
            unit["lessons"].append({"id": l["id"], "title": l["title"], "sign": str(signs.get(l["id"], n)), "optional": l["id"] in book["optional"], "stops": ids + [i]})
        i = f"mix.{m['id']}"
        stops[i] = {"kind": "mix", "lesson": None, "module": m["id"], "title": f"Mix: {m['title']}"}
        units.append(unit | {"mix": i})
    return {"stops": stops, "units": units}


def _pages(text, size=380):
    """Long explanations become several screens. Never cut inside a code block."""
    out, fence = [], False
    for p in (text or "").split("\n\n"):
        if out and (fence or len(out[-1]) + len(p) <= size):
            out[-1] += "\n\n" + p
        else:
            out.append(p)
        fence ^= p.count("```") % 2 == 1
    return [p for p in out if p.strip()]


def _tap(cmd, parts):
    """The command in pieces that can be tapped. None if fewer than two explained pieces are really in it."""
    at = sorted((cmd.index(p), p, m) for p, m in parts if cmd.count(p) == 1 and p != cmd)
    keep, end = [], 0
    for i, p, m in at:
        if i >= end:
            keep.append((i, p, m))
            end = i + len(p)
    good = [(p, m) for _, p, m in keep if p not in m]
    if len(keep) < 2 or not good:
        return None
    piece, mean = random.choice(good)
    bits, pos = [], 0
    for i, p, _ in keep:
        bits += [[cmd[pos:i], 0]] if i > pos else []
        bits.append([p, 1])
        pos = i + len(p)
    bits += [[cmd[pos:], 0]] if pos < len(cmd) else []
    return {"form": "tap", "ask": mean, "bits": bits, "answer": piece, "why": f"`{piece}`: {mean}"}


def _about_step(cid, l, s, earlier):
    """What can be asked about one small step, the best first. `earlier`: pieces that were explained before this one."""
    cmd, parts = s.get("run"), [(str(p), str(m)) for p, m in s.get("parts") or []]
    base, out = {"lesson": l["id"], "from": l["title"]}, []
    item = lambda kind, key: (lambda i: {"id": i} if i in ITEMS[cid] else {})(f"{kind}|{l['id']}|{_h(key)}")
    if s.get("ask") and "choices" in s["ask"]:
        q = s["ask"]
        out.append(base | {"form": "pick", "q": q["q"], "choices": q["choices"], "answer": q["answer"], "why": q["why"]})
    if not cmd or all(p == cmd for p, _ in parts) and CHORE.match(cmd):
        return out
    b = f"build|{l['id']}|{_h(cmd)}"
    if b in ITEMS[cid]:
        out.append(exercise(cid, b))
    t = _tap(cmd, parts)
    if t:
        out.append(base | item("piece", cmd + t["answer"]) | t)
    for p, m in random.sample(parts, len(parts)):
        g = p != cmd and not (t and t["answer"] == p) and _gap(cmd, p, m, [x for x, _ in parts + earlier])
        if g:
            out.append(base | item("piece", cmd + p) | g)
            break
    means = [m for x in l["steps"] for _, m in x.get("parts") or []]
    for p, m in sorted(parts, key=lambda x: x[0] not in cmd):             # the plain form, for where nothing better fits
        if not CHORE.match(p) and not (t and t["answer"] == p):
            ch, i = _pick(m, [[x for _, x in earlier + parts], means, [it["choices"][it["answer"]] for it in ITEMS[cid].values() if it["kind"] == "piece"]])
            if len(ch) < 2:
                break
            whole = p == cmd
            out.append(base | item("piece", cmd + p) | {"form": "pick", "label": "Read the command", "q": "What does this do?" if whole else f"What does `{p}` do here?" if p in cmd else f"What's the point here: `{p}`?", "code": cmd, "choices": ch, "answer": i, "why": f"`{p}`: {m}" if not whole else m[:1].upper() + m[1:]})
            break
    return out


def _some(xs, n):
    return random.sample(xs, max(0, min(n, len(xs))))


def _stop_cards(cid, sid):
    st = PATH[cid]["stops"][sid]
    if st["kind"] == "mix":
        pool = [i for i, it in ITEMS[cid].items() if it["module"] == st["module"]]
        take = lambda k, n: (lambda xs: random.sample(xs, min(n, len(xs))))([i for i in pool if ITEMS[cid][i]["kind"] == k])
        ids = _mix(take("build", 3) + take("command", 3) + take("scenario", 2) + take("quiz", 2) + take("piece", 2), 12, ITEMS[cid])
        ids += _some([i for i in pool if i not in ids], 9 - len(ids))
        return [exercise(cid, i) for i in ids]
    l = LESSON[(cid, st["lesson"])][1]
    if st["kind"] == "check":
        words = [i for i, it in ITEMS[cid].items() if it["kind"] == "card" and it["lesson"] == l["id"]]
        quiz = [i for i, it in ITEMS[cid].items() if it["kind"] == "quiz" and it["lesson"] == l["id"]]
        out = [{"form": "say", "title": "Worth remembering", "list": l["remember"]}]
        out += [_match(cid, random.sample(words, min(4, len(words))))] if len(words) >= 3 else []
        if len(quiz) < 2:                                                 # a lesson without a quiz: its words and commands
            quiz += _some([i for i, it in ITEMS[cid].items() if it["lesson"] == l["id"] and i not in quiz and (len(words) < 3 or i not in words)], 4)
        return out + [exercise(cid, i) for i in quiz]
    out, later = [], []
    if st["first"]:
        out.append({"form": "say", "title": l["title"], "text": l["big"], "like": l["like"]})
    earlier, more = [], []
    for s in l["steps"]:                                                  # what was explained before this stop
        if s is st["steps"][0]:
            break
        earlier += [(str(p), str(m)) for p, m in s.get("parts") or []]
    for s in st["steps"]:
        pages = _pages(s["say"])
        short = len(pages) == 1 and len(pages[0]) <= 260 and bool(s.get("run"))
        out += [] if short else [{"form": "say", "title": s["title"] if n == 0 else "", "text": p} for n, p in enumerate(pages)]
        see = "\n\n".join(p for p in (s.get("see") or "").split("\n\n") if not p.startswith("**Try it yourself"))
        if s.get("run"):
            out.append({"form": "run", "title": s["title"] if short else "", "text": pages[0] if short else "", "cmd": s["run"], "parts": s.get("parts") or [], "see": see, "fails": bool(s.get("fails"))})
        asks = _about_step(cid, l, s, earlier)
        out += asks[:1]
        later += asks[1:2]
        more += asks[2:]
        earlier += [(str(p), str(m)) for p, m in s.get("parts") or []]
    asked = sum(c["form"] not in ("say", "run") for c in out) + len(later)
    extra = more[: max(0, 4 - asked)]
    if asked + len(extra) < 2:                                            # only getting ready in this one: ask about what came before, or about a word
        now = [x["id"] for x in out + later + extra if x.get("id")]
        mine = [i for i, it in ITEMS[cid].items() if it["lesson"] == l["id"] and i not in now]
        was = [i for i in mine if ITEMS[cid][i]["kind"] == "piece" and ITEMS[cid][i]["piece"] in {p for p, _ in earlier}]
        extra += [exercise(cid, i) for i in _pick(None, [was, [i for i in mine if ITEMS[cid][i]["kind"] == "card"], mine], 2)[0] if i]
    return out + later + extra


def stop(cid, sid):
    st = PATH[cid]["stops"][sid]
    u = next(u for u in PATH[cid]["units"] if u["id"] == st["module"])
    return {"stop": sid, "title": st["title"], "lesson": st["lesson"], "lesson_title": LESSON[(cid, st["lesson"])][1]["title"] if st["lesson"] else u["title"], "cards": _stop_cards(cid, sid)}


def act_stop(b):
    """A stop is finished. right, of: how many were right at the first try."""
    cid, sid, of = b["course"], b["stop"], max(0, int(b.get("of") or 0))
    PATH[cid]["stops"][sid]
    best = min(1, max(0, int(b.get("right") or 0)) / of) if of else 1
    with A.Store() as d:
        d.execute("insert into quickstop values(?,?,?,1,?) on conflict(course, stop) do update set at=excluded.at, times=times+1, best=max(best, excluded.best)", (cid, sid, int(time.time()), best))
        nxt = _next_stop(d, cid)
    A._log("quick", f"{cid}/stop/{sid}", STOP_XP)
    return {"next": nxt}


def _next_stop(d, cid):
    """On from the stop you finished last. Before the first one: the start. Where you are in the lessons doesn't matter."""
    p = PATH[cid]
    done = {r["stop"]: r["at"] for r in d.execute("select stop, at from quickstop where course=?", (cid,)) if r["stop"] in p["stops"]}
    order = [s for u in p["units"] for s in [x for l in u["lessons"] if not l["optional"] for x in l["stops"]] + [u["mix"]]]
    last = max((s for s in done if s in order), key=lambda s: (done[s], order.index(s)), default=None)
    at = order.index(last) if last else 0
    left = [s for s in order[at:] + order[:at] if s not in done]
    if not left:
        return None
    st = p["stops"][left[0]]
    return {"id": left[0], "title": st["title"], "lesson": st["lesson"], "module": st["module"], "lesson_title": LESSON[(cid, st["lesson"])][1]["title"] if st["lesson"] else ""}


def path(d, cid):
    done = {r["stop"] for r in d.execute("select stop from quickstop where course=?", (cid,))}
    see = lambda ids: [{"id": i, "title": PATH[cid]["stops"][i]["title"], "done": i in done} for i in ids]
    return {"next": _next_stop(d, cid), "units": [{"id": u["id"], "title": u["title"], "mix": see([u["mix"]])[0],
            "lessons": [l | {"stops": see(l["stops"])} for l in u["lessons"]]} for u in PATH[cid]["units"]]}


def _hard(r):
    return r["wrong"] >= 2 and r["box"] < KNOWN


def _rows(d, cid):
    return {r["item"]: r for r in d.execute("select * from quick where course=?", (cid,)) if r["item"] in ITEMS[cid]}


def _reached(d, cid):
    """{lesson: parts} and the lesson that's next here. From those, new things come up in practice by themselves.
    What you've done in a course's own lessons counts too: it's only read here, never written."""
    parts, stops = {}, PATH[cid]["stops"]
    if BOOKS[cid]["src"]:
        for r in d.execute("select lesson, part from part where course=?", (BOOKS[cid]["src"],)):
            if (cid, r["lesson"]) in LESSON:
                parts.setdefault(r["lesson"], set()).add(r["part"])
    for r in d.execute("select stop from quickstop where course=?", (cid,)):
        st = stops.get(r["stop"])
        if st and st["lesson"]:
            parts.setdefault(st["lesson"], set()).update({"start", "read"} if st["kind"] == "check" else {"start"})
    nxt = _next_stop(d, cid)
    return parts, nxt and nxt["lesson"]


def _ok_new(it, parts, here):
    """Is it time for this one? Words and pieces from the lesson you're on; questions once you've read it."""
    l = it["lesson"]
    if it["kind"] == "card":
        return l in parts or l == here
    if it["kind"] in ("piece", "build"):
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
    """A round of practice: what's due first, then new things from what you've reached."""
    kinds, n = MODES[mode]
    items, now = ITEMS[cid], int(time.time())
    if module and module not in {m["id"] for m in BOOKS[cid]["modules"]}:
        raise KeyError(module)
    with A.Store() as d:
        rows = _rows(d, cid)
        parts, here = _reached(d, cid)
    pool = [i for i, it in items.items() if it["kind"] in kinds and (not module or it["module"] == module)]
    due = sorted((i for i in pool if i in rows and rows[i]["due"] <= now), key=lambda i: (not _hard(rows[i]), rows[i]["box"], rows[i]["due"]))
    # A topic you picked yourself is open completely. Otherwise only what you've reached.
    new = [i for i in pool if i not in rows and (module or _ok_new(items[i], parts, here))]
    if mode == "review":
        out = _mix(due, n, items)
    else:
        first = _mix(due, n - min(len(new), n // 2), items)
        out = first + _mix(new, n - len(first), items)
        if len(out) < n and mode != "cards" and not module:
            # Near the start there's little to ask yet, so look a bit ahead, in the order of the course.
            out += [i for i in pool if i not in rows and i not in out][: n - len(out)]
        if len(out) < min(n, 4):
            rest = sorted((i for i in pool if i in rows and i not in out), key=lambda i: rows[i]["due"])
            out += rest[: n - len(out)]
    words, cards = [i for i in out if items[i]["kind"] == "card"], []
    if len(words) >= 5:                                    # many words: four of them at once, as pairs
        cards, out = [_match(cid, words[:4])], [i for i in out if i not in words[:4]]
    return {"cards": cards + [exercise(cid, i, rows.get(i)) for i in out], "mode": mode}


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
    with A.Store() as d:
        for bid, b in BOOKS.items():
            if b["src"] == cid:
                for i in [i for i, it in ITEMS[bid].items() if it["kind"] == "quiz" and i.rsplit("|", 1)[1] in want]:
                    _store(d, bid, i, False, now)


A.MISSED = missed


def act_answer(b):
    """known: the page has checked it. Only a typed answer is checked here, because there are many good ones."""
    cid, iid, mode = b["course"], b["item"], b.get("mode", "")
    it, now = ITEMS[cid][iid], int(time.time())
    if mode not in MODES and mode != "stop":
        raise ValueError(mode)
    ok = A._mark(it, b.get("answer")) if "accept" in it else bool(b["known"])
    with A.Store() as d:
        box, due = _store(d, cid, iid, ok, now)
        d.execute("insert into quicklog values(?,?,?,?,?)", (now, cid, iid, int(ok), mode))
        n = d.execute("select count(*) from quicklog where at>=?", (_today(),)).fetchone()[0]
    if n == STREAK_AT:
        A._log("quick", f"{cid}/{date.today().isoformat()}", XP_DAY)
    return {"ok": ok, "box": box, "due": due, "today": n} | ({"show": it["show"], "why": it["why"]} if "accept" in it else {})


def listen(cid, module=None):
    """Short texts to have read aloud: the idea of each lesson, what it's like, and what to remember."""
    with A.Store() as d:
        parts, here = _reached(d, cid)
    out = []
    for m in BOOKS[cid]["modules"]:
        for l in m["lessons"]:
            if (m["id"] == module) if module else (l["id"] in parts or l["id"] == here):
                out.append({"lesson": l["id"], "title": l["title"], "topic": m["title"], "text": [l["big"], l["like"], *l["remember"]]})
    return {"items": out if module else out[::-1]}                # without a topic: the newest first


def videos(cid, module=None):
    with A.Store() as d:
        parts, here = _reached(d, cid)
    out, seen = [], set()
    for m in BOOKS[cid]["modules"]:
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


def _books(d, now):
    """Every path, with how far you are on it."""
    done, due = {}, {}
    for r in d.execute("select course, stop from quickstop"):
        done[r["course"]] = done.get(r["course"], 0) + (r["stop"] in PATH.get(r["course"], {"stops": {}})["stops"])
    for r in d.execute("select course, item from quick where due<=?", (now,)):
        due[r["course"]] = due.get(r["course"], 0) + (r["item"] in ITEMS.get(r["course"], {}))
    return [{"id": i, "title": b["title"], "kind": b["kind"], "lessons": sum(len(m["lessons"]) for m in b["modules"]), "done": done.get(i, 0), "of": len(PATH[i]["stops"]), "due": due.get(i, 0)} for i, b in BOOKS.items()]


def overview(cid):
    """For the phone's home page and the course page."""
    items, now = ITEMS[cid], int(time.time())
    with A.Store() as d:
        rows, day = _rows(d, cid), _today()
        parts, here = _reached(d, cid)
        n, ok = d.execute("select count(*), coalesce(sum(ok), 0) from quicklog where course=? and at>=?", (cid, day)).fetchone()
        week = d.execute("select date(at, 'unixepoch', 'localtime') d, count(*) n, sum(ok) ok from quicklog where course=? and at>=? group by d", (cid, day - 6 * 86400)).fetchall()
        came, way, books = coming(d, cid) if BOOKS[cid]["kind"] == "course" else None, path(d, cid), _books(d, now)
        below = _rows(d, f"{cid}-basics") if f"{cid}-basics" in BOOKS else {}
    due = [i for i, r in rows.items() if r["due"] <= now]
    new = [i for i, it in items.items() if i not in rows and _ok_new(it, parts, here)]
    mem = {}
    for bid, rs in ((f"{cid}-basics", below), (cid, rows)):                 # the record page shows all modules of a course
        for m in BOOKS[bid]["modules"] if bid in BOOKS else []:
            ids = [i for i, it in ITEMS[bid].items() if it["module"] == m["id"]]
            mem[m["id"]] = {"seen": sum(i in rs for i in ids), "known": sum(i in rs and rs[i]["box"] >= KNOWN for i in ids), "of": len(ids)}
    hard = {}
    for i, r in rows.items():
        if _hard(r):
            hard.setdefault(items[i]["lesson"], []).append(i)
    hard = [{"lesson": l, "title": items[ids[0]]["from"], "module": items[ids[0]]["module"], "n": len(ids)} for l, ids in sorted(hard.items(), key=lambda x: -len(x[1]))[:3]]
    # The one thing to suggest: what's fading first, then the next stop, then a scenario to think about.
    if len(due) >= 5:
        pick = {"mode": "review", "title": "Bring back what's fading", "about": f"{len(due)} things are due again."}
    elif way["next"]:
        pick = {"mode": "next", "title": way["next"]["title"], "about": "The next stop on your path."}
    else:
        pick = {"mode": "scenarios", "title": "What would you do?", "about": "Short situations from real work."}
    later = sorted(r["due"] for r in rows.values() if r["due"] > now)
    return {"book": cid, "title": BOOKS[cid]["title"], "books": books, "kinds": {m: sum(it["kind"] in ks for it in items.values()) for m, (ks, _) in MODES.items()}, "due": len(due), "new": len(new), "today": n, "today_ok": ok, "path": way, "week": [dict(r) for r in week], "memory": mem, "hard": hard,
            "suggest": pick, "next_due": later[0] if later else None, "coming": came, "streak_at": STREAK_AT}


def get(path, q):
    """GET /api/quick/<book>[/session?mode=&module= | /stop?id= | /listen?module= | /videos?module=]"""
    p = [x for x in path.split("/") if x]
    cid, module = p[0], (q.get("module") or [""])[0] or None
    ITEMS[cid]
    if len(p) == 1:
        return overview(cid)
    if p[1] == "session":
        return session(cid, (q.get("mode") or ["review"])[0], module)
    if p[1] == "stop":
        return stop(cid, (q.get("id") or [""])[0])
    if p[1] == "listen":
        return listen(cid, module)
    if p[1] == "videos":
        return videos(cid, module)
    raise KeyError(path)


_add_courses()
ACTIONS = {"quick-answer": act_answer, "quick-stop": act_stop}
