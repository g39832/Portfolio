"""Diagrams for the Projects (modules/13b-projects.yaml)."""
from svg import Diagram, flow


def fig_projects_path():
    return flow("One app that grows", [("1 Container", "a good image", "blue"), ("2 Memory", "Postgres and\nCompose", "purple"), ("3 Pipeline", "tests and builds\non GitHub", "amber"),
                 ("4 Cluster", "on your own\nmachines", "green"), ("5 Watch", "chart and alert", "red")], gap=22)[0]


def fig_projects_stack():
    d = Diagram(760, 280, "Project 2")
    d.group(20, 16, 720, 190, "docker compose", tone="blue")
    s = d.box(44, 80, 170, 80, "site", "something to check", tone="grey")
    c = d.box(300, 80, 170, 80, "checker", "your image", tone="green")
    b = d.box(556, 80, 160, 80, "db", "postgres", tone="purple")
    d.arrow(c, s, "are you up?")
    d.arrow(c, b, "save")
    d.arrow((636, 206), (636, 236), tone="purple")
    d.box(556, 236, 160, 36, "volume", tone="amber")
    d.text(270, 250, "The db container can go. The volume stays.", size=13.5)
    return d


def fig_projects_pipeline():
    d = Diagram(760, 270, "Project 3")
    p = d.box(20, 90, 120, 70, "git push", tone="blue", mono=True)
    t = d.box(200, 90, 130, 70, "tests", "every push\nand pull request", tone="amber")
    b = d.box(400, 90, 130, 70, "build", "amd64 + arm64", tone="purple")
    r = d.box(600, 90, 140, 70, "ghcr.io", "tag = commit", tone="green")
    d.arrow(p, t)
    d.arrow(t, b, "pass")
    d.arrow(b, r, "push")
    x = d.box(200, 200, 130, 48, "stop here", tone="red")
    d.arrow(t, x, "fail", tone="red")
    d.text(465, 60, "only on main", size=13)
    return d


def fig_projects_watch():
    d = Diagram(760, 260, "Project 5")
    c = d.box(20, 40, 140, 74, "checker", "/metrics", tone="green")
    p = d.box(250, 40, 150, 74, "Prometheus", "collects, and\nchecks the rule", tone="amber")
    a = d.box(470, 40, 140, 74, "Alertmanager", tone="red")
    m = d.box(650, 40, 96, 74, "Discord", tone="purple")
    g = d.box(250, 172, 150, 60, "Grafana", "your chart", tone="blue")
    d.arrow(p, c, "scrape")
    d.arrow(p, a, "firing", tone="red")
    d.arrow(a, m)
    d.arrow(g, p, "asks")
    return d
