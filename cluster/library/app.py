"""Book Scout: a home library that finds FREE books on your topics every week, downloads them,
gives them covers, and lets you read them in the browser with your place, highlights and notes saved.

Only free sources: Project Gutenberg, Open Library / Internet Archive (public-domain scans),
Open Textbook Library, the free-programming-books list, and a general web search (Bing) that skips
known pirate sites. Stdlib Python only (runs on the stock python:3.13-alpine image).

Env: DB (sqlite path), BOOKS (folder for files + covers), PORT, DISCORD_WEBHOOK_URL (optional),
     PUBLIC_URL (link used in Discord messages), SCAN_DAY (0=Mon..6=Sun, default 6), SCAN_HOUR (default 8),
     MAX_MB (largest file it will download, default 150).
"""
import hashlib, html, json, os, re, sqlite3, threading, time, traceback, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("DB", "/data/library.db")
BOOKS = os.environ.get("BOOKS", "/books")
COVERS = os.path.join(BOOKS, ".covers")
PORT = int(os.environ.get("PORT", "8080"))
HOOK = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
PUBLIC_URL = os.environ.get("PUBLIC_URL", "http://100.65.25.77:30460")
SCAN_DAY = int(os.environ.get("SCAN_DAY", "6"))
SCAN_HOUR = int(os.environ.get("SCAN_HOUR", "8"))
MAX_BYTES = int(os.environ.get("MAX_MB", "150")) * 1024 * 1024
UA = "BookScout/1.0 (home library; free books only)"
SOURCES = ["gutenberg", "openlibrary", "textbooks", "freeprog", "web"]

# Sites that hand out books they have no right to. Never searched, shown or downloaded.
BLOCKED = ["libgen", "library.lol", "z-lib", "zlib", "1lib", "b-ok", "booksc", "singlelogin", "annas-archive",
           "pdfdrive", "oceanofpdf", "dokumen.pub", "epdf.pub", "vdoc.pub", "ebin.pub", "pdfroom", "pdfcoffee",
           "freepdf-books", "allitebooks", "it-ebooks", "ebookee", "wowebook", "scribd.com", "dl.free.fr",
           "mega.nz", "4shared", "mediafire", "rapidgator", "uploaded.net", "sci-hub", "bookfi", "ebook3000",
           "pdfcorner", "epub.pub", "readanybook", "bookfrom.net", "yumpu.com", "dokumen.tips", "vdocuments"]
# Sites known to give books away legally: only web results from these are ever downloaded automatically.
# (Not github.com or archive.org uploads: people post paid books there too. Their public-domain books come
# in through the Gutenberg / Open Library sources instead.)
TRUSTED = ["gutenberg.org", "standardebooks.org", "wikisource.org", "wikibooks.org", "open.umn.edu", "openstax.org",
           "libretexts.org", "pressbooks.pub", "greenteapress.com", "fadedpage.com", "freekidsbooks.org",
           "assets.digitalocean.com", "doabooks.org", "oapen.org", "arxiv.org", "sre.google", "tldp.org",
           "linuxcommand.org", "git-scm.com", ".gov"]
# Paid books from big publishers that people re-upload. Web results that look like these are dropped.
PAID = re.compile(r"o'?reilly|oreilly|manning|packt|apress|wiley|pearson|for dummies|no starch|mcgraw|springer|"
                  r"elsevier|pragmatic|addison|prentice|cengage|bookey|blinkist|getabstract|up and running|in action\b|"
                  r"cookbook|bible\b.*(edition|\d{4})|\b\d(st|nd|rd|th) edition|solutions? manual|test bank", re.I)

# Topics about computing skip Project Gutenberg (it has almost no technical books; "operating systems" returned
# surgery and tractor manuals) and keep only on-topic results from the other sources.
TECH = re.compile(r"\b(comput\w*|program\w*|software|devops|linux|unix|kubernetes|k8s|docker|container\w*|cloud|network\w*|"
                  r"algorithm\w*|data|database\w*|security|crypto\w*|operating|kernel|python|java\w*|rust|golang|go|c\+\+|"
                  r"terraform|ansible|git|sre|reliability|machine learning|ai|deep learning|compiler\w*|web|backend|frontend|"
                  r"api|systems?|engineering|math\w*|statistic\w*|bash|shell)\b", re.I)
PUBLIC_DOMAIN_BEFORE = 1930   # US public domain cut-off for an Internet Archive scan to count as a free download


def is_tech(q):
    return bool(TECH.search(q or ""))


lock = threading.RLock()
status = {"scanning": False, "scan_log": [], "downloads": {}}


