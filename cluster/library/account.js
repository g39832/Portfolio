// Book Scout: who is signed in on this page (window.ME, written in by the server), and keeping each
// person's things apart on a shared phone or computer.
//  - Reading and listening settings follow you to every device (saved to your account).
//  - When a different person signs in on this browser, the last person's places, settings and
//    cached lists are cleared from it first, so nothing of theirs shows or gets saved as yours.
//  - Any "please sign in" answer from the server opens the sign-in page.
(function () {
  const ME = window.ME || {};
  const SYNC = ["bs-prefs", "bs-rate", "bs-voice", "bs-theme", "bs-group", "bs-keep-open", "bs-topic"];
  const set = Storage.prototype.setItem;
  const uid = ME.id ? String(ME.id) : "";
  if (uid) {
    if (localStorage.getItem("bs-uid") !== uid) {
      for (let i = localStorage.length - 1; i >= 0; i--) {
        const k = localStorage.key(i);
        if (/^bs-listen-/.test(k) || SYNC.includes(k) || k === "bs-ui-topics") localStorage.removeItem(k);
      }
      if (window.caches) caches.delete("bs-api").catch(() => {});
      set.call(localStorage, "bs-uid", uid);
    }
    for (const [k, v] of Object.entries(ME.prefs || {}))  // your saved settings win (changed on another device)
      if (SYNC.includes(k) && typeof v === "string") set.call(localStorage, k, v);
  }
  let pend = {}, timer = null;
  function flush() {
    if (!Object.keys(pend).length) return;
    const body = JSON.stringify({prefs: pend}); pend = {};
    fetch("/api/me/prefs", {method: "POST", headers: {"Content-Type": "application/json"}, body, keepalive: true}).catch(() => {});
  }
  Storage.prototype.setItem = function (k, v) {
    set.call(this, k, v);
    if (this === window.localStorage && uid && SYNC.includes(k)) { pend[k] = String(v); clearTimeout(timer); timer = setTimeout(flush, 1500); }
  };
  addEventListener("pagehide", flush);
  const realFetch = window.fetch.bind(window);
  let leaving = false;
  window.fetch = async function (...a) {
    const r = await realFetch(...a);
    if (r.status === 401 && !leaving) {
      try {
        const j = await r.clone().json();
        if (j && j.signin) { leaving = true; location.href = "/login?next=" + encodeURIComponent(location.pathname + location.search + location.hash); }
      } catch (e) {}
    }
    return r;
  };
  window.signOut = async function () {
    flush();
    try { await realFetch("/api/auth/logout", {method: "POST"}); } catch (e) {}
    for (let i = localStorage.length - 1; i >= 0; i--) { const k = localStorage.key(i); if (/^bs-listen-/.test(k)) localStorage.removeItem(k); }
    if (window.caches) await caches.delete("bs-api").catch(() => {});
    location.href = "/login";
  };
})();
