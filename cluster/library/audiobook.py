"""Book Scout audiobooks: every book turned into chapters of real audio, made ahead on the server.

How it works
  1. script(): the book is read once into chapters -> paragraphs -> sentences, in reading order
     (EPUB spine + table of contents, or PDF pages + outline). Project Gutenberg licence text,
     contents pages and footnote markers are left out. Kept as script-vN.json next to the audio.
  2. The builder (one background thread) makes the voice for every sentence with Kokoro (each
     sentence is cached in BOOKS/.tts, shared with the old sentence player) and joins a chapter's
     sentences into ONE mp3 with short pauses between paragraphs. Kokoro writes plain constant-
     bitrate MP3 frames, so joining frames gives a file a phone can seek in exactly, and every
     sentence's start time is known to the millisecond (frame count x 24 ms).
  3. The reader plays one file per chapter: no gaps between sentences, real rewind / fast-forward,
     accurate time left. A chapter that isn't joined yet is played sentence by sentence and
     switches to the file as soon as it exists.

Files: BOOKS/.audiobook/<book id>/script-vN.json and <voice>/cNNN-<hash>.mp3 + .json
"""
import hashlib, json, os, re, threading, time, traceback, urllib.parse, zipfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

SCRIPT_V = 2           # bump when the text rules below change: scripts (and audio) are made again
CPS = 15.0             # characters of text per second of speech at 1x (measured on Kokoro voices)
# Extra silence (on top of the voice's own breath at the end of each piece), the way a narrator paces it:
# none inside a paragraph, a beat between paragraphs, longer after a heading or a scene break.
GAP = {"": 0, "p": 0.35, "h": 0.8, "s": 1.3, "start": 0.6}
PARA = 700             # a whole paragraph goes to the voice in one piece (up to this long), so the tone
                       # carries across its sentences like a person reading, instead of resetting each sentence

# ------------------------------------------------------------------ text: same rules as the reader had
BLOCK = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "blockquote", "pre", "dt", "dd", "figcaption"}
HEAD = {"h1", "h2", "h3", "h4", "h5", "h6"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
PG_IDS = {"pg-header", "pg-footer", "pg-machine-header", "pg-start-separator", "pg-end-separator"}
UNREADABLE = re.compile(r"Project Gutenberg|\*\*\* ?(START|END) OF|gutenberg\.org|Release date:|Credits:|Language: English", re.I)
THE_END = re.compile(r"\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG", re.I)
CONTENTS = re.compile(r"^\s*(table of )?contents(\s*\([^)]*\))?\s*$|^\s*list of (illustrations|figures|tables)\s*$", re.I)

SAY = {"Cthulhu": "Kuh-THOO-loo", "R'lyeh": "Rlyeh", "Nyarlathotep": "Nyar-LATH-oh-tep", "Yog-Sothoth": "Yog SOTH-oth",
       "Azathoth": "AZ-uh-thoth", "Shub-Niggurath": "Shub NIG-ur-ath", "Necronomicon": "Neck-roh-NOM-ih-con",
       "Rorschach": "Ror-shock", "Sarasti": "Sah-RAH-stee", "qntm": "Q N T M", "Kubernetes": "Koo-ber-NET-eez",
       "kubectl": "cube control", "nginx": "engine X", "sudo": "soo-doo", "GUI": "gooey", "YAML": "yammel", "JSON": "jay-son",
       "SQL": "sequel", "SQLite": "sequel light", "macOS": "mac O S", "iOS": "eye O S", "GitHub": "Git Hub",
       "PostgreSQL": "post gress Q L", "README": "read me", "regex": "rej-ex", "stdin": "standard in",
       "stdout": "standard out", "stderr": "standard error", "etc.": "et cetera"}
SAY_RE = re.compile(r"(^|[^\w'-])(" + "|".join(re.escape(k) for k in SAY) + r")(?=$|[^\w'-])")
TITLES = {"Mr": "Mister", "Mrs": "Missus", "Ms": "Miz", "Dr": "Doctor", "Prof": "Professor", "Capt": "Captain",
          "Lt": "Lieutenant", "Sgt": "Sergeant", "Gen": "General", "Col": "Colonel", "Rev": "Reverend",
          "Hon": "Honorable", "Jr": "Junior", "Sr": "Senior", "St": "Saint"}
ABBR = {"fig": "figure ", "ch": "chapter ", "vol": "volume ", "p": "page ", "pp": "pages ", "ed": "edition ", "eq": "equation "}


def roman(r):
    v = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    n = 0
    for i, ch in enumerate(r):
        a, b = v[ch], v.get(r[i + 1], 0) if i + 1 < len(r) else 0
        n += -a if a < b else a
    return n


def _title_case(m):
    return re.sub(r"(^|\s)\w", lambda c: c.group(0).upper(), m.group(0).lower())


def speakable(t):
    """Text the way a person would read it out: no footnote marks, abbreviations spelled out, pauses for brackets."""
    t = re.sub(r"\s+", " ", t or "").strip()
    if not t:
        return ""
    t = re.sub(r"\[(?:\d+|[a-z]|\*|†|‡|note \d+)\]", "", t, flags=re.I)
    t = re.sub(r"[†‡¶§]+", "", t)
    t = re.sub(r"https?://\S+|www\.\S+", "a web link", t)
    t = re.sub(r"\b(Mr|Mrs|Ms|Dr|Prof|Capt|Lt|Sgt|Gen|Col|Rev|Hon|Jr|Sr|St)\.(?=\s)", lambda m: TITLES[m.group(1)], t)
    t = re.sub(r"\be\.g\.,?", "for example,", t, flags=re.I)
    t = re.sub(r"\bi\.e\.,?", "that is,", t, flags=re.I)
    t = re.sub(r"\bvs?\.(?=\s)", "versus", t, flags=re.I)
    t = re.sub(r"\bcf\.(?=\s)", "compare", t, flags=re.I)
    t = re.sub(r"\bapprox\.(?=\s)", "about", t, flags=re.I)
    t = re.sub(r"\bNo\.\s?(?=\d)", "number ", t)
    t = re.sub(r"\b(fig|ch|vol|pp?|ed|eq)\.\s?(?=\d)", lambda m: ABBR[m.group(1).lower()], t, flags=re.I)
    t = re.sub(r"\b(chapter|part|book|section|act|scene|volume|letter)\s+([IVXLC]+)\b\.?",
               lambda m: f"{m.group(1)} {roman(m.group(2).upper())}.", t, flags=re.I)
    t = re.sub(r"^([IVXLC]{1,7})\.\s", lambda m: f"{roman(m.group(1))}. ", t)
    t = re.sub(r"\b([A-Z]{2,}(?:[\s'’-]+[A-Z]{2,})+)\b", _title_case, t)           # SHOUTED HEADINGS
    t = re.sub(r"\b[A-Z]{5,}\b", lambda m: m.group(0)[0] + m.group(0)[1:].lower(), t)  # a lone shouted word
    t = re.sub(r"\b([A-Z]+)-0(\d+)\b", lambda m: f"{m.group(1)} zero {' '.join(m.group(2))}", t)  # SCP-055
    t = re.sub(r"(\d)\s?%", r"\1 percent", t)
    t = re.sub(r"(\d)\s?°\s?([CF])\b", lambda m: f"{m.group(1)} degrees {'Celsius' if m.group(2) == 'C' else 'Fahrenheit'}", t)
    t = re.sub(r"(\d)\s?[×x]\s?(\d)", r"\1 by \2", t)
    t = re.sub(r"\s&\s", " and ", t)
    t = re.sub(r"\band/or\b", "and or", t)
    t = re.sub(r"~(?=\d)", "about ", t)
    t = re.sub(r"#\s?(?=\d|:)", "number ", t)
    t = re.sub(r"\b(zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|"
               r"fifty|hundred|thousand)\s*\(\d[\d,.]*\)", r"\1", t, flags=re.I)
    t = SAY_RE.sub(lambda m: m.group(1) + SAY[m.group(2)], t)
    t = re.sub(r"\s*[(\[]\s*", ", ", t)
    t = re.sub(r"\s*[)\]]\s*(?=[.,;:!?])", "", t)
    t = re.sub(r"\s*[)\]]\s*", ", ", t)
    t = re.sub(r"\s*(—|–|--)\s*", ", ", t)
    t = re.sub(r",\s*,", ",", t)
    t = re.sub(r",\s*([.;:!?])", r"\1", t)
    t = re.sub(r"^,\s*", "", t)
    t = re.sub(r"\s+,", ",", t)
    t = t.strip()
    if t and not re.search(r"[.!?;:\"”’)]$", t):
        t += "."  # a heading or list item: pause after it
    return t if re.search(r"\w", t) else ""


SPLIT = re.compile(r"([.!?;:][\"”’)\]]*)\s+(?=[\"“‘(]?[A-Z0-9])")


def sentences(t, max_len=PARA):
    """Whole sentences, joined up to max_len characters (Kokoro sounds best with whole sentences)."""
    t = speakable(t)
    if not t:
        return []
    bits = SPLIT.split(t)
    raw = [bits[i] + (bits[i + 1] if i + 1 < len(bits) else "") for i in range(0, len(bits), 2)]
    parts = []
    for p in raw:  # never split inside "H. P. Lovecraft"
        if parts and re.search(r"(^|\s)[A-Z]\.$", parts[-1]):
            parts[-1] += " " + p
        else:
            parts.append(p)
    out, buf = [], ""
    for p in parts:
        p += " "
        if buf and len(buf + p) > max_len:
            out.append(buf.strip()); buf = p
        else:
            buf += p
    if buf.strip():
        out.append(buf.strip())
    res = []
    for s in out:
        if len(s) <= max_len:
            res.append(s)
        else:  # one enormous sentence: cut at commas or spaces
            lim = max_len - 40
            while len(s) > max_len:
                cut = max(s.rfind(", ", 0, lim), s.rfind("; ", 0, lim))
                if cut < lim // 3:
                    cut = s.rfind(" ", 0, lim)
                if cut < 60:
                    cut = lim
                res.append(s[:cut + 1].strip()); s = s[cut + 1:].strip()
            if s:
                res.append(s)
    return res


def hlevel(el):
    """1-6 for a heading: <h2>, or Project Gutenberg's <p class="ph2"> headings. 0 for normal text."""
    if el.tag in HEAD:
        return int(el.tag[1])
    m = re.search(r"\bph([1-6])\b", el.attrs.get("class", ""))
    return int(m.group(1)) if m and len(raw_text(el)) < 120 else 0


def key_of(text):
    """The first letters of a paragraph: lets the reader find the paragraph on the page."""
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())[:24]