# ------------------------------------------------------------------ database
def db():
    c = sqlite3.connect(DB, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    return c


def init_db():
    os.makedirs(os.path.dirname(DB) or ".", exist_ok=True)
    os.makedirs(COVERS, exist_ok=True)
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS topics(id INTEGER PRIMARY KEY, name TEXT NOT NULL, query TEXT NOT NULL,
            auto_save INTEGER DEFAULT 0, sources TEXT DEFAULT '', created REAL);
        CREATE TABLE IF NOT EXISTS finds(id INTEGER PRIMARY KEY, key TEXT UNIQUE, source TEXT, topic_id INTEGER,
            request_id INTEGER, title TEXT, author TEXT, year TEXT, cover_url TEXT, page_url TEXT, dl_url TEXT,
            fmt TEXT, license TEXT, extra TEXT, status TEXT DEFAULT 'new', found_at REAL, book_id INTEGER);
        CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY, title TEXT NOT NULL, author TEXT DEFAULT '',
            status TEXT DEFAULT 'looking', created REAL, checked REAL, found_at REAL, book_id INTEGER, message TEXT);
        CREATE TABLE IF NOT EXISTS books(id INTEGER PRIMARY KEY, key TEXT UNIQUE, title TEXT, author TEXT,
            source TEXT, page_url TEXT, file TEXT, fmt TEXT, size INTEGER, cover TEXT, topic TEXT, added REAL,
            loc TEXT, pct REAL DEFAULT 0, last_read REAL, finished INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, book_id INTEGER NOT NULL, kind TEXT, loc TEXT,
            text TEXT, note TEXT, color TEXT, chapter TEXT, created REAL);
        CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT);
        CREATE TABLE IF NOT EXISTS shelves(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, created REAL);
        CREATE TABLE IF NOT EXISTS book_shelves(book_id INTEGER, shelf_id INTEGER, PRIMARY KEY(book_id, shelf_id));
        CREATE INDEX IF NOT EXISTS notes_book ON notes(book_id);
        CREATE INDEX IF NOT EXISTS finds_status ON finds(status);
        """)
        cols = [r[1] for r in c.execute("PRAGMA table_info(books)")]
        if "genre" not in cols:
            c.execute("ALTER TABLE books ADD COLUMN genre TEXT DEFAULT ''")


def setting(k, default=None):
    with db() as c:
        r = c.execute("SELECT v FROM settings WHERE k=?", (k,)).fetchone()
    return json.loads(r["v"]) if r else default


def set_setting(k, v):
    with db() as c:
        c.execute("INSERT INTO settings(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, json.dumps(v)))


def rows(sql, args=()):
    with db() as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


# ------------------------------------------------------------------ http helpers
def fetch(url, timeout=30, binary=False, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(4 * 1024 * 1024)
    return data if binary else data.decode("utf-8", "replace")


def fetch_json(url, timeout=30):
    return json.loads(fetch(url, timeout))


def host(url):
    try:
        return urllib.parse.urlparse(url).netloc.lower()
    except ValueError:
        return ""


def blocked(url):
    h = host(url) + urllib.parse.urlparse(url).path.lower()[:40]
    return any(b in h for b in BLOCKED + setting("blocked_extra", []))


def trusted(url):
    h = host(url)
    return any(h.endswith(t) or (t.startswith(".") and t in h) for t in TRUSTED)


def norm(s):
    return re.sub(r"[^a-z0-9 ]+", " ", (s or "").lower()).split()


def file_kind(url):
    p = urllib.parse.urlparse(url).path.lower()
    return "epub" if p.endswith(".epub") else "pdf" if p.endswith(".pdf") else ""


# ------------------------------------------------------------------ sources
def src_gutenberg(q, n=8):
    feed = fetch("https://www.gutenberg.org/ebooks/search.opds/?query=" + urllib.parse.quote(q))
    out = []
    for m in re.finditer(r"<entry>(.*?)</entry>", feed, re.S):
        e = m.group(1)
        gid = re.search(r'href="/ebooks/(\d+)\.opds"', e)
        if not gid:
            continue
        gid = gid.group(1)
        title = html.unescape(re.search(r"<title>(.*?)</title>", e, re.S).group(1).strip())
        author = re.search(r'<content type="text">(.*?)</content>', e, re.S)
        author = html.unescape(author.group(1).strip()) if author else ""
        if re.match(r"^\d+ downloads$", author):
            author = ""
        out.append(dict(key="gutenberg:" + gid, source="gutenberg", title=title, author=author, year="",
                        cover_url=f"https://www.gutenberg.org/cache/epub/{gid}/pg{gid}.cover.medium.jpg",
                        page_url=f"https://www.gutenberg.org/ebooks/{gid}",
                        dl_url=f"https://www.gutenberg.org/ebooks/{gid}.epub3.images", fmt="epub",
                        license="Public domain (Project Gutenberg)"))
        if len(out) >= n:
            break
    return out


def src_openlibrary(q, n=8):
    url = ("https://openlibrary.org/search.json?limit=%d&fields=key,title,author_name,ia,first_publish_year,"
           "ebook_access,cover_i&q=%s" % (n * 2, urllib.parse.quote(q + " ebook_access:public")))
    out = []
    for d in fetch_json(url).get("docs", []):
        if d.get("ebook_access") != "public" or not d.get("ia"):
            continue
        year = d.get("first_publish_year") or 0
        if not year or year >= PUBLIC_DOMAIN_BEFORE:
            continue  # Open Library marks some modern paid books "public"; only old scans are safely free
        cov = f"https://covers.openlibrary.org/b/id/{d['cover_i']}-M.jpg" if d.get("cover_i") else \
            f"https://archive.org/services/img/{d['ia'][0]}"
        out.append(dict(key="openlibrary:" + d["key"].split("/")[-1], source="openlibrary", title=d.get("title", ""),
                        author=", ".join(d.get("author_name", [])[:2]), year=str(d.get("first_publish_year") or ""),
                        cover_url=cov, page_url="https://openlibrary.org" + d["key"], dl_url="ia:" + ",".join(d["ia"][:4]),
                        fmt="epub/pdf", license="Public domain scan (Internet Archive)"))
        if len(out) >= n:
            break
    return out


def src_textbooks(q, n=6):
    d = fetch_json("https://open.umn.edu/opentextbooks/textbooks.json?term=" + urllib.parse.quote(q))
    out = []
    words = [w for w in norm(q) if len(w) > 2]
    for b in d.get("data", [])[:n * 3]:
        about = set(norm(b.get("title", "") + " " + " ".join(s.get("name", "") for s in b.get("subjects", []))))
        if words and not any(w in about or w.rstrip("s") in about for w in words):
            continue  # the site's text search also matches descriptions, which drags in unrelated books
        if len(out) >= n:
            break
        fm = {f.get("type"): f.get("url") for f in b.get("formats", [])}
        dl = next((u for t, u in fm.items() if t in ("PDF", "EPUB", "eBook") and file_kind(u or "")), "")
        dl = dl or fm.get("PDF") or fm.get("EPUB") or ""
        who = ", ".join(" ".join(x for x in (c.get("first_name"), c.get("last_name")) if x)
                        for c in b.get("contributors", [])[:2])
        out.append(dict(key="otl:%s" % b["id"], source="textbooks", title=b.get("title", ""), author=who,
                        year=str(b.get("copyright_year") or ""), cover_url="", page_url=b.get("url", ""),
                        dl_url=dl, fmt=file_kind(dl) or "page", license=b.get("license") or "Open license",
                        extra=", ".join(s.get("name", "") for s in b.get("subjects", [])[:4])))
    return out


_fpb = {"t": 0, "items": []}


def _freeprog_items():
    if time.time() - _fpb["t"] > 86400 * 3 or not _fpb["items"]:
        items = []
        for f in ("free-programming-books-subjects.md", "free-programming-books-langs.md"):
            txt = fetch("https://raw.githubusercontent.com/EbookFoundation/free-programming-books/main/books/" + f, 60)
            section = ""
            for line in txt.splitlines():
                if line.startswith("#"):
                    section = line.strip("# ").strip()
                m = re.match(r"\s*\* \[(.+?)\]\((https?://[^)\s]+)\)(.*)", line)
                if m:
                    rest = m.group(3)
                    who = re.sub(r"\(.*?\)|\*|\[|\]", "", rest.split(" - ", 1)[1]).strip(" ,") if " - " in rest else ""
                    items.append((m.group(1), m.group(2), who[:80], section))
        _fpb.update(t=time.time(), items=items)
    return _fpb["items"]


def src_freeprog(q, n=6):
    words = norm(q)
    out = []
    items = list(_freeprog_items())
    in_title = lambda t: all(w in norm(t) or w.rstrip("s") in [x.rstrip("s") for x in norm(t)] for w in words)
    items.sort(key=lambda it: (not in_title(it[0]), not file_kind(it[1])))  # title matches first, then downloads
    for title, url, who, section in items:
        hay = set(norm(title + " " + section))
        hay |= {w[:-1] for w in hay if w.endswith("s")}  # "systems" also matches "system"
        if all(w in hay or w.rstrip("s") in hay for w in words) and not blocked(url) \
                and not PAID.search(title + " " + url) and "archive.org/details" not in url:
            out.append(dict(key="fpb:" + hashlib.sha1(url.encode()).hexdigest()[:16], source="freeprog", title=title,
                            author=who, year="", cover_url="", page_url=url, dl_url=url if file_kind(url) else "",
                            fmt=file_kind(url) or "page", license="Free online (free-programming-books)",
                            extra=section))
            if len(out) >= n:
                break
    return out


def src_web(q, n=8):
    """General web search (DuckDuckGo's plain page). Keeps book-looking results, skips pirate sites and re-uploads
    of paid books. Only results from TRUSTED sites can be auto-downloaded; the rest say 'check the license'."""
    out, seen = [], set()
    # Best phrasings from a test of 8 on DuckDuckGo (kubernetes / operating systems / machine learning, 2026-12-16):
    # "free textbook" and "creative commons book" found the most usable free books (9 each); "free ebook pdf" 5.
    for query in (q + " free textbook", q + " creative commons book"):
        page = fetch("https://lite.duckduckgo.com/lite/?q=" + urllib.parse.quote(query), headers={"User-Agent": "Mozilla/5.0"})
        for m in re.finditer(r'<a[^>]*href="([^"]+)"[^>]*class=.result-link.[^>]*>(.*?)</a>(.*?)(?=class=.result-link.|$)', page, re.S):
            link = html.unescape(m.group(1))
            if "uddg=" in link:
                link = urllib.parse.parse_qs(urllib.parse.urlparse(link).query).get("uddg", [""])[0]
            title = re.sub(r"^PDF\s+", "", html.unescape(re.sub(r"<.*?>", "", m.group(2)))).strip()
            snip = re.search(r"result-snippet[^>]*>(.*?)</td>", m.group(3), re.S)
            desc = html.unescape(re.sub(r"<.*?>", "", snip.group(1))).strip() if snip else ""
            if not link.startswith("http") or link in seen or blocked(link):
                continue
            seen.add(link)
            if PAID.search(title + " " + urllib.parse.unquote(link)):
                continue
            if re.search(r"github(usercontent)?\.com/.+\.(pdf|epub)$", link, re.I) or "/blob/" in link:
                continue  # personal GitHub folders of book files are mostly re-uploads of paid books
            if re.search(r"archive\.org|openlibrary\.org|scribd\.com|academia\.edu|researchgate\.net|slideshare", link) \
                    or re.search(r"\bbooks\b\s*(-|\||$)|free download, borrow|^free .* books", title, re.I):
                continue  # lending pages and lists of books, not a book
            kind = file_kind(link)
            text = (title + " " + desc).lower()
            bookish = kind or re.search(r"\b(e-?books?|books?|textbook|novel|stories|guide|handbook|edition)\b", text)
            free = trusted(link) or re.search(r"\b(free|open access|creative commons|cc by|public domain)\b", text)
            if not (bookish and free):
                continue
            ok = trusted(link)
            out.append(dict(key="web:" + hashlib.sha1(link.encode()).hexdigest()[:16], source="web", title=title[:200],
                            author=host(link), year="", cover_url="", page_url=link, dl_url=link if kind else "",
                            fmt=kind or "page", license="Trusted free site" if ok else "Check the site's license",
                            extra=desc[:300]))
            if len(out) >= n:
                return out
        time.sleep(1.5)
    return out


SRC_FUN = dict(gutenberg=src_gutenberg, openlibrary=src_openlibrary, textbooks=src_textbooks,
               freeprog=src_freeprog, web=src_web)


def search_all(q, sources=None, n=8):
    sources = [s for s in (sources or SOURCES) if s in SRC_FUN]
    if is_tech(q) and len(sources) > 1:
        # Gutenberg has almost no technical books, and the only Internet Archive scans we may download are pre-1930.
        sources = [s for s in sources if s not in ("gutenberg", "openlibrary")]
    results, errors = [], {}

    def run(s):
        try:
            return s, SRC_FUN[s](q, n)
        except Exception as e:  # one slow or broken site never stops the others
            return s, e
    with ThreadPoolExecutor(len(sources) or 1) as ex:
        for s, r in ex.map(run, sources):
            if isinstance(r, Exception):
                errors[s] = str(r)[:200]
            else:
                results += r
    seen, uniq = set(), []
    for r in results:  # the same book often comes back from two sources; keep the first (sources run best-first)
        k = " ".join(norm(re.sub(r"\s*[:(\[-].*$", "", r["title"])))
        if k and k in seen:
            continue
        seen.add(k); uniq.append(r)
    results = uniq
    books = rows("SELECT key,id,title FROM books")
    have = {r["key"]: r["id"] for r in books}
    have_title = {" ".join(norm(re.sub(r"\s*[:(\[-].*$", "", r["title"] or ""))): r["id"] for r in books}
    for r in results:  # already in the library, by link or by title
        r["book_id"] = have.get(r["key"]) or have_title.get(" ".join(norm(re.sub(r"\s*[:(\[-].*$", "", r["title"]))))
    return results, errors


# ------------------------------------------------------------------ downloading
def safe_name(s):
    return re.sub(r"[^\w\-. ,'()&]+", "", s).strip()[:90] or "book"


def resolve_ia(ids):
    """Internet Archive item -> a direct download of its free EPUB or PDF (never the lending copies)."""
    for ia in ids.split(","):
        meta = fetch_json("https://archive.org/metadata/" + ia)
        md = meta.get("metadata", {})
        if str(md.get("access-restricted-item", "")).lower() == "true":
            continue
        names = [f["name"] for f in meta.get("files", []) if "_encrypted" not in f["name"] and "_lcp" not in f["name"]]
        for want in (".epub", "_bw.pdf", ".pdf"):
            hit = [x for x in names if x.endswith(want)]
            if hit:
                return f"https://archive.org/download/{ia}/{urllib.parse.quote(hit[0])}", ia
    return "", ""


def download(url, dest_noext):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        ctype = (r.headers.get("Content-Type") or "").lower()
        size = int(r.headers.get("Content-Length") or 0)
        if size > MAX_BYTES:
            raise ValueError(f"too big ({size // 1048576} MB, limit {MAX_BYTES // 1048576} MB)")
        head = r.read(8)
        if head.startswith(b"%PDF"):
            ext = "pdf"
        elif head.startswith(b"PK"):
            ext = "epub"
        else:
            raise ValueError("not a PDF or EPUB file (%s)" % (ctype.split(";")[0] or "unknown type"))
        tmp = dest_noext + ".part"
        total = len(head)
        with open(tmp, "wb") as f:
            f.write(head)
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_BYTES:
                    f.close(); os.remove(tmp)
                    raise ValueError("too big (over %d MB)" % (MAX_BYTES // 1048576))
                f.write(chunk)
    final = f"{dest_noext}.{ext}"
    os.replace(tmp, final)
    return final, ext, total


def epub_cover(path):
    """Pull the cover picture out of an EPUB (it's a zip with an OPF file that names the cover)."""
    try:
        z = zipfile.ZipFile(path)
        cont = z.read("META-INF/container.xml").decode("utf-8", "replace")
        opf_path = re.search(r'full-path="([^"]+)"', cont).group(1)
        opf = z.read(opf_path).decode("utf-8", "replace")
        base = os.path.dirname(opf_path)
        href = None
        m = re.search(r'<item[^>]*properties="[^"]*cover-image[^"]*"[^>]*>', opf)
        if not m:
            cid = re.search(r'<meta[^>]*name="cover"[^>]*content="([^"]+)"', opf) or \
                re.search(r'<meta[^>]*content="([^"]+)"[^>]*name="cover"', opf)
            if cid:
                m = re.search(r'<item[^>]*id="%s"[^>]*>' % re.escape(cid.group(1)), opf)
        if m:
            href = re.search(r'href="([^"]+)"', m.group(0)).group(1)
        if not href:
            imgs = [n for n in z.namelist() if re.search(r"cover.*\.(jpe?g|png)$", n, re.I)]
            if imgs:
                return z.read(imgs[0]), imgs[0].rsplit(".", 1)[-1]
            return None, None
        name = os.path.normpath(os.path.join(base, urllib.parse.unquote(href))).replace("\\", "/")
        return z.read(name), name.rsplit(".", 1)[-1].lower()
    except Exception:
        return None, None


def save_cover(book_id, file_path, cover_url):
    data, ext = None, None
    if cover_url:
        try:
            data = fetch(cover_url, 20, binary=True)
            ext = "png" if data[:4] == b"\x89PNG" else "jpg"
            if len(data) < 1200:  # Open Library sends a 1x1 picture when it has no cover
                data = None
        except Exception:
            data = None
    if not data and file_path and file_path.endswith(".epub"):
        data, ext = epub_cover(file_path)
    if not data:
        return ""
    name = f"{book_id}.{'png' if ext == 'png' else 'jpg'}"
    with open(os.path.join(COVERS, name), "wb") as f:
        f.write(data)
    return name


GENRES = [  # first match wins; checked against the book's subjects (and title as a last resort)
    ("Science Fiction", r"science fiction|space|robot|time travel|dystopia"), ("Fantasy", r"fantasy|fairy|dragon|magic|myth|legend|folklore"),
    ("Mystery & Crime", r"detective|mystery|crime|murder|sherlock"), ("Horror", r"horror|ghost|vampire|supernatural|gothic"),
    ("Adventure", r"adventure|pirate|sea stories|voyage|exploration|western"), ("Romance", r"romance|love stories|courtship"),
    ("Poetry", r"poetry|poems|verse"), ("Plays", r"drama|plays|tragedies|comedies|theater"),
    ("Children's", r"juvenile|children|nursery"), ("Humor", r"humor|satire|wit and"),
    ("Programming & Tech", r"programming|computer|software|linux|kubernetes|devops|network|database|python|javascript|algorithm|security|cloud|unix|data science|machine learning"),
    ("Math", r"mathemat|algebra|calculus|geometry|statistic"), ("Science", r"science|physics|chemistry|biology|astronomy|nature|geology|medicine|engineering"),
    ("History", r"history|war|civilization|ancient|revolution"), ("Biography", r"biography|memoir|autobiograph|letters|diaries"),
    ("Philosophy", r"philosophy|ethics|logic"), ("Religion", r"religio|bible|christian|theology|buddh|islam"),
    ("Business & Money", r"business|economics|finance|accounting|management|marketing"), ("Games & Hobbies", r"games|role playing|dungeons|chess|hobb|crafts|cooking"),
    ("Self-Help", r"self-help|conduct of life|success|psychology"), ("Fiction", r"fiction|novel|short stories"),
]


def genre_from(subjects, title=""):
    text = " ".join(subjects).lower()
    for g, pat in GENRES:
        if re.search(pat, text):
            return g
    for g, pat in GENRES[:-1]:
        if re.search(pat, (title or "").lower()):
            return g
    return "Other"


def subjects_for(item):
    """Ask the source what the book is about (used to put it on the right genre shelf)."""
    try:
        src, key = item.get("source"), item.get("key", "")
        if src == "gutenberg":
            feed = fetch(f"https://www.gutenberg.org/ebooks/{key.split(':')[1]}.opds", 20)
            return [html.unescape(x) for x in re.findall(r'<category[^>]*term="([^"]+)"', feed)] + \
                [html.unescape(x) for x in re.findall(r"(?:Subject|Bookshelf):\s*(.*?)</p>", feed, re.S)]
        if src == "openlibrary":
            return fetch_json(f"https://openlibrary.org/works/{key.split(':')[1]}.json", 20).get("subjects", [])[:30]
        if src in ("freeprog",):
            return ["programming", item.get("extra") or ""]
        if src == "textbooks":
            return [item.get("extra") or ""]
    except Exception:
        pass
    return []


def save_find(item, topic="", request_id=None):
    """Download one find into the library. Returns the book id (or raises with a plain reason)."""
    key = item["key"]
    with lock:
        have = rows("SELECT id FROM books WHERE key=?", (key,))
        if have:
            if request_id:
                with db() as c:
                    c.execute("UPDATE requests SET status='found', found_at=?, book_id=? WHERE id=?",
                              (time.time(), have[0]["id"], request_id))
            return have[0]["id"]
        status["downloads"][key] = "downloading"
    try:
        dl = item.get("dl_url") or ""
        cover_url = item.get("cover_url") or ""
        if dl.startswith("ia:"):
            dl, ia = resolve_ia(dl[3:])
            if not dl:
                raise ValueError("Internet Archive only lends this one, so it can't be saved")
            cover_url = cover_url or f"https://archive.org/services/img/{ia}"
        if dl and blocked(dl):
            raise ValueError("that site isn't allowed")
        file_path, fmt, size = "", "link", 0
        if dl:
            sub = os.path.join(BOOKS, safe_name(item.get("source", "web")))
            os.makedirs(sub, exist_ok=True)
            name = safe_name(f"{item.get('author') or 'Unknown'} - {item.get('title') or 'Untitled'}")
            file_path, fmt, size = download(dl, os.path.join(sub, name))
        with db() as c:
            cur = c.execute("INSERT INTO books(key,title,author,source,page_url,file,fmt,size,topic,added) "
                            "VALUES(?,?,?,?,?,?,?,?,?,?)",
                            (key, item.get("title"), item.get("author"), item.get("source"), item.get("page_url"),
                             os.path.relpath(file_path, BOOKS) if file_path else "", fmt, size, topic, time.time()))
            bid = cur.lastrowid
        cov = save_cover(bid, file_path, cover_url)
        genre = genre_from(subjects_for(item) + [topic or ""], item.get("title"))
        with db() as c:
            c.execute("UPDATE books SET cover=?, genre=? WHERE id=?", (cov, genre, bid))
            c.execute("UPDATE finds SET status='saved', book_id=? WHERE key=?", (bid, key))
            if request_id:
                c.execute("UPDATE requests SET status='found', found_at=?, book_id=? WHERE id=?",
                          (time.time(), bid, request_id))
        status["downloads"][key] = "done"
        return bid
    except Exception as e:
        status["downloads"][key] = "failed: " + str(e)[:160]
        raise


# ------------------------------------------------------------------ weekly scan
def log(msg):
    status["scan_log"] = (status["scan_log"] + [time.strftime("%H:%M:%S ") + msg])[-200:]
    print(msg, flush=True)


def request_matches(req, item):
    want = [w for w in norm(req["title"]) if w not in ("the", "a", "an", "of", "and")]
    got = set(norm(item.get("title")))
    if not want or not all(w in got for w in want):
        return False
    if req.get("author"):
        return any(w in norm(item.get("author")) for w in norm(req["author"]))
    return True


def scan(reason="weekly"):
    with lock:
        if status["scanning"]:
            return False
        status["scanning"] = True
    status["scan_log"] = []
    new_by_topic, found_requests, saved = {}, [], 0
    try:
        log(f"Scan started ({reason})")
        for t in rows("SELECT * FROM topics ORDER BY id"):
            srcs = [s for s in (t["sources"] or "").split(",") if s] or SOURCES
            res, errs = search_all(t["query"], srcs)
            for s, e in errs.items():
                log(f"  {t['name']}: {s} didn't answer ({e[:80]})")
            fresh = []
            with db() as c:
                for r in res:
                    if r.get("book_id"):
                        continue
                    cur = c.execute(
                        "INSERT OR IGNORE INTO finds(key,source,topic_id,title,author,year,cover_url,page_url,dl_url,"
                        "fmt,license,extra,found_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (r["key"], r["source"], t["id"], r["title"], r["author"], r["year"], r["cover_url"],
                         r["page_url"], r["dl_url"], r["fmt"], r["license"], r.get("extra", ""), time.time()))
                    if cur.rowcount:
                        fresh.append(r)
            log(f"  {t['name']}: {len(res)} results, {len(fresh)} new")
            new_by_topic[t["name"]] = fresh
            if t["auto_save"]:
                n = 0
                for r in fresh:
                    if n >= 3 or not r["dl_url"]:
                        continue
                    if r["source"] == "web" and not trusted(r["dl_url"]):
                        continue  # only auto-save web files from sites known to give books away
                    try:
                        save_find(r, topic=t["name"]); n += 1; saved += 1
                        log(f"    saved: {r['title'][:60]}")
                    except Exception as e:
                        log(f"    couldn't save {r['title'][:40]}: {e}")
            time.sleep(2)
        for req in rows("SELECT * FROM requests WHERE status='looking'"):
            q = (req["title"] + " " + (req["author"] or "")).strip()
            res, _ = search_all(q, ["gutenberg", "openlibrary", "textbooks", "freeprog", "web"])
            hits = [r for r in res if request_matches(req, r)]
            hits.sort(key=lambda r: (not r["dl_url"], r["source"] == "web", r["fmt"] != "epub"))
            msg = "Not free anywhere yet - still looking every week"
            for r in hits:
                if not r["dl_url"] or (r["source"] == "web" and not trusted(r["dl_url"])):
                    continue
                try:
                    save_find(r, topic="Requests", request_id=req["id"])
                    found_requests.append(req["title"]); msg = "Found on " + r["source"]
                    log(f"  request found: {req['title']}")
                    break
                except Exception as e:
                    log(f"  request {req['title'][:40]}: {e}")
            else:
                if hits:
                    msg = "Only readable online: " + hits[0]["page_url"]
            with db() as c:
                c.execute("UPDATE requests SET checked=?, message=? WHERE id=?", (time.time(), msg, req["id"]))
        set_setting("last_scan", time.time())
        total = sum(len(v) for v in new_by_topic.values())
        log(f"Scan done: {total} new finds, {saved} saved, {len(found_requests)} requests found")
        notify(new_by_topic, found_requests, saved)
    except Exception:
        log("Scan failed: " + traceback.format_exc()[-300:])
    finally:
        status["scanning"] = False
    return True


def notify(new_by_topic, found_requests, saved):
    if not HOOK:
        return
    total = sum(len(v) for v in new_by_topic.values())
    if not total and not found_requests:
        return
    lines = [f"📚 **Book Scout** found {total} new free book{'s' * (total != 1)}" +
             (f", saved {saved}" if saved else "")]
    for req in found_requests:
        lines.append(f"✅ Request found: **{req}**")
    for name, items in new_by_topic.items():
        if items:
            lines.append(f"**{name}**: " + "; ".join(i["title"][:50] for i in items[:4]) +
                         (f" (+{len(items) - 4} more)" if len(items) > 4 else ""))
    lines.append(PUBLIC_URL)
    body = json.dumps({"content": "\n".join(lines)[:1900]}).encode()
    try:
        urllib.request.urlopen(urllib.request.Request(HOOK, data=body, headers={
            "Content-Type": "application/json", "User-Agent": UA}), timeout=20)
    except Exception as e:
        log(f"Discord message failed: {e}")


def scheduler():
    while True:
        try:
            lt = time.localtime()
            last = setting("last_scan", 0) or 0
            due = lt.tm_wday == SCAN_DAY and lt.tm_hour >= SCAN_HOUR and time.time() - last > 20 * 3600
            if due or time.time() - last > 8 * 86400:  # also catches up after the server was off
                if rows("SELECT 1 FROM topics UNION SELECT 1 FROM requests WHERE status='looking'"):
                    scan("weekly")
        except Exception:
            traceback.print_exc()
        time.sleep(600)


def next_scan():
    lt = time.localtime()
    days = (SCAN_DAY - lt.tm_wday) % 7
    t = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday + days, SCAN_HOUR, 0, 0, 0, 0, -1))
    if t <= time.time() and (setting("last_scan", 0) or 0) > time.time() - 20 * 3600:
        t += 7 * 86400
    return t


