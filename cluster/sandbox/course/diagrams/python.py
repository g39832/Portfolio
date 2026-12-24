"""Diagrams for the Python topic (modules/02b-python.yaml)."""
from svg import Diagram, compare, cycle, flow


def fig_py_run():
    d = Diagram(760, 230, "Running a Python file")
    f = d.box(20, 50, 220, 110, "hello.py", "name = \"minipc\"\nram_gb = 32\nprint(f\"{name} has …\")", tone="amber", mono=True)
    p = d.box(310, 50, 170, 110, "python3", "reads line 1, does it,\nreads line 2, does it…\nstops at the first error", tone="blue", mono=True)
    o = d.box(550, 50, 190, 110, "Your terminal", "minipc has 32 GB\nof RAM and 4 cores", tone="green")
    d.arrow(f, p)
    d.arrow(p, o, "print")
    d.text(380, 202, "python3 examples/hello.py", size=13.5, mono=True)
    return d


def fig_py_shapes():
    d = Diagram(760, 290, "A list of dictionaries")
    d.group(20, 20, 720, 170, "services: a list", tone="blue")
    rows = [("0", "web", "30080", "True", "green"), ("1", "blog", "5080", "False", "red"), ("2", "jellyfin", "30096", "True", "green")]
    for i, (n, name, port, up, tone) in enumerate(rows):
        x = 44 + i * 232
        d.box(x, 56, 208, 112, f"services[{n}]", f"\"name\":  \"{name}\"\n\"port\":  {port}\n\"up\":  {up}", tone=tone, mono=True)
    d.text(380, 222, "services[1][\"name\"]   →   \"blog\"", size=14, mono=True, tone="purple")
    d.text(380, 254, "First pick an item from the list by its number, then a value by its label.", size=13)
    return d


def fig_py_main():
    d = Diagram(760, 300, "One file, two ways to use it")
    f = d.box(270, 90, 220, 110, "disk.py", "def disk_status(…): …\nif __name__ == \"__main__\":\n    print(…)", tone="blue", mono=True)
    a = d.box(20, 20, 200, 64, "You run it", "python3 disk.py", tone="green")
    b = d.box(20, 206, 200, 64, "A test imports it", "from disk import disk_status", tone="purple")
    x = d.box(540, 20, 200, 64, "The last block runs", "it checks the disk and prints", tone="green")
    y = d.box(540, 206, 200, 64, "The last block is skipped", "you only get the functions", tone="purple")
    d.arrow(a, f, tone="green")
    d.arrow(f, x, tone="green")
    d.arrow(b, f, tone="purple")
    d.arrow(f, y, tone="purple")
    return d


def fig_py_log():
    d = Diagram(760, 300, "From a log line to an answer")
    d.text(380, 34, "198.51.100.3 GET /wp-login.php 404 3", size=17, mono=True, tone="amber", weight=600)
    d.text(380, 66, "ip, method, path, status, ms = line.split()", size=13.5, mono=True)
    parts = [("ip", "198.51.100.3", "blue"), ("method", "GET", "blue"), ("path", "/wp-login.php", "blue"), ("status", "404", "red"), ("ms", "3", "blue")]
    for i, (t, s, tone) in enumerate(parts):
        d.box(20 + i * 146, 88, 136, 60, t, s, tone=tone, mono=True)
    c = d.box(270, 204, 220, 66, "Counter", "one more for 198.51.100.3", tone="green")
    d.arrow((526, 148), c, "status is 404", tone="green", label_dy=6)
    d.text(130, 242, "repeat for every line", size=13)
    d.text(630, 242, "then most_common(3)", size=13, mono=True)
    return d


def fig_py_errors():
    return compare("Two scripts, one missing file",
                   ("Hides it", "red", ["try: … except: pass", "prints nothing", "exits 0", "CI and cron think it worked", "you find out weeks later"]),
                   ("Reports it", "green", ["except FileNotFoundError:", "prints one clear line to stderr", "exits 2", "the job goes red, an alert fires", "you find out today"]),
                   note="An error you didn't expect? Let it crash. That's loud too.")


def fig_py_json():
    d, _ = flow("Load, change, dump", [
        ("app.yaml", "text in a file", "amber"), ("safe_load(f)", "text → dicts and lists", "blue"),
        ("change it", "box[\"image\"] = …", "purple"), ("safe_dump(doc)", "dicts and lists → text", "blue"), ("app.yaml", "with the new tag", "green")],
        gap=22, note="JSON works the same way, with json.load and json.dump.")
    return d


