"""Diagrams for the SRE topic (modules/13-sre.yaml) and the capstone (14-capstone.yaml)."""
from svg import Diagram, TONES, flow, cycle, stack


def fig_error_budget():
    d = Diagram(760, 290, "SLO 99.5% a month: the 0.5% is your error budget")
    d.parts.append(f'<rect x="40" y="70" width="680" height="44" rx="8" fill="{TONES["green"]}" opacity=".18" stroke="{TONES["green"]}"/>')
    d.parts.append(f'<rect x="676" y="70" width="44" height="44" rx="6" fill="{TONES["amber"]}" opacity=".5"/>')
    d.text(360, 97, "99.5% of requests must succeed", size=14, tone="green", weight=600)
    d.text(698, 140, "0.5%", size=13, tone="amber", weight=600)
    d.text(380, 175, "30 days × 0.5% = about 3.6 hours of failures you are ALLOWED.", size=13.5)
    d.text(380, 205, "Budget left → ship features, try risky changes.", size=13, tone="green")
    d.text(380, 230, "Budget spent → slow down: reliability work first.", size=13, tone="red")
    d.text(380, 270, "SLI = what you measure · SLO = the target · SLA = the promise with a penalty", size=12.5)
    return d


def fig_runbook_parts():
    return stack("What a good runbook holds, in reading order", [
        ("When to use this", "the alert or symptom that sends you here", "teal"),
        ("Impact", "what's down, for how long, who notices", "amber"),
        ("Before you start", "backups fresh? nothing else running? budget left?", "purple"),
        ("Steps", "copy-paste commands, with what you should see after each", "blue"),
        ("Check it worked", "the exact command that proves it's fixed", "green"),
        ("Roll back", "how to undo, if a step goes wrong", "red"),
    ], note="Written so a tired person at 3 a.m. can follow it without thinking.")


def fig_incident_flow():
    d, _ = flow("An incident, start to finish", [
        ("Detect", "alert fires", "red"), ("Respond", "one person leads,\nopen a channel", "amber"),
        ("Mitigate", "stop the bleeding\n(roll back first)", "blue"), ("Resolve", "real fix", "green"), ("Learn", "blameless\npostmortem", "purple")],
        loop="action items make the next incident smaller", note=None)
    return d


def fig_gitops():
    d = Diagram(760, 240, "GitOps: Git is the source of truth; Argo CD makes the cluster match it")
    you = d.box(20, 40, 140, 64, "you", "git push", tone="teal")
    git = d.box(220, 40, 160, 64, "Git repo", "cluster/k8s/*.yaml", tone="blue")
    argo = d.box(440, 40, 140, 64, "Argo CD", "compares every\nfew minutes", tone="amber")
    k = d.box(640, 40, 100, 64, "cluster", None, tone="green")
    d.arrow(you, git)
    d.arrow(argo, git, "pulls", tone="amber")
    d.arrow(argo, k, "applies", tone="green")
    d.text(380, 170, "No one runs kubectl apply by hand: the history of every change is the Git log.", size=13)
    d.text(380, 196, "Rolling back = git revert.", size=13)
    return d


def fig_sealed_secrets():
    d, _ = flow("Sealed Secrets: lock it with the cluster's public key, safe to commit", [
        ("Secret", "plain (base64)\nnever commit", "red"), ("kubeseal", "encrypts with the\ncluster's PUBLIC key", "purple"),
        ("SealedSecret", "safe in Git", "green"), ("controller", "only it has the\nPRIVATE key", "amber"), ("Secret", "back in the\ncluster", "blue")],
        note="Back up the controller's private key, or a rebuilt cluster can't open any of your sealed secrets.")
    return d


def fig_monitoring_stack():
    d, _ = flow("kube-prometheus-stack: one Helm chart, the whole monitoring system", [
        ("exporters", "node, kube-state,\napps' /metrics", "teal"), ("Prometheus", "scrapes + stores\n+ rules", "blue"),
        ("Grafana", "dashboards", "green"), ("Alertmanager", "→ Discord / ntfy", "amber")],
        labels=["scrape", "query", None], note="ServiceMonitors tell Prometheus what to scrape, so new apps are picked up automatically.")
    return d


def fig_chaos():
    return cycle("A chaos experiment: break it on purpose, with a plan", [
        ("Hypothesis", "\"if a pod dies, users\nnotice nothing\"", "purple"), ("Limit the blast", "playground only,\nstop button ready", "amber"),
        ("Break it", "kubectl delete pod", "red"), ("Observe", "graphs, alerts,\nuser view", "blue"), ("Write it up", "postmortem +\naction items", "green")],
        center="learn while\nit's calm", h=380)
