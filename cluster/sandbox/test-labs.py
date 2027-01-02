#!/usr/bin/env python3
"""Test every practice-lab check, inside the sandbox pod, without touching your real labs.

For each lab mission (envs/<lab>/missions.md), each lesson task with its own check (course/modules),
each video task and each break/fix incident (course/challenges.yaml) it runs:
  check (should fail on a fresh lab) -> solve -> check (must pass)
in a scratch WORK folder with freshly seeded labs.

The solve is the item's `solve:` line (missions.md) or `solve` key (YAML). Without one, the
item's hints are run one by one as commands. Incidents also check that setup really breaks things.

Usage (in the pod):  python3 test-labs.py [--work /work/.labtest] [--sandbox /opt/sandbox] [item filter ...]
  a filter is a lab name, module id, "videos", "challenges", or part of an item's title.
It leaves Docker objects and playground objects behind, so run `test-labs.py --clean` afterwards
(removes containers/networks/volumes created during the run, and empties playground).
"""
import shlex, argparse, glob, json, os, re, shutil, subprocess, sys, tempfile, time

import yaml

ap = argparse.ArgumentParser()
ap.add_argument("--work", default="/work/.labtest", help="must be under /work: the Docker engine only sees /work, so bind mounts elsewhere come up empty")
ap.add_argument("--sandbox", default=os.path.dirname(os.path.abspath(__file__)))
ap.add_argument("--clean", action="store_true", help="remove what the last run made in Docker and playground")
ap.add_argument("--keep", action="store_true", help="don't wipe WORK first")
ap.add_argument("--teach", action="store_true", help="instead: run every '$ ' command in the lessons' text, in order, and list the ones that fail")
ap.add_argument("--walks", action="store_true", help="instead: run every walk-through step (run, then check) in order and list what fails")
ap.add_argument("--show", action="store_true", help="with --walks: print what every step says, to compare with its 'see' text")
ap.add_argument("only", nargs="*")
a = ap.parse_args()
SB, WORK = a.sandbox, a.work
COURSE = os.path.join(SB, "course")
BEFORE = os.path.join(WORK, ".docker-before.json")
LABS = "linux bash python sql git k8s net containers docker security backups ci iac projects".split()


def docker_state():
    def ids(cmd):
        r = subprocess.run(cmd, capture_output=True, text=True)
        return sorted(r.stdout.split())
    return {"containers": ids(["docker", "ps", "-aq", "--no-trunc"]),
            "networks": ids(["docker", "network", "ls", "-q", "--no-trunc"]),
            "volumes": ids(["docker", "volume", "ls", "-q"])}


def clean():
    if not os.path.exists(BEFORE):
        print("nothing recorded"); return
    old, now = json.load(open(BEFORE)), docker_state()
    for kind, rm in (("containers", ["docker", "rm", "-f"]), ("networks", ["docker", "network", "rm"]),
                     ("volumes", ["docker", "volume", "rm", "-f"])):
        extra = [x for x in now[kind] if x not in old[kind]]
        if extra:
            subprocess.run(rm + extra, capture_output=True)
            print(f"removed {len(extra)} {kind}")
    kc = os.path.join(WORK, ".kube", "config")
    subprocess.run("helm list -q | xargs -r helm uninstall; kubectl delete deployments,statefulsets,daemonsets,services,configmaps,"
                   "jobs,cronjobs,pods,hpa,networkpolicies,pvc,secrets,ingresses --all --wait=false 2>&1 | tail -1; "
                   "kubectl delete sa --field-selector metadata.name!=default --wait=false 2>&1 | tail -1",
                   shell=True, env=dict(os.environ, KUBECONFIG=kc))
    subprocess.run("for p in $(ss -ltnpH 2>/dev/null | grep -o 'pid=[0-9]*' | cut -d= -f2 | sort -u); do "
                   f"tr '\\0' ' ' < /proc/$p/environ 2>/dev/null | grep -q 'HOME={WORK}/' && kill $p; done", shell=True)


if a.clean:
    clean(); sys.exit(0)

if os.path.realpath(WORK) in ("/", "/work", os.path.realpath(os.path.expanduser("~"))) or len(os.path.realpath(WORK)) < 6:
    sys.exit(f"refusing to use {WORK!r} as the scratch folder")