def fig_py_cli():
    d = Diagram(760, 310, "What goes in and what comes out of a command-line tool")
    t = d.box(290, 110, 180, 84, "diskcheck.py", "your tool", tone="blue", mono=True)
    a = d.box(20, 20, 210, 64, "Arguments", "/data --warn 80", tone="teal")
    e = d.box(20, 120, 210, 64, "Environment", "PORT, API_TOKEN", tone="teal")
    s = d.box(20, 220, 210, 64, "stdin", "what's piped in", tone="teal")
    o = d.box(530, 20, 210, 64, "stdout", "the result", tone="green")
    r = d.box(530, 120, 210, 64, "stderr", "messages about problems", tone="amber")
    x = d.box(530, 220, 210, 64, "Exit code", "0 = fine, anything else = not", tone="purple")
    for b in (a, e, s):
        d.arrow(b, t)
    for b, tone in ((o, "green"), (r, "amber"), (x, "purple")):
        d.arrow(t, b, tone=tone)
    return d


def fig_py_retry():
    d = Diagram(760, 240, "Retry with a growing wait")
    xs = [30, 190, 390, 640]
    for i, (x, t, s, tone) in enumerate([(xs[0], "Try 1", "503", "red"), (xs[1], "Try 2", "503", "red"), (xs[2], "Try 3", "timed out", "red"), (xs[3], "Try 4", "200 OK", "green")]):
        d.box(x, 60, 90, 64, t, s, tone=tone)
    for i, w in enumerate(["0.5 s", "1 s", "2 s"]):
        d.arrow((xs[i] + 92, 92), (xs[i + 1] - 2, 92), w, tone="amber")
    d.text(380, 168, "Each wait is twice as long as the one before.", size=13.5)
    d.text(380, 194, "After the last try: say so, and exit with an error.", size=13.5, tone="red")
    return d


def fig_py_venv():
    d = Diagram(760, 300, "One box of packages per project")
    d.group(20, 20, 220, 200, "~/blog/.venv", tone="blue")
    d.box(40, 60, 180, 60, "flask 3.1.0", None, tone="blue", mono=True)
    d.box(40, 140, 180, 60, "requests 2.32.3", None, tone="blue", mono=True)
    d.group(270, 20, 220, 200, "~/old-tool/.venv", tone="purple")
    d.box(290, 60, 180, 60, "flask 2.0.3", None, tone="purple", mono=True)
    d.box(290, 140, 180, 60, "pyyaml 6.0.2", None, tone="purple", mono=True)
    d.group(520, 20, 220, 200, "/usr/bin/python3", tone="grey")
    d.box(540, 60, 180, 140, "The system's own", "used by apt and friends\nleave it alone", tone="grey")
    d.text(380, 262, "Two versions of flask on one machine, and neither project notices the other.", size=13.5)
    return d


def fig_py_tests():
    return cycle("From bug to fix", [("A bug", "newest() picks 1.9.7", "amber"), ("Write a test", "it fails: red", "red"),
                                     ("Fix the code", "compare numbers", "blue"), ("Run it again", "it passes: green", "green")],
                 h=330, center="pytest\nthe test stays for good")


def fig_py_service():
    d = Diagram(760, 300, "Three kinds of visitors")
    s = d.box(530, 100, 200, 96, "service.py", "listening on $PORT\nanswers until it's stopped", tone="blue", mono=True)
    for y, t, sub, path, tone in ((20, "People", "want the app itself", "GET /", "green"), (116, "Kubernetes", "are you alive?", "GET /healthz", "purple"),
                                  (212, "Prometheus", "how much have you done?", "GET /metrics", "amber")):
        d.arrow(d.box(30, y, 200, 64, t, sub, tone=tone), s, path, tone=tone)
    return d


def fig_py_pods():
    d = Diagram(760, 330, "The parts of a pod you'll use")
    d.group(20, 20, 720, 230, "one pod, in items", tone="grey")
    d.box(40, 60, 210, 170, "metadata", "who it is\n\nnamespace\nname\nlabels", tone="blue", mono=True)
    d.box(275, 60, 210, 170, "spec", "what you asked for\n\ncontainers[ ].image\nnodeName", tone="purple", mono=True)
    d.box(510, 60, 210, 170, "status", "what's happening\n\nphase\ncontainerStatuses[ ]\n.restartCount", tone="green", mono=True)
    d.text(380, 280, "p[\"spec\"][\"containers\"][0][\"image\"]", size=14, mono=True, tone="purple")
    d.text(380, 308, "A pending pod has no containerStatuses yet: use .get(\"containerStatuses\", [])", size=13)
    return d
