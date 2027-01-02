"""Reads the degree courses' lesson files (academy/courses/<id>/NN-*.md) into plain dicts.

A file is a list of blocks. A block starts with a line `@name ...` and runs until the next such line.
Pairs are written `left :: right`. Nothing needs quoting, so commands and prose are written as they are.
The full list of blocks, with an example, is in academy/README.md.
"""
import re

def number(steps):
    """Small steps under one title stay together: part 1, 2, 3 of the same step. Each one is saved on its own."""
    n = 0
    for i, s in enumerate(steps):
        if not s.pop("more", False):
            n += 1
            size = 1
            while i + size < len(steps) and steps[i + size].get("more"):
                size += 1
            head, first = s.get("title"), i
        s.update(group=n, bit=i - first + 1, bits=size)
        if i > first:
            s["of"] = head
            s["title"] = s.get("title") or head
    for s in steps:
        s["groups"] = n
    return steps


PAIR = re.compile(r"\s+::\s+|\s+::$")


class FormatError(ValueError):
    pass


def blocks(text, name):
    cur, out = None, []
    for n, line in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        m = re.match(r"@([a-z]+)(?:\s+(.*))?$", line)
        if m:
            cur = {"name": m.group(1), "head": (m.group(2) or "").strip(), "body": [], "line": n}
            out.append(cur)
        elif cur is not None:
            cur["body"].append(line)
        elif line.strip() and not line.startswith("#"):
            raise FormatError(f"{name}:{n}: text before the first @block")
    for b in out:
        b["text"] = "\n".join(b["body"]).strip("\n")
    return out


def _pairs(b):
    return [[x.strip() for x in PAIR.split(l.strip())] for l in b["body"] if l.strip()]


def _items(b):
    return [l.strip()[2:].strip() for l in b["body"] if l.strip().startswith("- ")]


def _question(b, name):
    q = {"q": b["head"], "choices": [], "accept": []}
    for l in b["body"]:
        s = l.strip()
        if not s:
            continue
        k, v = s[0], s[1:].strip()
        if k in "*-":
            if k == "*":
                if "answer" in q:
                    raise FormatError(f"{name}:{b['line']}: two right answers")
                q["answer"] = len(q["choices"])
            q["choices"].append(v)
        elif k == "~":
            q["accept"].append(v)
        elif k == "!":
            q["show"] = v
        elif k == "=":
            q["why"] = v
        else:
            raise FormatError(f"{name}:{b['line']}: a question line starts with * - ~ ! or = ({s[:40]!r})")
    del q["accept" if q["choices"] else "choices"]
    return q


def _secs(s):
    n = 0
    for x in s.split(":"):
        n = n * 60 + int(x)
    return n