if not a.keep:
    shutil.rmtree(WORK, ignore_errors=True)
os.makedirs(os.path.join(WORK, ".kube"), exist_ok=True)
if os.path.exists("/work/.kube/config"):
    shutil.copy("/work/.kube/config", os.path.join(WORK, ".kube", "config"))
if not os.path.exists(BEFORE):
    json.dump(docker_state(), open(BEFORE, "w"))


def env_for(lab):
    home = os.path.join(WORK, lab)
    env = dict(os.environ, LAB=lab, HOME=home, SANDBOX=SB, KUBECONFIG=os.path.join(WORK, ".kube", "config"))
    env["PATH"] = f"{home}/bin:{SB}:{SB}/data/cloud:" + env.get("PATH", "/usr/local/bin:/usr/bin:/bin")
    if lab == "backups":
        env["RESTIC_PASSWORD_FILE"] = os.path.join(home, ".restic-pass")      # envs/backups/bashrc sets this in a terminal
    return env, home


def run(lab, cmd, timeout=60):
    env, home = env_for(lab)
    os.makedirs(home, exist_ok=True)
    if not os.path.exists(os.path.join(home, ".seeded")):
        # SEED_TOPUP=1: the k8s seed must not empty the real playground (other runs, and your own work, use it).
        r = subprocess.run([os.path.join(SB, "envs", lab, "seed.sh")], cwd=home, env=dict(env, SEED_TOPUP="1"), capture_output=True, text=True, timeout=300)
        if r.returncode:
            print(f"  seed {lab} FAILED:", (r.stdout + r.stderr)[-800:])
        open(os.path.join(home, ".seeded"), "w").close()
    t = time.time()
    # Output goes to a file, not a pipe: a step that starts a background job would keep a pipe open.
    with tempfile.TemporaryFile("w+") as out:
        try:
            r = subprocess.run(["bash", "-c", cmd], cwd=home, env=env, stdout=out, stderr=subprocess.STDOUT, text=True,
                               timeout=timeout, stdin=subprocess.DEVNULL)
            rc = r.returncode
        except subprocess.TimeoutExpired:
            rc = 124
        out.seek(0, 2)
        out.seek(max(0, out.tell() - 4000))
        text = out.read()[-1200:]
        return rc, (text if rc != 124 else text + f"\ntimeout after {timeout}s"), time.time() - t


def missions(lab):
    path = os.path.join(SB, "envs", lab, "missions.md")
    out, cur = [], None
    for line in open(path, encoding="utf-8").read().splitlines():
        if line.startswith("## "):
            cur = {"title": line[3:].strip(), "hints": [], "check": "", "solve": []}
            out.append(cur)
        elif cur is None:
            continue
        elif line.startswith("hint:"):
            cur["hints"].append(line[5:].strip())
        elif line.startswith("check:"):
            cur["check"] = line[6:].strip()
        elif line.startswith("solve:"):
            cur["solve"].append(line[6:].strip())
    return out


