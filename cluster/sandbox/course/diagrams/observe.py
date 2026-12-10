"""Diagrams for the Observability topic (modules/08-observe.yaml)."""
from svg import Diagram, TONES


def fig_prom_scrape():
    d = Diagram(760, 330, "Your monitoring stack: Prometheus pulls, Grafana shows, Alertmanager tells")
    ne = d.box(20, 30, 190, 60, "node-exporter", "CPU, memory, disk of each node", tone="grey")
    ks = d.box(20, 110, 190, 60, "kube-state-metrics", "pods, restarts, deployments", tone="grey")
    ap = d.box(20, 190, 190, 60, "your apps", "anything serving /metrics", tone="grey")
    pr = d.box(290, 100, 180, 80, "Prometheus", "scrapes every 30 s,\nstores time series", tone="amber")
    gr = d.box(560, 30, 180, 64, "Grafana", "dashboards + Explore", tone="blue")
    am = d.box(560, 120, 180, 64, "Alertmanager", "groups + routes alerts", tone="red")
    dc = d.box(560, 210, 180, 56, "Discord", "your phone buzzes", tone="purple")
    for s in (ne, ks, ap):
        d.arrow(pr, s, "GET /metrics", tone="amber")
    d.arrow(gr, pr, "PromQL", tone="blue")
    d.arrow(pr, am, "alert fires", tone="red")
    d.arrow(am, dc, tone="purple")
    d.text(380, 310, "Pull model: Prometheus asks each target for its numbers. A target that stops answering is itself a signal (up == 0).", size=12)
    return d


def fig_metric_anatomy():
    d = Diagram(760, 330, "One metric line, and the two kinds you'll meet most")
    d.text(380, 40, 'http_requests_total{method="GET", code="200", pod="web-7d9f"}  48213', size=15, mono=True, weight=600)
    d.text(150, 72, "name", size=12.5, tone="amber")
    d.text(380, 72, "labels: one series per combination", size=12.5, tone="green")
    d.text(660, 72, "value", size=12.5, tone="blue")
    # counter
    d.group(20, 100, 350, 200, "counter: only goes up", tone="amber", dashed=False)
    pts = [(40, 270), (90, 250), (140, 235), (190, 200), (240, 185), (290, 150), (340, 130)]
    d.parts.append('<polyline fill="none" stroke="%s" stroke-width="2.5" points="%s"/>' % (TONES["amber"], " ".join(f"{x},{y}" for x, y in pts)))
    d.text(195, 292, "requests served, bytes sent → use rate()", size=12)
    # gauge
    d.group(390, 100, 350, 200, "gauge: goes up and down", tone="blue", dashed=False)
    pts = [(410, 220), (460, 180), (510, 240), (560, 160), (610, 200), (660, 150), (710, 210)]
    d.parts.append('<polyline fill="none" stroke="%s" stroke-width="2.5" points="%s"/>' % (TONES["blue"], " ".join(f"{x},{y}" for x, y in pts)))
    d.text(565, 292, "memory in use, temperature → read directly", size=12)
    return d


def fig_loki_flow():
    d = Diagram(760, 290, "Logs: collected from every pod, searched in one place")
    pods = [d.box(20, 30 + i * 80, 170, 60, f"pod on {n}", "writes to stdout", tone="grey") for i, n in enumerate(("minipc", "raspberrypi", "pi2"))]
    al = d.box(270, 110, 150, 70, "Alloy", "tails container logs,\nadds labels", tone="teal")
    lo = d.box(480, 110, 120, 70, "Loki", "stores logs,\nindexed by label", tone="amber")
    gr = d.box(640, 110, 100, 70, "Grafana", "LogQL\nsearch", tone="blue")
    for p in pods:
        d.arrow(p, al, tone="grey")
    d.arrow(al, lo, "push")
    d.arrow(gr, lo, "query", tone="blue")
    d.text(500, 240, '{namespace="graysoncodes"} |= "error"', size=14, mono=True, tone="amber")
    d.text(500, 264, "labels pick the streams, then filters search the text", size=12.5)
    return d
