"""Diagrams for "What DevOps is" (modules/00b-devops.yaml)."""
from svg import Diagram, TONES, flow, compare, cycle, table, stack


def fig_devops_wall():
    d = Diagram(760, 300, "Before DevOps: a wall between the people who build and the people who run")
    a = d.box(40, 70, 220, 90, "Developers", "want: change, new features\nmeasured on: speed", tone="blue")
    b = d.box(500, 70, 220, 90, "Operations", "want: stability, no surprises\nmeasured on: uptime", tone="amber")
    d.parts.append(f'<rect x="368" y="50" width="24" height="140" rx="4" fill="{TONES["red"]}" opacity=".35"/>')
    d.text(380, 215, "the wall", size=13, tone="red", weight=600)
    d.arrow((262, 100), (364, 100), "code thrown over", tone="blue")
    d.arrow((496, 140), (396, 140), "tickets, blame", tone="amber")
    d.text(380, 260, "DevOps removes the wall: one team owns the code from commit to running in production,", size=13)
    d.text(380, 280, "with shared goals and the same tools.", size=13)
    return d


def fig_devops_loop():
    return cycle("The DevOps loop: work flows round and round, and every turn teaches you something", [
        ("Plan", "what to build next", "purple"), ("Code", "small changes in Git", "blue"),
        ("Build + test", "CI does it for you", "blue"), ("Release", "a pipeline ships it", "green"),
        ("Operate", "it runs on servers", "green"), ("Monitor", "metrics, logs, alerts", "amber")],
        center="Feedback\nwhat you see in Monitor\nshapes the next Plan", h=400)


def fig_dora_four():
    return table("The four DORA keys: two measure speed, two measure stability", ["Key", "The question it answers", "Elite teams"], [
        ["Deployment frequency", "How often do we ship to production?", "many times a day"],
        ["Lead time for changes", "Commit to running in prod: how long?", "under a day"],
        ["Change failure rate", "What share of deploys cause trouble?", "about 5%"],
        ["Time to restore", "When it breaks, how fast is it fixed?", "under an hour"]],
        widths=[200, 360, 160], tones=["blue", "blue", "green", "green"],
        note="The finding: speed and stability go together. Small, frequent changes are easier to check and to undo.")


def fig_release_strategies():
    d = Diagram(760, 305, "Three ways to swap old for new (blue = old version, green = new)")
    cols = [("Rolling", "replace a few at a time", ["blue", "blue", "green", "green"], "always some up, mixed versions for a while"),
            ("Blue/green", "a full second copy, then flip", ["blue", "green"], "instant switch back, but double the servers"),
            ("Canary", "a few users try it first", ["blue", "blue", "blue", "green"], "small blast radius, needs good metrics")]
    for i, (name, sub, pods, note) in enumerate(cols):
        x = 20 + i * 245
        d.parts.append(f'<rect x="{x}" y="20" width="230" height="270" rx="12" fill="#1b1f27" stroke="{TONES["grey"]}"/>')
        d.text(x + 115, 50, name, size=16, weight=600, tone="teal")
        d.text(x + 115, 72, sub, size=12.5)
        if name == "Blue/green":
            d.box(x + 20, 100, 85, 90, "v1", "standby", tone="blue")
            d.box(x + 125, 100, 85, 90, "v2", "live", tone="green")
            d.text(x + 115, 215, "router: 100% → v2", size=13, tone="amber", mono=True)
        else:
            for j, t in enumerate(pods):
                d.box(x + 18 + j * 50, 110, 44, 70, "v2" if t == "green" else "v1", None, tone=t)
            if name == "Canary":
                d.text(x + 115, 210, "95% → v1   5% → v2", size=13, tone="amber", mono=True)
        d.text(x + 115, 262, note, size=11.5)
    return d
