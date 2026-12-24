#!/usr/bin/env python3
"""Checks for the Projects: check.py <name>, run from the lab's home folder.

Exits 0 when the goal is met; otherwise says what's missing and exits 1. They try the result (run the image,
stop the database, ask GitHub and the cluster) instead of looking for one particular way to write it.
Everything must fit in the course's 90 seconds.
"""
import glob
import json
import os
import re
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request

import yaml

REPO = os.path.abspath("checker")
IMAGE = "checker:1"
TARGET = "nginx:1.29-alpine"
GITHUB = os.environ.get("CHECK_GITHUB", "https://api.github.com")       # both can be replaced in tests
GHCR = os.environ.get("CHECK_GHCR", "https://ghcr.io")
PROM = os.environ.get("CHECK_PROM", "http://monitoring-kube-prometheus-prometheus.monitoring.svc:9090")


class Wrong(Exception):
    pass


def need(ok, why):
    if not ok:
        raise Wrong(why)


def sh(*cmd, stdin=None, timeout=60, cwd=None):
    try:
        return subprocess.run(cmd, input=stdin, capture_output=True, text=True, timeout=timeout, cwd=cwd or (REPO if os.path.isdir(REPO) else None))
    except subprocess.TimeoutExpired:
        raise Wrong(f"This took longer than {timeout} seconds: {' '.join(cmd)[:120]}")


def out(*cmd, **kw):
    return sh(*cmd, **kw).stdout.strip()


def tracked():
    return out("git", "ls-files").splitlines()


def read(path):
    with open(os.path.join(REPO, path), encoding="utf-8") as f:
        return f.read()


# ------------------------------------------------------------------ 1: the container
def repo():
    need(os.path.isdir(REPO), "The folder ~/checker is gone.")
    need(out("git", "rev-parse", "--show-toplevel") == os.path.realpath(REPO), "~/checker isn't a git repo of its own yet.")
    need(sh("git", "rev-parse", "HEAD").returncode == 0, "There's no commit yet.")
    files = tracked()
    need("checker.py" in files, "checker.py isn't committed.")
    need(".env" not in files, ".env is in git. Take it out with git rm --cached .env, and ignore it.")
    need(sh("git", "check-ignore", "-q", ".env").returncode == 0, "git doesn't ignore .env yet, so the next git add . would include it.")
    need(not out("git", "log", "--all", "--format=%h", "--", ".env"), ".env is in an older commit. Once this is on GitHub, everybody can read it there. Easiest now, before you push: delete the .git folder and start the repo again.")


def have_image():
    need(sh("docker", "image", "inspect", IMAGE).returncode == 0, f"There's no image called {IMAGE} yet.")


def image():
    have_image()
    net = f"check-{os.getpid()}"
    sh("docker", "network", "create", net)
    try:
        r = sh("docker", "run", "-d", "--rm", "--name", net, "--network", net, "--network-alias", "target", TARGET)
        need(r.returncode == 0, "Couldn't start a website to test against: " + r.stderr[-200:])
        time.sleep(1.5)

        def run(services):
            return sh("docker", "run", "--rm", "--network", net, "-e", "SERVICES=" + services, IMAGE, timeout=25)
        r = run("site=http://target/")
        need(r.returncode == 0 and re.search(r"site\s+up", r.stdout), f"With one service that's up, it should say so and exit 0. It exited {r.returncode} and printed:\n{(r.stdout + r.stderr)[-400:]}")
        r = run("site=http://target/ gone=http://target:81/")
        need(r.returncode == 1 and re.search(r"gone\s+DOWN", r.stdout), f"With one service down it should exit 1. It exited {r.returncode} and printed:\n{(r.stdout + r.stderr)[-400:]}")
    finally:
        sh("docker", "rm", "-f", net)
        sh("docker", "network", "rm", net)


