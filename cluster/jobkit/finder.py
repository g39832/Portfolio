"""Job finder: pulls remote, entry-level software jobs from public job boards every few hours.

Sources (public JSON feeds, no login; each asks for a link back, which every card has):
    Himalayas  himalayas.app/jobs/api/search   entry-level, United States, several searches
    Remotive   remotive.com/api/remote-jobs    software-dev category (they ask for at most a few calls a day)
    RemoteOK   remoteok.com/api                dev-tagged jobs
    Jobicy     jobicy.com/api/v2/remote-jobs   geo=usa, industry=dev

Handshake needs Grayson's login, so it isn't here: Claude searches it by hand in Chrome.

What gets kept: a developer/engineer title, not senior/lead/staff/manager, open to the US (or
worldwide), and not asking for 4+ years. Each kept job gets a match score from Grayson's real
skills. New ones land in state["finds"] (status "New"); dismissed ids stay in state["seen"] so
they never come back. A phone push goes to ntfy (topic homelab) when new matches show up.
"""
import html, json, re, time, urllib.parse, urllib.request

UA = {"User-Agent": "jobkit-homelab/1.0 (personal job search)"}
EVERY_HOURS = 6
KEEP_DAYS = 30
MIN_SCORE = 4

HIMALAYAS_QUERIES = ["software engineer", "software developer", "full stack", "frontend", "backend",
                     "web developer", "python", "react", "typescript", "junior developer"]

TITLE_OK = re.compile(r"develop|engineer|programmer|full.?stack|front.?end|back.?end|software|web\b|swe\b", re.I)
TITLE_BAD = re.compile(
    r"\b(senior|sr\.?|staff|principal|lead|manager|director|head|architect|vp|chief|iii|iv|expert|"
    r"sales|account executive|recruit|marketing|designer|data scientist|machine learning|ml\b|"
    r"embedded|firmware|hardware|mechanical|electrical|civil|chemical|sap\b|salesforce|"
    r"mainframe|cobol|ios|android|qa\b|test engineer|security clearance)\b", re.I)
US_OK = re.compile(r"\b(us|usa|u\.s\.|united states|americas|north america|worldwide|anywhere|global)\b", re.I)
CLEAR = re.compile(r"\b(clearance|ts/sci|secret clearance|public trust)\b", re.I)
DEGREE_REQ = re.compile(r"bachelor'?s?( degree)? (is )?required|requires? a bachelor|must have a bachelor", re.I)
# Resume services posing as employers and common scam signs: never shown.
JUNK_CO = re.compile(r"resume|internship ?hub|knows what employer|career (coach|services)|job ?seekers?", re.I)
JUNK_TEXT = re.compile(r"telegram|whatsapp|signal app|pay (for|a fee)|training fee|buy (your own )?equipment|"
                       r"check (to|for) (buy|purchase)|unpaid|ibadan|lagos|nigeria|resume (building|writing) services", re.I)
PER_COMPANY = 3
# Grayson wants real jobs, not internships (2026-12-22).
NOT_A_JOB = re.compile(r"\bintern(ship)?s?\b|co-?op\b|apprentice|trainee|fellowship|\bstudent\b|externship|unpaid", re.I)
YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:-|–|to)?\s*(\d{1,2})?\s*\+?\s*years", re.I)

# Grayson's real skills (same idea as HAVE in index.html) and their weights for the match score.
SKILLS = {"python": 3, "django": 4, "typescript": 3, "javascript": 2, "react": 3, "node": 2, "postgres": 3,
          "sql": 2, "rest": 1, "api": 1, "git": 1, "docker": 2, "kubernetes": 2, "linux": 2, "fastapi": 2,
          "html": 1, "css": 1, "php": 1, "ci/cd": 1, "github actions": 1, "testing": 1, "full stack": 2,
          "full-stack": 2, "junior": 3, "entry level": 3, "entry-level": 3, "new grad": 3, "intern": 2,
          "associate": 2, "early career": 3, "no degree": 2, "self-taught": 2, "bootcamp": 1}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def text_of(h):
    h = re.sub(r"<(br|/p|/li|/h\d)[^>]*>", "\n", h or "", flags=re.I)
    t = html.unescape(re.sub(r"<[^>]+>", " ", h))
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", t)).strip()


