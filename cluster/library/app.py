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
SOURCES = ["popular", "gutenberg", "openlibrary", "textbooks", "freeprog", "web"]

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


def new_book_id(c):
    """A book id that has never been used. SQLite would hand out a deleted book's id again, and phones keep
    covers and saved books by id, so a new book could show an old book's cover or open the old file."""
    c.execute("CREATE TABLE IF NOT EXISTS counters(name TEXT PRIMARY KEY, n INTEGER NOT NULL)")
    top = c.execute("SELECT COALESCE(MAX(id), 0) FROM books").fetchone()[0]
    used = (c.execute("SELECT n FROM counters WHERE name='book'").fetchone() or [0])[0]
    n = max(top, used, 98) + 1  # 98: the highest id handed out before this counter existed
    c.execute("INSERT OR REPLACE INTO counters(name, n) VALUES('book', ?)", (n,))
    return n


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
        for col in ("description", "relates", "preview", "section"):
            if col not in cols:
                c.execute(f"ALTER TABLE books ADD COLUMN {col} TEXT DEFAULT ''")
        if "section_manual" not in cols:
            c.execute("ALTER TABLE books ADD COLUMN section_manual INTEGER DEFAULT 0")
        if "listen" not in cols:  # where you are in the audiobook: {"v": voice, "ch": chapter, "t": seconds, "at": time}
            c.execute("ALTER TABLE books ADD COLUMN listen TEXT DEFAULT ''")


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


# ------------------------------------------------------------------ famous books with official free versions
# Well-known books whose authors or publishers give them away. Every link was checked 2026-12-16.
# (title, author, page_url, direct file or "" for web-only books we copy, tags for matching, description)
FAMOUS = [
    ("Site Reliability Engineering: How Google Runs Production Systems", "Betsy Beyer, Chris Jones, Jennifer Petoff, Niall Murphy",
     "https://sre.google/sre-book/table-of-contents/", "", "devops sre reliability google operations monitoring",
     "The O'Reilly book that started SRE as a job: error budgets, SLOs, toil, monitoring, on-call and postmortems."),
    ("The Site Reliability Workbook", "Betsy Beyer, Niall Murphy, David Rensin, Kent Kawahara, Stephen Thorne",
     "https://sre.google/workbook/table-of-contents/", "", "devops sre reliability google kubernetes monitoring alerting",
     "The hands-on follow-up to the SRE book: real examples of SLOs, alerting, on-call and incident response, including on Kubernetes."),
    ("Building Secure and Reliable Systems", "Heather Adkins, Betsy Beyer, Paul Blankinship and others",
     "https://google.github.io/building-secure-and-reliable-systems/raw/toc.html", "", "security devops sre reliability google",
     "Google's O'Reilly book on designing systems that are both secure and reliable: least privilege, recovery, incident handling."),
    ("Software Engineering at Google", "Titus Winters, Tom Manshreck, Hyrum Wright",
     "https://abseil.io/resources/swe-book/html/toc.html", "", "software engineering devops testing code review computer science google",
     "How Google builds software at scale: testing, code review, version control, CI, dependency management and team culture."),
    ("Pro Git", "Scott Chacon, Ben Straub", "https://git-scm.com/book/en/v2",
     "https://github.com/progit/progit2/releases/download/2.1.450/progit.epub", "git devops version control",
     "The standard book on Git, from first commit to branching strategies and Git internals."),
    ("Kubernetes the Hard Way", "Kelsey Hightower", "https://github.com/kelseyhightower/kubernetes-the-hard-way", "",
     "kubernetes k8s docker containers devops cluster",
     "The famous step-by-step guide to building a Kubernetes cluster by hand, so you understand every piece k3s sets up for you."),
    ("Kubernetes for Full-Stack Developers", "DigitalOcean", "https://www.digitalocean.com/community/books/digitalocean-ebook-kubernetes-for-full-stack-developers",
     "https://assets.digitalocean.com/books/kubernetes-for-full-stack-developers.epub", "kubernetes k8s docker containers devops helm",
     "DigitalOcean's popular free course-book: containers, Docker, Kubernetes objects, Helm, monitoring and CI/CD."),
    ("The Twelve-Factor App", "Adam Wiggins", "https://12factor.net/", "", "devops cloud apps deployment docker kubernetes",
     "The short, famous manifesto for building apps that deploy cleanly: config in the environment, stateless processes, logs as streams."),
    ("The Linux Command Line", "William Shotts", "https://linuxcommand.org/tlcl.php",
     "https://sourceforge.net/projects/linuxcommand/files/TLCL/19.01/TLCL-19.01.pdf/download", "linux shell bash command line devops",
     "The best-known beginner-to-advanced guide to the Linux shell and bash scripting."),
    ("The Art of Unix Programming", "Eric S. Raymond", "http://www.catb.org/esr/writings/taoup/html/", "",
     "linux unix operating systems programming design",
     "A classic on the Unix philosophy: small tools, text streams, and why Linux is built the way it is."),
    ("Linux Device Drivers, 3rd Edition", "Jonathan Corbet, Alessandro Rubini, Greg Kroah-Hartman", "https://lwn.net/Kernel/LDD3/", "",
     "linux kernel operating systems drivers",
     "The O'Reilly classic on how Linux kernel drivers work, released free by its authors."),
    ("Operating Systems: Three Easy Pieces", "Remzi and Andrea Arpaci-Dusseau", "https://pages.cs.wisc.edu/~remzi/OSTEP/", "",
     "operating systems os linux kernel concurrency memory computer science",
     "The most popular free OS textbook: virtualization, concurrency and persistence, used in courses worldwide."),
    ("High Performance Browser Networking", "Ilya Grigorik", "https://hpbn.co/", "",
     "networking network computer networks tcp http web performance",
     "The well-known O'Reilly book on how networks really behave: TCP, TLS, HTTP/2, WebSockets and mobile networks."),
    ("Computer Networks: A Systems Approach", "Larry Peterson, Bruce Davie", "https://book.systemsapproach.org/", "",
     "networking network tcp ip routing computer science",
     "A leading networking textbook, now free and open: from links to routing, TCP, congestion control and applications."),
    ("Structure and Interpretation of Computer Programs", "Harold Abelson, Gerald Jay Sussman",
     "https://sarabander.github.io/sicp/html/index.xhtml", "", "computer science programming algorithms lisp scheme",
     "MIT's legendary 'wizard book' on how programs and programming languages work."),
    ("Crafting Interpreters", "Robert Nystrom", "https://craftinginterpreters.com/contents.html", "",
     "computer science programming languages compilers interpreters algorithms",
     "A much-loved book that walks you through building two complete programming-language interpreters."),
    ("Automate the Boring Stuff with Python", "Al Sweigart", "https://automatetheboringstuff.com/", "",
     "python programming automation scripting computer science",
     "The bestselling beginner Python book: write scripts that handle files, spreadsheets, the web and more."),
    ("Eloquent JavaScript", "Marijn Haverbeke", "https://eloquentjavascript.net/", "https://eloquentjavascript.net/Eloquent_JavaScript.epub",
     "javascript programming web computer science",
     "A popular, beautifully written introduction to programming with JavaScript."),
    ("The Rust Programming Language", "Steve Klabnik, Carol Nichols", "https://doc.rust-lang.org/book/", "",
     "rust programming systems computer science",
     "The official Rust book, known simply as 'the book'."),
    ("You Don't Know JS Yet", "Kyle Simpson", "https://github.com/getify/You-Dont-Know-JS", "",
     "javascript programming web",
     "A hugely popular deep dive into how JavaScript really works."),
    ("The Missing Semester of Your CS Education", "MIT (Anish Athalye, Jon Gjengset, Jose Javier Gonzalez Ortiz)",
     "https://missing.csail.mit.edu/", "", "linux shell bash git vim devops command line computer science tools",
     "MIT's famous course notes on the tools nobody teaches: shell, scripting, vim, Git, debugging, security."),
    ("Mathematics for Machine Learning", "Marc Peter Deisenroth, A. Aldo Faisal, Cheng Soon Ong",
     "https://mml-book.github.io/", "https://mml-book.github.io/book/mml-book.pdf", "math machine learning ai statistics computer science",
     "The widely used book on the maths behind machine learning: linear algebra, calculus, probability."),
    ("Dive into Deep Learning", "Aston Zhang, Zachary Lipton, Mu Li, Alexander Smola", "https://d2l.ai/",
     "https://d2l.ai/d2l-en.pdf", "machine learning deep learning ai python",
     "The interactive deep-learning book used by hundreds of universities, with runnable code."),
    ("An Introduction to Statistical Learning", "Gareth James, Daniela Witten, Trevor Hastie, Robert Tibshirani",
     "https://www.statlearning.com/", "https://www.statlearning.com/s/ISLR-Seventh-Printing.pdf",
     "statistics machine learning data science",
     "The go-to introduction to statistical learning and machine learning methods."),
    ("Pattern Recognition and Machine Learning", "Christopher M. Bishop",
     "https://www.microsoft.com/en-us/research/people/cmbishop/prml-book/",
     "https://www.microsoft.com/en-us/research/uploads/prod/2006/01/Bishop-Pattern-Recognition-and-Machine-Learning-2006.pdf",
     "machine learning statistics ai math",
     "Bishop's classic machine-learning textbook, given away free by Microsoft Research."),
    ("Algorithms", "Jeff Erickson", "https://jeffe.cs.illinois.edu/teaching/algorithms/",
     "https://jeffe.cs.illinois.edu/teaching/algorithms/book/Algorithms-JeffE.pdf", "algorithms computer science data structures",
     "A popular free algorithms textbook from the University of Illinois, often recommended alongside CLRS."),
    ("Think Python", "Allen B. Downey", "https://greenteapress.com/wp/think-python-2e/",
     "https://greenteapress.com/thinkpython2/thinkpython2.pdf", "python programming computer science",
     "One of the most recommended first programming books."),
]


def src_popular(q, n=8):
    words = [w for w in norm(q) if len(w) > 2 and w not in ("and", "the", "for", "book", "books")]
    out = []
    for title, author, page, dl, tags, desc in FAMOUS:
        hay = set(norm(title + " " + tags + " " + author))
        hay |= {w[:-1] for w in hay if w.endswith("s")}
        if words and all(w in hay or w.rstrip("s") in hay for w in words) or \
                (len(words) > 1 and " ".join(words) in tags):
            out.append(dict(key="famous:" + hashlib.sha1(page.encode()).hexdigest()[:16], source="popular", title=title,
                            author=author, year="", cover_url="", page_url=page, dl_url=dl, fmt=file_kind(dl) or "page",
                            license="Free from the author/publisher", extra=desc, description=desc))
    return out[:n]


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
               freeprog=src_freeprog, web=src_web, popular=src_popular)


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
    for r in results:
        r["relates"] = relates_line({"title": r["title"]}, r.get("extra") or "")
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


BUY_NOTE = re.compile(r"can be (?:ordered|purchased|bought)|order (?:it|the book|a copy) from|buy (?:the|this) book|"
                      r"purchase (?:the|this) book|service[- ]level agreement|register to download|sign up to download", re.I)
STOP = {"guide", "introduction", "edition", "using", "learning", "about", "their", "beginners", "volume", "second", "third"}


# ---- EPUB repair: readers parse EPUB pages as strict XML, so one stray control character or unclosed
# tag shows "This page contains the following errors" and cuts the book off there. Fix such pages.
BAD_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


def xml_ok(data):
    import xml.parsers.expat
    p = xml.parsers.expat.ParserCreate()
    p.UseForeignDTD(True)  # named entities like &nbsp; are fine
    try:
        p.Parse(data, True)
        return True
    except Exception:
        return False


