/* Service worker de El Santo Nombre.
   - La página se pide siempre primero a la red, para que cada cambio publicado se vea al abrir;
     si no hay conexión, se sirve la última copia guardada.
   - El manifest, los íconos y las tipografías se sirven de la copia guardada y se renuevan por detrás.
   - Lo que viene de otros sitios (las últimas entradas del blog, los estrenos) no pasa por aquí.
   Para forzar una limpieza completa de copias viejas, cambiar VERSION. */
const VERSION = 'santo-nombre-v9';
const BASE = ['./', './index.html', './manifest.webmanifest', './icons/logo.png', './icons/virgen.jpg', './icons/natividad.jpg', './icons/icon-192.png'];
const FUENTES = ['https://fonts.googleapis.com', 'https://fonts.gstatic.com'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(BASE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((ks) => Promise.all(ks.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

function guarda(req, res) {
  if (res && (res.ok || res.type === 'opaque')) {
    const copia = res.clone();
    caches.open(VERSION).then((c) => c.put(req, copia)).catch(() => {});
  }
  return res;
}

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  const propia = url.origin === self.location.origin;
  if (!propia && FUENTES.indexOf(url.origin) < 0) return;

  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req).then((res) => guarda('./index.html', res))
        .catch(() => caches.match('./index.html').then((r) => r || caches.match('./')))
    );
    return;
  }

  e.respondWith(
    caches.match(req).then((hit) => {
      const red = fetch(req).then((res) => guarda(req, res));
      if (hit) { red.catch(() => {}); return hit; }
      return red;
    })
  );
});
