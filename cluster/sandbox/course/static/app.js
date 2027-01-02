/* DevOps Path: the course page. Talks to course/server.py (/api/...), shows the terminal for the
   lesson's lab in an iframe (/term/?arg=<lab>&embed=1) and types commands into it with postMessage. */
(() => {
  "use strict";
  const $ = (s, el = document) => el.querySelector(s);
  const view = $("#view"), pane = $("#termpane"), frame = $("#term"), tabs = $("#tabs");
  const wide = matchMedia("(min-width: 1000px)");
  let COURSE = null, S = null, termLab = null, termHidden = localStorage.getItem("termHidden") === "1";

  const LAB_NAMES = { campus: "Your campus server", linux: "Linux & the shell", bash: "Bash scripting", python: "Python for DevOps", sql: "SQL & databases", git: "Git & GitHub", k8s: "Kubernetes", net: "Networking",
    containers: "Containers", docker: "Docker & networking", security: "Security", backups: "Backups", ci: "CI/CD & YAML",
    iac: "Ansible & OpenTofu", projects: "Projects", pi: "Real Pi (SSH)" };

  // ---------- data ----------
  /* One lost request on weak Wi-Fi shouldn't cost you an answer: what didn't arrive is sent again. Every POST has an id, and the
     server runs each id once (see once() in server.py), so an answer is never counted twice. */
  const SLOW = /^(academy-(setup|check|goal|begin|submit)|live\/|gym|check|walk|challenge|boss|drill|quest|video-check)/;   // may work in the lab for a while: no time limit
  const WAITS = [500, 1500, 4000];
  let version = null, updated = false, trouble = null;       // trouble: why the last request failed, or null
  const why = () => trouble || "Something broke on this page. Reload it and try again.";
  const rid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 12);
  const api = async (path, body) => {
    const headers = body === undefined ? {} : { "Content-Type": "application/json", "X-Request": rid(), "X-Course": version || "" };
    for (let n = 0; ; n++) {
      let r = null, data, got = false;
      const stop = new AbortController(), timer = SLOW.test(path) ? 0 : setTimeout(() => stop.abort(), 10000);
      try {
        r = await fetch("/api/" + path, body === undefined ? { cache: "no-store", signal: stop.signal } : { method: "POST", headers, body: JSON.stringify(body), signal: stop.signal });
        if (r.ok) { data = await r.json(); got = true; }
      } catch (_) { r = null; } finally { clearTimeout(timer); }
      if (got) {
        const v = r.headers.get("X-Course"); if (v) { if (version && v !== version) updated = true; else version = v; }
        trouble = null; return data;
      }
      if ((!r || [502, 503, 504].includes(r.status)) && n < WAITS.length) { await new Promise((z) => setTimeout(z, WAITS[n])); continue; }
      trouble = !r ? "Couldn't reach the server after 4 tries. Check your Wi-Fi or Tailscale." : r.status === 401 ? "You've been signed out. Reload the page to sign in."
        : r.status === 409 ? "The course was updated. Loading the new questions…" : r.status >= 502 ? "The course is restarting. Try again in a minute." : `The server couldn't use that (error ${r.status}). Reload the page and try again.`;
      if (r && r.status === 409) setTimeout(() => location.reload(), 2000);
      throw new Error(path + " " + (r ? r.status : "no answer"));
    }
  };
  const refresh = async () => { const old = S; S = await api("state"); paintDue(); if (COURSE) window.Career.changed(old); };
  const lessonState = (key) => (S.progress.lessons[key] || { tasks: {} });
  const allLessons = () => COURSE.modules.flatMap((m, mi) => m.lessons.map((l, li) => ({ m, l, mi, li, key: `${m.id}/${l.id}` })));
  const find = (key) => allLessons().find((x) => x.key === key);
  const isDone = (key) => !!lessonState(key).done;
  const isOpen = (key) => !!S.unlocked[key];
  const modPct = (m) => {
    const n = m.lessons.length, d = m.lessons.filter((l) => isDone(`${m.id}/${l.id}`)).length;
    return { n, d, pct: n ? Math.round((100 * d) / n) : 0 };
  };
  const nextLesson = () => {
    const all = allLessons();
    const last = S.progress.last && find(S.progress.last);
    if (last && !isDone(last.key) && isOpen(last.key)) return last;
    return all.find((x) => !isDone(x.key) && isOpen(x.key)) || null;
  };

  // ---------- little helpers ----------
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const inline = (s) => esc(s)
    .replace(/`([^`]+)`/g, (_, c) => `<code>${c}</code>`)
    .replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>")
    .replace(/(^|[\s(])\*([^*\s][^*]*)\*/g, "$1<em>$2</em>")
    .replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
    .replace(/\[([^\]]+)\]\((\/[\w\/-]*(?:#[\w-]+)?)\)/g, '<a href="$2">$1</a>');   // a page of this site, like [Docker gym](/docker)

  /* A small Markdown: paragraphs, ### headings, - and 1. lists, > tips, ``` code, | tables | and
     ![caption](img/x.svg) figures. Lines in a
     code block that start with "$ " become commands with a Run button. */
  const md = (src) => {
    const out = [], lines = String(src || "").replace(/\r/g, "").split("\n");
    let i = 0;
    while (i < lines.length) {
      const line = lines[i];
      const fence = /^(```|~~~)/.exec(line);   // ~~~ is for showing a piece of text that has ``` in it
      if (fence) {
        const body = []; i++;
        while (i < lines.length && !lines[i].startsWith(fence[1])) body.push(lines[i++]);
        i++;
        if (body.some((l) => l.startsWith("$ "))) {
          out.push('<div class="code">' + body.filter((l) => l.trim()).map((l) => l.startsWith("$ ")
            ? `<div class="cmdline"><code>${esc(l.slice(2))}</code><button type="button" class="run" data-run="${esc(l.slice(2))}">Run ▸</button></div>`
            : `<pre>${esc(l)}</pre>`).join("") + "</div>");
        } else out.push(`<div class="code"><pre>${esc(body.join("\n"))}</pre></div>`);
        continue;
      }
      if (!line.trim()) { i++; continue; }
      let m;
      // A figure: a line that is only ![caption](img/name.svg). Pictures live in static/img/.
      if ((m = /^!\[([^\]]*)\]\((img\/[\w.-]+\.(?:svg|png|jpg|webp))\)\s*$/.exec(line))) {
        out.push(`<figure class="fig"><a href="/${m[2]}" target="_blank" rel="noopener" title="Open full size"><img src="/${m[2]}" alt="${esc(m[1])}" loading="lazy"></a><figcaption>${inline(m[1])}</figcaption></figure>`);
        i++; continue;
      }
      // A table: | a | b | rows, the second row being | --- | --- |.
      if (/^\|.*\|\s*$/.test(line) && i + 1 < lines.length && /^\|[\s:|-]+\|\s*$/.test(lines[i + 1])) {
        const cells = (l) => l.trim().replace(/^\||\|$/g, "").replace(/\\\|/g, "\u0000").split("|").map((c) => inline(c.trim().replace(/\u0000/g, "|")));  // \| is a literal pipe
        const head = cells(line); i += 2;
        const rows = [];
        while (i < lines.length && /^\|.*\|\s*$/.test(lines[i])) rows.push(cells(lines[i++]));
        out.push(`<div class="tbl"><table><thead><tr>${head.map((c) => `<th>${c}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`);
        continue;
      }
      if ((m = /^(#{2,4})\s+(.*)/.exec(line))) { out.push(`<h3>${inline(m[2])}</h3>`); i++; continue; }
      if (/^>\s?/.test(line)) {
        const body = [];
        while (i < lines.length && /^>\s?/.test(lines[i])) body.push(lines[i++].replace(/^>\s?/, ""));
        // "> **In plain words:** ..." is the lesson's short, simple version: it gets its own look.
        const plain = /^\*\*In plain words/i.test(body[0] || "");
        out.push(`<blockquote${plain ? ' class="plain"' : ""}><p>${inline(body.join(" "))}</p></blockquote>`);
        continue;
      }
      if (/^\s*([-*]|\d+\.)\s+/.test(line)) {
        const ordered = /^\s*\d+\./.test(line), items = [];
        while (i < lines.length && /^\s*([-*]|\d+\.)\s+/.test(lines[i])) {
          let item = lines[i++].replace(/^\s*([-*]|\d+\.)\s+/, "");
          while (i < lines.length && /^\s{2,}\S/.test(lines[i]) && !/^\s*([-*]|\d+\.)\s+/.test(lines[i])) item += " " + lines[i++].trim();
          items.push(`<li>${inline(item)}</li>`);
        }
        out.push(ordered ? `<ol>${items.join("")}</ol>` : `<ul>${items.join("")}</ul>`);
        continue;
      }
      const para = [];
      while (i < lines.length && lines[i].trim() && !/^(```|~~~|#{2,4}\s|>|!\[|\||\s*([-*]|\d+\.)\s+)/.test(lines[i])) para.push(lines[i++].trim());
      out.push(`<p>${inline(para.join(" "))}</p>`);
    }
    return out.join("\n");
  };
  // A mission's own text (missions.md): plain paragraphs, with 4-space-indented lines as commands.
  const missionText = (t) => md(String(t || "").replace(/\s+$/, "").split(/\n[ \t]*\n/).map((p) =>
    p.split("\n").every((l) => /^ {4}/.test(l)) ? "```\n" + p.split("\n").map((l) => "$ " + l.trim()).join("\n") + "\n```" : p).join("\n\n"));

  let toastTimer;
  const toast = (msg) => { const t = $("#toast"); t.textContent = msg; t.classList.add("on"); clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove("on"), 2600); };
  const ago = (t) => {
    const s = Date.now() / 1000 - t;
    if (s < 60) return "just now"; if (s < 3600) return Math.floor(s / 60) + "m ago";
    if (s < 86400) return Math.floor(s / 3600) + "h ago"; return Math.floor(s / 86400) + "d ago";
  };
  const paintDue = () => { const d = S.stats.review_due, el = $("#due"); el.hidden = !d; el.textContent = d; };

  // ---------- terminal ----------
  const isPhone = () => !wide.matches;
  const setTerm = (lab) => {
    if (!lab) return;
    $("#termlab").textContent = LAB_NAMES[lab] || lab;
    $("#termfull").href = `/term/?arg=${encodeURIComponent(lab)}`;
    if (termLab !== lab) { termLab = lab; frame.dataset.ready = "0"; frame.src = `/term/?arg=${encodeURIComponent(lab)}&embed=1`; }
  };
  const showTab = (which) => {
    document.body.classList.toggle("show-term", which === "term");
    tabs.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.tab === which)));
    if (which === "term") setTimeout(() => { try { frame.contentWindow.focus(); } catch {} }, 50);
    else view.focus({ preventScroll: true });
  };
  const runCmd = (cmd, enter = true) => {
    if (!termLab) return;
    if (isPhone()) showTab("term");
    else if (termHidden) { termHidden = false; localStorage.setItem("termHidden", "0"); document.body.classList.add("with-term"); }
    const go = () => frame.contentWindow.postMessage({ send: cmd, enter }, location.origin);
    if (frame.dataset.ready === "1") go(); else frame.addEventListener("load", go, { once: true });
  };
  frame.addEventListener("load", () => { frame.dataset.ready = "1"; });
  tabs.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) showTab(b.dataset.tab); });
  $("#termhide").addEventListener("click", () => { termHidden = true; localStorage.setItem("termHidden", "1"); document.body.classList.remove("with-term"); });
  document.addEventListener("click", (e) => {
    const r = e.target.closest("[data-run]");
    if (r) { e.preventDefault(); runCmd(r.dataset.run, !r.dataset.noenter); return; }
    if (e.target.closest(".open-term")) { termHidden = false; localStorage.setItem("termHidden", "0"); document.body.classList.add("with-term"); }
  });
  // iPhone: the keyboard covers the page instead of shrinking it, so size the terminal to what's
  // really visible. Then the terminal's own Send box and key bar stay above the keyboard.
  if (window.visualViewport) {
    const fitVV = () => {
      const vv = visualViewport, topH = $(".top").getBoundingClientRect().height;
      const kb = window.innerHeight - vv.height > 120;
      document.body.classList.toggle("kb", kb && document.body.classList.contains("show-term"));
      if (kb) document.documentElement.style.setProperty("--term-h", Math.max(160, vv.height - topH + vv.offsetTop) + "px");
      else document.documentElement.style.removeProperty("--term-h");
    };
    visualViewport.addEventListener("resize", fitVV);
    visualViewport.addEventListener("scroll", fitVV);
  }

  // ---------- pages ----------
  /* Five sections in the top bar; each page belongs to one, and the section's pages sit in a row of
     small tabs under the bar (hidden on lessons and the full-screen Feed). */
  const SECTIONS = {
    home: [["home", "Home", "#/"], ["career", "Career", "#/career"], ["drills", "Quick missions", "#/drills"], ["bosses", "Bosses", "#/bosses"]],
    learn: [["courses", "All courses", "#/courses"], ["lessons", "Find a lesson", "#/lessons"], ["program", "The plan", "#/program"], ["graduation", "Finish line", "#/graduation"], ["record", "Your record", "#/record"], ["videos", "Watch-alongs", "#/videos"]],
    practice: [["labs", "Hands-on labs", "#/labs"], ["challenges", "Break/fix incidents", "#/challenges"]],
    review: [["quick", "Quick study", "#/quick"], ["feed", "Feed", "#/feed"], ["reps", "Easy reps", "#/reps"], ["review", "Quiz review", "#/review"]],
    plan: [["menu", "Everything", "#/menu"], ["roadmap", "Homelab list", "#/roadmap"], ["certs", "Free certs", "#/certs"], ["event", "Event", "#/event"]],
  };
  /* Menu: every page on the site, on one screen, each with a line on what it's for. */
  const ABOUT = { career: "Your level, rank, skills and achievements", drills: "Five minutes, something's wrong, no terminal", bosses: "Real problems without steps. They raise your rank", courses: "Pick a course and see its lessons", lessons: "Search every lesson in every course", program: "Six stages, 236 hours", graduation: "When you can apply, and your projects", record: "Grades, and what you've mastered", videos: "Videos with practice after them",
    labs: "Step by step in a real terminal", challenges: "Something's broken. Find it and fix it", quick: "A path of 3-minute stops, made for your phone", feed: "Cards to scroll", reps: "One-tap questions", review: "Questions you missed in topic lessons",
    roadmap: "Optional jobs for your own Pis", certs: "Free certificates worth having", event: "Quests over the winter break" };
  const menuPage = () => {
    setNav("menu"); lessonPage(false);
    const groups = [["Your progress", "home"], ["Learn", "learn"], ["Practice", "practice"], ["Quick study", "review"], ["Plan", "plan"]];
    view.innerHTML = `<h1 class="page-title">Everything on this site</h1><p class="sub">Not sure where to go? <a href="#/">Home</a> always has your next lesson at the top.</p>
      ${groups.map(([title, k]) => `<h2>${title}</h2><div class="tiles">${SECTIONS[k].filter((x) => x[0] !== "menu" && x[0] !== "home" && (x[0] !== "event" || COURSE.event)).map(([id, label, href]) =>
        `<a class="card tile" href="${href}"><b>${esc(id === "event" ? COURSE.event.title : label)}</b><small class="muted">${esc(ABOUT[id])}</small></a>`).join("")}</div>`).join("")}`;
  };
  const setNav = (name) => {
    const sec = Object.keys(SECTIONS).find((k) => k === name || SECTIONS[k].some((x) => x[0] === name)) || "home";
    document.querySelectorAll(".top nav a").forEach((a) => a.dataset.nav === sec ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
    const sub = document.getElementById("subnav");
    const items = SECTIONS[sec].filter((x) => x[0] !== "event" || (COURSE && COURSE.event));
    sub.hidden = items.length < 2 || name === "feed";
    sub.innerHTML = items.map(([k, label, href]) => `<a href="${href}" ${k === name ? 'aria-current="page"' : ""}>${esc(k === "event" && COURSE.event ? COURSE.event.title : label)}</a>`).join("");
  };
  const lessonPage = (on) => {
    document.body.classList.toggle("lesson-page", on);
    document.body.classList.toggle("with-term", on && !termHidden);
    pane.hidden = !on; tabs.hidden = !on;
    if (!on) document.body.classList.remove("show-term");
  };

  const heatmap = (days) => {
    const cells = [], end = new Date(); end.setHours(0, 0, 0, 0);
    const start = new Date(end); start.setDate(start.getDate() - 7 * 17 - end.getDay());
    for (let d = new Date(start); d <= end; d.setDate(d.getDate() + 1)) {
      const k = d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
      const v = days[k] || 0, l = v === 0 ? 0 : v < 30 ? 1 : v < 80 ? 2 : 3;
      cells.push(`<i data-l="${l}" class="${+d === +end ? "today" : ""}" title="${k}: ${v} XP"></i>`);
    }
    return `<div class="heat" aria-label="Activity, last 18 weeks">${cells.join("")}</div>
      <div class="legend">Less <i style="background:var(--panel-2)"></i><i style="background:#2b3a73"></i><i style="background:#4a5fb5"></i><i style="background:#8aa0ff"></i> More</div>`;
  };

  const describe = (e) => {
    if (e.kind === "academy" || e.kind === "quick") return window.Academy.describe(e);
    if (e.kind === "drill" || e.kind === "daily" || e.kind === "gym") return window.Career.describe(e);
    const [key, sub] = e.ref.split(/[#?]/), x = find(key);
    const name = x ? x.l.title : key;
    if (e.kind === "task") { const t = x && x.l.tasks[+sub]; return `Task done: ${t ? t.title : name}`; }
    if (e.kind === "lesson") return `Finished lesson: ${name}`;
    if (e.kind === "module") { const m = COURSE.modules.find((m) => m.id === e.ref); return `Finished module: ${m ? m.title : e.ref}`; }
    if (e.kind === "quiz") return `Quiz: ${name}`;
    if (e.kind === "read") return `Read: ${name}`;
    if (e.kind === "review") return `Review question`;
    if (e.kind === "video" || e.kind === "vquiz" || e.kind === "vtask") {
      const v = (COURSE.videos || []).find((v) => v.id === e.ref.split("#")[0]), name = v ? v.title : "a video";
      return e.kind === "video" ? `Watched: ${name}` : e.kind === "vquiz" ? `Video check: ${name}` : `Video practice done: ${name}`;
    }
    if (e.kind === "milestone") {
      const ms = (COURSE.roadmap || []).flatMap((s) => s.milestones).find((x) => x.id === e.ref);
      return `Homelab project: ${ms ? ms.text.slice(0, 70) : e.ref}`;
    }
    if (e.kind === "challenge") { const c = (COURSE.challenges || []).find((c) => c.id === e.ref); return `Incident fixed: ${c ? c.title : e.ref}`; }
    if (e.kind === "bossquiz") { const m = COURSE.modules.find((m) => m.id === e.ref); return `Boss quiz: ${m ? m.title : e.ref}`; }
    if (e.kind === "boss") { const m = COURSE.modules.find((m) => m.id === e.ref); return `Boss beaten: ${m ? m.badge || m.title : e.ref} ★`; }
    if (e.kind === "resource") { const r = Object.values(COURSE.resources || {}).flat().concat(COURSE.certs || []).find((r) => r.url === e.ref); return `Resource done: ${r ? r.title : e.ref}`; }
    if (e.kind === "reps") return `Reps: ${e.n} answered${e.understood ? `, ${e.understood} understood` : ""}${e.goal ? " · goal done" : ""}`;
    if (e.kind === "card") { const c = (COURSE.cards || []).find((c) => c.id === e.ref); return c ? `Feed: ${c.title || c.q}` : "Feed card"; }
    return null;
  };

  /* Hands-on labs (the gyms, /gym/<lab>): a few words, the command, then your turn, beside a real
     terminal. Progress lives in this browser (same keys the gym page uses). */
  const gymDone = (g) => { try { return (JSON.parse(localStorage.getItem(g.key) || "{}").done || []).length; } catch (e) { return 0; } };
  const gymCards = (small) => `<div class="gymgrid${small ? " small" : ""}">${(COURSE.gyms || []).map((g) => { const n = Math.min(gymDone(g), g.steps);
    return `<a class="card gym" href="/gym/${g.lab}"><b>${esc(g.title)}</b>${small ? "" : `<small class="muted">${esc(g.blurb)}</small>`}
      <span class="bar"><i style="width:${Math.round((100 * n) / g.steps)}%"></i></span><small class="muted">${n ? `${n}/${g.steps} steps` : `${g.steps} steps · start`}</small></a>`; }).join("")}</div>`;
  const labsPage = () => {
    setNav("labs"); lessonPage(false);
    const d = (COURSE.gyms || []).find((g) => g.lab === "docker"), dn = d ? Math.min(gymDone(d), d.steps) : 0;
    view.innerHTML = `<p class="eyebrow">Practice</p><h1 class="page-title">Hands-on labs</h1>
      <p class="sub">A real terminal fills most of the screen. A small panel walks you through one step at a time: a few words, the exact command, then your turn. It moves on by itself when you've done it.</p>
      ${d ? `<a class="card featured" href="/gym/docker"><span class="eyebrow">Featured</span><b>Docker gym: ship one real app</b>
        <small class="muted">Take a small Python API from your laptop to a registry, the way a dev team does it: dev tools without installs, a Dockerfile, safe and fast builds, config from the environment, Compose with Redis, debugging, a production image, CI tests, then push and deploy.</small>
        <span class="bar"><i style="width:${Math.round((100 * dn) / d.steps)}%"></i></span><small class="muted">${dn ? `${dn}/${d.steps} steps` : `${d.steps} steps · start`}</small></a>` : ""}
      <h2>Every lab, in path order</h2>
      ${gymCards(false)}`;
  };

  const home = () => {
    setNav("home"); lessonPage(false);
    const st = S.stats, nx = nextLesson();
    const recent = S.progress.events.slice().reverse().filter((e) => e.kind !== "try" && e.kind !== "chstart").slice(0, 8);
    const modsDone = S.progress.modules_done || {};
    const gyms = COURSE.gyms || [];
    const gym = gyms.find((g) => g.lab === "docker") || gyms[0];
    const ev = COURSE.event ? sprintInfo() : null, evOn = ev && !(ev.today > ev.ev.end && ev.n === ev.total);
    const tile = (href, title, line) => `<a class="card tile" href="${href}"><b>${title}</b><small class="muted">${line}</small></a>`;
    // The plan comes first (academy.js fills it in). The shorter topic lessons and everything else follow.
    view.innerHTML = `
      <div id="achome"><p class="muted">One moment…</p></div>
      <details class="more"><summary>More: topic lessons, labs, free certs, badges and settings</summary>
      <h2>Shorter topic lessons</h2>
      <p class="muted">All of DevOps in small lessons. They're optional: a first look at a later stage, or something to look up.</p>
      ${nx ? `<a class="card lesson-row" href="#/l/${nx.key}"><span class="st"></span><span><b>${esc(nx.l.title)}</b><br><small>${esc(nx.m.title)} · ${nx.l.walk.at(-1).groups} small steps</small></span><span class="muted">${lessonState(nx.key).read ? "Continue" : "Start"}</span></a>` : ""}
      <div class="tiles">
        ${gym ? (() => { const n = Math.min(gymDone(gym), gym.steps); return tile(`/gym/${gym.lab}`, gym.lab === "docker" ? "Docker gym: ship an app" : esc(gym.title) + " lab",
          `${esc(gym.blurb)} · ${n ? `${n}/${gym.steps} steps` : `${gym.steps} steps`}`); })() : ""}
        ${evOn ? tile("#/event", esc(ev.ev.title), `${ev.n}/${ev.total} quests${ev.next ? ` · next: ${esc(ev.next.title)}` : ""}`) : ""}
        ${st.review_due ? tile("#/review", `${st.review_due} question${st.review_due === 1 ? "" : "s"} to review`, "The ones you missed come back until they stick.")
          : tile("#/reps", "Easy reps", `One-tap questions · ${st.reps_today}/${st.reps_goal} today`)}
      </div>
      ${(() => { const cs = COURSE.certs || [], got = S.progress.resources || {}, left = cs.filter((c) => !got[c.url]); if (!cs.length) return "";
        return `<h2>Free certifications <a class="h2link fine" href="#/certs">all ${cs.length} →</a></h2>
        <div class="lessons">${left.slice(0, 4).map((c) => `<a class="card lesson-row" href="#/certs"><span class="st"></span><span><b>${esc(c.title)}</b><br><small>${esc(c.by)} · ${esc(c.read || "")}</small></span><span class="muted">→</span></a>`).join("")}</div>
        <p style="margin:12px 0 0"><a class="btn" href="#/certs">See all ${cs.length} free certs →</a> <span class="muted">${cs.length - left.length} earned</span></p>`; })()}
      <h2>The path <a class="h2link fine" href="#/courses">all courses →</a></h2>
      ${window.Play.stagesList()}
      <div class="stats">
        <div class="card stat"><div class="n">Level ${st.level}</div><div class="l">${st.level_xp} / ${st.level_need} XP to the next · ${st.xp} total</div><div class="bar"><i style="width:${Math.round((100 * st.level_xp) / st.level_need)}%"></i></div></div>
        <div class="card stat"><div class="n">${st.streak} day${st.streak === 1 ? "" : "s"}</div><div class="l">streak · best ${st.best_streak}</div></div>
        <div class="card stat"><div class="n">${st.lessons_done}<span class="muted" style="font-size:16px"> / ${st.lessons_total}</span></div><div class="l">lessons done</div><div class="bar ok"><i style="width:${Math.round((100 * st.lessons_done) / st.lessons_total)}%"></i></div></div>
      </div>
      <details class="more"><summary>Rank, badges, activity and settings</summary>
      <h2>Rank</h2>
      ${window.Play.rankCard()}
      <h2>Activity</h2>
      <div class="card">${heatmap(st.days)}</div>
      <h2>Badges</h2>
      <div class="badges">${COURSE.modules.map((m) => { const bt = (st.bosses[m.id] || {}).beaten;
        return `<a href="#/boss/${m.id}" class="badge ${bt ? "gold" : modsDone[m.id] ? "on" : ""}" title="${bt ? "Boss beaten" : modsDone[m.id] ? "Lessons done; beat the boss for gold" : "Finish the lessons, beat the boss for gold"}">${bt || modsDone[m.id] ? "★" : "☆"} ${esc(m.badge || m.title)}</a>`; }).join("")}
        <span class="badge ${st.best_streak >= 7 ? "on" : ""}">${st.best_streak >= 7 ? "★" : "☆"} 7-day streak</span>
        <span class="badge ${st.best_streak >= 30 ? "on" : ""}">${st.best_streak >= 30 ? "★" : "☆"} 30-day streak</span></div>
      <h2>Recent</h2>
      ${recent.length ? `<ul class="feed">${recent.map((e) => { const d = describe(e); return d ? `<li><span>${esc(d)}</span>${e.xp ? `<span class="xp">+${e.xp}</span>` : ""}<span class="muted">${ago(e.t)}</span></li>` : ""; }).join("")}</ul>` : `<p class="muted">Nothing yet. Your first lesson is waiting above.</p>`}
      <h2>Settings</h2>
      <label class="switch"><input type="checkbox" id="unlockall" ${S.progress.unlock_all ? "checked" : ""}> Open every lesson so you can jump to any topic (turn off to go in order)</label>
      <p class="muted" style="font-size:14px">Your progress is saved on the server (in the labs' volume), so it's the same on your phone and PC.</p>
      </details></details>`;
    window.Academy.home($("#achome")).catch((e) => { console.error(e); const el = $("#achome"); if (el) el.innerHTML = `<div class="card"><p>Couldn't load your course. <a href="">Try again</a></p></div>`; });
    $("#unlockall").addEventListener("change", async (e) => { await api("settings", { unlock_all: e.target.checked }); await refresh(); toast(e.target.checked ? "Every lesson is open" : "Lessons open one at a time"); });
  };

  const lesson = async (key) => {
    const x = find(key);
    if (!x) return notFound();
    setNav("courses");
    const { m, l, mi, li } = x;
    if (!isOpen(key)) {
      lessonPage(false);
      const prev = allLessons()[allLessons().findIndex((y) => y.key === key) - 1];
      view.innerHTML = `<div class="crumbs"><a href="#/map">Course</a><span>/</span><a href="#/m/${m.id}">${esc(m.title)}</a></div>
        <h1 class="page-title">${esc(l.title)}</h1>
        <div class="card locked-note"><p>🔒 This one opens when you finish <b>${esc(prev ? prev.l.title : "the lesson before it")}</b>.</p>
        ${prev ? `<a class="btn" href="#/l/${prev.key}">Go to that lesson</a>` : ""}
        <p class="muted" style="font-size:14px;margin-bottom:0">Or open every lesson in Settings on the Home page.</p></div>`;
      return;
    }
    lessonPage(true); showTab("lesson"); setTerm(m.lab);
    api("open", { lesson: key }).catch(() => {});
    const s = lessonState(key), all = allLessons(), idx = all.findIndex((y) => y.key === key), nextL = all[idx + 1];
    // One thing at a time: the idea, the words, small steps, what to remember, 3 questions. The rest is optional.
    const hasQuiz = !!l.quiz.length, read = (s.walk || 0) >= l.walk.length, quizPassed = !!(s.quiz && s.quiz.passed), tasksDone = l.tasks.filter((t) => s.tasks && s.tasks[t.id]).length;
    const seen = new Set(), known = l.walk.flatMap((w) => w.parts || []).filter(([a]) => !seen.has(a) && seen.add(a));
    const real = /^\*\*Do it on a real app:\*\*[^\n]*/m.exec(l.deep || "");
    view.innerHTML = `
      <nav class="abar only" aria-label="Lessons"><button type="button" class="btn ghost small" data-all>All lessons</button><span class="muted">Lesson ${li + 1} of ${m.lessons.length}</span>
        <span class="ahop">${[[all[idx - 1], "Previous"], [nextL, "Next"]].map(([y, w]) => y ? `<a href="#/l/${y.key}" title="${esc(y.l.title)}">${w}</a>` : `<span class="muted">${w}</span>`).join("")}</span></nav>
      <p class="fine amodname"><a href="#/t/${m.id}">${esc(m.title)}</a></p>
      ${window.Career.brief(key, l.title, l.minutes || 10, `${l.walk.at(-1).groups} small steps${hasQuiz ? ` and ${l.quiz.length} questions` : ""}`)}
      <div class="row"><button type="button" class="btn ghost small open-term">Show terminal</button><a class="btn ghost small" href="#/quick/@t-${m.id}/l/${l.id}">Quick version</a></div>
      <div class="steps"><span class="${read ? "on" : ""}">${read ? "✓" : "1"} Steps</span>${hasQuiz ? `<span class="${quizPassed ? "on" : ""}">${quizPassed ? "✓" : "2"} Quiz</span>` : ""}<span class="${tasksDone === l.tasks.length ? "on" : ""}">${tasksDone === l.tasks.length ? "✓ " : ""}${hasQuiz ? "Extra" : "Tasks"} ${tasksDone}/${l.tasks.length}</span></div>

      <section class="card idea" aria-label="The idea">
        <p class="idea-big">${inline(l.big)}</p>
        <p class="idea-like"><b>It's like this:</b> ${inline(l.like)}</p>
        <p class="walk-label">New words</p>
        <dl class="words">${l.words.map(([w, d]) => `<div><dt>${esc(w)}</dt><dd>${inline(d)}</dd></div>`).join("")}</dl>
      </section>

      <section class="section walk" id="walk" aria-label="Steps"></section>

      ${hasQuiz ? `<details class="section drawer" id="quiz" ${read || quizPassed ? "open" : ""}><summary>Quiz: ${l.quiz.length} questions</summary>
        <p class="muted">Get them all right and the lesson is done. If you miss one, you look at the steps again before the next try.</p>
        <form id="quizform">${l.quiz.map((q, qi) => `<div class="card q" data-q="${qi}"><fieldset><legend>${qi + 1}. ${inline(q.q)}</legend>
          ${q.choices.map((c, ci) => [c, ci, Math.random()]).sort((a, b) => a[2] - b[2]).map(([c, ci]) => `<label class="choice"><input type="radio" name="q${qi}" value="${ci}"><span>${inline(c)}</span></label>`).join("")}
          </fieldset><div class="why" hidden></div></div>`).join("")}
          <div class="row"><button class="btn" type="submit">Check answers</button><button class="btn ghost" type="button" id="quizagain" hidden>Take it again</button><span class="result" id="quizres">${quizPassed ? `<span class="result ok">✓ Passed</span>` : ""}</span></div></form></details>` : ""}
      <div id="finish"></div>

      ${hasQuiz ? `<p class="muted optional-note">That's the whole lesson. Everything below is optional.</p>` : ""}
      ${real ? `<div class="prose">${md(real[0])}</div>` : ""}
      ${hasQuiz ? "" : `<details class="section drawer" open><summary>${m.id === "projects" ? "The full assignment" : "The full project"}</summary><article class="prose" style="margin-top:12px">${md(l.deep)}</article></details>`}
      <details class="section drawer" id="tasks" ${hasQuiz ? "" : "open"}><summary>${hasQuiz ? `Practice on your own (${l.tasks.length})` : "The tasks"}</summary>
        <p class="muted">Do ${l.tasks.length === 1 ? "it" : "these"} in the terminal${isPhone() ? " (the Terminal tab below)" : " on the right"}, then press Check: it looks at what you really did.</p>
        ${read ? "" : `<p class="anote">Do the steps first. They show everything these tasks need, or it's in the task itself under "New in this task".</p>`}
        ${known.length ? `<details class="drawer"><summary>What you learned in this lesson</summary><dl class="parts">${known.map(([a, b]) => `<div><dt><code>${esc(a)}</code></dt><dd>${inline(b)}</dd></div>`).join("")}</dl></details>` : ""}
        ${l.tasks.map((t) => taskCard(key, t, s)).join("")}</details>
      ${hasQuiz || l.live.length ? `<details class="section drawer" id="deeper"><summary>Go deeper</summary>
        ${hasQuiz ? `<p class="muted">The long version, with more detail. Skip it for now if you like, and come back when you're curious.</p><article class="prose" style="margin-top:12px">${md(l.deep)}</article>` : ""}
        ${l.live.length ? `<section class="section"><h2>On your cluster, right now</h2>
          ${l.live.map((v, n) => `<div class="card live" data-live="${n}"><header><b>${esc(v.title)}</b><button type="button" class="btn ghost small" data-refresh="${n}">Refresh</button></header>
            ${v.note ? `<p class="note">${inline(v.note)}</p>` : ""}<div class="cmd"></div><pre><span class="spin"></span> asking the cluster…</pre></div>`).join("")}</section>` : ""}
      </details>` : ""}
      <div class="row section" style="justify-content:space-between">
        ${idx > 0 ? `<a class="btn ghost" href="#/l/${all[idx - 1].key}">← ${esc(all[idx - 1].l.title)}</a>` : "<span></span>"}
        ${nextL ? `<a class="btn ghost" href="#/l/${nextL.key}">${esc(nextL.l.title)} →</a>` : ""}</div>`;
    window.scrollTo(0, 0);
    paintFinish(key);
    paintWalk(key);

    // live panels
    const loadLive = async (n) => {
      const card = view.querySelector(`[data-live="${n}"]`);
      card.querySelector("pre").innerHTML = '<span class="spin"></span> asking the cluster…';
      try {
        const r = await api(`live/${key}/${n}`);
        card.querySelector(".cmd").innerHTML = `$ ${esc(r.cmd)} <button type="button" class="run" data-run="${esc(r.cmd)}" style="margin-left:6px">Run it yourself ▸</button>`;
        card.querySelector("pre").textContent = r.out;
      } catch { card.querySelector("pre").textContent = "Couldn't reach the cluster just now. Try Refresh."; }
    };
    const deeper = $("#deeper");         // the live panels only ask the cluster once you open the drawer
    if (deeper) deeper.addEventListener("toggle", () => { if (deeper.open && !deeper.dataset.loaded) { deeper.dataset.loaded = "1"; l.live.forEach((_, n) => loadLive(n)); } });
    view.querySelectorAll("[data-refresh]").forEach((b) => b.addEventListener("click", () => loadLive(+b.dataset.refresh)));

    const qf = $("#quizform");
    if (qf) qf.addEventListener("submit", async (e) => {
      e.preventDefault();
      const answers = l.quiz.map((_, qi) => { const c = qf.querySelector(`input[name="q${qi}"]:checked`); return c ? +c.value : null; });
      if (answers.includes(null)) { toast("Answer every question first"); return; }
      if (!lessonState(key).read) await api("read", { lesson: key });
      const r = await api("quiz", { lesson: key, answers });
      r.results.forEach((res, qi) => {
        const box = qf.querySelector(`[data-q="${qi}"]`), why = box.querySelector(".why");
        box.querySelectorAll(".choice").forEach((c) => { const ci = +c.querySelector("input").value; c.classList.toggle("right", ci === res.answer); c.classList.toggle("wrong", ci === answers[qi] && !res.right); });
        why.hidden = false; why.className = "why " + (res.right ? "right" : "wrong");
        why.innerHTML = res.right ? "<b>Right.</b> " + inline(res.why) : "<b>Not yet.</b> The answer is in the steps." + (res.why ? " " + inline(res.why) : "");
      });
      $("#quizres").innerHTML = r.passed ? `<span class="result ok">✓ ${r.score}/${r.of}: passed!</span>` : `<span class="result bad">${r.score} of ${r.of}.</span>`;
      await refresh(); paintSteps(key); paintFinish(key); $("#quizagain").hidden = false;
      if (r.passed) toast("Quiz passed");
    });
    if (qf) $("#quizagain").addEventListener("click", () => {        // as often as you like, whatever the score was
      qf.reset(); qf.querySelectorAll(".choice").forEach((c) => c.classList.remove("right", "wrong")); qf.querySelectorAll(".why").forEach((w) => { w.hidden = true; });
      $("#quizres").innerHTML = ""; $("#quizagain").hidden = true; qf.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    qf && qf.addEventListener("change", () => qf.querySelectorAll(".choice").forEach((c) => c.classList.remove("right", "wrong")));

    view.querySelectorAll("[data-check]").forEach((b) => b.addEventListener("click", () => check(key, b.dataset.check, b)));
    view.querySelectorAll("[data-hint]").forEach((b) => b.addEventListener("click", () => {
      const box = b.closest(".task").querySelector(".hints"), hidden = box.querySelectorAll(".hint[hidden]");
      if (hidden.length) hidden[0].hidden = false;
      if (hidden.length <= 1) b.remove(); else b.textContent = `Another hint (${hidden.length - 1} more)`;
    }));
  };

  // ---------- walk-through: one small step at a time, with breaks to run things in the terminal ----------
  const stepNo = (st) => `Step ${st.group} of ${st.groups}${st.bits > 1 ? ` · part ${st.bit} of ${st.bits}${st.of ? `: ${inline(st.of)}` : ""}` : ""}`;
  const paintWalk = (key, scrollTo) => {
    const box = $("#walk"); if (!box) return;
    const { l } = find(key), steps = l.walk, pos = Math.min(lessonState(key).walk || 0, steps.length);
    const total = steps.length, shown = steps.slice(0, Math.min(pos + 1, total));
    const stepHtml = (st, i) => {
      const done = i < pos;
      const ask = st.ask ? `<div class="walk-ask" data-ask="${i}"><p class="walk-label">Quick question</p><p>${inline(st.ask.q)}</p>
        ${st.ask.choices.map((c, ci) => `<button type="button" class="choice-btn" data-pick="${ci}">${inline(c)}</button>`).join("")}<div class="why" hidden></div></div>` : "";
      const long = st.run && st.run.length > 170;
      const run = st.run ? `<div class="walk-run"><p class="walk-label">Your turn: run this</p>
        <div class="walk-cmd"><code class="${long ? "clip" : ""}">${esc(st.run)}</code><button type="button" class="btn small" data-run="${esc(st.run)}" data-walkran="${i}">Run it ▸</button></div>
        ${long ? `<p class="muted small">This one's long because it does a few things in a row. You don't have to read all of it. <button type="button" class="linkish" data-unclip>Show all</button></p>` : ""}
        ${(st.parts || []).length ? `<dl class="parts">${st.parts.map(([c, d]) => `<div><dt><code>${esc(c)}</code></dt><dd>${inline(d)}</dd></div>`).join("")}</dl>` : ""}
        ${isPhone() ? `<p class="muted small">It opens the Terminal tab. Come back with the Lesson tab.</p>` : ""}</div>` : "";
      const see = st.see ? `<div class="walk-see" ${done ? "" : "hidden"} data-see="${i}"><p class="walk-label">What you should see</p><div class="prose">${md(st.see)}</div></div>` : "";
      const cont = done ? "" : `<div class="row walk-next"><button type="button" class="btn" data-next="${i}" ${st.ask ? "disabled" : ""}>${i === total - 1 ? "Done ✓" : st.bit < st.bits ? "Next small part →" : "Next →"}</button>
        ${st.see && st.run ? `<button type="button" class="btn ghost small" data-peek="${i}">What should I see?</button>` : ""}<span class="result" data-wres="${i}"></span></div>`;
      const body = `<div class="prose">${md(st.say)}</div>${run}${see}${ask}${cont}`;
      // Steps you've done fold away, so only one thing asks for your attention.
      return done ? `<details class="card walk-step done" data-step="${i}"><summary>✓ ${inline(st.title || `Step ${i + 1}`)}</summary>${body}</details>`
        : `<div class="card walk-step current" data-step="${i}"><div class="walk-n">${stepNo(st)}</div>${st.title ? `<h3 class="walk-title">${inline(st.title)}</h3>` : ""}${body}</div>`;
    };
    box.innerHTML = `<div class="bar ok walk-bar"><i style="width:${Math.round((100 * pos) / total)}%"></i></div>
      ${shown.map(stepHtml).join("")}
      ${pos >= total ? `<div class="card remember" data-step="${total}"><p class="walk-label">Remember</p><ul>${l.remember.map((x) => `<li>${inline(x)}</li>`).join("")}</ul>
        <button type="button" class="btn ghost small" data-walkredo>Do the steps again</button></div>` : ""}`;
    if (pos >= total && $("#quiz")) $("#quiz").open = true;
    box.querySelectorAll("[data-unclip]").forEach((b) => b.addEventListener("click", () => { const c = b.closest(".walk-run").querySelector("code.clip"); if (c) c.classList.remove("clip"); b.remove(); }));
    if (scrollTo != null) { const el = box.querySelector(`[data-step="${scrollTo}"]`) || box.lastElementChild; el && el.scrollIntoView({ behavior: "smooth", block: "start" }); }
    box.querySelectorAll("[data-walkran]").forEach((b) => b.addEventListener("click", () => { const s = box.querySelector(`[data-see="${b.dataset.walkran}"]`); if (s) s.hidden = false; }));
    box.querySelectorAll("[data-peek]").forEach((b) => b.addEventListener("click", () => { box.querySelector(`[data-see="${b.dataset.peek}"]`).hidden = false; b.remove(); }));
    box.querySelectorAll("[data-ask]").forEach((a) => a.querySelectorAll("[data-pick]").forEach((b) => b.addEventListener("click", () => {
      const st = steps[+a.dataset.ask], ok = +b.dataset.pick === st.ask.answer, why = a.querySelector(".why");
      a.querySelectorAll("[data-pick]").forEach((x) => x.classList.remove("right", "wrong"));
      b.classList.add(ok ? "right" : "wrong");
      why.hidden = false; why.className = "why " + (ok ? "right" : "wrong");
      why.innerHTML = (ok ? "<b>Right.</b> " : "<b>Not quite.</b> ") + inline(st.ask.why);
      const nb = box.querySelector(`[data-next="${a.dataset.ask}"]`); if (nb && ok) nb.disabled = false;
    })));
    box.querySelectorAll("[data-next]").forEach((b) => b.addEventListener("click", () => walkNext(key, +b.dataset.next, b)));
    const redo = box.querySelector("[data-walkredo]");
    if (redo) redo.addEventListener("click", () => { S.progress.lessons[key].walk = 0; paintWalk(key, 0); });
  };
  const walkNext = async (key, i, btn, skip) => {
    const res = view.querySelector(`[data-wres="${i}"]`), st = find(key).l.walk[i];
    btn.disabled = true;
    if (st.checked && !skip) res.innerHTML = '<span class="spin"></span> checking…';
    try {
      const wasRead = !!lessonState(key).read;
      const r = await api("walk", { lesson: key, step: i, skip: !!skip });
      if (!r.ok) {
        res.innerHTML = `<span class="result bad">I don't see it yet. Did you press Enter in the terminal?</span> <button type="button" class="btn ghost small" data-skip>Skip this step</button>`;
        res.querySelector("[data-skip]").addEventListener("click", () => walkNext(key, i, btn, true));
        btn.disabled = false; btn.textContent = "Check again"; return;
      }
      await refresh();
      if (!S.progress.lessons[key]) S.progress.lessons[key] = { tasks: {} };
      S.progress.lessons[key].walk = r.pos;
      paintWalk(key, i + 1); paintSteps(key); paintFinish(key);
      if (!wasRead && lessonState(key).read) {
        const sp = view.querySelector(".steps span"); sp.className = "on"; sp.textContent = "✓ Steps";
        toast("Steps done");
      }
    } catch { res.innerHTML = '<span class="result bad">That didn\'t save. Try again.</span>'; btn.disabled = false; }
  };

  const taskCard = (key, t, s) => {
    const done = !!(s.tasks && s.tasks[t.id]);
    const hints = (t.hints || []).map((h) => { const cmd = h.replace(/\s{2,}\(.*\)$/, "").replace(/^(then[^:]*:|check:)\s*/i, "");
      const looksLikeCmd = /^[a-z~.$(]/.test(cmd) && !/^(then|or|quote|compare|use|look|run it|press)\b/i.test(cmd) && !/<[a-z ]+>/.test(cmd);
      return `<div class="hint" hidden><code>${esc(h)}</code>${looksLikeCmd ? `<button type="button" class="run" data-run="${esc(cmd)}" data-noenter="1" title="Type it into the terminal without pressing Enter">Type ▸</button>` : ""}</div>`; }).join("");
    return `<div class="card task ${done ? "done" : ""}" data-task="${t.id}">
      <h3><span class="st">${done ? "✓" : ""}</span>${esc(t.title)}</h3>
      <div class="prose" style="font-size:15.5px">${missionText(t.text)}</div>
      ${t.learn ? `<div class="learn"><p class="walk-label">New in this task</p><div class="prose" style="font-size:15.5px">${md(t.learn)}</div></div>` : ""}
      <div class="row"><button type="button" class="btn ${done ? "ghost" : ""}" data-check="${t.id}">${done ? "Check again" : "Check my work"}</button>
        ${t.hints && t.hints.length ? `<button type="button" class="btn ghost small" data-hint>Hint (${t.hints.length})</button>` : ""}
        <span class="result" data-res>${done ? '<span class="result ok">✓ Done</span>' : ""}</span></div>
      <div class="hints">${hints}</div></div>`;
  };

  const check = async (key, tid, btn, post) => {
    const card = btn.closest(".task"), res = card.querySelector("[data-res]");
    btn.disabled = true; res.innerHTML = '<span class="spin"></span> checking…';
    try {
      const r = post ? await post(tid) : await api("check", { lesson: key, task: tid });
      if (r.ok) {
        res.innerHTML = '<span class="result ok">✓ Done</span>';
        card.classList.add("done"); card.querySelector(".st").textContent = "✓"; btn.textContent = "Check again"; btn.classList.add("ghost");
      } else res.innerHTML = '<span class="result bad">Not yet. Look again, or take a hint.</span>';
      await refresh(); if (!post) { paintSteps(key); paintFinish(key); }
    } catch { res.innerHTML = '<span class="result bad">The check couldn\'t run. Try again in a moment.</span>'; }
    btn.disabled = false;
  };

  const paintSteps = (key) => {
    const x = find(key), s = lessonState(key), spans = view.querySelectorAll(".steps span");
    if (!spans.length) return;
    let i = 1;
    if (x.l.quiz.length) { const ok = !!(s.quiz && s.quiz.passed); spans[i].className = ok ? "on" : ""; spans[i].textContent = (ok ? "✓" : "2") + " Quiz"; i++; }
    const d = x.l.tasks.filter((t) => s.tasks && s.tasks[t.id]).length, all = d === x.l.tasks.length;
    spans[i].className = all ? "on" : ""; spans[i].textContent = `${all ? "✓ " : ""}${x.l.quiz.length ? "Extra" : "Tasks"} ${d}/${x.l.tasks.length}`;
  };
  const paintFinish = (key) => {
    const box = $("#finish"); if (!box) return;
    if (!isDone(key)) { box.innerHTML = ""; return; }
    const all = allLessons(), idx = all.findIndex((y) => y.key === key), nx = all[idx + 1];
    const modDone = !!(S.progress.modules_done || {})[all[idx].m.id];
    box.innerHTML = `<div class="done-banner"><h2>${modDone && (!nx || nx.m.id !== all[idx].m.id) ? `Module done: ${esc(all[idx].m.badge || all[idx].m.title)} ★` : "Mission complete ✓"}</h2>
      <p style="margin:0 0 6px">${esc((window.Career.mission(key) || { result: "" }).result)}</p>
      <p class="muted" style="margin:0 0 12px">${nx ? `Next mission: <b>${esc(window.Career.name(nx.key, nx.l.title))}</b>, ${window.Career.xpWord(nx.key)}${nx.m.id !== all[idx].m.id ? ` (starts ${esc(nx.m.title)})` : ""}` : "That was the last lesson in the course."}</p>
      ${nx ? `<a class="btn ok-btn" href="#/l/${nx.key}">Next mission →</a>` : `<a class="btn" href="#/">Back home</a>`}</div>`;
  };

  // ---------- review ----------
  const review = async (practice) => {
    setNav("review"); lessonPage(false);
    view.innerHTML = '<p class="muted"><span class="spin"></span> loading…</p>';
    const { questions } = await api(practice ? "review/practice" : "review");
    let i = 0, right = 0;
    const tabsHtml = `<div class="row" style="margin-bottom:16px"><a class="btn ${practice ? "ghost" : ""} small" href="#/review">Missed questions${S.stats.review_due ? ` (${S.stats.review_due})` : ""}</a><a class="btn ${practice ? "" : "ghost"} small" href="#/practice">Practice quiz</a></div>`;
    const head = `<p class="eyebrow">Review</p><h1 class="page-title">${practice ? "Practice quiz" : "Missed questions"}</h1>
      <p class="sub">${practice ? "Ten random questions from lessons you've finished." : "Questions you got wrong come back after 0, 1, 3 and 7 days until you get them right each time."}</p>${tabsHtml}`;
    if (!questions.length) {
      view.innerHTML = head + `<div class="card"><p style="margin:0">${practice ? "Finish a lesson first, then its questions show up here." : "Nothing to review right now. Nice."}</p></div>`;
      return;
    }
    const show = () => {
      if (i >= questions.length) {
        view.innerHTML = head + `<div class="card"><h2 style="margin-top:0">${right}/${questions.length} right</h2><p class="muted">${right === questions.length ? "Every one. They'll stay away for a while." : "The ones you missed will be back."}</p>
          <div class="row"><a class="btn" href="#/">Home</a><button class="btn ghost" id="again">Another round</button></div></div>`;
        $("#again").addEventListener("click", () => review(practice)); refresh(); return;
      }
      const q = questions[i];
      view.innerHTML = head + `<p class="muted" style="font-size:14px">${i + 1} of ${questions.length} · from <a href="#/l/${q.lesson}">${esc(q.lessonTitle)}</a> (${esc(q.module)})</p>
        <form class="card q" id="rq"><fieldset><legend>${inline(q.q)}</legend>${q.choices.map((c, ci) => `<label class="choice"><input type="radio" name="a" value="${ci}"><span>${inline(c)}</span></label>`).join("")}</fieldset>
        <div class="why" hidden></div><div class="row" style="margin-top:12px"><button class="btn" type="submit">Check</button></div></form>`;
      const f = $("#rq");
      f.addEventListener("submit", async (e) => {
        e.preventDefault();
        const btn = f.querySelector("button");
        if (btn.dataset.next) { i++; show(); return; }
        const c = f.querySelector("input:checked"); if (!c) { toast("Pick an answer"); return; }
        const r = await api("review-answer", { ref: q.ref, answer: +c.value });
        if (r.right) right++;
        f.querySelectorAll(".choice").forEach((el, ci) => { el.classList.toggle("right", ci === r.answer); el.classList.toggle("wrong", ci === +c.value && !r.right); });
        const why = f.querySelector(".why"); why.hidden = false; why.className = "why " + (r.right ? "right" : "wrong");
        why.innerHTML = (r.right ? "<b>Right.</b> " : "<b>Not quite.</b> ") + inline(r.why);
        btn.textContent = i + 1 < questions.length ? "Next →" : "Finish"; btn.dataset.next = "1";
      });
    };
    show();
  };

  // ---------- watch-alongs ----------
  const vidState = (id) => (S.progress.videos || {})[id] || { tasks: {} };
  const vidMinutes = (v) => v.links.reduce((a, l) => a + (l.minutes || 0), 0);
  const vidDone = (v) => { const s = vidState(v.id);
    return !!s.watched && (!v.quiz.length || !!(s.quiz && s.quiz.passed)) && v.tasks.every((t) => s.tasks && s.tasks[t.id]); };
  const vidPractice = (v) => ({ d: v.practice.filter(isDone).length, n: v.practice.length });
  const nextVideo = () => (COURSE.videos || []).find((v) => !vidDone(v)) || null;
  const hm = (min) => min >= 60 ? `${Math.floor(min / 60)} h ${min % 60} min` : `${min} min`;

  const videosPage = () => {
    setNav("videos"); lessonPage(false);
    const vids = COURSE.videos || [], nv = nextVideo();
    let section = null, n = 0;
    view.innerHTML = `<p class="eyebrow">Your plan</p><h1 class="page-title">Watch-alongs</h1>
      <p class="sub">The videos from your DevOps plan, in order. Watch one, mark it watched (that opens its practice lessons here), answer a quick check, then do the practice on your own setup.</p>
      <div class="card stat" style="margin-bottom:8px"><div class="n">${S.stats.videos_done}<span class="muted" style="font-size:16px"> / ${vids.length}</span></div><div class="l">videos done · ${hm(vids.reduce((a, v) => a + vidMinutes(v), 0))} of watching in all</div>
        <div class="bar ok"><i style="width:${vids.length ? Math.round((100 * S.stats.videos_done) / vids.length) : 0}%"></i></div></div>
      ${vids.map((v) => {
        const s = vidState(v.id), pr = vidPractice(v), done = vidDone(v);
        const head = v.section !== section ? `<h2>${esc((section = v.section))}</h2>` : "";
        n++;
        return head + `<a class="card mod vid ${done ? "done" : ""} ${nv && nv.id === v.id ? "next" : ""}" href="#/v/${v.id}">
          <span class="num">${done ? "✓" : n}</span>
          <span><b>${esc(v.title)}</b><small>${esc(v.links.map((l) => l.channel).filter((c, i, a) => a.indexOf(c) === i).join(", "))} · ${hm(vidMinutes(v))}</small>
            <span class="vsteps"><i class="${s.watched ? "on" : ""}">${s.watched ? "✓ " : ""}Watched</i>${v.quiz.length ? `<i class="${s.quiz && s.quiz.passed ? "on" : ""}">${s.quiz && s.quiz.passed ? "✓ " : ""}Check</i>` : ""}<i class="${pr.n && pr.d === pr.n ? "on" : ""}">Practice ${pr.d}/${pr.n}</i>${v.tasks.length ? `<i class="${v.tasks.every((t) => s.tasks && s.tasks[t.id]) ? "on" : ""}">Tasks ${v.tasks.filter((t) => s.tasks && s.tasks[t.id]).length}/${v.tasks.length}</i>` : ""}</span></span>
          <span class="muted">→</span></a>`;
      }).join("")}`;
  };

  const videoPage = (id) => {
    const vids = COURSE.videos || [], vi = vids.findIndex((v) => v.id === id), v = vids[vi];
    if (!v) return notFound();
    setNav("videos");
    const s = vidState(id), quizPassed = !!(s.quiz && s.quiz.passed), hasTasks = v.tasks.length > 0;
    lessonPage(hasTasks);
    if (hasTasks) { showTab("lesson"); setTerm(v.tasks[0].lab); }
    const prev = vids[vi - 1], next = vids[vi + 1];
    view.innerHTML = `<div class="crumbs"><a href="#/videos">Watch-alongs</a><span>/</span><span>${esc(v.section)}</span></div>
      <h1 class="page-title">${esc(v.title)}</h1>
      <div class="steps"><span class="${s.watched ? "on" : ""}">${s.watched ? "✓" : "1"} Watch</span>${v.quiz.length ? `<span class="${quizPassed ? "on" : ""}">${quizPassed ? "✓" : "2"} Check</span>` : ""}<span>${vidPractice(v).d}/${vidPractice(v).n} Practice</span></div>

      <section class="section"><div class="sources vlinks">${v.links.map((l) => `<a class="card" href="${esc(l.url)}" target="_blank" rel="noopener"><span><b>${esc(l.title)}</b><small>${esc(l.channel)} · ${hm(l.minutes || 0)} · Watch on YouTube</small></span><span>↗</span></a>`).join("")}</div></section>

      <section class="section"><h2>What it covers</h2><div class="chips">${(v.covers || []).map((c) => `<span class="chip">${esc(c)}</span>`).join("")}</div></section>

      <section class="section"><h2>Listen for</h2><article class="prose">${md(v.listen)}</article></section>

      <div class="section"><label class="switch"><input type="checkbox" id="watched" ${s.watched ? "checked" : ""}> I've watched it${v.practice.length ? " (opens its practice lessons)" : ""}</label></div>

      ${v.quiz.length ? `<section class="section" id="quiz"><h2>Check yourself</h2><p class="muted" style="margin-top:-6px">Quick questions on the ideas, tied to your own setup.</p>
        <form id="quizform">${v.quiz.map((q, qi) => `<div class="card q" data-q="${qi}"><fieldset><legend>${qi + 1}. ${inline(q.q)}</legend>
          ${q.choices.map((c, ci) => `<label class="choice"><input type="radio" name="q${qi}" value="${ci}"><span>${inline(c)}</span></label>`).join("")}
          </fieldset><div class="why" hidden></div></div>`).join("")}
          <div class="row"><button class="btn" type="submit">Check answers</button><span class="result" id="quizres">${quizPassed ? `<span class="result ok">✓ Passed</span>` : ""}</span></div></form></section>` : ""}

      ${v.practice.length ? `<section class="section"><h2>Practice in the course</h2><p class="muted" style="margin-top:-6px">${s.watched ? "Open now. Each one ends with checked tasks on your real cluster." : "These open when you mark the video watched."}</p>
        <div class="lessons">${v.practice.map((k) => { const x = find(k); if (!x) return ""; const done = isDone(k), open = isOpen(k);
          return `<a class="card lesson-row ${done ? "done" : ""} ${open ? "" : "locked"}" href="#/l/${k}"><span class="st">${done ? "✓" : open ? "" : "🔒"}</span>
            <span><b>${esc(x.l.title)}</b><br><small>${esc(x.m.title)} · ${x.l.walk.at(-1).groups} small steps</small></span><span class="muted">→</span></a>`; }).join("")}</div></section>` : ""}

      ${hasTasks ? `<section class="section" id="tasks"><h2>Practice from your plan</h2>
        <p class="muted" style="margin-top:-6px">Do it in the terminal${isPhone() ? " (the Terminal tab below)" : " on the right"}, then press Check.</p>
        ${v.tasks.map((t) => taskCard("video:" + id, t, s)).join("")}</section>` : ""}

      <div class="row section" style="justify-content:space-between">
        ${prev ? `<a class="btn ghost" href="#/v/${prev.id}">← ${esc(prev.title)}</a>` : "<span></span>"}
        ${next ? `<a class="btn ghost" href="#/v/${next.id}">${esc(next.title)} →</a>` : ""}</div>`;
    window.scrollTo(0, 0);

    $("#watched").addEventListener("change", async (e) => {
      await api("video-watched", { id, on: e.target.checked }); await refresh();
      toast(e.target.checked ? (v.practice.length ? "Marked watched: practice lessons are open" : "Marked watched") : "Unmarked");
      videoPage(id);
    });
    const qf = $("#quizform");
    if (qf) {
      qf.addEventListener("submit", async (e) => {
        e.preventDefault();
        const answers = v.quiz.map((_, qi) => { const c = qf.querySelector(`input[name="q${qi}"]:checked`); return c ? +c.value : null; });
        if (answers.includes(null)) { toast("Answer every question first"); return; }
        const r = await api("video-quiz", { id, answers });
        r.results.forEach((res, qi) => {
          const box = qf.querySelector(`[data-q="${qi}"]`), why = box.querySelector(".why");
          box.querySelectorAll(".choice").forEach((c, ci) => { c.classList.toggle("right", ci === res.answer); c.classList.toggle("wrong", ci === answers[qi] && !res.right); });
          why.hidden = false; why.className = "why " + (res.right ? "right" : "wrong");
          why.innerHTML = (res.right ? "<b>Right.</b> " : "<b>Not quite.</b> ") + inline(res.why);
        });
        $("#quizres").innerHTML = r.passed ? `<span class="result ok">✓ ${r.score}/${r.of}: passed!</span>` : `<span class="result bad">${r.score} of ${r.of}. Read why, then try again.</span>`;
        await refresh();
        const st = view.querySelectorAll(".steps span")[1];
        if (st && r.passed) { st.className = "on"; st.textContent = "✓ Check"; toast("Check passed"); }
      });
      qf.addEventListener("change", () => qf.querySelectorAll(".choice").forEach((c) => c.classList.remove("right", "wrong")));
    }
    view.querySelectorAll("[data-check]").forEach((b) => b.addEventListener("click", () =>
      check("video:" + id, b.dataset.check, b, (tid) => api("video-check", { id, task: tid }))));
    view.querySelectorAll("[data-hint]").forEach((b) => b.addEventListener("click", () => {
      const box = b.closest(".task").querySelector(".hints"), hidden = box.querySelectorAll(".hint[hidden]");
      if (hidden.length) hidden[0].hidden = false;
      if (hidden.length <= 1) b.remove(); else b.textContent = `Another hint (${hidden.length - 1} more)`;
    }));
  };


  // ---------- the Roadmap: stages in order, the modules for each, and homelab milestones ----------
  const stageInfo = (st) => {
    const mods = st.modules.map((id) => COURSE.modules.find((m) => m.id === id)).filter(Boolean);
    const keys = mods.flatMap((m) => m.lessons.map((l) => `${m.id}/${l.id}`));
    const ld = keys.filter(isDone).length, mt = S.progress.milestones || {};
    const md_ = st.milestones.filter((x) => mt[x.id]).length;
    const total = keys.length + st.milestones.length, done = ld + md_;
    const next = allLessons().find((x) => keys.includes(x.key) && !isDone(x.key) && isOpen(x.key)) || null;
    const nextMs = st.milestones.find((x) => !mt[x.id]) || null;
    return { mods, keys, ld, md: md_, total, done, pct: total ? Math.round((100 * done) / total) : 0, complete: total > 0 && done === total, next, nextMs };
  };
  const currentStage = () => {
    const rm = COURSE.roadmap || [];
    const i = rm.findIndex((st) => !stageInfo(st).complete);
    return i < 0 ? null : { st: rm[i], i, info: stageInfo(rm[i]) };
  };

  const roadmapPage = (openId) => {
    setNav("roadmap"); lessonPage(false);
    const rm = COURSE.roadmap || [], cur = currentStage(), mt = S.progress.milestones || {};
    const all = rm.map(stageInfo), tot = all.reduce((a, x) => a + x.total, 0), dn = all.reduce((a, x) => a + x.done, 0);
    const open = openId || (cur ? cur.st.id : null);
    view.innerHTML = `<p class="eyebrow">Optional homelab list</p>
      <h1 class="page-title">${cur ? `Part ${cur.i + 1} of ${rm.length}: ${esc(cur.st.title)}` : "You've walked the whole roadmap. 🎉"}</h1>
      <p class="sub">Things to do on your own Pis and mini PC, with the short lessons that go with them. This was the plan before the 6 stages. Use it for ideas. <a href="#/program">The plan</a> is what counts now.</p>
      ${cur ? `<div class="continue">
        <span class="eyebrow">You are here · ${esc(cur.st.weeks || "")}</span>
        <h2>${esc(cur.st.goal)}</h2>
        <span class="muted">${cur.info.ld}/${cur.info.keys.length} lessons · ${cur.info.md}/${cur.st.milestones.length} homelab projects</span>
        <div class="bar ok"><i style="width:${cur.info.pct}%"></i></div>
        <div class="row" style="margin-top:8px">
          ${cur.info.next ? `<a class="btn" href="#/l/${cur.info.next.key}">Next lesson: ${esc(cur.info.next.l.title)} →</a>` : ""}
          ${!cur.info.next && cur.info.nextMs ? `<a class="btn" href="#/roadmap/${cur.st.id}">Next project: ${esc(cur.info.nextMs.text.slice(0, 48))}${cur.info.nextMs.text.length > 48 ? "…" : ""} ↓</a>` : ""}
        </div></div>` : ""}
      <div class="card stat" style="margin-top:12px"><div class="n">${dn}<span class="muted" style="font-size:16px"> / ${tot}</span></div><div class="l">steps done on the whole roadmap (lessons + projects)</div><div class="bar ok"><i style="width:${tot ? Math.round((100 * dn) / tot) : 0}%"></i></div></div>
      <ol class="road">${rm.map((st, i) => { const x = all[i], here = cur && cur.st.id === st.id;
        return `<li class="stage ${x.complete ? "done" : ""} ${here ? "here" : ""}" id="stage-${st.id}">
        <details ${open === st.id ? "open" : ""} data-stage="${st.id}">
          <summary><span class="num">${x.complete ? "✓" : i + 1}</span>
            <span class="st-head"><b>${esc(st.title)}</b><small>${esc(st.weeks || "")}${here ? " · you are here" : ""} · ${x.done}/${x.total}</small><div class="bar ok"><i style="width:${x.pct}%"></i></div></span></summary>
          <div class="stage-body">
            <p><b>Goal:</b> ${inline(st.goal)}</p>
            ${st.why ? `<div class="prose">${md(st.why)}</div>` : ""}
            <h3>1. Learn</h3>
            <div class="mods">${x.mods.map((m) => { const p = modPct(m), op = isOpen(`${m.id}/${m.lessons[0].id}`);
              return `<a class="card mod ${p.d === p.n ? "done" : ""} ${op ? "" : "locked"}" href="#/m/${m.id}"><span class="num">${p.d === p.n ? "✓" : op ? COURSE.modules.indexOf(m) + 1 : "🔒"}</span>
                <span><b>${esc(m.title)}</b><small>${p.d}/${p.n} lessons · ${esc(m.summary || "")}</small><div class="bar ok"><i style="width:${p.pct}%"></i></div></span><span class="pct">${p.pct}%</span></a>`; }).join("")}</div>
            <h3>2. Build it on your homelab</h3>
            <p class="muted small">Real projects on your Pis and mini PC. Nothing can check these for you, so tick them when they're really done. +20 XP each.</p>
            <ul class="miles">${st.milestones.map((ms) => `<li><label class="mile ${mt[ms.id] ? "on" : ""}"><input type="checkbox" data-ms="${esc(ms.id)}" ${mt[ms.id] ? "checked" : ""}>
              <span>${inline(ms.text)}${ms.how ? `<small>${inline(ms.how)}</small>` : ""}</span></label></li>`).join("")}</ul>
            <h3>3. Ready to move on when you can…</h3>
            <ul class="ready">${st.ready.map((r) => `<li>${inline(r)}</li>`).join("")}</ul>
            <p class="muted small">If you can do all of these without notes, go to the next stage, even if some lessons are left. If not, the Review tab and the Feed help it stick.</p>
          </div></details></li>`; }).join("")}</ol>`;
    view.querySelectorAll("[data-ms]").forEach((cb) => cb.addEventListener("change", async () => {
      const keepOpen = cb.closest("details").dataset.stage, y = window.scrollY;
      try {
        await api("milestone", { id: cb.dataset.ms, on: cb.checked });
        await refresh();
        toast(cb.checked ? "Project done" : "Unticked");
      } catch (e) { cb.checked = !cb.checked; toast("Couldn't save that. Try again?"); }
      roadmapPage(keepOpen); window.scrollTo(0, y);
    }));
    if (openId) { const el = document.getElementById("stage-" + openId); if (el) setTimeout(() => el.scrollIntoView({ block: "start" }), 0); }
  };

  // ---------- the time-boxed event (event.yaml): #/event ----------
  const localDay = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const niceDay = (s) => new Date(s + "T12:00:00").toLocaleDateString(undefined, { month: "short", day: "numeric" });
  const sprintState = () => S.progress.sprint || { done: {}, remind: true };
  const sprintInfo = () => {
    const ev = COURSE.event, done = sprintState().done, qs = ev.tracks.flatMap((t) => t.quests.map((q) => ({ ...q, track: t })));
    const today = localDay(), n = qs.filter((q) => done[q.id]).length;
    const due = qs.filter((q) => !done[q.id] && q.day <= today);
    const next = due[0] || qs.find((q) => !done[q.id]) || null;
    return { ev, qs, done, today, n, total: qs.length, due, next, live: today >= ev.start && today <= ev.end };
  };
  const lessonTitle = (key) => { const [mid, lid] = key.split("/"); const m = COURSE.modules.find((x) => x.id === mid); const l = m && m.lessons.find((x) => x.id === lid); return l ? l.title : key; };
  const eventPage = (openTrack) => {
    setNav("event"); lessonPage(false);
    const x = sprintInfo(), ev = x.ev, sp = sprintState();
    const daysLeft = Math.max(0, Math.round((new Date(ev.end + "T23:59:59") - new Date()) / 86400000));
    const curTrack = openTrack || (x.next ? x.next.track.id : null);
    const quest = (q) => {
      const d = !!x.done[q.id], early = q.day > x.today;
      return `<div class="card quest ${d ? "done" : ""}" id="q-${esc(q.id)}" data-lab="${esc(q.lab || "")}" style="margin-top:10px">
        <div class="row" style="justify-content:space-between;align-items:baseline;gap:8px">
          <b>${d ? "✓ " : ""}${inline(q.title)}</b>
          <small class="muted">${q.kind === "project" ? "Project" : "Learn"} · ${early ? "from " : ""}${niceDay(q.day)}${q.lab ? ` · ${esc(LAB_NAMES[q.lab] || q.lab)} lab` : ""}</small></div>
        ${q.text ? `<div class="prose" style="margin-top:8px">${md(q.text)}</div>` : ""}
        ${q.lessons.length ? `<p class="muted small" style="margin:8px 0 4px">Lessons in this course:</p><ul class="ready">${q.lessons.map((k) => `<li><a href="#/l/${esc(k)}">${isDone(k) ? "✓ " : ""}${esc(lessonTitle(k))}</a></li>`).join("")}</ul>` : ""}
        ${q.links.length ? `<p class="muted small" style="margin:10px 0 4px">Watch:</p><ul class="ready">${q.links.map((l) => `<li><a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.title)} ↗</a></li>`).join("")}</ul>` : ""}
        ${q.hints.length ? `<details style="margin-top:8px"><summary class="muted">Hints</summary><ul>${q.hints.map((h) => `<li>${inline(h)}</li>`).join("")}</ul></details>` : ""}
        <div class="row" style="margin-top:10px;gap:8px">
          ${q.checked ? `${q.lab ? `<button type="button" class="btn ghost small" data-qterm="${esc(q.lab)}">Open the ${esc(LAB_NAMES[q.lab] || q.lab)} terminal</button>` : ""}
            <button type="button" class="btn small" data-qcheck="${esc(q.id)}">${d ? "Check again" : "Check my work"}</button>`
            : `<label class="mile ${d ? "on" : ""}" style="flex:1"><input type="checkbox" data-qtick="${esc(q.id)}" ${d ? "checked" : ""}><span>${q.kind === "project" ? "I've done this" : "I've done this one"}</span></label>`}
        </div><pre class="qout" hidden style="white-space:pre-wrap;margin-top:8px"></pre></div>`;
    };
    view.innerHTML = `<p class="eyebrow">Event · ${niceDay(ev.start)} – ${niceDay(ev.end)}</p>
      <h1 class="page-title">${esc(ev.title)}</h1>
      <p class="sub">${esc(ev.subtitle || "")}</p>
      ${x.next ? `<a class="continue" href="#/event/${esc(x.next.track.id)}" data-jump="${esc(x.next.id)}" style="text-decoration:none;color:inherit">
        <span class="eyebrow">${x.next.day <= x.today ? "Today's quest" : "Next quest · " + niceDay(x.next.day)} · ${esc(x.next.track.title)}</span>
        <h2>${inline(x.next.title)}</h2>
        <span class="muted">${x.n}/${x.total} quests done · ${x.live ? `${daysLeft} day${daysLeft === 1 ? "" : "s"} left` : x.today < ev.start ? `starts ${niceDay(ev.start)}` : "the event is over, but every quest stays open"}${x.due.length > 1 ? ` · ${x.due.length} waiting` : ""}</span>
        <div class="bar ok"><i style="width:${Math.round((100 * x.n) / x.total)}%"></i></div></a>`
        : `<div class="continue"><h2>Every quest is done. 🎉</h2><span class="muted">${x.total}/${x.total}. That's a real portfolio project, start to finish.</span></div>`}
      <div class="prose" style="margin-top:16px">${md(ev.intro || "")}</div>
      <ol class="road">${ev.tracks.map((t, i) => { const d = t.quests.filter((q) => x.done[q.id]).length, all = d === t.quests.length;
        return `<li class="stage ${all ? "done" : ""} ${curTrack === t.id ? "here" : ""}"><details ${curTrack === t.id ? "open" : ""} data-track="${esc(t.id)}">
          <summary><span class="num">${all ? "✓" : i + 1}</span><span class="st-head"><b>${esc(t.title)}</b><small>${esc(t.when || "")} · ${d}/${t.quests.length}</small>
            <div class="bar ok"><i style="width:${Math.round((100 * d) / t.quests.length)}%"></i></div></span></summary>
          <div class="stage-body">${t.why ? `<p class="muted" style="margin-top:12px">${inline(t.why)}</p>` : ""}${t.quests.map(quest).join("")}</div></details></li>`; }).join("")}</ol>
      <div class="card" style="margin-top:18px"><label class="mile ${sp.remind !== false ? "on" : ""}"><input type="checkbox" id="remind" ${sp.remind !== false ? "checked" : ""}>
        <span>Discord reminder<small>If you haven't opened the course by ${esc(ev.remind_at || "7pm")}, a message with today's quest goes to your Discord.</small></span></label></div>`;
    const redraw = (track, id) => { const y = window.scrollY; eventPage(track); window.scrollTo(0, y); if (id) { const el = document.getElementById("q-" + id); if (el && !el.getBoundingClientRect().height) el.scrollIntoView(); } };
    // A Run button in a quest types into that quest's lab (the page-wide handler then sends the command).
    view.querySelectorAll(".quest [data-run]").forEach((b) => b.addEventListener("click", () => { const lab = b.closest(".quest").dataset.lab; if (lab) { setTerm(lab); lessonPage(true); } }));
    view.querySelectorAll("[data-qterm]").forEach((b) => b.addEventListener("click", () => { setTerm(b.dataset.qterm); lessonPage(true); showTab("term"); }));
    view.querySelectorAll("[data-qtick]").forEach((cb) => cb.addEventListener("change", async () => {
      const id = cb.dataset.qtick, track = cb.closest("details").dataset.track;
      try { const r = await api("sprint", { id, on: cb.checked }); await refresh(); toast(cb.checked ? "Quest done" : "Unticked"); }
      catch (e) { cb.checked = !cb.checked; toast("Couldn't save that. Try again?"); }
      redraw(track, id);
    }));
    view.querySelectorAll("[data-qcheck]").forEach((b) => b.addEventListener("click", async () => {
      const id = b.dataset.qcheck, card = b.closest(".quest"), out = card.querySelector(".qout"), track = b.closest("details").dataset.track;
      b.disabled = true; b.textContent = "Checking…";
      try {
        const r = await api("sprint", { id });
        if (r.ok) { await refresh(); toast(r.xp ? "Project passed" : "Still passing ✓"); redraw(track, id); return; }
        out.hidden = false; out.textContent = "Not yet. The check didn't pass" + (r.out ? ":\n" + r.out : ". Read the task again, and the hints.");
      } catch (e) { toast("Couldn't run the check. Try again?"); }
      b.disabled = false; b.textContent = "Check my work";
    }));
    const rm = $("#remind");
    rm.addEventListener("change", async () => {
      try { await api("sprint-settings", { remind: rm.checked }); await refresh(); toast(rm.checked ? "Reminders on" : "Reminders off"); }
      catch (e) { rm.checked = !rm.checked; toast("Couldn't save that. Try again?"); }
    });
  };

  const notFound = () => { lessonPage(false); view.innerHTML = `<h1 class="page-title">Not found</h1><p><a href="#/">Home</a></p>`; };

  const route = async () => {
    const h = location.hash.replace(/^#\/?/, "");
    if (!/^(feed|saved)/.test(h)) { window.Feed.leave(); }
    window.Play.stop();
    window.Reps.stop();
    window.Academy.stop();
    window.Feed.closeSheet();
    try {
      if (!h) home();
      else if (window.Career.is(h)) window.Career.route(h);
      else if (window.Academy.is(h)) await window.Academy.route(h);
      else if (h === "feed" || h.startsWith("feed/")) await window.Feed.feed(decodeURIComponent(h.slice(5)) || null);
      else if (h === "saved") window.Feed.saved();
      else if (h.startsWith("saved/")) { const [f, id] = h.slice(6).split("/"); window.Feed.saved(decodeURIComponent(f), id === undefined ? undefined : decodeURIComponent(id)); }
      else if (h === "reps" || h.startsWith("reps/")) await window.Reps.page(decodeURIComponent(h.slice(5)) || null);
      else if (h === "map" || h === "topics") window.Play.topics();
      else if (h.startsWith("t/")) window.Play.hub(decodeURIComponent(h.slice(2)));
      else if (h === "challenges" || h.startsWith("challenges/")) window.Play.board(h.slice(11) || null);
      else if (h.startsWith("c/")) await window.Play.challenge(decodeURIComponent(h.slice(2)));
      else if (h.startsWith("boss/")) window.Play.bossPage(decodeURIComponent(h.slice(5)));
      else if (h === "event" && COURSE.event) eventPage();
      else if (h.startsWith("event/") && COURSE.event) eventPage(decodeURIComponent(h.slice(6)));
      else if (h === "labs") labsPage();
      else if (h === "menu") menuPage();
      else if (h === "certs") window.Play.certs();
      else if (h === "roadmap") roadmapPage();
      else if (h.startsWith("roadmap/")) roadmapPage(decodeURIComponent(h.slice(8)));
      else if (h === "videos") videosPage();
      else if (h.startsWith("v/")) videoPage(decodeURIComponent(h.slice(2)));
      else if (h === "review") await review(false);
      else if (h === "practice") await review(true);
      else if (h.startsWith("m/")) window.Play.hub(decodeURIComponent(h.slice(2)));
      else if (h.startsWith("l/")) await lesson(decodeURIComponent(h.slice(2)));
      else notFound();
    } catch (e) { console.error(e); view.innerHTML = `<div class="card"><p>Something went wrong loading this page. <a href="">Reload</a></p></div>`; }
    if (!h.startsWith("l/") && !h.startsWith("c/")) window.scrollTo(0, 0);
    if (/^(feed|saved\/[^/]+\/)/.test(h)) { const r = document.getElementById("reel"); if (r) r.focus({ preventScroll: true }); }
  };

  window.addEventListener("hashchange", async () => { await refresh().catch(() => {}); if (updated) return location.reload(); route(); });   // a tab from before an update: take the new pages
  wide.addEventListener("change", () => { if (!isPhone()) showTab("lesson"); });

  (async () => {
    try {
      [COURSE] = await Promise.all([api("course"), refresh()]);
      window.Feed.mount({ api, refresh, toast, esc, inline, md, setNav, lessonPage, view, state: () => S, course: () => COURSE });
      window.Play.mount({ api, refresh, toast, esc, inline, md, setNav, lessonPage, view, state: () => S, course: () => COURSE,
        setTerm, showTab, isPhone, notFound, labName: (lab) => LAB_NAMES[lab] || lab });
      window.Reps.mount({ api, refresh, toast, esc, inline, md, setNav, lessonPage, view, notFound, state: () => S, course: () => COURSE });
      window.Career.mount({ api, why, refresh, toast, esc, inline, md, setNav, lessonPage, view, notFound, isPhone, describe, state: () => S, course: () => COURSE });
      window.Academy.mount({ api, why, refresh, toast, esc, inline, md, setNav, lessonPage, view, notFound, setTerm, showTab, isPhone, state: () => S, course: () => COURSE });
      if (COURSE.problems && COURSE.problems.length) console.warn("course problems:", COURSE.problems);
      route(); window.Career.changed(null);
    } catch (e) {
      view.innerHTML = `<div class="card"><p>Couldn't load the course. Is the server up? <a href="">Try again</a></p></div>`;
    }
  })();
})();
