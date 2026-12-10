"""Diagrams for the Networking topic's in-depth chapters (modules/04-net.yaml)."""
from svg import Diagram, TONES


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