# ------------------------------------------------------------------ OPDS (for ebook reader apps)
def opds():
    esc = html.escape
    entries = []
    for b in rows("SELECT * FROM books WHERE file!='' ORDER BY added DESC"):
        mime = "application/epub+zip" if b["fmt"] == "epub" else "application/pdf"
        cover = f'<link rel="http://opds-spec.org/image" href="/cover/{b["id"]}"/>' \
                f'<link rel="http://opds-spec.org/image/thumbnail" href="/cover/{b["id"]}"/>'
        entries.append(f'<entry><title>{esc(b["title"] or "")}</title><id>bookscout:{b["id"]}</id>'
                       f'<updated>{time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(b["added"]))}</updated>'
                       f'<author><name>{esc(b["author"] or "")}</name></author>{cover}'
                       f'<link rel="http://opds-spec.org/acquisition" type="{mime}" href="/file/{b["id"]}"/></entry>')
    return ('<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom">'
            '<id>bookscout</id><title>Book Scout</title><updated>%s</updated>%s</feed>'
            % (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "".join(entries)))


# ------------------------------------------------------------------ generated covers
PALETTE = [("#23395b", "#e3b866"), ("#2f4f4f", "#d9c9a3"), ("#5a3e36", "#e8c39e"), ("#3f3351", "#cdb4db"),
           ("#1f4e5f", "#9ed2c6"), ("#6b2d2d", "#f0c987"), ("#2d3a2e", "#b5c99a"), ("#38404a", "#f2a65a")]


