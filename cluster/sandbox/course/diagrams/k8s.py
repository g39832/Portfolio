"""Diagrams for the Kubernetes topic's from-zero chapters (modules/07-k8s.yaml)."""
from svg import Diagram, TONES, flow, stack, compare, cycle, table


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


def fig_reconcile():
    from svg import cycle
    return cycle("Desired state: Kubernetes keeps comparing what you asked for with what's running", [
        ("You declare", "replicas: 3", "blue"), ("Controller looks", "how many are running?", "purple"),
        ("Compare", "want 3, have 2", "amber"), ("Act", "start 1 more pod", "green")],
        center="the control loop\nruns forever", h=360)


def fig_service_routing():
    d = Diagram(760, 316, "A Service: one steady name in front of pods that come and go")
    c = d.box(20, 110, 150, 64, "client pod", "curl http://hello", tone="teal")
    s = d.box(260, 100, 180, 84, "Service: hello", "stable IP + DNS name\nselector: app=hello", tone="purple")
    pods = []
    for i in range(3):
        pods.append(d.box(560, 30 + i * 85, 170, 60, f"pod hello-{'abc'[i]}", "app=hello" + ("  (not ready)" if i == 2 else ""), tone="green" if i < 2 else "grey"))
    d.arrow(c, s)
    d.arrow(s, pods[0], tone="green")
    d.arrow(s, pods[1], tone="green")
    d.arrow(s, pods[2], tone="grey", dashed=True)
    d.text(380, 304, "The Service sends traffic only to ready pods whose labels match. kubectl get endpoints hello shows them.", size=12.5)
    return d


def fig_rolling_update():
    d = Diagram(760, 310, "A rolling update: new pods must be ready before old ones go")
    rows = [("start", ["v1", "v1", "v1"]), ("step 1", ["v1", "v1", "v1", "v2…"]), ("step 2", ["v1", "v1", "v2", "v2…"]), ("done", ["v2", "v2", "v2"])]
    for i, (lab, pods) in enumerate(rows):
        y = 30 + i * 66
        d.text(70, y + 33, lab, size=13.5, weight=600, anchor="middle", tone="teal")
        for j, p in enumerate(pods):
            tone = "green" if p.startswith("v2") else "blue"
            d.box(140 + j * 110, y, 96, 50, p, "starting" if p.endswith("…") else None, tone=tone if not p.endswith("…") else "amber")
    d.text(380, 300, "The readiness probe says when a new pod is ready. If it never is, the rollout stops and v1 keeps serving.", size=12.5)
    return d


def fig_debug_loop():
    d, b = flow("The debugging loop: from the outside in", [
        ("get", "kubectl get pods\nwhat state?", "blue"), ("describe", "events at\nthe bottom", "purple"), ("logs", "logs, and\n--previous", "amber"),
        ("exec", "look inside\nthe container", "teal"), ("fix", "change the YAML,\napply", "green")],
        loop="still broken? go round again", note=None)
    return d


def fig_scheduler():
    d = Diagram(760, 334, "The scheduler picks a node for each new pod")
    p = d.box(20, 120, 150, 70, "new pod", "wants 200m CPU,\n256Mi memory", tone="teal")
    s = d.box(240, 120, 150, 70, "scheduler", "filter, then score", tone="purple")
    nodes = [("minipc", "amd64 · room ✓", "green"), ("raspberrypi", "arm64 · cordoned ✗", "grey"), ("pi2", "arm64 · full ✗", "grey")]
    for i, (n, sub, tone) in enumerate(nodes):
        b = d.box(480, 30 + i * 95, 250, 70, n, sub, tone=tone)
        d.arrow(s, b, tone=tone, dashed=tone == "grey")
    d.arrow(p, s)
    d.text(380, 322, "Filters: enough free requests? nodeSelector / taints match? not cordoned? Then the best-scoring node wins.", size=12.5)
    return d


def fig_pvc():
    d, b = flow("Storage: a pod asks for space with a claim; a volume gets bound to it", [
        ("Pod", "mounts the claim\nat /data", "teal"), ("PVC", "\"I need 2Gi,\nReadWriteOnce\"", "purple"),
        ("StorageClass", "local-path: how\nto make one", "amber"), ("PV", "a real folder on\none node's disk", "green")],
        note="local-path volumes live on ONE node, so the pod is pinned to that node from then on.")
    return d
