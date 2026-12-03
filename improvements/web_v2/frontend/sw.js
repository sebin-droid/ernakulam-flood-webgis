// Service worker: keeps the report form usable without network.
// shortcut: map tiles are not cached, so the small map is blank offline (GPS still works)
const CACHE = 'flood-report-shell-v1';
const SHELL = [
  'report.html', 'css/style.css', 'js/common.js', 'js/i18n.js', 'js/offline.js', 'manifest.json', 'icons/icon-192.png',
  'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css', 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js',
];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.pathname.startsWith('/api/') || url.pathname.startsWith('/geoserver/')) return;
  // Network first so updates show at once; the cached copy is used only when offline
  e.respondWith(fetch(e.request).catch(() => caches.match(e.request, { ignoreSearch: true })));
});
