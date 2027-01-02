#!/usr/bin/env python3
"""Nothing may be asked before it's taught. Checks the degree courses without a server.

  python3 test-taught.py [--course linux1] [module ids...]
Walks through a course in the order a student sees it. Every command, option and shell sign that a lab, homework,
exam or project needs must have been shown in a step (with its parts explained) or in a reading page before it.
A step may only run what it explains itself or what came earlier. A course with a path.yaml is walked twice: as a whole,
and as the plan asks for it, without its optional lessons.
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
PICK, EARLY = {"awk", "awk -F", "cut", "sed", "find -printf", "$( )", "xargs"}, {"what", "files", "inside"}
# Modules written to the full standard: each step says why, explains every command in it, and says how to read the result.
# Add a module here when its core lessons are rewritten, so that they stay that way. PLAIN ones were shown many times.
DEEP, SHORT, PLAIN = {"what", "files", "inside", "text", "edit", "shell", "users", "processes", "resources", "services", "scripting", "network"}, (45, 20), {"cd", "ls", "pwd", "echo", "cat", "true"}
# The test's own way to do something a person does by hand (keys in an editor, words in a text).
ASKED = {"make", "job", "a1"}                    # the question itself names these
# A small step: how much one command may ask of you. Longer ones are split into parts (`@then`, or `then:` in walks/).
JOINS, PIPES, FRESH = 1, 2, 3
BYHAND = {"vim -e", "seq", "rsync --out-format"}


def jump(run, have, built=False, before=""):
    """why this command is too big for one small step, or None. `have`: what was shown before.
    built: a pipe that the parts before this one already built up may have one more.
    before: the last command. Adding one piece to the end of it is always fine."""
    run = re.sub(r"\bip -([a-z]{3,})", r"ip --\1", run or "")
    s = re.sub(r"(<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n)[\s\S]*?\n\s*\2(?=\s|$)", lambda m: m[1].rstrip("\n"), run or "")
    s = re.sub(r"\\\n", " ", strip(re.sub(r"\\;", "", s))).strip()
    # one loop, one `if` or one { group } is one thing, however it's written
    s = re.sub(r"(?s)\w+\(\) \{\s*\n.*?\n\}|\b(for|while|until)\b.*\bdone\b|\bif\b.*\bfi\b|\bcase\b.*\besac\b|(?<!\S)\{ [^}]*\}", "_", s)
    joins = len(re.findall(r"&&|\|\||;|\n", s))
    if joins > JOINS: return f"{joins + 1} commands in a row"
    if len(re.findall(r"(?<!\|)\|(?!\|)", s)) > PIPES + built and not (before and re.fullmatch(re.escape(before.strip()) + r"\s*\|[^|]*", run.strip())): return "too many pipes"
    new = sorted(x for x in uses(run or "") if not known(x, have))
    if len(new) > FRESH: return f"{len(new)} new things at once: {', '.join(new)}"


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


# ---------- the topic lessons (modules/*.yaml, with their steps in walks/*.yaml) ----------

TSUB = {"git": "init clone add commit status log diff show branch switch checkout merge rebase revert reset restore stash tag push pull fetch remote config reflog bisect blame cherry-pick rm mv worktree",
        "docker": "run ps images build pull push exec logs stop start rm rmi inspect network volume compose tag cp stats history system top port create save load login restart kill",
        "kubectl": "get describe apply create delete logs exec rollout scale expose set run edit patch label annotate top explain port-forward diff auth config wait cp drain cordon uncordon autoscale kustomize",
        "helm": "install upgrade uninstall list repo template create lint history rollback show get status pull", "terraform": "init plan apply destroy fmt validate output state import show workspace",
        "restic": "init backup snapshots restore check forget prune ls diff find stats", "gh": "run pr repo auth workflow", "pip": "install freeze list", "tofu": "init plan apply destroy fmt validate output state import show workspace"}
SQLW = "SELECT FROM WHERE JOIN LEFT INNER GROUP HAVING ORDER LIMIT OFFSET INSERT UPDATE DELETE CREATE ALTER DROP INDEX PRIMARY REFERENCES UNIQUE CHECK DEFAULT DISTINCT UNION WITH OVER PARTITION BEGIN COMMIT ROLLBACK EXPLAIN ANALYZE VIEW GRANT REVOKE ROLE LIKE ILIKE BETWEEN COALESCE CASE EXISTS RETURNING CONFLICT COUNT SUM AVG MIN MAX ROUND IN NULL CASCADE CONSTRAINT SERIAL NUMERIC TRUNCATE date_trunc row_number lag rank interval extract now string_agg pg_dump pg_restore".split()


def words_of(cmd, lab):
    """what a piece of Python, SQL or YAML inside a solution needs to know"""
    out = set()
    if lab == "sql" or "psql" in cmd or "sqlite3" in cmd:
        out |= {f"SQL {w}" for w in SQLW if re.search(rf"(?i)(?<![\w.-]){w}(?![\w-])", cmd)} if re.search(r"(?i)\b(select|insert|update|delete|create|alter|grant|begin|explain)\b", cmd) else set()
    if lab == "python" or re.search(r"\.py\b|python3 -", cmd):
        if re.search(r"(?m)^\s*(import|from|def|for|print|with)\b|\\n|<<", cmd):
            out |= {f"py {w}" for w in re.findall(r"\b(?:import|from) ([\w.]+)", cmd)} | {f"py .{w}(" for w in re.findall(r"\.([a-z_]+)\(", cmd)}
            out |= {f"py {w}" for w in ("def", "class", "try", "except", "with", "lambda", "yield", "raise", "assert", "while", "elif", "return", "sorted(", "len(", "open(", "range(", "enumerate(", "sum(", "input(", "int(", "float(", "str(", "zip(", "any(", "all(", "set(", "dict(", "isinstance(") if re.search(rf"(?m)(?<![\w.]){re.escape(w)}" + ("" if w.endswith("(") else r"\b"), cmd)}
    if re.search(r"\.ya?ml|kubectl apply|Dockerfile|\.tf\b", cmd):
        out |= {f"key {k}" for k in re.findall(r"(?m)(?:^|\\n)\s*(?:- )?([A-Za-z][\w-]*):(?=\s|$|\\n)", cmd)} | {f"key {k}" for k in re.findall(r"(?m)(?:^|\\n)(FROM|RUN|COPY|ADD|USER|ENV|ARG|CMD|ENTRYPOINT|HEALTHCHECK|WORKDIR|EXPOSE)\b", cmd)}
    return out


def solves(lab):
    out, cur = {}, None; p = os.path.join(HERE, "envs", lab, "missions.md")
    for line in open(p, encoding="utf-8") if os.path.exists(p) else []:
        if line.startswith("## "): cur = line[3:].strip()
        elif line.startswith("solve:") and cur: out[cur] = line[6:].strip()
    return out


# Words in backticks that aren't commands, and a "command" the solution notes start with.
NOTCMD = set("skip The In Or then or see quote field true hello netlab tool visiting shout built managed gate vpc public private aws name services exec pi5 page web add def newest versions instances size format".split())
NANO = {"printf", "["}                                                   # the solution's way to write a file: a person uses nano
# The solution takes a shortcut that the lesson replaces with "read it, and type the answer".
SHORTCUT = {"git/commits": {"git --porcelain"}, "git/branches": {"grep -E"}, "net/subnets": {"kubectl --field-selector", "py .ip_address(", "py .ip_network(", "py .strip("}, "net/nat": {"docker -S"},
            "docker/run": {"docker --filter", "docker stop"}, "docker/networks": {"tee"}, "containers/inside": {"basename"}, "security/secrets": {"basename"}, "k8s/pods": {"kubectl --wait"}, "k8s/debug": {"break"},
            # incidents: the solution writes files with <<, or patches; a person uses nano and kubectl edit
            "bash/quote-bug": {"<<"}, "bash/health-lies": {"<<"}, "python/py-silent-copy": {"<<", "py .replace("}, "python/py-stuck-client": {"<<"}, "git/release-merge": {"git --grep"}, "k8s/pod-stuck": {"kubectl --type"},
            "k8s/no-endpoints": {"kubectl --type"}, "backups/restore-tuesday": {"restic --json", "restic --tag"}, "capstone/bad-rollout": {"kubectl --wait"}, "docker/notes-vanish": {"look"}, "ci/ship-it": {"tags"},
            "cloud/build": {"tofu --auto-approve", "tofu --input"}, "iac/why": {"tofu --auto-approve", "tofu --input"}}
LONGOPT = {"tofu", "openssl", "sqlite3", "yq", "java", "find"}       # options with one dash and a whole word


def files_of(cmd):
    """a solution that copies a worked example: what's in that file"""
    out = []
    for f in re.findall(r"\$SANDBOX/(envs/(?:python|sql)/solutions/[\w.-]+)", cmd): out.append((f, open(os.path.join(HERE, f), encoding="utf-8").read()))
    return out


