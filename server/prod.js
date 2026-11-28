// The built app and its api/ functions on one port, for Docker. (Vercel does this itself.)
import { createReadStream } from 'node:fs'
import { stat } from 'node:fs/promises'
import { createServer } from 'node:http'
import { extname, join, normalize, sep } from 'node:path'
import { fileURLToPath } from 'node:url'
import readDocument from '../api/read-document.js'
import token from '../api/token.js'
import handle from './handle.js'

const PORT = Number(process.env.PORT) || 3000
const DIST = fileURLToPath(new URL('../dist', import.meta.url))
const API = { '/api/token': token, '/api/read-document': readDocument }
const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json',
  '.svg': 'image/svg+xml',
  '.mp3': 'audio/mpeg',
  '.png': 'image/png',
  '.webmanifest': 'application/manifest+json',
}

const isFile = (path) => stat(path).then((s) => s.isFile(), () => false)

async function serveFile(pathname, res) {
  let file = join(DIST, normalize(pathname))
  // Anything that is not a file inside dist is a page of the app.
  if (!file.startsWith(DIST + sep) || !(await isFile(file))) file = join(DIST, 'index.html')
  res.setHeader('Content-Type', TYPES[extname(file)] || 'application/octet-stream')
  if (file.endsWith('sw.js') || file.endsWith('.html')) res.setHeader('Cache-Control', 'no-cache')
  createReadStream(file).on('error', () => res.destroy()).pipe(res)
}

createServer(async (req, res) => {
  res.setHeader('X-Content-Type-Options', 'nosniff')
  res.setHeader('X-Frame-Options', 'DENY')
  res.setHeader('Referrer-Policy', 'strict-origin-when-cross-origin')
  res.setHeader('Permissions-Policy', 'microphone=(self), camera=(self), geolocation=()')
  try {
    const pathname = decodeURIComponent(new URL(req.url, 'http://localhost').pathname)
    if (Object.hasOwn(API, pathname)) return await handle(req, res, async () => API[pathname])
    if (pathname.startsWith('/api/')) {
      res.statusCode = 404
      return res.end('Not found')
    }
    await serveFile(pathname, res)
  } catch (error) {
    console.error(error.message)
    if (!res.headersSent) res.statusCode = 400
    res.end()
  }
}).listen(PORT, '0.0.0.0', () => {
  console.log(`DrishtiPath is running at http://localhost:${PORT}`)
  if (!process.env.LIVEKIT_API_KEY) console.log('Live voice: key not set. See .env.example.')
  if (!process.env.ANTHROPIC_API_KEY) console.log('Reading photos: key not set.')
})
