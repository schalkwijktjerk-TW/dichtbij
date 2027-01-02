// Service worker: de app opent direct met de bewaarde versie en haalt ondertussen de nieuwste op.
// Is de agenda veranderd, dan krijgt de app een seintje en laadt hij die stil opnieuw in.
const VERSION = 'dichtbij-v13';
const SHELL = ['./', 'index.html', 'assets/styles.css', 'assets/i18n.js', 'assets/app.js', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/apple-touch-icon.png'];
const LIBS = /^https:\/\/(unpkg\.com|fonts\.googleapis\.com|fonts\.gstatic\.com)\//;

self.addEventListener('install', e => {
  // Altijd vers van het netwerk, niet uit de browsercache: anders kan een nieuwe versie nog oude bestanden bevatten.
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL.map(u => new Request(u, {cache: 'reload'})))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
const versie = r => r.headers.get('etag') || r.headers.get('last-modified') || r.headers.get('content-length');
const seintje = type => self.clients.matchAll({type: 'window'}).then(cs => cs.forEach(c => c.postMessage({type})));

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin === location.origin){
    const nav = req.mode === 'navigate';
    e.respondWith(caches.open(VERSION).then(async c => {
      const hit = await c.match(nav ? 'index.html' : req, {ignoreSearch: nav});
      const net = fetch(req).then(async res => {
        if (res.ok && !res.redirected && (nav || !url.search)){  // geen losse kopie per ?v=
          await c.put(nav ? 'index.html' : req, res.clone());
          if (hit && url.pathname.endsWith('/events.json') && versie(hit) !== versie(res)) seintje('agenda');
        }
        return res;
      });
      if (hit){ e.waitUntil(net.catch(() => {})); return hit; }
      return net.catch(() => c.match('index.html'));
    }));
    return;
  }
  if (LIBS.test(req.url)){
    // Bibliotheken en lettertypen veranderen niet: eerst uit de cache.
    e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(res => {
      if (res.ok || res.type === 'opaque'){ const copy = res.clone(); caches.open(VERSION).then(c => c.put(req, copy)); }
      return res;
    })));
  }
});