# ------------------------------------------------------------------ a small HTML tree (stdlib only)
class Node:
    __slots__ = ("tag", "attrs", "kids", "parent", "order", "last")

    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.kids, self.parent, self.order, self.last = tag, attrs, [], parent, 0, 0


class Tree(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {}, None); self.cur = self.root; self.n = 0
        self.feed(text); self.close()
        self._number(self.root)

    def _add(self, tag, attrs):
        tag = tag.lower().split(":")[-1]
        n = Node(tag, {k.lower(): (v or "") for k, v in attrs}, self.cur)
        self.cur.kids.append(n)
        return n

    def handle_starttag(self, tag, attrs):
        n = self._add(tag, attrs)
        if n.tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self._add(tag, attrs)

    def handle_endtag(self, tag):
        tag = tag.lower().split(":")[-1]
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, d):
        self.cur.kids.append(d)

    def _number(self, node):  # document order, and the last order inside each element
        stack = [(node, False)]
        while stack:
            n, done = stack.pop()
            if done:
                n.last = self.n; continue
            self.n += 1; n.order = self.n
            stack.append((n, True))
            for k in reversed(n.kids):
                if isinstance(k, Node):
                    stack.append((k, False))


def walk(n):
    stack = [n]
    while stack:
        x = stack.pop()
        yield x
        stack.extend(k for k in reversed(x.kids) if isinstance(k, Node))


def raw_text(n):
    out = []
    stack = [n]
    while stack:
        x = stack.pop()
        if isinstance(x, str):
            out.append(x)
        elif x.tag not in ("script", "style"):
            stack.extend(reversed(x.kids))
    return "".join(out)


def _skip(n):
    cls = " " + n.attrs.get("class", "") + " "
    href = n.attrs.get("href", "")
    return (n.tag in ("sup", "rt", "rp", "script", "style") or any(f" {c} " in cls for c in ("footnote", "noteref", "pagenum", "pagebreak"))
            or "noteref" in n.attrs.get("epub:type", "") or (n.tag == "a" and (href.startswith("#fn") or "#note" in href)))


def spoken_text(n):
    """What's read out from one paragraph (the reader's elText rules)."""
    if n.tag == "pre":
        return "There's a code example here."
    out = []
    stack = [n]
    while stack:
        x = stack.pop()
        if isinstance(x, str):
            out.append(x)
        elif x is n or not _skip(x):
            stack.extend(reversed(x.kids))
    return "".join(out)


def _in_pg(n):
    while n is not None:
        if n.attrs.get("id") in PG_IDS or "pg-boilerplate" in n.attrs.get("class", ""):
            return True
        n = n.parent
    return False


