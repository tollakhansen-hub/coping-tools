const CACHE = "coping-tools-v69";
const OFFLINE_PATH = "/offline";
const PAGES = new Set(["/","/body-wont-settle/","/mind-wont-stop/","/too-much-at-once/","/feel-low-or-shut-down/","/something-has-happened/","/not-sure/","/about/","/for-organisations/","/practical-support/","/how-tools-are-chosen/","/update-history/","/privacy/","/share/"]);
const CORE = [
  "/assets/styles.css?v=20261117-consistency",
  "/assets/styles.css?v=20261122-spanish-gateway",
  "/assets/language-gateway.js",
  "/assets/pebble-icon-96-20261006.png",
  "/assets/pebble-icon-180-20261006.png",
  "/assets/pebble-icon-192-20261006.png",
  "/assets/pebble-icon-512-20261006.png",
  "/favicon.ico",
  OFFLINE_PATH,
  "/",
  "/body-wont-settle/",
  "/mind-wont-stop/",
  "/too-much-at-once/",
  "/feel-low-or-shut-down/",
  "/something-has-happened/",
  "/not-sure/",
  "/about/",
  "/for-organisations/",
  "/practical-support/",
  "/how-tools-are-chosen/",
  "/update-history/","/privacy/",
  "/share/",
  "/assets/app-install.js?v=20261118-first-open",
  "/assets/evidence-expand.js",
  "/assets/tool-feedback.js?v=20261028-persistent-votes",
  "/assets/resource-stats.js?v=20261118-resource-stats",
  "/assets/resource-copy.js?v=20261118-resource-stats",
  "/assets/share-links.js?v=20261118-resource-stats",
  "/assets/qr/all-five-guides.svg",
  "/assets/qr/body-wont-settle.svg",
  "/assets/qr/feel-low-or-shut-down.svg",
  "/assets/qr/mind-wont-stop.svg",
  "/assets/qr/print/all-five-guides.png",
  "/assets/qr/print/all-five-guides.svg",
  "/assets/qr/print/body-wont-settle.png",
  "/assets/qr/print/body-wont-settle.svg",
  "/assets/qr/print/feel-low-or-shut-down.png",
  "/assets/qr/print/feel-low-or-shut-down.svg",
  "/assets/qr/print/mind-wont-stop.png",
  "/assets/qr/print/mind-wont-stop.svg",
  "/assets/qr/print/something-has-happened.png",
  "/assets/qr/print/something-has-happened.svg",
  "/assets/qr/print/too-much-at-once.png",
  "/assets/qr/print/too-much-at-once.svg",
  "/assets/qr/something-has-happened.svg",
  "/assets/qr/too-much-at-once.svg",
  "/assets/guide-actions.js?v=20261209-guide-exports",
  "/assets/share-print.css?v=20261201-apple-print",
  "/assets/guide-actions.css?v=20261207-guide-exports",
  "/assets/care-additions.css?v=20261201-apple-print",
  "/assets/care-print.js?v=20261201-apple-print",
  "/assets/coping-icon-192.png",
  "/assets/coping-icon-512.png",
  "/assets/coping-icon-96.png",
  "/assets/favicon-96.png",
  "/assets/favicon.svg",
  "/assets/fonts/atkinson-next-v7-italic-latin-ext.woff2",
  "/assets/fonts/atkinson-next-v7-italic-latin.woff2",
  "/assets/fonts/atkinson-next-v7-normal-latin-ext.woff2",
  "/assets/fonts/atkinson-next-v7-normal-latin.woff2",
  "/assets/fonts/literata-v40-normal-latin-ext.woff2",
  "/assets/fonts/literata-v40-normal-latin.woff2",
  "/assets/styles.css?v=20261027-support-options",
  "/assets/styles.css?v=20261027-footer-gap-fix",
  "/assets/styles.css?v=20261103-header-reflow",
  "/assets/styles.css?v=20261111-desktop-heading",
  "/pdf/practical-support-all-five.pdf",
  "/pdf/practical-support-section-1.pdf",
  "/pdf/practical-support-section-2.pdf",
  "/pdf/practical-support-section-3.pdf",
  "/pdf/practical-support-section-4.pdf",
  "/pdf/practical-support-section-5.pdf",
  "/manifest.webmanifest"
];
const ALLOWED = new Set(CORE);

function cacheKey(request) {
  if (request.method !== "GET") return null;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return null;
  // Older Spanish pages linked to English navigations with ?lang=en.
  if (request.mode === "navigate" && url.search === "?lang=en" &&
      (PAGES.has(url.pathname) || url.pathname === OFFLINE_PATH)) {
    return url.pathname;
  }
  // Exact keys exclude APIs, Cloudflare endpoints and arbitrary query strings.
  const key = url.pathname + url.search;
  return ALLOWED.has(key) ? key : null;
}

function cacheable(response, request) {
  return response.status === 200 &&
    response.type === "basic" &&
    !response.redirected &&
    response.url === request.url &&
    !/\bno-store\b/i.test(response.headers.get("Cache-Control") || "");
}

self.addEventListener("install", event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    // Precache public routes; an unavailable optional asset must not prevent
    // the service worker from updating the whole site.
    const pending = [...CORE];
    await Promise.all(Array.from({ length: 5 }, async () => {
      while (pending.length) {
        const path = pending.shift();
        try {
          const request = new Request(path, { cache: "reload" });
          const response = await fetch(request);
          if (response.ok && !response.redirected && response.type !== "opaque") {
            await cache.put(path, response);
          }
        } catch {
          // Online access still works. A later successful visit can fill the cache.
        }
      }
    }));
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys
      .filter(key => /^coping-tools-v\d+$/.test(key) && key !== CACHE)
      .map(key => caches.delete(key)));
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", event => {
  const key = cacheKey(event.request);
  if (!key) return;

  event.respondWith((async () => {
    try {
      // Revalidate online, including privacy and evidence pages.
      const response = await fetch(event.request, { cache: "no-cache" });
      if (cacheable(response, event.request)) {
        const copy = response.clone();
        event.waitUntil(caches.open(CACHE)
          .then(cache => cache.put(key, copy))
          .catch(() => {}));
      }
      return response;
    } catch {
      const cache = await caches.open(CACHE);
      const hit = await cache.match(key);
      if (hit) return hit;
      if (event.request.mode === "navigate" && PAGES.has(key)) {
        const offline = await cache.match(OFFLINE_PATH);
        if (offline) {
          return new Response(offline.body, {
            status: 503,
            statusText: "Offline guide unavailable",
            headers: {
              "Content-Type": "text/html; charset=utf-8",
              "Cache-Control": "no-store"
            }
          });
        }
      }
      return Response.error();
    }
  })());
});
