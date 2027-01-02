/* The plan and its courses: stages, finish line, course, lesson, homework, reports, tests and exams, grades, and quick study.
   Talks to course/academy.py (/api/academy...) and course/quick.py (/api/quick...). Mounted by app.js.
   Pages: #/program  #/graduation  #/record  #/course/<c>[/modules|work|grades]  #/a/<c>/<lesson>[/<part>]  #/hw/<c>/<id>  #/project/<c>
          #/report/<c>/<id>  #/test/<c>/<kind>/<ref>  #/attempt/<n>  #/quick[/<mode>[/<module>]] */
(() => {
  "use strict";
  let D = null, A = null, clock = null, keyFn = null, saver = null;
  const C = {}, L = {};
  const $ = (s, el) => (el || document).querySelector(s), $$ = (s, el) => [...(el || document).querySelectorAll(s)];
  const e = (s) => D.esc(s), t = (s) => D.inline(s), md = (s) => D.md(s), view = () => D.view;
  const PARTS = [["start", "Start"], ["watch", "Watch"], ["read", "Read"], ["do", "Do"], ["prove", "Prove"]];
  const PART_ABOUT = { start: "the idea and a few small steps", watch: "a lecture on the same idea", read: "the details, on one page", do: "a lab on your own server", prove: "a short quiz" };
  const pct = (x) => x == null ? "–" : Math.round(x * 100) + "%";
  const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
  const mins = (s) => s < 90 ? `${s} s` : `${Math.round(s / 60)} min`;
  const day = (ts) => new Date(ts * 1000).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
  const on = (sel, ev, fn, el) => $$(sel, el).forEach((x) => x.addEventListener(ev, (z) => fn(x, z)));
  const bar = (f, ok) => `<div class="bar ${ok ? "ok" : ""}"><i style="width:${Math.round(100 * Math.min(1, f || 0))}%"></i></div>`;
  const fail = () => D.toast("Couldn't reach the server. Try again?");

  const load = async () => { A = await D.api("academy"); return A; };
  const course = async (c) => C[c] || (C[c] = await D.api(`academy/course/${c}`));
  const stateOf = (c) => D.api(`academy/state/${c}`);
  const current = () => { // the course you worked on last, or the first open one
    const ids = Object.keys(A.courses), open = ids.filter((i) => !A.courses[i].passed);
    return (open.length ? open : ids).sort((a, b) => (A.courses[b].last || 0) - (A.courses[a].last || 0))[0];
  };
  const hrefOf = (c, x) => !x ? `#/course/${c}` : x.kind === "lesson" ? `#/a/${c}/${x.ref}/${x.part || "start"}` : x.kind === "homework" ? `#/hw/${c}/${x.ref}`
    : x.kind === "report" ? `#/report/${c}/${x.ref}` : x.kind === "project" ? `#/project/${c}` : `#/test/${c}/${x.kind}/${x.ref}`;
  const crumbs = (...xs) => `<nav class="abar" aria-label="Where you are"><button type="button" class="btn ghost small" data-all>All lessons</button><div class="crumbs">${xs.map(([label, href]) => href ? `<a href="${href}">${e(label)}</a>` : `<span>${e(label)}</span>`).join("<span>/</span>")}</div></nav>`;
  const page = (nav, lab) => { D.setNav(nav); D.lessonPage(!!lab); if (lab) { D.showTab("lesson"); D.setTerm(lab); } };

  // ---------- questions, used by quizzes, tests, exams and quick study ----------
  const mix = (xs) => { const o = xs.slice(); for (let i = o.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [o[i], o[j]] = [o[j], o[i]]; } return o; };
  const qHtml = (q, i, all, shuffle) => `<fieldset class="aq" data-q="${i}"><legend><span class="aq-n">${i + 1}</span><div>${md(q.q)}</div></legend>
    ${q.typed ? `<input class="ain mono" type="text" aria-label="Your answer" placeholder="Type your answer" autocapitalize="off" autocomplete="off" autocorrect="off" spellcheck="false">`
      : (shuffle === true ? mix(q.choices.map((c, j) => [c, j])) : q.choices.map((c, j) => [c, j])).map(([c, j]) => `<label class="choice"><input type="radio" name="q${i}" value="${j}"><span>${t(c)}</span></label>`).join("")}
    <div class="aq-why" hidden></div></fieldset>`;
  const readAnswers = (box) => $$(".aq", box).map((f) => { const x = $(".ain", f); if (x) return x.value.trim() || null; const r = $("input:checked", f); return r ? +r.value : null; });
  const putAnswers = (box, a) => $$(".aq", box).forEach((f, i) => { if (a[i] == null) return; const x = $(".ain", f); if (x) x.value = a[i]; else { const r = $(`input[value="${a[i]}"]`, f); if (r) r.checked = true; } });
  const showResults = (box, res) => $$(".aq", box).forEach((f, i) => {
    const r = res[i], why = $(".aq-why", f), pick = $("input:checked", f), x = $(".ain", f);
    $$(".choice", f).forEach((c) => { const j = +$("input", c).value; c.classList.toggle("right", r.answer === j); c.classList.toggle("wrong", !r.right && !!pick && +pick.value === j); });
    if (x) x.classList.toggle("bad", !r.right);
    why.hidden = false; why.className = "aq-why " + (r.right ? "ok" : "bad");
    why.innerHTML = r.why ? `<b>${r.right ? "Right." : "Not quite."}</b> ${!r.right && r.show ? `A good answer: <code>${e(r.show)}</code>. ` : ""}${t(r.why)}`
      : r.right ? "<b>Right.</b>" : "<b>Not yet.</b> Look it up in the lesson, then try again.";
  });
  const locked = (box) => $$("input", box).forEach((x) => { x.disabled = true; });

  // ---------- the plan: six stages, and where you are ----------
  const PLAN = () => A.programs[0];
  const hoursOf = (x) => x.hours.learn + x.hours.project + x.hours.test;
  const pathOf = (x) => x.course && A.courses[x.course] && A.courses[x.course].path;
  const planState = () => { let sum = 0; return PLAN().stages.map((x, i) => { const p = pathOf(x), h = hoursOf(x); sum += h; return { ...x, n: i + 1, h, upto: sum, p, share: p ? p.share : 0, done: !!(p && p.passed) }; }); };
  const hoursDone = (xs) => xs.reduce((n, x) => n + x.share * x.h, 0);
  const weeks = (h) => [9, 12, 16].map((w) => `${Math.ceil(h / w)} weeks at ${w}`).join(", ");
  const topicLinks = (ids) => (ids || []).map((m) => { const x = D.course().modules.find((z) => z.id === m); return x ? `<a href="#/t/${m}">${e(x.title)}</a>` : ""; }).filter(Boolean).join(", ");
  const lessonLinks = (ids) => (ids || []).map((k) => { const x = D.course().modules.flatMap((m) => m.lessons.map((l) => [`${m.id}/${l.id}`, l.title])).find((z) => z[0] === k); return x ? `<a href="#/l/${k}">${e(x[1])}</a>` : ""; }).filter(Boolean).join(", ");
  const stageWord = (x) => x.done ? "Done" : x.p ? (x.share ? `${Math.round(100 * x.share)}%` : "Open") : "Not written yet";
  const program = async () => {
    page("program"); await load();
    const p = PLAN(), xs = planState(), now = xs.find((x) => !x.done) || xs[xs.length - 1], c = current();
    const proj = (x) => p.projects.filter((z) => z.stage === x.id).map((z, i) => `Project ${p.projects.indexOf(z) + 1}: ${e(z.title)}`).join(", ");
    const stage = (x) => `<details class="acourse ${x.p ? "open" : ""}" ${x === now ? "open" : ""}><summary><span class="mono">${x.n}</span><b>${e(x.title)}</b><span class="${x.done ? "ayes" : "muted"}">${stageWord(x)} · ${x.h} h</span></summary>
      <p>${e(x.about)}</p><p class="fine">When you've passed its test, you can:</p><ul class="alist fine">${x.can.map((z) => `<li>${e(z)}</li>`).join("")}</ul>
      <p class="muted fine">Lessons and labs ${x.hours.learn} h${x.hours.project ? ` · project ${x.hours.project} h` : ""} · test and practice ${x.hours.test} h${proj(x) ? ` · ${proj(x)}` : ""}</p>
      ${x.p ? `${bar(x.share, x.done)}<p class="muted fine">${x.p.lessons_done} of ${x.p.lessons} lessons. ${x.p.items_done} of ${x.p.items} things in all.</p><a class="btn small" href="#/course/${x.course}">Open the stage</a>` : `<p class="fine">It's written when you get close. Want a look? These short lessons are open: ${topicLinks(x.topics)}.</p>`}</details>`;
    const mile = (m) => `<div class="amile"><b>${e(m.title)}: ${m.hours} hours</b><span class="muted">${e(m.roles.join(" · "))}</span></div>`;
    view().innerHTML = `<h1 class="page-title">${e(p.title)}</h1><p class="sub">${e(p.subtitle)}.</p>
      ${nextCard(c, A.courses[c].next)}
      <p><a href="#/graduation">See what's left until you can apply, and your four projects</a></p>
      <div class="acourses">${xs.map((x) => stage(x) + p.milestones.filter((m) => m.after === x.id).map(mile).join("")).join("")}</div>
      <h2>After that, if you like</h2><p class="muted">Optional, in any order. None of it is needed to finish, and the lessons are open now.</p>
      <ul class="alessons atracks">${p.tracks.map((x) => `<li><span class="arow"><span><b>${e(x.title)}</b><small class="muted">${e(x.about)}</small><small>${[x.course ? `<a href="#/course/${x.course}">${e(A.courses[x.course].title)}</a>` : "", lessonLinks(x.lessons), topicLinks(x.topics)].filter(Boolean).join(", ")}</small></span></span></li>`).join("")}</ul>
      <p class="anote">${e(p.note)}</p>`;
  };

  // ---------- the finish line: hours, milestones, projects ----------
  const graduation = async () => {
    page("graduation"); await load();
    const p = PLAN(), xs = planState(), did = hoursDone(xs), passed = xs.filter((x) => x.done).length, repos = A.repos || {};
    const mile = (m) => { const upto = xs.findIndex((x) => x.id === m.after) + 1, part = xs.slice(0, upto), got = hoursDone(part), left = m.hours - got, ok = part.every((x) => x.done), ps = p.projects.filter((z) => part.some((x) => x.id === z.stage));
      return `<section class="amilestone"><h2>${e(m.title)}</h2><p>${e(m.about)}</p><p class="akv"><b>${Math.round(got)} of ${m.hours} hours</b><span class="muted">${part.filter((x) => x.done).length} of ${upto} stages</span></p>${bar(got / m.hours, ok)}
        ${ok ? "" : `<p class="muted fine">About ${Math.ceil(left)} hours to go: ${weeks(left)} hours a week.</p>`}
        <p><b>Jobs to look for:</b> ${e(m.roles.join(", "))}.</p><p class="fine">You're ready when:</p><ul class="alist fine">${m.ready.map((z) => `<li>${e(z)}</li>`).join("")}</ul>
        <details class="more"><summary>What you can do by then</summary><ul class="alist">${part.flatMap((x) => x.can).map((z) => `<li>${e(z)}</li>`).join("")}</ul></details></section>`; };
    const card = (x, i) => { const st = xs.find((z) => z.id === x.stage), url = repos[x.id] || "";
      return `<section class="card aproj"><p class="muted fine">Project ${i + 1} · Stage ${st.n}, ${st.hours.project} hours</p><h3>${e(x.title)}</h3><p>${e(x.about)}</p>
        <p class="fine">What's in the repository <code>${e(x.repo)}</code>:</p><ul class="alist fine">${x.make.map((z) => `<li>${e(z)}</li>`).join("")}</ul>
        ${x.lessons ? `<p class="muted fine">Parts you can already practice: ${lessonLinks(x.lessons)}.</p>` : ""}
        <p class="fine ${st.done ? "ayes" : "muted"}">${st.p ? stageWord(st) : `The full project comes with Stage ${st.n}.`}</p>
        <form class="arepo" data-repo="${x.id}"><label>Your GitHub link <input class="ain" type="url" inputmode="url" value="${e(url)}" placeholder="https://github.com/you/${e(x.repo)}"></label><div class="row"><button class="btn small ghost">Save link</button>${url ? `<a class="btn small ghost" href="${e(url)}" target="_blank" rel="noopener">Open it</a>` : ""}<span class="result" role="status"></span></div></form></section>`; };
    view().innerHTML = `<h1 class="page-title">Finish line</h1><p class="sub">${Math.round(did)} of ${p.hours} hours, ${passed} of ${xs.length} stages. Four projects to show.</p>
      ${p.milestones.map(mile).join("")}
      <h2>Your four projects</h2><p class="muted">One app that grows. Each project builds on the one before it, and ends up on your GitHub.</p><div class="aprojs">${p.projects.map(card).join("")}</div>
      <p class="anote">${e(p.note)} A stage counts when you've passed its test on your server.</p>`;
    on("[data-repo]", "submit", async (f, ev) => { ev.preventDefault(); const out = $(".result", f); try { const z = await D.api("academy-repo", { project: f.dataset.repo, url: $("input", f).value }); out.className = "result " + (z.ok ? "ok" : "bad"); out.textContent = z.ok ? (z.url ? "Saved." : "Removed.") : z.error; } catch (_) { fail(); } });
  };

  // ---------- the record: studied, practiced, mastered, remembered ----------
  const record = async () => {
    page("record"); await load();
    const ids = Object.keys(A.courses), qs = {};
    await Promise.all(ids.map(async (c) => { qs[c] = await D.api(`quick/${c}`); }));
    const tick = (x) => x ? '<b class="ayes">Yes</b>' : '<span class="muted">Not yet</span>';
    view().innerHTML = `<h1 class="page-title">Your record</h1>
      <p class="sub">A grade says how you did in tests. These columns say what's really yours.</p>
      <dl class="words card"><div><dt>Studied</dt><dd>You watched, read and passed the quizzes.</dd></div><div><dt>Practiced</dt><dd>You did every lab, and the server checked it.</dd></div>
        <div><dt>Mastered</dt><dd>A week or more after the module test, you proved it again with no hints.</dd></div><div><dt>Remembered</dt><dd>Quick study items you still knew after more than two weeks.</dd></div></dl>
      ${ids.map((c) => { const s = A.courses[c], m = qs[c].memory, now = Date.now() / 1000;
        return `<h2>${e(s.code)} ${e(s.title)}</h2><p class="muted">${s.path ? (s.path.passed ? "Stage test passed" : `Stage test not passed yet · ${s.path.lessons_done} of ${s.path.lessons} lessons`) : s.passed ? "Passed" : "Not passed yet"}${s.now == null ? "" : ` · full course grade so far ${Math.round(s.now)}% (${s.letter_now})`}${(() => { const bs = D.state().game.bosses.filter((b) => b.course === c); return bs.length ? ` · <a href="#/bosses">${bs.filter((b) => b.beaten).length} of ${bs.length} bosses beaten</a>` : ""; })()}</p>
        <div class="tbl"><table class="arec"><thead><tr><th>Module</th><th>Studied</th><th>Practiced</th><th>Mastered</th><th>Remembered</th></tr></thead><tbody>
        ${s.modules.map((x) => `<tr><td><a href="#/course/${c}/modules">${e(x.title)}</a></td><td>${tick(x.studied)}</td><td>${tick(x.practiced)}</td>
          <td>${x.mastered ? `<b class="ayes">${day(x.mastered)}</b>` : x.mastery_from ? (x.mastery_from <= now ? `<a href="#/test/${c}/mastery/${x.id}">Take the check</a>` : `<span class="muted">Opens ${day(x.mastery_from)}</span>`) : '<span class="muted">Not yet</span>'}</td>
          <td class="muted">${m[x.id].known} of ${m[x.id].of}</td></tr>`).join("")}</tbody></table></div>`; }).join("")}
      <p class="anote">${e(PLAN().note)}</p>`;
  };

  // ---------- every lesson, and what's done ----------
  /* A video you've gone past is skipped, not in the way (the server's _left has the same rule). */
  const left = (p) => PARTS.filter(([k]) => !p.includes(k) && !(k === "watch" && ["read", "do", "prove"].some((z) => p.includes(z))));
  const key_ = (c, id) => `${c}/${id}`;
  const partFor = (p) => (left(p)[0] || PARTS.find(([k]) => !p.includes(k)) || PARTS[0])[0];
  const lessonList = (c, co, st, all) => {
    const nx = st.next, lessons = co.modules.flatMap((m) => m.lessons), has = (l) => st.parts[l.id] || [];
    const skipped = lessons.filter((l) => has(l).length && !has(l).includes("watch") && !left(has(l)).some(([k]) => k === "watch"));
    const row = (l) => { const p = has(l), todo = left(p), here = nx && nx.kind === "lesson" && nx.ref === l.id, full = p.length === PARTS.length;
      const word = full ? "Done" : !todo.length ? "Done, video left" : p.length ? `Left: ${PARTS.filter(([k]) => !p.includes(k)).map(([, n]) => n).join(", ")}` : "Not started";
      return `<li class="${here ? "here" : ""}"><a href="${here ? hrefOf(c, nx) : `#/a/${c}/${l.id}`}"><span><b>${e(l.title)}</b><small class="muted">${here ? "<strong>You're here</strong> · " : ""}<span data-find>${e(window.Career.name(key_(c, l.id), ""))}</span> · ${l.base} min${l.watch.length ? " + videos" : ""} · ${window.Career.xpWord(key_(c, l.id))}</small></span>
        <span class="astat"><span class="${todo.length ? "muted" : "ayes"}">${word}</span><span class="adots" aria-hidden="true">${PARTS.map(([k]) => `<i class="${p.includes(k) ? "on" : ""}"></i>`).join("")}</span></span></a></li>`; };
    const extra = (l) => !!(co.path && co.path.optional[l.id]), P = co.path, sdone = st.path && st.path.passed;
    const shelf = (xs) => xs.length ? `<details class="aextra"><summary>${plural(xs.length, "optional extra")}</summary><ul class="alessons">${xs.join("")}</ul></details>` : "";
    return `${skipped.length ? `<details class="amod askip"><summary><b>Videos to catch up on</b><span class="muted">${skipped.length}</span></summary><p class="muted">You skipped these. They don't hold you back, so watch them whenever you like.</p>
        <ul class="alessons">${skipped.map((l) => `<li><a href="#/a/${c}/${l.id}/watch"><span><b>${e(l.title)}</b><small class="muted">${l.watch.map((v) => e(v.title)).join(" · ")}</small></span><span class="muted">Watch</span></a></li>`).join("")}</ul></details>` : ""}
      ${co.modules.map((m, i) => { const ms = st.modules[m.id], core = m.lessons.filter((l) => !extra(l)), ok = ms.core;
        const test = `<li><a href="#/test/${c}/test/${m.id}"><span><b>Module test</b><small class="muted">10 questions, 80% to pass</small></span><span class="${ms.test ? "ayes" : "muted"}">${ms.test ? "Passed" : "Not taken"}</span></a></li>`;
        const hws = P ? co.homework.filter((h) => h.after === m.id && P.homework.includes(h.id)).map((h) => { const n = h.tasks.filter((x) => st.tasks[`h:${h.id}#${x.id}`]).length; return `<li><a href="#/hw/${c}/${h.id}"><span><b>Homework: ${e(h.title)}</b><small class="muted">about ${h.minutes} min</small></span><span class="${n === h.tasks.length ? "ayes" : "muted"}">${n === h.tasks.length ? "Done" : `${n} of ${h.tasks.length}`}</span></a></li>`; }).join("") : "";
        return `<details class="amod" ${all || (nx && m.title === nx.module) ? "open" : ""}><summary><span class="mono muted">${i + 1}</span><b>${e(m.title)}</b><span class="${ok === ms.core_of ? "ayes" : "muted"}">${ok} of ${ms.core_of} done${ms.test ? " · test passed" : ""}${ms.mastered ? " · mastered" : ""}</span></summary>
          <p>${t(m.about || "")}</p><ul class="alessons">${core.map(row).join("")}${P ? "" : test}${hws}${window.Career.bossRow(c, m.id)}</ul>${P ? shelf([...m.lessons.filter(extra).map(row), test]) : ""}</details>`; }).join("")}${P ? `<ul class="alessons"><li class="${nx && nx.kind === "stage" ? "here" : ""}"><a href="#/test/${c}/stage/${P.test.id}"><span><b>${e(P.test.title)}</b><small class="muted">${P.test.goals} goals · ${P.test.minutes} min · take it any time</small></span><span class="${sdone ? "ayes" : "muted"}">${sdone ? "Passed" : "Not passed yet"}</span></a></li></ul>` : ""}`;
  };

  /* The lesson finder: search, this course's lessons, and the topic lessons. The Lessons page shows it, and every
     "All lessons" button opens the same thing over the page you're on. */
  const finderHtml = (c, co, st, pane, all) => `<input type="search" class="ain afind" placeholder="Find a lesson, like permissions or docker" aria-label="Find a lesson" autocomplete="off" spellcheck="false">
    <div class="aswitch" role="group" aria-label="Which lessons">${[["course", co.title], ["topics", "Short courses"]].map(([k, n]) => `<button type="button" data-pane="${k}" aria-pressed="${k === pane}">${e(n)}</button>`).join("")}</div>
    <div data-panel="course" ${pane === "course" ? "" : "hidden"}>${lessonList(c, co, st, all)}</div><div data-panel="topics" ${pane === "topics" ? "" : "hidden"}>${window.Play.topicList()}</div>
    <p class="muted" data-none hidden>No lesson matches that. Try a shorter word.</p>`;
  const wireFinder = (box, pane) => {
    const show = (all) => { $$("[data-panel]", box).forEach((p) => { p.hidden = !all && p.dataset.panel !== pane; }); $$("[data-pane]", box).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.pane === pane))); };
    const groups = $$("details.amod", box), was = groups.map((d) => d.open);
    on("[data-pane]", "click", (b) => { pane = b.dataset.pane; $(".afind", box).value = ""; find(""); }, box);
    const find = (q) => {
      q = q.trim().toLowerCase(); show(!!q); let hits = 0;
      groups.forEach((d, k) => { const name = $("summary b", d).textContent.toLowerCase().includes(q); let n = 0;
        $$("li", d).forEach((li) => { const ok = !q || name || `${$("b", li).textContent} ${($("[data-find]", li) || { textContent: "" }).textContent}`.toLowerCase().includes(q); li.hidden = !ok; if (ok) n++; });
        d.hidden = !!q && (!n || d.classList.contains("askip")); d.open = q ? !d.hidden : was[k]; if (!d.hidden) hits += n; });
      $("[data-none]", box).hidden = !q || hits > 0;
    };
    $(".afind", box).addEventListener("input", (ev) => find(ev.target.value));
  };
  let drawer = null;
  const closeList = () => { if (drawer) { drawer.remove(); drawer = null; } };
  const openList = async () => {
    const h = location.hash.split("/"), topic = /^(t|m|l|boss|c|topics)$/.test(h[1]); let c, co, st;
    try { if (!A) await load(); c = current(); [co, st] = await Promise.all([course(c), stateOf(c)]); } catch (_) { return fail(); }
    closeList(); const d = drawer = document.createElement("dialog"), pane = topic ? "topics" : "course"; d.className = "adrawer"; d.setAttribute("aria-label", "All lessons");
    const me0 = topic ? (h[1] === "l" ? `#/l/${h[2]}/${h[3]}` : `#/t/${h[2]}`) : h[1] === "a" ? `#/a/${h[2]}/${h[3]}` : null;
    d.innerHTML = `<div class="adrawer-top"><b>All lessons</b><button type="button" class="btn ghost small" data-close>Close</button></div>${finderHtml(c, co, st, pane)}`;
    const me = me0 && $$("li a", d).find((a) => { const x = a.getAttribute("href"); return !a.closest(".askip") && (x === me0 || x.startsWith(me0 + "/")); });
    if (me) { me.closest("details").open = true; if (h[1] === "a" || h[1] === "l") me.setAttribute("aria-current", "page"); }
    document.body.append(d); d.showModal(); wireFinder(d, pane);
    d.addEventListener("click", (ev) => { if (ev.target === d || ev.target.closest("[data-close], a")) closeList(); });
    d.addEventListener("close", () => { if (drawer === d) closeList(); });
    if (me) me.scrollIntoView({ block: "center" });
  };
  const lessonsPage = async (pane) => {
    page("lessons"); await load(); const c = current(), [co, st] = await Promise.all([course(c), stateOf(c)]), nx = st.next;
    view().innerHTML = `<h1 class="page-title">Lessons</h1>${nextCard(c, nx)}${finderHtml(c, co, st, pane)}
      <p><a href="#/course/${c}/work">Homework and exams</a> · <a href="#/course/${c}/grades">Grades</a> · <a href="#/program">The plan</a></p>`;
    wireFinder(view(), pane);
  };
  const nextCard = (c, nx) => nx ? `<a class="anext" href="${hrefOf(c, nx)}"><span><small>${nx.kind === "lesson" ? `${nx.started ? "Carry on" : "Next mission"} · ${e(nx.title)}` : `Next · ${e(nx.module)}`}</small><b>${e(nx.kind === "lesson" ? window.Career.name(key_(c, nx.ref), nx.title) : nx.title)}</b>${nx.kind === "lesson" ? `<span class="muted">${window.Career.xpWord(key_(c, nx.ref))}</span>` : ""}</span><span class="btn">${nx.kind === "lesson" ? (nx.started ? "Carry on" : "Start") : "Open"}</span></a>` : "";

  // ---------- every course on one page: click one, and its lessons show ----------
  const coursesPage = async () => {
    page("courses"); await load();
    const card = (x) => `<a class="ccard" href="${x.href}"><b>${e(x.title)}</b><span class="muted">${e(x.about)}</span><span class="cfoot">${bar(x.of ? x.done / x.of : 0, true)}<small class="${x.done === x.of ? "ayes" : "muted"}">${x.done === x.of ? "Done" : x.begun || x.done ? `${x.done} of ${x.of} lessons done` : `${x.of} lessons`}</small></span></a>`;
    const full = Object.entries(A.courses).map(([id, x]) => { const p = x.path; return { href: `#/course/${id}`, title: x.title, about: p ? "Stage 1 of the plan, with extra lessons and exams if you want them." : "", done: p ? p.lessons_done : x.done, of: p ? p.lessons : x.lessons, begun: x.started }; });
    const short = window.Play.courseCards();
    view().innerHTML = `<h1 class="page-title">Courses</h1><p class="sub">Click a course to see all its lessons, what you've done and what's next. <a href="#/program">The plan</a> shows which ones you need.</p>
      <h2>In the plan now</h2><div class="cgrid">${full.map(card).join("")}</div>
      <h2>Short courses</h2><p class="muted">Small lessons on one subject. They're all optional: a first look at a later stage, or something to look up.</p><div class="cgrid">${short.map(card).join("")}</div>`;
  };

  // ---------- a course ----------
  const TABS = [["modules", "Lessons"], ["work", "Homework and exams"], ["grades", "Grades"], ["syllabus", "Syllabus"]];
  const coursePage = async (c, tab) => {
    tab = tab || "modules"; if (!A) await load(); if (!A.courses[c]) return D.notFound();
    page("courses");
    const [co, st] = await Promise.all([course(c), stateOf(c)]);
    const P = co.path, g = st.grades, mod = (id) => co.modules.find((m) => m.id === id), nx = st.next;
    const head = `${crumbs(["Courses", "#/courses"], [co.title])}<p class="mono muted acode">${P ? (() => { const x = planState().find((z) => z.course === c); return x ? `Stage ${x.n} · about ${x.h} hours` : ""; })() : e(co.code)}</p><h1 class="page-title">${e(co.title)}</h1><p class="sub">${e(co.subtitle)}</p>
      ${P && st.path.passed ? `<p class="anote ok">You passed the stage test. Stage done.</p>` : ""}${g.passed ? `<p class="anote ok">You passed the full course with ${g.letter}${g.tested_out ? ", by testing out" : ""}.</p>` : ""}
      ${nextCard(c, nx)}
      <nav class="atabs" aria-label="Course pages">${TABS.map(([k, n]) => `<a href="#/course/${c}/${k}" ${k === tab ? 'aria-current="page"' : ""}>${n}</a>`).join("")}</nav>`;
    let body = "";
    if (tab === "syllabus") {
      body = `${P ? `<p class="anote">This page describes the full course: every lesson, two exams and a final project. Your plan needs less: ${st.path.lessons} of the lessons, two homeworks, the bosses and the stage test. The rest is there if you want it.</p>` : ""}<div class="prose">${md(co.about)}</div>
        <h2>What you'll be able to do</h2><ul class="alist">${co.objectives.map((o) => `<li>${t(o)}</li>`).join("")}</ul>
        <p><b>Before you start:</b> ${e(co.prerequisites)}</p>
        <h2>How each lesson works</h2><p>Every lesson has five parts on the same idea. You can stop after any of them, and carry on later.</p>
        <dl class="words card">${PARTS.map(([k, n]) => `<div><dt>${n}</dt><dd>${PART_ABOUT[k][0].toUpperCase() + PART_ABOUT[k].slice(1)}.</dd></div>`).join("")}</dl>
        <h2>How it's graded</h2><div class="tbl"><table><thead><tr><th>Work</th><th>Share</th><th></th></tr></thead><tbody>${co.grading.map((x) => `<tr><td><b>${e(x.title)}</b></td><td>${x.weight}%</td><td class="muted">${e(x.note || "")}</td></tr>`).join("")}</tbody></table></div>
        <ul class="alist">${co.rules.map((r) => `<li>${e(r)}</li>`).join("")}</ul>
        <h2>Plan</h2><p>${e(co.schedule_note)}</p><div class="tbl"><table><tbody>${co.schedule.map(([w, ids]) => `<tr><td class="muted anow">${e(w)}</td><td>${ids.split(" ").map((i) => mod(i) ? e(mod(i).title) : i === "project" ? "Final project" : e((co.exams.find((x) => x.id === i) || {}).title || i)).join(", ")}</td></tr>`).join("")}</tbody></table></div>
        <h2>What you need besides this page</h2><p>Nothing. There are no books to buy and no pages to read somewhere else. Only the videos come from outside, and they play right in the lesson.</p>
        <h2>What this course is based on</h2><p>We compared the topics with these courses, to be sure that nothing important is missing. You don't have to look at them.</p><ul class="alist">${co.compare.map((x) => `<li>${e(x.title)}</li>`).join("")}</ul>`;
    } else if (tab === "modules") {
      body = lessonList(c, co, st);
    } else if (tab === "work") {
      const best = (k, r) => Math.max(-1, ...st.attempts.filter((x) => x.kind === k && x.ref === r && x.submitted).map((x) => x.score));
      const row = (href, title, small, right) => `<li><a href="${href}"><span><b>${e(title)}</b><small class="muted">${small}</small></span><span class="muted">${right}</span></a></li>`;
      const after = (id) => `after ${e(mod(id).title)}`, must = (h) => P && P.homework.includes(h.id);
      const hw = (h) => { const n = h.tasks.filter((x) => st.tasks[`h:${h.id}#${x.id}`]).length; return row(`#/hw/${c}/${h.id}`, h.title, `${after(h.after)} · about ${h.minutes} min`, `${n}/${h.tasks.length}`); };
      body = `<p>Nothing here has a date. Each one fits after the module that's named.</p>
        ${P ? `<h2>In your plan</h2><ul class="alessons">${co.homework.filter(must).map(hw).join("")}${row(`#/test/${c}/stage/${P.test.id}`, P.test.title, `${P.test.goals} goals · ${P.test.minutes} min`, st.path.passed ? "Passed" : "")}</ul>` : ""}
        <h2>${P ? "Optional homework" : "Homework"}</h2><ul class="alessons">${co.homework.filter((h) => !must(h)).map(hw).join("")}</ul>
        ${co.bosses.length ? `<h2>Boss challenges</h2><p class="muted">${P ? "They're in your plan. " : ""}They don't change your grade. They're on your record, and they raise your rank.</p><ul class="alessons">${co.bosses.map((b) => window.Career.bossRow(c, b.after)).join("")}</ul>` : ""}
        ${P ? '<p class="muted">Below is the rest of the full course. All of it is optional.</p>' : ""}<h2>Lab reports</h2><ul class="alessons">${co.reports.map((r) => row(`#/report/${c}/${r.id}`, r.title, `${after(r.after)} · at least ${r.words} words`, (st.reports[r.id] || {}).handed ? "Handed in" : (st.reports[r.id] || {}).text ? "Draft" : "")).join("")}</ul>
        <h2>Exams</h2><ul class="alessons">${co.exams.map((x) => { const b = best("exam", x.id); return row(`#/test/${c}/exam/${x.id}`, x.title, `${after(x.after)} · ${x.minutes} min · ${x.questions} questions and ${x.goals} goals`, b >= 0 ? `Best ${pct(b)}` : ""); }).join("")}</ul>
        <h2>Final project</h2><ul class="alessons">${row(`#/project/${c}`, co.project.title, "at the end of the course", `${co.project.tasks.filter((x) => st.tasks[`p#${x.id}`]).length}/${co.project.tasks.length}`)}</ul>`;
    } else {
      body = `${P ? '<p class="anote">These are grades for the full course. Your plan only needs the stage test.</p>' : ""}<div class="agrade"><div><b>${g.now == null ? "–" : Math.round(g.now) + "%"}</b><span class="muted">${g.now == null ? "Nothing graded yet" : `${g.letter_now}, for what you've handed in so far`}</span></div><div><b>${Math.round(g.final)}%</b><span class="muted">if you stopped today, with the rest as zero. You need ${co.pass}.</span></div></div>
        <div class="agr">${g.rows.map((r) => `<details><summary><b>${e(r.title)}</b><span class="muted">${r.weight}% of the grade · ${r.done}/${r.of} done</span><b>${pct(r.now)}</b></summary>
          <ul>${r.items.map((x) => `<li><span>${e(x.title)}</span><span class="${x.score == null ? "muted" : ""}">${pct(x.score)}</span></li>`).join("")}</ul></details>`).join("")}</div>
        <p class="muted">Your best result counts, and you can take everything again. <a href="#/record">See your whole record</a></p>`;
    }
    view().innerHTML = head + body;
  };

  // ---------- a lesson: five parts, one at a time ----------
  const lesson = async (c, id, part) => {
    const [co, st] = await Promise.all([course(c), stateOf(c)]);
    const l = L[`${c}/${id}`] || (L[`${c}/${id}`] = await D.api(`academy/lesson/${c}/${id}`));
    const have = st.parts[id] || [];
    if (!part) part = partFor(have);
    if (!PARTS.some(([k]) => k === part)) return D.notFound();
    const labPart = part === "start" || part === "do";
    page("lessons", labPart ? "campus" : null);
    D.api("academy-place", { course: c, lesson: id, part }).catch(() => {});
    const opt = co.path ? co.path.optional[id] : null, every = co.modules.flatMap((x) => x.lessons);
    const m = co.modules.find((x) => x.id === l.module), all = opt ? every : every.filter((z) => !(co.path && co.path.optional[z.id])), i = PARTS.findIndex(([k]) => k === part);
    const at = all.findIndex((z) => z.id === id), hop = (l2, word) => l2 ? `<a href="#/a/${c}/${l2.id}" title="${e(l2.title)}">${word}</a>` : `<span class="muted">${word}</span>`;
    view().innerHTML = `<nav class="abar only" aria-label="Lessons"><button type="button" class="btn ghost small" data-all>All lessons</button><span class="muted">${opt ? "Optional" : `Lesson ${at + 1} of ${all.length}`}</span><span class="ahop">${hop(all[at - 1], "Previous")}${hop(all[at + 1], "Next")}</span></nav>
      <p class="muted fine amodname">${e(m.title)}</p>
      ${opt ? `<p class="anote">An extra, not part of your plan. ${e(opt)}</p>` : ""}
      ${window.Career.brief(key_(c, id), l.title, l.base, `${plural(l.lab.tasks.length, "lab task")}${l.watch.length ? ", videos extra" : ""}`)}
      <nav class="aparts" aria-label="Parts of this lesson">${PARTS.map(([k, n]) => `<a href="#/a/${c}/${id}/${k}" ${k === part ? 'aria-current="step"' : ""} class="${have.includes(k) ? "done" : ""}">${n}${have.includes(k) ? "<span> done</span>" : ""}</a>`).join("")}</nav>
      <p class="muted fine aabout">Part ${i + 1} of 5: ${PART_ABOUT[part]} · ${part === "do" ? D.course().rates.lab * l.lab.tasks.length : D.course().rates[part === "prove" ? "quiz" : "part"]} XP</p><div id="apart"></div>`;
    const x = { c, id, l, st, co, m, have, box: $("#apart"), part, next: PARTS[i + 1] && PARTS[i + 1][0], after: all[all.findIndex((z) => z.id === id) + 1] };
    ({ start: partStart, watch: partWatch, read: partRead, do: partDo, prove: partProve })[part](x);
  };
  const goNext = (x) => x.next ? `<a class="btn" href="#/a/${x.c}/${x.id}/${x.next}">Go on to ${PARTS.find((p) => p[0] === x.next)[1]}</a>` : "";

  const partStart = (x, to) => {
    const { l, box } = x, total = l.steps.length, pos = Math.min(x.pos == null ? (x.st.steps[x.id] || 0) : x.pos, total);
    const cmd = (s, i) => s.run ? `<div class="walk-run"><div class="walk-cmd"><code>${e(s.run)}</code><button type="button" class="btn small" data-run="${e(s.run)}" data-ran="${i}">Run</button></div>
        ${(s.parts || []).length ? `<dl class="parts">${s.parts.map(([a, b]) => `<div><dt><code>${e(a)}</code></dt><dd>${t(b)}</dd></div>`).join("")}</dl>` : ""}</div>` : "";
    const step = (s, i) => {
      const inner = `<div class="prose">${md(s.say)}</div>${cmd(s, i)}
        ${s.see ? `<div class="walk-see prose" data-see="${i}" ${i < pos ? "" : "hidden"}><p class="walk-label">What you should see</p>${md(s.see)}</div>` : ""}
        ${s.ask && i >= pos ? `<div class="aask" data-ask="${i}"><p class="walk-label">Check yourself</p>${md(s.ask.q)}${(s.ask.choices || []).map((o, j) => `<button type="button" class="choice abtn" data-pick="${j}"><span>${t(o)}</span></button>`).join("")}<div class="aq-why" hidden></div></div>` : ""}`;
      return i < pos ? `<details class="walk-step card done" data-step="${i}"><summary>${t(s.title)}</summary>${inner}</details>`
        : `<div class="walk-step card" data-step="${i}"><p class="walk-label">Step ${i + 1} of ${total}</p><h2 class="walk-title">${t(s.title)}</h2>${inner}
          <div class="row walk-next"><button type="button" class="btn" data-next="${i}">${i + 1 < total ? "Next step" : "Finish this part"}</button>${s.see && s.run ? `<button type="button" class="btn ghost small" data-peek="${i}">What should I see?</button>` : ""}</div></div>`;
    };
    const intro = `<div class="idea"><p class="idea-big">${t(l.big)}</p><p class="idea-like">${t(l.like)}</p>${l.needs ? `<p class="muted fine">${t(l.needs)}</p>` : ""}</div>
      <details class="drawer" ${pos ? "" : "open"}><summary>New words</summary><dl class="words">${l.words.map(([a, b]) => `<div><dt>${t(a)}</dt><dd>${t(b)}</dd></div>`).join("")}</dl></details>
      <details class="drawer"><summary>What you'll be able to do</summary><ul class="alist">${l.goals.map((g) => `<li>${t(g)}</li>`).join("")}</ul></details>`;
    box.innerHTML = `${intro}<div class="walk">${l.steps.slice(0, pos + 1).map(step).join("")}</div>
      ${pos >= total ? `<div class="adone"><p><b>That's the start.</b> You've used it yourself. Now see how someone else explains it.</p>${goNext(x)}</div>` : ""}`;
    if (to != null) { const el = $(`[data-step="${to}"]`, box) || $(".adone", box); if (el) el.scrollIntoView({ behavior: "smooth", block: "start" }); }
    const see = (i) => { const s = $(`[data-see="${i}"]`, box); if (s) s.hidden = false; };
    on("[data-ran]", "click", (b) => see(b.dataset.ran), box);
    on("[data-peek]", "click", (b) => { see(b.dataset.peek); b.remove(); }, box);
    on("[data-pick]", "click", (b) => { const a = b.closest("[data-ask]"), q = l.steps[+a.dataset.ask].ask, ok = +b.dataset.pick === q.answer, w = $(".aq-why", a);
      $$("[data-pick]", a).forEach((z) => z.classList.remove("right", "wrong")); b.classList.add(ok ? "right" : "wrong"); w.hidden = false; w.className = "aq-why " + (ok ? "ok" : "bad"); w.innerHTML = `<b>${ok ? "Right." : "Not quite."}</b> ${ok ? t(q.why) : "Look at the step again, and try another one."}`; }, box);
    on("[data-next]", "click", async (b) => { b.disabled = true; try { const r = await D.api("academy-step", { course: x.c, lesson: x.id, step: +b.dataset.next }); x.pos = r.pos; if (r.done) await D.refresh(); partStart(x, r.pos); } catch (_) { b.disabled = false; fail(); } }, box);
  };

  const player = (v, c, id) => `<section class="avid"><h2>${e(v.title)}</h2><p class="muted fine">${e(v.by)}${v.to ? ` · ${mins(v.to - (v.from || 0))}` : ""}${v.from ? `, from ${Math.floor(v.from / 60)}:${String(v.from % 60).padStart(2, "0")}` : ""}</p>
    <p>${t(v.why)}</p>
    <div class="aframe"><iframe loading="lazy" title="${e(v.title)}" src="https://www.youtube-nocookie.com/embed/${v.yt}?rel=0${v.from ? `&start=${v.from}` : ""}${v.to ? `&end=${v.to}` : ""}" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div>
    ${v.look && v.look.length ? `<p class="walk-label">While you watch, look for</p><ul class="alist">${v.look.map((z) => `<li>${t(z)}</li>`).join("")}</ul>` : ""}
    <p class="fine muted"><a href="https://www.youtube.com/watch?v=${v.yt}${v.from ? `&t=${v.from}s` : ""}" target="_blank" rel="noopener">Open on YouTube</a> · <button type="button" class="alink" data-flag="${v.yt}" data-c="${c}" data-l="${id}">This video is broken or bad</button></p></section>`;
  const flags = (box) => on("[data-flag]", "click", async (b) => { try { await D.api("academy-flag", { course: b.dataset.c, lesson: b.dataset.l, yt: b.dataset.flag }); b.replaceWith("Noted. It's on the list to replace."); } catch (_) { fail(); } }, box);
  const markPart = (x, label) => { const b = $("[data-mark]", x.box); if (b) b.addEventListener("click", async () => { b.disabled = true; try { await D.api("academy-part", { course: x.c, lesson: x.id, part: x.part }); await D.refresh(); location.hash = x.have.includes(x.next) ? `#/course/${x.c}/modules` : `#/a/${x.c}/${x.id}/${x.next}`; } catch (_) { b.disabled = false; fail(); } }); };
  const partWatch = (x) => {
    const main = x.l.watch.filter((v) => !v.extra), more = x.l.watch.filter((v) => v.extra);
    x.box.innerHTML = `${main.map((v) => player(v, x.c, x.id)).join("")}
      ${more.length ? `<details class="drawer"><summary>Another view, if you want one</summary>${more.map((v) => player(v, x.c, x.id)).join("")}</details>` : ""}
      <div class="adone">${x.have.includes("watch") ? `${goNext(x)}<p class="fine muted">Marked as watched. <button type="button" class="alink" data-unwatch>I haven't watched it yet</button></p>`
        : `<div class="row"><button type="button" class="btn" data-mark>I've watched it${x.have.includes("read") ? "" : ", go on to Read"}</button>${x.have.includes("read") ? "" : `<a class="btn ghost" href="#/a/${x.c}/${x.id}/read">Skip for now</a>`}</div>
          <p class="fine muted">Videos are optional. Skip it if you like: it goes on your list of videos to catch up on, and your place is kept.</p>`}</div>`;
    flags(x.box); markPart(x);
    on("[data-unwatch]", "click", async (b) => { b.disabled = true; try { await D.api("academy-part", { course: x.c, lesson: x.id, part: "watch", undo: true }); x.have = x.have.filter((k) => k !== "watch"); partWatch(x); } catch (_) { b.disabled = false; fail(); } }, x.box);
  };
  const partRead = (x) => {
    x.box.innerHTML = `<article class="aread">${x.l.pages.map((p) => `<h2>${t(p.title)}</h2><div class="prose">${md(p.body)}</div>`).join("")}</article>
      <div class="adone">${x.have.includes("read") ? goNext(x) : '<button type="button" class="btn" data-mark>I\'ve read it, go on to Do</button>'}</div>`;
    markPart(x);
  };

  // Tasks on the campus server: labs (with hints), homework and the project (without).
  const taskBox = (c, ref, tasks, st, el, done) => {
    const isDone = (k) => !!st.tasks[`${ref}#${k.id}`], used = {};
    el.innerHTML = `<div class="row abox"><span class="muted fine" data-ready>Getting your server ready…</span><button type="button" class="btn ghost small" data-again hidden>Prepare the files again</button><button type="button" class="btn ghost small open-term" data-term>Show terminal</button></div>
      ${tasks.map((k, i) => `<div class="card task ${isDone(k) ? "done" : ""}" data-t="${k.id}"><h3><span class="st">${isDone(k) ? "✓" : i + 1}</span>${t(k.title)}</h3><div class="prose">${md(k.text)}</div><div class="hints"></div>
        <div class="row"><button type="button" class="btn small" data-check>Check my work</button>${k.hints.length ? `<button type="button" class="btn ghost small" data-hint>Hint</button>` : ""}<span class="result" role="status"></span></div></div>`).join("")}`;
    const setup = async () => { const r = $("[data-ready]", el), a = $("[data-again]", el); a.hidden = true; r.textContent = "Getting your server ready…";
      try { const z = await D.api("academy-setup", { course: c, ref }); if (!r.isConnected) return; r.textContent = z.ok ? "Your server is ready. Work in the terminal, then check." : "The setup didn't work: " + z.out; } catch (_) { if (r.isConnected) r.textContent = "The setup didn't work. Try it again."; } a.hidden = false; };
    setup(); $("[data-again]", el).addEventListener("click", setup);
    $("[data-term]", el).addEventListener("click", () => { if (D.isPhone()) D.showTab("term"); });
    on("[data-t]", "click", async (box, ev) => {
      const k = tasks.find((z) => z.id === box.dataset.t), out = $(".result", box);
      if (ev.target.closest("[data-hint]")) { const n = used[k.id] = Math.min(k.hints.length, (used[k.id] || 0) + 1); $(".hints", box).innerHTML = k.hints.slice(0, n).map((h) => `<div class="hint"><span>${t(h)}</span></div>`).join(""); if (n >= k.hints.length) ev.target.closest("[data-hint]").remove(); return; }
      const b = ev.target.closest("[data-check]"); if (!b) return;
      b.disabled = true; out.className = "result"; out.textContent = "Looking at your server…";
      try {
        const r = await D.api("academy-check", { course: c, ref, task: k.id, hints: used[k.id] || 0 });
        out.className = "result " + (r.ok ? "ok" : "bad"); out.textContent = r.ok ? "That's right." : r.out || "Not yet.";
        if (r.ok) { box.classList.add("done"); $(".st", box).textContent = "✓"; st.tasks[`${ref}#${k.id}`] = 1; if (r.new) await D.refresh(); if (tasks.every(isDone)) done(); }
      } catch (_) { out.textContent = "The check didn't run. Try again."; }
      b.disabled = false;
    }, el);
    if (tasks.every(isDone)) done();
  };
  const partDo = (x) => {
    const seen = new Set(), known = x.l.steps.flatMap((s) => s.run ? s.parts || [] : []).filter(([a]) => !seen.has(a) && seen.add(a));
    const fresh = x.have.includes("start") ? x.l.steps.length - (x.st.steps[x.id] || 0) : x.l.steps.length;
    x.box.innerHTML = `${fresh > 0 ? `<p class="anote">Everything this lab needs is shown in Start, and ${x.have.includes("start") ? `${plural(fresh, "step")} there ${fresh === 1 ? "is" : "are"} new to you` : "you haven't finished it yet"}. <a href="#/a/${x.c}/${x.id}/start">Go to Start first</a></p>` : ""}
      <div class="prose">${md(x.l.lab.about)}</div>
      <details class="drawer"><summary>What you learned in this lesson</summary><dl class="parts">${known.map(([a, b]) => `<div><dt><code>${e(a)}</code></dt><dd>${t(b)}</dd></div>`).join("")}</dl><p class="fine"><a href="#/a/${x.c}/${x.id}/start">See the steps again</a></p></details>
      <div data-tasks></div><div class="adone" hidden><p><b>The lab is done.</b> Your server says so, not only you.</p>${goNext(x)}</div>
      ${x.have.includes("do") ? "" : `<p class="muted fine">No terminal at hand? <a href="#/a/${x.c}/${x.id}/prove">Do the quiz now</a>, and come back for the lab later.</p>`}`;
    taskBox(x.c, `l:${x.id}`, x.l.lab.tasks, x.st, $("[data-tasks]", x.box), () => { $(".adone", x.box).hidden = false; });
  };
  /* After a failed try: what you missed, where to look, and when the quiz opens again (the server decides, see _hold). */
  const quizHeld = (x, h, now) => {
    const skew = now - Date.now() / 1000, left_ = () => Math.ceil(h.until - (Date.now() / 1000 + skew));
    x.box.innerHTML = `<section class="card ahold"><h2>Look again first</h2><p>You missed ${h.missed.length === 1 ? "this one" : "these"}. Find the answer in the lesson, and say it in your own words before you come back.</p>
      <ul class="alist">${h.missed.map((i) => `<li>${t(x.l.quiz[i].q)}</li>`).join("")}</ul>
      <div class="row"><a class="btn" href="#/a/${x.c}/${x.id}/read">Read it again</a><a class="btn ghost" href="#/a/${x.c}/${x.id}/start">See the steps again</a></div><p class="muted fine" data-when role="status"></p></section>`;
    const when = $("[data-when]", x.box), show = () => { if (!when.isConnected) return clearInterval(clock); const s = left_();
      if (s <= 0 && h.reread) { clearInterval(clock); when.innerHTML = '<button type="button" class="btn small" data-retry>Try the quiz again</button>'; $("[data-retry]", when).addEventListener("click", () => { D.view.innerHTML = ""; lesson(x.c, x.id, "prove").catch(fail); }); return; }
      when.textContent = `${h.reread ? "You've looked at the lesson again." : "The quiz opens again when you've been back to the lesson."}${s > 0 ? ` Next try in ${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}.` : ""}`; };
    clearInterval(clock); show(); if (left_() > 0) clock = setInterval(show, 1000);
  };
  const partProve = (x) => {
    const nx = x.after, had = x.have.includes("prove");
    const held = x.st.hold[x.id];
    if (held) return quizHeld(x, held, x.st.now);
    x.box.innerHTML = `${had ? `<p class="anote ok">You passed this quiz. You can take it again.</p>` : ""}<form id="aquiz"><p>${x.l.quiz.length} questions. 80% passes. If you don't pass, you look at the lesson again before the next try.</p>${x.l.quiz.map((q, i) => qHtml(q, i, null, true)).join("")}<div class="row"><button class="btn">Check my answers</button><span class="result" role="status"></span></div></form>
      <div class="adone" ${had ? "" : "hidden"}><div data-complete></div><p class="walk-label">Remember</p><ul class="alist">${x.l.remember.map((r) => `<li>${t(r)}</li>`).join("")}</ul><div class="row" data-fin></div></div>`;
    const fin = async () => { const s = (await stateOf(x.c)), n = s.next, p = s.parts[x.id] || [], miss = left(p)[0], vid = !miss && !p.includes("watch");
      $("[data-complete]", x.box).innerHTML = miss ? "" : window.Career.complete(key_(x.c, x.id));
      $("[data-fin]", x.box).innerHTML = miss ? `<a class="btn" href="#/a/${x.c}/${x.id}/${miss[0]}">Still open here: ${miss[1]}</a>` : n ? `<a class="btn" href="${hrefOf(x.c, n)}">${n.kind === "lesson" ? `Next mission: ${e(window.Career.name(key_(x.c, n.ref), n.title))}` : `Next: ${e(n.title)}`}</a>` : `<a class="btn" href="#/graduation">See your finish line</a>`;
      if (vid) $("[data-fin]", x.box).insertAdjacentHTML("beforeend", `<a class="btn ghost" href="#/a/${x.c}/${x.id}/watch">Watch the video you skipped</a>`);
      if (miss && nx) $("[data-fin]", x.box).insertAdjacentHTML("beforeend", `<a class="btn ghost" href="#/a/${x.c}/${nx.id}">Next lesson</a>`); };
    if (had) fin();
    $("#aquiz").addEventListener("submit", async (ev) => {
      ev.preventDefault(); const f = ev.target, out = $(".result", f), a = readAnswers(f);
      if (a.some((z) => z == null)) { out.className = "result bad"; out.textContent = `${plural(a.filter((z) => z == null).length, "question")} without an answer.`; return; }
      try {
        const r = await D.api("academy-quiz", { course: x.c, lesson: x.id, answers: a }); if (r.held) return quizHeld(x, r.held, r.now); showResults(f, r.results);
        out.className = "result " + (r.passed ? "ok" : "bad"); out.textContent = `${pct(r.score)}. ${r.passed ? "Passed." : "You need 80%. They'll also come back in quick study."}`;
        if (r.hold) { locked(f); $("button", f).hidden = true; const next = document.createElement("div"); f.after(next); quizHeld({ ...x, box: next }, r.hold, r.now); next.scrollIntoView({ behavior: "smooth", block: "nearest" }); }
        if (r.passed) { await D.refresh(); await fin(); $(".adone", x.box).hidden = false; $(".adone", x.box).scrollIntoView({ behavior: "smooth", block: "nearest" }); }
      } catch (_) { fail(); }
    });
  };

  // ---------- homework, project, report ----------
  const homework = async (c, id) => {
    const [co, st] = await Promise.all([course(c), stateOf(c)]), h = co.homework.find((z) => z.id === id); if (!h) return D.notFound();
    page("program", "campus");
    view().innerHTML = `${crumbs([co.title, `#/course/${c}`], ["Homework and exams", `#/course/${c}/work`], ["Homework"])}<h1 class="page-title alt">${e(h.title)}</h1><p class="muted">About ${h.minutes} minutes. No hints. Each part you finish counts.</p><div class="prose">${md(h.about)}</div><div data-tasks></div>
      <div class="adone" hidden><p><b>All parts are done.</b></p><a class="btn" href="#/course/${c}">Back to the course</a></div>`;
    taskBox(c, `h:${id}`, h.tasks, st, $("[data-tasks]"), () => { $(".adone").hidden = false; });
  };
  const project = async (c) => {
    const [co, st] = await Promise.all([course(c), stateOf(c)]), p = co.project;
    page("program", "campus");
    view().innerHTML = `${crumbs([co.title, `#/course/${c}`], ["Homework and exams", `#/course/${c}/work`], ["Final project"])}<h1 class="page-title alt">${e(p.title)}</h1><div class="prose">${md(p.about)}${md(p.brief)}</div><h2>What the owner needs</h2><div data-tasks></div>
      <h2>The write-up</h2><div class="prose">${md(p.writeup)}</div><div class="adone" hidden><p><b>Every goal is met.</b> Keep the runbook. It belongs in your portfolio.</p><a class="btn" href="#/course/${c}">Back to the course</a></div>`;
    taskBox(c, "p", p.tasks, st, $("[data-tasks]"), () => { $(".adone").hidden = false; });
  };
  const report = async (c, id) => {
    const [co, st] = await Promise.all([course(c), stateOf(c)]), r = co.reports.find((z) => z.id === id); if (!r) return D.notFound();
    page("program");
    const saved = st.reports[id] || {}, texts = {}; let dirty = false;
    (saved.text || "").split(/^## /m).forEach((s) => { const k = s.indexOf("\n"); if (k > 0) texts[s.slice(0, k).trim()] = s.slice(k + 1).trim(); });
    view().innerHTML = `${crumbs([co.title, `#/course/${c}`], ["Homework and exams", `#/course/${c}/work`], ["Lab report"])}<h1 class="page-title alt">${e(r.title)}</h1><div class="prose">${md(r.about)}</div>
      <form id="arep">${r.sections.map((s, i) => `<label class="asec"><b>${e(s.title)}</b><span class="muted">${t(s.ask)}</span><textarea class="ain" rows="6" data-s="${i}">${e(texts[s.title] || "")}</textarea></label>`).join("")}
      <p class="muted fine"><span data-words></span> · <span data-saved>${saved.text ? "Saved" : "It saves by itself while you write"}</span></p>
      <h2>Mark it yourself</h2><p>Read your report once more, as if a stranger had written it. Be honest: the marks count for the grade, but the real use is seeing what's missing.</p>
      ${r.rubric.map((x, i) => `<label class="arub"><span>${t(x.text)}</span><select data-m="${i}" aria-label="Points"><option value="">Points</option>${Array.from({ length: x.points + 1 }, (_, k) => `<option value="${k}" ${saved.handed && saved.marks[i] === k ? "selected" : ""}>${k} of ${x.points}</option>`).join("")}</select></label>`).join("")}
      <div class="row"><button class="btn">${saved.handed ? "Hand it in again" : "Hand it in"}</button><span class="result" role="status"></span></div></form><div data-sample></div>`;
    const f = $("#arep"), text = () => r.sections.map((s, i) => `## ${s.title}\n${$(`[data-s="${i}"]`, f).value.trim()}`).join("\n\n");
    const words = () => $$("[data-s]", f).reduce((n, z) => n + (z.value.trim() ? z.value.trim().split(/\s+/).length : 0), 0);
    const count = () => { $("[data-words]", f).textContent = `${words()} words, at least ${r.words}`; }; count();
    const save = async () => { if (!dirty) return; dirty = false; const body = text(); try { await D.api("academy-report", { course: c, ref: id, text: body }); const s = $("[data-saved]"); if (s) s.textContent = "Saved"; } catch (_) { dirty = true; const s = $("[data-saved]"); if (s) s.textContent = "Not saved. Check your connection."; } };
    let timer; on("[data-s]", "input", () => { dirty = true; $("[data-saved]", f).textContent = "Saving…"; count(); clearTimeout(timer); timer = setTimeout(save, 1200); }, f);
    saver = () => { clearTimeout(timer); save(); };
    const sample = async () => { const s = await D.api(`academy/sample/${c}/${id}`); $("[data-sample]").innerHTML = `<h2>A good example</h2><p class="muted">Compare. What does it say that yours doesn't, and the other way around?</p><div class="card prose">${md(s.sample)}</div>`; };
    if (saved.handed) sample().catch(() => {});
    f.addEventListener("submit", async (ev) => { ev.preventDefault(); const out = $(".result", f), m = $$("[data-m]", f).map((z) => z.value); out.className = "result bad";
      if (words() < r.words) { out.textContent = `You have ${words()} words, and it needs at least ${r.words}.`; return; } if (m.includes("")) { out.textContent = "Give yourself points for every line first."; return; }
      try { const z = await D.api("academy-report", { course: c, ref: id, text: text(), hand: true, marks: m.map(Number) }); if (!z.ok) { out.textContent = z.error; return; } dirty = false; out.className = "result ok"; out.textContent = "Handed in. A good example is below."; await D.refresh(); await sample(); } catch (_) { fail(); } });
  };

  // ---------- tests and exams ----------
  const testIntro = async (c, kind, ref) => {
    page("program");
    const [co, st] = await Promise.all([course(c), stateOf(c)]), m = co.modules.find((z) => z.id === ref), x = co.exams.find((z) => z.id === ref), bo = kind === "boss" && co.bosses.find((z) => z.id === ref), sg = kind === "stage" && co.path && co.path.test.id === ref && co.path.test;
    if (kind === "stage" ? !sg : kind === "boss" ? !bo : kind === "exam" ? !x : !m || !["test", "mastery"].includes(kind)) return D.notFound();
    const title = sg ? sg.title : bo ? bo.title : kind === "exam" ? x.title : `${kind === "test" ? "Module test" : "Mastery check"}: ${m.title}`, old = st.attempts.filter((a) => a.kind === kind && a.ref === ref && a.submitted);
    const open = st.attempts.find((a) => a.kind === kind && a.ref === ref && !a.submitted && (!a.due || a.due + 120 > st.now)), ms = kind === "mastery" && st.modules[ref], wait = ms && (!ms.mastery_from || ms.mastery_from > st.now);
    const facts = sg ? [`${sg.goals} goals on your server. No questions to click through`, `${sg.minutes} minutes. The clock keeps running if you close the page`, `${sg.pass}% to pass, so one goal may fail`, "A check only says met or not met, like at work", "Every try has new values. Your best result counts"] : bo ? [`${plural(bo.goals.length, "goal")} on your server. Each is worth the same, and you need all of them`, "No hints and no steps. But a check tells you what it still sees wrong", `No time limit. It takes about ${bo.minutes} minutes`, `${D.course().rates.boss} XP, and it counts for your rank. Your grade stays as it is`, "Every try has new values, so you can do it again"] : kind === "exam" ? [`${x.questions} questions, and ${x.goals} goals on your server`, `${x.minutes} minutes. The clock keeps running if you close the page`, `${Math.round(x.pass * 100)}% to pass. Questions count 60%, goals 40%`, "You can take it again, with other questions and values. Your best result counts"]
      : kind === "test" ? ["7 questions on this module, and 3 on earlier ones", "No time limit", "80% to pass. Each try has new questions"] : ["6 questions, and one task on your server", "No hints", "You need 80%, and the task has to work"];
    const about = sg ? sg.about : bo ? bo.about : kind === "exam" ? x.about : kind === "test" ? "A look back at the whole module, before you go on." : "You passed the test a while ago. This shows whether it stayed.";
    view().innerHTML = `${crumbs([co.title, `#/course/${c}`], [bo ? "Bosses" : sg ? "Stage" : kind === "exam" ? "Exams" : "Lessons", bo ? "#/bosses" : `#/course/${c}/${kind === "exam" ? "work" : "modules"}`], [title])}${bo ? `<p class="eyebrow">Boss of act ${co.bosses.indexOf(bo) + 1}: ${e(bo.act)}</p>` : ""}<h1 class="page-title alt">${e(title)}</h1><div class="prose">${md(about)}</div>${bo ? `<h2>The goals</h2><ol class="alist">${bo.goals.map((z) => `<li>${t(z)}</li>`).join("")}</ol><h2>How it works</h2>` : ""}<ul class="alist">${facts.map((z) => `<li>${z}</li>`).join("")}</ul>
      ${wait ? `<p class="anote">${ms.mastery_from ? `This opens on ${day(ms.mastery_from)}. The wait is the point: it shows what stayed.` : "Pass the module test first. This opens a week later."}</p>` : `<div class="row"><button type="button" class="btn" id="abegin">${open ? "Carry on" : old.length ? "Take it again" : "Begin"}</button><span class="result" role="status"></span></div>`}
      ${bo && !open ? '<p class="muted fine">You need a terminal for this, so do it at a computer.</p>' : ""}${(kind === "exam" || sg) && !open ? '<p class="muted fine">The goals need a terminal, so do this at a computer.</p>' : ""}
      ${old.length ? `<h2>Earlier tries</h2><ul class="alessons">${old.slice().reverse().map((a) => `<li><a href="#/attempt/${a.id}"><span><b>${pct(a.score)}</b><small class="muted">${day(a.submitted)}</small></span><span class="muted">Look at it</span></a></li>`).join("")}</ul>` : ""}`;
    const b = $("#abegin"); if (b) b.addEventListener("click", async () => { const out = $(".result"); b.disabled = true; out.textContent = kind === "test" ? "" : "Getting your server ready…"; try { const r = await D.api("academy-begin", { course: c, kind, ref }); if (r.error) { out.className = "result bad"; out.textContent = r.error; b.disabled = false; return; } location.hash = `#/attempt/${r.id}`; } catch (_) { b.disabled = false; out.textContent = ""; fail(); } });
  };
  const attemptPage = async (id) => {
    const a = await D.api(`academy/attempt/${id}`), key = `attempt-${id}`, co = await course(a.course);
    page("program", !a.submitted && a.goals.length ? "campus" : null);
    const skew = a.now - Date.now() / 1000;
    if (a.submitted) {
      try { localStorage.removeItem(key); } catch (_) {}
      const d = a.detail || {}, ok = a.score >= a.pass;
      view().innerHTML = `${crumbs([co.title, `#/course/${a.course}`], [a.title])}<h1 class="page-title alt">${a.kind === "boss" ? (ok ? "Boss beaten." : `${a.goals.filter((g) => g.done).length} of ${a.goals.length} goals. Not this time.`) : `${pct(a.score)}. ${ok ? "Passed." : "Not this time."}`}</h1>
        <p class="sub">${e(a.title)} · ${day(a.submitted)} · ${a.kind === "boss" ? `took ${mins(a.submitted - a.started)}` : `you need ${pct(a.pass)}`}${d.practical == null || a.kind === "boss" || a.kind === "stage" ? "" : ` · questions ${pct(d.written)}, goals ${pct(d.practical)}`}</p>
        ${d.late ? '<p class="anote">This was handed in after the time was up, so it counts as zero. You can take it again.</p>' : ""}
        ${a.goals.length ? `<h2>Goals</h2><ul class="alessons">${a.goals.map((g) => `<li><span class="arow"><b>${t(g.title)}</b><span class="${g.done ? "ayes" : "muted"}">${g.done ? "Met" : "Not met"}</span></span>${g.why ? `<p class="muted">${t(g.why)}</p>` : ""}</li>`).join("")}</ul>` : ""}
        ${a.kind === "stage" && a.score >= a.pass ? '<p class="anote ok">Stage done. Now explain two of your repairs out loud: what you saw, what you checked first, and why.</p>' : ""}${a.questions.length ? '<h2>Questions</h2><p class="muted">The ones you missed will also come back in quick study.</p>' : ""}<div id="aform">${a.questions.map(qHtml).join("")}</div>
        <div class="row"><a class="btn" href="#/course/${a.course}">Back to the course</a><a class="btn ghost" href="#/test/${a.course}/${a.kind}/${a.ref}">Take it again</a></div>`;
      putAnswers($("#aform"), a.answers); showResults($("#aform"), a.results); locked($("#aform")); return;
    }
    view().innerHTML = `<div class="aclock"><b>${e(a.title)}</b>${a.due ? '<span id="aleft" role="timer"></span>' : ""}</div>
      ${a.goals.length ? `<h2>Goals on your server</h2><p class="muted">Work in the terminal. ${a.kind === "boss" ? "You can do them in any order. A check tells you what it still sees wrong." : "A check only says met or not met."}</p>${a.goals.map((g, i) => `<div class="card task ${g.done ? "done" : ""}" data-g="${g.id}"><h3><span class="st">${g.done ? "✓" : i + 1}</span>${t(g.title)}</h3><div class="prose">${md(g.text)}</div><div class="row"><button type="button" class="btn small ghost" data-goal>Check</button><span class="result" role="status"></span></div></div>`).join("")}${a.questions.length ? "<h2>Questions</h2>" : ""}` : ""}
      <form id="aform">${a.questions.map(qHtml).join("")}<div class="row"><button class="btn">${a.kind === "boss" ? "Finish" : "Hand it in"}</button><span class="result" role="status"></span></div></form>`;
    const f = $("#aform"); let sure = false, sent = false;
    try { putAnswers(f, JSON.parse(localStorage.getItem(key) || "[]")); } catch (_) {}
    f.addEventListener("input", () => { sure = false; try { localStorage.setItem(key, JSON.stringify(readAnswers(f))); } catch (_) {} });
    on("[data-g]", "click", async (box, ev) => { const b = ev.target.closest("[data-goal]"); if (!b) return; const out = $(".result", box); b.disabled = true; out.textContent = "Looking…"; try { const r = await D.api("academy-goal", { id: a.id, goal: box.dataset.g }); out.className = "result " + (r.ok ? "ok" : "bad"); out.textContent = r.late ? "The time is up." : r.ok ? "Met." : r.out || "Not met."; box.classList.toggle("done", r.ok); } catch (_) { out.textContent = ""; fail(); } b.disabled = false; });
    const send = async () => { if (sent) return; sent = true; const out = $(".result", f); out.className = "result"; out.textContent = a.goals.length ? "Looking at your server one last time…" : "";
      try { await D.api("academy-submit", { id: a.id, answers: readAnswers(f) }); clearInterval(clock); await D.refresh(); if (location.hash === `#/attempt/${id}`) { await attemptPage(id); window.scrollTo(0, 0); } } catch (_) { sent = false; fail(); } };
    f.addEventListener("submit", (ev) => { ev.preventDefault(); const n = readAnswers(f).filter((z) => z == null).length, out = $(".result", f), un = a.kind === "boss" ? $$("[data-g]:not(.done)").length : 0;
      if (un && !sure) { sure = true; out.className = "result bad"; out.textContent = `${plural(un, "goal")} ${un === 1 ? "isn't" : "aren't"} met yet. Press again to stop here. Your next try starts from zero.`; return; } if (n && !sure) { sure = true; out.className = "result bad"; out.textContent = `${plural(n, "question")} without an answer. Press again to hand it in anyway.`; return; } send(); });
    if (a.due) { const tick = () => { const s = Math.round(a.due - (Date.now() / 1000 + skew)), el = $("#aleft"); if (!el) return clearInterval(clock); el.textContent = s > 0 ? `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")} left` : "Time's up"; el.classList.toggle("bad", s < 300); if (s <= 0) { clearInterval(clock); send(); } }; tick(); clock = setInterval(tick, 1000); }
  };

  // ---------- quick study ----------
  const KIND = { card: "Flashcard", piece: "Command", quiz: "Question", command: "Type it", scenario: "What would you do?", idea: "Quick lesson" };
  const MENU = [["daily", "Today's question", "1 question"], ["ideas", "Quick lessons", "one idea at a time"], ["cards", "Flashcards", "words and what they mean"], ["quiz", "Mini quiz", "6 questions"], ["commands", "Command practice", "read them, type them"], ["scenarios", "What would you do?", "real situations"], ["listen", "Listen", "short explanations, read aloud"], ["videos", "Short videos", "under 11 minutes"]];
  const menu = (q, mod) => `<div class="qmenu">${MENU.map(([k, n, s]) => `<a href="#/quick/${k}${mod && k !== "daily" ? "/" + mod : ""}"><b>${n}</b><small>${k === "daily" && q.daily_done ? "done for today" : s}</small></a>`).join("")}</div>`;
  const olds = `<h2>From before</h2><div class="qmenu"><a href="#/feed"><b>Feed</b><small>cards to scroll, all of DevOps</small></a><a href="#/reps"><b>Easy reps</b><small>one tap each, while music's on</small></a><a href="#/review"><b>Quiz review</b><small>from the topic lessons</small></a></div>`;
  const hardList = (c, q) => q.hard.length ? `<h2>Still hard for you</h2><ul class="alessons">${q.hard.map((h) => `<li><a href="#/a/${c}/${h.lesson}/read"><span><b>${e(h.title)}</b><small class="muted">${plural(h.n, "thing")} you've missed more than once. Read it again?</small></span></a></li>`).join("")}</ul>` : "";
  const coming = (c, q) => { const xs = q.coming.now.map((z) => [z, z.part && z.part[0] ? `${z.part[0]} of ${z.part[1]} done` : "ready for you"]).concat(q.coming.next.map((z) => [z, `after ${plural(z.left, "more lesson")}`])).slice(0, 4);
    return xs.length ? `<ul class="alessons">${xs.map(([z, s]) => `<li><a href="${hrefOf(c, z)}"><span><b>${e(z.title)}</b><small class="muted">${s}</small></span></a></li>`).join("")}</ul>` : '<p class="muted">Nothing left to hand in.</p>'; };
  const suggest = (q) => `<a class="anext" href="#/quick/${q.suggest.mode}"><span><small>About 5 minutes</small><b>${e(q.suggest.title)}</b><span class="muted">${e(q.suggest.about)}</span></span><span class="btn">Start</span></a>`;

  const quickHome = async () => {
    page("quick"); await load(); const c = current(), [q, co] = await Promise.all([D.api(`quick/${c}`), course(c)]);
    view().innerHTML = `<h1 class="page-title">Quick study</h1><p class="sub">For the bus, the sofa and the queue. It follows you through ${e(co.title)}, and brings back what you got wrong.</p>
      ${suggest(q)}${q.due && q.suggest.mode !== "review" ? `<p><a class="btn ghost" href="#/quick/review">Review ${plural(q.due, "thing")} that ${q.due === 1 ? "is" : "are"} due</a></p>` : ""}
      <p class="muted">${q.today ? `${q.today} answered today, ${q.today_ok} right.` : "Nothing yet today."} ${q.today < q.streak_at ? `${q.streak_at - q.today} more keep${q.streak_at - q.today === 1 ? "s" : ""} your streak going.` : "Today counts for your streak."}</p>
      <h2>Pick one yourself</h2>${menu(q)}
      <label class="apick">About one module only <select id="qmod"><option value="">Where I am now</option>${co.modules.map((m) => `<option value="${m.id}">${e(m.title)}</option>`).join("")}</select></label>
      ${hardList(c, q)}${olds}`;
    $("#qmod").addEventListener("change", (ev) => { $(".qmenu").outerHTML = menu(q, ev.target.value); });
  };

  const session = async (mode, mod) => {
    page("quick"); await load(); const c = current();
    if (mode === "listen") return listen(c, mod); if (mode === "videos") return shorts(c, mod);
    const name = mode === "five" ? "Five minutes" : mode === "review" ? "Review" : (MENU.find((m) => m[0] === mode) || [])[1]; if (!name) return D.notFound();
    const r = await D.api(`quick/${c}/session?mode=${mode}${mod ? `&module=${encodeURIComponent(mod)}` : ""}`), items = r.items, n = items.length, got = []; let i = 0, streak = false;
    if (!n) { view().innerHTML = `<h1 class="page-title alt">${name}</h1><p>${mode === "daily" ? "You've answered today's question. There's a new one tomorrow." : mode === "review" ? "Nothing is due right now. Things come back when you're about to forget them." : "Nothing here yet. Start the next lesson, and this fills up."}</p><p><a class="btn" href="#/quick">Back to quick study</a></p>`; return; }
    const box = view();
    const answer = async (it, body) => { try { return await D.api("quick-answer", { course: c, item: it.id, mode, ...body }); } catch (_) { fail(); return null; } };
    const frame = (it, inner) => { box.innerHTML = `<div class="qtop"><a href="#/quick" aria-label="Stop and go back">Stop</a>${bar(i / n, true)}<span class="mono">${i + 1}/${n}</span></div><div class="qcard"><p class="muted fine">${KIND[it.kind]} · ${e(it.from)}${it.struggling ? " · you've missed this before" : ""}${it.ahead ? " · from later on, so a guess is fine" : ""}</p>${inner}</div>`; window.scrollTo(0, 0); };
    const step = (ok) => { got.push([items[i], ok]); i++; i < n ? show() : end(); };
    const after = (it, r) => { streak = streak || r.streak_now; const w = document.createElement("div"); w.className = "qafter " + (r.ok ? "ok" : "bad"); w.setAttribute("role", "status");
      w.innerHTML = `<p><b>${r.ok ? "Right." : "Not quite."}</b> ${!r.ok && r.show ? `One good answer: <code>${e(r.show)}</code>. ` : ""}${t(r.why)}</p>${r.steps ? `<p class="walk-label">How it goes on from there</p><ol class="alist">${r.steps.map((s) => `<li>${t(s)}</li>`).join("")}</ol>` : ""}<div class="row"><button type="button" class="btn" data-go>Next</button>${!r.ok ? `<a class="fine" href="#/a/${c}/${it.lesson}/read">Read about it</a>` : ""}</div>`;
      $(".qcard").append(w); $("[data-go]", w).addEventListener("click", () => step(r.ok)); $("[data-go]", w).focus({ preventScroll: true }); w.scrollIntoView({ behavior: "smooth", block: "nearest" }); };
    const self = (it, a, b) => `<div class="qtwo"><button type="button" class="btn ghost" data-k="0">${a}</button><button type="button" class="btn" data-k="1">${b}</button></div>`;
    const selfOn = (it) => on("[data-k]", "click", async (b) => { $$("[data-k]").forEach((z) => { z.disabled = true; }); const r = await answer(it, { known: b.dataset.k === "1" }); if (!r) { $$("[data-k]").forEach((z) => { z.disabled = false; }); return; } streak = streak || r.streak_now; step(r.ok); });
    const show = () => {
      const it = items[i];
      if (it.kind === "card") { frame(it, `<p class="qfront">${t(it.front)}</p><p>Say what it means, in your own words. Then look.</p><button type="button" class="btn" data-flip>Show me</button>`);
        $("[data-flip]").addEventListener("click", (ev) => { ev.target.previousElementSibling.remove(); ev.target.outerHTML = `<p class="qback">${t(it.back)}</p>${self(it, "Didn't know it", "I knew it")}`; selfOn(it); }); $("[data-flip]").focus({ preventScroll: true }); return; }
      if (it.kind === "idea") { frame(it, `<h2 class="qh">${e(it.title)}</h2><p class="qbig">${t(it.big)}</p><p>${t(it.like)}</p><ul class="alist">${it.remember.map((z) => `<li>${t(z)}</li>`).join("")}</ul><p class="muted">Could you explain this to a friend?</p>${self(it, "Not yet", "Yes")}`); selfOn(it); return; }
      const pre = it.kind === "scenario" ? `<h2 class="qh">${e(it.title)}</h2><p>${t(it.setup)}</p>` : it.kind === "piece" ? `<div class="qcmd"><code>${e(it.cmd)}</code></div>` : "";
      if (it.typed) { frame(it, `${pre}<div class="qq">${md(it.q)}</div><form class="qtype"><input class="ain mono" aria-label="Your answer" autocapitalize="off" autocomplete="off" autocorrect="off" spellcheck="false" enterkeyhint="go"><div class="row"><button class="btn">Check</button><button type="button" class="btn ghost" data-dunno>I don't know</button></div></form>`);
        const f = $(".qtype"), go = async (v) => { $$("button,input", f).forEach((z) => { z.disabled = true; }); const r = await answer(it, { answer: v }); if (!r) { $$("button,input", f).forEach((z) => { z.disabled = false; }); return; } $(".row", f).remove(); after(it, r); };
        f.addEventListener("submit", (ev) => { ev.preventDefault(); const v = $("input", f).value.trim(); if (v) go(v); }); $("[data-dunno]", f).addEventListener("click", () => go("")); if (!D.isPhone()) $("input", f).focus(); return; }
      frame(it, `${pre}<div class="qq">${md(it.q)}</div>${it.choices.map((z, j) => `<button type="button" class="choice abtn" data-pick="${j}"><span>${t(z)}</span></button>`).join("")}`);
      on("[data-pick]", "click", async (b) => { $$("[data-pick]").forEach((z) => { z.disabled = true; }); const r = await answer(it, { answer: +b.dataset.pick }); if (!r) { $$("[data-pick]").forEach((z) => { z.disabled = false; }); return; } $$("[data-pick]").forEach((z, j) => { z.classList.toggle("right", j === r.answer); z.classList.toggle("wrong", z === b && !r.ok); }); after(it, r); });
    };
    const end = async () => { const ok = got.filter((g) => g[1]).length, miss = got.filter((g) => !g[1]).map((g) => g[0]); await D.refresh().catch(() => {});
      box.innerHTML = `<h1 class="page-title alt">${ok} of ${n}</h1><p class="sub">${miss.length ? "What you missed comes back soon. What you knew waits longer each time." : "All of them. They'll come back in a few days, to see if they stayed."}${streak ? " Today now counts for your streak." : ""}</p>
        ${miss.length ? `<h2>To look at again</h2><ul class="alessons">${miss.map((m) => `<li><a href="#/a/${c}/${m.lesson}/read"><span><b>${t(m.front || m.title || (m.kind === "piece" ? "`" + m.piece + "`" : m.q))}</b><small class="muted">${e(m.from)}</small></span></a></li>`).join("")}</ul>` : ""}
        <div class="row adone">${mode === "daily" ? "" : `<button type="button" class="btn" data-more>Another round</button>`}<a class="btn ghost" href="#/quick">Done</a></div>`;
      const b = $("[data-more]"); if (b) b.addEventListener("click", () => session(mode, mod)); };
    keyFn = (ev) => { if (ev.ctrlKey || ev.metaKey || ev.altKey || /^(INPUT|SELECT|TEXTAREA)$/.test(ev.target.tagName)) return; const b = $$("[data-pick]:not(:disabled)")[+ev.key - 1]; if (b) b.click(); };
    show();
  };

  const say = (s) => String(s).replace(/`([^`]*)`/g, " $1 ").replace(/\*+/g, "").replace(/\[([^\]]+)\]\([^)]*\)/g, "$1").replace(/~\//g, "home slash ").replace(/\s+/g, " ");
  const listen = async (c, mod) => {
    const { items } = await D.api(`quick/${c}/listen${mod ? `?module=${encodeURIComponent(mod)}` : ""}`), S = window.speechSynthesis; let i = 0, run = 0, on_ = false, rate = +(localStorage.getItem("sayRate") || 1);
    view().innerHTML = `${crumbs(["Quick study", "#/quick"], ["Listen"])}<h1 class="page-title alt">Listen</h1><p class="sub">The idea of each lesson, read aloud by your ${D.isPhone() ? "phone" : "computer"}. ${mod ? "" : "The newest is first."}</p>
      ${S ? `<div class="qlisten"><b data-now></b><div class="row"><button type="button" class="btn" data-play>Play</button><button type="button" class="btn ghost" data-skip>Skip</button><label class="fine">Speed <select data-rate>${[0.8, 1, 1.2, 1.5].map((r) => `<option ${r === rate ? "selected" : ""}>${r}</option>`).join("")}</select></label></div><p class="muted fine">Keep the screen on. Most phones stop the voice when it locks.</p></div>` : '<p class="anote">This browser can\'t read aloud. You can read them here.</p>'}
      ${items.map((x, k) => `<details class="amod" data-i="${k}"><summary><b>${e(x.title)}</b><span class="muted">${e(x.topic)}</span></summary>${x.text.map((z) => `<p>${t(z)}</p>`).join("")}</details>`).join("")}`;
    if (!S) return;
    const now = () => { if ($("[data-now]")) $("[data-now]").textContent = items[i] ? items[i].title : "That was all of them."; if ($("[data-play]")) $("[data-play]").textContent = on_ ? "Pause" : "Play"; };
    const read = (k) => { const my = ++run, x = items[i]; S.cancel(); if (!x) { on_ = false; i = 0; return now(); } now(); const texts = [x.title + ".", ...x.text];
      const line = (j) => { if (my !== run || !on_) return; if (j >= texts.length) { i++; return setTimeout(() => { if (my === run) read(0); }, 900); } const u = new SpeechSynthesisUtterance(say(texts[j])); u.lang = "en-US"; u.rate = rate; u.onend = () => { if (my === run) { at = j + 1; line(j + 1); } }; S.speak(u); }; line(k); };
    let at = 0; now();
    $("[data-play]").addEventListener("click", () => { on_ = !on_; if (on_) read(at); else { run++; S.cancel(); now(); } });
    $("[data-skip]").addEventListener("click", () => { i = (i + 1) % items.length; at = 0; if (on_) read(0); else now(); });
    $("[data-rate]").addEventListener("change", (ev) => { rate = +ev.target.value; localStorage.setItem("sayRate", rate); if (on_) read(at); });
    saver = () => { run++; on_ = false; S.cancel(); };
  };
  const shorts = async (c, mod) => {
    const { items } = await D.api(`quick/${c}/videos${mod ? `?module=${encodeURIComponent(mod)}` : ""}`), here = items.filter((v) => v.reached || mod), later = items.filter((v) => !v.reached && !mod);
    const row = (v, k) => `<details class="amod" data-v="${k}"><summary><b>${e(v.title)}</b><span class="muted">${mins(v.secs)} · ${e(v.by)}</span></summary><div data-p></div><p class="fine"><a href="#/a/${c}/${v.lesson}/watch">Part of the lesson: ${e(v.from_lesson)}</a></p></details>`;
    view().innerHTML = `${crumbs(["Quick study", "#/quick"], ["Short videos"])}<h1 class="page-title alt">Short videos</h1><p class="sub">The parts of the lectures that fit into a short break.</p>${here.map((v) => row(v, items.indexOf(v))).join("")}${later.length ? `<h2>From later lessons</h2>${later.map((v) => row(v, items.indexOf(v))).join("")}` : ""}`;
    $$("[data-v]").forEach((d) => d.addEventListener("toggle", () => { const p = $("[data-p]", d), v = items[+d.dataset.v]; p.innerHTML = d.open ? player({ ...v, look: [] }, c, v.lesson) : ""; flags(d); }));
  };

  // ---------- Home ----------
  /* The same order everywhere: your next lesson, how far you are, every lesson, then the short things. */
  const home = async (el) => {
    await load(); const c = current(), s = A.courses[c], [q, co, cs] = await Promise.all([D.api(`quick/${c}`), course(c), stateOf(c)]);
    if (!el.isConnected) return;
    const st = D.state().stats, nx = s.next, n = nx && nx.kind === "lesson" ? co.modules.flatMap((m) => m.lessons).find((l) => l.id === nx.ref) : null;
    const K = window.Career, isL = nx && nx.kind === "lesson", key = isL ? key_(c, nx.ref) : null, m = isL && K.mission(key);
    const next = nx ? `<a class="ahero" href="${hrefOf(c, nx)}"><span><small>${isL ? `${nx.started ? "Carry on" : "Next mission"} · ${e(nx.title)}` : `Next · ${e(nx.module)}`}</small><b>${e(m ? m.name : nx.title)}</b>${m ? `<span class="muted">${e(m.result)}</span><small class="kmeta"><span>${n ? `About ${n.base} min, videos extra` : ""}</span><span>${K.xpWord(key)}</span><span>Now: ${PARTS.find((p) => p[0] === nx.part)[1]}, ${PART_ABOUT[nx.part]}</span></small>` : ""}</span><span class="btn">${nx.started ? "Carry on" : "Start"}</span></a>` : `<p class="anote ok">You've finished everything that's written so far.</p>`;
    const hands = isL ? `#/a/${c}/${nx.ref}/${(cs.parts[nx.ref] || []).includes("start") || nx.part === "do" ? "do" : "start"}` : hrefOf(c, nx);
    const grade = `<p class="muted fine"><a href="#/course/${c}">${e(s.title)}</a>: ${s.path ? `${s.path.lessons_done} of ${s.path.lessons} lessons · <a href="#/graduation">${Math.round(hoursDone(planState()))} of the ${PLAN().milestones[0].hours} hours before you start applying</a>` : `${s.done} of ${s.lessons} lessons`}${st.streak > 1 ? ` · ${st.streak} days in a row` : ""}</p>`;
    const hello = st.lessons_done || s.parts ? "Welcome back." : "Let's start.";
    el.innerHTML = `<h1 class="page-title alt">${hello}</h1>${next}${K.status(key)}${K.todayList(q, hands)}${K.campaign(c, co, cs)}${grade}
      <h2>All lessons</h2>${lessonList(c, co, cs)}
      <h2>Tests and homework coming up</h2>${coming(c, q)}
      <p>Looking for something else? <a href="#/menu">See everything on this site</a></p>`;
  };

  const describe = (ev) => {
    if (ev.kind === "quick") return "Quick study";
    const [c, a, b] = ev.ref.split("/"), s = A && A.courses[c], n = s ? s.title : "Course", w = { boss: "Boss beaten", test: "Module test passed", stage: "Stage test passed", mastery: "Mastered a module", exam: "Exam passed", report: "Lab report handed in" }[a];
    if (w) return `${n}: ${w}`; if (a.includes("#")) return `${n}: ${a[0] === "h" ? "homework" : a[0] === "p" ? "project" : "lab"} task done`;
    return `${n}: ${(PARTS.find((p) => p[0] === b) || ["", "part"])[1]} done`;
  };

  const route = async (h) => {
    const [a, b, c, d] = h.split("/").map(decodeURIComponent);
    if (a === "courses") return coursesPage();
    if (a === "lessons") return lessonsPage(b === "topics" ? "topics" : "course");
    if (a === "program") return program(); if (a === "graduation") return graduation(); if (a === "record") return record();
    if (a === "quick") return b ? session(b, c || null) : quickHome();
    if (a === "attempt") return attemptPage(+b);
    try {
      if (a === "course") return await coursePage(b, c); if (a === "a") return await lesson(b, c, d);
      if (a === "hw") return await homework(b, c); if (a === "project") return await project(b);
      if (a === "report") return await report(b, c); if (a === "test") return await testIntro(b, c, d);
    } catch (x) { if (/ 404$/.test(x.message)) return D.notFound(); throw x; }
  };
  window.Academy = {
    mount(d) { D = d; document.addEventListener("click", (ev) => { if (ev.target.closest("[data-all]")) openList(); }); document.addEventListener("keydown", (ev) => { if (keyFn) keyFn(ev); }); addEventListener("pagehide", () => { if (saver) saver(); }); },
    is: (h) => /^(courses|lessons|program|graduation|record|quick|attempt|course|a|hw|project|report|test)(\/|$)/.test(h), route, home, describe,
    stop() { closeList(); clearInterval(clock); keyFn = null; if (saver) { saver(); saver = null; } },
  };
})();