def svg_cover(b):
    """A designed stand-in cover: colour from the title, title set to fit, author and a rule at the foot."""
    h = int(hashlib.md5((b["title"] or "").encode()).hexdigest(), 16)
    bg, ac = PALETTE[h % len(PALETTE)]
    title = re.sub(r"\s*[:(\[].*$", "", b["title"] or "Untitled").strip() or (b["title"] or "Untitled")
    size = 26 if len(title) < 22 else 22 if len(title) < 44 else 18
    width = int(150 / (size * 0.52))
    lines, cur = [], ""
    for w in title.split():
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    if len(lines) > 6:
        lines = lines[:6]; lines[-1] = lines[-1][:width - 1] + "\u2026"
    lh = int(size * 1.18)
    tl = "".join(f'<tspan x="24" dy="{0 if i == 0 else lh}">{html.escape(l)}</tspan>' for i, l in enumerate(lines))
    author = html.escape((b["author"] or "").split(",")[0][:30])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 300">'
            f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".07"/>'
            f'<stop offset="1" stop-color="#000" stop-opacity=".18"/></linearGradient></defs>'
            f'<rect width="200" height="300" fill="{bg}"/><rect width="200" height="300" fill="url(#g)"/>'
            f'<rect x="0" width="9" height="300" fill="#000" opacity=".22"/><rect x="9" width="1.5" height="300" fill="#fff" opacity=".12"/>'
            f'<rect x="24" y="36" width="28" height="3" fill="{ac}"/>'
            f'<text x="24" y="{62 + size}" fill="#fff" font-family="Georgia,\'Times New Roman\',serif" font-size="{size}" '
            f'font-weight="700" letter-spacing="-.2">{tl}</text>'
            f'<rect x="24" y="252" width="152" height="1" fill="#fff" opacity=".3"/>'
            f'<text x="24" y="274" fill="{ac}" font-family="Helvetica,Arial,sans-serif" font-size="11" letter-spacing="1.2">'
            f'{author.upper()}</text></svg>')