def topics(only):
    import server
    big = []
    SUB.update(TSUB); have, seen, bad, links, snap = set(), "", [], [], {}; last = ""
    fix = lambda cmd: re.sub(r"\b(%s)((?:\s+[^|;&\n]*)?)" % "|".join(LONGOPT), lambda m: m[1] + re.sub(r"(?<=\s)-(?=[a-z][\w-]+)", "--", m[2]), cmd)
    def need(where, cmd, lab, extra=(), more=""):
        cmd = fix(cmd); looks = seen + "\n" + more; body = "\n".join(t for _, t in files_of(cmd))
        w = words_of(cmd, lab) | (words_of("import .py\n" + body, "python") if ".py" in cmd else set()) | (words_of(body, "sql") if ".sql" in cmd or "sqlite3" in body else set())
        miss = sorted(x for x in uses(cmd) if not known(x, have | set(extra)) and x not in BYHAND | NANO and x.split()[0] not in NOTCMD) + sorted(x for x in w if not re.search("(?i)" + (r"\b" + x[4:].rstrip("(") + r"\b" if " ." in x else r"(?<![\w])" + re.escape(x.split(" ", 1)[1])), looks))
        miss = [x for x in miss if x not in SHORTCUT.get(where.split()[0], ())]
        if miss and (not only or where.split("/")[0] in only): bad.append(f"{where}: {', '.join('`%s`' % m for m in miss)}")
    for m in server.COURSE:
        for l in m["lessons"]:
            for i, s in enumerate(l["walk"]):
                have |= taught_by(fix(s["say"])); run = fix(s.get("run") or ""); ps = s.get("parts") or []
                parts = fix("x " + " ".join(str(k) for k, _ in ps)); u = uses(run)
                shown = {x for x in u if (x.partition(" ")[2] or x).strip("-") in parts or re.search(r" -\w$", x) and re.search(r"(^|\s)-\w*" + x[-1], parts) or x in ("$( )", "$(( ))", "{ , }") and x[:2].strip() in parts}
                here = "\n".join([parts] + [str(d) for _, d in ps] + [s["say"]])
                if run: need(f"{l['key']} step {i + 1}", s["run"], "", shown, here)
                if run and not ps: bad.append(f"{l['key']} step {i + 1}: a command without an explanation")
                j = jump(run, have, s["bit"] > 1, last); last = run or last
                if j and (not only or l["key"].split("/")[0] in only): big.append(f"{l['key']} step {s['group']}.{s['bit']}: {j}")
                have |= u | taught_by(fix(s.get("see") or "")); seen += "\n" + "\n".join([run, parts] + [x for y in (s["say"], str(s.get("see") or ""), *(str(d) for _, d in ps)) for z in code(y) for x in z])
                for _, d in ps: have |= taught_by(fix(str(d)))
            for _, d in l["words"]: have |= taught_by(fix(str(d)))
            if not l.get("quiz"): have |= taught_by(fix(l["deep"])); seen += "\n" + l["deep"]      # a project shows its whole assignment
            for q in l.get("quiz") or []:
                spans = " ; ".join(x for x in re.findall(r"`([^`\n]+)`", q["q"] + " " + str(q["choices"][q["answer"]])) if " " in x and re.match(r"[a-z./]", x))
                if spans: need(f"{l['key']} quiz / {q['q'][:60]}", spans, "")
            for t in l["tasks"]:
                learn = t.get("learn") or ""; have |= taught_by(fix(learn)); seen += "\n" + learn
                c = t.get("solve") or (solves(t["lab"]).get(t["mission"]) if t.get("mission") else "") or "\n".join(t.get("hints") or [])
                need(f"{l['key']} task / {t['title']}", c, t["lab"])
                spans = " ; ".join(x for x in re.findall(r"`([^`\n]+)`", t["text"]) if " " in x and re.match(r"[a-z./]+ ", x))
                if spans: need(f"{l['key']} task text / {t['title']}", spans, "")
            snap[l["key"]] = (set(have), seen)
            for k in ("deep", "sources"):
                if re.search(r"\]\(https?://", str(l.get(k) or "")) or k == "sources" and l.get(k): links.append(l["key"])
    # the incidents: a topic's lessons, the lessons it says to do first, and its own "What you need" box
    for c in server.CHALLENGES:
        have, seen = set().union(*(snap[k][0] for k in c.get("first", []))), "\n".join(snap[k][1] for k in c.get("first", []))
        text = f"{c['learn']}\n{c['plain']}\n{c['story']}"; have |= taught_by(fix(text)); seen += "\n" + text
        need(f"{c['module']}/{c['id']} incident", c.get("solve") or "", c["lab"])
        spans = " ; ".join(x for h in c["hints"] for x in [h] if re.match(r"[a-z./]+ ", x) and re.search(r" -|/", x))
        if spans: need(f"{c['module']}/{c['id']} hints", re.sub(r"\s{2,}\(.*", "", spans), "")
    print(f"topics: {len(bad)} places ask for something that wasn't taught yet"); [print(" -", b) for b in bad]
    # the gyms: one thing to do per step (what's new there is said in the step itself, so only the size counts)
    for lab, g in server.gym.GYMS.items():
        for t in g["topics"]:
            big += [f"{lab} gym {t['id']}/{x['id']}: {j}" for x in t["steps"] for j in [jump(x["cmd"] or "", set())] if j and "new things" not in j]
    print(f"topics: {len(big)} steps are too big"); [print(" -", b) for b in big]
    links = sorted(set(links))
    if links: print(f"topics: {len(links)} lessons still send people to other sites: {' '.join(links[:8])}")
    return bool(bad or links or big)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("only", nargs="*"); ap.add_argument("--course", default="linux1")
    ap.add_argument("--topics", action="store_true", help="check the topic lessons instead"); a = ap.parse_args()
    if a.topics: return topics(a.only)
    c = A.COURSES[a.course]
    bad = walk(a, c, None)
    return bool(walk(a, c, c["path"]) or bad) if c["path"] else bad


