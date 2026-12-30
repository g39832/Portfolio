#!/usr/bin/env python3
"""Nothing may be asked before it's taught. Checks the degree courses without a server.

  python3 test-taught.py [--course linux1] [module ids...]
Walks through a course in the order a student sees it. Every command, option and shell sign that a lab, homework,
exam or project needs must have been shown in a step (with its parts explained) or in a reading page before it.
A step may only run what it explains itself or what came earlier.
"""
import argparse, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("SANDBOX", HERE); sys.path.insert(0, os.path.join(HERE, "course"))
import academy as A

SIGNS = [("<<<", r"<<<"), ("<<", r"<<(?!<)"), ("2>&1", r"2>&1"), ("&>", r"&>"), ("2>", r"2>(?!&)"), (">>", r">>"), (">", r"(?<![0-9>&=-])>(?![>&(])"), ("<", r"(?<![<\d])<(?![<(])"),
         ("&&", r"&&"), ("||", r"\|\|"), ("|", r"(?<!\|)\|(?!\|)"), (";", r"(?<!;);(?!;)"), ("&", r"(?<![&>])&(?![&>\d])"), ("$( )", r"\$\((?!\()"), ("$(( ))", r"\$\(\("),
         ("~", r"(?<![\w~])~(?=/|\s|$)"), ("*", r"(?<![\w'\"(])\*|\*(?=\.\w)"), ("{ , }", r"\{[^{}\s]*(?:,|\.\.)[^{}\s]*\}")]
KEY = set("if then else elif fi for while until do done case esac in function select time { } ! [[ ]]".split())
WRAP = {"sudo", "xargs", "nohup", "time", "exec", "command", "watch", "strace", "timeout", "env", "nice"}
SUB = {"kill": "", "systemctl": "start stop restart reload enable disable mask status cat show edit is-active is-enabled is-failed is-system-running get-default set-default list-units list-timers list-dependencies daemon-reload reset-failed",
       "apt-get": "install update upgrade remove purge autoremove", "apt": "install update upgrade search policy", "apt-mark": "hold unhold showhold", "ip": "addr route link",
       "tmux": "new-session ls capture-pane kill-session attach", "systemd-analyze": "blame calendar security"}
# Looked up on purpose: the manual lesson teaches how to find these, and the hints name them.
LOOKUP = {("help", "ls -S"), ("help", "tac"), ("what", "sort -h")}
# Before the text tools are taught, a solution may use these to pick one word out of what the student reads on the screen.
PICK, EARLY = {"awk", "cut", "sed", "find -printf", "$( )", "xargs"}, {"what", "files", "inside"}
# The test's own way to do something a person does by hand (keys in an editor, words in a text).
ASKED = {"make", "job", "a1"}                    # the question itself names these
BYHAND = {"vim -e", "seq", "rsync --out-format"}


def strip(s):
    """Quoted text and heredoc bodies aren't commands (a heredoc is checked on its own by `uses`)."""
    s = re.sub(r"'[^']*'", "'_'", s)
    s = re.sub(r'"((?:[^"\\]|\\.)*)"', lambda m: '"' + "".join(re.findall(r"\$\([^()]*\)", m[1])) + '"' if "$(" in m[1] else '"_"', s)
    return re.sub(r"(?m)(^|\s)#.*$", "", s)


def uses(cmd):
    src = cmd; cmd = re.sub(r"(?m)^\s*(%s)\b.*$" % ("|".join(re.findall(r"(?m)^(\w+)\(\)\s*\{", cmd)) or "$^"), "", cmd)
    cmd = re.sub(r"-exec ", "; ", re.sub(r"\\\;", " ", cmd)) if "-exec" in cmd else cmd
    cmd = re.sub(r"\$\(\((?:[^()]|\([^()]*\))*\)\)", "$((_))", cmd); cmd = re.sub(r"(^|[\s;])\(\([^\n]*?\)\)", r"\1true", cmd)                # sums hold names, not commands
    return _uses(cmd) | ({"find -exec"} if "-exec" in cmd else set()) - set(re.findall(r"(?m)(?:^|[;{]\s*)(\w+)\(\)\s*\{", src))   # its own functions


