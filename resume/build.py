"""Build the resume PDFs from one source.

    python resume/build.py            # writes my-react-app/public/resume*.pdf

Three versions share the same facts: `dev` (resume.pdf, software developer), `devops`
(resume-devops.pdf, DevOps / infrastructure) and `it` (resume-it.pdf, IT support). Each version
picks its title, summary, order of sections and which bullets to show. Printed with headless
Chrome; every version must fit on one page (the script checks).
"""
import html, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "my-react-app", "public")
CHROME = os.environ.get("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")

CONTACT = ["Bowling Green, KY · (270) 418-8714 · Grayson123007@gmail.com",
           "graysoncodes.org · github.com/g39832",
           "linkedin.com/in/grayson-cox-4828b3345"]

VERSIONS = {
    "dev": {
        "file": "resume.pdf",
        "title": "Software Developer · Full-Stack Engineer",
        "summary": "Software developer and IT technician with 4 years of hands-on IT experience who builds business software "
                   "that real teams use every day. I take projects from requirements through database design, testing, deployment "
                   "and support, and I run my own three-node Kubernetes cluster with GitOps, monitoring and tested backups. "
                   "Strongest in Python, TypeScript, React, Django, Node.js and SQL.",
        "order": ["experience", "projects", "skills", "edu"],
        "projects": ["dispodex", "crm", "homelab"],
    },
    "devops": {
        "file": "resume-devops.pdf",
        "title": "Junior DevOps · Platform / Infrastructure",
        "summary": "IT technician and developer with 4 years of hands-on IT experience who runs production-style infrastructure "
                   "at home and in the cloud: a three-node k3s cluster deployed by Argo CD from Git, Prometheus/Grafana/Loki "
                   "alerting, nightly encrypted off-site backups with tested restores, and zero open ports. I write the apps "
                   "that run on it too, so I know both sides of a deploy.",
        "order": ["projects", "experience", "skills", "edu"],
        "projects": ["homelab", "crm"],
    },
    "it": {
        "file": "resume-it.pdf",
        "title": "IT Support · Systems Technician",
        "summary": "IT technician with 4 years of hands-on experience repairing, configuring and supporting computers for a "
                   "business and a school, 500+ devices so far. I troubleshoot hardware, Windows, Linux and networks, document "
                   "what I find, and automate the repetitive parts: I built the inventory system my shop uses daily and run my "
                   "own Linux servers with monitoring, DNS filtering and backups.",
        "order": ["experience", "skills", "projects", "edu"],
        "projects": ["dispodex", "homelab"],
    },
}

EXPERIENCE = [
    {"role": "IT Technician / Software & Systems Support", "org": "Dispo Tech", "when": "2024 – Present · Bowling Green, KY",
     "bullets": {
         "all": ["Repaired, configured and prepared 500+ computers and other devices for business use and resale.",
                 "Diagnose and fix hardware, OS, network, storage and software issues, documenting each device and its repair status."],
         "dev": ["Designed and built the shop's inventory software, Dispodex (below), which the whole team uses daily."],
         "devops": ["Run the shop's inventory app on a Linux server (Proxmox container) with nightly verified backups, a health check e-mail and a local LLM for inventory audits."],
         "it": ["Designed and built the shop's inventory software, Dispodex, which the whole team uses daily, and support it on a Linux server with nightly verified backups."],
     }},
    {"role": "Software Developer / Full-Stack Engineer", "org": "Independent & Client Projects", "when": "2024 – Present · Bowling Green, KY",
     "bullets": {
         "dev": ["Build business applications with clients, from requirements and UI design through database architecture, authentication, deployment, testing and ongoing changes.",
                 "Took a single-client CRM to a multi-company SaaS product (live, ~600 automated tests) and built a cooking school's operations app, shipping each round of client feedback within a day.",
                 "Deploy and maintain apps on Render, Supabase, Cloudflare, Linux, Docker and my own Kubernetes cluster."],
         "devops": ["Ship and operate client apps on Render and Supabase: CI on every pull request, SQL migrations, encrypted Postgres backups to Backblaze B2, and a production cutover with a written rollback.",
                    "Took a single-client CRM to a multi-company SaaS product with tenant isolation enforced in both the API and PostgreSQL row-level security."],
         "it": ["Build and support small business apps for local clients, from requirements to deployment and support."],
     }},
    {"role": "Student IT Technician", "org": "South Warren High School", "when": "2024 – 2026 · Bowling Green, KY",
     "bullets": {"all": ["Two years supporting the school's IT team: troubleshooting and repairing student and staff devices, and resolving hardware, software and network issues.",
                         "Wrote a small Python script for the school."]}},
]