def tidy_xhtml(text):
    """Re-write messy HTML as well-formed XHTML: closes tags, drops stray end tags, escapes text."""
    from html.parser import HTMLParser
    out, stack = [], []
    q = lambda v: html.escape(v or "", quote=True)

    class P(HTMLParser):
        def handle_starttag(self, tag, attrs, close=False):
            a = "".join(f' {k}="{q(v)}"' for k, v in attrs if re.match(r"^[A-Za-z_][\w:.-]*$", k))
            if tag in VOID or close:
                out.append(f"<{tag}{a}/>")
            else:
                out.append(f"<{tag}{a}>"); stack.append(tag)

        def handle_startendtag(self, tag, attrs):
            self.handle_starttag(tag, attrs, True)

        def handle_endtag(self, tag):
            if tag in stack:
                while stack:
                    t = stack.pop(); out.append(f"</{t}>")
                    if t == tag:
                        break

        def handle_data(self, d):
            out.append(html.escape(d, quote=False))

        def handle_pi(self, d):
            if d.startswith("xml"):
                out.append(f"<?{d}>")

        def handle_decl(self, d):
            out.append(f"<!{d}>")

    p = P(convert_charrefs=True)
    p.feed(BAD_CHARS.sub("", text)); p.close()
    out += [f"</{t}>" for t in reversed(stack)]
    doc = "".join(out)
    if "xmlns=" not in doc[:2000]:
        doc = re.sub(r"<html(?=[\s>])", '<html xmlns="http://www.w3.org/1999/xhtml"', doc, 1)
    return doc


def repair_epub(path):
    """Fix pages that aren't valid XML, in place. Returns how many pages were fixed."""
    try:
        z = zipfile.ZipFile(path)
    except Exception:
        return 0
    fixed, items = 0, []
    with z:
        for info in z.infolist():
            data = z.read(info)
            if info.filename.lower().endswith((".xhtml", ".html", ".htm", ".opf", ".ncx")) and not xml_ok(data):
                text = data.decode("utf-8", "replace")
                clean = BAD_CHARS.sub("", text)
                if not xml_ok(clean.encode()) and info.filename.lower().endswith((".xhtml", ".html", ".htm")):
                    clean = tidy_xhtml(text)
                if xml_ok(clean.encode()):
                    data, fixed = clean.encode(), fixed + 1
            items.append((info, data))
    if fixed:
        tmp = path + ".fix"
        with zipfile.ZipFile(tmp, "w") as out:
            for info, data in items:
                out.writestr(info.filename, data, zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED)
        os.replace(tmp, path)
    return fixed


def repair_all():
    """Once per file (remembered by size): check every saved EPUB and fix broken pages."""
    seen_path = os.path.join(os.path.dirname(DB) or ".", "epub-checked.json")
    try:
        seen = json.load(open(seen_path))
    except Exception:
        seen = {}
    for b in rows("SELECT id, title, file FROM books WHERE fmt='epub' AND file!=''"):
        path = os.path.join(BOOKS, b["file"])
        try:
            size = os.path.getsize(path)
        except OSError:
            continue
        if seen.get(b["file"]) == size:
            continue
        n = repair_epub(path)
        if n:
            print(f"repaired {n} broken page(s) in #{b['id']} {b['title']}", flush=True)
            with db() as c:  # phones compare sizes to know their saved copy is out of date
                c.execute("UPDATE books SET size=? WHERE id=?", (os.path.getsize(path), b["id"]))
        seen[b["file"]] = os.path.getsize(path)
    json.dump(seen, open(seen_path, "w"))


# ---- natural read-aloud voice: Kokoro (open source, runs on the mini PC; see k8s/66-library.yaml)
VOICE_URL = os.environ.get("VOICE_URL", "http://voice.library.svc.cluster.local:8880")
# Several voice servers may be listed, comma-separated, fastest first: the first one that answers is used.
VOICE_URLS = [u.strip().rstrip("/") for u in VOICE_URL.split(",") if u.strip()]
# (id, name, group). All tested on kokoro-fastapi v0.2.4. Grouped in the reader's voice list.
VOICES = [
    ("af_heart", "Heart (warm)", "American women"), ("af_bella", "Bella", "American women"),
    ("af_nicole", "Nicole (soft)", "American women"), ("af_sarah", "Sarah", "American women"),
    ("af_nova", "Nova", "American women"), ("af_sky", "Sky", "American women"),
    ("af_aoede", "Aoede", "American women"), ("af_kore", "Kore", "American women"),
    ("af_jessica", "Jessica", "American women"), ("af_river", "River", "American women"),
    ("af_alloy", "Alloy", "American women"),
    ("am_michael", "Michael", "American men"), ("am_fenrir", "Fenrir (deep)", "American men"),
    ("am_puck", "Puck (lively)", "American men"), ("am_onyx", "Onyx (deep)", "American men"),
    ("am_adam", "Adam", "American men"), ("am_eric", "Eric", "American men"),
    ("am_liam", "Liam", "American men"), ("am_echo", "Echo", "American men"),
    ("bf_emma", "Emma", "British women"), ("bf_isabella", "Isabella", "British women"),
    ("bf_alice", "Alice", "British women"), ("bf_lily", "Lily", "British women"),
    ("bm_fable", "Fable (storyteller)", "British men"), ("bm_george", "George", "British men"),
    ("bm_lewis", "Lewis (deep)", "British men"), ("bm_daniel", "Daniel", "British men"),
]
VOICE_IDS = {v[0] for v in VOICES}
# names the voice server uses that differ from ours (this Kokoro version only has Isabella as "v0")
VOICE_REAL = {"bf_isabella": "bf_v0isabella"}
TTS_DIR = os.path.join(BOOKS, ".tts")
tts_gate = threading.Semaphore(2)      # the mini PC's CPU makes the audio; two at a time keeps it quick
tts_locks, voice_state = {}, {}  # voice_state: url -> {"ok", "at"}


def voice_alive():
    """The voice servers that answer right now, in order (checked every 20 seconds, or 5 if it was down)."""
    now = time.time()
    for u in VOICE_URLS:
        st = voice_state.setdefault(u, {"ok": False, "at": 0})
        if now - st["at"] > (20 if st["ok"] else 5):  # a server that was down is looked at again sooner
            try:
                urllib.request.urlopen(u + "/health", timeout=3).read()
                st["ok"] = True
            except Exception:
                st["ok"] = False
            st["at"] = now
    return [u for u in VOICE_URLS if voice_state[u]["ok"]]


def voice_up():
    return bool(voice_alive())


tts_busy = [0]                       # sentences someone is waiting for right now
prep = {"queue": [], "seen": set(), "wake": threading.Event()}


def tts_prepare(voice, texts):
    """Make the voice for these sentences in the background (the rest of the chapter, the next
    chapter), so they're ready before they're needed. Newest request goes first."""
    new = []
    for t in texts:
        t = re.sub(r"\s+", " ", str(t)).strip()[:700]
        if t and (voice, t) not in prep["seen"]:
            new.append((voice, t))
    with lock:
        # what you're listening to now matters more than an older, abandoned chapter
        prep["queue"] = new + [x for x in prep["queue"] if x not in new]
        prep["queue"] = prep["queue"][:1500]
        prep["seen"] = set(prep["queue"])
    prep["wake"].set()
    return len(new)


def tts_prep_worker():
    while True:
        prep["wake"].wait(30); prep["wake"].clear()
        while True:
            with lock:
                if not prep["queue"]:
                    break
            while tts_busy[0]:  # someone is waiting for a sentence: let that go first
                time.sleep(0.2)
            with lock:
                if not prep["queue"]:
                    break
                voice, text = prep["queue"].pop(0); prep["seen"].discard((voice, text))
            try:
                if voice_up():
                    tts_file(voice, text)
                else:
                    time.sleep(10)
            except Exception:
                time.sleep(5)


def tts_file(voice, text):
    """MP3 of `text` in `voice`, made once and kept (the same sentence never has to be made twice)."""
    key = hashlib.sha1(f"{voice}\n{text}".encode()).hexdigest()
    path = os.path.join(TTS_DIR, key[:2], key + ".mp3")
    if os.path.exists(path):
        return path
    with lock:
        lk = tts_locks.setdefault(key, threading.Lock())
    with lk, tts_gate:
        if not os.path.exists(path):
            body = json.dumps({"model": "kokoro", "input": text, "voice": VOICE_REAL.get(voice, voice), "response_format": "mp3", "speed": 1.0}).encode()
            data, err = None, None
            for u in voice_alive() or VOICE_URLS:  # fastest first; if it has just gone away, the next one
                try:
                    req = urllib.request.Request(u + "/v1/audio/speech", body, {"Content-Type": "application/json"})
                    data = urllib.request.urlopen(req, timeout=120).read()
                    break
                except Exception as e:
                    err = e
                    voice_state.setdefault(u, {})["ok"] = False
                    voice_state[u]["at"] = time.time()
            if data is None:
                raise err or OSError("no voice server answered")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path + ".part", "wb") as f:
                f.write(data)
            os.replace(path + ".part", path)
    tts_locks.pop(key, None)
    return path


def _book_row(bid):
    r = rows("SELECT * FROM books WHERE id=?", (bid,))
    return r[0] if r else None


# Whole books made into audiobooks ahead of time (see audiobook.py).
import audiobook
AB = audiobook.Audiobooks(BOOKS, setting, set_setting, _book_row, tts_file, voice_up, lambda: tts_busy[0] > 0,
                          lambda: _pypdf())


def _audiobook_order():
    """Every book with a file, in the order to make the audiobooks: the ones you're reading or listening
    to (latest first), then stories and other non-technical books, then technical ones, shortest first."""
    bs = rows("SELECT id, topic, genre, size, pct, last_read, listen FROM books WHERE file != '' AND fmt IN ('epub','pdf')")
    def key(b):
        started = bool(b["pct"] or b["listen"])
        return (not started, -(b["last_read"] or 0) if started else 0, is_tech(f"{b['topic']} {b['genre']}"), b["size"] or 0)
    return [b["id"] for b in sorted(bs, key=key)]


AB.order = _audiobook_order


def check_book(path, fmt, title):
    """Refuse files that aren't really the book: one-page "now sold by..." notes, licence or
    contract PDFs, empty landing pages. Raises ValueError with a plain reason."""
    if fmt == "epub":
        repair_epub(path)
        z = zipfile.ZipFile(path)
        text = sum(len(re.sub(rb"<[^>]+>|\s+", b"", z.read(n))) for n in z.namelist()
                   if n.endswith((".xhtml", ".html", ".htm")))
        if text < 3000:
            raise ValueError("the file has almost no text - not the whole book")
        body = b" ".join(z.read(n) for n in z.namelist() if n.endswith((".xhtml", ".html", ".htm")))
        plain = re.sub(rb"<[^>]+>|&[#\w]+;", b"", body).decode("utf-8", "replace")
        if plain and sum(ch.isalpha() or ch.isspace() for ch in plain) / len(plain) < 0.6:
            raise ValueError("the file is unreadable (it's mostly binary data, not text)")
        return
    if fmt != "pdf":
        return
    r = _pypdf().PdfReader(path)
    n = len(r.pages)
    if n < 5:
        raise ValueError(f"the PDF is only {n} page{'s' if n != 1 else ''} - not the whole book")
    first = " ".join((r.pages[i].extract_text() or "") for i in range(min(6, n)))
    if n < 40 and BUY_NOTE.search(first):
        raise ValueError("the free copy was replaced by a note about buying the book")
    words = [w for w in re.findall(r"[a-z]{5,}", (title or "").lower()) if w not in STOP]
    flat = re.sub(r"\s+", "", first.lower())
    readable = len(re.findall(r"\b(?:the|and|of|to|is)\b", first.lower())) >= 15  # some PDFs' text comes out as garbage
    if readable and words and not any(w in flat for w in words):
        raise ValueError("the PDF there isn't this book")