# ------------------------------------------------------------------ web server
class H(BaseHTTPRequestHandler):
    server_version = "BookScout"

    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body)
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store" if ctype.startswith(("application/json", "text/html")) else "max-age=86400")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}") if n else {}

    def book(self, bid):
        r = rows("SELECT * FROM books WHERE id=?", (bid,))
        return r[0] if r else None

    def send_file(self, path, ctype, name=None):
        try:
            size = os.path.getsize(path)
        except OSError:
            return self.send(404, {"error": "file missing"})
        start, end = 0, size - 1
        rng = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
        if rng and (rng.group(1) or rng.group(2)):
            if rng.group(1):
                start = int(rng.group(1)); end = int(rng.group(2)) if rng.group(2) else end
            else:
                start = max(0, size - int(rng.group(2)))
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if name:
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + urllib.parse.quote(name))
        self.end_headers()
        with open(path, "rb") as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = f.read(min(65536, left))
                if not chunk:
                    break
                self.wfile.write(chunk); left -= len(chunk)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        p, qs = u.path, urllib.parse.parse_qs(u.query)
        try:
            if p == "/healthz":
                return self.send(200, "ok", "text/plain")
            if p in ("/", "/index.html"):
                return self.send(200, open(os.path.join(HERE, "index.html"), "rb").read(), "text/html; charset=utf-8")
            if p == "/read":
                return self.send(200, open(os.path.join(HERE, "reader.html"), "rb").read(), "text/html; charset=utf-8")
            if p == "/opds":
                return self.send(200, opds(), "application/atom+xml;profile=opds-catalog")
            if p == "/api/state":
                st = os.statvfs(BOOKS) if hasattr(os, "statvfs") else None
                used = sum(r["size"] or 0 for r in rows("SELECT size FROM books"))
                return self.send(200, dict(
                    topics=rows("SELECT * FROM topics ORDER BY name"),
                    requests=rows("SELECT r.*, b.title AS book_title FROM requests r LEFT JOIN books b ON b.id=r.book_id "
                                  "ORDER BY r.status='looking' DESC, r.created DESC"),
                    counts=rows("SELECT status, COUNT(*) n FROM finds GROUP BY status"),
                    scanning=status["scanning"], scan_log=status["scan_log"][-60:],
                    last_scan=setting("last_scan", 0), next_scan=next_scan(), discord=bool(HOOK),
                    used=used, free=(st.f_bavail * st.f_frsize) if st else None,
                    sources=SOURCES, blocked_extra=setting("blocked_extra", []),
                    downloads={k: v for k, v in status["downloads"].items() if v != "done"}))
            if p == "/api/finds":
                st = (qs.get("status") or ["new"])[0]
                return self.send(200, rows("SELECT f.*, t.name AS topic FROM finds f LEFT JOIN topics t ON t.id=f.topic_id "
                                           "WHERE f.status=? ORDER BY f.found_at DESC, f.id LIMIT 400", (st,)))
            if p == "/api/books":
                return self.send(200, rows("SELECT b.*, (SELECT COUNT(*) FROM notes n WHERE n.book_id=b.id) AS notes, "
                                           "(SELECT GROUP_CONCAT(shelf_id) FROM book_shelves s WHERE s.book_id=b.id) AS shelves "
                                           "FROM books b ORDER BY COALESCE(b.last_read, 0) DESC, b.added DESC"))
            if p == "/api/shelves":
                return self.send(200, rows("SELECT s.*, (SELECT COUNT(*) FROM book_shelves x WHERE x.shelf_id=s.id) AS n "
                                           "FROM shelves s ORDER BY name"))
            if p == "/api/search":
                q = (qs.get("q") or [""])[0].strip()
                if not q:
                    return self.send(400, {"error": "type something to look for"})
                res, errs = search_all(q, (qs.get("sources") or [""])[0].split(",") if qs.get("sources") else None, 10)
                return self.send(200, {"results": res, "errors": errs})
            m = re.match(r"^/api/books/(\d+)$", p)
            if m:
                b = self.book(int(m.group(1)))
                if not b:
                    return self.send(404, {"error": "no such book"})
                b["notes_list"] = rows("SELECT * FROM notes WHERE book_id=? ORDER BY created", (b["id"],))
                b["shelf_ids"] = [r["shelf_id"] for r in rows("SELECT shelf_id FROM book_shelves WHERE book_id=?", (b["id"],))]
                return self.send(200, b)
            if p == "/api/notes":
                return self.send(200, rows("SELECT n.*, b.title AS book_title FROM notes n JOIN books b ON b.id=n.book_id "
                                           "ORDER BY n.created DESC LIMIT 500"))
            m = re.match(r"^/(file|download)/(\d+)$", p)
            if m:
                b = self.book(int(m.group(2)))
                if not b or not b["file"]:
                    return self.send(404, {"error": "no file"})
                path = os.path.join(BOOKS, b["file"])
                ctype = "application/epub+zip" if b["fmt"] == "epub" else "application/pdf"
                name = safe_name(f"{b['title']}") + "." + b["fmt"] if m.group(1) == "download" else None
                return self.send_file(path, ctype, name)
            m = re.match(r"^/cover/(\d+)$", p)
            if m:
                b = self.book(int(m.group(1)))
                if not b:
                    return self.send(404, {"error": "no such book"})
                if b["cover"] and os.path.exists(os.path.join(COVERS, b["cover"])):
                    return self.send(200, open(os.path.join(COVERS, b["cover"]), "rb").read(),
                                     "image/png" if b["cover"].endswith("png") else "image/jpeg")
                return self.send(200, svg_cover(b), "image/svg+xml")
            if p == "/cover-svg":
                return self.send(200, svg_cover({"title": (qs.get("t") or [""])[0], "author": (qs.get("a") or [""])[0]}),
                                 "image/svg+xml")
            return self.send(404, {"error": "not found"})
        except BrokenPipeError:
            pass
        except Exception as e:
            traceback.print_exc()
            return self.send(500, {"error": str(e)[:300]})

    def do_POST(self):
        p = urllib.parse.urlparse(self.path).path
        try:
            d = self.body()
            if p == "/api/topics":
                name = (d.get("name") or "").strip()
                if not name:
                    return self.send(400, {"error": "give the topic a name"})
                with db() as c:
                    if d.get("id"):
                        c.execute("UPDATE topics SET name=?, query=?, auto_save=?, sources=? WHERE id=?",
                                  (name, (d.get("query") or name).strip(), int(bool(d.get("auto_save"))),
                                   ",".join(d.get("sources") or []), d["id"]))
                    else:
                        c.execute("INSERT INTO topics(name,query,auto_save,sources,created) VALUES(?,?,?,?,?)",
                                  (name, (d.get("query") or name).strip(), int(bool(d.get("auto_save"))),
                                   ",".join(d.get("sources") or []), time.time()))
                return self.send(200, {"ok": True})
            if p == "/api/topics/delete":
                with db() as c:
                    c.execute("DELETE FROM topics WHERE id=?", (d["id"],))
                    c.execute("DELETE FROM finds WHERE topic_id=? AND status!='saved'", (d["id"],))
                return self.send(200, {"ok": True})
            if p == "/api/requests":
                title = (d.get("title") or "").strip()
                if not title:
                    return self.send(400, {"error": "type the book's title"})
                with db() as c:
                    rid = c.execute("INSERT INTO requests(title,author,created,message) VALUES(?,?,?,?)",
                                    (title, (d.get("author") or "").strip(), time.time(), "Looking now...")).lastrowid
                threading.Thread(target=check_request, args=(rid,), daemon=True).start()
                return self.send(200, {"ok": True, "id": rid})
            if p == "/api/requests/delete":
                with db() as c:
                    c.execute("DELETE FROM requests WHERE id=?", (d["id"],))
                return self.send(200, {"ok": True})
            if p == "/api/requests/retry":
                with db() as c:
                    c.execute("UPDATE requests SET status='looking', message='Looking now...' WHERE id=?", (d["id"],))
                threading.Thread(target=check_request, args=(d["id"],), daemon=True).start()
                return self.send(200, {"ok": True})
            if p == "/api/save":
                item = d.get("item") or {}
                if not item.get("key"):
                    fr = rows("SELECT * FROM finds WHERE id=?", (d.get("find_id"),))
                    if not fr:
                        return self.send(404, {"error": "no such find"})
                    item = fr[0]
                    item["topic"] = (rows("SELECT name FROM topics WHERE id=?", (item["topic_id"],)) or [{"name": ""}])[0]["name"]
                try:
                    bid = save_find(item, topic=item.get("topic") or d.get("topic") or "")
                    return self.send(200, {"ok": True, "book_id": bid})
                except Exception as e:
                    return self.send(200, {"ok": False, "error": str(e)[:200]})
            if p == "/api/finds/dismiss":
                with db() as c:
                    if d.get("all"):
                        c.execute("UPDATE finds SET status='dismissed' WHERE status='new'")
                    else:
                        c.execute("UPDATE finds SET status='dismissed' WHERE id=?", (d["id"],))
                return self.send(200, {"ok": True})
            if p == "/api/scan":
                if status["scanning"]:
                    return self.send(200, {"ok": False, "error": "already scanning"})
                threading.Thread(target=scan, args=("by hand",), daemon=True).start()
                return self.send(200, {"ok": True})
            m = re.match(r"^/api/books/(\d+)/(progress|delete|finished)$", p)
            if m:
                bid, act = int(m.group(1)), m.group(2)
                b = self.book(bid)
                if not b:
                    return self.send(404, {"error": "no such book"})
                with db() as c:
                    if act == "progress":
                        c.execute("UPDATE books SET loc=?, pct=?, last_read=? WHERE id=?",
                                  (str(d.get("loc") or ""), float(d.get("pct") or 0), time.time(), bid))
                    elif act == "finished":
                        c.execute("UPDATE books SET finished=? WHERE id=?", (int(bool(d.get("finished"))), bid))
                    else:
                        c.execute("DELETE FROM books WHERE id=?", (bid,))
                        c.execute("DELETE FROM notes WHERE book_id=?", (bid,))
                        c.execute("DELETE FROM book_shelves WHERE book_id=?", (bid,))
                        c.execute("UPDATE finds SET status='new', book_id=NULL WHERE book_id=?", (bid,))
                if act == "delete":
                    for f in ([os.path.join(BOOKS, b["file"])] if b["file"] else []) + \
                             ([os.path.join(COVERS, b["cover"])] if b["cover"] else []):
                        try:
                            os.remove(f)
                        except OSError:
                            pass
                return self.send(200, {"ok": True})
            m = re.match(r"^/api/books/(\d+)/notes$", p)
            if m:
                bid = int(m.group(1))
                with db() as c:
                    if d.get("delete"):
                        c.execute("DELETE FROM notes WHERE id=? AND book_id=?", (d["delete"], bid))
                        return self.send(200, {"ok": True})
                    if d.get("id"):
                        c.execute("UPDATE notes SET note=?, color=? WHERE id=? AND book_id=?",
                                  (d.get("note") or "", d.get("color") or "yellow", d["id"], bid))
                        return self.send(200, {"ok": True, "id": d["id"]})
                    nid = c.execute("INSERT INTO notes(book_id,kind,loc,text,note,color,chapter,created) VALUES(?,?,?,?,?,?,?,?)",
                                    (bid, d.get("kind") or "highlight", str(d.get("loc") or ""), d.get("text") or "",
                                     d.get("note") or "", d.get("color") or "yellow", d.get("chapter") or "",
                                     time.time())).lastrowid
                return self.send(200, {"ok": True, "id": nid})
            if p == "/api/shelves":
                name = (d.get("name") or "").strip()[:60]
                if not name:
                    return self.send(400, {"error": "give the shelf a name"})
                with db() as c:
                    if d.get("id"):
                        c.execute("UPDATE shelves SET name=? WHERE id=?", (name, d["id"]))
                        return self.send(200, {"ok": True, "id": d["id"]})
                    c.execute("INSERT OR IGNORE INTO shelves(name,created) VALUES(?,?)", (name, time.time()))
                    sid = c.execute("SELECT id FROM shelves WHERE name=?", (name,)).fetchone()["id"]
                return self.send(200, {"ok": True, "id": sid})
            if p == "/api/shelves/delete":
                with db() as c:
                    c.execute("DELETE FROM shelves WHERE id=?", (d["id"],))
                    c.execute("DELETE FROM book_shelves WHERE shelf_id=?", (d["id"],))
                return self.send(200, {"ok": True})
            m = re.match(r"^/api/books/(\d+)/meta$", p)
            if m:
                bid = int(m.group(1))
                with db() as c:
                    if "genre" in d:
                        c.execute("UPDATE books SET genre=? WHERE id=?", ((d["genre"] or "Other").strip()[:60], bid))
                    if "topic" in d:
                        c.execute("UPDATE books SET topic=? WHERE id=?", ((d["topic"] or "").strip()[:60], bid))
                    if "shelves" in d:
                        c.execute("DELETE FROM book_shelves WHERE book_id=?", (bid,))
                        c.executemany("INSERT OR IGNORE INTO book_shelves(book_id,shelf_id) VALUES(?,?)",
                                      [(bid, int(s)) for s in d["shelves"]])
                return self.send(200, {"ok": True})
            if p == "/api/blocked":
                set_setting("blocked_extra", [s.strip().lower() for s in d.get("sites", []) if s.strip()])
                return self.send(200, {"ok": True})
            return self.send(404, {"error": "not found"})
        except Exception as e:
            traceback.print_exc()
            return self.send(500, {"error": str(e)[:300]})


