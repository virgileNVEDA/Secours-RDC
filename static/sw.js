/* Service worker minimal : cache hors ligne des pages principales */
var CACHE = "secours-rdc-v1";
var URLS = ["/", "/formation/", "/chat/", "/jeu/", "/installation/"];

self.addEventListener("install", function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(URLS); }));
});

self.addEventListener("fetch", function (e) {
  e.respondWith(
    caches.match(e.request).then(function (cached) {
      return cached || fetch(e.request).then(function (resp) {
        var copy = resp.clone();
        caches.open(CACHE).then(function (c) { c.put(e.request, copy); });
        return resp;
      }).catch(function () { return cached; });
    })
  );
});
