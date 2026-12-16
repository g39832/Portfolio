"""Diagrams for the Networking topic's in-depth chapters (modules/04-net.yaml)."""
from svg import Diagram, TONES, flow, stack, compare, cycle, table


def fig_net_layers():
    d = Diagram(760, 340, "Layers: each one wraps the one above it")
    rows = [("Application", "HTTP: GET /blog", "the message your program sends", "blue", 0),
            ("Transport", "TCP: port 51344 → 443", "which program on each computer", "purple", 1),
            ("Internet", "IP: 192.168.1.20 → 172.67.210.186", "which computer, across many networks", "green", 2),
            ("Link", "Ethernet / Wi-Fi: MAC → MAC", "the next hop on this wire or radio", "amber", 3)]
    for name, hdr, sub, tone, i in rows:
        y = 30 + i * 62
        d.text(20, y + 30, name, size=14, weight=600, anchor="start", tone=tone)
        x = 140 + (3 - i) * 0
        w = 600 - i * 0
        d.parts.append(f'<rect x="{140 + i * 0}" y="{y}" width="{600}" height="48" rx="8" fill="none" stroke="{TONES[tone]}" stroke-width="1.5"/>')
        d.text(150 + i * 0, y + 21, hdr, size=13, anchor="start", mono=True, tone=tone)
        d.text(150, y + 39, sub, size=12, anchor="start")
    # the packet
    y = 290
    parts = [("MAC", "amber", 80), ("IP", "green", 80), ("TCP", "purple", 80), ("HTTP data", "blue", 260)]
    x = 140
    for label, tone, w in parts:
        d.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="34" rx="5" fill="{TONES[tone]}" opacity=".25" stroke="{TONES[tone]}"/>')
        d.text(x + w / 2, y + 22, label, size=13, mono=True, tone=tone, weight=600)
        x += w + 4
    d.text(20, y + 22, "On the wire:", size=13, anchor="start", weight=600)
    return d


def fig_tcp_handshake():
    d = Diagram(760, 340, "TCP: a three-way handshake, then data, then goodbye")
    d.box(30, 20, 200, 50, "Client  (port 51344)", tone="blue")
    d.box(530, 20, 200, 50, "Server  (port 443)", tone="green")
    d.line(130, 74, 130, 330, tone="blue", dashed=True)
    d.line(630, 74, 630, 330, tone="green", dashed=True)
    msgs = [("SYN: can we talk?", 1, "blue"), ("SYN-ACK: yes, can you hear me?", -1, "green"), ("ACK: yes. Connected.", 1, "blue"),
            ("data: GET / …", 1, "blue"), ("data: 200 OK + page", -1, "green"), ("FIN / ACK: done, goodbye", 1, "grey")]
    for i, (m, dirn, tone) in enumerate(msgs):
        y = 100 + i * 38
        a, b = ((130, y), (630, y + 14)) if dirn == 1 else ((630, y), (130, y + 14))
        d.arrow(a, b, tone=tone)
        d.text(380, y - 1, m, size=13, tone=tone)
    d.text(380, 334, "UDP skips all of this: it just sends packets and hopes (DNS, video calls, games).", size=12.5)
    return d


def fig_ssh_keys():
    d = Diagram(760, 340, "SSH key login: prove you hold the private key, never send it")
    lap = d.group(20, 30, 300, 220, "your laptop", tone="blue")
    priv = d.box(40, 160, 260, 64, "~/.ssh/id_ed25519", "PRIVATE key: never leaves\nthis machine, chmod 600", tone="red", mono=True)
    pub = d.box(40, 70, 260, 64, "~/.ssh/id_ed25519.pub", "public key: safe to share", tone="green", mono=True)
    srv = d.group(440, 30, 300, 220, "the Pi (server)", tone="green")
    auth = d.box(460, 70, 260, 64, "~/.ssh/authorized_keys", "public keys allowed to log in\nas this user", tone="green", mono=True)
    hk = d.box(460, 160, 260, 64, "host key", "proves the server is really\nthe Pi (known_hosts)", tone="amber")
    d.arrow(pub, auth, "copied once (ssh-copy-id)", tone="green")
    d.text(380, 276, "At login the Pi sends a challenge, your private key signs it, the Pi checks it with your public key.", size=12.5, tone="purple")
    d.text(380, 298, "Like a padlock and its key: you hand out padlocks (public keys); only your key (private) opens them.", size=12.5)
    d.text(380, 320, "A password can be guessed or phished. A 256-bit key can't be guessed.", size=12.5)
    return d