def pay(lo, hi, period=""):
    try:
        lo, hi = int(float(lo or 0)), int(float(hi or 0))
    except (TypeError, ValueError):
        return ""
    if not lo and not hi:
        return ""
    if max(lo, hi) > 400_000:   # usually another currency (INR, ...): don't show a wrong number
        return ""
    if (hi or lo) < 500:
        return f"${lo}-{hi}/hr" if lo and hi else f"${lo or hi}/hr"
    k = lambda n: f"{round(n / 1000)}K"
    return f"${k(lo)}-{k(hi)}/yr" if lo and hi else f"${k(lo or hi)}/yr"


def min_years(t):
    """Smallest 'N years' a posting asks for in a requirement-looking sentence (0 if none)."""
    found = []
    for s in re.split(r"[.\n•·;]", t):
        if not re.search(r"experience|professional|industry|working", s, re.I):
            continue
        for m in YEARS.finditer(s):
            n = int(m.group(1))
            if 0 < n < 20:
                found.append(n)
    return min(found) if found else 0


def himalayas():
    out = []
    for q in HIMALAYAS_QUERIES:
        for level in ("Entry-level", "Mid-level"):
            u = "https://himalayas.app/jobs/api/search?" + urllib.parse.urlencode(
                {"q": q, "seniority": level, "country": "US"})
            try:
                data = get(u)
            except Exception as e:
                print("himalayas", q, e)
                continue
            for j in data.get("jobs", []):
                out.append(dict(id="hm-" + re.sub(r"\W+", "", str(j.get("guid") or j.get("applicationLink")))[-40:],
                                source="Himalayas", company=j.get("companyName", ""), role=j.get("title", ""),
                                where="Remote (" + ", ".join((j.get("locationRestrictions") or ["anywhere"])[:3]) + ")",
                                pay=pay(j.get("minSalary"), j.get("maxSalary")), link=j.get("applicationLink") or "",
                                posted=time.strftime("%Y-%m-%d", time.gmtime(int(j.get("pubDate") or 0))),
                                desc=text_of(j.get("description") or j.get("excerpt")), type=j.get("employmentType", "")))
            time.sleep(2)
    return out


def remotive():
    out = []
    for j in get("https://remotive.com/api/remote-jobs?category=software-dev").get("jobs", []):
        out.append(dict(id=f"rv-{j['id']}", source="Remotive", company=j.get("company_name", ""), role=j.get("title", ""),
                        where="Remote (" + (j.get("candidate_required_location") or "anywhere") + ")",
                        pay=j.get("salary") or "", link=j.get("url", ""), posted=(j.get("publication_date") or "")[:10],
                        desc=text_of(j.get("description")), type=j.get("job_type", "")))
    return out


def remoteok():
    out = []
    for j in get("https://remoteok.com/api")[1:]:
        tags = " ".join(j.get("tags") or [])
        if not re.search(r"dev|engineer|python|javascript|react|backend|frontend|full", tags + " " + j.get("position", ""), re.I):
            continue
        out.append(dict(id=f"ok-{j['id']}", source="RemoteOK", company=j.get("company", ""), role=j.get("position", ""),
                        where="Remote (" + (j.get("location") or "anywhere") + ")",
                        pay=pay(j.get("salary_min"), j.get("salary_max")), link=j.get("url", ""),
                        posted=(j.get("date") or "")[:10], desc=text_of(j.get("description")), type=""))
    return out


def jobicy():
    out = []
    for j in get("https://jobicy.com/api/v2/remote-jobs?count=50&geo=usa&industry=dev").get("jobs", []):
        if (j.get("jobLevel") or "") in ("Senior", "Midweight", "Manager"):
            continue
        out.append(dict(id=f"jc-{j['id']}", source="Jobicy", company=j.get("companyName", ""), role=html.unescape(j.get("jobTitle", "")),
                        where="Remote (" + (j.get("jobGeo") or "USA") + ")", pay="", link=j.get("url", ""),
                        posted=(j.get("pubDate") or "")[:10], desc=text_of(j.get("jobDescription")),
                        type=", ".join(j.get("jobType") or [])))
    return out


