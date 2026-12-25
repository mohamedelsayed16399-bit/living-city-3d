// service worker — living-city-3d
// أوفلاين كامل: كل الأصول محلية (Three.js r160 + orbit-controls محلي، بلا CDN
// وبلا خطوط خارجية) وبتتخزن في الكاش من أول تثبيت، فاللعبة تشتغل أوفلاين
// حتى من أول مرة بعد التثبيت. ترقية بصرية 2026-12-25 فوق الأصل المنشور.
const CACHE = 'living-city-3d-v8';
const PREFIX = 'living-city-3d-';
function isOwnCache(k) { return k.startsWith(PREFIX) && k !== CACHE; }
const CORE = [
  './', './index.html', './three.min.js', './orbit-controls.js',
  './install.js', './perf.js', './manifest.json',
  './icon.svg', './icon-192.png', './icon-512.png', './icon-maskable-512.png'
];
self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(CORE)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter(isOwnCache).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  e.respondWith(caches.match(e.request).then((r) => r || fetch(e.request)
    .then((res) => {
      if (res && res.ok && new URL(e.request.url).origin === self.location.origin) {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(e.request, copy));
      }
      return res;
    })
    .catch(() => caches.match('./index.html'))));
});
// offline fallback: عند فشل الشبكة يُقدَّم index.html من الكاش إن وُجد (offline)
