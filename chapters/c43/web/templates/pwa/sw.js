/* Atlas service worker. Rendered by Django so the cache name and asset
   URLs always match the deployed release. */
const CACHE = "{{ cache_version }}";
const OFFLINE_URL = "/offline/";
const PRECACHE = {{ precache_json|safe }};

// Never intercept these: private data, streams, auth and admin.
const BYPASS = [/^\/api\//, /\/stream\/$/, /^\/accounts\//, /^\/admin\//];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(PRECACHE)));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("message", (event) => {
  if (event.data === "SKIP_WAITING") self.skipWaiting();
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== location.origin) return;
  if (BYPASS.some((re) => re.test(url.pathname))) return;

  if (request.mode === "navigate") {
    // Network-first for pages; fall back to the offline page, never to a
    // cached copy of someone's conversation.
    event.respondWith(
      fetch(request).catch(() => caches.match(OFFLINE_URL))
    );
    return;
  }

  if (url.pathname.startsWith("/static/")) {
    // Cache-first for versioned static assets.
    event.respondWith(
      caches.match(request).then((hit) => hit || fetch(request).then((res) => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then((cache) => cache.put(request, copy));
        }
        return res;
      }))
    );
  }
});