PROJECTS = {
    "dispodex": {"name": "Dispodex", "what": "inventory system for a computer refurbishing shop", "link": "case study ↗",
                 "stack": "Python · Django · SQLite · JavaScript · Square API · pytest",
                 "bullets": ["Rewrote the shop's PHP tool in Django; it tracks 1,400+ items across six stages with a drag-and-drop board, Excel/CSV exports and Zebra label printing.",
                             "Two-way Square POS sync via a retrying job queue and signed webhooks; per-item history and 190+ tests.",
                             "Added an inventory audit that runs a small LLM on the shop's own server and learns from staff corrections."]},
    "crm": {"name": "Bluegrass CRM", "what": "multi-company SaaS for contractors, live", "link": "app.bluegrassoftware.com",
            "stack": "Node.js · Express · TypeScript · PostgreSQL · Supabase (RLS) · Render · Docker",
            "bullets": ["Clients, jobs, estimates, invoices, payments ledger, calendar and Finance; each company's data isolated in the API and again by Postgres row-level security.",
                        "Migrated the first customer and all of their data in, moved it to its own domain with Google sign-in; ~600 tests including a cross-company isolation audit."]},
    "homelab": {"name": "Homelab", "what": "three-node Kubernetes cluster with GitOps", "link": "case study ↗",
                "stack": "k3s · Argo CD · GitHub Actions · Prometheus · Grafana · Loki · Cloudflare Tunnel · Tailscale · restic · Ansible",
                "bullets": ["Runs 20+ apps (my portfolio site, blog, a D&D app, Jellyfin, Forgejo, three Pi-holes) on a mini PC and two Raspberry Pis; a git push builds multi-arch images and Argo CD deploys them.",
                            "Custom alerts (disk, heat, memory, failed or missing backups, failed syncs) to Discord and phone; nightly encrypted B2 backups for every app, each restore tested.",
                            "Moved the control plane between machines by restoring its database; wrote a postmortem after a power fault took two nodes down and removed the single point of failure."]},
    "foodschool": {"name": "Cooking School Ops", "what": "operations app for a local cooking school", "link": "live pilot",
                   "stack": "React · TypeScript · Tailwind · Supabase · Render · Vitest",
                   "bullets": ["One class entry becomes ready-to-paste listings for seven event sites, with a publishing board, photo uploads and automatic tasks."]},
}

SKILLS = {
    "dev": [("Languages", "Python, JavaScript, TypeScript, SQL, Bash, PHP, Java, C, HTML, CSS"),
            ("Frameworks", "Django, React, Node.js / Express, Vite, Tailwind, REST APIs"),
            ("Data & infra", "PostgreSQL, SQLite, Supabase, Docker, Kubernetes (k3s), Argo CD, GitHub Actions, Linux, Cloudflare, Render"),
            ("Practices", "Database design, authentication, automated testing, CI/CD, code review, working from client requirements")],
    "devops": [("Platform", "Kubernetes (k3s), Helm, Argo CD (GitOps), Docker, multi-arch builds, GHCR"),
               ("CI/CD & IaC", "GitHub Actions, Ansible, OpenTofu / Terraform basics, Sealed Secrets"),
               ("Observability", "Prometheus, Alertmanager, Grafana, Loki, custom alert rules, runbooks, postmortems"),
               ("Networking & security", "Cloudflare Tunnel + Workers, CrowdSec, Tailscale, DNS (Pi-hole), TLS, RBAC, least privilege"),
               ("Data & backups", "restic, Backblaze B2, PostgreSQL, SQLite, tested restores"),
               ("Languages", "Bash, Python, JavaScript/TypeScript, SQL, YAML")],
    "it": [("Support", "Hardware diagnostics and repair, Windows, Linux, imaging and setup, peripherals, ticket notes and documentation"),
           ("Networking", "DNS, DHCP, TCP/IP, Wi-Fi troubleshooting, VPN (Tailscale), Pi-hole, firewall basics"),
           ("Systems", "Linux servers, Docker, backups and restores, monitoring and alerts, Raspberry Pi"),
           ("Software", "Python, Bash, SQL, Microsoft Office / Workspace")],
}

EDU = [("Computer & Information Technology", "2026 – Present", "SKYCTC, Southcentral Kentucky Community & Technical College"),
       ("High School Diploma", "", "South Warren High School · GPA 3.9 unweighted / 4.1 weighted")]
CERTS = ["Python Certification", "HTML/CSS Certification", "Microsoft Workspace Certification"]
CERTS_FROM = "Certiport, 2024"

