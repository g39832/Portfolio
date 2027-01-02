/* Quick study: a path of short stops, and a full-screen player with things to tap. Data: course/quick.py (/api/quick...).
   There's a path for every topic. #/quick opens the one you used last; #/quick/@<path>/... is a certain one:
   .../practice[/<module>]  .../next  .../s/<stop>  .../l/<lesson> (the path, with that lesson open)  .../<round>[/<module>].  academy.js routes here
   (Listen and Short videos are still in academy.js). */
(() => {
  "use strict";
  let D = null, P = null;                          // P: the player that's open
  const $ = (s, el) => (el || document).querySelector(s), $$ = (s, el) => [...(el || document).querySelectorAll(s)];
  const e = (s) => D.esc(s), t = (s) => D.inline(s), md = (s) => D.md(s).replace(/<button type="button" class="run".*?<\/button>/g, "");
  const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
  const mix = (xs) => { const o = xs.slice(); for (let i = o.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [o[i], o[j]] = [o[j], o[i]]; } return o; };
  const svg = (d) => `<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
  const TICK = svg('<path d="M5 12.5l4.5 4.5L19 7.5"/>'), CROSS = svg('<path d="M6 6l12 12M18 6L6 18"/>'), WEIGHT = svg('<path d="M6.5 7v10M17.5 7v10M3 10v4M21 10v4M6.5 12h11"/>');
  const goto = (h) => { location.hash = h; };
  const ROUNDS = { review: "Review", cards: "Words", quiz: "Questions", commands: "Commands", scenarios: "What would you do?" };

  let book = "linux1";                             // the path that's open
  const at = (rest) => `#/quick/@${book}${rest ? "/" + rest : ""}`;
  /* The full lesson a quick one was made from. */
  const full = (c, l, read) => c.startsWith("t-") ? `#/l/${c.slice(2)}/${l}` : `#/a/${c.replace(/-basics$/, "")}/${l}${read ? "/read" : ""}`;
  const tabs = (now) => `<nav class="qtabs" aria-label="Quick study"><a href="${at()}" ${now === "path" ? 'aria-current="page"' : ""}>${svg('<circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/><path d="M8 19h7a3.5 3.5 0 0 0 0-7H9a3.5 3.5 0 0 1 0-7h7"/>')}Path</a><a href="${at("practice")}" ${now === "practice" ? 'aria-current="page"' : ""}>${WEIGHT}Practice</a></nav>`;
  const shell = (html, now) => { D.setNav("quick"); D.lessonPage(false); document.body.classList.add("qhome"); D.view.innerHTML = `<div class="qwrap">${html}</div>${tabs(now)}`; };
  const head = (q) => { const s = D.state().stats; return `<div class="qstat"><span><b>${s.streak}</b> day${s.streak === 1 ? "" : "s"} in a row</span><span><b>${q.today}</b> answered today</span><span><b>${s.xp}</b> XP</span></div>`; };

  // ---------- the path ----------
  const SWAY = [0, 1, 1.6, 1, 0, -1, -1.6, -1];
  const ring = (f) => `<svg class="qring" viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="46"/><circle class="on" cx="50" cy="50" r="46" pathLength="100" stroke-dasharray="${Math.round(f * 100)} 100"/></svg>`;
  const ABOUT = { course: "Your plan", basics: "What you know already", topic: "All topics" };
  const pick = (q) => `<button type="button" class="qbook" data-books aria-haspopup="dialog"><span><small>Topic</small><b>${e(q.title)}</b></span><span class="qgo">Change</span></button>`;
  const books = (q, tail) => $("[data-books]").addEventListener("click", () => {
    const d = document.createElement("dialog"); d.className = "qsheet"; d.setAttribute("aria-labelledby", "qbooks-t");
    d.innerHTML = `<h2 id="qbooks-t">Pick a topic</h2><p>Every lesson has a quick version. Your place in the full lessons stays where it is.</p>${Object.keys(ABOUT).map((k) => { const xs = q.books.filter((b) => b.kind === k);
      return xs.length ? `<h3>${ABOUT[k]}</h3><ul class="qbooks">${xs.map((b) => `<li><a href="#/quick/@${b.id}${tail}" ${b.id === book ? 'aria-current="true"' : ""}><span><b>${e(b.title)}</b><small>${plural(b.lessons, "lesson")}${b.done ? ` · ${b.done} of ${b.of} stops done` : ""}${b.due ? ` · ${b.due} to bring back` : ""}</small></span>${b.done && b.done === b.of ? TICK : ""}</a></li>`).join("")}</ul>` : ""; }).join("")}`;
    d.addEventListener("click", (ev) => { if (ev.target === d || ev.target.closest("a")) d.close(); }); d.addEventListener("close", () => d.remove());
    document.body.append(d); d.showModal(); const on = $("[aria-current]", d); if (on) on.focus(); d.scrollTop = 0;
  });
  const home = async (c, open) => {
    const q = await D.api(`quick/${c}`), p = q.path, nx = p.next; let n = 0;
    const node = (id, title, sign, done, of, now, more) => `<li style="--x:${SWAY[n++ % SWAY.length]}"><button type="button" class="qnode ${done === of ? "done" : done ? "some" : ""} ${now ? "now" : ""}" data-node="${id}" ${now ? 'aria-current="step"' : ""} aria-label="${e(title)}, ${done} of ${of} stops done">${ring(done / of)}<span class="qdot" style="--n:${Math.max(2, sign.length)}">${done === of ? TICK : sign === "mix" ? WEIGHT : e(sign)}</span></button><span class="qname">${now ? "<em>You're here</em>" : ""}${e(title)}${more ? `<small>${more}</small>` : ""}</span></li>`;
    shell(`${head(q)}${pick(q)}
      ${q.due >= 5 ? `<a class="qdue" href="${at("review")}"><span><b>${plural(q.due, "thing")} to bring back</b><small>A short round before you forget them.</small></span><span class="qgo">Review</span></a>` : ""}
      ${p.units.map((u, i) => { const all = u.lessons.flatMap((l) => l.stops).concat(u.mix), done = all.filter((s) => s.done).length;
        return `<section class="qunit"><header><small>Unit ${i + 1} · ${done} of ${all.length} stops</small><h2>${e(u.title)}</h2></header><ol class="qpath">${u.lessons.map((l) => node(l.id, l.title, l.sign, l.stops.filter((s) => s.done).length, l.stops.length, nx && nx.lesson === l.id, l.optional ? "extra" : "")).join("")}${node(u.mix.id, "Everything mixed", "mix", +u.mix.done, 1, nx && nx.id === u.mix.id)}</ol></section>`; }).join("")}
      ${nx ? "" : '<p class="qend">You\'ve been everywhere on this path. Practice keeps it fresh.</p>'}`, "path");
    const sheet = (id) => {
      const u = p.units.find((x) => x.mix.id === id), l = p.units.flatMap((x) => x.lessons).find((x) => x.id === id), stops = u ? [u.mix] : l.stops;
      const go = (nx && stops.find((s) => s.id === nx.id)) || stops.find((s) => !s.done) || stops[0], fresh = !go.done;
      const d = document.createElement("dialog"); d.className = "qsheet"; d.setAttribute("aria-labelledby", "qsheet-t");
      d.innerHTML = `<h2 id="qsheet-t">${e(u ? `Mix: ${u.title}` : l.title)}</h2>${u ? "<p>Commands, questions and situations from the whole unit. Different each time.</p>" : `<ol>${stops.map((s) => `<li><a href="${at("s/" + s.id)}" class="${s.done ? "done" : s === go ? "now" : ""}"><i>${s.done ? TICK : ""}</i>${e(s.title)}</a></li>`).join("")}</ol>`}
        <a class="qmain" href="${at("s/" + go.id)}">${fresh ? (stops.some((s) => s.done) ? "Carry on" : "Start") : "Do it again"}</a>${u ? "" : `<a class="qalt" href="${full(c, id)}">Open the full lesson with the terminal</a>`}`;
      d.addEventListener("click", (ev) => { if (ev.target === d || ev.target.closest("a")) d.close(); }); d.addEventListener("close", () => d.remove());
      document.body.append(d); d.showModal();
    };
    $$("[data-node]").forEach((b) => b.addEventListener("click", () => sheet(b.dataset.node)));
    books(q, "");
    const mine = open && $(`[data-node="${CSS.escape(open)}"]`), now = mine || $(".qnode.now"); if (mine) sheet(open);
    if (now) requestAnimationFrame(() => requestAnimationFrame(() => now.scrollIntoView({ block: "center" })));
  };

  // ---------- practice ----------
  const practice = async (c, course, mod) => {
    const q = await D.api(`quick/${c}`), m = q.path.units, tail = mod ? "/" + mod : "";
    const mem = (u) => { const x = q.memory[u.id]; return `<li><div><b>${e(u.title)}</b><small>${x.known} of ${x.of} in long-term memory</small></div><div class="qmem"><i style="width:${100 * x.seen / x.of}%"></i><u style="width:${100 * x.known / x.of}%"></u></div></li>`; };
    const row = (href, a, b) => `<li><a href="${href}"><b>${a}</b><small>${b}</small></a></li>`;
    shell(`${head(q)}${pick(q)}<h1 class="qtitle">Practice</h1>
      ${q.due ? `<a class="qdue" href="${at("review")}"><span><b>${plural(q.due, "thing")} to bring back</b><small>What you missed, and what's fading.</small></span><span class="qgo">Review</span></a>` : `<p class="qnone">Nothing is due right now. Things come back when you're about to forget them.</p>`}
      <h2>Pick a round</h2><label class="qsel" ${m.length < 2 ? "hidden" : ""}>From <select><option value="">what I've reached</option>${m.map((u) => `<option value="${u.id}" ${u.id === mod ? "selected" : ""}>${e(u.title)}</option>`).join("")}</select></label>
      <ul class="qlist">${[["commands", "Commands", "Build them, read them"], ["cards", "Words", "What they mean"], ["quiz", "Questions", "From the lessons"], ["scenarios", "What would you do?", "Situations from real work"]].filter(([k]) => q.kinds[k]).map(([k, a, b]) => row(at(k + tail), a, b)).join("")}</ul>
      ${q.hard.length ? `<h2>Still hard for you</h2><ul class="qlist">${q.hard.map((h) => row(full(c, h.lesson, true), e(h.title), `${plural(h.n, "thing")} missed more than once. Read it again?`)).join("")}</ul>` : ""}
      <h2>Without answering</h2><ul class="qlist">${row(at("listen" + tail), "Listen", "The ideas, read aloud")}${c.startsWith("t-") ? "" : row(at("videos" + tail), "Short videos", "Under 11 minutes")}${row("#/feed", "Feed", "Cards to scroll, all of DevOps")}</ul>
      <h2>Other topics</h2><ul class="qlist">${row("#/reps", "Easy reps", "One tap each, while music's on")}${row("#/review", "Quiz review", "Missed in the topic lessons")}</ul>
      <h2>What's staying with you</h2><ul class="qmems">${m.map(mem).join("")}</ul>`, "practice");
    books(q, "/practice");
    $(".qsel select").addEventListener("change", (ev) => { history.replaceState(null, "", at("practice") + (ev.target.value ? "/" + ev.target.value : "")); const y = scrollY; practice(c, course, ev.target.value || null).then(() => scrollTo(0, y)); });
  };

  // ---------- the player ----------
  const find = (toks, pairs = []) => { // find takes its tests in any order, and options next to each other can be swapped
    const out = []; let run = [], inFind = false;
    const flush = () => { out.push(...run.sort().flat()); run = []; };
    toks.forEach((x) => { if (x === "find") inFind = true; if (/^(\||;|&&|\|\|)$/.test(x)) { flush(); inFind = false; }
      const last = run[run.length - 1]; if (last && last.length === 1 && pairs.some(([a, b]) => a === last[0] && b === x)) { last.push(x); return; }
      if (x[0] === "-" && x.length > 1 && !/^-(delete|exec|print0?|printf)$/.test(x)) run.push([x]); else if (inFind && run.length && x[0] !== "-" && run[run.length - 1].length === 1) run[run.length - 1].push(x); else { flush(); out.push(x); } });
    flush(); return out.join(" ");
  };
  const play = (c, o) => {
    close(); document.body.classList.add("qplaying"); const note = $("#knote"); if (note) note.classList.remove("on");      // nothing in front of the question
    const el = document.createElement("div"); el.className = "qp"; el.setAttribute("role", "main");
    el.innerHTML = `<div class="qp-top"><button type="button" class="qp-x" aria-label="Stop">${CROSS}</button><div class="qp-bar" role="progressbar" aria-label="How far you are" aria-valuemin="0" aria-valuemax="100"><i></i></div></div><div class="qp-body" tabindex="-1"></div><div class="qp-foot"></div>`;
    document.body.append(el);
    const body = $(".qp-body", el), foot = $(".qp-foot", el), bar = $(".qp-bar", el), todo = o.cards.slice(), total = todo.length, sent = [], began = Date.now(), missed = [];
    let done = 0, asked = 0, right = 0, key = null, over = false, lost = false;
    const me = P = { el, off: null };
    const alive = () => P === me;
    const fit = () => { const v = window.visualViewport; if (v) { el.style.height = v.height + "px"; el.style.top = v.offsetTop + "px"; } };
    if (window.visualViewport) { fit(); visualViewport.addEventListener("resize", fit); visualViewport.addEventListener("scroll", fit); }
    const onKey = (ev) => { if ($("dialog[open]") || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (ev.key === "Enter") { const b = $("[data-main]:not(:disabled)", foot); if (b && ev.target.tagName !== "BUTTON") { ev.preventDefault(); b.click(); } return; }
      if (ev.target.tagName !== "INPUT" && key && /^[1-9]$/.test(ev.key)) key(+ev.key - 1); };
    document.addEventListener("keydown", onKey);
    me.off = () => { document.removeEventListener("keydown", onKey); if (window.visualViewport) { visualViewport.removeEventListener("resize", fit); visualViewport.removeEventListener("scroll", fit); } el.remove(); document.body.classList.remove("qplaying"); };

    const leave = () => goto(o.back);
    $(".qp-x", el).addEventListener("click", () => { if (over || !done) return leave();
      const d = document.createElement("dialog"); d.className = "qsheet"; d.innerHTML = `<h2>Stop here?</h2><p>Your answers so far are saved. ${o.stop ? "The stop itself starts from the beginning next time." : ""}</p><button type="button" class="qmain" data-stay>Keep going</button><button type="button" class="qalt" data-leave>Stop</button>`;
      d.addEventListener("click", (ev) => { if (ev.target === d || ev.target.closest("[data-stay]")) d.close(); else if (ev.target.closest("[data-leave]")) { d.close(); leave(); } }); d.addEventListener("close", () => d.remove()); document.body.append(d); d.showModal(); });
    const main = (label, fn, dis) => { foot.className = "qp-foot"; foot.innerHTML = `<button type="button" class="qmain" data-main ${dis ? "disabled" : ""}>${label}</button>`; const b = $("[data-main]", foot); b.addEventListener("click", fn); return b; };
    const progress = () => { const p = Math.round(100 * done / total); $("i", bar).style.width = p + "%"; bar.setAttribute("aria-valuenow", p); };
    const post = (id, more) => { const p = D.api("quick-answer", { course: c, item: id, mode: o.mode, ...more }).catch((x) => { lost = true; throw x; }); p.catch(() => {}); sent.push(p); return p; };
    const next = () => { if (!alive()) return; progress(); todo.length ? show(todo.shift()) : end(); };

    /* An answer: the sheet at the bottom says if it was right and why. What was wrong comes back before the end, twice at most. Only the first try is kept. */
    const settle = (k, ok, more) => {
      if (!k.again) { asked++; if (ok) right++; else missed.push(k); if (k.id && k.form !== "type") post(k.id, { known: ok }); }
      if (ok || k.again > 1) done++; else todo.push({ ...k, again: (k.again || 0) + 1 });
      progress(); key = null; if (navigator.vibrate) navigator.vibrate(ok ? 12 : [30, 50, 30]);
      const why = (more && more.why) || k.why;
      main("Continue", next); foot.classList.add(ok ? "ok" : "bad");
      foot.insertAdjacentHTML("afterbegin", `<div class="qsay" role="status"><b>${ok ? TICK + "Right" : CROSS + "Not quite"}</b>${more && more.show && !ok ? `<p>A good answer:</p><pre>${e(more.show)}</pre>` : ""}${why ? `<p>${t(why)}</p>` : ""}${k.steps ? `<details><summary>How it goes on from there</summary><ol>${k.steps.map((s) => `<li>${t(s)}</li>`).join("")}</ol></details>` : ""}${!ok && k.lesson ? `<a href="${full(c, k.lesson, true)}">Read about it</a>` : ""}</div>`);
      $("[data-main]", foot).focus({ preventScroll: true });
    };
    const put = (k, label, inner) => { body.innerHTML = `<div class="qin">${label || k.again ? `<p class="qlabel">${k.again ? "Once more" : ""}${k.again && label ? " · " : ""}${label || ""}</p>` : ""}${inner}</div>`; body.scrollTop = 0; foot.className = "qp-foot"; foot.innerHTML = ""; key = null; };
    const code = (s) => `<pre class="qcode">${s}</pre>`;

    const FORMS = {
      say(k) {
        put(k, "", `${k.title ? `<h1>${e(k.title)}</h1>` : ""}${k.text ? `<div class="qtext">${md(k.text)}</div>` : ""}${k.like ? `<p class="qlike">${t(k.like)}</p>` : ""}${k.list ? `<ul class="qrem">${k.list.map((x) => `<li>${t(x)}</li>`).join("")}</ul>` : ""}`);
        main("Continue", () => { done++; next(); }).focus({ preventScroll: true });
      },
      run(k) { // a command, what each piece does, and what you'd see: like the terminal, but nothing really runs
        put(k, "", `${k.title ? `<h1>${e(k.title)}</h1>` : ""}${k.text ? `<div class="qtext">${md(k.text)}</div>` : ""}${code(`<span class="qps">$ </span>${e(k.cmd)}`)}<dl class="qparts">${k.parts.map(([a, b]) => `<div><dt>${e(a)}</dt><dd>${t(b)}</dd></div>`).join("")}</dl><div class="qsee" hidden><p class="qlabel">${k.fails ? "It goes wrong, on purpose" : "What you'd see"}</p>${md(k.see || "Nothing. No news is good news.")}</div>`);
        const b = main("Run it", () => { const s = $(".qsee", body); if (s.hidden) { s.hidden = false; b.textContent = "Continue"; s.scrollIntoView({ behavior: "smooth", block: "nearest" }); } else { done++; next(); } }); b.focus({ preventScroll: true });
      },
      pick(k) {
        const order = mix(k.choices.map((x, i) => [x, i])), isCode = order.every(([x]) => /^`[^`]+`$/.test(x));
        put(k, k.label, `${k.title ? `<h1>${e(k.title)}</h1>` : ""}${k.setup ? `<p class="qtext">${t(k.setup)}</p>` : ""}${k.code ? code(e(k.code)) : ""}<div class="qask">${md(k.q)}</div><div class="qopts ${isCode ? "code" : ""}">${order.map(([x]) => `<button type="button">${t(x)}</button>`).join("")}</div>`);
        const bs = $$(".qopts button", body); let shut = false;
        const go = (i) => { if (shut || !bs[i]) return; shut = true; const ok = order[i][1] === k.answer; bs.forEach((b, j) => { b.disabled = true; if (order[j][1] === k.answer) b.classList.add("right"); }); if (!ok) bs[i].classList.add("wrong"); settle(k, ok); };
        bs.forEach((b, i) => b.addEventListener("click", () => go(i))); key = go;
      },
      gap(k) {
        const order = mix(k.choices.map((x, i) => [x, i]));
        put(k, "Fill the gap", `<div class="qask"><p>${t(k.ask)}</p></div>${code(`${e(k.before)}<span class="qhole" aria-label="gap">    </span>${e(k.after)}`)}<div class="qchips">${order.map(([x]) => `<button type="button">${e(x)}</button>`).join("")}</div>`);
        const bs = $$(".qchips button", body), hole = $(".qhole", body); let shut = false;
        const go = (i) => { if (shut || !bs[i]) return; shut = true; const ok = order[i][1] === k.answer; bs.forEach((b, j) => { b.disabled = true; if (!ok && order[j][1] === k.answer) b.classList.add("right"); }); bs[i].classList.add(ok ? "right" : "wrong"); hole.textContent = order[i][0]; hole.classList.add(ok ? "right" : "wrong"); settle(k, ok); };
        bs.forEach((b, i) => b.addEventListener("click", () => go(i))); key = go;
      },
      tap(k) {
        put(k, "Tap the part that does this", `<div class="qask"><p>${t(k.ask)}</p></div><pre class="qcode qtap">${k.bits.map(([x, on]) => on ? `<button type="button">${e(x)}</button>` : e(x)).join("")}</pre>`);
        const bs = $$(".qtap button", body); let shut = false;
        const go = (i) => { if (shut || !bs[i]) return; shut = true; const ok = bs[i].textContent === k.answer; bs.forEach((b) => { b.disabled = true; if (b.textContent === k.answer) b.classList.add("right"); }); if (!ok) bs[i].classList.add("wrong"); settle(k, ok); };
        bs.forEach((b, i) => b.addEventListener("click", () => go(i))); key = go;
      },
      build(k) {
        const tiles = mix(k.tiles), mine = [];
        put(k, "Build the command", `<h1>${e(k.title)}</h1>${k.goal.length > 1 ? `<ol class="qgoal">${k.goal.map((g) => `<li>${t(g)}</li>`).join("")}</ol>` : `<p class="qtext">${t(k.goal[0])}</p>`}<div class="qline" aria-label="Your command" aria-live="polite"></div><div class="qchips">${tiles.map((x, i) => `<button type="button" data-t="${i}">${e(x)}</button>`).join("")}</div>`);
        const line = $(".qline", body), bank = $$(".qchips button", body); let shut = false;
        const b = main("Check", () => { shut = true; const ok = find(mine.map((i) => tiles[i]), k.pairs) === find(untile(k), k.pairs); $$("button", line).concat(bank).forEach((x) => { x.disabled = true; }); line.classList.add(ok ? "right" : "wrong"); settle(k, ok, { show: k.cmd }); }, true);
        const paint = () => { line.innerHTML = mine.map((i) => `<button type="button" data-u="${i}" aria-label="Take back ${e(tiles[i])}">${e(tiles[i])}</button>`).join(""); bank.forEach((x, i) => { x.disabled = mine.includes(i); }); b.disabled = !mine.length; };
        bank.forEach((x, i) => x.addEventListener("click", () => { if (shut) return; mine.push(i); paint(); })); line.addEventListener("click", (ev) => { const x = ev.target.closest("[data-u]"); if (!x || shut) return; mine.splice(mine.indexOf(+x.dataset.u), 1); paint(); });
        key = (i) => { if (bank[i] && !bank[i].disabled) bank[i].click(); };
      },
      match(k) {
        const a = mix(k.pairs.map((p, i) => i)), b = mix(a), bad = new Set(); let l = null, r = null, n = 0;
        put(k, "Tap the pairs", `<div class="qmatch"><div>${a.map((i) => `<button type="button" data-l="${i}">${e(k.pairs[i][0])}</button>`).join("")}</div><div>${b.map((i) => `<button type="button" data-r="${i}">${t(k.pairs[i][1])}</button>`).join("")}</div></div>`);
        $(".qmatch", body).addEventListener("click", (ev) => { const x = ev.target.closest("button"); if (!x || x.disabled) return;
          const side = x.dataset.l !== undefined ? "l" : "r"; $$(`[data-${side}]`, body).forEach((z) => z.classList.toggle("on", z === x)); if (side === "l") l = x; else r = x; if (!l || !r) return;
          const p = [l, r], ok = l.dataset.l === r.dataset.r; l = r = null; p.forEach((z) => { z.classList.remove("on"); z.classList.add(ok ? "right" : "wrong"); if (ok) z.disabled = true; });
          if (!ok) { bad.add(+p[0].dataset.l); setTimeout(() => p.forEach((z) => z.classList.remove("wrong")), 450); return; }
          if (++n < k.pairs.length) return;
          k.pairs.forEach((z, i) => { if (z[2]) post(z[2], { known: !bad.has(i) }); }); asked += k.pairs.length; right += k.pairs.length - bad.size; bad.forEach((i) => missed.push({ lesson: null, q: k.pairs[i][0] })); done++; progress();
          main("Continue", next); foot.classList.add("ok"); foot.insertAdjacentHTML("afterbegin", `<div class="qsay" role="status"><b>${TICK}${bad.size ? "All paired" : "All at the first try"}</b></div>`); $("[data-main]", foot).focus({ preventScroll: true }); });
      },
      type(k) { // typed: the server checks it, because there's more than one good answer
        put(k, "Type it", `<div class="qask">${md(k.q)}</div><form><input class="qinput" aria-label="Your answer" autocapitalize="off" autocomplete="off" autocorrect="off" spellcheck="false" enterkeyhint="done"><div class="qkeys" aria-label="Symbols">${["-", "|", "/", "~", "$", "'", '"', ">", "*", "."].map((x) => `<button type="button" tabindex="-1" data-k="${e(x)}">${e(x)}</button>`).join("")}</div></form>`);
        const inp = $("input", body); let shut = false;
        const go = async (v) => { if (shut) return; shut = true; inp.disabled = true; $$("button", foot).forEach((x) => { x.disabled = true; });
          try { const r = await (k.again ? D.api("quick-answer", { course: c, item: k.id, mode: o.mode, answer: v }) : post(k.id, { answer: v })); if (!alive()) return; inp.classList.add(r.ok ? "right" : "wrong"); settle(k, r.ok, r); }
          catch (_) { if (!alive()) return; lost = false; sent.length = 0; D.toast(D.why()); shut = false; inp.disabled = false; $$("button", foot).forEach((x) => { x.disabled = false; }); } };
        const b = main("Check", () => go(inp.value.trim()), true); foot.insertAdjacentHTML("beforeend", '<button type="button" class="qalt" data-dunno>I don\'t know</button>'); $("[data-dunno]", foot).addEventListener("click", () => go(""));
        inp.addEventListener("input", () => { b.disabled = !inp.value.trim(); }); $("form", body).addEventListener("submit", (ev) => { ev.preventDefault(); if (inp.value.trim()) go(inp.value.trim()); });
        $$("[data-k]", body).forEach((x) => { x.addEventListener("pointerdown", (ev) => ev.preventDefault()); x.addEventListener("click", () => { const i = inp.selectionStart; inp.setRangeText(x.dataset.k, i, inp.selectionEnd, "end"); inp.focus(); b.disabled = !inp.value.trim(); }); });
        if (!D.isPhone()) inp.focus();
      },
    };
    const untile = (k) => { const left = k.tiles.slice().sort((a, b) => b.length - a.length), out = []; let s = k.cmd; // the command, cut into its own tiles again
      while (s) { const i = left.findIndex((x) => s === x || s.startsWith(x + " ")); if (i < 0) return k.cmd.split(" "); out.push(left[i]); s = s.slice(left[i].length + 1); left.splice(i, 1); } return out; };
    const show = (k) => { FORMS[k.form](k); if (k.form !== "type" && k.form !== "say" && k.form !== "run") body.focus({ preventScroll: true }); };

    const end = async () => {
      over = true; bar.hidden = true; const secs = Math.round((Date.now() - began) / 1000), before = D.state().stats.xp;
      body.innerHTML = '<div class="qin qfin"><p class="qlabel">Saving…</p></div>'; foot.className = "qp-foot"; foot.innerHTML = "";
      await Promise.allSettled(sent); let r = null;
      if (o.stop) { const save = async () => { try { r = await D.api("quick-stop", { course: c, stop: o.stop, right, of: asked }); return true; } catch (_) { return false; } };
        if (!(await save())) { if (!alive()) return; body.innerHTML = `<div class="qin qfin"><h1>Couldn't save this yet</h1><p>${e(D.why())}</p></div>`; main("Try again", end); return; } }
      await D.refresh().catch(() => {}); if (!alive()) return;
      const s = D.state().stats, xp = s.xp - before, acc = asked ? Math.round(100 * right / asked) : 100, links = [...new Map(missed.filter((m) => m.lesson).map((m) => [m.lesson, m])).values()];
      const num = (b, x) => `<div><b>${b}</b><small>${x}</small></div>`;
      body.innerHTML = `<div class="qin qfin"><span class="qbadge">${TICK}</span><h1>${o.stop ? "Stop done" : "Round done"}</h1><p class="qtext">${e(o.title)}</p><div class="qnums">${num(acc + "%", "first try")}${num(`${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, "0")}`, "time")}${xp > 0 ? num("+" + xp, "XP") : num(asked, "answers")}</div>
        <p>${missed.length ? `${plural(missed.length, "miss").replace("misss", "misses")}. ${missed.length === 1 ? "It comes" : "They come"} back on another day.` : "No misses."}${s.streak > 1 ? ` ${s.streak} days in a row.` : ""}</p>${lost ? '<p class="qlost">Some answers didn\'t reach the server, so they won\'t come back for review.</p>' : ""}${links.length ? `<p class="qlinks">Read again: ${links.slice(0, 3).map((m) => `<a href="${full(c, m.lesson, true)}">${e(m.from)}</a>`).join(", ")}</p>` : ""}</div>`;
      const n = r && r.next;
      const b = main(o.stop ? (n ? "Next stop" : "Back to the path") : "Another round", () => o.stop ? goto(at(n ? "s/" + n.id : "")) : o.more()); b.focus({ preventScroll: true });
      if (n) b.insertAdjacentHTML("afterend", `<p class="qthen">${e(n.title)}</p>`);
      if (!o.stop || n) { foot.insertAdjacentHTML("beforeend", '<button type="button" class="qalt" data-home>Done for now</button>'); $("[data-home]", foot).addEventListener("click", leave); }
    };
    progress(); next();
  };
  const close = () => { if (P) { const p = P; P = null; p.off(); } };
  const wait = () => { D.view.innerHTML = '<p class="muted">One moment…</p>'; };

  const stop = async (c, id) => { D.setNav("quick"); D.lessonPage(false); wait(); const s = await D.api(`quick/${c}/stop?id=${encodeURIComponent(id)}`); play(c, { cards: s.cards, stop: id, mode: "stop", title: s.title, back: at() }); };
  const round = async (c, mode, mod) => {
    D.setNav("quick"); D.lessonPage(false); wait();
    const r = await D.api(`quick/${c}/session?mode=${mode}${mod ? `&module=${encodeURIComponent(mod)}` : ""}`), back = at("practice") + (mod ? "/" + mod : "");
    if (r.cards.length) return play(c, { cards: r.cards, mode, title: ROUNDS[mode], back, more: () => { close(); round(c, mode, mod); } });
    shell(`<h1 class="qtitle">${ROUNDS[mode]}</h1><p>${mode === "review" ? "Nothing is due right now. Things come back when you're about to forget them." : "Nothing here yet. Do a stop on the path, and this fills up."}</p><p><a class="qmain" href="${at("next")}">Go to the next stop</a></p>`, "practice");
  };
  window.Quick = {
    mount(d) { D = d; },
    async route(c, course, a, b) {
      book = c;
      if (!a || a === "path") return home(c);
      if (a === "l") return home(c, b);
      if (a === "practice") return practice(c, course, b);
      if (a === "s") return stop(c, b);
      if (ROUNDS[a]) return round(c, a, b);
      const q = await D.api(`quick/${c}`), n = q.path.next;                     // next, and the names from before (five, ideas, daily)
      location.replace(at(n ? "s/" + n.id : ""));
    },
    stop() { close(); document.body.classList.remove("qhome"); },
  };
})();