def checked(res, title):
    """check_book on a fresh download; deletes the file if it isn't the book."""
    path, fmt, size = res
    try:
        check_book(path, fmt, title)
    except Exception:
        if os.path.exists(path):
            os.remove(path)
        raise
    return path, fmt, os.path.getsize(path)  # check_book may have repaired it


def save_find(item, topic="", request_id=None):
    """Download one find into the library. Returns the book id (or raises with a plain reason)."""
    key = item["key"]
    with lock:
        have = rows("SELECT id FROM books WHERE key=?", (key,))
        if not have and item.get("title"):  # the same book found through another source: don't add it twice
            want = re.sub(r"[^a-z0-9]", "", item["title"].lower())
            have = [b for b in rows("SELECT id, title FROM books") if len(want) > 5 and re.sub(r"[^a-z0-9]", "", (b["title"] or "").lower()) == want]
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
        sub = os.path.join(BOOKS, safe_name(item.get("source", "web")))
        os.makedirs(sub, exist_ok=True)
        dest = os.path.join(sub, safe_name(f"{item.get('author') or 'Unknown'} - {item.get('title') or 'Untitled'}"))
        if dl:
            try:
                file_path, fmt, size = checked(download(dl, dest), item.get("title"))
            except Exception:
                if not item.get("page_url"):
                    raise
        if not file_path:
            file_path, fmt, size = checked(offline_copy(item, dest), item.get("title"))  # web-only book: keep our own copy
        with db() as c:
            cur = c.execute("INSERT INTO books(id,key,title,author,source,page_url,file,fmt,size,topic,added) "
                            "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                            (new_book_id(c), key, item.get("title"), item.get("author"), item.get("source"), item.get("page_url"),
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
        desc = item.get("description") or (item.get("extra") if item.get("source") == "popular" else "")
        if desc:
            with db() as c:
                c.execute("UPDATE books SET description=? WHERE id=?", (desc[:600], bid))
        threading.Thread(target=describe_book, args=(bid,), daemon=True).start()
        return bid
    except Exception as e:
        status["downloads"][key] = "failed: " + str(e)[:160]
        raise


# ------------------------------------------------------------------ offline copies of web-only books
# Everything is kept on the server. A book that is "read online" gets, in order of preference:
#   1. the PDF/EPUB its own page links to (or its GitHub release files),
#   2. its chapter PDFs joined into one PDF (with a contents entry per chapter),
#   3. its web pages (the page and the chapter pages it links to) made into an EPUB.
PAGE_SKIP = re.compile(r"\.(png|jpe?g|gif|svg|webp|css|js|zip|tar|gz|mp4|mp3|ico|xml|json|txt|md)$", re.I)


def _pypdf():
    """pypdf is the one non-stdlib helper (for joining chapter PDFs). Installed once into the data folder."""
    lib = os.path.join(os.path.dirname(DB), "pylib")
    if lib not in __import__("sys").path:
        __import__("sys").path.insert(0, lib)
    try:
        import pypdf
        return pypdf
    except ImportError:
        import subprocess, sys
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--target", lib, "pypdf"],
                       check=True, timeout=300)
        import importlib
        importlib.invalidate_caches()
        import pypdf
        return pypdf


def _links(page, base):
    out = []
    for m in re.finditer(r'<a\b[^>]*?href\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))[^>]*>(.*?)</a>', page, re.S | re.I):
        href = (m.group(1) or m.group(2) or m.group(3) or "").split("#")[0].strip()
        if not href:
            continue
        url = urllib.parse.urljoin(base, html.unescape(href))
        text = html.unescape(re.sub(r"<.*?>", " ", m.group(4)))
        text = re.sub(r"\s+", " ", text).strip()
        if url.startswith("http") and not blocked(url):
            out.append((url, text))
    return out


def _file_links(links):
    seen, out = set(), []
    for url, text in links:
        p = urllib.parse.urlparse(url).path.lower()
        kind = "epub" if ".epub" in p else "pdf" if ".pdf" in p else ""
        if kind and url not in seen:
            seen.add(url); out.append((url, text, kind))
    return out


def _github_release_files(url):
    m = re.match(r"https?://github\.com/([^/]+)/([^/#?]+)", url)
    if not m:
        return []
    try:
        rel = fetch_json(f"https://api.github.com/repos/{m.group(1)}/{m.group(2)}/releases/latest", 20)
    except Exception:
        return []
    return [(a["browser_download_url"], a["name"], file_kind(a["browser_download_url"]))
            for a in rel.get("assets", []) if file_kind(a["browser_download_url"])]


def _try_downloads(cands, dest):
    for url, _, _ in cands[:4]:
        try:
            return download(url, dest)
        except Exception:
            continue
    return None


def _join_pdfs(parts, dest):
    pypdf = _pypdf()
    w, total, got = pypdf.PdfWriter(), 0, 0
    tmpdir = dest + ".parts"
    os.makedirs(tmpdir, exist_ok=True)
    try:
        for i, (url, text, _) in enumerate(parts):
            try:
                path, _, size = download(url, os.path.join(tmpdir, f"{i:03d}"))
            except Exception:
                continue
            total += size
            if total > MAX_BYTES:
                break
            start = len(w.pages)
            try:
                w.append(path)
            except Exception:
                continue
            if len(w.pages) > start:
                w.add_outline_item(text or f"Part {i + 1}", start)
                got += 1
            time.sleep(0.3)
        if got < 2:
            raise ValueError("couldn't join the chapter PDFs")
        with open(dest + ".pdf", "wb") as f:
            w.write(f)
        return dest + ".pdf", "pdf", os.path.getsize(dest + ".pdf")
    finally:
        for f in os.listdir(tmpdir):
            os.remove(os.path.join(tmpdir, f))
        os.rmdir(tmpdir)


class _Clean(__import__("html.parser").parser.HTMLParser):
    """Turns a web page into plain, well-formed XHTML: headings, paragraphs, lists, code, quotes, tables."""
    BLOCK = {"h1", "h2", "h3", "h4", "h5", "h6", "p", "pre", "ul", "ol", "li", "blockquote", "table", "tr", "td",
             "th", "dl", "dt", "dd", "figcaption"}
    INLINE = {"em", "strong", "b", "i", "code", "sub", "sup", "kbd", "var", "samp"}
    SKIP = {"script", "style", "nav", "header", "footer", "aside", "form", "svg", "button", "noscript", "iframe",
            "select", "template", "head", "title", "object", "canvas", "math"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.stack, self.skip, self.title = [], [], 0, ""
        self._h = None
        self.list_depth, self.list_mark, self.items, self.link_chars, self.all_chars, self.in_a = 0, 0, 0, 0, 0, 0

    def _list_open(self, tag):
        if tag in ("ul", "ol"):
            if self.list_depth == 0:
                self.list_mark, self.items, self.link_chars, self.all_chars = len(self.out), 0, 0, 0
            self.list_depth += 1
        elif tag == "li" and self.list_depth:
            self.items += 1

    def _list_close(self, tag):
        if tag in ("ul", "ol") and self.list_depth:
            self.list_depth -= 1
            if self.list_depth == 0 and self.items >= 5 and self.link_chars > 0.6 * max(1, self.all_chars):
                del self.out[self.list_mark:]  # a menu or table of contents made of links, not book text

    def handle_starttag(self, tag, attrs):
        if self.skip or tag in self.SKIP:
            if tag in self.SKIP and tag not in ("br", "img"):
                self.skip += 1
            return
        if tag == "br":
            self.out.append("<br/>")
        elif tag == "img":
            alt = (dict(attrs).get("alt") or "").strip()
            if len(alt) > 25:  # describe real figures; skip logos and icons
                self.out.append(f"<em>[{html.escape(alt)}]</em>")
        elif tag == "a":
            self.in_a += 1
        elif tag in self.BLOCK or tag in self.INLINE:
            self._list_open(tag)
            if tag in ("h1", "h2") and not self.title:
                self._h = []
            self.stack.append(tag)
            self.out.append(f"<{tag}>")
        elif tag in ("div", "section", "article", "main"):
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if tag == "a":
            self.in_a = max(0, self.in_a - 1)
            return
        if self.skip or tag not in self.stack:
            return
        while self.stack:
            t = self.stack.pop()
            self.out.append(f"</{t}>")
            if t == tag:
                break
        self._list_close(tag)
        if tag in ("h1", "h2") and self._h is not None:
            self.title = re.sub(r"\s+", " ", "".join(self._h)).strip().strip("¶#").strip()
            self._h = None

    def handle_data(self, data):
        if self.skip:
            return
        if self._h is not None:
            self._h.append(data)
        if self.list_depth:
            n = len(data.strip())
            self.all_chars += n
            if self.in_a:
                self.link_chars += n
        self.out.append(html.escape(data, quote=False))

    def xhtml(self):
        while self.stack:
            self.out.append(f"</{self.stack.pop()}>")
        body = re.sub(r"(<p>\s*</p>|\n{3,})", "\n", "".join(self.out))
        return body


def _main_part(page):
    for tag in ("main", "article"):
        m = re.search(rf"<{tag}\b[^>]*>(.*)</{tag}>", page, re.S | re.I)
        if m and len(m.group(1)) > 500:
            return m.group(1)
    m = re.search(r"<body\b[^>]*>(.*)</body>", page, re.S | re.I)
    return m.group(1) if m else page


def _chapter(page):
    c = _Clean()
    try:
        c.feed(_main_part(page)); c.close()
    except Exception:
        pass
    t = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I)
    title = c.title or (html.unescape(re.sub(r"\s+", " ", t.group(1))).strip() if t else "")
    return title[:120], c.xhtml()


def md_to_xhtml(md):
    """Small Markdown -> XHTML (headings, code blocks, lists, quotes, paragraphs, emphasis, inline code, links)."""
    e = lambda s: html.escape(s, quote=False)

    def inline(t):
        t = e(t)
        t = re.sub(r"!\[([^\]]*)\]\([^)]*\)", lambda m: f"<em>[{m.group(1)}]</em>" if m.group(1) else "", t)
        t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
        t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
        t = re.sub(r"\*\*([^*]+)\*\*|__([^_]+)__", lambda m: f"<strong>{m.group(1) or m.group(2)}</strong>", t)
        t = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?!\w)|(?<!\w)_([^_\n]+)_(?!\w)", lambda m: f"<em>{m.group(1) or m.group(2)}</em>", t)
        return t
    out, para, lst, code, fence = [], [], None, [], None
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)

    def flush():
        nonlocal para, lst
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>"); para = []
        if lst:
            out.append(f"</{lst}>"); lst = None
    for line in md.splitlines():
        if fence is not None:
            if line.strip().startswith(fence):
                out.append("<pre>" + e("\n".join(code)) + "</pre>"); code, fence = [], None
            else:
                code.append(line)
            continue
        s = line.strip()
        m = re.match(r"(```+|~~~+)", s)
        if m:
            flush(); fence = m.group(1); continue
        if not s:
            flush(); continue
        if re.match(r"<[^>]+>$", s):
            continue  # raw HTML tags in Markdown (badges, divs)
        h = re.match(r"(#{1,6})\s+(.*?)\s*#*$", s)
        if h:
            flush(); n = len(h.group(1)); out.append(f"<h{n}>{inline(h.group(2))}</h{n}>"); continue
        li = re.match(r"([-*+]|\d+[.)])\s+(.*)", s)
        if li:
            kind = "ol" if li.group(1)[0].isdigit() else "ul"
            if para:
                out.append("<p>" + inline(" ".join(para)) + "</p>"); para = []
            if lst != kind:
                if lst:
                    out.append(f"</{lst}>")
                out.append(f"<{kind}>"); lst = kind
            out.append("<li>" + inline(li.group(2)) + "</li>"); continue
        if s.startswith(">"):
            flush(); out.append("<blockquote><p>" + inline(s.lstrip("> ")) + "</p></blockquote>"); continue
        if re.match(r"(-{3,}|\*{3,}|_{3,})$", s) or re.match(r"\|?\s*:?-{3,}", s):
            flush(); continue
        if lst and line.startswith(("  ", "\t")):
            out[-1] = out[-1][:-5] + " " + inline(s) + "</li>"; continue
        if lst:
            out.append(f"</{lst}>"); lst = None
        para.append(s)
    if fence is not None:
        out.append("<pre>" + e("\n".join(code)) + "</pre>")
    flush()
    return "\n".join(out)