def walk(a, c, path):
    """path: only what the plan asks for. Then an optional lesson teaches nothing, and optional work isn't checked."""
    have, bad, big = set(), [], []; last = ""
    if path:                                         # modules the student knows already: all of it counts as shown
        for m in [m for m in c["modules"] if m["id"] in path["known"]]:
            for l in m["lessons"]:
                have |= taught_by(l["read"])
                for s in l["steps"]: have |= taught_by(s["say"]) | uses(s.get("run") or "") | taught_by(s.get("see", ""))
    made = {}                                        # programs that a setup puts on the server: the task names them
    def need(where, cmd, extra=(), lesson="", hand=False):
        extra = set(extra) | BYHAND if hand else set(extra)
        if hand and mod in EARLY: extra |= PICK
        miss = sorted(x for x in uses(cmd) if not known(x, have | extra) and (lesson, x) not in LOOKUP and x.split()[0] not in made.get(mod, ()))
        if miss and (not a.only or mod in a.only): bad.append(f"{where}: {', '.join('`%s`' % m for m in miss)}")
    late = {}
    for h in [h for h in c["homework"] if not path or h["id"] in path["homework"]]: late.setdefault(h["after"], []).append((f"homework {h['id']}", h["tasks"]))
    for e in [] if path else c["exams"]: late.setdefault(e["after"], []).append((f"exam {e['id']}", e["practical"]["tasks"]))
    for b in [b for b in c["bosses"] if not path or b["id"] in path["bosses"]]: late.setdefault(b["after"], []).append((f"boss {b['id']}", b["tasks"]))
    late.setdefault(c["modules"][-1]["id"], []).append(("stage test", A._spec(c["id"], "stage", path["test"]["id"])["tasks"]) if path else ("project", c["project"]["tasks"]))
    for m in c["modules"]:
        mod = m["id"]
        made[mod] = set(re.findall(r"/usr/local/bin/([\w-]+)", " ".join(t.get("setup") or "" for l in m["lessons"] for t in [l["lab"], *l["lab"]["tasks"]])))
        for l in [l for l in m["lessons"] if not path or l["id"] in path["core"]]:
            for i, s in enumerate(l["steps"]):
                have |= taught_by(s["say"])
                parts = " ".join(k for k, _ in s.get("parts") or [])
                if mod in DEEP and not path and (not c["path"] or l["id"] in c["path"]["core"]) and (not a.only or mod in a.only):
                    g = [x for x in l["steps"] if x["group"] == s["group"]]                    # a step is as thick as its small parts together
                    n, k = (sum(len((x.get(y) or "").split()) for x in g) for y in ("say", "see"))
                    if s["bit"] == 1 and (n < SHORT[0] - 15 * (s["bits"] > 1) or k < SHORT[1]): bad.append(f"{l['id']} step {i + 1}: too thin ({n} words before the command, {k} after)")
                    for x in sorted(uses(s.get("run") or "")):
                        if re.fullmatch(r"[a-z][\w-]*", x) and x not in PLAIN and not (s["bits"] > 1 and known(x, have)) and not re.search(rf"\b{re.escape(x)}\b", parts): bad.append(f"{l['id']} step {i + 1}: `{x}` isn't explained in this step")
                j = not path and jump(s.get("run"), have, s["bit"] > 1, last); last = s.get("run") or last
                if j and (not a.only or mod in a.only): big.append(f"{mod}/{l['id']} step {s['group']}.{s['bit']}: {j}")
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
        if not path: need(f"{mod} solo", m["solo"]["solve"], (), mod, True)
        for q in [] if path else m.get("exam") or []:
            if q.get("show"): need(f"{mod} exam pool / {q['q'][:50]}", q["show"], ASKED)
        for name, tasks in late.get(mod, []):
            for t in tasks: need(f"{name} / {t['title']}", t["solve"], set().union(*(uses(b) for b in code(t["text"])[0])), "", True)      # a block in the task itself shows it too
    print(f"{a.course}{' (the plan)' if path else ''}: {len(bad)} places ask for something that wasn't taught yet"); [print(" -", b) for b in bad]
    if not path: print(f"{a.course}: {len(big)} steps are too big"); [print(" -", b) for b in big]
    return bool(bad or big)


if __name__ == "__main__": sys.exit(main())
