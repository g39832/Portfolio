/* Progress you can see: the level on Home, missions, skills, achievements, bosses, quick missions, and the moment
   something is earned. Data: course/game.py (S.game in /api/state, missions and drills in /api/course).
   Pages: #/career  #/bosses  #/drills  #/drill/<id>.  Mounted by app.js, used by app.js and academy.js. */
(() => {
  "use strict";
  let D = null, noteTimer = null, busy = false;
  const $ = (s, el) => (el || document).querySelector(s), $$ = (s, el) => [...(el || document).querySelectorAll(s)];
  const e = (s) => D.esc(s), t = (s) => D.inline(s), C = () => D.course(), S = () => D.state(), G = () => S().game, st = () => S().stats;
  const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
  const bar = (f, label, cls) => { const p = Math.round(100 * Math.max(0, Math.min(1, f || 0))); return `<div class="bar ${cls || ""}" role="progressbar" aria-label="${e(label)}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${p}"><i style="width:${p}%"></i></div>`; };
  const day = (ts) => new Date(ts * 1000).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
  const page = (nav) => { D.setNav(nav); D.lessonPage(false); };

  // ---------- missions: every lesson, under the name of what you get done in it ----------
  const mission = (key) => (C().missions || {})[key] || null;
  const earned = (key) => (G().earned || {})[key] || 0;
  const left = (key) => { const m = mission(key); return m ? Math.max(0, m.xp - earned(key)) : 0; };
  const name = (key, title) => { const m = mission(key); return m ? m.name : title; };
  const xpWord = (key) => { const m = mission(key); if (!m) return ""; const got = earned(key); return got >= m.xp ? `${m.xp} XP earned` : got ? `${got} of ${m.xp} XP` : `${m.xp} XP`; };
  /* The head of a lesson page: what it's called as a mission, what you'll have at the end, and what it pays. */
  const brief = (key, title, minutes, extra) => { const m = mission(key); if (!m) return `<h1 class="page-title alt">${e(title)}</h1>`;
    return `<h1 class="page-title alt">${e(m.name)}</h1><p class="kres">${e(m.result)}</p><p class="muted fine kmeta"><span>Lesson: ${e(title)}</span>${minutes ? `<span>About ${minutes} min</span>` : ""}${extra ? `<span>${extra}</span>` : ""}<span data-mxp="${e(key)}">${xpWord(key)}</span></p>`; };
  const complete = (key) => { const m = mission(key); if (!m) return ""; const l = left(key);
    return `<div class="kdone"><b>Mission complete</b><p>${e(m.result)}</p>${l ? `<p class="muted fine">${earned(key)} of ${m.xp} XP. The rest is in what you skipped.</p>` : `<p class="muted fine">All ${m.xp} XP earned.</p>`}</div>`; };
  const toLevel = () => st().level_need - st().level_xp;
  // What's close, in one line. Only says what's true.
  const near = (key) => { const n = toLevel(), l = key ? left(key) : 0; return l >= n ? `Finishing this mission takes you to level ${st().level + 1}.` : `${n} XP to level ${st().level + 1}.`; };

  // ---------- the moment something is earned ----------
  const skill = (id) => G().skills.find((s) => s.id === id) || { name: id };
  const label = (x) => x.kind === "level" ? ["Level", `Level ${x.id}`] : x.kind === "rank" ? ["New rank", x.id] : x.kind === "boss" ? ["Boss beaten", (G().bosses.find((b) => `${b.course}/${b.id}` === x.id) || { title: x.id }).title]
    : x.kind === "skill" ? ["Skill", `${skill(x.id.split(":")[0]).name}: ${skill(x.id.split(":")[0]).title}`] : ["Achievement", (G().achievements.find((a) => a.id === x.id) || { name: x.id }).name];
  const note = (html, ms) => { let n = $("#knote"); if (!n) { n = document.createElement("div"); n.id = "knote"; n.setAttribute("role", "status"); document.body.append(n); }
    n.innerHTML = html; n.classList.add("on"); clearTimeout(noteTimer); noteTimer = setTimeout(() => n.classList.remove("on"), ms); };
  const levelUp = (xs) => {
    const s = st(), by = (k) => xs.filter((x) => x.kind === k), lvl = by("level").pop(), rank = by("rank").pop(), boss = by("boss").pop();
    const title = lvl ? `Level ${s.level}` : rank ? s.rank : label(boss)[1], eye = lvl ? "Level up" : rank ? "New rank" : "Boss beaten";
    const rest = xs.filter((x) => x.kind === "ach" || (x.kind === "skill" && skill(x.id.split(":")[0]).tier === +x.id.split(":")[1]) || (lvl && x === rank) || ((lvl || rank) && x.kind === "boss"));
    const d = document.createElement("dialog"); d.className = "kup"; d.setAttribute("aria-labelledby", "kup-t");
    d.innerHTML = `<p class="eyebrow">${eye}</p><h2 id="kup-t">${e(title)}</h2>${bar(s.level_xp / s.level_need, "Progress to the next level")}
      <p class="muted">${s.xp} XP in total. ${toLevel()} more to level ${s.level + 1}.</p>
      ${rest.length ? `<ul class="kgot">${rest.slice(0, 5).map((x) => { const [a, b] = label(x); return `<li><span class="muted">${a}</span><b>${e(b)}</b></li>`; }).join("")}</ul>${rest.length > 5 ? `<p class="muted fine">And ${rest.length - 5} more on your career page.</p>` : ""}` : ""}
      <div class="row"><button type="button" class="btn" autofocus data-ok>Keep going</button><a class="btn ghost" href="#/career">See your career</a></div>`;
    const end = () => { d.remove(); busy = false; };
    d.addEventListener("click", (ev) => { if (ev.target === d || ev.target.closest("[data-ok],a")) d.close(); }); d.addEventListener("close", end);
    document.body.append(d); busy = true; d.showModal();
  };
  /* app.js calls this after every refresh, with the state from before. */
  const changed = (old) => {
    if (!D || !G() || busy) return;
    $$("[data-mxp]").forEach((x) => { x.textContent = xpWord(x.dataset.mxp); });
    const fresh = G().fresh, s = st(), plus = old && old.stats ? s.xp - old.stats.xp : 0;
    if (/^#\/attempt\//.test(location.hash) && $("#aform button")) return;      // never in the middle of a test
    if (fresh.length) {
      D.api("game-seen", { items: fresh }).catch(() => {});
      if (fresh.some((x) => x.kind === "level" || x.kind === "rank" || x.kind === "boss")) return levelUp(fresh);
      const [a, b] = label(fresh[0]);
      return note(`<a href="#/career"><small>${a}${plus > 0 ? ` · +${plus} XP` : ""}</small><b>${e(b)}</b>${fresh.length > 1 ? `<small>and ${fresh.length - 1} more</small>` : ""}</a>`, 6000);
    }
    if (plus >= 5) note(`<div class="kplus"><b>+${plus} XP</b><small>${toLevel()} to level ${s.level + 1}</small></div>${bar(s.level_xp / s.level_need, "Progress to the next level")}`, 3200);
  };

  // ---------- Home ----------
  const rankLine = () => { const s = st(), n = s.next_rank; return n ? `Beat ${plural(n.need - s.bosses_beaten, "boss").replace("bosss", "bosses")} to become ${n.title}` : "The highest rank"; };
  const status = (key) => { const s = st(); return `<a class="kst" href="#/career"><span class="klv" aria-hidden="true">${s.level}</span><span class="kst-b"><span class="kst-t"><b>Level ${s.level} · ${e(s.rank)}</b><small class="muted">${G().xp_today ? `+${G().xp_today} XP today` : `${s.xp} XP`}</small></span>${bar(s.level_xp / s.level_need, "Progress to the next level")}<small class="muted">${near(key)} ${rankLine()}.</small></span></a>`; };
  const drillOf = (id) => C().drills.find((d) => d.id === id);
  const mark = (ok) => `<span class="kbox ${ok ? "on" : ""}" aria-hidden="true">${ok ? "✓" : ""}</span>`;
  /* Three short things for today. All optional: nothing is lost by leaving them. */
  const todayList = (q, handsHref) => { const g = G().quick, d = drillOf(g.drill), n = Object.values(g.done).filter(Boolean).length;
    const row = (k, href, title, small, xp) => `<li><a href="${href}"><span class="kq">${mark(g.done[k])}<span><b>${e(title)}</b><small class="muted">${small}</small></span></span><span class="${g.done[k] ? "ayes" : "muted"}">${g.done[k] ? "Done" : `+${xp} XP`}</span></a></li>`;
    const isNew = !(S().progress.drills || {})[d.id];
    return `<h2>Today's quick missions <small class="muted">${n} of 3</small></h2><ul class="alessons ktoday">
      ${row("recall", `#/quick/@${q.book}/${q.suggest.mode}`, q.suggest.mode === "review" ? "Bring back what's fading" : "Remember and repeat", `${g.recall_of} quick study answers · about 5 min${g.recall && !g.done.recall ? ` · ${g.recall} done` : ""}`, g.xp.recall)}
      ${row("drill", `#/drill/${d.id}`, d.title, `${e(skill(d.skill).name)} · about ${d.minutes} min`, g.xp.drill + (isNew ? C().drill_xp : 0))}
      ${row("hands", handsHref, "Get your hands on the server", "one new lab task · needs a terminal", g.xp.hands)}</ul>
      <p class="muted fine">${n === 3 ? "All three done. There are new ones tomorrow." : `All three together give ${g.all_xp} XP extra. They're optional, and a day off costs nothing.`}</p>`; };
  const bossHref = (b) => `#/test/${b.course}/boss/${b.id}`;
  const bossWord = (b) => b.beaten ? "Beaten" : b.open ? "Started" : b.done >= b.of ? "Ready for you" : `${plural(b.of - b.done, "mission")} before it`;
  /* The course as a campaign: acts of a few modules, each with a boss at the end. */
  const campaign = (c, co, cs) => { const bs = G().bosses.filter((b) => b.course === c && b.plan); if (!bs.length) return "";
    const now = bs.find((b) => !b.beaten) || bs[bs.length - 1];
    return `<section class="kact" aria-label="Your campaign"><div class="kact-t"><b>${bs.length > 1 ? `Act ${bs.indexOf(now) + 1} of ${bs.length}: ` : ""}${e(now.act)}</b><span class="muted">${now.done} of ${now.of} missions</span></div>
      <div class="ktrack" aria-hidden="true">${bs.map((b) => b.modules.map((m) => { const x = cs.modules[m]; return `<i title="${e((co.modules.find((z) => z.id === m) || {}).title)}"><u style="width:${Math.round(100 * x.core / x.core_of)}%"></u></i>`; }).join("") + `<em class="${b.beaten ? "on" : b.done >= b.of ? "go" : ""}"></em>`).join("")}</div>
      <a class="kboss ${now.done >= now.of && !now.beaten ? "go" : ""}" href="${bossHref(now)}"><span><small class="muted">Boss of this act</small><b>${e(now.title)}</b></span><span class="${now.beaten ? "ayes" : "muted"}">${bossWord(now)}</span></a></section>`; };
  const bossRow = (c, mid) => { const b = G().bosses.find((x) => x.course === c && x.modules[x.modules.length - 1] === mid); return b ? `<li class="kbr"><a href="${bossHref(b)}"><span><b>Boss: ${e(b.title)}</b><small class="muted">${plural(b.goals, "goal")} on your server · about ${b.minutes} min · ${b.xp} XP</small></span><span class="${b.beaten ? "ayes" : "muted"}">${bossWord(b)}</span></a></li>` : ""; };

  // ---------- #/career ----------
  const grows = (id) => { const seen = new Map(); Object.entries(C().missions).forEach(([k, m]) => { if (m.skill !== id) return; const h = k.split("/")[0], mod = C().modules.find((x) => x.id === h); seen.set(h, mod ? [mod.title, `#/t/${h}`] : ["Linux 1", `#/course/${h}`]); }); return [...seen.values()]; };
  const pips = (s) => `<span class="kpips" aria-hidden="true">${Array.from({ length: s.tiers }, (_, i) => `<i class="${i < s.tier ? "on" : ""}"></i>`).join("")}</span>`;
  const career = () => {
    page("career"); const s = st(), g = G(), n = s.next_rank, got = g.achievements.filter((a) => a.at).sort((a, b) => b.at - a.at), open = g.achievements.filter((a) => !a.at).sort((a, b) => b.n / b.of - a.n / a.of);
    const begun = g.skills.filter((x) => x.tier), rest = g.skills.filter((x) => !x.tier);
    const sk = (x) => `<details class="kskill"><summary><span><b>${e(x.name)}</b><small class="muted">${x.title}${x.next ? ` · ${x.left} XP to ${x.next}` : ""}</small></span>${pips(x)}</summary>${bar(x.into, `${x.name}, progress to ${x.next || "the end"}`)}
      <p class="fine muted">${x.xp} of ${x.of} XP in this subject. It grows with ${grows(x.id).map(([a, h]) => `<a href="${h}">${e(a)}</a>`).join(", ")}.</p></details>`;
    const ac = (a) => `<li><span class="arow"><span><b>${e(a.name)}</b><small class="muted">${e(a.how)}</small></span><span class="${a.at ? "ayes" : "muted"}">${a.at ? day(a.at) : a.of > 1 ? `${a.n} of ${a.of}` : "Open"}</span></span></li>`;
    const evs = S().progress.events.slice().reverse().filter((x) => x.xp).slice(0, 10);
    D.view.innerHTML = `<h1 class="page-title">Your career</h1><p class="sub">Your level shows how much you've done. Your rank shows what you've proved.</p>
      <section class="card khead"><div><small class="muted">Level</small><b class="kbig">${s.level}</b></div><div><small class="muted">Rank</small><b class="kbig">${e(s.rank)}</b></div><div><small class="muted">Total</small><b class="kbig">${s.xp} XP</b></div>
        <div class="kwide">${bar(s.level_xp / s.level_need, "Progress to the next level")}<p class="muted fine">${s.level_xp} of ${s.level_need} XP. ${near()}</p></div></section>
      <ol class="kladder">${C().ranks.map(([need, r]) => `<li class="${s.bosses_beaten >= need ? "on" : ""}" ${r === s.rank ? 'aria-current="true"' : ""}><b>${e(r)}</b><small>${need ? plural(need, "boss").replace("bosss", "bosses") : "the start"}</small></li>`).join("")}</ol>
      <p class="muted">${n ? `${s.bosses_beaten} of ${s.bosses_total} bosses beaten. ${rankLine()}.` : "You've reached the top."} <a href="#/bosses">See the bosses</a></p>
      <h2>Skills</h2><p class="muted">Each one is a share of everything there is to learn about it here. Open one to see what it grows with.</p>
      ${begun.length ? begun.map(sk).join("") : '<p class="anote">Your first finished lesson starts your first skill.</p>'}
      ${rest.length ? `<details class="more"><summary>Not started yet (${rest.length})</summary>${rest.map(sk).join("")}</details>` : ""}
      <h2>Achievements <small class="muted">${got.length} of ${g.achievements.length}</small></h2>
      ${got.length ? `<ul class="alessons">${got.slice(0, 5).map(ac).join("")}</ul>` : '<p class="anote">None yet. The first one comes with your first lab task.</p>'}
      <h3>Closest now</h3><ul class="alessons">${open.slice(0, 3).map(ac).join("")}</ul>
      <details class="more"><summary>All achievements</summary><ul class="alessons">${got.slice(5).concat(open.slice(3)).map(ac).join("")}</ul></details>
      <h2>Where your XP came from</h2>${evs.length ? `<ul class="feed">${evs.map((x) => { const d = D.describe(x); return d ? `<li><span>${e(d)}</span><span class="xp">+${x.xp}</span><span class="muted">${day(x.t)}</span></li>` : ""; }).join("")}</ul>` : '<p class="muted">Nothing yet.</p>'}
      <details class="more"><summary>How XP works</summary><p>Doing and proving pays the most: a lab task is ${C().rates.lab} XP, a passed quiz ${C().rates.quiz}, a module test ${C().rates.test}, a boss ${C().rates.boss} and the final project ${C().rates.project} for each part. Watching or reading is ${C().rates.part}. Everything pays once. Doing it again is good practice, but it adds nothing.</p></details>`;
  };

  // ---------- #/bosses ----------
  const bosses = () => {
    page("bosses"); const g = G(), s = st(), topic = C().modules.filter((m) => (C().challenges || []).some((c) => c.boss && c.module === m.id));
    D.view.innerHTML = `<h1 class="page-title">Bosses</h1><p class="sub">A real problem, a few goals, and no steps to follow. Each one puts together what you've learned in several lessons, and each one counts for your rank.</p>
      <p class="muted">${s.bosses_beaten} of ${s.bosses_total} beaten. ${rankLine()}. You can lose as often as you like.</p>
      ${[["In your plan", true], ["Linux, if you want a challenge", false]].map(([h, plan]) => [h, g.bosses.filter((b) => b.plan === plan)]).filter(([, bs]) => bs.length).map(([h, bs]) => `<h2>${h}</h2><ul class="alessons">${bs.map((b) => `<li class="${b.plan && !b.beaten && b.done >= b.of ? "here" : ""}"><a href="${bossHref(b)}"><span><b>${e(b.title)}</b><small class="muted">${e(b.act)} · ${plural(b.goals, "goal")} · about ${b.minutes} min · ${b.xp} XP</small></span><span class="${b.beaten ? "ayes" : "muted"}">${bossWord(b)}</span></a></li>`).join("")}</ul>`).join("")}
      <h2>Short courses</h2><p class="muted">A timed quiz, and something broken in the lab to repair.</p>
      <ul class="alessons">${topic.map((m) => { const b = s.bosses[m.id] || {}, d = m.lessons.filter((l) => (S().progress.lessons[`${m.id}/${l.id}`] || {}).done).length, bc = C().challenges.find((c) => c.boss && c.module === m.id);
        return `<li><a href="#/boss/${m.id}"><span><b>${e(m.title)}: ${e(bc.title)}</b><small class="muted">about ${bc.par + 8} min · ${200 + C().ch_xp[bc.level]} XP</small></span><span class="${b.beaten ? "ayes" : "muted"}">${b.beaten ? "Beaten" : b.quiz || b.task ? "Half done" : d === m.lessons.length ? "Ready for you" : `${plural(m.lessons.length - d, "mission")} before it`}</span></a></li>`; }).join("")}</ul>`;
  };

  // ---------- #/drills and #/drill/<id> ----------
  const drills = () => {
    page("drills"); const done = S().progress.drills || {}, td = G().quick.drill, ds = C().drills, by = G().skills.map((s) => [s, ds.filter((d) => d.skill === s.id)]).filter(([, x]) => x.length);
    const row = (d) => `<li class="${d.id === td ? "here" : ""}"><a href="#/drill/${d.id}"><span><b>${e(d.title)}</b><small class="muted">${d.id === td ? "<strong>Today's</strong> · " : ""}about ${d.minutes} min</small></span><span class="${done[d.id] ? "ayes" : "muted"}">${done[d.id] ? "Done" : `${C().drill_xp} XP`}</span></a></li>`;
    D.view.innerHTML = `<h1 class="page-title">Quick missions</h1><p class="sub">Something's wrong, and you have five minutes. No terminal needed, so they're good on a phone. Each one first explains what you need to know.</p>
      <p class="muted">${ds.filter((d) => done[d.id]).length} of ${ds.length} done.</p>${by.map(([s, x]) => `<h2>${e(s.name)}</h2><ul class="alessons">${x.map(row).join("")}</ul>`).join("")}`;
  };
  const drill = (id) => {
    const d = drillOf(id); if (!d) return D.notFound(); page("drills");
    const n = d.steps.length, answers = []; let i = 0;
    const learn = (open) => `<details class="drawer" ${open ? "open" : ""}><summary>What you need to know</summary><div class="prose">${D.md(d.learn)}</div></details>`;
    const frame = (inner) => { D.view.innerHTML = `<div class="qtop"><a href="#/drills" aria-label="Stop and go back">Stop</a>${bar(i / n, "Progress in this mission", "ok")}<span class="mono">${Math.min(i + 1, n)}/${n}</span></div><div class="qcard">${inner}</div>`; window.scrollTo(0, 0); };
    const intro = () => { frame(`<p class="muted fine">${e(skill(d.skill).name)} · about ${d.minutes} min</p><h1 class="page-title alt">${e(d.title)}</h1><p class="qbig">${t(d.story)}</p>${learn(true)}<button type="button" class="btn" data-go>Start</button>`); $("[data-go]").addEventListener("click", show); };
    const end = async () => { let r; try { r = await D.api("drill-done", { id, answers }); } catch (_) { D.toast("That didn't save. Try again?"); return false; }
      await D.refresh().catch(() => {}); if (location.hash !== `#/drill/${id}`) return true; i = n; const more = C().drills.find((x) => x.id !== id && !(S().progress.drills || {})[x.id]);
      frame(`<h1 class="page-title alt">Mission complete</h1><p class="sub">${r.xp ? `+${r.xp} XP for ${e(skill(d.skill).name)}.` : "You've done this one before, so this was practice."} ${near()}</p><div class="row"><a class="btn" href="#/">Home</a>${more ? `<a class="btn ghost" href="#/drill/${more.id}">Next: ${e(more.title)}</a>` : ""}</div>`); return true; };
    const show = () => {
      const s = d.steps[i], head = `<div class="qq">${D.md(s.q)}</div>${s.code ? `<div class="code"><pre>${e(s.code)}</pre></div>` : ""}`;
      const body = s.kind === "line" ? `<div class="klines">${s.lines.map((l, k) => `<button type="button" data-a="${k + 1}"><span class="muted" aria-hidden="true">${k + 1}</span><code>${e(l) || " "}</code></button>`).join("")}</div>`
        : s.kind === "pick" ? s.choices.map((c, k) => `<button type="button" class="choice abtn" data-a="${k}"><span>${t(c)}</span></button>`).join("")
        : s.kind === "type" ? `<form class="qtype"><input class="ain mono" aria-label="Your answer" autocapitalize="off" autocomplete="off" autocorrect="off" spellcheck="false" enterkeyhint="go"><div class="row"><button class="btn">Check</button></div></form>`
        : `<form class="qtype"><textarea class="ain" rows="4" aria-label="Your explanation" placeholder="In your own words"></textarea><div class="row"><button class="btn">Compare with a good answer</button></div></form>`;
      frame(head + body + `<div class="kwhy" role="status"></div>` + learn(false));
      const why = $(".kwhy"), lock = (x) => $$("[data-a], .qtype button, .qtype .ain").forEach((z) => { z.disabled = x; });
      const go = async (a, el) => {
        lock(true); let r; try { r = await D.api("drill-step", { id, step: i, answer: a }); } catch (_) { lock(false); D.toast(D.why()); return; }
        $$(".wrong").forEach((z) => z.classList.remove("wrong")); if (el) el.classList.add(r.ok ? "right" : "wrong");
        if (!r.ok) { why.innerHTML = `<div class="aq-why bad"><b>Not quite.</b> ${t(r.why || "Look at the explanation below, and try again.")}</div>`; lock(false); return; }
        answers[i] = a; if ($(".qtype .row")) $(".qtype .row").remove();
        why.innerHTML = `<div class="qafter ok">${r.points ? `<p><b>A good answer says:</b></p><ul class="alist">${r.points.map((p) => `<li>${t(p)}</li>`).join("")}</ul><p>${t(r.why)}</p>` : `<p><b>Right.</b> ${t(r.why)}</p>`}<button type="button" class="btn" data-next>${i + 1 < n ? "Next" : "Finish"}</button></div>`;
        const b = $("[data-next]"); b.focus({ preventScroll: true }); why.scrollIntoView({ behavior: "smooth", block: "nearest" });
        b.addEventListener("click", async () => { b.disabled = true; if (i + 1 < n) { i++; show(); } else if (!(await end())) b.disabled = false; });
      };
      $$("[data-a]").forEach((b) => b.addEventListener("click", () => go(+b.dataset.a, b)));
      const f = $(".qtype"); if (f) { f.addEventListener("submit", (ev) => { ev.preventDefault(); const v = $(".ain", f).value.trim(); if (v) go(v); }); if (!D.isPhone()) $(".ain", f).focus(); }
    };
    intro();
  };

  const describe = (x) => x.kind === "drill" ? `Quick mission: ${(drillOf(x.ref) || { title: x.ref }).title}` : x.kind === "daily" ? (/all$/.test(x.ref) ? "All three of today's missions" : "Today's quick mission") : x.kind === "gym" ? `Lab step: ${x.ref.split("/")[0]}` : null;
  const route = (h) => { const [a, b] = h.split("/").map(decodeURIComponent); return a === "career" ? career() : a === "bosses" ? bosses() : a === "drills" ? drills() : drill(b); };
  window.Career = { mount: (d) => { D = d; }, is: (h) => /^(career|bosses|drills|drill)(\/|$)/.test(h), route, changed, mission, name, brief, complete, xpWord, left, near, status, todayList, campaign, bossRow, describe };
})();
