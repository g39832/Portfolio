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
        self.parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{MONO if mono else SANS}" font-size="{size}" font-weight="{weight}" fill="{fill}"{st}>{esc(s)}</text>')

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
