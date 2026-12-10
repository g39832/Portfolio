"""Diagrams for the Kubernetes topic's from-zero chapters (modules/07-k8s.yaml)."""
from svg import Diagram


def fig_k8s_arch():
    d = Diagram(760, 360, "A Kubernetes cluster: the control plane and the nodes")
    you = d.box(20, 30, 150, 60, "you: kubectl", "\"run 3 copies of web\"", tone="teal")
    d.group(220, 14, 520, 120, "control plane (the brain)", tone="purple", dashed=False)
    api = d.box(240, 44, 140, 74, "API server", "the front door:\nevery request", tone="purple")
    etcd = d.box(395, 44, 100, 74, "etcd", "the database\nof wanted state", tone="purple")
    sch = d.box(510, 44, 100, 74, "scheduler", "picks a node\nfor each pod", tone="purple")
    ctl = d.box(625, 44, 100, 74, "controllers", "fix differences,\nforever", tone="purple")
    d.arrow(you, api, "HTTPS")
    for i, (name, x) in enumerate((("node: minipc (also control plane)", 20), ("node: raspberrypi (Pi 5)", 270), ("node: pi2 (Pi 4)", 520))):
        d.group(x, 190, 220, 150, name, tone="green", dashed=False)
        d.box(x + 15, 220, 190, 44, "kubelet", "runs the pods it's given", tone="green")
        d.box(x + 15, 276, 90, 50, "pod", tone="blue")
        d.box(x + 115, 276, 90, 50, "pod", tone="blue")
    d.arrow(api, (130, 190), "", tone="grey", dashed=True)
    d.arrow(api, (380, 190), "", tone="grey", dashed=True)
    d.arrow(api, (630, 190), "", tone="grey", dashed=True)
    d.text(560, 160, "each kubelet watches the API server for its work", size=12)
    return d


def fig_pod_anatomy():
    d = Diagram(760, 320, "Inside a pod")
    d.group(30, 30, 460, 260, "pod: web-7d9f…   IP 10.42.1.17", tone="blue", dashed=False)
    d.box(50, 70, 200, 90, "container: nginx", "the main app\nport 80", tone="blue")
    d.box(270, 70, 200, 90, "container: sidecar", "optional helper,\nsame network", tone="grey")
    d.box(50, 185, 420, 44, "shared network: one IP, containers talk on localhost", tone="teal")
    d.box(50, 238, 420, 40, "shared volumes (if any)", tone="amber")
    d.text(620, 70, "A pod is the smallest", size=13.5, weight=600)
    d.text(620, 90, "thing Kubernetes runs.", size=13.5, weight=600)
    d.text(620, 124, "Usually one container.", size=13)
    d.text(620, 150, "Pods are disposable:", size=13)
    d.text(620, 170, "a replaced pod gets a", size=13)
    d.text(620, 190, "new name and a new IP.", size=13)
    d.text(620, 224, "That's why you reach", size=13)
    d.text(620, 244, "them through Services.", size=13)
    return d


def fig_manifest_anatomy():
    d = Diagram(760, 340, "Every Kubernetes object has the same four parts")
    lines = [("apiVersion: v1", "blue", "which API version understands it"),
             ("kind: Pod", "blue", "what kind of object"),
             ("metadata:", "green", "its name, namespace and labels"),
             ("  name: hello", "green", ""),
             ("  labels: {app: hello}", "green", "labels: tags that selectors match"),
             ("spec:", "amber", "what you want (the desired state)"),
             ("  containers:", "amber", ""),
             ("  - name: web", "amber", ""),
             ("    image: nginx:1.29-alpine", "amber", "")]
    for i, (code, tone, note) in enumerate(lines):
        y = 40 + i * 28
        d.text(40, y, code, size=14.5, mono=True, tone=tone, anchor="start")
        if note:
            d.text(420, y, "← " + note, size=13, anchor="start", tone=tone)
    d.text(380, 316, "status: is added by Kubernetes, never by you: it's what is actually happening.", size=13)
    return d


def fig_k8s_objects():
    d = Diagram(760, 300, "How the everyday objects fit together")
    dep = d.box(20, 110, 150, 70, "Deployment", "\"3 copies of web,\nversion 1.4\"", tone="purple")
    rs = d.box(220, 110, 130, 70, "ReplicaSet", "keeps exactly 3", tone="purple")
    pods = [d.box(410, 30 + i * 85, 130, 64, f"pod {i + 1}", "app=web", tone="blue") for i in range(3)]
    svc = d.box(610, 110, 130, 70, "Service", "selector: app=web\none stable address", tone="green")
    d.arrow(dep, rs, "creates")
    for p in pods:
        d.arrow(rs, p, tone="grey")
        d.arrow(svc, p, tone="green", dashed=True)
    d.text(380, 290, "ConfigMaps and Secrets hold settings; the pods read them as files or environment variables.", size=12.5)
    return d
