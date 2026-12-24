/* WY Pdf Box — service worker: แคชตัวแอปและไลบรารีเพื่อใช้งานออฟไลน์ */
const CACHE = 'wy-pdf-box-v38';
const DATA_CACHE = 'wy-pdf-box-data';           // web fonts and character maps, fetched when needed: kept across versions
const DATA_HOSTS = ['fonts.googleapis.com', 'fonts.gstatic.com', 'cdn.jsdelivr.net'];
const SHARE_CACHE = 'wy-pdf-box-share';
const ASSETS = [
  './',
  './index.html',
  './manifest.webmanifest',
  './icon-16.png',
  './icon-32.png',
  './icon-192.png',
  './icon-512.png',
  './icon-maskable-512.png',
  './apple-touch-icon.png',
  'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js',
  'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js',
  'https://cdnjs.cloudflare.com/ajax/libs/pdf-lib/1.17.1/pdf-lib.min.js'
];

self.addEventListener('install', e => {
  e.waitUntil(
    // cache:'reload' skips the browser's HTTP cache (GitHub Pages lets it keep files ~10 min),
    // so a new version never stores the previous version's files (old icons, old page)
    caches.open(CACHE).then(c => c.addAll(ASSETS.map(u => new Request(u, { cache: 'reload' })))).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE && k !== SHARE_CACHE && k !== DATA_CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  const reqUrl = new URL(e.request.url);

  /* รับไฟล์ที่แชร์มาจากแอปอื่น (Android Share Target) */
  if (e.request.method === 'POST' && reqUrl.pathname.endsWith('/share-target')) {
    e.respondWith((async () => {
      try {
        const form = await e.request.formData();
        const ok = f => f && (f.type === 'application/pdf' || /^image\//.test(f.type || '') ||
                              /\.(pdf|jpe?g|png|webp|gif|bmp|heic|heif|avif)$/i.test(f.name || ''));
        const files = form.getAll('file').filter(ok);
        if (!files.length) return Response.redirect('./?shared=0', 303);
        const c = await caches.open(SHARE_CACHE);
        for (let i = 0; i < files.length; i++) {
          const f = files[i];
          await c.put('shared-' + i, new Response(f, {
            headers: { 'Content-Type': f.type || 'application/octet-stream', 'X-File-Name': encodeURIComponent(f.name || 'shared') }
          }));
        }
        await c.put('shared-count', new Response(String(files.length)));
        return Response.redirect('./?shared=1', 303);
      } catch (err) {
        return Response.redirect('./?shared=0', 303);
      }
    })());
    return;
  }

  if (e.request.method !== 'GET') return;
  const data = DATA_HOSTS.includes(reqUrl.hostname);
  e.respondWith(
    // the app itself ignores "?shared=1" and the like; for fonts the query says which font, so it counts
    caches.match(e.request, { ignoreSearch: !data }).then(hit =>
      hit ||
      fetch(e.request).then(res => {
        if (res.ok && (data || reqUrl.origin === self.location.origin || reqUrl.hostname === 'cdnjs.cloudflare.com')) {
          const clone = res.clone();
          caches.open(data ? DATA_CACHE : CACHE).then(c => c.put(e.request, clone));
        }
        return res;
      })
    )
  );
});