def parse(text, name="?"):
    """-> {"module": {...}} for a lesson file, plus homework/reports/exams/project from an assignments file."""
    out = {"module": None, "homework": [], "reports": [], "exams": [], "project": None, "bosses": []}
    top = lesson = item = step = owner = None        # owner: whatever a following @setup/@check/@hint belongs to
    qlist = None
    for b in blocks(text, name):
        k, head, body = b["name"], b["head"], b["text"]
        args = [x.strip() for x in PAIR.split(head)] if head else []
        try:
            if k == "module":
                top = out["module"] = {"id": args[0], "title": args[1], "about": body, "goals": [], "lessons": [], "exam": [], "solo": None}
                lesson = owner = None
            elif k == "lesson":
                lesson = {"id": args[0], "title": args[1], "minutes": int(args[2]), "goals": [], "words": [], "steps": [], "watch": [], "quiz": [], "remember": []}
                top["lessons"].append(lesson)
                owner = None
            elif k == "goals":
                (lesson or top)["goals"] = _items(b)
            elif k in ("big", "like", "needs"):
                lesson[k] = " ".join((head + " " + body).split())
            elif k == "words":
                lesson["words"] = _pairs(b)
            elif k == "step":
                step = {"title": head, "say": body}
                lesson["steps"].append(step)
            elif k == "then":                        # the next small part of the same step, with its own title
                step = {"title": head, "say": body, "more": True}
                lesson["steps"].append(step)
            elif k == "run":
                if not head:                         # a command of several lines: the lines, then ---, then the parts
                    lines = b["body"]
                    cut = lines.index("---") if "---" in lines else len(lines)
                    head, b = "\n".join(lines[:cut]).strip("\n"), {**b, "body": lines[cut + 1:]}
                step["run"], step["parts"] = head, _pairs(b)
            elif k == "flags":                       # for the tester: wait=60 (slow), fails (an error is expected)
                step.update({x.partition("=")[0]: int(x.partition("=")[2] or 1) for x in head.split()})
            elif k == "see":
                step["see"] = (head + "\n" + body).strip()
            elif k == "ask":
                step["ask"] = _question(b, name)
            elif k == "watch":
                v = {"yt": args[0], "title": args[1], "by": args[2]}
                for x in args[3:]:
                    if x == "extra":
                        v["extra"] = True
                    else:
                        lo, _, hi = x.partition("-")
                        if lo and lo != "0:00":
                            v["from"] = _secs(lo)
                        if hi:
                            v["to"] = _secs(hi)
                v["why"] = " ".join(l.strip() for l in b["body"] if l.strip() and not l.strip().startswith("- "))
                v["look"] = _items(b)
                lesson["watch"].append(v)
            elif k == "read":
                lesson["read"] = body
            elif k == "lab":
                owner = lesson["lab"] = {"about": body, "tasks": []}
                item = owner
            elif k == "quiz":
                qlist = lesson["quiz"]
            elif k == "exam":
                qlist = top["exam"]
            elif k == "q":
                qlist.append(_question(b, name))
            elif k == "remember":
                lesson["remember"] = _items(b)
            elif k == "solo":
                owner = top["solo"] = {"title": head, "text": body, "hints": []}
            elif k == "task":
                owner = {"title": head, "text": body, "hints": []}
                item["tasks"].append(owner)
            elif k == "hint":
                owner["hints"].append(head)
            elif k in ("setup", "check", "solve"):
                owner[k] = (head + "\n" + body).strip("\n")
            elif k == "early":                       # this check may already pass before the work (a question of state)
                owner["early"] = True
            elif k == "timeout":
                owner["timeout"] = int(head)
            elif k == "homework":
                owner = item = {"id": args[0], "title": args[1], "after": args[2], "minutes": int(args[3]), "about": body, "tasks": []}
                out["homework"].append(owner)
            elif k == "report":
                item = {"id": args[0], "title": args[1], "after": args[2], "words": int(args[3]), "about": body, "sections": [], "rubric": [], "sample": ""}
                out["reports"].append(item)
            elif k == "sections":
                item["sections"] = [dict(zip(("title", "ask"), p)) for p in _pairs(b)]
            elif k == "rubric":
                item["rubric"] = [{"points": int(p[0]), "text": p[1]} for p in _pairs(b)]
            elif k == "sample":
                item["sample"] = body
            elif k == "examination":
                e = {"id": args[0], "title": args[1], "after": args[2], "minutes": int(args[3]), "questions": int(args[4]), "pass": int(args[5]) / 100,
                     "modules": args[6].split(), "about": body, "practical": {"setup": "", "tasks": []}}
                out["exams"].append(e)
                owner = item = e["practical"]
            elif k == "boss":                        # bosses.md: id, title, the module it comes after, minutes, name of the act it ends
                owner = item = {"id": args[0], "title": args[1], "after": args[2], "minutes": int(args[3]), "act": args[4], "about": body, "setup": "", "tasks": []}
                out["bosses"].append(owner)
            elif k == "why":                         # a boss goal: shown after you hand it in
                owner["why"] = " ".join((head + " " + body).split())
            elif k == "project":
                owner = item = out["project"] = {"title": head, "about": body, "brief": "", "writeup": "", "tasks": []}
            elif k in ("brief", "writeup"):
                out["project"][k] = body
            else:
                raise FormatError("unknown block")
        except FormatError as e:
            raise FormatError(str(e) if ":" in str(e) else f"{name}:{b['line']}: @{k}: {e}")
        except (IndexError, ValueError, TypeError, KeyError, AttributeError) as e:
            raise FormatError(f"{name}:{b['line']}: @{k} {head[:60]!r} doesn't fit here ({e.__class__.__name__}: {e})")
    for l in (out["module"] or {}).get("lessons", []):
        number(l["steps"])
    return out