def _github_book(url):
    """A book kept as Markdown chapters in a GitHub repo -> list of (title, xhtml) chapters."""
    m = re.match(r"https?://github\.com/([^/]+)/([^/#?]+)", url)
    if not m:
        return []
    owner, repo = m.group(1), m.group(2)
    info = fetch_json(f"https://api.github.com/repos/{owner}/{repo}", 20)
    branch = info.get("default_branch", "main")
    tree = fetch_json(f"https://api.github.com/repos/{owner}/{repo}/git/trees/{branch}?recursive=1", 30)
    skip = re.compile(r"(^|/)(license|contributing|code_of_conduct|changelog|security|\.github|translations?|"
                      r"node_modules|vendor|docs?/api)(/|\.|$)|(^|/)(?!readme)[^/]*\.(?!md$)", re.I)
    paths = [t["path"] for t in tree.get("tree", []) if t["type"] == "blob" and t["path"].lower().endswith(".md")
             and not skip.search(t["path"])]
    # chapters: a folder of numbered files beats the README; drop "-ebook" / translated duplicates
    nat = lambda p: [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", p)]
    paths.sort(key=lambda p: (p.lower() != "readme.md", p.count("/") == 0, nat(p)))
    body_paths = [p for p in paths if p.lower() != "readme.md"]
    if len(body_paths) >= 3:
        stems = {re.sub(r"-ebook(?=\.md$)", "", p) for p in body_paths}
        body_paths = [p for p in body_paths if not (p.endswith("-ebook.md") and re.sub(r"-ebook(?=\.md$)", "", p) in stems)]
        paths = body_paths
    chapters = []
    for p in paths[:150]:
        try:
            md = fetch(f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{urllib.parse.quote(p)}", 25)
        except Exception:
            continue
        body = md_to_xhtml(md)
        if len(re.sub(r"<.*?>|\s", "", body)) < 200:
            continue
        h = re.search(r"<h[12]>(.*?)</h[12]>", body)
        title = html.unescape(re.sub(r"<.*?>", "", h.group(1))) if h else re.sub(r"[-_]", " ", p.rsplit("/", 1)[-1][:-3])
        chapters.append((title[:120], body))
        time.sleep(0.2)
    return chapters


def _web_epub(item, start_url, first_page, dest, max_pages=120, chapters=None, hop=True):
    """The book's page plus the chapter pages it links to (same site, same folder), as one EPUB."""
    u = urllib.parse.urlparse(start_url)
    folder = u.path if u.path.endswith("/") else \
        u.path + "/" if u.path and not re.search(r"\.\w+$", u.path) else u.path.rsplit("/", 1)[0] + "/"
    if folder.count("/") > 2 and u.path.endswith("/") and not re.search(r"\.\w+$", u.path):
        folder = u.path.rstrip("/").rsplit("/", 1)[0] + "/"   # /book/table-of-contents/ -> /book/
    if chapters:
        return _write_epub(item, start_url, chapters, dest)
    order, seen = [start_url], {start_url.rstrip("/")}
    for url, _ in _links(first_page, start_url):
        p = urllib.parse.urlparse(url)
        if p.netloc != u.netloc or not p.path.startswith(folder) or PAGE_SKIP.search(p.path) \
                or ".pdf" in p.path.lower() or ".epub" in p.path.lower():
            continue
        clean = urllib.parse.urlunparse(p._replace(fragment="", query="")).rstrip("/")
        if clean not in seen:
            seen.add(clean); order.append(urllib.parse.urlunparse(p._replace(fragment="")))
    chapters, total = [], 0
    for i, url in enumerate(order[:max_pages]):
        try:
            page = first_page if i == 0 else fetch(url, 25)
        except Exception:
            continue
        title, body = _chapter(page)
        if len(re.sub(r"<.*?>|\s", "", body)) < 200:
            continue  # empty or only menus
        total += len(body)
        if total > 40 * 1024 * 1024:
            break
        chapters.append((title or f"Part {len(chapters) + 1}", body))
        if i:
            time.sleep(0.4)  # gentle on the site
    text = sum(len(re.sub(r"<.*?>|\s", "", b)) for _, b in chapters)
    if hop and (len(chapters) < 3 or text < 20000):
        # the page may only be a cover page with a "read online" / contents link: follow it once
        for url, label in _links(first_page, start_url):
            if host(url) == u.netloc and url.rstrip("/") != start_url.rstrip("/") and not PAGE_SKIP.search(url) \
                    and re.search(r"read|online|html|contents|start|begin|toc|preface|chapter", label + " " + url, re.I):
                try:
                    page2 = fetch(url, 25)
                    return _web_epub(item, url, page2, dest, max_pages, hop=False)
                except Exception:
                    continue
    if not chapters or text < 3000:
        raise ValueError("only a landing page there - the book itself can't be downloaded")
    return _write_epub(item, start_url, chapters, dest)


def _write_epub(item, start_url, chapters, dest):
    title = item.get("title") or "Untitled"
    author = item.get("author") or ""
    uid = "bookscout-" + hashlib.sha1(start_url.encode()).hexdigest()[:16]
    e = lambda s: html.escape(s or "", quote=True)
    tmp = dest + ".epub.part"
    with zipfile.ZipFile(tmp, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip")  # first and uncompressed, as EPUB requires
        z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:'
                   'opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" '
                   'media-type="application/oebps-package+xml"/></rootfiles></container>', zipfile.ZIP_DEFLATED)
        css = ("body{font-family:Georgia,serif;line-height:1.55} pre{white-space:pre-wrap;font-size:.85em;"
               "background:#f3f1ec;padding:.6em;border-radius:4px} code{font-size:.9em} td,th{padding:2px 6px;"
               "border:1px solid #ccc} table{border-collapse:collapse} .src{font-size:.8em;color:#777}")
        z.writestr("OEBPS/style.css", css, zipfile.ZIP_DEFLATED)
        man, spine, nav = [], [], []
        for i, (ct, body) in enumerate(chapters):
            name = f"c{i:03d}.xhtml"
            heading = "" if re.search(r"<h[12]>", body[:600]) else f"<h2>{e(ct)}</h2>"
            doc = (f'<?xml version="1.0" encoding="utf-8"?><!DOCTYPE html><html xmlns="http://www.w3.org/1999/xhtml">'
                   f'<head><title>{e(ct)}</title><link rel="stylesheet" href="style.css"/></head><body>'
                   f'{heading}{body}</body></html>')
            z.writestr("OEBPS/" + name, doc, zipfile.ZIP_DEFLATED)
            man.append(f'<item id="c{i}" href="{name}" media-type="application/xhtml+xml"/>')
            spine.append(f'<itemref idref="c{i}"/>')
            nav.append(f'<li><a href="{name}">{e(ct)}</a></li>')
        z.writestr("OEBPS/nav.xhtml", '<?xml version="1.0" encoding="utf-8"?><!DOCTYPE html><html xmlns="http://www.w3.org/'
                   '1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>Contents</title></head><body>'
                   f'<nav epub:type="toc"><h1>Contents</h1><ol>{"".join(nav)}</ol></nav></body></html>', zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/content.opf", '<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" '
                   'version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
                   f'<dc:identifier id="uid">{uid}</dc:identifier><dc:title>{e(title)}</dc:title>'
                   f'<dc:creator>{e(author)}</dc:creator><dc:language>en</dc:language><dc:source>{e(start_url)}</dc:source>'
                   f'<meta property="dcterms:modified">{time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}</meta>'
                   '</metadata><manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
                   '<item id="css" href="style.css" media-type="text/css"/>' + "".join(man) +
                   '</manifest><spine>' + "".join(spine) + '</spine></package>', zipfile.ZIP_DEFLATED)
    os.replace(tmp, dest + ".epub")
    return dest + ".epub", "epub", os.path.getsize(dest + ".epub")


def _book_order(page, files):
    """Chapter links are often laid out in a table by column; if each has a chapter number just before it, use it."""
    flat = re.sub(r"\s+", " ", page)
    nums = []
    for url, text, kind in files:
        name = url.rsplit("/", 1)[-1]
        i = flat.find(name)
        i = flat.rfind("<a", 0, i) if i > 0 else -1
        before = re.sub(r"<[^>]*>", " ", flat[max(0, i - 160):i]) if i > 0 else ""
        m = re.search(r"\b(\d{1,3})\s*$", before.strip())
        nums.append(int(m.group(1)) if m else None)
    have = [n for n in nums if n is not None]
    if len(have) >= 0.7 * len(files) and len(set(have)) >= 0.8 * len(have):
        front = re.compile(r"dedicat|preface|foreword|^toc$|contents|copyright|title", re.I)
        rank = lambda k: 0 if nums[k] is None and front.search(files[k][1]) else 2 if nums[k] is None else 1
        order = sorted(range(len(files)), key=lambda k: (rank(k), nums[k] or 0, k))  # front matter, chapters, appendices
        return [files[k] for k in order]
    return files


def offline_copy(item, dest):
    """Keep a copy of a web-only book on the server. Returns (path, fmt, size)."""
    url = item.get("page_url") or ""
    if not url or blocked(url):
        raise ValueError("no page to copy")
    words = [w for w in norm(item.get("title")) if len(w) > 3]
    rel = _github_release_files(url)
    if rel:
        rel.sort(key=lambda c: c[2] != "epub")
        got = _try_downloads(rel, dest)
        if got:
            return got
    if re.match(r"https?://github\.com/[^/]+/[^/#?]+/?$", url):
        ch = _github_book(url)
        if ch and sum(len(b) for _, b in ch) > 5000:
            return _write_epub(item, url, ch, dest)
    if "digitalocean.com/community/books/" in url:  # their books sit at assets.digitalocean.com/books/<slug>.epub
        slug = url.rstrip("/").rsplit("/", 1)[-1]
        guesses = [slug, re.sub(r"^(digitalocean-ebook-|sysadmin-ebook-)", "", slug)]
        got = _try_downloads([(f"https://assets.digitalocean.com/books/{g}.{x}", "", x) for g in dict.fromkeys(guesses)
                              for x in ("epub", "pdf")], dest)
        if got:
            return got
    page = fetch(url, 30)
    if page.lstrip().startswith(("%PDF", "PK\x03\x04")) or len(BAD_CHARS.findall(page[:20000])) > 20:
        raise ValueError("the link is a file, not a web page, and that file isn't the whole book")
    files = [f for f in _file_links(_links(page, url)) if not PAID.search(f[0] + " " + f[1])]
    # one file that is clearly the whole book: its name or link text matches the title, or says book/full/download
    flat = re.sub(r"\s+", " ", page)

    def whole(c):
        i = flat.find(c[0].rsplit("/", 1)[-1] if not c[0].endswith("/download") else c[0].split("/")[-2])
        i = flat.rfind("<a", 0, i) if i > 0 else -1
        context = re.sub(r"<[^>]*>", " ", flat[max(0, i - 150):i]) if i > 0 and len(files) <= 3 else ""  # "Download it <a>here</a>"
        path = urllib.parse.unquote(urllib.parse.urlparse(c[0]).path)
        hay = set(norm(path + " " + c[1] + " " + context))
        hay |= {w for w in words if w in re.sub(r"[^a-z]", "", path.lower())}  # "ComputerNetworks.epub"
        foreign = hay & {"arabic", "spanish", "espanol", "french", "francais", "german", "deutsch", "chinese", "russian",
                         "portuguese", "italian", "japanese", "korean", "turkish", "persian", "hindi", "translation"}
        return (sum(w in hay for w in words) + 2 * bool(hay & {"book", "fullbook", "full", "entire", "whole", "download"})
                - 6 * bool(foreign))  # an English edition before translations
    best = sorted([c for c in files if whole(c) > 0], key=lambda c: (-whole(c), c[2] != "epub"))
    if best and (len(files) <= 3 or whole(best[0]) >= 3 or
                 sum(w in re.sub(r"[^a-z]", "", best[0][0].lower()) for w in words) >= 2):
        got = _try_downloads(best, dest)
        if got:
            return got
    hm = re.search(r"/handle/(\d+/\d+)", url)
    if hm and not files:  # DSpace university repositories (theses): files live at /bitstream/handle/<id>/<name>
        names = list(dict.fromkeys(re.findall(r"([\w.\-]+\.(?:pdf|epub))\b", re.sub(r"<[^>]+>", " ", page))))
        u0 = urllib.parse.urlparse(url)
        got = _try_downloads([(f"{u0.scheme}://{u0.netloc}/bitstream/handle/{hm.group(1)}/{urllib.parse.quote(n)}", n,
                               file_kind(n)) for n in names], dest)
        if got:
            return got
    same = [c for c in files if c[2] == "pdf" and host(c[0]) == host(url)]
    if len(same) >= 4:
        same = _book_order(page, same)
        try:
            return _join_pdfs(same[:120], dest)
        except Exception as e:
            print("join failed:", e, flush=True)
    if len(files) in (1, 2):
        got = _try_downloads(files, dest)
        if got:
            return got
    return _web_epub(item, url, page, dest)


# ------------------------------------------------------------------ about each book: description, why it's for you, preview
# "About me" (Settings) lists what you're into. Each book is matched against it to say how it relates to you.
ABOUT_ME = ("Learning DevOps on my own homelab: a k3s Kubernetes cluster on Raspberry Pis and a mini PC, Docker, "
            "Linux servers, networking and Tailscale, Argo CD GitOps, Prometheus and Grafana monitoring, backups, "
            "bash scripting, Python, CI/CD with GitHub Actions, and computer science foundations like algorithms, "
            "data structures and operating systems.")
INTERESTS = {  # word in a book -> (how it shows up in your world, "lab" = homelab skill, "cs" = foundations)
    "kubernetes": ("Kubernetes (your k3s cluster)", "lab"), "kubectl": ("kubectl", "lab"), "docker": ("Docker", "lab"),
    "container": ("containers", "lab"), "helm": ("Helm charts", "lab"), "gitops": ("GitOps (your Argo CD)", "lab"),
    "linux": ("Linux", "lab"), "bash": ("bash scripting", "lab"), "shell": ("the shell", "lab"), "ssh": ("SSH", "lab"),
    "network": ("networking", "lab"), "tcp": ("TCP/IP", "lab"), "dns": ("DNS (your Pi-hole)", "lab"),
    "socket": ("sockets", "lab"), "firewall": ("firewalls", "lab"), "monitoring": ("monitoring (Prometheus + Grafana)", "lab"),
    "prometheus": ("Prometheus", "lab"), "grafana": ("Grafana", "lab"), "alert": ("alerting", "lab"),
    "reliability": ("reliability / SRE", "lab"), "on-call": ("being on call", "lab"), "outage": ("outages", "lab"),
    "backup": ("backups (your B2 jobs)", "lab"), "git": ("Git", "lab"), "continuous integration": ("CI/CD", "lab"),
    "deploy": ("deployments", "lab"), "kernel": ("the Linux kernel", "lab"), "file system": ("file systems", "lab"),
    "virtual machine": ("virtual machines", "lab"), "ansible": ("Ansible", "lab"), "terraform": ("Terraform", "lab"),
    "automation": ("automation", "lab"), "load balanc": ("load balancing", "lab"), "systemd": ("systemd", "lab"),
    "python": ("Python", "cs"), "algorithm": ("algorithms", "cs"), "data structure": ("data structures", "cs"),
    "operating system": ("operating systems", "cs"), "concurrency": ("concurrency", "cs"), "scheduling": ("scheduling", "cs"),
    "statistics": ("statistics", "cs"), "probability": ("probability", "cs"), "proof": ("proofs", "cs"),
    "recursion": ("recursion", "cs"), "complexity": ("complexity", "cs"), "graph": ("graphs", "cs"),
    "virtual memory": ("virtual memory", "cs"), "compiler": ("compilers", "cs"),
}
GENERIC = {"compiler", "graph", "proof", "complexity", "shell", "network", "alert", "deploy", "automation", "container", "python",
           "statistics", "probability", "scheduling", "git", "backup", "outage"}  # everyday words: need several mentions


def book_text(path, fmt, pages=25):
    """Plain text from the start of a book (for the preview and for matching it to you)."""
    try:
        if fmt == "epub":
            z = zipfile.ZipFile(path)
            cont = z.read("META-INF/container.xml").decode("utf-8", "replace")
            opf_path = re.search(r'full-path="([^"]+)"', cont).group(1)
            opf = z.read(opf_path).decode("utf-8", "replace")
            base = os.path.dirname(opf_path)
            items = dict(re.findall(r'<item\b[^>]*?id="([^"]+)"[^>]*?href="([^"]+)"', opf))
            items.update({i: h for h, i in re.findall(r'<item\b[^>]*?href="([^"]+)"[^>]*?id="([^"]+)"', opf)})
            desc = re.search(r"<dc:description[^>]*>(.*?)</dc:description>", opf, re.S)
            parts = []
            for idref in re.findall(r'<itemref\b[^>]*idref="([^"]+)"', opf)[:pages]:
                href = items.get(idref)
                if not href:
                    continue
                try:
                    raw = z.read(os.path.normpath(os.path.join(base, urllib.parse.unquote(href))).replace("\\", "/"))
                except KeyError:
                    continue
                t = re.sub(r"<(script|style)\b.*?</\1>", " ", raw.decode("utf-8", "replace"), flags=re.S | re.I)
                parts.append(html.unescape(re.sub(r"<[^>]+>", " ", t)))
            d = html.unescape(re.sub(r"<[^>]+>", " ", desc.group(1))).strip() if desc else ""
            return parts, d
        if fmt == "pdf":
            pypdf = _pypdf()
            r = pypdf.PdfReader(path)
            parts = []
            for i in range(min(len(r.pages), pages)):
                try:
                    parts.append(r.pages[i].extract_text() or "")
                except Exception:
                    parts.append("")
            d = ""
            try:
                d = str((r.metadata or {}).get("/Subject") or "")
            except Exception:
                pass
            return parts, d
    except Exception as e:
        print("book_text:", e, flush=True)
    return [], ""


SKIP_CH = re.compile(r"^(table of )?contents|^foreword|^preface|^part\b|^index|^acknowledg|^copyright|^bibliograph|"
                     r"^about|^dedication|^cover|^title|^colophon|^references|^glossary|^appendix|^notes?$|^license|read the latest|print copies|view page|this book|^how to (use|read)|^what's new|feedback|"
                     r"^problem:|^perspective|^further reading|^exercises|^summary$|^dedicat", re.I)


def chapter_names(path, fmt, title=""):
    names = []
    try:
        if fmt == "epub":
            z = zipfile.ZipFile(path)
            nav = next((n for n in z.namelist() if re.search(r"(nav\.xhtml|toc\.ncx)$", n)), None)
            if nav:
                raw = z.read(nav).decode("utf-8", "replace")
                names = [html.unescape(re.sub(r"<[^>]+>", "", x)) for x in
                         re.findall(r"<(?:a|text)\b[^>]*>(.*?)</(?:a|text)>", raw, re.S)]
        elif fmt == "pdf":
            r = _pypdf().PdfReader(path)
            def flat(items, depth=0):
                for o in items or []:
                    if isinstance(o, list):
                        if depth < 1:
                            yield from flat(o, depth + 1)
                    elif hasattr(o, "title"):
                        yield o.title
            names = list(flat(r.outline))
    except Exception:
        return []
    out = []
    for n in names:
        n = re.sub(r"\s+", " ", n).strip()
        n = re.sub(r"^(chapter|ch\.?|lecture|unit|part)?\s*(\d+|[IVX]+)(\.\d+)*[.:)\-–—]?\s+", "", n, flags=re.I).strip(" -–—:")
        same = title and norm(n)[:3] == norm(title)[:3]
        if 3 <= len(n) <= 70 and not SKIP_CH.search(n) and n not in out and not same:
            out.append(n)
    return out


FRONT = re.compile(r"\b(contents|copyright|all rights reserved|isbn|license|licensed under|creative commons|"
                   r"printed in|published by|acknowledg|dedicat|table of|this work is|project gutenberg|preface to the)\b", re.I)


def pick_preview(parts, size=700):
    """The first real passage of the book: skips covers, contents, copyright and licence pages."""
    for p in parts:
        t = re.sub(r"\s+", " ", p).strip()
        # Project Gutenberg wraps the book in a licence: keep only what's between START and END
        g = re.search(r"\*\*\* ?START OF (?:THE|THIS) PROJECT GUTENBERG E?BOOK[^*]*\*\*\*", t, re.I)
        if g:
            t = t[g.end():]
        t = re.split(r"\*\*\* ?END OF (?:THE|THIS) PROJECT GUTENBERG", t, flags=re.I)[0].strip()
        t = re.sub(r"\[(?:Transcriber|Illustration|Editor)[^\]]{0,600}\]", " ", t, flags=re.I)
        t = re.sub(r"View page source|Previous Next|Edit on GitHub|\[Google\]|¶", " ", t)
        t = re.sub(r"\b(.{3,80}?)(?: \1\b)+", r"\1", t)  # "Foreword Foreword" -> "Foreword"
        t = re.sub(r"\s+", " ", t).strip()
        if re.match(r"(foreword|preface|about (this|the) (book|author)|praise for)\b", t, re.I):
            continue
        if len(t) < 600 or len(FRONT.findall(t[:1500])) >= 2 or t.count(". . .") > 3 or len(re.findall(r"\.{4,}", t)) > 3:
            continue
        start = 0  # begin at the first real sentence (10+ words), past headings
        for m in re.finditer(r"[A-Z][^.!?]*[.!?]", t[:1500]):
            sent = m.group(0)
            if len(sent.split()) >= 10 and not re.search(r"(\b\w+\b)(?:\W+\w+){0,6}\W+\1\b.{0,40}\1", sent[:120]):
                start = m.start()
                cand = re.split(r"(?<=[a-z0-9,)])\s+(?=[A-Z][a-z]+ [a-z])", sent)
                if len(cand) > 1 and len(cand[-1].split()) >= 8:
                    start = m.start() + sent.rfind(cand[-1])
                break
        cut = t[start:start + size]
        end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
        return (cut[:end + 1] if end > 200 else cut.rsplit(" ", 1)[0] + "...").strip()
    return ""


def relates_line(b, text):
    hay = " ".join([b.get("title") or "", text]).lower()
    lab, cs = [], []
    if re.search(r"fiction|fantasy|mystery|horror|romance|poetry|plays|children|humor|adventure", b.get("genre") or "", re.I):
        return "A side read: a story, not one of your homelab or CS topics."
    for word, (what, kind) in INTERESTS.items():
        pat = r"\b" + re.escape(word) + (r"\b" if len(word) <= 4 else "")
        n = len(re.findall(pat, hay))
        n += 5 * bool(re.search(pat, (b.get("title") or "").lower()))
        if n >= (8 if word in GENERIC and len(hay) > 3000 else 2 if len(hay) > 3000 else 1):
            (lab if kind == "lab" else cs).append((n, what))
    lab = [w for _, w in sorted(lab, reverse=True)][:3]
    cs = [w for _, w in sorted(cs, reverse=True)][:3]
    and_ = lambda l: l[0] if len(l) == 1 else ", ".join(l[:-1]) + " and " + l[-1]
    topic = (b.get("topic") or "").strip()
    out = [f"On your {topic} list."] if topic and topic not in ("Requests", "Test", "Other") else []
    if lab:
        out.append(f"Covers {and_(lab)}, which you run in your homelab.")
    if cs:
        out.append(f"{'Also builds' if lab else 'Builds'} your foundations in {and_(cs)}.")
    if not lab and not cs:
        out.append("A side read: it doesn't touch your homelab or CS topics.")
    return " ".join(out)


def describe_book(bid, force=False):
    """Fill description / relates / preview for one book (runs in the background after saving)."""
    b = rows("SELECT * FROM books WHERE id=?", (bid,))
    if not b:
        return
    b = b[0]
    if b["preview"] and b["relates"] and not force:
        return
    parts, meta_desc = book_text(os.path.join(BOOKS, b["file"]), b["fmt"]) if b["file"] else ([], "")
    text = " ".join(parts)
    preview = pick_preview(parts) if force or not b["preview"] else b["preview"]
    desc = b["description"] or ""
    if force and (len(desc) < 60 or re.match(r"(\d+ chapters, including|Chapters include)", desc)):
        desc = ""  # keyword lists from PDF metadata; rebuild
    md = re.sub(r"\s+", " ", meta_desc).strip()
    if not desc and len(md) > 80 and "." in md:
        desc = md[:600]
    if not desc and b["file"]:
        ch = chapter_names(os.path.join(BOOKS, b["file"]), b["fmt"], b["title"])
        if len(ch) >= 3:
            desc = "Chapters include " + ", ".join(ch[:6]) + ("." if len(ch) <= 6 else ", and more.")
    relates = relates_line(b, (desc or "") + " " + text)
    with db() as c:
        c.execute("UPDATE books SET description=?, relates=?, preview=? WHERE id=?", (desc, relates, preview, bid))
    sort_sections(bid)


# ------------------------------------------------------------------ sections inside each shelf
# (shelf -> [(section, pattern)]); first match wins, checked against title + description.
# A shelf is a book's topic, or its genre when it has no topic. You can change a book's section by hand.
SECTIONS = {
    "horror": [("Cosmic horror", r"lovecraft|cthulhu|cosmic|king in yellow|antimemetic|qntm|colour out of space|mountains of madness|eldritch"),
               ("Deep space & deep sea", r"blindsight|starfish|abyss|deep sea|ocean|first contact|watts"),
               ("Killer machines", r"second variety|watchbird|cleveland depths|robot|machine|\bai\b|artificial intelligence|android"),
               ("Aliens among us", r"hanging stranger|the leech|invader|parasite|body snatch|alien"),
               ("After the end", r"glow worm|last man|apocalyp|nuclear|after the bomb"),
               ("Strange files & collections", r"\bscp\b|machine of death|anthology|collection"),
               ("Classic horror", r"ghost|vampire|gothic|haunt|monster")],
    "devops": [("SRE & reliability", r"reliab|\bsre\b|on-call|incident|monitor|observab|alert"),
               ("Kubernetes & containers", r"kubernetes|k8s|container|docker|helm"),
               ("Git & version control", r"\bgit\b|version control"),
               ("Security", r"secur|threat|crypt"),
               ("Practices & culture", r"twelve-factor|12 factor|software engineering|practice|culture|team|agile|continuous")],
    "kubernetes & docker": [("Kubernetes", r"kubernetes|k8s|helm|kubectl"), ("Docker & containers", r"docker|container|image")],
    "computer science": [("Programming languages", r"python|javascript|rust|java\b|c\+\+|\blisp|scheme|haskell|language|interpreter|compiler|sicp|structure and interpretation"),
                         ("Theory & math", r"math|logic|proof|theory|computation|discrete|automata|calculus|linear algebra|probab|statist"),
                         ("Machine learning & data", r"machine learning|deep learning|neural|data science|statistical learning|pattern recognition"),
                         ("Systems", r"system|operating|network|architecture|hardware|database|distributed"),
                         ("Data structures & algorithms", r"algorithm|data structure|graph|sorting")],
    "linux": [("Command line & shell", r"command line|shell|bash|terminal|scripting"),
              ("Kernel & drivers", r"kernel|driver|device"),
              ("Unix philosophy & history", r"unix|philosoph|history|art of"),
              ("Administration", r"admin|sysadmin|server|system administration|install|boot")],
    "networking": [("Web & HTTP", r"http|browser|web|tls|performance"), ("Protocols & TCP/IP", r"tcp|ip\b|protocol|routing|network")],
    "operating systems": [("OS concepts", r"operating system|process|thread|memory|scheduling|virtual"), ("Writing an OS", r"write|writing|from scratch|bootloader|kernel")],
    "algorithms": [("Data structures", r"data structure"), ("Algorithms", r"algorithm|sorting|graph|dynamic programming"), ("Math for CS", r"math|discrete|proof|combinator|probab")],
    "science fiction": [("Space & aliens", r"space|mars|moon|alien|planet|star"), ("Time travel", r"time"), ("Future worlds", r"future|utopia|dystopia|machine")],
}


def section_for(b):
    shelf = (b["topic"] or b["genre"] or "").lower()
    rules = SECTIONS.get(shelf) or SECTIONS.get((b["genre"] or "").lower()) or []
    text = " ".join([b["title"] or "", b["author"] or "", b["description"] or ""]).lower()
    for name, pat in rules:
        if re.search(pat, text):
            return name
    return ""


def sort_sections(only=None):
    """Give every book that has no hand-picked section an automatic one."""
    q = "SELECT * FROM books WHERE section_manual=0" + (" AND id=?" if only else "")
    for b in rows(q, (only,) if only else ()):
        s = section_for(b)
        if s != (b["section"] or ""):
            with db() as c:
                c.execute("UPDATE books SET section=? WHERE id=?", (s, b["id"]))


def describe_all():
    for r in rows("SELECT id FROM books WHERE preview='' OR relates='' ORDER BY id"):
        try:
            describe_book(r["id"])
        except Exception as e:
            print("describe", r["id"], e, flush=True)


def keep_offline(bid):
    """Turn a web-only book already in the library into a copy on the server."""
    b = rows("SELECT * FROM books WHERE id=?", (bid,))[0]
    if b["file"]:
        return
    sub = os.path.join(BOOKS, safe_name(b["source"] or "web"))
    os.makedirs(sub, exist_ok=True)
    path, fmt, size = checked(offline_copy(dict(b), os.path.join(sub, safe_name(f"{b['author'] or 'Unknown'} - {b['title']}"))), b["title"])
    with db() as c:
        c.execute("UPDATE books SET file=?, fmt=?, size=? WHERE id=?", (os.path.relpath(path, BOOKS), fmt, size, bid))
    cov = save_cover(bid, path, "")
    if cov:
        with db() as c:
            c.execute("UPDATE books SET cover=? WHERE id=?", (cov, bid))
    describe_book(bid, force=True)


# ------------------------------------------------------------------ your own books (uploads)
UPLOADS = os.path.join(BOOKS, "upload")   # backed up to B2 every night (they can't be downloaded again)
UPLOAD_MAX = int(os.environ.get("UPLOAD_MAX_MB", "300")) * 1024 * 1024


def _book_meta(path, fmt):
    """Title and author from inside the file (EPUB package data or PDF info)."""
    title = author = ""
    try:
        if fmt == "epub":
            z = zipfile.ZipFile(path)
            cont = z.read("META-INF/container.xml").decode("utf-8", "replace")
            opf = z.read(re.search(r'full-path="([^"]+)"', cont).group(1)).decode("utf-8", "replace")
            t = re.search(r"<dc:title[^>]*>(.*?)</dc:title>", opf, re.S)
            a = re.findall(r"<dc:creator[^>]*>(.*?)</dc:creator>", opf, re.S)
            title = html.unescape(re.sub(r"<[^>]+>", "", t.group(1))).strip() if t else ""
            author = ", ".join(html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in a[:3])
        elif fmt == "pdf":
            info = _pypdf().PdfReader(path).metadata or {}
            title, author = str(info.get("/Title") or "").strip(), str(info.get("/Author") or "").strip()
    except Exception:
        pass
    if re.match(r"(untitled|microsoft word|document\d*|.*\.(docx?|tex|indd))$", title, re.I):
        title = ""  # junk titles PDFs often carry
    return title, author


def _text_to_epub(raw, name, dest):
    """A .txt or .md file -> EPUB, split into chapters at headings, so it opens in the reader."""
    text = raw.decode("utf-8", "replace")
    md = name.lower().endswith((".md", ".markdown"))
    if not md:  # plain text: blank-line paragraphs; lines like "CHAPTER 1" / "Chapter One" become headings
        text = re.sub(r"(?m)^[ \t]*((?i:chapter|part|book)[ \t]+[\w\-]+.*|[A-Z][A-Z \d'.,:-]{3,60})[ \t]*$", r"## \1", text)
    parts = re.split(r"(?m)^(?=#{1,2} )", text)
    chapters = []
    for part in parts:
        body = md_to_xhtml(part) if md or part.startswith("## ") else \
            "".join(f"<p>{html.escape(p.strip())}</p>" for p in re.split(r"\n\s*\n", part) if p.strip())
        if not re.sub(r"<.*?>|\s", "", body):
            continue
        h = re.search(r"<h[12]>(.*?)</h[12]>", body)
        chapters.append(((html.unescape(re.sub(r"<.*?>", "", h.group(1))) if h else f"Part {len(chapters) + 1}")[:120], body))
    if not chapters:
        raise ValueError("the file is empty")
    title = re.sub(r"[_-]+", " ", os.path.splitext(name)[0]).strip()
    return _write_epub({"title": title, "author": ""}, "upload:" + name, chapters, dest)


def add_upload(name, tmp_path, topic=""):
    """Put an uploaded file into the library. Returns the new book id."""
    name = os.path.basename(name or "book")
    with open(tmp_path, "rb") as f:
        head = f.read(8)
    ext = os.path.splitext(name)[1].lower()
    os.makedirs(UPLOADS, exist_ok=True)
    base = os.path.join(UPLOADS, safe_name(os.path.splitext(name)[0]) or "book")
    while any(os.path.exists(base + x) for x in (".pdf", ".epub")):
        base += "-2"
    if head.startswith(b"%PDF"):
        fmt = "pdf"
    elif head.startswith(b"PK") and ext != ".zip":
        fmt = "epub"
    elif ext in (".txt", ".md", ".markdown", ".text"):
        fmt = "text"
    else:
        raise ValueError("Book Scout can keep PDF, EPUB, TXT and Markdown files")
    if fmt == "text":
        with open(tmp_path, "rb") as f:
            path, fmt, size = _text_to_epub(f.read(), name, base)
        os.remove(tmp_path)
    else:
        path = f"{base}.{fmt}"
        os.replace(tmp_path, path)
        if fmt == "epub":
            repair_epub(path)
        size = os.path.getsize(path)
    title, author = _book_meta(path, fmt)
    title = title or re.sub(r"[_-]+", " ", os.path.splitext(name)[0]).strip() or "Untitled"
    key = "upload:" + hashlib.sha1(f"{name}{size}{time.time()}".encode()).hexdigest()[:16]
    with db() as c:
        bid = c.execute("INSERT INTO books(id,key,title,author,source,page_url,file,fmt,size,topic,added) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                        (new_book_id(c), key, title[:300], author[:200], "upload", "", os.path.relpath(path, BOOKS).replace(os.sep, "/"), fmt, size,
                         (topic or "").strip()[:60] or "My uploads", time.time())).lastrowid
    cov = save_cover(bid, path, "")
    genre = genre_from([topic or ""], title)
    with db() as c:
        c.execute("UPDATE books SET cover=?, genre=? WHERE id=?", (cov, genre, bid))
    threading.Thread(target=describe_book, args=(bid,), daemon=True).start()
    return bid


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
            res, errs, seen = [], {}, set()
            for q in [x.strip() for x in (t["query"] or "").split("|") if x.strip()]:  # "a|b|c" = several searches
                r1, e1 = search_all(q, srcs)
                res += [r for r in r1 if r["key"] not in seen and not seen.add(r["key"])]
                errs.update(e1)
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
                    if n >= 12:
                        continue
                    if r["source"] == "web" and not trusted(r["dl_url"] or r["page_url"]):
                        continue  # only auto-save web files from sites known to give books away
                    try:
                        save_find(r, topic=t["name"]); n += 1; saved += 1
                        log(f"    saved: {r['title'][:60]}")
                    except Exception as e:
                        log(f"    couldn't save {r['title'][:40]}: {e}")
            time.sleep(2)
        for req in rows("SELECT * FROM requests WHERE status='looking'"):
            q = (req["title"] + " " + (req["author"] or "")).strip()
            res, _ = search_all(q, ["popular", "gutenberg", "openlibrary", "textbooks", "freeprog", "web"])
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


def save_all_finds():
    """'Add all' on New finds: keep every free find on the server (not web results from unknown sites)."""
    for f in rows("SELECT f.*, t.name AS topic_name FROM finds f LEFT JOIN topics t ON t.id=f.topic_id "
                  "WHERE f.status='new' ORDER BY f.id"):
        if f["source"] == "web" and not trusted(f["dl_url"] or f["page_url"]):
            continue
        try:
            save_find(f, topic=f["topic_name"] or "")
        except Exception as e:
            print("add all:", f["title"][:50], e, flush=True)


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


# ------------------------------------------------------------------ reader libraries, kept on this server
# (the phone caches them too, so reading works with no internet at all)
VENDOR = {
    "jszip.min.js": "https://cdn.jsdelivr.net/npm/jszip@3.10.1/dist/jszip.min.js",
    "epub.min.js": "https://cdn.jsdelivr.net/npm/epubjs@0.3.93/dist/epub.min.js",
    "pdf.min.js": "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js",
    "pdf.worker.min.js": "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js",
}
_vendor_lock = threading.Lock()


def vendor_file(name):
    folder = os.path.join(os.path.dirname(DB), "vendor")
    path = os.path.join(folder, name)
    with _vendor_lock:
        if not os.path.exists(path):
            data = fetch(VENDOR[name], 60, binary=True)
            if len(data) < 10000:
                raise ValueError("download too small")
            os.makedirs(folder, exist_ok=True)
            with open(path + ".part", "wb") as f:
                f.write(data)
            os.replace(path + ".part", path)
    with open(path, "rb") as f:
        return f.read()


# ------------------------------------------------------------------ monster ideas (monsters.json, written by hand)
def monster_ideas():
    try:
        with open(os.path.join(HERE, "monsters.json"), encoding="utf-8") as f:
            ideas = json.load(f)
    except Exception:
        return []
    have = {b["key"]: b for b in rows("SELECT id, key, title, author FROM books WHERE file!=''")}
    out = []
    for m in ideas:
        b = have.get(m.get("book"))
        if b:
            out.append(dict(m, book_id=b["id"], book_title=b["title"], book_author=b["author"]))
    return out


# ------------------------------------------------------------------ read next
FOLLOWS = [  # (finished title contains, next title contains, why)
    ("site reliability engineering", "site reliability workbook", "The hands-on follow-up"),
    ("site reliability workbook", "building secure and reliable", "Same Google SRE series"),
    ("linux command line", "bash guide for beginners", "Next step: scripting"),
    ("bash guide for beginners", "advanced bash-scripting", "Next step up"),
    ("kubernetes the hard way", "kubernetes for full-stack", "Now build apps on it"),
    ("think python", "automate the boring stuff", "Put your Python to work"),
    ("structure and interpretation", "crafting interpreters", "Build the interpreter yourself"),
    ("operating systems: three easy pieces", "operating system in 1,000 lines", "Now write one"),
    ("call of cthulhu", "at the mountains of madness", "Lovecraft goes to Antarctica"),
    ("at the mountains of madness", "the colour out of space", "More Lovecraft"),
    ("the colour out of space", "blindsight", "Alien and truly unknowable, but modern"),
    ("the king in yellow", "there is no antimemetics division", "Another idea that's dangerous to know"),
    ("there is no antimemetics division", "blindsight", "Minds versus the unthinkable"),
    ("blindsight", "starfish", "More Peter Watts"),
    ("creatures of the abyss", "starfish", "Deeper and darker"),
    ("second variety", "watchbird", "More machines that kill"),
    ("watchbird", "the creature from cleveland depths", "Gadgets that take over"),
    ("the creature from cleveland depths", "watchbird", "More machines with ideas"),
    ("the hanging stranger", "the leech", "Something new is here"),
    ("the leech", "the hanging stranger", "Another quiet invasion"),
    ("glow worm", "second variety", "After the bomb"),
    ("starfish", "maelstrom", "Book two of the Rifters"),
    ("maelstrom", "behemoth", "Book three of the Rifters"),
    ("there is no antimemetics division", "scp foundation", "More from the Foundation"),
    ("scp foundation", "there is no antimemetics division", "The Foundation's best long story"),
    ("move under ground", "the call of cthulhu", "Where R'lyeh first rose"),
]


# ---- "Find more like this": free books outside the library that are like one you have
LIKE_SEEDS = {  # section -> Gutenberg searches by subject (s.) or author (a.); two s. terms must both match
    "Cosmic horror": ["a.lovecraft", "a.william hope hodgson", "s.horror s.science fiction"],
    "Deep space & deep sea": ["s.life on other planets s.science fiction", "s.space ships s.science fiction"],
    "Killer machines": ["s.robots", "s.androids", "s.computers s.science fiction"],
    "Aliens among us": ["s.human-alien encounters", "s.extraterrestrial"],
    "After the end": ["s.end of the world s.science fiction", "s.nuclear warfare s.fiction"],
}
like_cache = {}


def same_author(want, got):
    """'Philip K. Dick' matches 'Philip K. Dick' or 'Dick, Philip K.', not 'Charles Dickens' or 'Isaac Watts'."""
    w = [x for x in re.findall(r"[a-z]+", want.lower())]
    g = set(re.findall(r"[a-z]+", got.lower()))
    if not w or w[-1] not in g:
        return False
    first = w[0] if len(w) > 1 and len(w[0]) > 1 else ""
    return not first or first in g


def more_like(bid, n=12):
    b = rows("SELECT * FROM books WHERE id=?", (bid,))
    if not b:
        return []
    b = b[0]
    hit = like_cache.get(bid)
    if hit and time.time() - hit[0] < 86400:
        return hit[1]
    searches = []  # (query, why, sources, author surname that must match or "")
    author = re.split(r",| and |;", (b["author"] or "").strip())[0].strip()
    surname = (author.split() or [""])[-1].lower()
    fiction = re.search(r"fiction|horror|fantasy|mystery|romance|adventure", (b["genre"] or "") + (b["topic"] or ""), re.I)
    if author and not re.match(r"(?i)unknown|various|anonymous", author) and len(surname) > 2:
        searches.append(("a." + author.lower() if fiction else author, f"More by {author}", ["gutenberg"] if fiction else None, author))
    for q in LIKE_SEEDS.get(b["section"] or "", []):
        searches.append((q, f"More {b['section'].lower()}", ["gutenberg"], ""))
    if b["source"] == "gutenberg" and not LIKE_SEEDS.get(b["section"] or ""):  # the book's own subjects, e.g. "Robots -- Fiction"
        subs = [re.sub(r"\s*--.*$", "", x).strip() for x in subjects_for({"source": "gutenberg", "key": b["key"]})]
        subs = [x for x in dict.fromkeys(subs) if x and len(x) < 50 and
                not re.match(r"(?i)^(science fiction|fiction|short stories|literature|text|war stories|juvenile.*|pr|ps|.*periodicals.*)$", x)]
        for x in subs[:2]:
            searches.append(("s." + x.lower(), f"Also about {x.lower()}", ["gutenberg"], ""))
    if not fiction:  # technical books: what the shelf and section are about
        topic = rows("SELECT query FROM topics WHERE name=?", (b["topic"] or "",))
        for q in [topic[0]["query"].split("|")[0] if topic else "", re.sub(r"\s*&\s*", " ", b["section"] or "")]:
            if q and not any(q == x[0] for x in searches):
                searches.append((q, f"More on {q.lower()}", None, ""))
    dismissed = {r["key"] for r in rows("SELECT key FROM finds WHERE status='dismissed'")}
    mine = " ".join(norm(re.sub(r"\s*[:(\[-].*$", "", b["title"] or "")))
    out, seen = [], set()

    def run(x):
        try:
            return x, search_all(x[0], x[2], 10)[0]
        except Exception:
            return x, []
    with ThreadPoolExecutor(4) as ex:
        found = list(ex.map(run, searches[:6]))
    for _ in range(10):  # take turns between the searches so one doesn't crowd out the rest
        for (q, why, _s, must), res in found:
            res = [r for r in res if not r.get("book_id") and r["key"] not in dismissed and r["key"] not in seen
                   and " ".join(norm(re.sub(r"\s*[:(\[-].*$", "", r["title"]))) != mine and r.get("source") != "web"
                   and not re.search(r"\((?!English)[A-Z][a-z]+\)\s*$", r["title"])  # another language's edition
                   and (not must or same_author(must, r.get("author") or ""))]
            if res:
                r = res[0]; seen.add(r["key"])
                head = " ".join(norm(r["title"])[:3])  # "From the Earth to the Moon" in three editions: show one
                if head in seen:
                    continue
                seen.add(head); r["why"] = why; out.append(r)
        if len(out) >= n:
            break
    out = out[:n]
    like_cache[bid] = (time.time(), out)
    return out


def read_next(bid, n=8):
    b = rows("SELECT * FROM books WHERE id=?", (bid,))
    if not b:
        return []
    b = b[0]
    shelf = (b["topic"] or b["genre"] or "")
    surname = lambda a: (re.split(r"[,;]| and ", a or "")[0].strip().split() or [""])[-1].lower()
    me = surname(b["author"])
    picks = []
    norm = lambda t: re.sub(r"[^a-z0-9]+", " ", (t or "").lower().split(":")[0]).strip()
    for x in rows("SELECT * FROM books WHERE id!=? AND file!='' AND finished=0", (bid,)):
        if norm(x["title"]) == norm(b["title"]):
            continue  # another copy of the same book
        score, why = 0, ""
        for a, nxt, w in FOLLOWS:
            if a in (b["title"] or "").lower() and nxt in (x["title"] or "").lower():
                score, why = 20, w
        if not why and me and me not in ("unknown", "") and surname(x["author"]) == me:
            score, why = 12, "More from " + (x["author"] or "").split(",")[0]
        xshelf = x["topic"] or x["genre"] or ""
        if not why and x["section"] and x["section"] == b["section"] and xshelf == shelf:
            score, why = 8, "Also in " + x["section"]
        if not why and xshelf == shelf and shelf:
            score, why = 4, "More " + shelf
        if not why and x["genre"] and x["genre"] == b["genre"]:
            score, why = 2, "More " + x["genre"]
        if not score:
            continue
        if x["pct"]:
            score += 3
            why += f" · you're {round(x['pct'])}% in"
        picks.append((score, -(x["added"] or 0), dict(id=x["id"], title=x["title"], author=x["author"], fmt=x["fmt"], why=why)))
    picks.sort(key=lambda p: (-p[0], p[1]))
    return [p[2] for p in picks[:n]]


# ------------------------------------------------------------------ phone home-screen icon (a PNG drawn by hand)
def app_icon(size=512):
    import struct, zlib
    bg, white, pale, gold = (31, 53, 80), (255, 255, 255), (201, 214, 230), (227, 184, 102)
    k = size / 32.0
    rects = [(8, 7, 13, 25, white), (14.5, 9, 18.5, 25, pale)]
    rows_ = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            fx, fy = x / k, y / k
            c = bg
            for x0, y0, x1, y1, col in rects:
                if x0 <= fx < x1 and y0 <= fy < y1:
                    c = col
            sx = fx - (fy - 16) * 0.18  # the leaning book
            if 19.6 <= sx < 24.1 and 7.6 <= fy < 25:
                c = gold
            if fy >= 25 and fy < 26 and 6 <= fx < 26:
                c = (227, 184, 102) if False else (60, 86, 118)
            row += bytes(c)
        rows_.append(bytes(row))
    raw = zlib.compress(b"".join(rows_), 9)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", raw) + chunk(b"IEND", b""))


_ICONS = {}
MANIFEST = json.dumps({"name": "Book Scout", "short_name": "Books", "start_url": "/", "display": "standalone",
                       "background_color": "#f6f5f1", "theme_color": "#1f3550",
                       "icons": [{"src": "/app-icon.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
                                 {"src": "/app-icon-192.png", "sizes": "192x192", "type": "image/png"}]})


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
        if "Cache-Control" not in (extra or {}):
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

    def send_file(self, path, ctype, name=None, cache=None):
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
        if cache:
            self.send_header("Cache-Control", cache)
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
            if p == "/sw.js":  # the offline helper; must live at the top so it covers every page
                return self.send(200, open(os.path.join(HERE, "sw.js"), "rb").read(), "text/javascript; charset=utf-8",
                                 {"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"})
            m = re.match(r"^/vendor/([\w.]+)$", p)
            if m and m.group(1) in VENDOR:
                return self.send(200, vendor_file(m.group(1)), "text/javascript; charset=utf-8", {"Cache-Control": "max-age=31536000, immutable"})
            m = re.match(r"^/api/books/(\d+)/like$", p)
            if m:
                return self.send(200, more_like(int(m.group(1))))
            if p == "/api/voices":
                return self.send(200, {"ok": voice_up(), "voices": [{"id": v, "name": n, "group": g} for v, n, g in VOICES]})
            if p == "/api/tts":
                voice = (qs.get("v") or ["af_heart"])[0]
                text = re.sub(r"\s+", " ", (qs.get("t") or [""])[0]).strip()[:700]
                if voice not in VOICE_IDS or not text:
                    return self.send(400, {"error": "pick a voice and some text"})
                try:
                    tts_busy[0] += 1
                    try:
                        path = tts_file(voice, text)
                    finally:
                        tts_busy[0] -= 1
                except Exception as e:
                    for st in voice_state.values():
                        st["at"] = 0
                    return self.send(503, {"error": "the voice server isn't answering: " + str(e)[:120]})
                return self.send_file(path, "audio/mpeg")
            m = re.match(r"^/api/audiobook/(\d+)(?:/(\d+))?$", p)
            if m:  # the audiobook's chapters (and how much is ready), or one chapter's sentences and times
                voice = (qs.get("v") or ["af_heart"])[0]
                if voice not in VOICE_IDS:
                    return self.send(400, {"error": "unknown voice"})
                if m.group(2) is None:
                    return self.send(200, AB.status(int(m.group(1)), voice))
                ch = AB.chapter(int(m.group(1)), voice, int(m.group(2)))
                return self.send(200, ch) if ch else self.send(404, {"error": "no such chapter"})
            m = re.match(r"^/audiobook/(\d+)/(\w+)/(\d+)\.mp3$", p)
            if m:
                if m.group(2) not in VOICE_IDS:
                    return self.send(404, {"error": "unknown voice"})
                f = AB.file(int(m.group(1)), m.group(2), int(m.group(3)))
                if not f:
                    return self.send(404, {"error": "this chapter isn't ready yet"})
                return self.send_file(f, "audio/mpeg", cache="private, max-age=31536000, immutable" if qs.get("h") else "no-cache")
            if p == "/api/monsters":
                return self.send(200, monster_ideas())
            m = re.match(r"^/api/books/(\d+)/next$", p)
            if m:
                return self.send(200, read_next(int(m.group(1))))
            if p == "/manifest.json":
                return self.send(200, MANIFEST, "application/manifest+json")
            if p in ("/app-icon.png", "/app-icon-192.png", "/apple-touch-icon.png", "/apple-touch-icon-precomposed.png"):
                n = 192 if "192" in p else 180 if "apple" in p else 512
                if n not in _ICONS:
                    _ICONS[n] = app_icon(n)
                return self.send(200, _ICONS[n], "image/png")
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
                fs = rows("SELECT f.*, t.name AS topic FROM finds f LEFT JOIN topics t ON t.id=f.topic_id "
                          "WHERE f.status=? ORDER BY f.found_at DESC, f.id LIMIT 400", (st,))
                for f in fs:
                    f["relates"] = relates_line({"title": f["title"]}, f.get("extra") or "")
                return self.send(200, fs)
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
                # book_id 0 = a general note that isn't about one book
                return self.send(200, rows("SELECT n.*, COALESCE(b.title, 'General notes') AS book_title, b.author AS book_author "
                                           "FROM notes n LEFT JOIN books b ON b.id=n.book_id ORDER BY n.created DESC LIMIT 2000"))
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

    def upload(self):
        """The browser sends the file itself as the request body (name in ?name=), streamed to disk."""
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0:
            return self.send(400, {"error": "no file"})
        if n > UPLOAD_MAX:
            return self.send(413, {"error": f"that file is over {UPLOAD_MAX // 1048576} MB"})
        os.makedirs(UPLOADS, exist_ok=True)
        tmp = os.path.join(UPLOADS, f".incoming-{threading.get_ident()}-{time.time():.0f}")
        try:
            with open(tmp, "wb") as f:
                left = n
                while left:
                    chunk = self.rfile.read(min(65536, left))
                    if not chunk:
                        break
                    f.write(chunk); left -= len(chunk)
            bid = add_upload((qs.get("name") or ["book"])[0], tmp, (qs.get("topic") or [""])[0])
            return self.send(200, {"ok": True, "book": self.book(bid)})
        except Exception as e:
            traceback.print_exc()
            return self.send(400, {"error": str(e)[:300]})
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def do_POST(self):
        p = urllib.parse.urlparse(self.path).path
        if p == "/api/upload":
            return self.upload()
        try:
            d = self.body()
            if p == "/api/tts/prepare":
                voice = d.get("v") or "af_heart"
                if voice not in VOICE_IDS or not isinstance(d.get("texts"), list):
                    return self.send(400, {"error": "pick a voice and some text"})
                return self.send(200, {"queued": tts_prepare(voice, d["texts"][:800])})
            m = re.match(r"^/api/audiobook/(\d+)/prepare$", p)
            if m:  # make the whole book in this voice, starting with the chapter being listened to
                voice = d.get("v") or "af_heart"
                if voice not in VOICE_IDS:
                    return self.send(400, {"error": "unknown voice"})
                bid = int(m.group(1))
                if not self.book(bid):
                    return self.send(404, {"error": "no such book"})
                AB.queue(bid, voice, d.get("ch"), d.get("seg") or 0)
                return self.send(200, AB.status(bid, voice))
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
            if p == "/api/finds/save-all":
                threading.Thread(target=save_all_finds, daemon=True).start()
                return self.send(200, {"ok": True})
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
            m = re.match(r"^/api/books/(\d+)/(progress|delete|finished|listen)$", p)
            if m:
                bid, act = int(m.group(1)), m.group(2)
                b = self.book(bid)
                if not b:
                    return self.send(404, {"error": "no such book"})
                with db() as c:
                    if act == "progress":
                        c.execute("UPDATE books SET loc=?, pct=?, last_read=? WHERE id=?",
                                  (str(d.get("loc") or ""), float(d.get("pct") or 0), time.time(), bid))
                    elif act == "listen":
                        pos = {"v": str(d.get("v") or "")[:20], "ch": int(d.get("ch") or 0), "t": round(float(d.get("t") or 0), 2),
                               "at": time.time()}
                        c.execute("UPDATE books SET listen=?, last_read=? WHERE id=?", (json.dumps(pos), time.time(), bid))
                    elif act == "finished":
                        c.execute("UPDATE books SET finished=? WHERE id=?", (int(bool(d.get("finished"))), bid))
                    else:
                        c.execute("DELETE FROM books WHERE id=?", (bid,))
                        c.execute("DELETE FROM notes WHERE book_id=?", (bid,))
                        c.execute("DELETE FROM book_shelves WHERE book_id=?", (bid,))
                        c.execute("UPDATE finds SET status='new', book_id=NULL WHERE book_id=?", (bid,))
                if act == "delete":
                    AB.forget(bid)
                    __import__("shutil").rmtree(os.path.join(AB.dir, str(bid)), ignore_errors=True)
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
                    if "section" in d:  # empty = let Book Scout pick again
                        sec = (d["section"] or "").strip()[:60]
                        c.execute("UPDATE books SET section=?, section_manual=? WHERE id=?", (sec, int(bool(sec)), bid))
                    for col in ("description", "relates", "preview"):
                        if col in d:
                            c.execute(f"UPDATE books SET {col}=? WHERE id=?", ((d[col] or "").strip()[:2000], bid))
                    if "shelves" in d:
                        c.execute("DELETE FROM book_shelves WHERE book_id=?", (bid,))
                        c.executemany("INSERT OR IGNORE INTO book_shelves(book_id,shelf_id) VALUES(?,?)",
                                      [(bid, int(s)) for s in d["shelves"]])
                sort_sections(bid)
                return self.send(200, {"ok": True})
            m = re.match(r"^/api/books/(\d+)/(keep|describe)$", p)
            if m:
                bid = int(m.group(1))
                if m.group(2) == "keep":
                    keep_offline(bid)
                else:
                    describe_book(bid, force=True)
                return self.send(200, {"ok": True, "book": self.book(bid)})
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
    sort_sections()
    threading.Thread(target=describe_all, daemon=True).start()
    threading.Thread(target=repair_all, daemon=True).start()
    threading.Thread(target=tts_prep_worker, daemon=True).start()
    threading.Thread(target=AB.run, daemon=True).start()
    threading.Thread(target=AB.library_loop, daemon=True).start()
    print(f"Book Scout on :{PORT}  db={DB}  books={BOOKS}  discord={'on' if HOOK else 'off'}", flush=True)
    ThreadingHTTPServer(("", PORT), H).serve_forever()
