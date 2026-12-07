/* DevOps Path: Reps. One-tap questions for when you're half listening to music or a podcast.
   No terminal, no typing: tap (or press 1-4), see why, keep going. Every answer counts toward the
   streak; a question is "understood" after 3 right in a row. Mounted by app.js (window.Reps.mount). Page: #/reps[/<topic>]. */
(() => {
  "use strict";
  let D = null, queue = [], cur = null, topic = null, busy = false, timer = null, recent = [], session = { n: 0, right: 0, understood: 0 };
  const $ = (s, el = document) => el.querySelector(s);
  const S = () => D.state(), C = () => D.course();
  const stop = () => { if (timer) { clearTimeout(timer); timer = null; } };
  const dots = (box) => `<span class="rdots" title="${box >= 3 ? "Understood" : `${box} of 3 right in a row`}">${[1, 2, 3].map((i) => `<i class="${i <= box ? "on" : ""}"></i>`).join("")}</span>`;

  const fetchMore = async () => {
    const skip = [...queue.map((q) => q.id), ...recent].join(",");
    const r = await D.api(`reps?n=8${topic ? "&module=" + encodeURIComponent(topic) : ""}&skip=${encodeURIComponent(skip)}`);
    queue.push(...r.items.filter((x) => !queue.some((q) => q.id === x.id)));
  };

  const head = () => {
    const st = S().stats, goal = st.reps_goal, today = st.reps_today, pct = Math.min(100, Math.round((100 * today) / goal));
    const bm = st.reps_by_module || {}, t = topic ? bm[topic] || { understood: 0, total: 0 } : { understood: st.reps_understood, total: st.reps_total };
    return `<div class="rhead">
      <div class="rgoal" style="--p:${pct}"><b>${today}</b><small>/ ${goal}</small></div>
      <div class="rnums"><span><b>${st.streak}</b> day streak</span><span><b>${t.understood}</b> / ${t.total} understood${topic ? "" : " in all"}</span>
        <span class="muted">${today >= goal ? "Today's goal is done. Keep going if you like." : `${goal - today} more for today's goal`}</span></div></div>`;
  };

  const chips = () => {
    const bm = S().stats.reps_by_module || {};
    return `<nav class="tstrip rchips" aria-label="Pick a topic"><a href="#/reps" class="${topic ? "" : "on"}">Mix<small>${S().stats.reps_understood}/${S().stats.reps_total}</small></a>${C().modules.filter((m) => bm[m.id]).map((m) =>
      `<a href="#/reps/${m.id}" class="${m.id === topic ? "on" : ""}">${D.esc(m.title.replace(/^Capstone: .*/, "Capstone"))}<small>${bm[m.id].understood}/${bm[m.id].total}</small></a>`).join("")}</nav>`;
  };

  const paintQ = () => {
    const box = $("#rq");
    if (!box) return;
    if (!cur) { box.innerHTML = `<div class="card"><p>Nothing to ask here right now.</p></div>`; return; }
    box.innerHTML = `<div class="card rcard">
      <div class="rmeta"><span>${D.esc(cur.topic)} · ${D.esc(cur.from)}</span>${cur.new ? `<span class="rnew">New</span>` : dots(cur.box)}</div>
      <div class="rq">${D.md(cur.q)}</div>
      <div class="rchoices">${cur.choices.map((c, i) => `<button type="button" class="rchoice" data-i="${i}"><kbd>${i + 1}</kbd><span>${D.inline(c)}</span></button>`).join("")}</div>
      <div class="rwhy" id="rwhy" hidden></div></div>`;
    box.querySelectorAll(".rchoice").forEach((b) => b.addEventListener("click", () => answer(+b.dataset.i)));
  };

  const next = async () => {
    stop();
    if (queue.length < 3) await fetchMore().catch(() => {});
    cur = queue.shift() || null;
    if (cur) { recent.push(cur.id); recent = recent.slice(-6); }
    busy = false;
    paintQ();
  };

  const answer = async (i) => {
    if (busy || !cur || i >= cur.choices.length) return;
    busy = true;
    let r;
    try { r = await D.api("reps-answer", { id: cur.id, answer: i }); }
    catch (e) { busy = false; D.toast("Couldn't save that. Try again?"); return; }
    S().stats = Object.assign(S().stats, r.stats);
    session.n++; if (r.right) session.right++; if (r.understood) session.understood++;
    document.querySelectorAll(".rchoice").forEach((b, bi) => { b.disabled = true; b.classList.toggle("right", bi === r.answer); b.classList.toggle("wrong", bi === i && !r.right); });
    const why = $("#rwhy"), auto = (S().progress.reps || {}).auto !== false;
    why.hidden = false;
    why.className = "rwhy " + (r.right ? "ok" : "bad");
    why.innerHTML = `<p><b>${r.right ? (r.understood ? "Understood. That one's yours now." : "Right.") : "Not quite."}</b> ${D.inline(r.why || "")}</p>
      <div class="rnext">${r.right ? dots(r.box) : `<span class="muted">It'll come back in a couple of minutes.</span>`}<button type="button" class="btn" id="rgo">Next <kbd>Enter</kbd></button></div>`;
    $("#rgo").addEventListener("click", next);
    const hd = $("#rhead"); if (hd) hd.innerHTML = head();
    const sess = $("#rsess"); if (sess) sess.textContent = sessLine();
    if (r.goal_hit) D.toast(`Today's goal done · +10 XP · streak safe`);
    else if (r.understood) D.toast("Understood ✓ +5 XP");
    // Right answers move on by themselves (so you can just listen and tap). Wrong ones wait for you to read why.
    if (r.right && auto) timer = setTimeout(next, (r.why || "").length > 140 ? 4200 : 2600);
    else $("#rgo").focus({ preventScroll: true });
    why.scrollIntoView({ block: "nearest", behavior: "smooth" });
  };

  const sessLine = () => session.n ? `This session: ${session.right}/${session.n} right${session.understood ? ` · ${session.understood} newly understood` : ""}` : "";

  const keys = (e) => {
    if (!$("#rq") || e.ctrlKey || e.metaKey || e.altKey || /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) return;
    if (/^[1-9]$/.test(e.key) && !busy) { e.preventDefault(); answer(+e.key - 1); }
    else if ((e.key === "Enter" || e.key === " " || e.key === "ArrowRight") && busy && !$("#rwhy").hidden) { e.preventDefault(); next(); }
  };

  const page = async (t) => {
    stop(); D.setNav("reps"); D.lessonPage(false);
    if (t && !C().modules.some((m) => m.id === t)) return D.notFound();
    if (t !== topic) { queue = []; recent = []; }
    topic = t || null;
    const rs = S().progress.reps || {}, goal = S().stats.reps_goal, auto = rs.auto !== false;
    D.view.innerHTML = `<p class="eyebrow">Reps</p><h1 class="page-title">Easy reps</h1>
      <p class="sub">One tap per question, for when music or a podcast is on. Right 3 times in a row = understood. Every rep counts toward your streak.</p>
      <div id="rhead">${head()}</div>
      ${chips()}
      <div id="rq"><div class="card muted">Loading…</div></div>
      <p class="muted fine" id="rsess">${sessLine()}</p>
      <details class="rset"><summary>Settings</summary>
        <label class="fine">Daily goal <select id="rgoal">${[10, 20, 40, 60].map((g) => `<option ${g === goal ? "selected" : ""}>${g}</option>`).join("")}</select> reps</label>
        <label class="switch"><input type="checkbox" id="rauto" ${auto ? "checked" : ""}> Move on by itself after a right answer</label>
        <p class="muted fine">On a keyboard: 1-4 to answer, Enter for the next one.</p></details>`;
    $("#rgoal").addEventListener("change", async (e) => { await D.api("reps-settings", { goal: +e.target.value }); await D.refresh(); $("#rhead").innerHTML = head(); });
    $("#rauto").addEventListener("change", async (e) => { await D.api("reps-settings", { auto: e.target.checked }); await D.refresh(); });
    const on = $(".rchips .on"); if (on && topic) on.scrollIntoView({ inline: "center", block: "nearest" });
    if (cur && (!topic || cur.module === topic) && !busy) paintQ();
    else await next();
  };

  window.Reps = {
    mount(d) { D = d; document.addEventListener("keydown", keys); },
    page, stop,
  };
})();
