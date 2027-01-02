#!/usr/bin/env python3
"""Test every lab of the degree courses on a real campus server, the way a student would do it.

  python3 test-academy.py --course linux1 [module ids...] [--show] [--name campus-test]
For each lesson: run its steps' commands. For each lab, homework, project, solo and exam goal: run the setup,
make sure the check FAILS before the work is done, do the work (`solve`, as the student), make sure it passes.
--show prints what each step's command printed, to compare with its "see". Uses its own server, never yours.
"""
import argparse, os, re, subprocess, sys, time
ap = argparse.ArgumentParser()
ap.add_argument("only", nargs="*"); ap.add_argument("--course", default="linux1"); ap.add_argument("--name", default="campus-test")
ap.add_argument("--show", action="store_true"); ap.add_argument("--no-steps", action="store_true"); ap.add_argument("--keep", action="store_true"); ap.add_argument("--seed", type=int, default=4242)
a = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("SANDBOX", HERE); os.environ["CAMPUS_NAME"] = a.name
if a.name == "campus": sys.exit("Not on the student's own server.")
sys.path.insert(0, os.path.join(HERE, "course"))
import academy as A
c, bad, n = A.COURSES[a.course], [], 0
for p in A.PROBLEMS: print("PROBLEM", p)

def student(cmd, env=None, tty=True, timeout=60):
    e = [x for k, v in (env or {}).items() for x in ("-e", f"{k}={v}")]
    run = ["docker", "exec", "-u", "student", "-w", "/home/student", "-e", "PAGER=cat", "-e", "MANPAGER=cat", *e, a.name, "timeout", "-k", "2", str(timeout), "bash", "-ic", cmd]
    try:
        r = subprocess.run(run, capture_output=True, text=True, errors="replace", timeout=timeout + 15, stdin=subprocess.DEVNULL)
        out = r.stdout + r.stderr
        return r.returncode, re.sub(r"(?m)^bash: (cannot set terminal|no job control).*\n?", "", out)
    except subprocess.TimeoutExpired: return 124, "(took too long)"

def steps(l, some):
    """One step with its small parts, in one shell and one folder, as a person types them (so $? and $! work too)."""
    some = [s for s in some if s.get("run") and not s.get("screen")]      # screen: opens a full-screen program; a person has to be there
    if not some: return
    lines = [f"cd ~; cd \"$(cat /tmp/.at-{l['id']} 2>/dev/null || echo ~)\" 2>/dev/null"]
    for k, s in enumerate(some): lines += [s["run"], f"_r=$?; printf '\\n@@%s %s@@\\n' {k} $_r; (exit $_r)"]
    lines += [f"pwd > /tmp/.at-{l['id']}; kill $(jobs -p) 2>/dev/null"]
    _, out = student("\n".join(lines), timeout=sum(s.get("wait", 20) for s in some) + 20)
    got = re.split(r"\n?@@(\d+) (\d+)@@\n", out); res = {int(got[i + 1]): (int(got[i + 2]), got[i]) for i in range(0, len(got) - 2, 3)}
    for k, s in enumerate(some):
        code, text = res.get(k, (124, "(never got here) " + got[-1][-300:])); name = f"{l['id']} step {s['group']}.{s['bit']}"
        if a.show: print(f"\n--- {name}: {s['title']}\n$ {s['run']}\n[{code}]\n{text[:1100].strip()}\n  SEE: {s.get('see', '').strip()}")
        if code and (not s.get("fails") or k not in res): bad.append(f"{name}: exit {code}: {text[-200:]}")

def group(where, setup, tasks, env=None, fill=lambda s, v: s):
    global n
    code, out = A.campus("\n".join([setup] + [t["setup"] for t in tasks]), env, 120)
    if code: bad.append(f"{where}: setup failed: {out[-300:]}"); return
    v = dict(re.findall(r"(?m)^SET ([A-Z][A-Z0-9_]*)=(.*)$", out))
    for t in tasks:
        n += 1; w = f"{where} / {t['title']}"
        if not t.get("early"):
            code, out = A.campus(t["check"], v)
            if code == 0: bad.append(f"{w}: the check passes before any work is done")
            elif code in (124, 125, 127): bad.append(f"{w}: check broke before the work ({code}): {out[-200:]}")
        sc, so = student(t["solve"], v, timeout=100)
        code, out = A.campus(t["check"], v)
        print(("ok   " if code == 0 else "FAIL ") + w, flush=True)
        if code: bad.append(f"{w}: solved, but the check says ({code}): {out.strip()[-300:]}\n      solve gave ({sc}): {so.strip()[-400:]}")
    # setups must be safe to run again without undoing the work
    if not env:
        A.campus("\n".join([setup] + [t["setup"] for t in tasks]), None, 120)
        for t in tasks:
            if A.campus(t["check"])[0]: bad.append(f"{where} / {t['title']}: running the setup again undid the work")

t0 = time.time()
code, out = A.campus("mkdir -p $U/work; own $U/work", timeout=30)     # start (or build) the server first
if code: sys.exit(f"the server did not start: {out}")
want = lambda i: not a.only or i in a.only
for m in c["modules"]:
    if not want(m["id"]): continue
    for l in m["lessons"]:
        if not a.no_steps:
            for g in range(1, l["steps"][-1]["groups"] + 1): steps(l, [s for s in l["steps"] if s["group"] == g])
        group(f"{m['id']}/{l['id']}", l["lab"].get("setup", ""), l["lab"]["tasks"])
    group(f"{m['id']} solo", "", [m["solo"]], {"SEED": a.seed})
for h in c["homework"]:
    if want(h["id"]): group(f"homework {h['id']}", h.get("setup", ""), h["tasks"])
for e in c["exams"]:
    if want(e["id"]): group(f"exam {e['id']}", e["practical"]["setup"], e["practical"]["tasks"], {"SEED": a.seed})
for b in c["bosses"]:
    if want(b["id"]): group(f"boss {b['id']}", b["setup"], b["tasks"], {"SEED": a.seed})
if c["path"] and want("stage"):
    sp = A._spec(a.course, "stage", c["path"]["test"]["id"]); group("stage test", sp["setup"], sp["tasks"], {"SEED": a.seed})
if want("project"): group("project", c["project"].get("setup", ""), c["project"]["tasks"])
if not a.keep: subprocess.run(["docker", "rm", "-f", a.name], capture_output=True); subprocess.run(["docker", "volume", "rm", a.name + "-home"], capture_output=True)
print(f"\n{n} tasks, {len(bad)} problems, {time.time() - t0:.0f}s"); [print(" -", b) for b in bad]
sys.exit(bool(bad))