def lean():
    have_image()
    need(os.path.exists(REPO + "/Dockerfile"), "There's no ~/checker/Dockerfile.")
    stages = set()
    for ref, name in re.findall(r"^\s*FROM\s+(?:--\S+\s+)*(\S+)(?:\s+AS\s+(\S+))?", read("Dockerfile"), re.I | re.M):
        need(ref in stages or ref == "scratch" or "@" in ref or (":" in ref.split("/")[-1] and not ref.endswith(":latest")), f"FROM {ref}: say which version, or next month's build is a different one.")
        stages.add(name)
    user = out("docker", "image", "inspect", "-f", "{{.Config.User}}", IMAGE)
    need(user and user.split(":")[0] not in ("root", "0"), "The image still runs as root.")
    cid = out("docker", "create", IMAGE)
    size, bad = 0, []
    try:
        p = subprocess.Popen(["docker", "export", cid], stdout=subprocess.PIPE)
        with tarfile.open(fileobj=p.stdout, mode="r|") as tar:
            for m in tar:
                size += m.size
                if {".env", ".git"} & set(m.name.split("/")):
                    bad.append("/" + m.name)
        p.wait()
    finally:
        sh("docker", "rm", "-f", cid)
    need(not bad, f"{''.join(bad[:1])} is inside the image. Anyone who gets the image can read it.")
    need(size < 200e6, f"The image holds {size / 1e6:.0f} MB. Under 200 is easy with a smaller base image.")


def stops():
    have_image()
    name = f"check-{os.getpid()}"
    try:
        sh("docker", "run", "-d", "--name", name, "-e", "SERVICES=x=http://127.0.0.1:1/", "-e", "EVERY=2", IMAGE)
        time.sleep(4)
        need(out("docker", "inspect", "-f", "{{.State.Running}}", name) == "true", "With EVERY=2 it should keep running, but it stopped:\n" + sh("docker", "logs", name).stderr[-300:])
        t = time.monotonic()
        sh("docker", "stop", name)
        took = time.monotonic() - t
        need(took < 5 and out("docker", "inspect", "-f", "{{.State.ExitCode}}", name) != "137", f"docker stop took {took:.0f} seconds, because the program ignored the signal and had to be killed.")
    finally:
        sh("docker", "rm", "-f", name)


# ------------------------------------------------------------------ 2: the database
def compose():
    r = sh("docker", "compose", "config", "--format", "json")
    need(r.returncode == 0, "docker compose can't read your file:\n" + r.stderr.strip()[-300:])
    c = json.loads(r.stdout)
    for s in ("db", "checker"):
        need(s in c["services"], f"There's no service called {s} in the Compose file.")
    return c


def cid(service):
    i = out("docker", "compose", "ps", "-q", service)
    need(i, f"The service {service} isn't running.")
    return i


def psql(sql, db=None):
    pick = db or '"${POSTGRES_DB:-${POSTGRES_USER:-postgres}}"'
    return sh("docker", "exec", "-i", cid("db"), "sh", "-c", f'psql -v ON_ERROR_STOP=1 -qtA -U "${{POSTGRES_USER:-postgres}}" -d {pick}', stdin=sql)


def rows():
    r = psql("SELECT count(*) FROM checks")
    need(r.returncode == 0, "Asking the database for the table checks gave:\n" + r.stderr.strip()[-250:])
    return int(r.stdout)


def grows(seconds):
    start, end = rows(), time.monotonic() + seconds
    while time.monotonic() < end:
        time.sleep(1.5)
        if rows() > start:
            return True
    return False


def stack():
    compose()
    cid("checker")
    r = psql("SELECT service, up::boolean, ms::int, at::timestamptz FROM checks LIMIT 1")
    need(r.returncode == 0, "The table checks should have the columns service, up, ms and at. The database says:\n" + r.stderr.strip()[-250:])
    need(grows(35), "The table checks got no new rows in 35 seconds. Is EVERY set to 10 or less? What does docker compose logs checker say?")


def ready():
    db_up = time.monotonic() + 30
    while psql("SELECT 1").returncode and time.monotonic() < db_up:
        time.sleep(1)


def remembers():
    c = compose()
    need(not c["services"]["db"].get("ports"), "The database is published on a port. Only the checker needs it, and it can reach db without that.")
    need((c["services"]["db"].get("healthcheck") or {}).get("test"), "db has no healthcheck, so nothing can tell when it's ready.")
    dep = c["services"]["checker"].get("depends_on") or {}
    need(dep.get("db", {}).get("condition") == "service_healthy", "checker should wait until db is healthy, not just started.")
    pw = out("docker", "exec", cid("db"), "printenv", "POSTGRES_PASSWORD")
    need(len(pw) >= 8, "The database password is missing or shorter than 8 characters.")
    names = {"compose.yaml", "compose.yml", "docker-compose.yml", "docker-compose.yaml"}
    need(names & set(tracked()), "Your Compose file isn't in git yet.")
    need(sh("git", "grep", "-qF", "-e", pw).returncode != 0, "The database password is in a file that's in git.")
    before = rows()
    need(before > 0, "There are no rows to remember yet. Give it a moment.")
    sh("docker", "compose", "rm", "-sf", "db")
    r = sh("docker", "compose", "up", "-d", "db")
    need(r.returncode == 0, "Starting db again failed:\n" + r.stderr[-300:])
    ready()
    r = psql("SELECT count(*) FROM checks")
    need(r.returncode == 0 and int(r.stdout) >= before, f"There were {before} rows. After replacing the db container they were gone.")


