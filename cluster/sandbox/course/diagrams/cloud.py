"""Diagrams for the Cloud topic (modules/07b-cloud.yaml)."""
from svg import Diagram, TONES, flow, table


def fig_cloud_models():
    d = Diagram(760, 380, "Who manages what: the more you hand over, the less you look after")
    cols = ["On-prem (your Pis)", "IaaS (EC2, VMs)", "PaaS (Render, App Engine)", "SaaS (Gmail)"]
    layers = ["Your app + data", "Runtime (Python, Node)", "Operating system", "Servers + storage", "Network + building"]
    you = [5, 3, 1, 0]   # how many layers (from the top) you manage, per column
    for i, c in enumerate(cols):
        x = 20 + i * 183
        d.text(x + 86, 30, c, size=13, weight=600, tone="teal")
        for j, l in enumerate(layers):
            mine = j < you[i] or (i == 3 and False)
            tone = "amber" if mine else "blue"
            y = 46 + j * 54
            d.parts.append(f'<rect x="{x}" y="{y}" width="172" height="46" rx="7" fill="{TONES[tone]}" opacity="{.22 if mine else .1}" stroke="{TONES[tone]}"/>')
            d.text(x + 86, y + 28, l, size=12.5, tone=tone if mine else None)
    d.parts.append(f'<rect x="200" y="330" width="16" height="16" rx="3" fill="{TONES["amber"]}" opacity=".5"/>')
    d.text(224, 343, "you manage it", size=13, anchor="start")
    d.parts.append(f'<rect x="400" y="330" width="16" height="16" rx="3" fill="{TONES["blue"]}" opacity=".3"/>')
    d.text(424, 343, "the provider manages it", size=13, anchor="start")
    d.text(380, 370, "Security is always shared: even in SaaS, who has access and what data you put in is yours.", size=12.5)
    return d


def fig_regions_azs():
    d = Diagram(760, 300, "Regions and availability zones")
    d.group(20, 20, 720, 220, "region: us-east-2 (Ohio)", tone="blue")
    for i in range(3):
        x = 45 + i * 235
        d.group(x, 55, 205, 165, f"zone us-east-2{'abc'[i]}", tone="purple")
        d.box(x + 20, 95, 165, 50, "data centre(s)", "own power + cooling", tone="grey")
        d.box(x + 20, 155, 165, 50, "app copy " + str(i + 1), None, tone="green")
    d.text(380, 270, "Zones are close (fast links) but fail separately. Run copies in 2-3 zones and one zone going down is a non-event.", size=12.5)
    return d


def fig_iam_decision():
    d, b = flow("How a cloud decides: allowed or denied?", [
        ("Request", "who + action\n+ resource", "teal"), ("Explicit deny?", "yes → DENIED\n(always wins)", "red"),
        ("Explicit allow?", "no → DENIED\n(default)", "amber"), ("ALLOWED", "only now", "green")],
        labels=[None, "no deny", "allow found"], gap=56, note="Start with nothing, add only what's needed: least privilege. Roles (short-lived) beat long-lived keys.")
    return d


def fig_cost_drivers():
    return table("Where cloud money goes, and the usual fix", ["Cost", "Why it grows", "Fix"], [
        ["Compute", "servers left on, sized too big", "right-size, autoscale, turn off dev at night"],
        ["Storage", "old snapshots and logs pile up", "lifecycle rules: expire or move to cold"],
        ["Data out", "traffic leaving the cloud is billed", "CDN, keep chatty services together"],
        ["Managed extras", "NAT gateways, load balancers per env", "share them, delete unused ones"]],
        widths=[150, 280, 290], tones=["blue", "purple", "amber", "teal"],
        note="Tag every resource with its team + environment so the bill can be read.")