CSS = """
@page { size: Letter; margin: 0.38in 0.5in; }
* { box-sizing: border-box; }
body { margin: 0; font: 9pt/1.3 "Segoe UI", Calibri, Arial, sans-serif; color: #1d2430; }
header { display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 2.5px solid #1f6fb2; padding-bottom: 7px; }
h1 { margin: 0; font-size: 23pt; line-height: 1; letter-spacing: -.01em; }
.title { color: #1f6fb2; font-weight: 600; font-size: 11pt; margin-top: 5px; }
.contact { text-align: right; color: #4a5566; font-size: 8.8pt; line-height: 1.5; }
h2 { font-size: 9.2pt; letter-spacing: .22em; text-transform: uppercase; color: #1f6fb2; margin: 9px 0 4px; display: flex; align-items: center; gap: 10px; }
h2::after { content: ""; flex: 1; border-top: 1px solid #c9d6e3; }
p { margin: 0; }
.item { margin: 0 0 4px; }
.row { display: flex; justify-content: space-between; gap: 12px; }
.row .r { color: #4a5566; white-space: nowrap; }
.stack { color: #5b6778; font-size: 8.6pt; }
ul { margin: 2px 0 0; padding-left: 16px; }
li { margin: 1px 0; }
li::marker { color: #1f6fb2; }
table { border-collapse: collapse; width: 100%; }
td { padding: 1px 0; vertical-align: top; }
td.k { font-weight: 600; width: 150px; }
.cols { display: flex; gap: 28px; }
.cols > div { flex: 1; }
.sub { font-style: italic; color: #4a5566; }
"""


def e(s):
    return html.escape(s)


def section(name, v, key):
    if name == "experience":
        out = ["<h2>Experience</h2>"]
        for x in EXPERIENCE:
            bl = x["bullets"].get("all", []) + x["bullets"].get(key, [])
            if not bl:
                continue
            out.append(f'<div class="item"><div class="row"><span><b>{e(x["role"])}</b> · {e(x["org"])}</span><span class="r">{e(x["when"])}</span></div>'
                       f'<ul>{"".join(f"<li>{e(b)}</li>" for b in bl)}</ul></div>')
        return "".join(out)
    if name == "projects":
        out = ["<h2>Projects</h2>"]
        for pid in v["projects"]:
            p = PROJECTS[pid]
            out.append(f'<div class="item"><div class="row"><span><b>{e(p["name"])}</b> — {e(p["what"])}</span><span class="r">{e(p["link"])}</span></div>'
                       f'<div class="stack">{e(p["stack"])}</div><ul>{"".join(f"<li>{e(b)}</li>" for b in p["bullets"])}</ul></div>')
        return "".join(out)
    if name == "skills":
        rows = "".join(f'<tr><td class="k">{e(k)}</td><td>{e(val)}</td></tr>' for k, val in SKILLS[key])
        return f"<h2>Skills</h2><table>{rows}</table>"
    if name == "edu":
        edu = "".join(f'<div class="item"><div class="row"><span><b>{e(a)}</b> · <span class="sub">{e(c)}</span></span><span class="r">{e(b)}</span></div></div>' for a, b, c in EDU)
        certs = "".join(f"<li>{e(c)}</li>" for c in CERTS)
        return f'<h2>Education</h2>{edu}<h2>Certifications</h2><p>{" · ".join(e(c) for c in CERTS)} <span class="sub">({e(CERTS_FROM)})</span></p>'


def page(key):
    v = VERSIONS[key]
    body = "".join(section(n, v, key) for n in v["order"])
    contact = "<br>".join(e(c) for c in CONTACT)
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Grayson Cox — Resume</title><style>{CSS}</style></head><body>'
            f'<header><div><h1>Grayson Cox</h1><div class="title">{e(v["title"])}</div></div><div class="contact">{contact}</div></header>'
            f'<h2>Summary</h2><p>{e(v["summary"])}</p>{body}</body></html>')


def main():
    ok = True
    for key, v in VERSIONS.items():
        src = os.path.join(HERE, f"resume-{key}.html")
        with open(src, "w", encoding="utf-8") as f:
            f.write(page(key))
        pdf = os.path.abspath(os.path.join(OUT, v["file"]))
        with tempfile.TemporaryDirectory() as prof:
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={prof}", "--no-pdf-header-footer",
                            f"--print-to-pdf={pdf}", "file:///" + src.replace("\\", "/")], check=True, capture_output=True)
        pages = int(re.findall(rb"/Count (\d+)", open(pdf, "rb").read())[0])
        print(f"{v['file']}: {pages} page(s)")
        ok &= pages == 1
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