def check_request(rid):
    """Look for one request right away (and again every week until it's found)."""
    req = rows("SELECT * FROM requests WHERE id=?", (rid,))
    if not req:
        return
    req = req[0]
    q = (req["title"] + " " + (req["author"] or "")).strip()
    try:
        res, _ = search_all(q)
        hits = [r for r in res if request_matches(req, r)]
        hits.sort(key=lambda r: (not r["dl_url"], r["source"] == "web", r["fmt"] != "epub"))
        msg = "Not free anywhere yet - I'll keep looking every week"
        for r in hits:
            if r["dl_url"] and not (r["source"] == "web" and not trusted(r["dl_url"])):
                try:
                    save_find(r, topic="Requests", request_id=rid)
                    msg = "Found on " + {"gutenberg": "Project Gutenberg", "openlibrary": "Internet Archive",
                                         "textbooks": "Open Textbook Library", "freeprog": "free-programming-books",
                                         "web": host(r["dl_url"])}.get(r["source"], r["source"])
                    break
                except Exception as e:
                    msg = f"Found but couldn't download ({e}) - will try again weekly"
        else:
            if hits:
                msg = "Free to read online only: " + hits[0]["page_url"]
    except Exception as e:
        msg = f"Search failed ({e}) - will try again weekly"
    with db() as c:
        c.execute("UPDATE requests SET checked=?, message=? WHERE id=?", (time.time(), msg, rid))


if __name__ == "__main__":
    init_db()
    threading.Thread(target=scheduler, daemon=True).start()
    print(f"Book Scout on :{PORT}  db={DB}  books={BOOKS}  discord={'on' if HOOK else 'off'}", flush=True)
    ThreadingHTTPServer(("", PORT), H).serve_forever()
