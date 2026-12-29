#!/usr/bin/env python3
"""topup.py <lab>: put back any of a lab's starting files that are missing, without touching yours.

A lab is seeded once, the first time it opens. Lessons added later can need files a newer seed.sh
makes, and files get deleted while practising. This runs the lab's seed.sh in a scratch home, then
copies over only what the real home doesn't have:
  - a missing file or folder is copied whole
  - a folder you already have is filled in, one level at a time
  - a Git repo you already have is left alone (mixing two histories would break it)
  - some things only work as a set (a restic repo and its password): all of them or none
prep.sh runs it when seed.sh changes; `refill` in a terminal runs it any time.
"""
import os, shutil, subprocess, sys, tempfile

LABS = "linux bash python sql git k8s net containers docker security backups ci iac projects pi campus".split()
# Copied only together, and only when none of them is there (a repo made with another password is useless).
BUNDLES = {"backups": [{".restic-pass", "old-backups", ".lost.sha"}]}

lab = sys.argv[1] if len(sys.argv) > 1 else ""
if lab not in LABS:
    sys.exit(f"topup: unknown lab {lab!r}")
SB = os.environ.get("SANDBOX", "/opt/sandbox")
home = os.path.realpath(os.environ.get("TOPUP_HOME") or f"/work/{lab}")
if not home.startswith("/work/") or home.count("/") < 2:
    sys.exit(f"topup: refusing to fill {home!r}")
os.makedirs(home, exist_ok=True)

# Scratch home on the same volume, so the Docker engine and file modes behave the same.
scratch = tempfile.mkdtemp(prefix=".seed-", dir="/work")
added = []
try:
    env = dict(os.environ, HOME=scratch, LAB=lab, SEED_TOPUP="1")
    r = subprocess.run([os.path.join(SB, "envs", lab, "seed.sh")], cwd=scratch, env=env,
                       capture_output=True, text=True, timeout=300)
    if r.returncode:
        print(f"topup: {lab} seed.sh failed, nothing copied:\n{(r.stdout + r.stderr)[-500:]}", file=sys.stderr)
        sys.exit(1)

    skip = set()
    for bundle in BUNDLES.get(lab, []):
        if any(os.path.lexists(os.path.join(home, n)) for n in bundle):
            skip |= bundle

    def fill(src, dst, rel=""):
        for name in sorted(os.listdir(src)):
            r_ = os.path.join(rel, name)
            if not rel and name in skip:
                continue
            s, d = os.path.join(src, name), os.path.join(dst, name)
            if not os.path.lexists(d):
                if os.path.isdir(s) and not os.path.islink(s):
                    shutil.copytree(s, d, symlinks=True)
                else:
                    shutil.copy2(s, d, follow_symlinks=False)
                added.append(r_ + ("/" if os.path.isdir(s) else ""))
            elif (os.path.isdir(s) and not os.path.islink(s) and os.path.isdir(d) and not os.path.islink(d)
                  and not os.path.exists(os.path.join(s, ".git")) and not os.path.exists(os.path.join(d, ".git"))):
                fill(s, d, r_)

    fill(scratch, home)
finally:
    if scratch.startswith("/work/.seed-") and len(scratch) > len("/work/.seed-"):
        shutil.rmtree(scratch, ignore_errors=True)

if sys.stdout.isatty() or "-v" in sys.argv:
    print(f"Put back {len(added)} missing item(s): " + ", ".join(added) if added else "Nothing was missing: every starting file is there.")
