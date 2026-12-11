/* Service worker (vinkje offline, W1). Uit Skapp, eenvoudiger gemaakt.
   - Statische bestanden (/static/…): uit de cache, op de achtergrond bijgewerkt.
   - Pagina's: eerst het netwerk; lukt dat niet, dan de laatst bekeken kopie; anders /offline.
   - Formulieren (POST) en beheerpagina's gaan nooit via de cache.
   - Bij uitloggen wist app.js de cache (bericht "wis"). */
const CACHE = "app-v1";

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(["/offline"])).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((namen) => Promise.all(namen.filter((n) => n !== CACHE).map((n) => caches.delete(n))))
    .then(() => self.clients.claim()));
});

self.addEventListener("message", (e) => {
  if (e.data === "wis") e.waitUntil(caches.delete(CACHE).then(() => caches.open(CACHE)).then((c) => c.add("/offline")));
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (url.pathname.startsWith("/beheer") || url.pathname.startsWith("/inloggen") || url.pathname.startsWith("/welkom")) return;
  if (url.pathname.endsWith("/vers")) return;      // verversfragment (0.30.0): nooit via de cache

  if (url.pathname.startsWith("/static/")) {
    e.respondWith(caches.open(CACHE).then(async (c) => {
      const bewaard = await c.match(req);
      const vers = fetch(req).then((r) => { if (r.ok) c.put(req, r.clone()); return r; }).catch(() => bewaard);
      return bewaard || vers;
    }));
    return;
  }

  if (req.mode === "navigate") {
    e.respondWith(fetch(req).then((r) => {
      if (r.ok && !r.redirected) { const kopie = r.clone(); caches.open(CACHE).then((c) => c.put(req, kopie)); }
      return r;
    }).catch(async () => (await caches.match(req)) || (await caches.match("/offline"))));
  }
});