def judge(j):
    """Returns (keep, score, skills, flag) for one job."""
    role, d = j["role"], j["desc"]
    if not TITLE_OK.search(role) or TITLE_BAD.search(role):
        return False, 0, [], ""
    if NOT_A_JOB.search(role) or NOT_A_JOB.search(j.get("type") or ""):
        return False, 0, [], ""
    if JUNK_CO.search(j["company"]) or JUNK_TEXT.search(role + " " + d):
        return False, 0, [], ""
    if j.get("posted") and j["posted"] < time.strftime("%Y-%m-%d", time.gmtime(time.time() - 45 * 86400)):
        return False, 0, [], ""
    if not US_OK.search(j["where"][len("Remote ("):-1]):
        return False, 0, [], ""
    low = " " + (role + " " + d).lower() + " "
    yrs = min_years(d)
    if yrs >= 4 or CLEAR.search(d):
        return False, 0, [], ""
    score, hits = 0, []
    for w, v in SKILLS.items():
        if w in low:
            score += v
            hits.append(w)
    flags = []
    if yrs:
        flags.append(f"Asks for {yrs}+ years" + (" (you have about 4)" if yrs <= 4 else ""))
    if DEGREE_REQ.search(d):
        flags.append("Says a bachelor's is required: check for 'or equivalent experience'")
    if re.search(r"\b(on.?site|hybrid)\b", low) and not re.search(r"fully remote|100% remote", low):
        flags.append("Mentions on-site or hybrid: check it's really remote")
    return score >= MIN_SCORE, score, hits, ". ".join(flags)


def run(load, save, lock, notify=None):
    """One pass: fetch every source, keep the good ones, store new finds. Returns how many were new."""
    jobs, errors = [], []
    for name, fn in (("Himalayas", himalayas), ("Remotive", remotive), ("RemoteOK", remoteok), ("Jobicy", jobicy)):
        try:
            jobs += fn()
        except Exception as e:
            errors.append(f"{name}: {e}")
    picked = {}
    for j in jobs:
        keep, score, hits, flag = judge(j)
        if keep and j["link"]:
            key = (j["company"].lower().strip(), re.sub(r"\W+", "", j["role"].lower()))
            if key not in picked or score > picked[key]["score"]:
                picked[key] = dict(j, score=score, skills=hits, flag=flag, desc=j["desc"][:6000], status="New",
                                   found=time.strftime("%Y-%m-%d"))
    count, capped = {}, {}
    for k, p in sorted(picked.items(), key=lambda kp: -kp[1]["score"]):
        c = k[0]
        count[c] = count.get(c, 0) + 1
        if count[c] <= PER_COMPANY:
            capped[k] = p
    picked = capped
    with lock:
        state = load()
        finds = state.setdefault("finds", [])
        seen = set(state.setdefault("seen", []))
        have = {f["id"] for f in finds} | seen
        have_keys = {(f["company"].lower().strip(), re.sub(r"\W+", "", f["role"].lower())) for f in finds}
        have_keys |= {(a.get("company", "").lower().strip(), re.sub(r"\W+", "", a.get("role", "").lower())) for a in state.get("apps", [])}
        new = [p for k, p in picked.items() if p["id"] not in have and k not in have_keys]
        cutoff = time.strftime("%Y-%m-%d", time.gmtime(time.time() - KEEP_DAYS * 86400))
        old = [f for f in finds if f.get("status") == "New" and f.get("found", "") >= cutoff
               and not NOT_A_JOB.search(f.get("role", "") + " " + (f.get("type") or ""))]
        finds[:] = old + new
        state["finder"] = {"last_run": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "checked": len(jobs),
                           "kept": len(picked), "new": len(new), "errors": errors}
        save(state)
    if new and notify:
        best = sorted(new, key=lambda f: -f["score"])[:3]
        notify(f"{len(new)} new remote dev job{'s' if len(new) > 1 else ''} in Job Kit",
               "\n".join(f"{f['role']} at {f['company']}" for f in best))
    print("finder:", state["finder"])
    return len(new)


def ntfy(title, msg):
    req = urllib.request.Request("http://ntfy.ntfy.svc.cluster.local/homelab", data=msg.encode(), headers={
        "Title": title, "Tags": "briefcase", "Click": "http://100.65.25.77:30470/#finds"})
    try:
        urllib.request.urlopen(req, timeout=10)
    except Exception as e:
        print("ntfy:", e)