def outage():
    compose()
    me = cid("checker")
    stat = lambda: out("docker", "inspect", "-f", "{{.State.Running}} {{.State.StartedAt}}", me)  # noqa: E731
    was = stat()
    rows()
    try:
        sh("docker", "compose", "stop", "db")
        time.sleep(15)
        now = stat()
    finally:
        sh("docker", "compose", "start", "db")
    need(now == was, "With the database away for 15 seconds, the checker stopped or restarted. It should complain in its log and carry on.")
    ready()
    need(grows(30), "The database is back, but the checker hasn't saved anything for 30 seconds.")


def report():
    need(os.path.exists(REPO + "/report.sql"), "There's no ~/checker/report.sql yet.")
    psql("DROP DATABASE IF EXISTS checking")
    psql("CREATE DATABASE checking")
    try:
        psql("CREATE TABLE checks (service TEXT, up BOOLEAN, ms INTEGER, at TIMESTAMPTZ DEFAULT now());"
             "INSERT INTO checks SELECT 'web', n <> 1, 5, now() - n * interval '1 minute' FROM generate_series(1, 8) n;"
             "INSERT INTO checks SELECT 'blog', true, 5, now() - n * interval '1 minute' FROM generate_series(1, 5) n;"
             "INSERT INTO checks SELECT 'api', n > 2, 5, now() - n * interval '1 minute' FROM generate_series(1, 3) n;"
             "INSERT INTO checks SELECT 'web', false, 5, now() - interval '30 hours' FROM generate_series(1, 50) n;", db="checking")
        r = psql(read("report.sql"), db="checking")
        need(r.returncode == 0, "The database didn't accept report.sql:\n" + r.stderr.strip()[-250:])
        need(r.stdout.split() == ["api|33.3", "web|87.5", "blog|100.0"], f"With my test data it printed:\n{r.stdout.strip()[:300]}\nExpected:\napi|33.3\nweb|87.5\nblog|100.0")
    finally:
        psql("DROP DATABASE IF EXISTS checking")


