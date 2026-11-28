// Runs one api/ function on a plain Node request, giving it the parts of the Vercel interface it uses.
const MAX_BODY = 1_500_000

export default async function handle(req, res, loadHandler) {
  res.status = (code) => ((res.statusCode = code), res)
  res.json = (data) => {
    res.setHeader('Content-Type', 'application/json')
    res.end(JSON.stringify(data))
  }
  let raw = ''
  for await (const chunk of req) {
    raw += chunk
    if (raw.length > MAX_BODY) return res.status(413).json({ error: 'Too large' })
  }
  try {
    req.body = raw ? JSON.parse(raw) : {}
  } catch {
    return res.status(400).json({ error: 'Invalid JSON' })
  }
  const handler = await loadHandler()
  await handler(req, res)
}