def leaf_blocks(tree):
    """Paragraphs in reading order, chosen exactly like the reader's blocksOf() so indexes match."""
    body = next((n for n in walk(tree.root) if n.tag == "body"), tree.root)
    has_block = {}
    for n in reversed(list(walk(body))):  # children before parents
        has_block[id(n)] = any(isinstance(k, Node) and (k.tag in BLOCK or has_block.get(id(k))) for k in n.kids)
    els = [n for n in walk(body) if n.tag in BLOCK and not has_block[id(n)] and not _in_pg(n) and len(raw_text(n).strip()) > 1]
    if not els and not any(_in_pg(n) for n in walk(body) if n.attrs.get("id") in PG_IDS):
        els = [body]
    return body, els


# ------------------------------------------------------------------ the book -> chapters
def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _join(base, href):
    href = urllib.parse.unquote(href.split("#")[0])
    return os.path.normpath(os.path.join(base, href)).replace("\\", "/").lstrip("./") if href else ""


def epub_parts(path):
    """[(spine index, file name in zip, linear)], [(file, fragment, label)] in contents order."""
    z = zipfile.ZipFile(path)
    cont = ET.fromstring(z.read("META-INF/container.xml"))
    opf_path = next(e.get("full-path") for e in cont.iter() if _local(e.tag) == "rootfile")
    opf = ET.fromstring(z.read(opf_path))
    base = os.path.dirname(opf_path)
    items, nav, ncx = {}, None, None
    for e in opf.iter():
        if _local(e.tag) == "item":
            items[e.get("id")] = (e.get("href") or "", e.get("media-type") or "", e.get("properties") or "")
            if "nav" in (e.get("properties") or "").split():
                nav = _join(base, e.get("href"))
            if (e.get("media-type") or "") == "application/x-dtbncx+xml":
                ncx = _join(base, e.get("href"))
    spine = []
    for e in opf.iter():
        if _local(e.tag) == "itemref":
            it = items.get(e.get("idref"))
            spine.append((len(spine), _join(base, it[0]) if it else "", (e.get("linear") or "yes") != "no"))
    toc = []
    try:
        if ncx:
            root = ET.fromstring(z.read(ncx)); nb = os.path.dirname(ncx)
            def points(el, depth):
                for p in el:
                    if _local(p.tag) == "navPoint":
                        label = next(("".join(t.itertext()).strip() for t in p.iter() if _local(t.tag) == "text"), "")
                        src = next((c.get("src") for c in p if _local(c.tag) == "content"), "") or ""
                        toc.append((_join(nb, src), src.split("#", 1)[1] if "#" in src else "", label, depth))
                        points(p, depth + 1)
                    elif _local(p.tag) == "navMap":
                        points(p, depth)
            points(root, 1)
        if not toc and nav:
            t = Tree(z.read(nav).decode("utf-8", "replace")); nb = os.path.dirname(nav)
            navs = [n for n in walk(t.root) if n.tag == "nav"]
            pick = next((n for n in navs if "toc" in n.attrs.get("epub:type", "") or "toc" in n.attrs.get("type", "")), navs[0] if navs else t.root)
            for a in walk(pick):
                if a.tag == "a" and a.attrs.get("href"):
                    h, depth, up = a.attrs["href"], 0, a.parent
                    while up is not None and up is not pick:
                        depth += up.tag == "ol"; up = up.parent
                    toc.append((_join(nb, h), h.split("#", 1)[1] if "#" in h else "", re.sub(r"\s+", " ", raw_text(a)).strip(), max(1, depth)))
    except Exception:
        traceback.print_exc()
    return z, spine, toc


def _est(chars):
    return chars / CPS


def epub_script(path):
    z, spine, toc = epub_parts(path)
    by_file = {}
    for f, frag, label, depth in toc:
        if depth <= 3 and label and frag not in [x[0] for x in by_file.get(f, [])]:
            by_file.setdefault(f, []).append((frag, label, depth))
    chapters, cur, ended = [], None, False
    for s, fname, linear in spine:
        if ended:
            break
        if not linear or not fname:
            continue
        try:
            tree = Tree(z.read(fname).decode("utf-8", "replace"))
        except KeyError:
            continue
        body, els = leaf_blocks(tree)
        ids = {n.attrs["id"]: n.order for n in walk(body) if n.attrs.get("id")}
        rules = [n.order for n in walk(body) if n.tag == "hr"]
        prev_last = 0
        starts = {}
        for frag, label, depth in by_file.get(fname, []):
            if not frag:
                starts.setdefault(0, (label, depth)); continue
            o = ids.get(frag)
            if o is None:
                continue
            bi = next((i for i, e in enumerate(els) if e.last >= o), None)
            if bi is not None:
                starts.setdefault(bi, (label, depth))
        for b, el in enumerate(els):
            # a scene break (a line, or "* * *") before this paragraph: a longer pause after the last one
            if cur and cur["segs"] and (any(prev_last < o < el.order for o in rules) or not re.search(r"\w", raw_text(el))):
                cur["segs"][-1]["g"] = "s"
            prev_last = el.last
            if b in starts or cur is None:
                label, depth = starts.get(b, ("", 1))
                cur = {"title": label, "segs": [], "s0": s, "d": depth}
                chapters.append(cur)
            raw = spoken_text(el)
            if THE_END.search(raw):
                ended = True; break
            if UNREADABLE.search(raw):
                continue
            ss = sentences(raw)
            if not ss:
                continue
            hl = hlevel(el)
            if not cur["title"] and hl:
                cur["title"] = re.sub(r"\s+", " ", raw).strip()[:90]
            k = key_of(raw_text(el))
            for i, t in enumerate(ss):
                gap = ("h" if hl else "p") if i == len(ss) - 1 else ""
                cur["segs"].append({"t": t, "s": s, "b": b, "k": k, "g": gap,
                                    "hl": hl if i == 0 else 0, "ht": re.sub(r"\s+", " ", raw).strip().strip(".")[:90] if hl and i == 0 else ""})
    return tidy(split_headings(by_depth(chapters)))


def by_depth(chapters):
    """Use the deepest level of the contents list that still gives chapters of a sensible length
    (Starfish: parts > chapters; Pro Git: chapters > dozens of short sections)."""
    total = sum(len(x["t"]) for c in chapters for x in c["segs"])
    for D in (3, 2, 1):
        n = sum(1 for c in chapters if c.get("d", 1) <= D)
        if D == 1 or (n and _est(total) / n >= 6 * 60):
            break
    out = []
    for c in chapters:
        if out and c.get("d", 1) > D:
            out[-1]["segs"] += c["segs"]
        else:
            out.append(c)
    for c in out:
        c.pop("d", None)
    return out


