/* DevOps Path: topic hubs, break/fix challenges and boss levels. Mounted by app.js (window.Play.mount),
   which hands over its helpers. Pages: #/topics, #/t/<topic>, #/challenges, #/c/<challenge>, #/boss/<topic>. */
(() => {
  "use strict";
  let D = null, tick = null;
  const $ = (s, el = document) => el.querySelector(s);
  const C = () => D.course(), S = () => D.state();
  const LEVELS = { 1: "Easy", 2: "Medium", 3: "Hard" };
  const KIND = { practice: "Practice", read: "Read", watch: "Watch", tool: "Tool" };
  const MEDAL = { gold: "Gold", silver: "Silver", bronze: "Bronze" };

  const mmss = (s) => { s = Math.max(0, Math.floor(s)); const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
    return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(r).padStart(2, "0"); };
  const stop = () => { if (tick) { clearInterval(tick); tick = null; } };
  const chState = (id) => (S().progress.challenges || {})[id] || {};
  const mod = (id) => C().modules.find((m) => m.id === id);
  const modIndex = (id) => C().modules.findIndex((m) => m.id === id);
  const lessonsOf = (m) => m.lessons.map((l) => ({ l, key: `${m.id}/${l.id}` }));
  const done = (key) => !!(S().progress.lessons[key] || {}).done;
  const lessonName = (k) => { const m = mod(k.split("/")[0]), l = lessonsOf(m).find((x) => x.key === k); return `${m.title}: ${l ? l.l.title : k}`; };
  const challengesOf = (mid) => (C().challenges || []).filter((c) => c.module === mid);
  const boss = (mid) => (S().stats.bosses || {})[mid] || {};
  const medalOf = (id) => (S().stats.medals || {})[id] || null;
  const medalChip = (m) => m ? `<span class="medal ${m}">${MEDAL[m]}</span>` : "";
  const levelDots = (n) => `<span class="lvl" title="${LEVELS[n]}">${[1, 2, 3].map((i) => `<i class="${i <= n ? "on" : ""}"></i>`).join("")}</span>`;
  const feedOf = (mid) => ((S().stats.feed_levels || {})[mid]) || { learned: 0, total: 0 };
  const looksLikeCmd = (h) => /^[a-z~.$(:]/.test(h) && !/^(then|or|quote|compare|use|look|run it|press|read|make|change|each|your|the|a|in|with|for|same|take|write|plain|postmortem|error|exec|ports|tags|on:)\b/i.test(h) && !/<[a-z ]+>/.test(h);
  const hintHtml = (h) => { const cmd = h.replace(/\s{2,}\(.*\)$/, "");
    return `<code>${D.esc(h)}</code>${looksLikeCmd(cmd) ? `<button type="button" class="run" data-run="${D.esc(cmd)}" data-noenter="1" title="Type it into the terminal without pressing Enter">Type ▸</button>` : ""}`; };

  // A row of every topic, so jumping between them is one tap from anywhere in a hub.
  const topicStrip = (cur) => `<nav class="tstrip" aria-label="Topics">${ordered().map((m, i) => {
    const b = boss(m.id), all = lessonsOf(m), d = all.filter((x) => done(x.key)).length;
    return `<a href="#/t/${m.id}" class="${m.id === cur ? "on" : ""} ${b.beaten ? "beaten" : ""}" ${m.id === cur ? 'aria-current="page"' : ""}>
      <span class="ti">${b.beaten ? "★" : i + 1}</span>${D.esc(m.title.replace(/^Capstone: .*/, "Capstone"))}<small>${d}/${all.length}</small></a>`; }).join("")}</nav>`;

  /* The path code takes to production. Topics are grouped by the step they belong to, and each step
     names the hands-on labs that go with it. A topic not listed here lands in "More". */
  const STAGES = [
    { title: "Foundations", say: "The computer, the shell and the network that everything else runs on.", mods: ["start", "devops", "linux", "bash", "python", "net"], labs: ["linux", "bash", "python", "net"] },
    { title: "Code", say: "Work on code with other people: commits, branches, pull requests.", mods: ["git"], labs: ["git"] },
    { title: "Build", say: "Package the app into an image that runs the same on every machine, and give it a database.", mods: ["docker", "containers", "sql"], labs: ["docker", "containers", "sql"] },
    { title: "Test & ship", say: "Pipelines that test every change and ship it safely, with secrets kept secret.", mods: ["ci", "security"], labs: ["ci", "security"] },
    { title: "Run", say: "Run it on clusters and in the cloud, with the setup written as code.", mods: ["k8s", "cloud", "iac"], labs: ["k8s", "iac"] },
    { title: "Keep it running", say: "Watch it, get alerted, recover from failure, and learn from it.", mods: ["observe", "sre", "backups"], labs: ["backups"] },
    { title: "Build it yourself", say: "One app, from an empty Dockerfile to an alert on your phone. Goals, no recipe.", mods: ["projects"], labs: [] },
    { title: "Capstone", say: "All of it, on your real cluster.", mods: ["capstone"], labs: [] },
  ];
  const stages = () => {
    const known = new Set(STAGES.flatMap((s) => s.mods));
    const extra = C().modules.filter((m) => !known.has(m.id)).map((m) => m.id);
    return STAGES.concat(extra.length ? [{ title: "More", say: "", mods: extra, labs: [] }] : [])
      .map((s) => ({ ...s, ms: s.mods.map(mod).filter(Boolean) })).filter((s) => s.ms.length);
  };
  const ordered = () => stages().flatMap((s) => s.ms);   // topics numbered along the path
  const labLinks = (labs) => {
    const gyms = C().gyms || [];
    const l = labs.map((id) => gyms.find((g) => g.lab === id)).filter(Boolean);
    return l.length ? `<span class="stage-labs">Practice: ${l.map((g) => `<a href="/gym/${g.lab}">${D.esc(g.title)} lab</a>`).join(" · ")}</span>` : "";
  };
  // Home: one row per step of the path, with progress, linking to the next unfinished topic.
  const stagesList = () => `<div class="stages">${stages().map((s, i) => {
    const all = s.ms.flatMap(lessonsOf), d = all.filter((x) => done(x.key)).length;
    const next = s.ms.find((m) => lessonsOf(m).some((x) => !done(x.key))) || s.ms[0];
    return `<a class="card stage-row ${all.length && d === all.length ? "done" : ""}" href="#/t/${next.id}">
      <span class="tnum">${all.length && d === all.length ? "✓" : i + 1}</span>
      <span class="tbody"><b>${D.esc(s.title)}</b><small class="muted">${s.ms.map((m) => D.esc(m.title)).join(" · ")}</small>
        <div class="bar ok"><i style="width:${all.length ? Math.round((100 * d) / all.length) : 0}%"></i></div></span>
      <span class="pct">${d}/${all.length}</span></a>`; }).join("")}</div>`;

  // ---------- #/topics: every topic opens in place, so a lesson is one tap away ----------
  const topicList = () => { let n = 0; return stages().map((s) => `<h3 class="astage">${D.esc(s.title)}</h3>${s.ms.map((m) => {
    const all = lessonsOf(m), d = all.filter((x) => done(x.key)).length;
    return `<details class="amod"><summary><span class="mono muted">${++n}</span><b>${D.esc(m.title)}</b><span class="${all.length && d === all.length ? "ayes" : "muted"}">${d} of ${all.length} done</span></summary>
      <ul class="alessons">${all.map(({ l, key }) => { const p = S().progress.lessons[key], ok = done(key);
        return `<li><a href="#/l/${key}"><span><b>${D.esc(l.title)}</b><small class="muted">${l.walk.at(-1).groups} small steps</small></span><span class="${ok ? "ayes" : "muted"}">${ok ? "Done" : p && (p.walk || p.read) ? "Started" : "Not started"}</span></a></li>`; }).join("")}
      <li><a href="#/t/${m.id}"><span><b>Practice for this topic</b><small class="muted">The lab, broken things to fix, and the boss level</small></span><span class="muted">Open</span></a></li></ul></details>`; }).join("")}`).join(""); };
  const topics = () => { location.replace("#/courses"); };

  const rankCard = (st) => {
    const nx = st.next_rank;
    return `<div class="card rank"><div><span class="eyebrow">Your rank</span><div class="rank-title">${D.esc(st.rank)}</div>
      <small class="muted">${st.bosses_beaten}/${st.bosses_total} bosses beaten${nx ? ` · ${nx.need - st.bosses_beaten} more to <b>${D.esc(nx.title)}</b>` : " · top rank"}</small></div>
      <div class="rank-nums"><span><b>${st.challenges_solved}</b>/${st.challenges_total}<small>incidents fixed</small></span><span><b>${st.golds}</b><small>under par</small></span></div>
      <ol class="ladder">${C().ranks.map(([need, name]) => `<li class="${st.bosses_beaten >= need ? "on" : ""}" title="${need} bosses">${D.esc(name)}</li>`).join("")}</ol></div>`;
  };

  // ---------- #/t/<topic> ----------
  const hub = (mid) => {
    stop();
    const m = mod(mid), mi = modIndex(mid);
    if (!m) return D.notFound();
    D.setNav("courses"); D.lessonPage(false);
    const all = lessonsOf(m), d = all.filter((x) => done(x.key)).length, next = all.find((x) => !done(x.key));
    const f = feedOf(mid), b = boss(mid), chs = challengesOf(mid), normal = chs.filter((c) => !c.boss), bc = chs.find((c) => c.boss);
    const vids = (C().videos || []).filter((v) => v.practice.some((k) => k.startsWith(mid + "/")));
    const res = (C().resources || {})[mid] || [], rd = S().progress.resources || {};
    const stage = (C().roadmap || []).findIndex((s) => s.modules.includes(mid));
    const ord = ordered(), oi = ord.indexOf(m), prev = ord[oi - 1], nxt = ord[oi + 1];
    const row = ({ l, key }) => { const p = S().progress.lessons[key], ok = done(key), here = next && next.key === key, begun = p && (p.walk || p.read), sq = [begun || ok, ok];
      return `<li class="${here ? "here" : ""}"><a href="#/l/${key}"><span><b>${D.esc(l.title)}</b><small class="muted">${here ? `<strong>${d || begun ? "You're here" : "Start here"}</strong> · ` : ""}${D.esc(window.Career.name(key, ""))} · ${l.quiz.length ? `About ${l.minutes || 10} min · ` : ""}${l.walk.at(-1).groups} small steps</small></span>
        <span class="astat"><span class="${ok ? "ayes" : "muted"}">${ok ? "Done" : begun ? "Started" : "Not started"}</span><span class="adots" aria-hidden="true">${sq.map((x) => `<i class="${x ? "on" : ""}"></i>`).join("")}</span></span></a></li>`; };
    D.view.innerHTML = `<nav class="abar" aria-label="Where you are"><button type="button" class="btn ghost small" data-all>All lessons</button><div class="crumbs"><a href="#/courses">Courses</a><span>/</span><span>${D.esc(m.title)}</span></div></nav>
      <h1 class="page-title">${D.esc(m.title)}</h1><p class="sub">${D.esc(m.summary || "")}</p>
      ${next ? `<a class="anext" href="#/l/${next.key}"><span><small>${d ? "Next mission" : "First mission"} · ${D.esc(next.l.title)}</small><b>${D.esc(window.Career.name(next.key, next.l.title))}</b><span class="muted">${window.Career.xpWord(next.key)}</span></span><span class="btn">${d ? "Carry on" : "Start"}</span></a>` : `<p class="anote ok">You've done every lesson here.</p>`}
      <section class="hprog"><div><b>Lessons</b><span class="muted">${d} of ${all.length} done</span></div><div class="bar ok"><i style="width:${all.length ? Math.round((100 * d) / all.length) : 0}%"></i></div></section>
      <ul class="alessons" id="hub-learn">${all.map(row).join("")}</ul>
      ${m.intro ? `<details class="card intro"><summary>About this course</summary><div class="prose">${D.md(m.intro)}</div></details>` : ""}

      <h2>Practice</h2>
      ${(() => { const g = (C().gyms || []).find((x) => x.lab === m.lab); return g ? `<a class="card row feedcard" href="/gym/${g.lab}" style="margin-bottom:12px"><span style="flex:1"><b>The ${D.esc(g.title)} lab</b><br><small class="muted">A real terminal with a step-by-step guide beside it. ${g.steps} small steps.</small></span><span>→</span></a>` : ""; })()}
      <div class="hubrow">
        <a class="card row feedcard" href="#/feed/${mid}"><span style="flex:1"><b>Scroll this topic's Feed</b><br><small class="muted">${f.learned}/${f.total} cards learned. Phone-sized, no terminal needed.</small></span><span>→</span></a>
        ${vids.length ? vids.map((v) => `<a class="card row feedcard" href="#/v/${v.id}"><span style="flex:1"><b>Watch: ${D.esc(v.title)}</b><br><small class="muted">${D.esc(v.links.map((x) => x.channel).filter((c, i, a) => a.indexOf(c) === i).join(", "))}</small></span><span>→</span></a>`).join("") : ""}
      </div>

      <h2 id="hub-fix">Break/fix incidents</h2>
      <p class="muted" style="margin-top:-6px">The course breaks something real in your lab and starts a clock. Fix it under par for gold.</p>
      <div class="chlist">${normal.map(chCard).join("") || `<p class="muted">None yet for this topic.</p>`}</div>

      <h2>Boss level</h2>
      <a class="card bosscard ${b.beaten ? "beaten" : ""}" href="#/boss/${mid}">
        <span class="bossmark">${b.beaten ? "★" : "B"}</span>
        <span style="flex:1"><b>${b.beaten ? `Beaten: ${D.esc(m.badge || m.title)}` : `Beat it to earn the gold ${D.esc(m.badge || m.title)} badge`}</b>
        <small class="muted">${b.quiz ? "✓" : "○"} Timed quiz (${Math.min(C().boss_pools[mid] || 0, mid === "capstone" ? 15 : 10)} questions)  ·  ${b.task ? "✓" : "○"} Boss incident${bc ? `: ${D.esc(bc.title)}` : ""}</small></span><span>→</span></a>

      ${res.length ? `<h2 id="hub-res">Videos to go with this topic</h2>
      <p class="muted" style="margin-top:-6px">Free, and optional. Everything there is to read is in the course.</p>
      <div class="reslist">${res.map((r) => `<label class="card res ${rd[r.url] ? "on" : ""}"><input type="checkbox" data-res="${D.esc(r.url)}" ${rd[r.url] ? "checked" : ""}>
        <span><span class="kind k-${r.kind}">${KIND[r.kind] || r.kind}</span> <a href="${D.esc(r.url)}" target="_blank" rel="noopener"><b>${D.esc(r.title)}</b> ↗</a><small>${D.inline(r.note || "")}</small></span></label>`).join("")}</div>` : ""}

      <div class="row section" style="justify-content:space-between">
        ${prev ? `<a class="btn ghost" href="#/t/${prev.id}">← ${D.esc(prev.title)}</a>` : "<span></span>"}
        ${nxt ? `<a class="btn ghost" href="#/t/${nxt.id}">${D.esc(nxt.title)} →</a>` : ""}</div>`;
    wireTicks();
  };

  /* The short courses on the Courses page, in path order. */
  const courseCards = () => ordered().map((m) => { const all = lessonsOf(m), d = all.filter((x) => done(x.key)).length;
    return { href: `#/t/${m.id}`, title: m.title, about: m.summary || "", done: d, of: all.length, begun: d > 0 || all.some((x) => { const p = S().progress.lessons[x.key]; return p && (p.walk || p.read); }) }; });

  // Tick boxes for outside links (video series and certifications), saved with the rest of the progress.
  const wireTicks = () => {
    D.view.querySelectorAll("[data-res]").forEach((cb) => cb.addEventListener("change", async () => {
      try {
        const r = await D.api("resource", { url: cb.dataset.res, on: cb.checked });
        cb.closest(".res").classList.toggle("on", cb.checked);
        await D.refresh();
        D.toast(cb.checked ? "Ticked" : "Unticked");
      } catch { cb.checked = !cb.checked; D.toast("Couldn't save that. Try again?"); }
    }));
  };

  // ---------- #/certs ----------
  const certs = () => {
    stop(); D.setNav("certs"); D.lessonPage(false);
    const list = C().certs || [], rd = S().progress.resources || {};
    const groups = [...new Set(list.map((c) => c.group || ""))];
    const num = (c) => list.filter((x) => (x.group || "") === (c.group || "")).indexOf(c) + 1;
    D.view.innerHTML = `<h1 class="page-title">Free certifications</h1>
      <p class="sub">All online and free to earn. Start at the top, you don't need all of them, and tick each one off once you've passed. ${list.filter((c) => rd[c.url]).length} of ${list.length} earned.</p>
      ${groups.map((g) => `${g ? `<h2>${D.esc(g)}</h2>` : ""}<div class="reslist">${list.map((c, i) => (c.group || "") !== g ? "" : `<div class="card res ${rd[c.url] ? "on" : ""}"><input type="checkbox" id="cert-${i}" data-res="${D.esc(c.url)}" ${rd[c.url] ? "checked" : ""} aria-label="Earned: ${D.esc(c.title)}">
        <div><label for="cert-${i}"><b>${num(c)}. ${D.esc(c.title)}</b></label><small>${D.inline(c.why || "")}</small>${c.read ? `<small><b>Studying:</b> ${D.inline(c.read)}</small>` : ""}<small><b>Cost:</b> ${D.inline(c.check || "")}</small>
        <div class="row" style="margin-top:10px;flex-wrap:wrap"><a class="btn" style="color:var(--accent-ink)" href="${D.esc(c.url)}" target="_blank" rel="noopener">Open on ${D.esc(c.by)} ↗</a>
        ${(c.links || []).map((l) => `<a class="btn ghost" href="${D.esc(l.url)}" target="_blank" rel="noopener">${D.esc(l.title)} ↗</a>`).join("")}</div></div></div>`).join("")}</div>`).join("")}`;
    wireTicks();
  };

  const chCard = (c) => {
    const s = chState(c.id), m = medalOf(c.id), running = !!s.started;
    return `<a class="card chcard ${m ? "solved" : ""} ${c.boss ? "isboss" : ""}" href="#/c/${c.id}">
      <span class="chtop">${levelDots(c.level)}<span class="muted">${LEVELS[c.level]} · par ${c.par} min${c.boss ? " · boss" : ""}</span>${medalChip(m)}${running ? `<span class="live-dot">running</span>` : ""}</span>
      <b>${D.esc(c.title)}</b><small class="alert-line">${D.esc(c.alert || "")}</small>
      <small class="muted">${s.best != null ? `Best ${mmss(s.best)}` : m ? "Solved with help" : "Not solved yet"}</small></a>`;
  };

  // ---------- #/challenges ----------
  const board = (filter) => {
    stop(); D.setNav("challenges"); D.lessonPage(false);
    const st = S().stats, list = C().challenges || [];
    const show = (c) => filter === "todo" ? !medalOf(c.id) : filter === "gold" ? medalOf(c.id) !== "gold" : true;
    const bests = list.filter((c) => chState(c.id).best != null).sort((a, b) => chState(a.id).best / a.par - chState(b.id).best / b.par);
    D.view.innerHTML = `<p class="eyebrow">Break/fix</p><h1 class="page-title">Incidents</h1>
      <p class="sub">Real breakages in your own labs and playground: full disks, crash loops, empty Services, leaked secrets, bad rollouts. Press Start, the clock runs, and the check looks at what you really fixed. Hints cost ${C().hint_penalty} seconds each.</p>
      ${rankCard(st)}
      <div class="row" style="margin:16px 0 4px">
        <a class="btn small ${!filter ? "" : "ghost"}" href="#/challenges">All ${list.length}</a>
        <a class="btn small ${filter === "todo" ? "" : "ghost"}" href="#/challenges/todo">Not fixed yet (${list.filter((c) => !medalOf(c.id)).length})</a>
        <a class="btn small ${filter === "gold" ? "" : "ghost"}" href="#/challenges/gold">Chasing gold (${list.filter((c) => medalOf(c.id) !== "gold").length})</a></div>
      ${C().modules.map((m) => { const cs = challengesOf(m.id).filter(show);
        return cs.length ? `<h2><a href="#/t/${m.id}" class="h2link">${D.esc(m.title)}</a></h2><div class="chlist">${cs.map(chCard).join("")}</div>` : ""; }).join("")}
      ${bests.length ? `<h2>Personal bests</h2><div class="card" style="padding:0;overflow-x:auto"><table class="bests"><thead><tr><th>Incident</th><th>Best</th><th>Par</th><th></th><th>Runs</th></tr></thead><tbody>
        ${bests.map((c) => { const s = chState(c.id); return `<tr><td><a href="#/c/${c.id}">${D.esc(c.title)}</a></td><td class="mono">${mmss(s.best)}</td><td class="mono muted">${c.par}:00</td><td>${medalChip(medalOf(c.id))}</td><td class="muted">${s.runs || 0}</td></tr>`; }).join("")}</tbody></table></div>` : ""}`;
  };

  // ---------- #/c/<challenge> ----------
  const challenge = async (id) => {
    stop();
    const c = (C().challenges || []).find((x) => x.id === id);
    if (!c) return D.notFound();
    const m = mod(c.module);
    D.setNav("challenges"); D.lessonPage(true); D.showTab("lesson"); D.setTerm(c.lab);
    const paint = (result) => {
      const s = chState(id), running = !!s.started, md_ = medalOf(id), hintsOpen = running ? s.hints || 0 : 0;
      D.view.innerHTML = `<div class="crumbs"><button type="button" class="btn ghost small" data-all>All lessons</button><a href="#/challenges">Incidents</a><span>/</span><a href="#/t/${m.id}">${D.esc(m.title)}</a>${c.boss ? `<span>/</span><a href="#/boss/${m.id}">Boss</a>` : ""}</div>
        <div class="pager ${running ? "firing" : ""}"><span class="pg-label">${running ? "FIRING" : md_ ? "RESOLVED" : "PAGE"}</span><span class="pg-text">${D.esc(c.alert || c.title)}</span></div>
        <h1 class="page-title">${D.esc(c.title)}</h1>
        <div class="chmeta">${levelDots(c.level)}<span>${LEVELS[c.level]}${c.boss ? " · boss" : ""}</span><span>par ${c.par} min</span><span>terminal: ${D.esc(D.labName(c.lab))}</span>
          ${s.best != null ? `<span>best ${mmss(s.best)}</span>` : ""}${medalChip(md_)}
          <button type="button" class="btn ghost small open-term">Show terminal</button></div>
        <div class="clock ${running ? "on" : ""}" aria-live="off"><span id="clock">${running ? mmss(Date.now() / 1000 - s.started + (C().hint_penalty * hintsOpen)) : "0:00"}</span>
          <small>${running ? `par ${c.par}:00${hintsOpen ? ` · includes +${mmss(C().hint_penalty * hintsOpen)} for hints` : ""}` : "the clock starts when you press Start"}</small></div>
        ${result || ""}
        ${c.plain ? `<div class="prose section"><p><b>In plain words:</b> ${D.inline(c.plain.trim())}</p></div>` : ""}
        <article class="prose section">${D.md(c.story)}</article>
        ${c.learn ? `<details class="section drawer" id="chlearn" ${running ? "" : "open"}><summary>What you need</summary>
          ${running ? "" : `<p class="anote">Take your time with this. The clock only starts when you press Start, and you can open this again while it runs.</p>`}
          ${(c.first || []).length ? `<p class="muted">It's all explained slowly in ${c.first.length === 1 ? "this lesson" : "these lessons"}:</p><ul class="ready">${c.first.map((k) => `<li><a href="#/l/${k}">${done(k) ? "✓ " : ""}${D.esc(lessonName(k))}</a></li>`).join("")}</ul>` : ""}
          <div class="prose">${D.md(c.learn)}</div></details>` : ""}
        <div class="row section" id="chbtns">
          ${running ? `<button type="button" class="btn ok-btn" id="chcheck">Check my fix</button>
            ${c.hints.length ? `<button type="button" class="btn ghost" id="chhint" ${hintsOpen >= c.hints.length ? "disabled" : ""}>Hint ${Math.min(hintsOpen + 1, c.hints.length)}/${c.hints.length} (+${C().hint_penalty}s)</button>` : ""}
            <button type="button" class="btn ghost" id="chgive">Give up and show me</button>
            <button type="button" class="btn ghost small" id="chstart">Restart the incident</button>`
          : `<button type="button" class="btn" id="chstart">${md_ ? "Play again (new run, new clock)" : "Start the incident"}</button>
            ${md_ ? `<button type="button" class="btn ghost" id="chdebrief">Read the debrief</button>` : ""}`}
          <span class="result" id="chres"></span></div>
        ${!running ? `<p class="muted fine">Start breaks things for real in your <b>${D.esc(D.labName(c.lab))}</b> lab${c.lab === "k8s" || /kubectl/.test(c.story) ? " (and in the playground namespace)" : ""}. Starting again always resets it.</p>` : ""}
        <div class="hints" id="chhints">${c.hints.slice(0, hintsOpen).map((h, i) => `<div class="hint"><b>Hint ${i + 1}</b> ${hintHtml(h)}</div>`).join("")}</div>
        <div id="chfix"></div>
        <div class="row section" style="justify-content:space-between">
          <a class="btn ghost" href="#/t/${m.id}">← ${D.esc(m.title)}</a>${(() => { const cs = C().challenges, i = cs.findIndex((x) => x.id === id), n = cs[i + 1]; return n ? `<a class="btn ghost" href="#/c/${n.id}">${D.esc(n.title)} →</a>` : ""; })()}</div>`;
      stop();
      if (running) tick = setInterval(() => { const el = $("#clock"); if (!el) return stop();
        const t = Date.now() / 1000 - s.started + C().hint_penalty * (chState(id).hints || 0);
        el.textContent = mmss(t); el.parentElement.classList.toggle("over", t > c.par * 60); }, 1000);
      wire();
    };
    const busy = (btn, label) => { D.view.querySelectorAll("#chbtns button").forEach((b) => (b.disabled = true)); if (btn) btn.innerHTML = `<span class="spin"></span> ${label}`; };
    const wire = () => {
      const start = $("#chstart");
      if (start) start.addEventListener("click", async () => {
        busy(start, "breaking things…");
        try {
          const r = await D.api("challenge-start", { id });
          await D.refresh();
          if (!r.ok) { paint(`<div class="card why wrong"><b>The setup didn't finish.</b> Try again in a moment.<pre>${D.esc(r.out || "")}</pre></div>`); return; }
          paint(); D.toast("Incident started. Clock's running.");
          if (D.isPhone()) D.toast("Incident started. Terminal tab is below.");
        } catch { paint(`<div class="card why wrong">Couldn't start it. Is the course server up?</div>`); }
      });
      const chk = $("#chcheck");
      if (chk) chk.addEventListener("click", async () => {
        busy(chk, "checking…");
        try {
          const r = await D.api("challenge-check", { id });
          await D.refresh();
          if (!r.ok) { paint(); $("#chres").innerHTML = '<span class="result bad">Not fixed yet. The clock is still running.</span>'; return; }
          const m2 = r.medal;
          const banner = `<div class="done-banner solved-banner"><h2>${r.helped ? "Fixed, with help" : "Fixed"}${r.secs != null ? ` in ${mmss(r.secs)}` : ""} ${m2 && !r.helped ? medalChip(m2) : ""}</h2>
            <p class="muted" style="margin:0">${r.secs != null ? (r.secs <= c.par * 60 ? `Under par (${c.par}:00). ` : `Par is ${c.par}:00. `) : "No time recorded on a run where you looked at the answer. "}${r.new_best && r.secs != null ? "New personal best. " : r.best != null ? `Your best: ${mmss(r.best)}. ` : ""}${r.xp ? `+${r.xp} XP` : ""}</p></div>`;
          paint(banner);
          $("#chfix").innerHTML = `<section class="section card debrief"><h2 style="margin-top:0">What was going on</h2><div class="prose">${D.md(r.fix || "")}</div></section>`;
          D.toast("Incident resolved");
          if (S().stats.bosses[c.module] && S().stats.bosses[c.module].beaten && c.boss) D.toast(`Boss beaten: ${m.badge || m.title} ★`);
        } catch { paint(); $("#chres").innerHTML = '<span class="result bad">The check couldn\'t run. Try again.</span>'; }
      });
      const hint = $("#chhint");
      if (hint) hint.addEventListener("click", async () => {
        const n = (chState(id).hints || 0) + 1;
        try { await D.api("challenge-hint", { id, n }); await D.refresh(); paint(); } catch { D.toast("Couldn't get the hint"); }
      });
      const give = $("#chgive");
      if (give) give.addEventListener("click", async () => {
        if (give.dataset.sure !== "1") { give.dataset.sure = "1"; give.textContent = "Sure? No time or medal this run"; return; }
        const r = await D.api("challenge-giveup", { id }); await D.refresh(); paint();
        $("#chhints").innerHTML = r.hints.map((h, i) => `<div class="hint"><b>Hint ${i + 1}</b> ${hintHtml(h)}</div>`).join("");
        $("#chfix").innerHTML = `<section class="section card debrief"><h2 style="margin-top:0">The answer</h2><div class="prose">${D.md(r.fix)}</div>
          <p class="muted fine">Now fix it for real and press Check. It counts as solved (half XP), but with no time or medal. Start again any time for a clean run.</p></section>`;
      });
      const deb = $("#chdebrief");
      if (deb) deb.addEventListener("click", async () => {
        const r = await D.api("challenge-debrief", { id });
        $("#chfix").innerHTML = `<section class="section card debrief"><h2 style="margin-top:0">What was going on</h2><div class="prose">${D.md(r.fix)}</div></section>`;
        deb.remove();
      });
    };
    paint();
    window.scrollTo(0, 0);
  };

  // ---------- #/boss/<topic> ----------
  const bossPage = (mid) => {
    stop();
    const m = mod(mid);
    if (!m) return D.notFound();
    D.setNav("courses"); D.lessonPage(false);
    const b = boss(mid), bc = (C().challenges || []).find((c) => c.module === mid && c.boss);
    const n = Math.min(C().boss_pools[mid] || 0, mid === "capstone" ? 15 : 10), need = Math.ceil(n * 0.8);
    D.view.innerHTML = `<div class="crumbs"><button type="button" class="btn ghost small" data-all>All lessons</button><a href="#/courses">Courses</a><span>/</span><a href="#/t/${mid}">${D.esc(m.title)}</a></div>
      <p class="eyebrow">Boss level${mid === "capstone" ? " · the final exam" : ""}</p>
      <h1 class="page-title">${b.beaten ? "★ " : ""}${D.esc(m.badge || m.title)}</h1>
      <p class="sub">${b.beaten ? "Beaten. The gold badge is yours, and it counts toward your rank." : `Win both halves to earn the gold <b>${D.esc(m.badge || m.title)}</b> badge and move up a rank.`}</p>
      <div class="bossparts">
        <div class="card bosspart ${b.quiz ? "won" : ""}"><span class="eyebrow">Part 1</span><h2>Timed quiz</h2>
          <p class="muted">${n} questions${mid === "capstone" ? " from every topic" : ` from every lesson and Feed card in ${D.esc(m.title)}`}, ${mmss(n * 45)} on the clock. Get ${need} right to win. Missed lesson questions go to Review.</p>
          <p>${b.quiz ? `<span class="result ok">✓ Won</span>` : ""}${b.best != null ? ` <span class="muted">Best ${b.best}/${b.of} · ${b.tries} tr${b.tries === 1 ? "y" : "ies"}</span>` : ""}</p>
          <button type="button" class="btn" id="bossgo">${b.quiz ? "Fight it again" : "Start the quiz"}</button></div>
        <div class="card bosspart ${b.task ? "won" : ""}"><span class="eyebrow">Part 2</span><h2>Boss incident</h2>
          ${bc ? `<p><b>${D.esc(bc.title)}</b> <span class="muted">· ${LEVELS[bc.level]} · par ${bc.par} min</span></p><p class="alert-line">${D.esc(bc.alert || "")}</p>
          <p>${b.task ? `<span class="result ok">✓ Fixed</span> ${medalChip(medalOf(bc.id))}` : ""}</p>
          <a class="btn ${b.task ? "ghost" : ""}" href="#/c/${bc.id}">${b.task ? "Play it again" : "Take the incident"} →</a>` : `<p class="muted">No boss incident yet.</p>`}</div>
      </div>
      <div id="bossquiz"></div>`;
    $("#bossgo").addEventListener("click", () => bossQuiz(mid));
  };

  const bossQuiz = async (mid) => {
    const box = $("#bossquiz");
    box.innerHTML = '<p class="muted"><span class="spin"></span> picking questions…</p>';
    let r;
    try { r = await D.api("boss-start", { module: mid }); } catch { box.innerHTML = '<p class="result bad">Couldn\'t start the fight. Try again.</p>'; return; }
    const ends = Date.now() + r.limit * 1000;
    box.innerHTML = `<div class="clock on sticky-clock"><span id="bclock">${mmss(r.limit)}</span><small>${r.questions.length} questions · win with ${r.need}</small></div>
      <form id="bform">${r.questions.map((q, qi) => `<div class="card q" data-q="${qi}"><fieldset><legend>${qi + 1}. ${D.inline(q.q)} <small class="muted">(${D.esc(q.from)})</small></legend>
        ${q.choices.map((c, ci) => `<label class="choice"><input type="radio" name="q${qi}" value="${ci}"><span>${D.inline(c)}</span></label>`).join("")}
        </fieldset><div class="why" hidden></div></div>`).join("")}
        <div class="row"><button class="btn" type="submit">Lock in my answers</button><span class="result" id="bres"></span></div></form>`;
    box.scrollIntoView({ behavior: "smooth", block: "start" });
    const f = $("#bform");
    let sent = false;
    const submit = async () => {
      if (sent) return; sent = true; stop();
      f.querySelector("button[type=submit]").disabled = true;
      const answers = r.questions.map((_, qi) => { const c = f.querySelector(`input[name="q${qi}"]:checked`); return c ? +c.value : null; });
      try {
        const res = await D.api("boss-submit", { module: mid, answers });
        res.results.forEach((x, qi) => {
          const q = f.querySelector(`[data-q="${qi}"]`), why = q.querySelector(".why");
          q.querySelectorAll(".choice").forEach((c, ci) => { c.classList.toggle("right", ci === x.answer); c.classList.toggle("wrong", ci === answers[qi] && !x.right); });
          q.querySelectorAll("input").forEach((i) => (i.disabled = true));
          why.hidden = false; why.className = "why " + (x.right ? "right" : "wrong"); why.innerHTML = (x.right ? "<b>Right.</b> " : "<b>Not quite.</b> ") + D.inline(x.why);
        });
        await D.refresh();
        $("#bres").innerHTML = res.late ? `<span class="result bad">Time ran out. ${res.score}/${res.of}</span>`
          : res.passed ? `<span class="result ok">${res.score}/${res.of} in ${mmss(res.secs)}: you won the quiz!</span>` : `<span class="result bad">${res.score}/${res.of}. You needed ${res.need}. Read the notes and fight again.</span>`;
        if (res.boss.beaten && res.first) D.toast("Boss beaten ★");
        else if (res.first) D.toast("Quiz won. Now the incident!");
        const again = document.createElement("div"); again.className = "row section";
        again.innerHTML = `<a class="btn ghost" href="#/t/${mid}">Back to the topic</a><button class="btn" type="button" id="bagain">Fight again</button>`;
        box.appendChild(again); $("#bagain").addEventListener("click", () => bossPage(mid) || bossQuiz(mid));
        const top = $(".bosspart"); if (top && res.passed) top.classList.add("won");
      } catch { $("#bres").innerHTML = '<span class="result bad">Couldn\'t send your answers. Try again.</span>'; sent = false; f.querySelector("button[type=submit]").disabled = false; }
    };
    f.addEventListener("submit", (e) => { e.preventDefault(); submit(); });
    stop();
    tick = setInterval(() => { const left = (ends - Date.now()) / 1000, el = $("#bclock"); if (!el) return stop();
      el.textContent = mmss(left); el.parentElement.classList.toggle("over", left < 30); if (left <= 0) submit(); }, 500);
  };

  window.Play = { topicList, courseCards, mount: (d) => { D = d; }, topics, hub, certs, board, challenge, bossPage, stop, rankCard: () => rankCard(S().stats), topicStrip, stagesList };
})();
