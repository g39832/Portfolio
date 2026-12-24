#!/usr/bin/env python3
"""Checks for the Python lab's missions: check.py <name>, run from the lab's home folder.

Exits 0 when the work is right; otherwise prints what's wrong and exits 1. Scripts are tried on changed
data too (in a scratch copy of the lab), so printing the answer by hand doesn't pass.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

import yaml

HOME = os.getcwd()
FAKE_API = os.path.join(os.path.dirname(os.path.abspath(__file__)), "files", "api", "fakeapi.py")
PORT, CLOSED = 8196, 8197
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"


class Wrong(Exception):
    pass


def need(ok, why):
    if not ok:
        raise Wrong(why)


def py(script, *args, home=HOME, stdin="", timeout=20):
    need(os.path.exists(os.path.join(home, script)), f"There's no ~/{script} yet.")
    try:
        return subprocess.run(["python3", script, *args], cwd=home, env=dict(os.environ, HOME=home),
                              input=stdin, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise Wrong(f"{script} was still running after {timeout} seconds.")


def works(r, script):
    need(r.returncode == 0, f"{script} exited with code {r.returncode}:\n{r.stderr.strip()[-400:]}")
    return r.stdout.strip()


def same(got, want, script):
    need(got == want, f"{script} printed:\n{got[:300]}\nExpected:\n{want}")


class Scratch:
    """A copy of scripts/ and data/ in a temporary home, to change the data in."""
    def __enter__(self):
        self.dir = tempfile.mkdtemp(prefix=".check-", dir=HOME)
        for d in ("scripts", "data"):
            shutil.copytree(os.path.join(HOME, d), os.path.join(self.dir, d))
        os.mkdir(os.path.join(self.dir, "answers"))
        return self.dir

    def __exit__(self, *exc):
        shutil.rmtree(self.dir, ignore_errors=True)


class Server:
    """Runs a Python web service on PORT while the block runs."""
    def __init__(self, script):
        self.script = script

    def __enter__(self):
        subprocess.run(["fuser", "-k", f"{PORT}/tcp"], capture_output=True)
        self.p = subprocess.Popen(["python3", self.script], cwd=HOME, env=dict(os.environ, PORT=str(PORT)),
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                get("/")
                return self
            except urllib.error.HTTPError:
                return self
            except OSError:
                time.sleep(0.1)
        self.p.kill()
        raise Wrong(f"{os.path.basename(self.script)} isn't answering on the port in $PORT.")

    def __exit__(self, *exc):
        self.p.kill()
        self.p.wait()


def get(path):
    with urllib.request.urlopen(f"http://localhost:{PORT}{path}", timeout=5) as r:
        return r.status, r.read().decode()


# ---------- the checks ----------

def server():
    same(works(py("scripts/server.py"), "server.py"), "pi5 has 8 GB of RAM", "server.py")
    text = open("scripts/server.py").read()
    need("name" in text and "ram_gb" in text and "{" in text, "Use the variables name and ram_gb inside an f-string.")


def uptime():
    same(works(py("scripts/uptime.py"), "uptime.py"), "Up for 120 hours", "uptime.py")
    need("24" in open("scripts/uptime.py").read(), "Work the hours out with * 24 instead of typing 120.")


def down():
    same(works(py("scripts/down.py"), "down.py"), "blog\nbackup", "down.py")
    with Scratch() as home:
        p = os.path.join(home, "scripts/down.py")
        text = open(p).read()
        open(p, "w").write(text.replace('"web", "up": True', '"web", "up": False'))
        same(works(py("scripts/down.py", home=home), "down.py"), "web\nblog\nbackup", "down.py, with web down too,")


def ports():
    code = ("import ports\nf = ports.is_valid_port\n"
            "print([bool(f(n)) for n in (1, 443, 65535, 0, -5, 65536)])")
    need(os.path.exists("scripts/ports.py"), "There's no ~/scripts/ports.py yet.")
    r = subprocess.run(["python3", "-c", code], cwd="scripts", capture_output=True, text=True, timeout=20)
    same(works(r, "ports.py"), "[True, True, True, False, False, False]", "Importing ports.py and trying 1, 443, 65535, 0, -5, 65536")


def codes():
    same(works(py("scripts/codes.py"), "codes.py"), "200 11\n403 1\n404 6\n500 1\n502 1", "codes.py")
    with Scratch() as home:
        with open(os.path.join(home, "data/access.log"), "a") as f:
            f.write("203.0.113.4 GET /new 301 1\n")
        same(works(py("scripts/codes.py", home=home), "codes.py"), "200 11\n301 1\n403 1\n404 6\n500 1\n502 1", "codes.py, on a log with one more line,")


def slowest():
    same(works(py("scripts/slowest.py"), "slowest.py"), "/contact 2140", "slowest.py")
    with Scratch() as home:
        with open(os.path.join(home, "data/access.log"), "a") as f:
            f.write("203.0.113.4 GET /huge 200 10000\n")
        same(works(py("scripts/slowest.py", home=home), "slowest.py"), "/huge 10000", "slowest.py, on a log with a 10000 ms request (are you comparing text or numbers?),")


def readport():
    with tempfile.TemporaryDirectory() as t:
        good, bad = os.path.join(t, "good.json"), os.path.join(t, "bad.json")
        open(good, "w").write('{"port": 8123}')
        open(bad, "w").write("{port: ")
        same(works(py("scripts/readport.py", good), "readport.py"), "8123", "readport.py")
        for path, want, what in ((os.path.join(t, "none.json"), 2, "a missing file"), (bad, 3, "broken JSON")):
            r = py("scripts/readport.py", path)
            need(r.returncode == want, f"With {what}, it should exit {want}. It exited {r.returncode}.")
            need(r.stderr.strip(), f"With {what}, print a message to stderr.")
            need("Traceback" not in r.stderr, f"With {what}, it still shows a traceback. Catch the exception.")


def public():
    def answer(home):
        p = os.path.join(home, "answers/public.json")
        need(os.path.exists(p), "public.py didn't write answers/public.json.")
        try:
            return json.load(open(p))
        except ValueError:
            raise Wrong("answers/public.json isn't valid JSON. Write it with json.dump.")
    works(py("scripts/public.py"), "public.py")
    need(answer(HOME) == ["blog", "ledger", "web"], f"answers/public.json holds {answer(HOME)}. Expected the public names, sorted.")
    with Scratch() as home:
        p = os.path.join(home, "data/services.json")
        d = json.load(open(p))
        d["services"].append({"name": "api", "node": "pi5", "port": 1, "public": True})
        json.dump(d, open(p, "w"))
        works(py("scripts/public.py", home=home), "public.py")
        need(answer(home) == ["api", "blog", "ledger", "web"], "With one more public service in the data, the answer didn't change.")


def bump():
    with Scratch() as home:
        shutil.copy(os.path.join(os.path.dirname(FAKE_API), "../data/app.yaml"), os.path.join(home, "data/app.yaml"))
        works(py("scripts/bump.py", "9.8.7", home=home), "bump.py")
        try:
            d = yaml.safe_load(open(os.path.join(home, "data/app.yaml")))
            image = d["spec"]["template"]["spec"]["containers"][0]["image"]
        except (yaml.YAMLError, KeyError, TypeError, IndexError):
            raise Wrong("After bump.py, data/app.yaml isn't a whole Deployment any more.")
        need(image == "ghcr.io/example/demo:9.8.7", f"After `bump.py 9.8.7` the image is {image}.")
        need(d["metadata"]["name"] == "demo" and d["spec"]["replicas"] == 1, "Something other than the image changed.")


def diskcheck():
    s = "scripts/diskcheck.py"
    h = py(s, "--help")
    need(h.returncode == 0 and "--warn" in h.stdout, "--help should list a --warn option (argparse writes it for you).")
    need("%" in works(py(s, "/", "--warn", "101"), "diskcheck.py / --warn 101"), "Print how full the disk is, with a % sign.")
    need(py(s, "/", "--warn", "0").returncode == 1, "With --warn 0 any disk is too full, so it should exit 1.")
    need(py(s, "--warn", "lots").returncode == 2, "--warn lots should be refused: use type=int.")


def step():
    s = "scripts/step.py"
    r = py(s, "echo", "hi there")
    need(r.returncode == 0 and "hi there" in r.stdout and "OK" in r.stdout, "`step.py echo 'hi there'` should show the command's output, then OK, and exit 0.")
    r = py(s, "bash", "-c", "exit 7")
    need(r.returncode == 7 and "FAILED (7)" in r.stdout, f"A command that exits 7 should print FAILED (7) and exit 7. It exited {r.returncode} and printed {r.stdout.strip()!r}.")


def health():
    s, up, no = "scripts/health.py", f"http://localhost:{PORT}/health", f"http://localhost:{CLOSED}/"
    subprocess.run(["fuser", "-k", f"{CLOSED}/tcp"], capture_output=True)
    with Server(FAKE_API):
        r = py(s, up)
        need(r.returncode == 0 and f"{up} up" in r.stdout, f"With a working address it should print `{up} up` and exit 0. It printed:\n{r.stdout}{r.stderr[-300:]}")
        r = py(s, no, up)
        need(f"{no} DOWN" in r.stdout and f"{up} up" in r.stdout, "One dead address shouldn't stop it checking the next. It printed:\n" + r.stdout + r.stderr[-300:])
        need(r.returncode == 1, "It should exit 1 when any address is down.")
        r = py(s, f"http://localhost:{PORT}/slow", timeout=15)
        need("DOWN" in r.stdout and r.returncode == 1, "An address that never answers should count as DOWN.")


def retry():
    with Server(FAKE_API):
        r = py("scripts/retry.py", f"http://localhost:{PORT}/flaky")
        need(r.returncode == 0 and '"ok"' in r.stdout, f"/flaky works on the third call. retry.py exited {r.returncode} and printed:\n{r.stdout}{r.stderr[-300:]}")
        r = py("scripts/retry.py", f"http://localhost:{PORT}/nope", timeout=40)
        need(r.returncode != 0, "When every try fails, it must exit with an error, not 0.")


def project():
    need(os.path.exists("project/.venv/bin/python"), "There's no virtual environment at ~/project/.venv yet.")
    r = subprocess.run(["project/.venv/bin/python", "-c", "import tabulate, sys; print(tabulate.__file__)"], capture_output=True, text=True, timeout=20)
    need(r.returncode == 0 and "/.venv/" in r.stdout, "tabulate isn't installed inside ~/project/.venv.")
    need(os.path.exists("project/requirements.txt"), "There's no ~/project/requirements.txt yet.")
    need(any(l.lower().startswith("tabulate==") for l in open("project/requirements.txt")), "requirements.txt should pin tabulate to an exact version with ==.")


def versions():
    need(os.path.exists("versions/test_versions.py"), "There's no ~/versions/test_versions.py yet.")
    r = subprocess.run(["pytest", "-q", "-p", "no:cacheprovider", "versions"], capture_output=True, text=True, timeout=60)
    need(r.returncode == 0, "pytest isn't green yet:\n" + r.stdout[-500:])
    code = "from versions import newest; print(newest(['1.9.7', '1.10.0', '1.2.30']), newest(['9.0.0', '10.0.0']))"
    r = subprocess.run(["python3", "-c", code], cwd="versions", capture_output=True, text=True, timeout=20)
    same(works(r, "versions.py"), "1.10.0 10.0.0", "newest(), on two lists,")
    with tempfile.TemporaryDirectory() as t:        # your tests must catch the old bug
        shutil.copy("versions/test_versions.py", t)
        shutil.copy(os.path.join(os.path.dirname(FAKE_API), "../versions/versions.py"), t)
        r = subprocess.run(["pytest", "-q", "-p", "no:cacheprovider", t], capture_output=True, text=True, timeout=60)
        need(r.returncode == 1, "Your tests also pass on the old, buggy newest(). Add one that would have caught it.")


def service():
    with Server(os.path.join(HOME, "scripts/service.py")):
        need(get("/healthz") == (200, "ok\n") or get("/healthz")[1].strip() == "ok", "/healthz should answer 200 with ok.")

        def count():
            for line in get("/metrics")[1].splitlines():
                if line.startswith("app_requests_total "):
                    return float(line.split()[1])
            raise Wrong("/metrics has no line that starts with `app_requests_total `.")
        a = count()
        get("/healthz")
        need(count() > a, "app_requests_total should go up with every request.")
        try:
            get("/nope")
            raise Wrong("/nope should answer 404.")
        except urllib.error.HTTPError as e:
            need(e.code == 404, f"/nope should answer 404, not {e.code}.")


def pods_with(more):
    d = json.load(open(os.path.join(os.path.dirname(FAKE_API), "../data/pods.json")))
    d["items"] += more
    return json.dumps(d)


def extra(name, image, restarts):
    return {"metadata": {"namespace": "x", "name": name}, "spec": {"containers": [{"name": "a", "image": image}]},
            "status": {"phase": "Running", "containerStatuses": [{"name": "a", "restartCount": restarts}]}}


def restarts():
    s = "scripts/restarts.py"
    same(works(py(s, stdin=pods_with([])), "restarts.py"), "9 media/jellyfin-0\n1 ledger/ledger-1", "restarts.py")
    same(works(py(s, stdin=pods_with([extra("loop", "a:1", 40)])), "restarts.py"),
         "40 x/loop\n9 media/jellyfin-0\n1 ledger/ledger-1", "restarts.py, with a pod that restarted 40 times,")


def unpinned():
    s = "scripts/unpinned.py"
    r = py(s, stdin=pods_with([]))
    same(r.stdout.strip(), "jellyfin/jellyfin:latest\nlocalhost:5000/logger", "unpinned.py")
    need(r.returncode == 1, "It should exit 1 when it finds any, so a pipeline can stop.")
    r = py(s, stdin=json.dumps({"items": [extra("fine", "localhost:5000/app:1.2", 0)]}))
    need(r.returncode == 0 and not r.stdout.strip(), "With only pinned images it should print nothing and exit 0.")


CHECKS = {f.__name__: f for f in (server, uptime, down, ports, codes, slowest, readport, public, bump, diskcheck, step,
                                  health, retry, project, versions, service, restarts, unpinned)}

if __name__ == "__main__":
    try:
        CHECKS[sys.argv[1]]()
    except Wrong as e:
        print(e)
        sys.exit(1)