def split_headings(chapters):
    """A long chapter whose contents entry covers several real chapters (a story in one file with
    headings I, II, III): split it where those headings are."""
    out = []
    for c in chapters:
        segs = c["segs"]
        if _est(sum(len(x["t"]) for x in segs)) < 15 * 60:
            out.append(c); continue
        levels = {}
        for x in segs[1:]:
            if x.get("hl") and len(x.get("ht", "")) <= 90:
                levels[x["hl"]] = levels.get(x["hl"], 0) + 1
        lvl = next((L for L in sorted(levels) if levels[L] >= 2), None)
        if not lvl:
            out.append(c); continue
        cur = {"title": c["title"], "segs": [], "s0": c["s0"]}
        out.append(cur)
        for j, x in enumerate(segs):
            if j and x.get("hl") == lvl and cur["segs"] and _est(sum(len(y["t"]) for y in cur["segs"])) >= 4 * 60 \
                    and _est(sum(len(y["t"]) for y in segs[j:])) >= 4 * 60:  # a headline inside the story is no chapter
                t = x["ht"]
                if re.fullmatch(r"[IVXLC]+\.?|\d+\.?", t):
                    t = f"{c['title']} · {t.rstrip('.')}" if c["title"] else f"Chapter {t.rstrip('.')}"
                cur = {"title": t, "segs": [], "s0": x["s"]}
                out.append(cur)
            cur["segs"].append(x)
    for c in out:
        for x in c["segs"]:
            x.pop("hl", None); x.pop("ht", None)
    return out


def tidy(chapters):
    """Drop contents pages and empty bits, fold a lone 'Part One' page into the chapter after it,
    and cut chapters over 75 minutes into parts (one big file with no chapters, for example)."""
    out, carry = [], None
    for c in chapters:
        if CONTENTS.match(c["title"] or ""):
            continue
        chars = sum(len(x["t"]) for x in c["segs"])
        if not chars:
            continue
        if carry:
            c["segs"] = carry["segs"] + c["segs"]; c["s0"] = carry["s0"]
            c["title"] = (carry["title"] + " · " + c["title"]).strip(" ·") if c["title"] else carry["title"]
            carry = None
        if chars < 60 and c is not chapters[-1]:
            carry = c; continue
        out.append(c)
    if carry:
        out.append(carry)
    res = []
    for c in out:
        segs, total = c["segs"], sum(len(x["t"]) for x in c["segs"])
        if _est(total) <= 75 * 60:
            res.append(c); continue
        n = max(2, round(_est(total) / (45 * 60))); size = total / n; part, acc = [], 0
        parts = []
        for x in segs:
            part.append(x); acc += len(x["t"])
            if acc >= size * (len(parts) + 1) and x["g"] and len(parts) < n - 1:
                parts.append(part); part = []
        if part:
            parts.append(part)
        for i, p in enumerate(parts):
            res.append({"title": f"{c['title'] or 'Part'} ({i + 1} of {len(parts)})", "segs": p, "s0": p[0]["s"]})
    for i, c in enumerate(res):
        if not c["title"]:
            c["title"] = "Opening" if i == 0 else f"Part {i + 1}"
        c["title"] = re.sub(r"\s+", " ", c["title"]).strip()[:90]
        c.pop("toc", None)
        # a narrator says the chapter's name first; most books have it as a heading, some only in the contents
        first = c["segs"][0]
        if first["g"] != "h" and not re.match(r"^(Opening|Part \d+)$|\(\d+ of \d+\)$", c["title"]):
            said = speakable(c["title"])
            if said:
                c["segs"].insert(0, {"t": said, "s": first["s"], "b": first["b"], "k": first["k"], "g": "h"})
    return res


def pdf_script(path, pypdf):
    r = pypdf.PdfReader(path)
    n = len(r.pages)
    starts = {}
    try:
        for o in r.outline or []:
            if not isinstance(o, list) and hasattr(o, "title"):
                try:
                    starts.setdefault(r.get_destination_page_number(o) + 1, str(o.title).strip())
                except Exception:
                    pass
    except Exception:
        pass
    if len(starts) < 2:
        starts = {p: f"Pages {p} to {min(n, p + 9)}" for p in range(1, n + 1, 10)}
    starts.setdefault(1, "Opening")
    chapters, cur = [], None
    for p in range(1, n + 1):
        if p in starts:
            cur = {"title": starts[p], "segs": [], "s0": p}; chapters.append(cur)
        try:
            t = r.pages[p - 1].extract_text() or ""
        except Exception:
            t = ""
        t = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", t)
        paras = [x for x in re.split(r"\n\s*\n", t) if x.strip()] or [t]
        for para in paras:
            if UNREADABLE.search(para):
                continue
            ss = sentences(re.sub(r"\s+", " ", para))
            for i, s in enumerate(ss):
                cur["segs"].append({"t": s, "s": p, "b": 0, "k": "", "g": "p" if i == len(ss) - 1 else ""})
    return tidy(chapters)



# ------------------------------------------------------------------ PDFs as real books
# A PDF is printed pages. To read it like the EPUB books (your font, size, theme, turning pages), its text
# is made into a plain EPUB ("book view"): one file per chapter (from the PDF's contents list), whole
# paragraphs, no running headers or page numbers. Every printed page keeps an invisible marker
# (<span id="page-N">) so the reader can switch between book view and the original pages at the same place.
# The audiobook of a PDF is read from this EPUB, so the voice follows along in book view too; each sentence
# also knows its printed page ("pg") for following along on the original pages.
BOOKVIEW_V = 1
LIGATURES = {"\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl", "\ufb05": "st", "\ufb06": "st"}
_bv_locks = {}
_bv_lock = threading.Lock()


def _norm_line(t):
    return re.sub(r"\d+", "#", re.sub(r"\s+", " ", t)).strip().lower()


