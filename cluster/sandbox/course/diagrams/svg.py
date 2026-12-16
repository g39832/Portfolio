"""A tiny diagram kit: boxes, groups, arrows and text, drawn the same way in every lesson.

    d = Diagram(720, 300)
    a = d.box(40, 40, 160, 64, "Your laptop", "the client", tone="blue")
    b = d.box(500, 40, 160, 64, "A web server", "the server", tone="green")
    d.arrow(a, b, "request", side=-1)
    d.arrow(b, a, "response", side=1)
    d.save("client-server")        # -> static/img/client-server.svg

Boxes are referenced by the object box() returns; arrows start and end on box edges.
Colours match the course (static/app.css), on its own dark panel, so they read anywhere.
"""
import html, math, os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "static", "img")
BG, PANEL, INK, INK2, INK3, LINE = "#11141a", "#1b1f27", "#eceef2", "#aab1bd", "#7e8696", "#313744"
TONES = {"blue": "#8aa0ff", "green": "#6fd396", "amber": "#f2c46d", "red": "#ff7d95",
         "purple": "#c79bff", "teal": "#6fd0d8", "grey": "#7e8696"}
SANS = "Segoe UI, system-ui, -apple-system, Helvetica, Arial, sans-serif"
MONO = "Cascadia Code, Menlo, Consolas, monospace"


def esc(s):
    return html.escape(str(s))


class Box:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h

    @property
    def c(self):
        return self.x + self.w / 2, self.y + self.h / 2

    def edge(self, tx, ty):
        """Where a line from the centre towards (tx, ty) leaves this box."""
        cx, cy = self.c
        dx, dy = tx - cx, ty - cy
        if dx == 0 and dy == 0:
            return cx, cy
        s = min((self.w / 2) / abs(dx) if dx else math.inf, (self.h / 2) / abs(dy) if dy else math.inf)
        return cx + dx * s, cy + dy * s


class Diagram:
    def __init__(self, w, h, title=""):
        self.w, self.h, self.title, self.parts = w, h, title, []

    # ---- shapes ----
    def box(self, x, y, w, h, title, sub=None, tone="blue", mono=False, fill=None):
        col = TONES[tone]
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill or PANEL}" stroke="{col}" stroke-width="1.6"/>')
        lines = [title] if not sub else [title] + str(sub).split("\n")
        n = len(lines)
        top = y + h / 2 - (n - 1) * 9.5
        for i, t in enumerate(lines):
            first = i == 0
            self.parts.append(f'<text x="{x + w / 2}" y="{top + i * 19 + 5}" text-anchor="middle" font-family="{MONO if (mono and first) else SANS}" '
                              f'font-size="{15 if first else 12.5}" font-weight="{600 if first else 400}" fill="{INK if first else INK2}">{esc(t)}</text>')
        return Box(x, y, w, h)

    def group(self, x, y, w, h, label, tone="grey", dashed=True):
        col = TONES[tone]
        dash = ' stroke-dasharray="6 5"' if dashed else ""
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="none" stroke="{col}" stroke-width="1.3"{dash} opacity=".85"/>')
        self.parts.append(f'<text x="{x + 14}" y="{y + 20}" font-family="{SANS}" font-size="12.5" font-weight="600" letter-spacing=".06em" fill="{col}">{esc(label.upper())}</text>')
        return Box(x, y, w, h)

    def text(self, x, y, s, size=13, tone=None, anchor="middle", weight=400, mono=False, italic=False):
        fill = TONES[tone] if tone else INK2
        st = ' font-style="italic"' if italic else ""
        self.parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{MONO if mono else SANS}" font-size="{size}" font-weight="{weight}" fill="{fill}"{st} style="white-space:pre">{esc(s)}</text>')

    def line(self, x1, y1, x2, y2, tone="grey", dashed=False, width=1.4):
        dash = ' stroke-dasharray="5 5"' if dashed else ""
        self.parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{TONES[tone]}" stroke-width="{width}"{dash}/>')

    def arrow(self, a, b, label=None, tone="grey", side=0, dashed=False, both=False, label_dy=-8):
        """Arrow from box/point a to box/point b. side shifts it sideways (-1/+1) so two arrows can run in parallel."""
        pa = a.c if isinstance(a, Box) else a
        pb = b.c if isinstance(b, Box) else b
        dx, dy = pb[0] - pa[0], pb[1] - pa[1]
        ln = math.hypot(dx, dy) or 1
        ox, oy = -dy / ln * 9 * side, dx / ln * 9 * side
        sa = a.edge(pb[0] + ox, pb[1] + oy) if isinstance(a, Box) else pa
        sb = b.edge(pa[0] + ox, pa[1] + oy) if isinstance(b, Box) else pb
        x1, y1, x2, y2 = sa[0] + ox, sa[1] + oy, sb[0] + ox, sb[1] + oy
        col = TONES[tone]
        dash = ' stroke-dasharray="6 5"' if dashed else ""
        start = f' marker-start="url(#a-{tone})"' if both else ""
        self.parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="1.7"{dash} marker-end="url(#a-{tone})"{start}/>')
        if label:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            self.parts.append(f'<text x="{mx:.1f}" y="{my + label_dy:.1f}" text-anchor="middle" font-family="{SANS}" font-size="12.5" fill="{col}" '
                              f'paint-order="stroke" stroke="{BG}" stroke-width="5" stroke-linejoin="round">{esc(label)}</text>')

    def chip(self, x, y, s, tone="blue", mono=True):
        w = 9 + len(s) * (7.6 if mono else 7)
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w:.0f}" height="24" rx="6" fill="{BG}" stroke="{TONES[tone]}" stroke-width="1"/>')
        self.parts.append(f'<text x="{x + w / 2:.1f}" y="{y + 16.5}" text-anchor="middle" font-family="{MONO if mono else SANS}" font-size="13" fill="{TONES[tone]}">{esc(s)}</text>')
        return w

    # ---- output ----
    def svg(self):
        markers = "".join(f'<marker id="a-{t}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                          f'<path d="M0 0 10 5 0 10z" fill="{c}"/></marker>' for t, c in TONES.items())
        title = f"<title>{esc(self.title)}</title>" if self.title else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img">{title}'
                f'<defs>{markers}</defs><rect width="100%" height="100%" rx="12" fill="{BG}"/>' + "".join(self.parts) + "</svg>\n")

    def save(self, name):
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8") as f:
            f.write(self.svg())
        return name


