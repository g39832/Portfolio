"""Diagrams for the Infrastructure-as-code topic (modules/10-iac.yaml)."""
from svg import Diagram, TONES, flow, stack, compare, cycle, table


def fig_imperative_declarative():
    d = Diagram(760, 300, "Two ways to set up a server")
    d.group(20, 30, 350, 230, "imperative: the steps", tone="amber", dashed=False)
    for i, s in enumerate(("1. create the VM", "2. open port 443", "3. install nginx", "4. copy the config")):
        d.text(40, 76 + i * 30, s, size=14, mono=True, anchor="start")
    d.text(195, 222, "run it twice → two VMs, errors", size=12.5, tone="red")
    d.text(195, 242, "skip a step → nobody knows", size=12.5, tone="red")
    d.group(390, 30, 350, 230, "declarative: the end result", tone="green", dashed=False)
    for i, s in enumerate(("1 VM named web", "port 443 open", "nginx installed", "config = this file")):
        d.text(410, 76 + i * 30, s, size=14, mono=True, anchor="start")
    d.text(565, 222, "run it twice → nothing changes", size=12.5, tone="green")
    d.text(565, 242, "the tool works out the steps", size=12.5, tone="green")
    d.text(380, 288, "IaC tools (OpenTofu, Ansible, Kubernetes YAML) are declarative and idempotent.", size=12.5)
    return d


def fig_tofu_loop():
    d = Diagram(760, 330, "OpenTofu: code, state and the real world")
    code = d.box(20, 40, 180, 80, "your .tf files", "what you want", tone="blue")
    state = d.box(20, 200, 180, 80, "terraform.tfstate", "what tofu made\nlast time", tone="amber")
    plan = d.box(290, 110, 170, 90, "tofu plan", "compare all three,\nlist the changes", tone="purple")
    apply = d.box(540, 40, 200, 80, "tofu apply", "make the changes,\nupdate the state", tone="green")
    real = d.box(540, 200, 200, 80, "the real world", "VMs, DNS, files…", tone="grey")
    d.arrow(code, plan)
    d.arrow(state, plan)
    d.arrow(real, plan, "refresh", tone="grey")
    d.arrow(plan, apply, "you approve")
    d.arrow(apply, real, "", tone="green")
    d.text(380, 316, "+ create   ~ change in place   - destroy   -/+ replace", size=13.5, mono=True)
    return d


def fig_idempotence():
    from svg import compare
    return compare("Idempotent: running it twice is the same as running it once", (
        "A plain script", "red", ["echo 'vm.swappiness=10' >> sysctl.conf", "run 1: adds the line", "run 2: adds it AGAIN", "run 3: three copies…", "(drift and mess)"]),
        ("An Ansible task", "green", ["lineinfile: line=vm.swappiness=10", "run 1: changed (adds it)", "run 2: ok (already there)", "run 3: ok", "(safe to run any time)"]),
        note="Describe the END STATE, not the steps. The tool works out what (if anything) to change.")


def fig_ansible_flow():
    d = Diagram(760, 320, "Ansible: one control machine, SSH to every server, no agent")
    c = d.box(20, 110, 190, 80, "your machine", "playbook.yml +\ninventory", tone="blue")
    for i, (n, ip) in enumerate([("raspberrypi", "192.168.1.35"), ("pi2", "192.168.1.36"), ("minipc", "192.168.1.39")]):
        b = d.box(480, 20 + i * 95, 250, 70, n, ip + "  → ok / changed", tone="green")
        d.arrow(c, b, "ssh" if i == 1 else None, tone="green")
    d.text(380, 308, "Each task runs on every host in the group, in order. Output says ok (already right) or changed.", size=12.5)
    return d
