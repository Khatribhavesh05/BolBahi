// POST /api/token  {"language": "hinglish", "wake": false}  ->  {"serverUrl", "participantToken", "roomName"}
// Gives the page a short-lived token for one new room and asks LiveKit to send the BolBahi (Munim ji) agent to it.
import { randomUUID } from 'node:crypto'
import { RoomAgentDispatch, RoomConfiguration } from '@livekit/protocol'
import { AccessToken, TrackSource } from 'livekit-server-sdk'
import { keySet, originAllowed, rateLimiter } from './_guard.js'

const AGENT_NAME = process.env.LIVEKIT_AGENT_NAME || 'bolbahi-voice-agent'
const LANGUAGES = ['hinglish', 'hi', 'en', 'bn', 'ta', 'te', 'gu', 'kn', 'ml', 'mr', 'pa', 'od']
const TOKEN_TTL = '10m'

// Every call spends paid speech and model minutes.
const rateLimited = rateLimiter(Number(process.env.TOKEN_RATE_LIMIT) || 6)

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store')
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST')
    return res.status(405).json({ error: 'Use POST' })
  }
  if (!originAllowed(req)) return res.status(403).json({ error: 'Not allowed from this site' })
  if (rateLimited(req)) {
    return res.status(429).json({ error: 'Too many calls. Please wait a minute.' })
  }

  const { LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET } = process.env
  if (![LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET].every(keySet)) {
    console.error('Voice is not configured: a LIVEKIT_ key is not set')
    return res.status(503).json({ error: 'Live voice keys missing. Set LIVEKIT_* in .env to connect to Munim ji.' })
  }

  const language = LANGUAGES.includes(req.body?.language) ? req.body.language : 'hinglish'
  const wake = req.body?.wake === true // the simulated "Hey Munim ji"
  const sessionId = randomUUID()
  const roomName = `bolbahi-${sessionId}`
  const userIdentity = `user-${sessionId}`

  try {
    const token = new AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET, {
      identity: userIdentity,
      ttl: TOKEN_TTL,
    })
    token.addGrant({
      roomJoin: true,
      room: roomName,
      canPublish: true,
      canPublishSources: [TrackSource.MICROPHONE],
      canPublishData: true,
      canSubscribe: true,
    })
    token.roomConfig = new RoomConfiguration({
      agents: [
        new RoomAgentDispatch({
          agentName: AGENT_NAME,
          metadata: JSON.stringify({ sessionId, userIdentity, language, wake }),
          // For local testing beside a deployed agent only; never honoured on Vercel production.
          deployment:
            process.env.VERCEL_ENV === 'production' ? '' : process.env.LIVEKIT_AGENT_DEPLOYMENT || '',
        }),
      ],
    })
    return res.status(200).json({
      serverUrl: LIVEKIT_URL,
      participantToken: await token.toJwt(),
      roomName,
    })
  } catch (error) {
    console.error('Token error:', error.message)
    return res.status(500).json({ error: 'Could not start the voice session' })
  }
}
