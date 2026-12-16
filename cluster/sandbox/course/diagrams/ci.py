"""Diagrams for the CI/CD topic (modules/09-ci.yaml)."""
from svg import Diagram, TONES, flow, stack, compare, cycle, table


def fig_cicd_pipeline():
    d = Diagram(760, 300, "A pipeline: every push runs the same steps, in order")
    steps = [("push", "git push /\npull request", "teal"), ("build", "compile,\nbuild image", "blue"), ("test", "lint, unit\ntests, scan", "blue"),
             ("package", "push image\nto GHCR", "purple"), ("deploy", "staging,\nthen prod", "green"), ("verify", "smoke test,\nmonitor", "green")]
    prev = None
    for i, (t, s, tone) in enumerate(steps):
        b = d.box(20 + i * 124, 90, 108, 80, t, s, tone=tone)
        if prev:
            d.arrow(prev, b, tone="grey")
        prev = b
    d.parts.append(f'<rect x="144" y="40" width="356" height="28" rx="6" fill="{TONES["blue"]}" opacity=".15"/>')
    d.text(322, 59, "Continuous Integration: is this change OK?", size=13, tone="blue", weight=600)
    d.parts.append(f'<rect x="392" y="190" width="356" height="28" rx="6" fill="{TONES["green"]}" opacity=".15"/>')
    d.text(570, 209, "Continuous Delivery / Deployment: ship it", size=13, tone="green", weight=600)
    d.text(380, 260, "Any step fails → the pipeline stops, nothing ships, and you're told which step and why.", size=13)
    return d


def fig_test_pyramid():
    d = Diagram(760, 320, "The test pyramid: many fast tests, few slow ones")
    rows = [("end-to-end", "click through the real site", "a few · slow · brittle", "red", 230, 60),
            ("integration", "app + database, API calls", "some · seconds", "amber", 150, 150),
            ("unit", "one function at a time", "many · milliseconds", "green", 70, 240)]
    for name, what, note, tone, x, y in rows:
        w = 760 - 2 * x
        d.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="72" rx="8" fill="{TONES[tone]}" opacity=".18" stroke="{TONES[tone]}"/>')
        d.text(380, y + 30, name, size=15, weight=600, tone=tone)
        d.text(380, y + 52, what + "   (" + note + ")", size=12.5)
    d.text(380, 30, "Linters and scanners sit beside it: checks that need no running code at all.", size=12.5)
    return d


def fig_yaml_json():
    from svg import compare
    return compare("The same data, written as YAML and as JSON", (
        "YAML (people write it)", "blue", ["name: web", "replicas: 3", "ports:", "  - 80", "  - 443", "# comments allowed"]),
        ("JSON (programs pass it)", "amber", ['{"name": "web",', ' "replicas": 3,', ' "ports": [80, 443]}', "", "no comments", "jq reads it: jq .replicas"]),
        note="Indentation is the structure in YAML: two spaces, never tabs. yq edits YAML like jq reads JSON.")


def fig_workflow_anatomy():
    d = Diagram(760, 330, "A GitHub Actions workflow file, and what each part means")
    d.group(20, 20, 720, 260, ".github/workflows/ci.yml", tone="grey")
    d.box(40, 64, 210, 60, "on: push", "WHEN it runs\n(push, PR, schedule)", tone="teal")
    j = d.group(280, 50, 440, 210, "jobs: test  (one fresh VM each)", tone="blue")
    d.box(300, 120, 125, 56, "runs-on", "ubuntu-latest", tone="purple")
    st = ["uses: checkout", "run: pytest", "run: docker build"]
    for i, s in enumerate(st):
        d.box(445, 85 + i * 60, 255, 48, s, None, tone="green", mono=True)
    d.box(40, 164, 210, 60, "secrets.*", "passwords the run can\nuse, never printed", tone="amber")
    d.text(380, 305, "Steps run top to bottom; one failing step fails the job; a failed job turns the commit red.", size=12.5)
    return d


def fig_real_pipeline():
    from svg import flow
    d, _ = flow("Your real pipeline: from git push to running on the Pis", [
        ("git push", "main", "teal"), ("Actions", "build arm64 +\namd64 images", "blue"), ("GHCR", "ghcr.io/g39832/\n…:sha + :latest", "purple"),
        ("Argo CD", "syncs cluster/k8s\nfrom Git", "amber"), ("k3s", "rolls out\nnew pods", "green")],
        note="Gates: a failing test or check stops the line before anything reaches the cluster.")
    return d