def fig_dns_resolve():
    d = Diagram(760, 330, "A DNS lookup: ask your resolver, it asks around, then remembers")
    you = d.box(20, 130, 140, 64, "your laptop", "what's blog.x.com?", tone="teal")
    res = d.box(270, 130, 160, 64, "resolver", "Pi-hole / 1.1.1.1\n(has a cache)", tone="blue")
    root = d.box(500, 20, 240, 54, "root servers", "\"ask the .com servers\"", tone="grey")
    tld = d.box(500, 135, 240, 54, ".com servers", "\"ask x.com's name servers\"", tone="grey")
    auth = d.box(500, 250, 240, 54, "x.com's name servers", "\"blog.x.com = 203.0.113.9\"", tone="green")
    d.arrow(you, res, "1", side=-1)
    d.arrow(res, you, "6: the answer", side=-1, tone="green", label_dy=22)
    d.arrow(res, root, "2")
    d.arrow(res, tld, "3")
    d.arrow(res, auth, "4")
    d.text(350, 240, "5: saved for the TTL", size=12.5, tone="blue")
    d.text(350, 258, "(next ask = instant)", size=12.5, tone="blue")
    return d


def fig_route_decision():
    d = Diagram(760, 300, "Where does a packet go? Check the routing table")
    p = d.box(20, 110, 150, 64, "packet to", "8.8.8.8", tone="teal", mono=True)
    q = d.box(240, 110, 190, 64, "in my own network?", "192.168.1.0/24", tone="blue")
    a = d.box(520, 30, 220, 64, "yes: send directly", "to that device on the LAN", tone="green")
    b = d.box(520, 190, 220, 64, "no: default route", "to the gateway (router)\n192.168.1.1", tone="amber")
    d.arrow(p, q)
    d.arrow(q, a, "match", tone="green")
    d.arrow(q, b, "no match", tone="amber")
    d.text(380, 285, "ip route shows the table · the most specific match wins · 'default' matches everything else", size=12.5)
    return d


def fig_cidr():
    d = Diagram(760, 300, "Reading 192.168.1.0/24: the first 24 bits name the network, the rest name the device")
    bits = ["11000000", "10101000", "00000001", "00000000"]
    nums = ["192", "168", "1", "0"]
    for i in range(4):
        x = 40 + i * 175
        tone = "blue" if i < 3 else "green"
        d.parts.append(f'<rect x="{x}" y="50" width="160" height="56" rx="8" fill="{TONES[tone]}" opacity=".15" stroke="{TONES[tone]}"/>')
        d.text(x + 80, 76, nums[i], size=16, weight=600, tone=tone)
        d.text(x + 80, 96, bits[i], size=13, mono=True)
    d.text(285, 135, "network part (24 bits): the same for every device here", size=13, tone="blue")
    d.text(645, 135, "host part (8 bits)", size=13, tone="green")
    from svg import Diagram as _D
    rows = [("/24", "256 addresses", "a home network"), ("/16", "65,536", "the k3s pod network 10.42.0.0/16"), ("/32", "1", "exactly one address")]
    for i, (c, n, ex) in enumerate(rows):
        y = 180 + i * 34
        d.text(120, y, c, size=14, mono=True, tone="amber", weight=600)
        d.text(260, y, n, size=13)
        d.text(520, y, ex, size=13)
    d.text(380, 290, "Bigger number after the slash = smaller network. Each step of 1 halves it.", size=13)
    return d


