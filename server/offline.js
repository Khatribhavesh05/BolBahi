// Builds sw.js, a service worker that keeps the app and the demo files so they work with no network.
// Calls to /api are never cached.
import { createHash } from 'node:crypto'
import { readdirSync, readFileSync } from 'node:fs'
import { join, relative, resolve, sep } from 'node:path'

const worker = (cache, files) => `const CACHE = ${JSON.stringify(cache)}
const FILES = ${JSON.stringify(files)}

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES)).then(() => self.skipWaiting()))
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  )
})

self.addEventListener('fetch', (event) => {
  const { request } = event
  const url = new URL(request.url)
  if (request.method !== 'GET' || url.origin !== location.origin || url.pathname.startsWith('/api/')) return
  if (request.mode === 'navigate') {
    // the newest page when there is a network, the kept one when there is not
    event.respondWith(fetch(request).catch(() => caches.match('/index.html')))
  } else if (FILES.includes(url.pathname)) {
    event.respondWith(caches.match(url.pathname).then((hit) => hit || fetch(request)))
  }
})
`

export default function offline() {
  let publicDir
  return {
    name: 'offline-cache',
    apply: 'build',
    configResolved(config) {
      publicDir = resolve(config.publicDir)
    },
    generateBundle(_, bundle) {
      const hash = createHash('sha256')
      const files = new Set(['/index.html'])
      for (const [name, item] of Object.entries(bundle)) {
        files.add(`/${name}`)
        hash.update(name).update(item.code ?? item.source ?? '')
      }
      for (const entry of readdirSync(publicDir, { recursive: true, withFileTypes: true })) {
        if (!entry.isFile()) continue
        const path = join(entry.parentPath, entry.name)
        files.add(`/${relative(publicDir, path).split(sep).join('/')}`)
        hash.update(path).update(readFileSync(path))
      }
      const cache = `drishti-${hash.digest('hex').slice(0, 12)}`
      this.emitFile({ type: 'asset', fileName: 'sw.js', source: worker(cache, [...files].sort()) })
    },
  }
}
