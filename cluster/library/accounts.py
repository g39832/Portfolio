"""Book Scout accounts: people, passwords, sign-in sessions and invites (stdlib only).

- Passwords are stored as scrypt hashes with a random salt per person ("scrypt$n$r$p$salt$hash"),
  never as text. Checking compares in constant time.
- Signing in makes a random session token (32 bytes). The browser keeps it in an HttpOnly cookie;
  the database keeps only its SHA-256, so a copied database can't be used to sign in.
- Sessions last 180 days from the last visit (phones stay signed in), and end on sign-out,
  on a password change (other devices), or when the owner removes the account.
- The first account is made with a one-time setup code printed in the server log, and becomes the
  owner (admin). Everyone else joins with an invite link the owner makes. More people can be added
  any time; nothing is tied to two accounts.
- Too many wrong passwords for a name from one address: wait 10 minutes.
"""
import base64, hashlib, hmac, json, os, re, secrets, sqlite3, threading, time

SESSION_DAYS = 180
COOKIE = "bs_sid"
_fails = {}          # (ip, username) -> [times of wrong passwords]
_lock = threading.Lock()
SETUP = {"code": None}


def schema(c):
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL COLLATE NOCASE, name TEXT DEFAULT '',
        pw TEXT NOT NULL, role TEXT DEFAULT 'user', prefs TEXT DEFAULT '{}', created REAL, last_login REAL, disabled INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, created REAL, seen REAL, expires REAL,
        ua TEXT DEFAULT '', ip TEXT DEFAULT '');
    CREATE INDEX IF NOT EXISTS sessions_user ON sessions(user_id);
    CREATE TABLE IF NOT EXISTS invites(code TEXT PRIMARY KEY, role TEXT DEFAULT 'user', name TEXT DEFAULT '', created REAL,
        expires REAL, used_by INTEGER, created_by INTEGER);
    -- one row per person and book: is it in their library, how far they are, where they are in the audiobook
    CREATE TABLE IF NOT EXISTS user_books(user_id INTEGER NOT NULL, book_id INTEGER NOT NULL, in_library INTEGER DEFAULT 0,
        status TEXT DEFAULT '', favorite INTEGER DEFAULT 0, added REAL, loc TEXT DEFAULT '', pct REAL DEFAULT 0,
        last_read REAL, listen TEXT DEFAULT '', listen_at REAL, finished INTEGER DEFAULT 0, PRIMARY KEY(user_id, book_id));
    CREATE INDEX IF NOT EXISTS user_books_book ON user_books(book_id);
    -- personal collections (the old shared "shelves" table is kept as it was)
    CREATE TABLE IF NOT EXISTS collections(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, name TEXT NOT NULL, created REAL,
        UNIQUE(user_id, name));
    CREATE TABLE IF NOT EXISTS collection_books(collection_id INTEGER NOT NULL, book_id INTEGER NOT NULL, PRIMARY KEY(collection_id, book_id));
    """)
    for table, col, decl in (("notes", "user_id", "INTEGER DEFAULT 0"), ("requests", "user_id", "INTEGER DEFAULT 0")):
        if col not in [r[1] for r in c.execute(f"PRAGMA table_info({table})")]:
            c.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")
    c.execute("CREATE INDEX IF NOT EXISTS notes_user ON notes(user_id, book_id)")


# ------------------------------------------------------------------ passwords
def hash_pw(pw):
    salt = os.urandom(16)
    n, r, p = 2 ** 15, 8, 1
    h = hashlib.scrypt(pw.encode(), salt=salt, n=n, r=r, p=p, maxmem=64 * 1024 * 1024, dklen=32)
    return f"scrypt${n}${r}${p}${base64.b64encode(salt).decode()}${base64.b64encode(h).decode()}"


def check_pw(pw, stored):
    try:
        kind, n, r, p, salt, h = stored.split("$")
        if kind != "scrypt":
            return False
        got = hashlib.scrypt(pw.encode(), salt=base64.b64decode(salt), n=int(n), r=int(r), p=int(p),
                             maxmem=64 * 1024 * 1024, dklen=len(base64.b64decode(h)))
        return hmac.compare_digest(got, base64.b64decode(h))
    except Exception:
        return False


def pw_problem(pw):
    if len(pw or "") < 8:
        return "Use at least 8 characters for the password"
    if len(pw) > 200:
        return "That password is too long"
    return ""


def name_problem(u):
    if not re.fullmatch(r"[A-Za-z0-9_.\-]{2,32}", u or ""):
        return "User names are 2 to 32 letters, numbers, dots, dashes or underscores"
    return ""


DUMMY = hash_pw(secrets.token_hex(8))  # checked when the name doesn't exist, so both answers take as long


# ------------------------------------------------------------------ sessions
def _digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def new_session(c, uid, ua="", ip=""):
    token = secrets.token_urlsafe(32)
    now = time.time()
    c.execute("INSERT INTO sessions(token,user_id,created,seen,expires,ua,ip) VALUES(?,?,?,?,?,?,?)",
              (_digest(token), uid, now, now, now + SESSION_DAYS * 86400, (ua or "")[:200], (ip or "")[:64]))
    c.execute("UPDATE users SET last_login=? WHERE id=?", (now, uid))
    c.execute("DELETE FROM sessions WHERE expires < ?", (now,))
    return token


def user_for(c, token):
    if not token or len(token) > 100:
        return None
    r = c.execute("SELECT s.token, s.seen, s.expires, u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?",
                  (_digest(token),)).fetchone()
    now = time.time()
    if not r or r["expires"] < now or r["disabled"]:
        return None
    if now - (r["seen"] or 0) > 600:  # keep it alive while used (written at most every 10 minutes)
        c.execute("UPDATE sessions SET seen=?, expires=? WHERE token=?", (now, now + SESSION_DAYS * 86400, r["token"]))
    u = dict(r)
    for k in ("token", "seen", "expires", "pw"):
        u.pop(k, None)
    return u


def end_session(c, token):
    if token:
        c.execute("DELETE FROM sessions WHERE token=?", (_digest(token),))


def cookie_token(header):
    m = re.search(r"(?:^|;\s*)" + COOKIE + r"=([A-Za-z0-9_\-]+)", header or "")
    return m.group(1) if m else ""


def cookie(token, secure, clear=False):
    age = 0 if clear else SESSION_DAYS * 86400
    return (f"{COOKIE}={'' if clear else token}; Path=/; Max-Age={age}; HttpOnly; SameSite=Lax" + ("; Secure" if secure else ""))


# ------------------------------------------------------------------ wrong-password brake
def too_many(ip, username):
    """6 wrong tries from one address, or 20 from anywhere (the forwarded address could be faked), in 10 minutes."""
    with _lock:
        out = False
        for k, most in (((ip, (username or "").lower()), 6), (("*", (username or "").lower()), 20)):
            _fails[k] = [t for t in _fails.get(k, []) if time.time() - t < 600]
            out = out or len(_fails[k]) >= most
        return out


def failed(ip, username):
    with _lock:
        _fails.setdefault((ip, (username or "").lower()), []).append(time.time())
        _fails.setdefault(("*", (username or "").lower()), []).append(time.time())


def cleared(ip, username):
    with _lock:
        _fails.pop((ip, (username or "").lower()), None)


# ------------------------------------------------------------------ first account, invites
def setup_code(c):
    """While nobody has an account: a one-time code (in the server log) to make the owner account."""
    if c.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
        SETUP["code"] = None
        return None
    if not SETUP["code"]:
        SETUP["code"] = "-".join(secrets.token_hex(2).upper() for _ in range(3))
    return SETUP["code"]


def make_invite(c, by, role="user", name=""):
    code = secrets.token_urlsafe(18)
    c.execute("INSERT INTO invites(code,role,name,created,expires,created_by) VALUES(?,?,?,?,?,?)",
              (code, "admin" if role == "admin" else "user", name[:60], time.time(), time.time() + 7 * 86400, by))
    return code


def invite_ok(c, code):
    if not code or len(code) > 64:
        return None
    r = c.execute("SELECT * FROM invites WHERE code=?", (code,)).fetchone()
    if not r or r["used_by"] or r["expires"] < time.time():
        return None
    return dict(r)


def create_user(c, username, pw, role="user", name=""):
    if name_problem(username) or pw_problem(pw):
        raise ValueError(name_problem(username) or pw_problem(pw))
    if c.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
        raise ValueError("That user name is taken")
    return c.execute("INSERT INTO users(username,name,pw,role,created) VALUES(?,?,?,?,?)",
                     (username, (name or username)[:60], hash_pw(pw), role, time.time())).lastrowid


def backup(db_path, c, why="before-accounts"):
    """A full copy of the database next to it (library.db.<why>-<time>), made before any change to old data."""
    stamp = time.strftime("%Y%m%d-%H%M%S")
    path = db_path + f".{why}-{stamp}"
    c.commit()
    bk = sqlite3.connect(path)
    c.backup(bk)
    bk.close()
    print(f"database copied to {os.path.basename(path)}", flush=True)
    return path


def same(a, b):
    return hmac.compare_digest((a or "").encode(), (b or "").encode())


def adopt_old_data(c, uid):
    """The owner gets everything from before accounts existed: every book in their library with its
    reading place and audiobook position, their notes and collections. Call backup() first.
    Nothing old is deleted or changed (the old columns and shelves stay as they were)."""
    now = time.time()
    for b in c.execute("SELECT id, loc, pct, last_read, finished, listen FROM books").fetchall():
        listen = b["listen"] or ""
        try:
            at = json.loads(listen).get("at") if listen else None
        except Exception:
            at = None
        status = "finished" if b["finished"] else "reading" if (b["pct"] or listen) else ""
        c.execute("INSERT OR IGNORE INTO user_books(user_id,book_id,in_library,status,added,loc,pct,last_read,listen,listen_at,finished) "
                  "VALUES(?,?,1,?,?,?,?,?,?,?,?)", (uid, b["id"], status, now, b["loc"] or "", b["pct"] or 0, b["last_read"],
                                                    listen, at, b["finished"] or 0))
    c.execute("UPDATE notes SET user_id=? WHERE user_id=0 OR user_id IS NULL", (uid,))
    c.execute("UPDATE requests SET user_id=? WHERE user_id=0 OR user_id IS NULL", (uid,))
    for s in c.execute("SELECT id, name, created FROM shelves").fetchall():
        cid = c.execute("INSERT OR IGNORE INTO collections(user_id,name,created) VALUES(?,?,?)", (uid, s["name"], s["created"])).lastrowid
        cid = cid or c.execute("SELECT id FROM collections WHERE user_id=? AND name=?", (uid, s["name"])).fetchone()[0]
        c.execute("INSERT OR IGNORE INTO collection_books(collection_id,book_id) SELECT ?, book_id FROM book_shelves WHERE shelf_id=?",
                  (cid, s["id"]))
    print(f"accounts: old reading data given to user #{uid}", flush=True)