def pdf_book(path, pypdf):
    """(title, chapters): chapters = [{"title", "paras": [{"pg", "t", "h"}]}] from a PDF's text."""
    r = pypdf.PdfReader(path)
    n = len(r.pages)
    pages = []
    for i in range(n):
        try:
            t = r.pages[i].extract_text() or ""
        except Exception:
            t = ""
        for a, b in LIGATURES.items():
            t = t.replace(a, b)
        t = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffd]", "", t)
        pages.append([l.rstrip() for l in t.split("\n")])
    # running headers and footers: the same first/last lines (numbers aside) on many pages
    seen = {}
    for ls in pages:
        body = [l for l in ls if l.strip()]
        for l in set(body[:2] + body[-2:]):
            k = _norm_line(l)
            if k:
                seen[k] = seen.get(k, 0) + 1
    common = {k for k, v in seen.items() if v >= max(4, n * 0.01)}  # a chapter's running header counts too
    def junk(l, edge):
        s = l.strip()
        if not s:
            return True
        if edge and (_norm_line(s) in common or re.fullmatch(r"[\divxlcIVXLC]{1,6}|page \d+( of \d+)?", s, re.I)):
            return True
        return False
    # chapters from the contents list (top level), else every 10 pages
    def level(items):
        out = {}
        for o in items or []:
            if not isinstance(o, list) and hasattr(o, "title"):
                try:
                    out.setdefault(r.get_destination_page_number(o) + 1, re.sub(r"\s+", " ", str(o.title)).strip())
                except Exception:
                    pass
        return out
    starts = {}
    try:
        outline = r.outline or []
        starts = level(outline)
        if starts and n / len(starts) > 30:   # parts only: use the chapters inside them too
            for o in outline:
                if isinstance(o, list):
                    for pg, t in level(o).items():
                        starts.setdefault(pg, t)
    except Exception:
        pass
    if len(starts) < 2:
        starts = {p: f"Pages {p} to {min(n, p + 9)}" for p in range(1, n + 1, 10)}
    starts.setdefault(1, "Opening")
    chapters, cur, para = [], None, None
    def close():
        nonlocal para
        if para and para["t"].strip():
            para["t"] = re.sub(r"\s+", " ", para["t"]).strip()
            cur["paras"].append(para)
        para = None
    for pg in range(1, n + 1):
        if pg in starts:
            close()
            cur = {"title": starts[pg], "paras": []}; chapters.append(cur)
        ls = pages[pg - 1]
        idx = [i for i, l in enumerate(ls) if l.strip()]
        edge = set(idx[:2] + idx[-2:])
        ls = [l for i, l in enumerate(ls) if not junk(l, i in edge)]
        lens = sorted(len(l.strip()) for l in ls if len(l.strip()) > 20)
        full = lens[len(lens) * 3 // 4] if lens else 70          # a full line on this page
        marked = False
        for j, l in enumerate(ls):
            s = l.strip()
            bullet = re.match(r"^([•◦▪●\-–—*]|\(?\d{1,2}[.)]|\(?[a-z][.)])\s", s)
            leader = re.search(r"(\s*\.){4,}\s*\S*$", s)        # a contents line: "1.2 Sets . . . . 41"
            if leader:
                s = s[:leader.start()].rstrip()
            heading = (not leader and len(s) < max(full * 0.85, 30) and j + 1 < len(ls) and not re.search(r"[.,;:=]$", s)
                       and re.match(r"^(\d+(\.\d+)*\.?\s+[A-Z][A-Za-z]|Chapter \d+\b|CHAPTER \d+\b|Part [IVX\d]+\b)", s))
            if para is None or bullet or heading or leader or para.get("h") or para.get("end"):
                close()
                para = {"pg": pg, "t": "", "h": 1 if heading and len(s) < 90 else 0, "marks": []}
            if not marked:
                para["marks"].append((len(para["t"]), pg)); marked = True
            if para["t"].endswith("-") and re.match(r"[a-z]", s):
                para["t"] = para["t"][:-1] + s
            else:
                para["t"] += (" " if para["t"] else "") + s
            # a short line that ends a sentence ends the paragraph
            para["end"] = bool(leader) or (bool(re.search(r"[.!?:\"”’)\]]$", s)) and len(s) < full * 0.85)
        if not marked and cur is not None:  # a page with no text (a picture): still a place to go to
            close()
            cur["paras"].append({"pg": pg, "t": "", "h": 0, "marks": [(0, pg)], "empty": True})
    close()
    title = ""
    try:
        title = str((r.metadata or {}).get("/Title") or "").strip()
    except Exception:
        pass
    return title, [c for c in chapters if c["paras"]]


def _x(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def bookview_paths(books_dir, bid):
    base = os.path.join(books_dir, ".bookview", str(bid))
    return base + ".epub", base + ".json"


def bookview(books_dir, bid, pdf_path, title, author, pypdf):
    """The book-view EPUB for a PDF (made once, again when the PDF changes). Returns its path, or None."""
    epub, meta = bookview_paths(books_dir, bid)
    try:
        st = os.stat(pdf_path)
    except OSError:
        return None
    stamp = f"{BOOKVIEW_V}-{st.st_size}-{int(st.st_mtime)}"
    try:
        if json.load(open(meta)).get("stamp") == stamp and os.path.exists(epub):
            return epub
    except Exception:
        pass
    with _bv_lock:
        lock = _bv_locks.setdefault(bid, threading.Lock())
    with lock:
        try:
            if json.load(open(meta)).get("stamp") == stamp and os.path.exists(epub):
                return epub
        except Exception:
            pass
        t0 = time.time()
        _, chapters = pdf_book(pdf_path, pypdf)
        if not chapters:
            return None
        files, pages = [], {}
        for ci, c in enumerate(chapters):
            first = c["paras"][0]["pg"]
            name = f"c{ci + 1:03d}-p{first:04d}.xhtml"
            out, b = [f"<h2>{_x(c['title'])}</h2>"], 1   # the heading is block 0
            pages[ci] = [first]
            for para in c["paras"]:
                t, marks = para["t"], para["marks"]
                html_, last = [], 0
                for at, pg in marks:
                    html_.append(_x(t[last:at])); html_.append(f'<span id="page-{pg}"></span>'); last = at
                html_.append(_x(t[last:]))
                if para.get("empty") or len(t.strip()) <= 1:  # just the marker: not a paragraph (as leaf_blocks counts)
                    out.append("".join(html_)); continue
                tag = "h3" if para["h"] else "p"
                out.append(f"<{tag}>{''.join(html_)}</{tag}>")
                pages[ci].append(para["pg"]); b += 1
            files.append((name, c["title"], "\n".join(out)))
        os.makedirs(os.path.dirname(epub), exist_ok=True)
        tmp = epub + ".part"
        with zipfile.ZipFile(tmp, "w") as z:
            z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip")
            z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>', zipfile.ZIP_DEFLATED)
            items = "".join(f'<item id="c{i}" href="{f}" media-type="application/xhtml+xml"/>' for i, (f, _, _) in enumerate(files))
            spine = "".join(f'<itemref idref="c{i}"/>' for i in range(len(files)))
            z.writestr("OEBPS/content.opf", f'<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">bookscout-pdf-{bid}</dc:identifier><dc:title>{_x(title or "")}</dc:title><dc:creator>{_x(author or "")}</dc:creator><dc:language>en</dc:language></metadata><manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>{items}</manifest><spine>{spine}</spine></package>', zipfile.ZIP_DEFLATED)
            nav = "".join(f'<li><a href="{f}">{_x(t)}</a></li>' for f, t, _ in files)
            z.writestr("OEBPS/nav.xhtml", f'<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>Contents</title></head><body><nav epub:type="toc"><ol>{nav}</ol></nav></body></html>', zipfile.ZIP_DEFLATED)
            for f, t, body in files:
                z.writestr("OEBPS/" + f, f'<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml"><head><title>{_x(t)}</title></head><body>{body}</body></html>', zipfile.ZIP_DEFLATED)
        os.replace(tmp, epub)
        json.dump({"stamp": stamp, "pages": pages}, open(meta, "w"))
        print(f"book view: #{bid} made from its PDF ({len(files)} chapters) in {time.time() - t0:.1f}s", flush=True)
        return epub


def pdf_audio_script(epub, meta):
    """A PDF's audiobook, read from its book view; each sentence also knows its printed page."""
    chapters = epub_script(epub)
    try:
        pages = {int(k): v for k, v in json.load(open(meta))["pages"].items()}
    except Exception:
        pages = {}
    for c in chapters:
        for x in c["segs"]:
            pp = pages.get(x["s"], [])
            x["pg"] = pp[x["b"]] if x["b"] < len(pp) else (pp[-1] if pp else 1)
        c["p0"] = c["segs"][0]["pg"] if c["segs"] else 1
    return chapters

# ------------------------------------------------------------------ MP3 frames
_BR = {1: [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320],
       2: [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160]}
_SR = {3: [44100, 48000, 32000], 2: [22050, 24000, 16000], 0: [11025, 12000, 8000]}


def mp3_frames(data):
    """(audio frames as bytes, samples, sample rate, first header) with tags and Xing/Info frames removed."""
    i = 0
    if data[:3] == b"ID3":
        i = 10 + ((data[6] & 0x7f) << 21 | (data[7] & 0x7f) << 14 | (data[8] & 0x7f) << 7 | (data[9] & 0x7f))
    out, samples, sr, first = [], 0, 0, None
    while i + 4 <= len(data):
        h = data[i:i + 4]
        if h[0] != 0xFF or (h[1] & 0xE0) != 0xE0:
            nxt = data.find(b"\xff", i + 1)  # stray byte: find the next frame
            if nxt < 0:
                break
            i = nxt; continue
        ver, layer = (h[1] >> 3) & 3, (h[1] >> 1) & 3
        bi, si = h[2] >> 4, (h[2] >> 2) & 3
        if ver == 1 or layer != 1 or bi in (0, 15) or si == 3:
            i += 1; continue
        br = _BR[1 if ver == 3 else 2][bi] * 1000
        rate = _SR[ver][si]
        spf = 1152 if ver == 3 else 576
        size = (144 if ver == 3 else 72) * br // rate + ((h[2] >> 1) & 1)
        frame = data[i:i + size]
        if len(frame) < size:
            break
        side = (32 if (h[3] >> 6) != 3 else 17) if ver == 3 else ((17 if (h[3] >> 6) != 3 else 9))
        tag = frame[4 + side:8 + side]
        if tag not in (b"Xing", b"Info") and frame[36:40] != b"VBRI":
            out.append(frame); samples += spf; sr = rate
            first = first or frame[:4]
        i += size
    return b"".join(out), samples, sr, first


def silence(header, seconds):
    """Silent MP3 frames matching `header` (all-zero side info decodes as silence)."""
    if not header or seconds <= 0:
        return b"", 0
    h = bytearray(header); h[2] &= 0xFD; h[1] |= 1  # no padding, no CRC
    ver, bi, si = (h[1] >> 3) & 3, h[2] >> 4, (h[2] >> 2) & 3
    br, rate = _BR[1 if ver == 3 else 2][bi] * 1000, _SR[ver][si]
    spf = 1152 if ver == 3 else 576
    size = (144 if ver == 3 else 72) * br // rate
    n = max(1, round(seconds * rate / spf))
    return (bytes(h) + bytes(size - 4)) * n, n * spf


# ------------------------------------------------------------------ the builder
class Audiobooks:
    def __init__(self, books_dir, db_get, db_set, book_row, tts_file, voice_up, busy, pypdf):
        self.dir = os.path.join(books_dir, ".audiobook")
        self.books = books_dir
        self.get, self.set, self.book_row = db_get, db_set, book_row
        self.tts_file, self.voice_up, self.busy, self.pypdf = tts_file, voice_up, busy, pypdf
        self.lock = threading.RLock()
        self.wake = threading.Event()
        self.scripts = {}      # book id -> (stamp, script)
        self.jobs = [tuple(j) for j in (self.get("audiobook_jobs", []) or [])]
        self.focus = None      # (bid, voice, chapter, sentence) someone is listening to
        self.keep = set()      # (bid, voice) someone other than the owner is listening to: never dropped
        self.asked = {}        # (bid, voice) -> when someone pressed Listen on it: those stay first in line
        self.now = None        # what's being made right now
        self.now_slow = None   # what the helper (the slower voice servers) is making right now
        self.building = set()  # (bid, voice, chapter) being made by either maker
        self.slow_ok = lambda: False  # set by app.py: may the helper work now?
        self.last_ready = time.time()  # when a chapter was last finished (the watchdog checks it)
        self.speed = 6.0       # characters made per second (measured, used for "ready in about ...")

    # -- script
    def script(self, bid):
        b = self.book_row(bid)
        if not b or not b.get("file"):
            return None
        path = os.path.join(self.books, b["file"])
        try:
            st = os.stat(path)
        except OSError:
            return None
        stamp = f"{SCRIPT_V}-{st.st_size}-{int(st.st_mtime)}" + (f"-bv{BOOKVIEW_V}" if b["fmt"] == "pdf" else "")
        with self.lock:
            hit = self.scripts.get(bid)
            if hit and hit[0] == stamp:
                return hit[1]
        cache = os.path.join(self.dir, str(bid), f"script-v{SCRIPT_V}.json")
        sc = None
        try:
            d = json.load(open(cache))
            if d.get("stamp") == stamp:
                sc = d
        except Exception:
            pass
        if sc is None:
            t0 = time.time()
            if b["fmt"] == "pdf":
                bv = bookview(self.books, bid, path, b.get("title"), b.get("author"), self.pypdf())
                chapters = pdf_audio_script(bv, bookview_paths(self.books, bid)[1]) if bv else pdf_script(path, self.pypdf())
            else:
                chapters = epub_script(path) if b["fmt"] == "epub" else []
            for c in chapters:
                c["h"] = hashlib.sha1((json.dumps(GAP, sort_keys=True) + "\n".join(x["t"] + "|" + x["g"] for x in c["segs"])).encode()).hexdigest()[:10]
                c["chars"] = sum(len(x["t"]) for x in c["segs"])
            sc = {"stamp": stamp, "fmt": b["fmt"], "chapters": chapters}
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            with open(cache + ".part", "w") as f:
                json.dump(sc, f)
            os.replace(cache + ".part", cache)
            print(f"audiobook: #{bid} read into {len(chapters)} chapters, {sum(c['chars'] for c in chapters)} characters "
                  f"in {time.time() - t0:.1f}s", flush=True)
        with self.lock:
            self.scripts[bid] = (stamp, sc)
        return sc

    def _paths(self, bid, voice, i, c):
        base = os.path.join(self.dir, str(bid), voice, f"c{i:03d}-{c['h']}")
        return base + ".mp3", base + ".json"

    def chapter_times(self, bid, voice, i, c):
        mp3, js = self._paths(bid, voice, i, c)
        if os.path.exists(mp3) and os.path.exists(js):
            try:
                return json.load(open(js))
            except Exception:
                return None
        return None

    # -- what the reader asks for
    def status(self, bid, voice):
        sc = self.script(bid)
        if not sc:
            return {"error": "This book can't be read aloud"}
        chs, ready, left_chars, total = [], 0, 0, 0
        for i, c in enumerate(sc["chapters"]):
            t = self.chapter_times(bid, voice, i, c)
            if t:
                ready += 1; total += t["dur"]
            else:
                left_chars += c["chars"]; total += _est(c["chars"])
            chs.append({"title": c["title"], "s0": c["s0"], "p0": c.get("p0"), "est": round(_est(c["chars"]), 1),
                        "dur": t["dur"] if t else None, "n": len(c["segs"]),
                        "url": f"/audiobook/{bid}/{voice}/{i}.mp3?h={c['h']}" if t else None})
        with self.lock:
            queued = any(j[0] == bid and j[1] == voice for j in self.jobs)
            now = self.now if self.now and self.now[0] == bid and self.now[1] == voice else None
        return {"bid": bid, "voice": voice, "chapters": chs, "ready": ready, "total": len(chs), "dur": round(total, 1),
                "pinned": bid in self.pins(),
                "making": queued, "now": now and {"ch": now[2], "done": now[3], "of": now[4]},
                "eta": round(left_chars / max(self.speed, 0.5)) if queued else None, "voice_up": self.voice_up()}

    def chapter(self, bid, voice, i):
        sc = self.script(bid)
        if not sc or not 0 <= i < len(sc["chapters"]):
            return None
        c = sc["chapters"][i]
        t = self.chapter_times(bid, voice, i, c)
        starts = t["starts"] if t else None
        return {"i": i, "title": c["title"], "dur": t["dur"] if t else None, "est": round(_est(c["chars"]), 1),
                "url": f"/audiobook/{bid}/{voice}/{i}.mp3?h={c['h']}" if t else None,
                "segs": [[x["t"], x["s"], x["b"], x["k"], starts[j] if starts else None, x["g"], x.get("pg")]
                         for j, x in enumerate(c["segs"])]}

    def file(self, bid, voice, i):
        sc = self.script(bid)
        if not sc or not 0 <= i < len(sc["chapters"]):
            return None
        mp3, _ = self._paths(bid, voice, i, sc["chapters"][i])
        return mp3 if os.path.exists(mp3) else None

    def queue(self, bid, voice, ch=None, seg=0, sets_library=True):
        """Put a book first in line in this voice. Only the library's owner choosing a new voice changes
        the voice the whole library is made in (sets_library); anyone else listening in another voice
        gets the book they're on made in their voice, and nobody's audio or line is dropped."""
        changed = False
        with self.lock:
            j = (bid, voice)
            self.jobs = [j] + [x for x in self.jobs if x != j]
            self.asked[j] = time.time()
            if not sets_library:
                self.keep.add(j)
            if ch is not None:
                self.focus = (bid, voice, int(ch), int(seg or 0))
                if sets_library and self.get("audiobook_voice", "af_heart") != voice:  # you listen in a new voice now:
                    self.set("audiobook_voice", voice)                  # the library gets made in that one
                    # other voices' background books are dropped, but not a book someone is on now
                    self.jobs = [x for x in self.jobs if x[1] == voice or x in self.keep]
                    changed = True
            self.set("audiobook_jobs", [list(x) for x in self.jobs])
        if changed and self.order:
            self.library()
        self.wake.set()

    def pins(self):
        return [int(b) for b in (self.get("audiobook_pins", []) or [])]

    def pin(self, bid, on=True):
        """The owner keeps a book first in line (in the library voice) until its audiobook is finished."""
        pins = [b for b in self.pins() if b != bid] + ([bid] if on else [])
        self.set("audiobook_pins", pins)
        if on:
            with self.lock:
                j = (bid, self.get("audiobook_voice", "af_heart"))
                if j not in self.jobs:
                    self.jobs.append(j)
        self.library()

    # The whole library, made ahead: every book becomes a finished audiobook in the background, so
    # nothing is ever made while you listen. Books you're reading first, then stories, then the long
    # technical books. The line is re-sorted every 10 minutes, so a book you start reading moves up.
    order = None   # set by app.py: a function giving every book id in the order to make them

    def library(self):
        if not self.order:
            return
        voice = self.get("audiobook_voice", "af_heart")
        order = self.order()
        with self.lock:
            have = set(self.jobs)
            add = [(b, voice) for b in order if (b, voice) not in have]
            self.jobs += add
            # Keep the line in today's order, not the order it had when it was first made: a book someone
            # started reading since then moves up. Books someone pressed Listen on in the last 12 hours
            # stay first (latest first); then the library order (books being read, stories, technical).
            # Pinned books (the owner's "keep first in line") go before all of that, until they're finished.
            rank = {b: i for i, b in enumerate(order)}
            pins = {b: i for i, b in enumerate(self.pins())}
            now = time.time()
            self.jobs.sort(key=lambda j: (0, pins[j[0]], 0) if j[0] in pins and j[1] == voice
                           else (1, -self.asked[j], 0) if now - self.asked.get(j, 0) < 12 * 3600
                           else (2, rank.get(j[0], len(rank)), 0))
            self.set("audiobook_jobs", [list(x) for x in self.jobs])
        if add:
            print(f"audiobook: {len(add)} book(s) added to the line to make in {voice}", flush=True)
        self.wake.set()

    def library_loop(self):
        while True:
            try:
                self.library()
            except Exception:
                traceback.print_exc()
            time.sleep(600)  # every 10 minutes: books you've started reading move up the line

    def forget(self, bid):
        with self.lock:
            self.jobs = [x for x in self.jobs if x[0] != bid]
            self.set("audiobook_jobs", [list(x) for x in self.jobs])
            self.scripts.pop(bid, None)

    # -- making the audio
    def _next(self, slow=False):
        """(bid, voice, chapter, first sentence) to make next: the chapter being listened to, the ones
        after it, then the rest of the book. The helper (slow) works on the same book from its last
        chapter backwards, so the two meet in the middle and the book is finished sooner; it leaves the
        last two unmade chapters to the fast maker."""
        with self.lock:
            jobs = list(self.jobs); focus = self.focus; busy = set(self.building)
        if focus:
            jobs.sort(key=lambda j: (j[0], j[1]) != (focus[0], focus[1]))
        for bid, voice in jobs:
            sc = self.script(bid)
            if not sc:
                self._done(bid, voice); continue
            n = len(sc["chapters"])
            here, seg = (focus[2], focus[3]) if focus and focus[:2] == (bid, voice) else (0, 0)
            order = list(range(here, n)) + list(range(0, min(here, n)))
            unmade = [i for i in order if not self.chapter_times(bid, voice, i, sc["chapters"][i])]
            free = [i for i in unmade if (bid, voice, i) not in busy]
            if slow:
                return (bid, voice, free[-1], 0) if len(free) > 2 else None
            if free:
                i = free[0]
                return bid, voice, i, seg if i == here else 0
            if unmade:  # the rest of this book is being made by the helper: on to the next book
                continue
            self._done(bid, voice)
            print(f"audiobook: #{bid} ready in {voice}", flush=True)
        return None

    def _done(self, bid, voice):
        with self.lock:
            self.jobs = [x for x in self.jobs if x != (bid, voice)]
            self.set("audiobook_jobs", [list(x) for x in self.jobs])
            if bid in self.pins() and voice == self.get("audiobook_voice", "af_heart"):
                self.set("audiobook_pins", [b for b in self.pins() if b != bid])

    def run(self):
        while True:
            try:
                job = self._next()
            except Exception:
                traceback.print_exc(); job = None
            if not job:
                self.wake.wait(60); self.wake.clear(); continue
            if not self.voice_up():
                self.wake.wait(15); self.wake.clear(); continue
            try:
                self.build(*job)
            except Exception as e:
                print(f"audiobook: chapter {job[2]} of #{job[0]} failed, trying again soon: {e}", flush=True)
                time.sleep(20)

    def run_slow(self):
        """The helper: while the fast voice server and a slower one are both up, the slower one makes
        chapters too (from the end of the book being made), instead of sitting idle."""
        while True:
            job = None
            try:
                if self.slow_ok():
                    job = self._next(slow=True)
            except Exception:
                traceback.print_exc()
            if not job:
                time.sleep(30); continue
            try:
                self.build(*job, lane="slow")
            except Exception as e:
                print(f"audiobook helper: chapter {job[2]} of #{job[0]} failed, trying again soon: {e}", flush=True)
                time.sleep(30)

    def _make(self, voice, text, lane=None):
        for attempt in range(4):
            while self.busy():  # someone is waiting for a sentence right now: they go first
                time.sleep(0.2)
            try:
                return self.tts_file(voice, text, lane) if lane else self.tts_file(voice, text)
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(5 * (attempt + 1))
                while not self.voice_up():
                    time.sleep(10)

    def build(self, bid, voice, i, start_seg=0, lane=None):
        key = (bid, voice, i)
        with self.lock:
            if key in self.building:
                return
            self.building.add(key)
        try:
            self._build(bid, voice, i, start_seg, lane)
        finally:
            with self.lock:
                self.building.discard(key)
                if lane == "slow":
                    self.now_slow = None
                else:
                    self.now = None

    def _build(self, bid, voice, i, start_seg=0, lane=None):
        sc = self.script(bid)
        c = sc["chapters"][i]
        segs = c["segs"]
        order = list(range(min(start_seg, len(segs)), len(segs))) + list(range(0, min(start_seg, len(segs))))
        paths = [None] * len(segs)
        t0, made = time.time(), 0
        slow = lane == "slow"
        def mark(k):
            with self.lock:
                if slow:
                    self.now_slow = (bid, voice, i, k, len(segs))
                else:
                    self.now = (bid, voice, i, k, len(segs))
        mark(0)
        # several at a time (AUDIO_WORKERS, default 2; SLOW_WORKERS for the helper): each voice server
        # makes one while the next is sent
        workers = os.environ.get("SLOW_WORKERS", "2") if slow else os.environ.get("AUDIO_WORKERS", "2")
        with ThreadPoolExecutor(max(1, int(workers or 2))) as ex:
            futs = {}
            for j in order:
                futs[j] = ex.submit(self._make, voice, segs[j]["t"], lane)
            for n, j in enumerate(order):
                paths[j] = futs[j].result()
                made += len(segs[j]["t"])
                mark(n + 1)
                # the listener moved on to another chapter or book: make that one first
                with self.lock:
                    f = self.focus
                if not slow and f and (f[0], f[1], f[2]) != (bid, voice, i) and n < len(order) - 1 and n % 4 == 3 and self._unmade(f):
                    for k in order[n + 1:]:
                        futs[k].cancel()
                    if not all(paths[k] for k in range(len(segs))):
                        self._account(made, t0)
                        return
        if not slow:
            self._account(made, t0)
        mp3, js = self._paths(bid, voice, i, c)
        os.makedirs(os.path.dirname(mp3), exist_ok=True)
        starts, samples, sr, head = [], 0, 24000, None
        with open(mp3 + ".part", "wb") as f:
            for j, p in enumerate(paths):
                frames, n, rate, h = mp3_frames(open(p, "rb").read())
                head = head or h; sr = rate or sr
                if j == 0:
                    s, k = silence(head, GAP["start"]); f.write(s); samples += k
                starts.append(round(samples / sr, 3))
                f.write(frames); samples += n
                s, k = silence(head, GAP[segs[j]["g"]]); f.write(s); samples += k
        dur = round(samples / sr, 3)
        with open(js + ".part", "w") as f:
            json.dump({"dur": dur, "starts": starts, "made": time.time()}, f)
        os.replace(mp3 + ".part", mp3)
        os.replace(js + ".part", js)
        for p in set(paths):  # the sentence pieces live on inside the chapter file now: free the space
            try:
                os.remove(p)
            except OSError:
                pass
        # an older build of this chapter (the book's text changed): remove it
        folder = os.path.dirname(mp3)
        for name in os.listdir(folder):
            if name.startswith(f"c{i:03d}-") and not name.startswith(os.path.basename(mp3)[:-4]):
                try:
                    os.remove(os.path.join(folder, name))
                except OSError:
                    pass
        print(f"audiobook: #{bid} chapter {i + 1}/{len(sc['chapters'])} ready ({dur / 60:.1f} min, {voice}"
              f"{', helper' if slow else ''})", flush=True)
        self.last_ready = time.time()

    def _unmade(self, f):
        """Is the chapter someone is listening to still not made? (then it goes before anything else)"""
        try:
            sc = self.script(f[0])
            return bool(sc) and 0 <= f[2] < len(sc["chapters"]) and not self.chapter_times(f[0], f[1], f[2], sc["chapters"][f[2]])
        except Exception:
            return False

    def _account(self, chars, t0):
        took = time.time() - t0
        if chars > 500 and took > 2:
            self.speed = 0.7 * self.speed + 0.3 * (chars / took)