# ---- ready-made layouts: most diagrams are one of these, filled in with words ----
def _lines(s):
    return str(s).split("\n")


def flow(title, steps, w=760, h=None, note=None, top=None, bw=None, bh=84, gap=None, labels=None, loop=None):
    """Boxes left to right with arrows between them. steps = [(title, sub, tone), ...].
    labels = words on each arrow; loop = text for a dashed arrow from the last box back to the first."""
    n = len(steps)
    y0 = top if top is not None else (40 if loop else 36)
    h = h or (y0 + bh + (74 if loop else 0) + (64 if note else 36))
    gap = gap if gap is not None else (46 if n <= 4 else 30)
    if labels:   # room for the words on the arrows
        gap = max(gap, max(len(x or "") for x in labels) * 7 + 18)
    bw = bw or min(190, (w - 40 - gap * (n - 1)) / n)
    x0 = (w - (n * bw + (n - 1) * gap)) / 2
    y = y0
    d = Diagram(w, h, title)
    prev = None
    boxes = []
    for i, (t, s, tone) in enumerate(steps):
        b = d.box(x0 + i * (bw + gap), y, bw, bh, t, s, tone=tone)
        if prev:
            d.arrow(prev, b, labels[i - 1] if labels and i - 1 < len(labels) else None)
        prev = b
        boxes.append(b)
    if loop:
        a, z = boxes[0], boxes[-1]
        yy = y + bh + 34
        d.parts.append(f'<path d="M{z.x + z.w / 2} {y + bh} V{yy} H{a.x + a.w / 2} V{y + bh + 4}" fill="none" stroke="{TONES["teal"]}" '
                       f'stroke-width="1.6" stroke-dasharray="6 5" marker-end="url(#a-teal)"/>')
        d.text(w / 2, yy + 20, loop, size=13, tone="teal")
    if note:
        d.text(w / 2, h - 22, note, size=13)
    return d, boxes


