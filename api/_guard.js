// Shared by the api/ functions (a leading underscore keeps Vercel from serving this file).

// A key left empty, or still the placeholder from .env.example, is not set.
export const keySet = (value) => Boolean(value) && !value.includes('your-')

// A browser sends Origin on every POST. It must be one listed in ALLOWED_ORIGIN, or, when that is
// not set, the same host the request came to.
export function originAllowed(req) {
  const { origin, host } = req.headers
  if (!origin) return false
  const allowed = (process.env.ALLOWED_ORIGIN || '').split(',').map((o) => o.trim()).filter(Boolean)
  if (allowed.length) return allowed.includes(origin)
  try {
    return new URL(origin).host === host
  } catch {
    return false
  }
}

// Best effort only: serverless instances do not share memory, so also cap spend at the providers.
export function rateLimiter(maxPerWindow, windowMs = 60_000) {
  const hits = new Map()
  return (req, now = Date.now()) => {
    // Vercel sets x-real-ip itself; the socket address is the local fallback.
    const ip = req.headers['x-real-ip'] || req.socket?.remoteAddress || 'unknown'
    for (const [key, times] of hits) {
      if (times.every((t) => now - t >= windowMs)) hits.delete(key)
    }
    const recent = (hits.get(ip) || []).filter((t) => now - t < windowMs)
    if (recent.length >= maxPerWindow) return true
    hits.set(ip, [...recent, now])
    return false
  }
}