if a.teach:
    # Lessons show runnable commands as "$ cmd" lines in code blocks (they get a Run button).
    # Run them in order, like a reader clicking every Run button, and report the ones that fail.
    # Watch-style commands (-w, -f, top, less, -it) can't finish here, so they're skipped.
    SKIP = re.compile(r"(\s-w\b|\s-f\b|logs -f|\btop\b|\bless\b|\s-it\b|\bnano\b|\bvim?\b|^ssh\b)")
    fails = 0
    for path in sorted(glob.glob(os.path.join(COURSE, "modules", "*.yaml"))):
        mod = yaml.safe_load(open(path, encoding="utf-8"))
        for l in mod["lessons"]:
            if a.only and mod["id"] not in a.only and l["id"] not in a.only:
                continue
            cmds = [ln.strip()[2:] for ln in l["deep"].splitlines() if ln.strip().startswith("$ ")]
            for c in cmds:
                if SKIP.search(c):
                    print(f"skip {mod['id']}/{l['id']}: {c}"); continue
                rc, out, t = run(mod["lab"], c, 60)
                if rc or re.search(r"No such file or directory|cannot access", out):
                    fails += 1
                    print(f"FAIL {mod['id']}/{l['id']}: {c}\n     " + out.strip()[-300:].replace("\n", "\n     "), flush=True)
                else:
                    print(f"ok   {mod['id']}/{l['id']}: {c}", flush=True)
    # The Feed's "Try it" buttons, too (they open the card's module lab with the command typed in).
    labs = {yaml.safe_load(open(p, encoding="utf-8"))["id"]: yaml.safe_load(open(p, encoding="utf-8"))["lab"]
            for p in glob.glob(os.path.join(COURSE, "modules", "*.yaml"))}
    for path in sorted(glob.glob(os.path.join(COURSE, "feed", "*.yaml"))):
        f = yaml.safe_load(open(path, encoding="utf-8"))
        if a.only and f["module"] not in a.only:
            continue
        for card in f["cards"]:
            c = card.get("try")
            if not c:
                continue
            if SKIP.search(c):
                print(f"skip feed {card['id']}: {c}"); continue
            rc, out, t = run(labs[f["module"]], c, 60)
            if rc or re.search(r"No such file or directory|cannot access", out):
                fails += 1
                print(f"FAIL feed {card['id']}: {c}\n     " + out.strip()[-300:].replace("\n", "\n     "), flush=True)
            else:
                print(f"ok   feed {card['id']}: {c}", flush=True)
    print(f"\n{fails} lesson commands failed")
    sys.exit(1 if fails else 0)

if a.walks:
    # Every walk-through, step by step, like a learner pressing each Run button: the step's run, then its
    # check. A run that exits non-zero is listed (some break on purpose: read them); a failing check, or
    # "No such file" anywhere, is a real problem.
    # Only what can't finish on its own: following logs, watching, full-screen programs, waiting for typing.
    SKIP = re.compile(r"((tail|logs|journalctl)\b[^|;&]*\s-f\b|\s(-w|--watch)\b|\btop\b|\bless\b|\s-it\b|\bnano\b|\bvim?\b|^ssh\s|\bwatch\b|vimtutor|^yes\b|^cat\s*$|\bread\s+-p\b)")
    fails, warns = [], []
    for path in sorted(glob.glob(os.path.join(COURSE, "modules", "*.yaml"))):
        mod = yaml.safe_load(open(path, encoding="utf-8"))
        wp = os.path.join(COURSE, "walks", mod["id"] + ".yaml")
        walks = yaml.safe_load(open(wp, encoding="utf-8"))["lessons"] if os.path.exists(wp) else {}
        for l in mod["lessons"]:
            if a.only and mod["id"] not in a.only and l["id"] not in a.only:
                continue
            at, last = "", ""            # a lesson's steps share one folder, and their variables and functions, like in a terminal
            flat = [(f"{n}.{k}" if len(g) > 1 else str(n), p) for n, st in enumerate(walks.get(l["id"], {}).get("steps", []), 1)
                    for g in [[st, *st.get("then", [])]] for k, p in enumerate(g, 1)]
            for n, st in flat:
                if not st.get("run"):
                    continue
                lab, where = st.get("lab", mod["lab"]), f"{mod['id']}/{l['id']} step {n}"
                if SKIP.search(st["run"]):
                    print(f"skip {where}: {st['run'][:70]}"); continue
                if os.environ.get("TL_VERBOSE"):
                    print(f"..   {where}: {st['run'][:80]}", flush=True)
                keep = f"cd {shlex.quote(at)} 2>/dev/null\n" if at else ""
                rc, out, _ = run(lab, f"{keep}{last}{st['run']}\n_r=$?; echo \"@@at $PWD\"; exit $_r", 120)
                at = (re.findall(r"@@at (.*)", out) or [at])[-1]; out = re.sub(r"\n?@@at .*\n?", "", out)
                last += "".join(f"{v}\n" for v in re.findall(r"(?m)^(\w+=(?:\"[^\"]*\"|\S+)|\w+\(\) \{.*\})$", st["run"]))
                if a.show:
                    print(f"\n=== {where} · {st.get('title')}\n$ {st['run'][:160]}\n{out.strip()[-700:]}\n(expected: {st.get('see', '')})", flush=True)
                missing = re.search(r"No such file or directory|cannot access|not found", out) and "command not found" not in out
                if rc or missing:
                    warns.append(where)
                    print(f"{'MISS' if missing else 'rc=' + str(rc):5} {where}: {st['run'][:90]}\n      " + out.strip()[-300:].replace("\n", "\n      "), flush=True)
                if st.get("check"):
                    crc, cout, _ = run(lab, st["check"], 60)
                    if crc:
                        fails.append(where)
                        print(f"FAIL  {where} check: {st['check'][:90]}\n      " + cout.strip()[-200:], flush=True)
    print(f"\n{len(fails)} failing checks" + "".join(f"\n  {w}" for w in fails))
    print(f"{len(warns)} steps exited non-zero or mention a missing file (some on purpose)")
    sys.exit(1 if fails else 0)

