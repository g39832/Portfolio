/* DevOps Path: the Feed. Full-screen cards you swipe up through, like Reels: short ideas, commands to
   tap apart, broken files to spot the bug in, and questions that stop the feed until you answer.
   Like (heart or double tap), save into your own folders, and swipe sideways for the deep dive.

   app.js hands over its helpers with Feed.mount(DP) and calls Feed.feed()/Feed.saved() from its router.
   Everything is saved on the Pi through /api/feed-*, so phone and PC show the same thing. */
(() => {
  "use strict";
  let D = null;                     // helpers from app.js
  const $ = (s, el = document) => el.querySelector(s);
  const KIND = { concept: "Idea", command: "Command", bug: "Spot the bug", quiz: "Question", scenario: "Scenario", order: "Put in order" };
  const SLOT = { review: "Back for review", stretch: "Stretch: a step ahead" };
  const LIKED = "__liked";

  const icon = {
    heart: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5s-7.5-4.6-9.3-9.4C1.5 7.8 3.6 4.5 7 4.5c2 0 3.6 1.1 5 3 1.4-1.9 3-3 5-3 3.4 0 5.5 3.3 4.3 6.6-1.8 4.8-9.3 9.4-9.3 9.4z"/></svg>',
    save: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3.5h12a1 1 0 0 1 1 1v16l-7-4.5-7 4.5v-16a1 1 0 0 1 1-1z"/></svg>',
    book: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5zM4 20.5A2.5 2.5 0 0 0 6.5 23H20v-5"/></svg>',
    term: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2.5" y="4" width="19" height="16" rx="2.5"/><path d="M6.5 9l3 3-3 3M12 15h5"/></svg>',
  };

  // ---------- state ----------
  const F = () => D.state().progress.feed;
  const card = (id) => CARDS[id];
  let CARDS = {};
  const modTitle = (id) => { const m = D.course().modules.find((m) => m.id === id); return m ? m.title : id; };
  const levelName = (n) => (D.course().levels || {})[n] || "Level " + n;
  const inFolders = (id) => Object.entries(F().folders).filter(([, ids]) => ids.includes(id)).map(([n]) => n);

  // ---------- one card ----------
  const slideHtml = (c, slot) => {
    const liked = !!F().likes[c.id], saved = inFolders(c.id).length > 0;
    const meta = `<div class="meta"><span>${D.esc(modTitle(c.module))}</span><span class="lv${c.level}">${D.esc(levelName(c.level))}</span><span>${KIND[c.type]}</span></div>
      ${SLOT[slot] ? `<p class="slot ${slot}">${SLOT[slot]}</p>` : ""}`;
    let main = "";
    if (c.type === "concept") main = `<h2>${D.inline(c.title)}</h2><div class="prose">${D.md(c.body)}</div>`;
    else if (c.type === "command") main = `<h2>${D.inline(c.title)}</h2>${c.body ? `<p class="lead">${D.inline(c.body)}</p>` : ""}
      <div class="cmdbox" role="group" aria-label="The command, in parts"><span class="prompt">$</span>${c.parts.map((p, i) =>
        `<button type="button" class="tok" data-tok="${i}">${D.esc(p[0])}</button>`).join(" ")}</div>
      <div class="explain" aria-live="polite"><span class="muted">Tap a part of the command.</span></div>`;
    else if (c.type === "bug") main = `<h2>${D.inline(c.title)}</h2>
      <div class="lines" role="group" aria-label="Tap the line with the problem">${c.lines.map((l, i) =>
        `<button type="button" class="ln" data-ln="${i + 1}"><span class="n">${i + 1}</span><code>${D.esc(l) || " "}</code></button>`).join("")}</div>`;
    else if (c.type === "quiz" || c.type === "scenario") main = `${c.setup ? `<div class="setup">${D.md(c.setup)}</div>` : ""}
      <h2>${D.inline(c.q)}</h2><div class="opts">${c.choices.map((ch, i) => `<button type="button" class="opt" data-opt="${i}">${D.inline(ch)}</button>`).join("")}</div>`;
    else if (c.type === "order") main = `<h2>${D.inline(c.title)}</h2><p class="lead muted">Tap them in the right order. Tap a numbered one to undo.</p>
      <div class="steps-o">${c.shown.map((s, i) => `<button type="button" class="stp" data-stp="${i}"><span class="n"></span><span>${D.inline(s)}</span></button>`).join("")}</div>`;
    const pane1 = `<div class="pane"><div class="inner">${meta}${main}<div class="after" hidden></div>
      ${c.answerable ? '<p class="gate muted">Answer to keep scrolling</p>' : ""}</div></div>`;
    const pane2 = c.deep ? `<div class="pane deep"><div class="inner"><p class="eyebrow">Deep dive · ${D.esc(c.title || "")}</p><div class="prose">${D.md(c.deep)}</div>
      <button type="button" class="swipe-back" data-pane="0">← Back to the card</button></div></div>` : "";
    const rail = `<div class="rail">
      <button type="button" class="act like" aria-pressed="${liked}" aria-label="Like">${icon.heart}<small>Like</small></button>
      <button type="button" class="act save" aria-pressed="${saved}" aria-label="Save to a folder">${icon.save}<small>Save</small></button>
      ${c.lesson ? `<a class="act" href="#/l/${c.module}/${c.lesson}" aria-label="Open the full lesson">${icon.book}<small>Lesson</small></a>` : ""}
      ${c.try ? `<a class="act" href="/term/?arg=${encodeURIComponent(c.lab)}&cmd=${encodeURIComponent(c.try)}" target="_blank" rel="noopener" aria-label="Try it in the terminal">${icon.term}<small>Try it</small></a>` : ""}
    </div>`;
    return `<section class="slide" data-id="${D.esc(c.id)}" data-slot="${slot || ""}">
      <div class="h ${c.deep ? "has-deep" : ""}">${pane1}${pane2}</div>${rail}
      ${c.deep ? '<div class="dots" aria-hidden="true"><i class="on"></i><i></i></div><button type="button" class="deep-hint" data-pane="1">Swipe ← for the deep dive</button>' : ""}
      <div class="burst" aria-hidden="true">${icon.heart}</div></section>`;
  };

  // ---------- the reel ----------
  let R = null;      // the reel on screen now

  const reelShell = (bar) => {
    D.view.innerHTML = `<div class="reel-bar">${bar}</div><div class="reel" id="reel" tabindex="-1"></div>`;
    document.body.classList.add("feed-page");
    return $("#reel");
  };
  const leave = () => {
    if (R && R.io) R.io.disconnect();
    R = null;
    document.body.classList.remove("feed-page");
  };

  const topicBar = (module) => {
    const lv = D.state().stats.feed_levels || {};
    const opts = D.course().modules.filter((m) => lv[m.id]).map((m) => {
      const l = lv[m.id];
      return `<option value="${m.id}" ${m.id === module ? "selected" : ""}>${D.esc(m.title)} · ${l.open ? D.esc(levelName(l.level)) : "locked"} (${l.learned}/${l.total})</option>`;
    });
    return `<label class="topic"><span class="sr">Topic</span><select id="topic"><option value="">All topics, mixed</option>${opts.join("")}</select></label>
      <a class="btn ghost small" href="#/saved">Saved</a>`;
  };

  const feed = async (module) => {
    D.setNav("feed"); D.lessonPage(false); leave();
    const el = reelShell(topicBar(module));
    $("#topic").addEventListener("change", (e) => { location.hash = e.target.value ? "#/feed/" + e.target.value : "#/feed"; });
    R = { el, mode: "feed", module, queue: [], shown: new Set(), loading: false, ended: false, gated: null };
    watch();
    await more();
    if (!el.children.length) endSlide();
  };

  const savedReel = (folder, startId) => {
    D.setNav("feed"); D.lessonPage(false); leave();
    const ids = folder === LIKED ? Object.keys(F().likes).sort((a, b) => F().likes[b] - F().likes[a]) : (F().folders[folder] || []);
    const name = folder === LIKED ? "Liked" : folder;
    const el = reelShell(`<a class="btn ghost small" href="#/saved/${encodeURIComponent(folder)}">← ${D.esc(name)}</a><span class="muted bar-note">${ids.length} card${ids.length === 1 ? "" : "s"}</span>`);
    R = { el, mode: "saved", queue: [], shown: new Set(), ended: true };
    ids.filter(card).forEach((id) => append(card(id), ""));
    watch();
    const start = startId && el.querySelector(`.slide[data-id="${CSS.escape(startId)}"]`);
    if (start) el.scrollTop = start.offsetTop;
  };

  // Fetch the next cards, then show them up to (and including) the next question.
  const more = async () => {
    if (!R || R.mode !== "feed" || R.loading || R.ended) return;
    if (R.queue.length) { flush(); return; }
    R.loading = true;
    const mine = R;
    try {
      const skip = [...R.shown].join(",");
      const r = await D.api(`feed?n=10${R.module ? "&module=" + encodeURIComponent(R.module) : ""}&skip=${encodeURIComponent(skip)}`);
      if (R !== mine) return;
      R.queue.push(...r.cards.filter((x) => card(x.id) && !R.shown.has(x.id)));
      if (!R.queue.length) { R.ended = true; endSlide(); }
      else flush();
    } catch { D.toast("Couldn't load more cards"); }
    finally { mine.loading = false; }
  };

  const flush = () => {
    if (R.gated) return;
    while (R.queue.length) {
      const x = R.queue.shift(), c = card(x.id);
      append(c, x.slot);
      if (c.answerable) { R.gated = c.id; R.el.lastElementChild.classList.add("gated"); break; }
    }
  };

  const append = (c, slot) => {
    R.shown.add(c.id);
    R.el.insertAdjacentHTML("beforeend", slideHtml(c, slot));
    const s = R.el.lastElementChild;
    wire(s, c);
    if (R.io) R.io.observe(s);
  };

  const endSlide = () => {
    if (R.el.querySelector(".slide.end")) return;
    const st = D.state().stats, f = F();
    R.el.insertAdjacentHTML("beforeend", `<section class="slide end"><div class="h"><div class="pane"><div class="inner">
      <p class="eyebrow">${R.module ? D.esc(modTitle(R.module)) : "The Feed"}</p>
      <h2>You're caught up.</h2>
      <p class="lead">${st.feed_learned} of ${st.feed_total} cards learned.${st.feed_due ? ` ${st.feed_due} missed card${st.feed_due === 1 ? " is" : "s are"} due again soon.` : ""}</p>
      <p class="muted">New cards open as you learn: get 60% of a level and the next one opens, and 60% of a topic's Basics opens the next topic. Missed questions come back after 10 minutes, then 1, 3 and 7 days.</p>
      <div class="row">${R.module ? '<a class="btn" href="#/feed">All topics</a>' : ""}<a class="btn ghost" href="#/map">The course</a><a class="btn ghost" href="#/saved">Saved</a></div>
      <label class="switch"><input type="checkbox" id="openall" ${f.open_all ? "checked" : ""}> Open every card from any topic (turn off to go in order)</label>
      </div></div></div></section>`);
    $("#openall").addEventListener("change", async (e) => {
      await D.api("feed-settings", { open_all: e.target.checked }); await D.refresh();
      D.toast(e.target.checked ? "Every card is open" : "Cards open as you learn");
      feed(R && R.module);
    });
  };

  // Which card is on screen: count it as seen after a moment, and load more near the end.
  const watch = () => {
    const timers = new Map();
    R.io = new IntersectionObserver((entries) => {
      for (const e of entries) {
        const s = e.target, id = s.dataset.id;
        if (e.isIntersecting && e.intersectionRatio >= 0.6) {
          s.classList.add("here");
          if (!timers.has(id)) timers.set(id, setTimeout(() => seen(s), 1200));
          const all = [...R.el.querySelectorAll(".slide")], i = all.indexOf(s);
          if (R.mode === "feed" && i >= all.length - 3) more();
        } else {
          s.classList.remove("here");
          clearTimeout(timers.get(id)); timers.delete(id);
        }
      }
    }, { root: R.el, threshold: [0, 0.6] });
    R.el.querySelectorAll(".slide").forEach((s) => R.io.observe(s));
  };

  const seenOnce = new Set();
  const seen = async (s) => {
    const c = card(s.dataset.id);
    if (!c || c.answerable || seenOnce.has(c.id)) return;
    seenOnce.add(c.id);
    try {
      const r = await D.api("feed-seen", { id: c.id });
      F().learned[c.id] = F().learned[c.id] || Date.now() / 1000;
      F().seen[c.id] = Date.now() / 1000;
      if (r.xp) xpPop(s, r.xp);
    } catch { seenOnce.delete(c.id); }
  };

  const xpPop = (s, n) => {
    const b = document.createElement("span");
    b.className = "xp-pop"; b.textContent = `+${n} XP`;
    s.appendChild(b); setTimeout(() => b.remove(), 1400);
  };

  // ---------- interactions inside a card ----------
  const wire = (s, c) => {
    const h = s.querySelector(".h");
    if (c.deep) h.addEventListener("scroll", () => {
      const on = h.scrollLeft > h.clientWidth / 2;
      s.querySelectorAll(".dots i").forEach((d, i) => d.classList.toggle("on", i === (on ? 1 : 0)));
      s.classList.toggle("in-deep", on);
    }, { passive: true });

    s.querySelectorAll("[data-pane]").forEach((b) => b.addEventListener("click", () =>
      h.scrollTo({ left: +b.dataset.pane * h.clientWidth, behavior: "smooth" })));
    s.querySelector(".like").addEventListener("click", () => like(s, c, !F().likes[c.id]));
    s.querySelector(".save").addEventListener("click", () => saveSheet(s, c));

    // Double tap anywhere that isn't a button: like it.
    let last = 0, lx = 0, ly = 0;
    s.addEventListener("pointerup", (e) => {
      if (e.target.closest("button, a, input, select, label, .cmdbox, .lines")) return;
      const now = e.timeStamp;
      if (now - last < 320 && Math.abs(e.clientX - lx) < 30 && Math.abs(e.clientY - ly) < 30) {
        last = 0; burst(s);
        if (!F().likes[c.id]) like(s, c, true);
      } else { last = now; lx = e.clientX; ly = e.clientY; }
    });

    if (c.type === "command") {
      const ex = s.querySelector(".explain");
      const pick = (i) => {
        s.querySelectorAll(".tok").forEach((t) => t.classList.toggle("on", +t.dataset.tok === i));
        ex.innerHTML = `<code>${D.esc(c.parts[i][0])}</code> ${D.inline(c.parts[i][1])}`;
      };
      s.querySelectorAll(".tok").forEach((t) => t.addEventListener("click", () => pick(+t.dataset.tok)));
    }
    if (c.type === "quiz" || c.type === "scenario")
      s.querySelectorAll(".opt").forEach((b) => b.addEventListener("click", () => answer(s, c, +b.dataset.opt)));
    if (c.type === "bug")
      s.querySelectorAll(".ln").forEach((b) => b.addEventListener("click", () => answer(s, c, +b.dataset.ln)));
    if (c.type === "order") {
      const picked = [];
      const paint = () => s.querySelectorAll(".stp").forEach((b) => {
        const k = picked.indexOf(+b.dataset.stp);
        b.classList.toggle("on", k >= 0); b.querySelector(".n").textContent = k >= 0 ? k + 1 : "";
      });
      s.querySelectorAll(".stp").forEach((b) => b.addEventListener("click", () => {
        if (s.classList.contains("answered")) return;
        const i = +b.dataset.stp, k = picked.indexOf(i);
        if (k >= 0) picked.splice(k); else picked.push(i);
        paint();
        if (picked.length === c.shown.length) answer(s, c, picked.slice());
      }));
    }
  };

  const answer = async (s, c, a) => {
    if (s.classList.contains("answered") || s.dataset.busy) return;
    s.dataset.busy = "1";
    let r;
    try { r = await D.api("feed-answer", { id: c.id, answer: a }); }
    catch { D.toast("Couldn't check that. Try again."); delete s.dataset.busy; return; }
    s.classList.add("answered", r.right ? "was-right" : "was-wrong");
    const f = F();
    f.answers[c.id] = f.answers[c.id] || { right: 0, wrong: 0 };
    f.answers[c.id][r.right ? "right" : "wrong"]++;
    if (r.right) f.learned[c.id] = f.learned[c.id] || Date.now() / 1000;
    if (c.type === "quiz" || c.type === "scenario") s.querySelectorAll(".opt").forEach((b) => {
      const i = +b.dataset.opt; b.disabled = true;
      b.classList.toggle("right", i === r.answer); b.classList.toggle("wrong", i === a && !r.right);
    });
    if (c.type === "bug") s.querySelectorAll(".ln").forEach((b) => {
      const i = +b.dataset.ln; b.disabled = true;
      b.classList.toggle("right", i === r.answer); b.classList.toggle("wrong", i === a && !r.right);
    });
    if (c.type === "order") s.querySelectorAll(".stp").forEach((b) => {
      const i = +b.dataset.stp, want = r.answer.indexOf(i), got = a.indexOf(i);
      b.disabled = true; b.classList.toggle(want === got ? "right" : "wrong", true);
      b.querySelector(".n").textContent = want + 1;
    });
    if (c.type === "order" && !r.right) {     // line them up in the right order so it's easy to read
      const box = s.querySelector(".steps-o");
      r.answer.forEach((i) => box.appendChild(box.querySelector(`[data-stp="${i}"]`)));
    }
    const after = s.querySelector(".after");
    after.hidden = false; after.className = "after " + (r.right ? "right" : "wrong");
    after.innerHTML = `<b>${r.right ? "Right." : c.type === "order" ? "Not quite. Here's the right order." : "Not quite."}</b> ${D.inline(r.why)}
      ${r.right ? "" : '<span class="muted">It\'ll come back in 10 minutes.</span>'}`;
    if (r.xp) xpPop(s, r.xp);
    // Open the gate: show the next cards and say so.
    if (R && R.gated === c.id) {
      R.gated = null; s.classList.remove("gated");
      flush();
      if (!R.queue.length) more();
      s.insertAdjacentHTML("beforeend", '<p class="next-hint">Swipe up ↑</p>');
    }
    D.refresh().catch(() => {});
  };

  const burst = (s) => { const b = s.querySelector(".burst"); b.classList.remove("go"); void b.offsetWidth; b.classList.add("go"); };

  const like = async (s, c, on) => {
    const f = F();
    if (on) f.likes[c.id] = Date.now() / 1000; else delete f.likes[c.id];
    s.querySelector(".like").setAttribute("aria-pressed", String(on));
    try { await D.api("feed-like", { id: c.id, on }); }
    catch { D.toast("Couldn't save that like"); }
  };

  // ---------- the save sheet ----------
  const saveSheet = (s, c) => {
    closeSheet();
    const f = F();
    const rows = () => Object.keys(f.folders).map((n) => {
      const on = f.folders[n].includes(c.id);
      return `<button type="button" class="fold ${on ? "on" : ""}" data-fold="${D.esc(n)}" aria-pressed="${on}"><span class="tick">${on ? "✓" : ""}</span><span>${D.esc(n)}</span><small>${f.folders[n].length}</small></button>`;
    }).join("");
    document.body.insertAdjacentHTML("beforeend", `<div class="sheet-wrap" id="sheet"><div class="sheet" role="dialog" aria-label="Save to a folder">
      <div class="grab"></div><h3>Save to…</h3><div class="folds">${rows()}</div>
      <form class="newfold"><input id="newname" maxlength="40" placeholder="New folder" autocomplete="off" enterkeyhint="done"><button class="btn small" type="submit">Add</button></form>
      <button type="button" class="btn ghost" id="sheetdone">Done</button></div></div>`);
    const wrap = $("#sheet");
    const paint = () => {
      wrap.querySelector(".folds").innerHTML = rows();
      s.querySelector(".save").setAttribute("aria-pressed", String(inFolders(c.id).length > 0));
    };
    wrap.addEventListener("click", async (e) => {
      if (e.target === wrap || e.target.id === "sheetdone") return closeSheet();
      const b = e.target.closest("[data-fold]");
      if (!b) return;
      const name = b.dataset.fold, on = !f.folders[name].includes(c.id);
      if (on) f.folders[name].unshift(c.id); else f.folders[name] = f.folders[name].filter((x) => x !== c.id);
      paint();
      try { await D.api("feed-save", { id: c.id, folder: name, on }); if (on) D.toast(name === "Saved" ? "Saved" : `Saved to ${name}`); }
      catch { D.toast("Couldn't save that"); }
    });
    wrap.querySelector(".newfold").addEventListener("submit", async (e) => {
      e.preventDefault();
      const name = $("#newname").value.trim().replace(/\s+/g, " ").slice(0, 40);
      if (!name) return;
      if (!f.folders[name]) f.folders[name] = [];
      if (!f.folders[name].includes(c.id)) f.folders[name].unshift(c.id);
      $("#newname").value = ""; paint();
      try { await D.api("feed-folder", { name, action: "add" }); await D.api("feed-save", { id: c.id, folder: name, on: true }); D.toast(`Saved to ${name}`); }
      catch { D.toast("Couldn't make that folder"); }
    });
    requestAnimationFrame(() => wrap.classList.add("on"));
  };
  const closeSheet = () => { const w = $("#sheet"); if (w) w.remove(); };

  // ---------- the Saved page ----------
  const saved = (folder, startId) => {
    closeSheet();
    if (folder && startId !== undefined) return savedReel(folder, startId);
    leave(); D.setNav("feed"); D.lessonPage(false);
    const f = F();
    if (folder) return folderPage(folder);
    const lv = D.state().stats.feed_levels || {};
    const liked = Object.keys(f.likes).filter(card).length;
    D.view.innerHTML = `<div class="crumbs"><a href="#/feed">Feed</a><span>/</span><span>Saved</span></div>
      <h1 class="page-title">Saved</h1><p class="sub">Your folders. Tap one to scroll through it like the feed.</p>
      <div class="foldgrid">
        <a class="card foldcard" href="#/saved/${LIKED}"><span class="big">${liked}</span><b>Liked</b></a>
        ${Object.entries(f.folders).map(([n, ids]) => `<a class="card foldcard" href="#/saved/${encodeURIComponent(n)}"><span class="big">${ids.length}</span><b>${D.esc(n)}</b></a>`).join("")}
      </div>
      <form class="newfold page" id="addfold"><input id="foldname" maxlength="40" placeholder="New folder name" autocomplete="off"><button class="btn small" type="submit">Make folder</button></form>
      <h2>Your levels</h2>
      <p class="muted" style="margin-top:-6px">Basics → Working → Troubleshooting → Design. Learn 60% of a level to open the next.</p>
      <div class="mods">${D.course().modules.filter((m) => lv[m.id]).map((m) => { const l = lv[m.id], pct = Math.round((100 * l.learned) / l.total);
        return `<a class="card mod ${l.open ? "" : "locked"}" href="#/feed/${m.id}"><span class="num lvn lv${l.level}">${l.open ? "L" + l.level : "–"}</span>
          <span><b>${D.esc(m.title)}</b><small>${l.open ? D.esc(levelName(l.level)) : "Opens after the topic before it"} · ${l.learned}/${l.total} cards</small><div class="bar ok"><i style="width:${pct}%"></i></div></span><span class="pct">${pct}%</span></a>`; }).join("")}</div>`;
    $("#addfold").addEventListener("submit", async (e) => {
      e.preventDefault();
      const name = $("#foldname").value.trim();
      if (!name) return;
      await D.api("feed-folder", { name, action: "add" }); await D.refresh(); saved();
    });
  };

  const folderPage = (folder) => {
    const f = F(), isLiked = folder === LIKED;
    const ids = (isLiked ? Object.keys(f.likes).sort((a, b) => f.likes[b] - f.likes[a]) : (f.folders[folder] || [])).filter(card);
    if (!isLiked && !f.folders[folder]) { D.view.innerHTML = `<p>No folder called ${D.esc(folder)}. <a href="#/saved">Saved</a></p>`; return; }
    const name = isLiked ? "Liked" : folder;
    D.view.innerHTML = `<div class="crumbs"><a href="#/feed">Feed</a><span>/</span><a href="#/saved">Saved</a><span>/</span><span>${D.esc(name)}</span></div>
      <h1 class="page-title">${D.esc(name)}</h1>
      ${ids.length ? `<div class="row" style="margin-bottom:14px"><a class="btn" href="#/saved/${encodeURIComponent(folder)}/${encodeURIComponent(ids[0])}">Scroll through them ↑</a></div>` : `<p class="sub">Nothing here yet. Tap Save on a card in the feed.</p>`}
      <div class="savedlist">${ids.map((id) => { const c = card(id);
        return `<a class="card srow" href="#/saved/${encodeURIComponent(folder)}/${encodeURIComponent(id)}"><span class="kindtag">${KIND[c.type]}</span>
          <span><b>${D.inline(c.title || c.q)}</b><small>${D.esc(modTitle(c.module))} · ${D.esc(levelName(c.level))}</small></span>
          ${c.try && folder === "Try on the Pi" ? `<span class="run" data-try="${D.esc(id)}">Try ▸</span>` : "<span class=\"muted\">→</span>"}</a>`; }).join("")}</div>
      ${isLiked ? "" : `<h2>Folder</h2><form class="newfold page" id="renfold"><input id="renname" maxlength="40" value="${D.esc(folder)}" autocomplete="off"><button class="btn small ghost" type="submit">Rename</button></form>
        <button type="button" class="btn ghost small danger" id="delfold">Delete this folder</button>`}`;
    D.view.querySelectorAll("[data-try]").forEach((b) => b.addEventListener("click", (e) => {
      e.preventDefault(); e.stopPropagation();
      const c = card(b.dataset.try);
      window.open(`/term/?arg=${encodeURIComponent(c.lab)}&cmd=${encodeURIComponent(c.try)}`, "_blank", "noopener");
    }));
    const ren = $("#renfold");
    if (ren) ren.addEventListener("submit", async (e) => {
      e.preventDefault();
      const to = $("#renname").value.trim().replace(/\s+/g, " ").slice(0, 40);
      if (!to || to === folder) return;
      if (f.folders[to]) { D.toast("There's already a folder called that"); return; }
      await D.api("feed-folder", { name: folder, action: "rename", to }); await D.refresh();
      location.hash = "#/saved/" + encodeURIComponent(to);
    });
    const del = $("#delfold");
    if (del) del.addEventListener("click", async () => {
      if (!del.dataset.sure) { del.dataset.sure = "1"; del.textContent = `Tap again to delete "${folder}" (the cards stay in the feed)`; return; }
      await D.api("feed-folder", { name: folder, action: "delete" }); await D.refresh();
      location.hash = "#/saved";
    });
  };

  window.Feed = {
    mount(helpers) { D = helpers; CARDS = Object.fromEntries((D.course().cards || []).map((c) => [c.id, c])); },
    feed, saved, leave, closeSheet,
  };
})();