def stack(title, layers, w=760, note=None, lw=None, top=24, lh=52, side=None):
    """Layers on top of each other (first = top). layers = [(title, sub, tone), ...]; side = text right of each."""
    n = len(layers)
    h = top + n * (lh + 10) + (50 if note else 20)
    d = Diagram(w, h, title)
    lw = lw or (w - 80 if not side else 420)
    x = 40
    for i, (t, s, tone) in enumerate(layers):
        y = top + i * (lh + 10)
        d.parts.append(f'<rect x="{x}" y="{y}" width="{lw}" height="{lh}" rx="9" fill="{TONES[tone]}" opacity=".14" stroke="{TONES[tone]}" stroke-width="1.3"/>')
        d.text(x + 18, y + lh / 2 + (-2 if s else 5), t, size=15, weight=600, tone=tone, anchor="start")
        if s:
            d.text(x + 18, y + lh / 2 + 16, s, size=12.5, anchor="start")
        if side and i < len(side) and side[i]:
            d.text(x + lw + 20, y + lh / 2 + 5, side[i], size=12.5, anchor="start")
    if note:
        d.text(w / 2, h - 18, note, size=13)
    return d


def compare(title, left, right, w=760, note=None, rows=None):
    """Two columns side by side. left/right = (heading, tone, [lines...])."""
    rows = rows or max(len(left[2]), len(right[2]))
    h = 110 + rows * 30 + (40 if note else 10)
    d = Diagram(w, h, title)
    cw = (w - 60) / 2
    for i, (head, tone, items) in enumerate((left, right)):
        x = 20 + i * (cw + 20)
        d.parts.append(f'<rect x="{x}" y="20" width="{cw}" height="{h - 30 - (40 if note else 0)}" rx="12" fill="{PANEL}" stroke="{TONES[tone]}" stroke-width="1.5"/>')
        d.text(x + cw / 2, 52, head, size=16, weight=600, tone=tone)
        d.line(x + 20, 68, x + cw - 20, 68, tone=tone)
        for j, it in enumerate(items):
            d.text(x + 24, 98 + j * 30, it, size=13.5, anchor="start", tone=None)
    if note:
        d.text(w / 2, h - 18, note, size=13)
    return d


def cycle(title, steps, w=760, h=380, center=None, note=None, r=None):
    """Boxes around a circle, each arrowing to the next (a loop). steps = [(title, sub, tone), ...]."""
    d = Diagram(w, h, title)
    n = len(steps)
    cx, cy = w / 2, (h - (30 if note else 0)) / 2 + 4
    r = r or min(cx - 110, cy - 52)
    rx = r * 1.55
    bw, bh = 150, 64
    boxes = []
    for i, (t, s, tone) in enumerate(steps):
        a = -math.pi / 2 + 2 * math.pi * i / n
        x, y = cx + rx * math.cos(a) - bw / 2, cy + r * math.sin(a) - bh / 2
        boxes.append(d.box(x, y, bw, bh, t, s, tone=tone))
    for i in range(n):
        d.arrow(boxes[i], boxes[(i + 1) % n], tone="grey")
    if center:
        lines = _lines(center)
        for j, ln in enumerate(lines):
            d.text(cx, cy - (len(lines) - 1) * 10 + j * 20 + 5, ln, size=14 if j == 0 else 12.5, weight=600 if j == 0 else 400, tone="teal" if j == 0 else None)
    if note:
        d.text(w / 2, h - 16, note, size=13)
    return d


def table(title, head, rows, w=760, widths=None, tones=None, note=None):
    """A small drawn table: head = [..], rows = [[..], ..]. tones colours each row's first cell."""
    n = len(head)
    widths = widths or [(w - 40) / n] * n
    rh = 34
    h = 40 + rh * (len(rows) + 1) + (44 if note else 16)
    d = Diagram(w, h, title)
    y = 24
    x = 20
    d.parts.append(f'<rect x="20" y="{y}" width="{sum(widths)}" height="{rh}" rx="6" fill="{PANEL}"/>')
    for i, hd in enumerate(head):
        d.text(x + 14, y + 22, hd, size=13, weight=600, anchor="start", tone="blue")
        x += widths[i]
    for r_, row in enumerate(rows):
        y += rh
        x = 20
        d.line(20, y, 20 + sum(widths), y, tone="grey")
        for i, cell in enumerate(row):
            tone = (tones[r_] if tones else None) if i == 0 else None
            d.text(x + 14, y + 22, cell, size=13, anchor="start", tone=tone, weight=600 if i == 0 else 400, mono=cell.startswith("$") or cell.startswith("`"))
            x += widths[i]
    if note:
        d.text(w / 2, h - 16, note, size=13)
    return d
