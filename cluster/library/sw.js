// Book Scout offline helper (a service worker). It keeps three things on the phone:
//   bs-shell  the app pages and the reader's libraries, so the app opens with no connection
//   bs-api    the last copy of your book list, notes and book details, used when offline
//   bs-books  the book files you saved for offline (and their covers)
//   bs-audio  audiobook chapter files saved with "Save the whole audiobook on this phone"
// Book files are only stored when the page asks (Save on this phone, or opening a book with
// "keep books I open" on). Online, everything else still comes fresh from the server first.
const VERSION = "bs-shell-v13";
// Ids 86-98 were given to new books on 2026-12-17 after older books with the same ids were deleted.
// Drop anything this phone kept for the old books, and always re-check those covers with the server.
const REUSED = new Set([86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98]);
const SHELL = ["/", "/read", "/account.js", "/manifest.json", "/app-icon.png", "/app-icon-192.png",
  "/vendor/jszip.min.js", "/vendor/epub.min.js", "/vendor/pdf.min.js", "/vendor/pdf.worker.min.js"];

self.addEventListener("install", e => {
  // a page that answered with the sign-in page (signed out) is not kept as the app
  e.waitUntil(caches.open(VERSION).then(c => Promise.all(SHELL.map(u => fetch(u).then(r => r.ok && !r.redirected ? c.put(u, r) : null).catch(() => null))))
    .then(() => self.skipWaiting()));
});
async function purgeReused() {  // once per phone: later updates must not delete books saved since
  // a phone that already ran v3-v5 (they purged on every update) has done it
  const done = (await caches.keys()).some(k => /^bs-shell-v[345]$|^bs-purged-20261217$/.test(k));
  if (done) return caches.open("bs-purged-20261217");
  for (const name of ["bs-books", "bs-api"]) {
    const c = await caches.open(name);
    for (const r of await c.keys()) {
      const m = new URL(r.url).pathname.match(/^\/(?:file|cover|download|api\/books)\/(\d+)/);
      if (m && REUSED.has(+m[1])) await c.delete(r);
    }
  }
  await caches.open("bs-purged-20261217");
}
self.addEventListener("activate", e => {
  e.waitUntil(purgeReused()
    .then(() => caches.keys()).then(ks => Promise.all(ks.filter(k => k.startsWith("bs-shell-") && k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

const timeout = (p, ms) => Promise.race([p, new Promise((_, no) => setTimeout(() => no(new Error("slow")), ms))]);

async function networkFirst(req, cacheName, key, ms) {
  const c = await caches.open(cacheName);
  try {
    const r = await timeout(fetch(req), ms);
    if (r.ok && !r.redirected && r.type !== "opaqueredirect") c.put(key || req, r.clone());
    return r;
  } catch (err) {
    const hit = await c.match(key || req, {ignoreSearch: !key && req.mode === "navigate"});
    if (hit) return hit;
    if (cacheName === "bs-api") return new Response(JSON.stringify({error: "offline", offline: true}), {status: 503, headers: {"Content-Type": "application/json"}});
    throw err;
  }
}

// A saved book answers range requests (pdf.js asks for pieces) by slicing the stored copy.
async function fromSavedBook(req, cacheName, key) {
  const c = await caches.open(cacheName || "bs-books");
  const hit = await c.match(key || new URL(req.url).pathname);
  if (!hit) return null;
  const range = req.headers.get("Range");
  if (!range) return hit;
  const blob = await hit.blob(), m = /bytes=(\d*)-(\d*)/.exec(range);
  if (!m) return hit;
  let start = m[1] ? +m[1] : Math.max(0, blob.size - +m[2]), end = m[1] && m[2] ? +m[2] : blob.size - 1;
  if (!m[1]) end = blob.size - 1;
  end = Math.min(end, blob.size - 1);
  return new Response(blob.slice(start, end + 1), {status: 206, headers: {
    "Content-Type": hit.headers.get("Content-Type") || "application/octet-stream",
    "Content-Range": `bytes ${start}-${end}/${blob.size}`, "Content-Length": String(end - start + 1), "Accept-Ranges": "bytes"}});
}

self.addEventListener("fetch", e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin) return;
  const p = url.pathname;
  if (/^\/(file|download|bookview)\/\d+$/.test(p)) {
    e.respondWith(fromSavedBook(req).then(r => r || fetch(req)));
  } else if (/^\/cover\/\d+$/.test(p)) {
    const fresh = REUSED.has(+p.split("/")[2]) ? new Request(req, {cache: "reload"}) : req;  // skip the browser's old copy
    e.respondWith(caches.open("bs-books").then(c => c.match(p)).then(hit => hit || networkFirst(fresh, "bs-api", p, 6000)));
  } else if (p.startsWith("/audiobook/") && url.searchParams.get("saved")) {
    // a chapter saved on this phone (the player marks those saved=1): play it from here, sliced for the
    // player's range requests. Other chapter files go straight to the server.
    const key = new URL(url); key.searchParams.delete("saved");
    e.respondWith(fromSavedBook(req, "bs-audio", key.href).then(r => r || fetch(key.href, {headers: req.headers})));
  } else if (p === "/api/tts") {
    return;  // voice audio: straight to the server
  } else if (/^\/api\/(discover|browse|search|downloads|admin\/)|^\/api\/books\/\d+\/like$/.test(p)) {
    return;  // searching free-book sites can take a while and is never kept offline: straight to the server
  } else if (p.startsWith("/api/")) {
    e.respondWith(networkFirst(req, "bs-api", url.pathname + url.search, 6000));
  } else if (p === "/login" || p.startsWith("/api/auth/")) {
    return;  // signing in: always the server
  } else if (p === "/account.js") {
    e.respondWith(networkFirst(req, VERSION, p, 6000));
  } else if (req.mode === "navigate" || p === "/" || p === "/read") {
    e.respondWith(networkFirst(req, VERSION, p === "/read" ? "/read" : "/", 15000));  // a busy server is still better than an old page
  } else if (p.startsWith("/vendor/") || p.startsWith("/app-icon") || p === "/manifest.json") {
    e.respondWith(caches.match(p).then(hit => hit || fetch(req).then(r => { if (r.ok) caches.open(VERSION).then(c => c.put(p, r.clone())); return r; })));
  }
});