def fig_nat():
    d = Diagram(760, 310, "NAT: your router swaps addresses so many devices share one public IP")
    for i, (n, ip) in enumerate([("laptop", "192.168.1.20"), ("phone", "192.168.1.21"), ("Pi 5", "192.168.1.35")]):
        d.box(20, 30 + i * 80, 150, 60, n, ip, tone="teal")
    r = d.box(300, 100, 170, 80, "router", "keeps a table:\ninside ↔ outside", tone="amber")
    net = d.box(590, 100, 150, 80, "internet", "sees only\n203.0.113.7", tone="grey")
    for i in range(3):
        d.arrow((170, 60 + i * 80), r, tone="teal")
    d.arrow(r, net, "source NAT out", tone="amber", side=-1)
    d.arrow(net, r, "port forward in", tone="purple", side=-1, label_dy=18)
    d.text(380, 292, "Out: router rewrites the sender to its public IP. In: a port forward sends :443 to one inside device.", size=12.5)
    return d


def fig_firewall_rules():
    d = Diagram(760, 320, "A firewall reads its rules top to bottom: the first match decides")
    pkt = d.box(20, 110, 140, 64, "packet in", "TCP to port 22\nfrom 192.168.1.20", tone="teal")
    rules = [("1. allow established", "replies to your own traffic", "grey"), ("2. allow tcp 22 from 192.168.1.0/24", "SSH from home ✓ match", "green"),
             ("3. allow tcp 443", "web, from anywhere", "grey"), ("default: drop", "everything else", "red")]
    for i, (t, s, tone) in enumerate(rules):
        d.box(230, 20 + i * 66, 330, 56, t, s, tone=tone, mono=True)
    d.arrow(pkt, (228, 113), tone="teal")
    d.box(610, 95, 130, 56, "accepted", "rule 2", tone="green")
    d.arrow((562, 113), (608, 123), tone="green")
    d.text(380, 306, "Order matters: a broad 'allow' above a 'deny' wins. Kubernetes NetworkPolicies are the same idea, per pod.", size=12.5)
    return d


def fig_home_vpc():
    d = Diagram(760, 320, "Your home is a tiny VPC: one network, a public door, private rooms")
    d.group(150, 20, 590, 270, "your home network 192.168.1.0/24 (a VPC)", tone="blue")
    net = d.box(10, 120, 110, 64, "internet", None, tone="grey")
    r = d.box(170, 120, 130, 64, "router", "NAT + firewall\n= the gateway", tone="amber")
    d.group(330, 50, 390, 100, "public-facing", tone="green")
    d.group(330, 170, 390, 100, "private: no way in from outside", tone="purple")
    d.box(350, 80, 170, 56, "Cloudflare tunnel", "only exposed path", tone="green")
    d.box(350, 200, 110, 56, "Pi 5", None, tone="purple")
    d.box(470, 200, 110, 56, "pi2", None, tone="purple")
    d.box(590, 200, 110, 56, "minipc", None, tone="purple")
    d.arrow(net, r)
    d.arrow(r, (348, 108), tone="green")
    d.text(380, 310, "In AWS the same pieces are called VPC, subnets, internet gateway, NAT gateway and security groups.", size=12.5)
    return d


def fig_request_path():
    from svg import flow
    d, _ = flow("One request through your cluster, layer by layer", [
        ("DNS", "name → IP", "teal"), ("Node IP:port", "NodePort\n30410", "blue"), ("Service", "picks a\nready pod", "purple"),
        ("Pod IP", "10.42.x.x", "green"), ("Container", "the app\non port 8080", "green")],
        note="When it breaks, test each hop from the left: dig, curl the node, kubectl get endpoints, curl the pod, kubectl logs.")
    return d


def fig_https():
    d = Diagram(760, 320, "HTTPS = HTTP inside a TLS tunnel")
    c = d.box(20, 40, 160, 240, "browser", None, tone="teal")
    s = d.box(580, 40, 160, 240, "server", None, tone="green")
    steps = [("hello: I speak TLS 1.3", "teal", 1), ("certificate: I'm x.com (signed by a CA)", "green", -1),
             ("keys agreed: now everything is encrypted", "amber", 1), ("GET /blog HTTP/1.1  (encrypted)", "blue", 1), ("200 OK + the page  (encrypted)", "blue", -1)]
    for i, (t, tone, dirn) in enumerate(steps):
        y = 75 + i * 44
        a, b = ((182, y), (578, y)) if dirn == 1 else ((578, y), (182, y))
        d.arrow(a, b, t, tone=tone)
    d.text(380, 305, "The browser checks the certificate's name and signer. Wrong or expired → the red warning page.", size=12.5)
    return d