items = []          # (group, lab, title, check, solve-commands, from-hints)
for lab in LABS:
    for m in missions(lab):
        items.append((lab, lab, m["title"], m["check"], m["solve"] or m["hints"], not m["solve"]))
for path in sorted(glob.glob(os.path.join(COURSE, "modules", "*.yaml"))):
    mod = yaml.safe_load(open(path, encoding="utf-8"))
    for l in mod["lessons"]:
        for t in l.get("tasks", []):
            if "mission" in t:
                continue
            s = t.get("solve")
            sl = [s] if isinstance(s, str) else (s or t.get("hints", []))
            items.append((mod["id"], t.get("lab", mod["lab"]), f"{l['id']}: {t['title']}", t["check"], sl, not s))
for v in yaml.safe_load(open(os.path.join(COURSE, "videos.yaml"), encoding="utf-8"))["videos"]:
    for t in v.get("tasks", []):
        s = t.get("solve")
        items.append(("videos", t["lab"], f"{v['id']}: {t['title']}", t["check"], [s] if isinstance(s, str) else (s or t.get("hints", [])), not s))


def wanted(group, title):
    return not a.only or any(o == group or o.lower() in title.lower() for o in a.only)


bad, stale = [], []
for group, lab, title, check, solve, from_hints in items:
    if not wanted(group, title):
        continue
    if solve == ["skip"]:
        print(f"SKIP {group:10} {title} (needs a person)"); continue
    pre, _, _ = run(lab, check, 60)
    outs = []
    for cmd in solve:
        rc, out, _ = run(lab, cmd, 90)
        outs.append(f"$ {cmd}\n{out}")
    post, pout, _ = run(lab, check, 60)
    tag = "OK" if post == 0 else "FAIL"
    note = (" (solved from hints)" if from_hints else "") + (" (check passed before solving)" if pre == 0 else "")
    print(f"{tag:4} {group:10} {title}{note}", flush=True)
    if pre == 0:
        stale.append((group, title))
    if post != 0:
        bad.append((group, title))
        print("     check said:", pout.strip()[-400:])
        for o in outs[-3:]:
            print("     " + o.strip()[-500:].replace("\n", "\n     "))

if wanted("challenges", "challenges"):
    for c in yaml.safe_load(open(os.path.join(COURSE, "challenges.yaml"), encoding="utf-8"))["challenges"]:
        if a.only and not any(o in ("challenges", c["id"], c["module"]) for o in a.only):
            continue
        lab = c["lab"]
        rc, out, t = run(lab, c["setup"], 300)
        if rc:
            print(f"FAIL challenge  {c['id']} setup failed\n     {out.strip()[-500:]}"); bad.append(("challenges", c["id"])); continue
        rc1, out1, _ = run(lab, c["check"], 120)
        rc2, out2, _ = run(lab, c["solve"], 300)
        rc3, out3, _ = run(lab, c["check"], 120)
        ok = rc1 != 0 and rc2 == 0 and rc3 == 0
        print(f"{'OK' if ok else 'FAIL':4} challenge  {c['id']}", flush=True)
        if not ok:
            bad.append(("challenges", c["id"]))
            if rc1 == 0: print("     check passed while still broken")
            if rc2: print("     solve:", out2.strip()[-500:])
            if rc3: print("     check after solve:", out3.strip()[-500:])

print(f"\n{len(bad)} failing" + "".join(f"\n  {g}: {t}" for g, t in bad))
if stale:
    print(f"{len(stale)} passed before solving (fine if an earlier step already did it):" + "".join(f"\n  {g}: {t}" for g, t in stale))
sys.exit(1 if bad else 0)