# ------------------------------------------------------------------ 3: GitHub
def get(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": "practice-lab", **(headers or {})})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)


def slug():
    url = out("git", "remote", "get-url", "origin")
    m = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    need(m, "~/checker has no remote called origin on GitHub yet.")
    return f"{m[1]}/{m[2]}"


def api(path):
    try:
        return get(f"{GITHUB}/repos/{slug()}{path}")
    except urllib.error.HTTPError as e:
        need(e.code != 404, f"GitHub shows no public repo {slug()}. This check, like anyone you apply to, can only see it if it's public.")
        need(e.code not in (403, 429), "GitHub wants us to slow down. Try again in a few minutes.")
        raise Wrong(f"GitHub answered {e.code}.")
    except (urllib.error.URLError, OSError) as e:
        raise Wrong(f"Couldn't reach GitHub: {e}")


def workflow():
    files = [f for f in tracked() if re.match(r"\.github/workflows/.+\.ya?ml$", f)]
    need(files, "There's no workflow in .github/workflows in git yet.")
    r = sh("actionlint", *files)
    need(r.returncode == 0, "actionlint found a mistake:\n" + r.stdout.strip()[:500])
    text = "\n".join(re.sub(r"(^|\s)#.*", "", read(f)) for f in files)
    on = {}
    for f in files:
        d = yaml.safe_load(read(f))
        o = d.get("on", d.get(True))            # YAML 1.1 reads the word on as true
        on.update(o if isinstance(o, dict) else dict.fromkeys([o] if isinstance(o, str) else o))
    need("pull_request" in on and "push" in on, "It should run for pull requests as well as for a push.")
    need(re.search(r"\b(unittest|pytest)\b", text), "I don't see the tests being run.")
    need("arm64" in text and "amd64" in text, "Your cluster has two kinds of machines, amd64 (mini PC) and arm64 (the Pis). Build the image for both.")
    need("GITHUB_TOKEN" in text or "github.token" in text, "Log in to ghcr.io with the token GitHub gives every run (GITHUB_TOKEN), so there's no password to keep.")


def newest():
    branch = api("")["default_branch"]
    runs = [r for r in api(f"/actions/runs?branch={urllib.parse.quote(branch)}&event=push&status=completed&per_page=10")["workflow_runs"]]
    need(runs, f"No finished run on {branch} yet. Push, and look at the Actions tab.")
    return branch, runs[0]


def green():
    branch, run = newest()
    need(run["conclusion"] == "success", f"The newest run on {branch} ended with: {run['conclusion']}. Its log is at {run['html_url']}")


def registry():
    green()
    _, run = newest()
    name, sha = slug().lower(), run["head_sha"]
    try:
        token = get(f"{GHCR}/token?scope=repository:{name}:pull")["token"]
        head = {"Authorization": "Bearer " + token}
        tags = get(f"{GHCR}/v2/{name}/tags/list?n=1000", head)["tags"] or []
        mine = [t for t in tags if len(t.split("-")[-1]) >= 7 and sha.startswith(t.split("-")[-1])]
        need(mine, f"ghcr.io/{name} exists, but no tag names the newest commit, {sha[:7]}. Tag the image with the commit, so you always know what's running.")
        m = get(f"{GHCR}/v2/{name}/manifests/{mine[0]}", {**head, "Accept": "application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json"})
    except (urllib.error.URLError, OSError, KeyError) as e:
        raise Wrong(f"Can't read ghcr.io/{name} without a password ({e}). Is the package there, with that name, and is it public? A new package starts out private: change it in the package's settings on GitHub.")
    arch = {x.get("platform", {}).get("architecture") for x in m.get("manifests", [])}
    need({"amd64", "arm64"} <= arch, "The image isn't built for both amd64 and arm64.")


def pull_request():
    need(any(p.get("merged_at") for p in api("/pulls?state=closed&per_page=30")), "There's no merged pull request yet.")
    need(api("/actions/runs?event=pull_request&status=failure&per_page=1")["total_count"] > 0, "No pull request has failed its tests yet. Break a test on purpose, once, and watch what GitHub does.")


# ------------------------------------------------------------------ 4: the cluster
def kube(*args, **kw):
    r = sh("kubectl", "-n", "playground", *args, **kw)
    need(r.returncode == 0, "kubectl says: " + r.stderr.strip()[-250:])
    return r.stdout


def deployment():
    d = json.loads(kube("get", "deployment", "checker", "-o", "json"))
    need(d["status"].get("availableReplicas"), "The Deployment checker has no pod that's ready. kubectl describe and kubectl logs know why.")
    return d


def cluster():
    c = deployment()["spec"]["template"]["spec"]["containers"][0]
    ref = c["image"]
    need(ref.startswith("ghcr.io/"), f"It runs {ref}. Run the image that GitHub built for you, from ghcr.io.")
    need("@" in ref or (":" in ref.split("/")[-1] and not ref.endswith(":latest")), f"{ref} doesn't say which version. Use the tag with the commit.")
    pods = kube("get", "pods", "-l", "app=checker-db", "-o", "name").split()
    need(pods, "There's no pod with the label app=checker-db.")
    n = kube("exec", pods[0], "--", "sh", "-c", 'psql -tA -U "${POSTGRES_USER:-postgres}" -d "${POSTGRES_DB:-postgres}" -c "SELECT count(*) FROM checks WHERE at > now() - interval \'5 minutes\'"').strip()
    need(int(n) > 0, "The database in the cluster got no new checks in the last 5 minutes. What do the checker's logs say?")


def neighbour():
    spec = deployment()["spec"]["template"]["spec"]
    c = spec["containers"][0]
    sec = {**(spec.get("securityContext") or {}), **(c.get("securityContext") or {})}
    need((c.get("resources") or {}).get("limits", {}).get("memory"), "The checker has no memory limit, so a leak could take the whole machine down.")
    need((c.get("resources") or {}).get("requests"), "The checker has no resource requests, so the scheduler has to guess where it fits.")
    need(c.get("livenessProbe"), "There's no livenessProbe, so a checker that hangs stays that way.")
    need(sec.get("runAsNonRoot") is True, "Set runAsNonRoot: true, so the cluster refuses an image that runs as root.")
    need(sec.get("allowPrivilegeEscalation") is False, "Set allowPrivilegeEscalation: false on the container.")
    for e in c.get("env") or []:
        need(not re.search(r"://[^:/@]+:(?!\$\()[^@]+@", e.get("value") or ""), f"The value of {e['name']} has a password in it. Get it from a Secret.")
    text = json.dumps(spec)
    need("secretKeyRef" in text or "secretRef" in text or '"secret"' in text, "The database password should come from a Secret.")
    pods = json.loads(kube("get", "pods", "-l", "app=checker-db", "-o", "json"))["items"]
    need(pods and any(v.get("persistentVolumeClaim") for v in pods[0]["spec"]["volumes"]), "The database has no PersistentVolumeClaim, so its data is gone when the pod is.")
    files = [f for f in tracked() if f.startswith("k8s/")]
    need(files, "The manifests should be in ~/checker/k8s, in git.")
    need(not any(re.search(r"^kind:\s*[\"']?Secret\b", read(f), re.M) for f in files), "There's a Secret in the k8s folder in git. Base64 isn't encryption: make the Secret by hand, or seal it.")


def rollback():
    d = deployment()
    rev = int(d["metadata"]["annotations"].get("deployment.kubernetes.io/revision", "0"))
    need(rev >= 3, f"This Deployment is at revision {rev}. A good version, a bad one, and the way back make at least 3.")
    need(d["status"].get("updatedReplicas") == d["status"].get("replicas") and not d["status"].get("unavailableReplicas"), "The rollout isn't finished. Is the bad version still trying to start?")


# ------------------------------------------------------------------ 5: seeing it
def prom(path, **q):
    try:
        return get(f"{PROM}/api/v1/{path}?{urllib.parse.urlencode(q)}")["data"]
    except (urllib.error.URLError, OSError) as e:
        raise Wrong(f"Couldn't ask Prometheus: {e}")


def metrics():
    need(prom("query", query='checker_up{namespace="playground"}')["result"], "Prometheus has no checker_up from the playground yet. After you add the PodMonitor it takes a minute or two. Does /metrics work when you ask the pod yourself?")


def my_alerts():
    return [r for g in prom("rules", type="alert")["groups"] for r in g["rules"] if "checker_up" in r["query"]]


def alert():
    found = my_alerts()
    need(found, "Prometheus has no alert that uses checker_up yet. A new PrometheusRule takes about a minute.")
    need(any(r["duration"] >= 60 for r in found), "Give it a for: of at least 1m. One slow answer shouldn't wake anybody.")
    need(any(r["duration"] >= 60 and any(k in r["annotations"] for k in ("summary", "description")) for r in found), "Add a summary that says which service is down. That's the text you'll read at 3 in the morning.")


def fired():
    for r in my_alerts():
        if prom("query", query=f'max_over_time(ALERTS{{alertname="{r["name"]}",alertstate="firing"}}[3d])')["result"]:
            return
    raise Wrong("Your alert hasn't fired in the last 3 days. Give the checker something that's down, and wait.")


def dashboard():
    files = [f for f in tracked() if f.startswith("grafana/") and f.endswith(".json")]
    need(files, "There's no dashboard in ~/checker/grafana/ in git.")
    for f in files:
        try:
            d = json.loads(read(f))
        except ValueError as e:
            raise Wrong(f"{f} isn't valid JSON: {e}")
        if "checker_up" in json.dumps(d.get("panels") or d.get("spec") or d.get("dashboard") or ""):
            return
    raise Wrong("None of the dashboards in grafana/ has a panel that shows checker_up.")


def readme():
    need("README.md" in tracked(), "There's no README.md in git yet.")
    text = read("README.md")
    words = len(re.sub(r"```.*?```", "", text, flags=re.S).split())
    need(words >= 150, f"The README has {words} words. Somebody who has never seen this needs a bit more, at least 150.")
    need("```" in text, "Show how to start it, in a code block.")
    need(re.search(r"!\[[^\]]*\]\([^)]+\)|```mermaid", text), "Add a picture: a screenshot of your dashboard, or a small diagram.")


CHECKS = {f.__name__: f for f in (repo, image, lean, stops, stack, remembers, outage, report, workflow, green, registry, pull_request,
                                  cluster, neighbour, rollback, metrics, alert, fired, dashboard, readme)}

if __name__ == "__main__":
    try:
        CHECKS[sys.argv[1]]()
    except Wrong as e:
        print(e)
        sys.exit(1)
