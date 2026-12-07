// service worker — living-city-3d
// الشل (index.html والملفات المحلية) من الكاش، وأصول الـCDN المعروفة
// (Three.js 0.128.0 + خط Cairo) بتتخزن runtime بعد أول تحميل وتتقدم cache-first بعد كده،
// فاللعبة تشتغل أوفلاين بعد أول مرة. أول مرة يحتاج إنترنت.
// إصلاح 2026-12-06: إضافة تخزين runtime للـCDN (كان الأوفلاين بيفشل رغم ادعاء PWA) + رفع إصدار الكاش.
const CACHE = 'living-city-3d-v7';
const PREFIX = 'living-city-3d-';
function isOwnCache(k) { return k.startsWith(PREFIX) && k !== CACHE && k !== CDN_CACHE && KEEP.indexOf(k) === -1; }
const CDN_CACHE = 'living-city-3d-cdn-v1';
const KEEP = [CACHE, CDN_CACHE];
const CORE = ['./', './index.html'];
const CDN_PREFIXES = ['https://cdn.jsdelivr.net/npm/three@0.128.0/', 'https://fonts.googleapis.com/', 'https://fonts.gstatic.com/'];
function isCDN(url) {
  return CDN_PREFIXES.some(function (p) { return url.indexOf(p) === 0; });
}
self.addEventListener('install', (e) => { e.waitUntil(caches.open(CACHE).then((c) => c.addAll(CORE))); });
self.addEventListener('activate', (e) => { e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter(isOwnCache).map((k) => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  if (isCDN(e.request.url)) {
    // cache-first للـCDN المعروف: أول مرة من الشبكة وبيتخزن، وبعدها من الكاش (أوفلاين)
    e.respondWith(caches.open(CDN_CACHE).then((cache) => cache.match(e.request).then((hit) => {
      if (hit) return hit;
      return fetch(e.request).then((res) => {
        if (res && (res.ok || res.type === 'opaque')) cache.put(e.request, res.clone());
        return res;
      });
    })));
    return;
  }
  e.respondWith(caches.match(e.request).then((r) => r || fetch(e.request).catch(() => caches.match('./index.html'))));
});
// offline fallback: عند فشل الشبكة يُقدَّم index.html من الكاش إن وُجد (offline)
