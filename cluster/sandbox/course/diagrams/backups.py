"""Diagrams for the Backups topic (modules/12-backups.yaml)."""
from svg import Diagram, TONES, flow, table


def fig_321():
    d = Diagram(760, 250, "The 3-2-1 rule, on your own homelab")
    d.box(20, 50, 220, 90, "3 copies", "the live data +\ntwo backups", tone="blue")
    d.box(270, 50, 220, 90, "2 kinds of storage", "minipc's SSD and\na separate SSD (/mnt/ssd2)", tone="purple")
    d.box(520, 50, 220, 90, "1 off-site", "Backblaze B2: survives\nfire, theft, ransomware", tone="green")
    d.text(380, 190, "Your setup: nightly restic to B2 at night, then a 6:30am copy onto the second SSD.", size=13)
    d.text(380, 220, "A copy you have never restored from is a hope, not a backup.", size=13, tone="amber")
    return d


def fig_restic_snapshots():
    d = Diagram(760, 230, "restic snapshots: each one looks complete, but only new pieces are stored")
    for i, (day, new) in enumerate([("Mon", "all data: 2 GB"), ("Tue", "+ 40 MB changed"), ("Wed", "+ 12 MB changed"), ("Thu", "+ 30 MB changed")]):
        d.box(20 + i * 185, 30, 165, 70, "snapshot " + day, new, tone="green" if i == 0 else "teal")
    d.text(380, 150, "Retention: restic forget --keep-daily 7 --keep-weekly 4 --keep-monthly 12 --prune", size=13, mono=True)
    d.text(380, 190, "Encrypted before it leaves the machine: lose the password, lose the backups.", size=13, tone="amber")
    return d


def fig_rpo_rto():
    d = Diagram(760, 220, "RPO and RTO: how much you can lose, how long you can be down")
    d.line(40, 80, 720, 80, tone="grey", width=2)
    d.parts.append(f'<circle cx="220" cy="80" r="7" fill="{TONES["green"]}"/>')
    d.text(220, 60, "last good backup", size=12.5, tone="green")
    d.parts.append(f'<circle cx="420" cy="80" r="7" fill="{TONES["red"]}"/>')
    d.text(420, 60, "disaster", size=12.5, tone="red")
    d.parts.append(f'<circle cx="640" cy="80" r="7" fill="{TONES["blue"]}"/>')
    d.text(640, 60, "back up and running", size=12.5, tone="blue")
    d.arrow((228, 110), (412, 110), "RPO: data lost", tone="amber", both=True, label_dy=22)
    d.arrow((428, 110), (632, 110), "RTO: time down", tone="purple", both=True, label_dy=22)
    d.text(380, 195, "Nightly backups → RPO up to 24 h. A tested restore script → a small, known RTO.", size=13)
    return d
