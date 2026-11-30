/* Cache PWA limité aux ressources statiques publiques.
   Ne jamais mettre en cache les pages, sessions, API ou médias privés. */
"use strict";

const CACHE = "secours-rdc-static-v2";

self.addEventListener("install", (event) => {
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((key) => key !== CACHE).map((key) => caches.delete(key)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin || !url.pathname.startsWith("/static/")) {
    // Les pages dynamiques, sessions, API et médias pédagogiques restent réseau uniquement.
    return;
  }

  event.respondWith(
    caches.open(CACHE).then(async (cache) => {
      const cached = await cache.match(request);
      if (cached) return cached;

      const response = await fetch(request);
      const cacheable = response.ok
        && response.type === "basic"
        && !response.headers.get("Cache-Control")?.includes("no-store");

      if (cacheable) await cache.put(request, response.clone());
      return response;
    })
  );
});
