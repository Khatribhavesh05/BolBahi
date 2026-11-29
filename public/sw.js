// The offline copy of the app's own files, so it opens with no network. Voice, documents, the
// emergency numbers and the API always go to the network; nothing a person said is cached.
const VERSION = 'bolbahi-v1'
const SHELL = [
  '/',
  '/manifest.webmanifest',
  '/icons/icon-192.png',
  '/icons/icon-512.png',
  '/assets/icon.webp',
  '/assets/kirana_art.webp',
  '/assets/paper_texture.webp',
  '/assets/whatsapp_doodle.webp',
]

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(VERSION).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting()))
})

self.addEventListener('activate', (event) => {
  // Older copies, including the one an earlier version of this site installed, are removed.
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((key) => key !== VERSION).map((key) => caches.delete(key))))
      .then(() => self.clients.claim()),
  )
})

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url)
  if (event.request.method !== 'GET' || url.origin !== self.location.origin || url.pathname.startsWith('/api/')) return

  // A page: the network first, so a new version is seen; the saved page when offline.
  if (event.request.mode === 'navigate') {
    event.respondWith(
      fetch(event.request)
        .then((response) => {
          const copy = response.clone()
          caches.open(VERSION).then((cache) => cache.put('/', copy))
          return response
        })
        .catch(() => caches.match('/').then((hit) => hit || Response.error())),
    )
    return
  }

  // Built files carry a hash in their name, so a copy never goes stale: keep it once fetched.
  if (url.pathname.startsWith('/assets/') || url.pathname.startsWith('/icons/')) {
    event.respondWith(
      caches.match(event.request).then(
        (hit) =>
          hit ||
          fetch(event.request).then((response) => {
            if (response.ok) caches.open(VERSION).then((cache) => cache.put(event.request, response.clone()))
            return response
          }),
      ),
    )
  }
})