def _uses(cmd):
    """-> the commands, 'command -option' and signs in a piece of shell"""
    out, docs = set(), []
    def doc(m):
        docs.append((m[0], m[3])); return m[1].split("\n")[0]
    cmd = re.sub(r"(<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n)([\s\S]*?\n)?\s*\2(?=\s|$)", doc, cmd)
    for _, d in docs:
        if (d or "").startswith("#!") and "sh" in d.split("\n")[0]: out |= uses(d)
    s = strip(cmd)
    for name, rx in SIGNS:
        if re.search(rx, s): out.add(name)
    s = re.sub(r"\d?>>?&?\d?|&>|<<?<?", " > ", s)
    for part in re.split(r"\|\||&&|[|;&\n]|\$\(|<\(|[()`]", s):
        w = part.split(); clean = []; skip = False
        for x in w:
            if skip: skip = False; continue
            if x == ">": skip = True; continue
            clean.append(x)
        w = clean
        while w:
            while w and (w[0] in KEY or re.match(r"^\w+=", w[0])):
                if w[0] in ("for", "case", "select", "function"): w = []; break
                w = w[1:]
            if not w: break
            c = w[0].strip("\"'").rsplit("/", 1)[-1] if not w[0].startswith(("./", "~", "$", '"')) else ""
            if not re.match(r"^[a-zA-Z\[.][\w.+-]*$", c) and c not in ("[", "."): break
            out.add(c); nxt = None
            for i, x in enumerate(w[1:], 1):
                if x == "--" or c in ("kill", "pkill") and re.match(r"-[A-Z]", x): out.add("--" if x == "--" else c); break
                if re.match(r"^--?[A-Za-z]", x):
                    x = x.split("=")[0]
                    if x.startswith("--") or c in ("find", "java"): out.add(f"{c} {x}")
                    else: out |= {f"{c} -{ch}" for ch in re.match(r"-([A-Za-z]+)", x)[1]}
                elif c in WRAP and re.match(r"^[a-z][\w.-]*$", x) and not w[i - 1] in ("-u", "-n", "-e", "-I", "-g"):
                    nxt = i; break
                elif x in SUB.get(c, "").split(): out.add(f"{c} {x}")
            w = w[nxt:] if nxt else []
    return out


def code(text):
    """what the written text shows: `spans` and fenced blocks"""
    blocks = re.findall(r"```\w*\n([\s\S]*?)```", text or ""); rest = re.sub(r"```[\s\S]*?```", "", text or "")
    return blocks, re.findall(r"`([^`\n]+)`", rest)


def taught_by(text):
    out = set(); blocks, spans = code(text)
    for b in blocks: out |= uses(b)
    for s in spans:
        out |= uses(s) | {n for n, _ in SIGNS if s.strip() == n}
        if re.match(r"^--?\w", s): out.add("* " + s.split("=")[0].split()[0])
    return out


def known(x, have):
    if x in have: return True
    c, _, o = x.partition(" ")
    return bool(o) and f"* {o}" in have


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("only", nargs="*"); ap.add_argument("--course", default="linux1"); a = ap.parse_args()
    c = A.COURSES[a.course]; have, bad = set(), []
    made = {}                                        # programs that a setup puts on the server: the task names them
    def need(where, cmd, extra=(), lesson="", hand=False):
        extra = set(extra) | BYHAND if hand else set(extra)
        if hand and mod in EARLY: extra |= PICK
        miss = sorted(x for x in uses(cmd) if not known(x, have | extra) and (lesson, x) not in LOOKUP and x.split()[0] not in made.get(mod, ()))
        if miss and (not a.only or mod in a.only): bad.append(f"{where}: {', '.join('`%s`' % m for m in miss)}")
    late = {}
    for h in c["homework"]: late.setdefault(h["after"], []).append((f"homework {h['id']}", h["tasks"]))
    for e in c["exams"]: late.setdefault(e["after"], []).append((f"exam {e['id']}", e["practical"]["tasks"]))
    late.setdefault(c["modules"][-1]["id"], []).append(("project", c["project"]["tasks"]))
    for m in c["modules"]:
        mod = m["id"]
        made[mod] = set(re.findall(r"/usr/local/bin/([\w-]+)", " ".join(t.get("setup") or "" for l in m["lessons"] for t in [l["lab"], *l["lab"]["tasks"]])))
        for l in m["lessons"]:
            for i, s in enumerate(l["steps"]):
                have |= taught_by(s["say"])
                parts = " ".join(k for k, _ in s.get("parts") or [])
                if s.get("run"):
                    u = uses(s["run"])
                    need(f"{l['id']} step {i + 1}", s["run"], {x for x in u if any(t.strip("-") and t in parts for t in ([x.split(" ")[1]] if " -" in x else [x, x.split()[-1]])) or (re.search(r" -\w$", x) and re.search(r"(^|\s)-\w*" + x[-1], parts))
                                                       or (x == "--" and " -- " in f" {parts} ") or (x == "$( )" and "$(" in parts) or (x == "$(( ))" and "$((" in parts) or (x == "{ , }" and "{" in parts)})
                    have |= u
                have |= taught_by(s.get("see", ""))
            have |= taught_by(l["read"])
            for t in l["lab"]["tasks"]: need(f"{l['id']} lab / {t['title']}", t["solve"], (), l["id"], True)
            for q in l["quiz"]:
                if q.get("show"): need(f"{l['id']} quiz / {q['q'][:50]}", q["show"], ASKED)
        need(f"{mod} solo", m["solo"]["solve"], (), mod, True)
        for q in m.get("exam") or []:
            if q.get("show"): need(f"{mod} exam pool / {q['q'][:50]}", q["show"], ASKED)
        for name, tasks in late.get(mod, []):
            for t in tasks: need(f"{name} / {t['title']}", t["solve"], (), "", True)
    print(f"{a.course}: {len(bad)} places ask for something that wasn't taught yet"); [print(" -", b) for b in bad]
    return bool(bad)


if __name__ == "__main__": sys.exit(main())
