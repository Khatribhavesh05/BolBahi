// BolBahi Voice Session with Munim ji over LiveKit WebRTC.
// Manages: warm connect, sub-300ms mic toggle with WebAudio feedback,
// catalog snapshot sync over text stream / RPC, text-turn RPC, Screen Wake Lock,
// auto-reconnect, and bolbahi.* RPC execution.

import { ParticipantKind, Room, RoomEvent, Track } from 'livekit-client'
import { playMicOnPeep, playMicOffTone } from '../shop/sounds.js'
import { devanagariToHinglish } from '../shop/parser.js'

export const JOIN_TIMEOUT_MS = 30_000
const MAX_CAPTIONS = 15
const MAX_CALL_MS = 8 * 60 * 60 * 1000 // 8 hours max dukaan session

export const ERRORS = {
  mic: 'Microphone permission nahi mili. Browser settings mein mic allow kijiye.',
  noMic: 'Koi microphone nahi mila.',
  join: 'Munim ji se sampark nahi ho paya. Phir se koshish karein.',
  token: 'Voice session shuru nahi ho saka. Internet connection check karein.',
  lost: 'Sampark toot gaya. Munim ji dobara jud rahe hain…',
  service: 'Voice service abhi upalabdha nahi hai.',
}

export const INITIAL = {
  status: 'idle', // 'idle' | 'connecting' | 'muted' | 'listening' | 'thinking' | 'speaking' | 'error'
  isMuted: true,
  error: null,
  captions: [],
  needsAudioTap: false,
}

// LiveKit agent state mapping to Munim ji status
const AGENT_STATUS = {
  listening: 'listening',
  idle: 'listening',
  thinking: 'thinking',
  speaking: 'speaking',
}

class SessionError extends Error {}

async function fetchToken(language, wake, signal) {
  const response = await fetch('/api/token', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ language, wake }),
    signal,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new SessionError(data.error || ERRORS.token)
  return data
}

// Screen Wake Lock Sentinel
let wakeLockSentinel = null

async function requestWakeLock() {
  if (typeof navigator !== 'undefined' && 'wakeLock' in navigator) {
    try {
      wakeLockSentinel = await navigator.wakeLock.request('screen')
      wakeLockSentinel.addEventListener('release', () => {
        wakeLockSentinel = null
      })
    } catch (err) {
      console.warn('Wake Lock request error:', err)
    }
  }
}

function releaseWakeLock() {
  if (wakeLockSentinel) {
    wakeLockSentinel.release().catch(() => {})
    wakeLockSentinel = null
  }
}

/**
 * Starts an all-day warm voice session with Munim ji.
 * - Sub-300ms mic toggle with pure WebAudio peep/tone.
 * - Pushes catalog snapshot over LiveKit text stream topic 'bolbahi.snapshot'.
 * - Executes bolbahi.* RPCs against IndexedDB / React state.
 * - Auto-reconnects quietly on drop, preserving mute state.
 */
export function startCall(
  language,
  onChange,
  {
    wake = false,
    muted = false,
    onLanguage = () => {},
    onBolBahiRpc = async () => ({ ok: false }),
    onSessionEnd = () => {},
  } = {},
) {
  const room = new Room({
    audioCaptureDefaults: { echoCancellation: true, noiseSuppression: true },
  })
  const abort = new AbortController()
  const audio = new Set()
  let over = false
  let manualStop = false
  let joinTimer = null
  let maxCallTimer = null
  let agentIdentity = null
  let isMuted = Boolean(muted)
  let isConnected = false
  let reconnectAttempts = 0

  // Acquire Screen Wake Lock for all-day shop presence
  requestWakeLock()

  const handleVisibilityChange = () => {
    if (document.visibilityState === 'visible' && !over && !manualStop && !wakeLockSentinel) {
      requestWakeLock()
    }
  }
  document.addEventListener('visibilitychange', handleVisibilityChange)

  const stopMicrophone = () => {
    for (const publication of room.localParticipant.trackPublications.values()) {
      publication.track?.stop()
    }
  }

  // End the voice session
  const end = (error = null, isManual = false) => {
    if (isManual) manualStop = true
    if (over) return
    over = true

    clearTimeout(joinTimer)
    clearTimeout(maxCallTimer)
    abort.abort()
    releaseWakeLock()
    document.removeEventListener('visibilitychange', handleVisibilityChange)

    for (const element of audio) {
      element.muted = true
      element.remove()
    }
    audio.clear()
    stopMicrophone()
    room.disconnect()

    onChange({
      status: error ? 'error' : 'idle',
      isMuted: true,
      error,
      needsAudioTap: false,
    })
    onSessionEnd()
  }

  // Set maximum session duration (8 hours dukaan limit)
  maxCallTimer = setTimeout(() => {
    console.info('Max dukaan call duration reached (8h). Ending cleanly.')
    end(null, true)
  }, MAX_CALL_MS)

  const getAgentIdentity = () => {
    if (agentIdentity) return agentIdentity
    for (const p of room.remoteParticipants.values()) {
      if (p.kind === ParticipantKind.AGENT) {
        agentIdentity = p.identity
        return p.identity
      }
    }
    const firstRemote = room.remoteParticipants.values().next().value
    if (firstRemote) return firstRemote.identity
    return null
  }

  const isAgent = (participant) => participant?.kind === ParticipantKind.AGENT

  const followAgent = (participant) => {
    if (over || !isAgent(participant)) return
    const status = AGENT_STATUS[participant.attributes['lk.agent.state']]
    if (!status) return
    clearTimeout(joinTimer)
    agentIdentity = participant.identity

    // If mic is currently muted, user status is 'muted' unless Munim ji is actively speaking/thinking
    const effectiveStatus = isMuted
      ? (status === 'speaking' || status === 'thinking' ? status : 'muted')
      : status

    onChange({ status: effectiveStatus, isMuted, error: null })
  }

  room
    .on(RoomEvent.ParticipantConnected, followAgent)
    .on(RoomEvent.ParticipantAttributesChanged, (_, participant) => followAgent(participant))
    .on(RoomEvent.ParticipantDisconnected, (participant) => {
      if (isAgent(participant)) {
        if (!manualStop) {
          onChange({ status: 'connecting', error: ERRORS.lost })
          const delay = Math.min(1000 * 2 ** reconnectAttempts, 10000)
          reconnectAttempts++
          setTimeout(() => {
            if (!over && !manualStop) connect()
          }, delay)
        } else {
          end()
        }
      }
    })
    .on(RoomEvent.Disconnected, () => {
      isConnected = false
      if (!manualStop && !over) {
        onChange({ status: 'connecting', error: ERRORS.lost })
        const delay = Math.min(1000 * 2 ** reconnectAttempts, 10000)
        reconnectAttempts++
        setTimeout(() => {
          if (!over && !manualStop) connect()
        }, delay)
      } else {
        end()
      }
    })
    .on(RoomEvent.TrackSubscribed, (track) => {
      if (over || track.kind !== Track.Kind.Audio) return
      const element = track.attach()
      audio.add(element)
      document.body.append(element)
    })
    .on(RoomEvent.AudioPlaybackStatusChanged, () => {
      if (!over) onChange({ needsAudioTap: !room.canPlaybackAudio })
    })

  // Captions stream from Sarvam STT (transliterated to clean Roman Hinglish)
  room.registerTextStreamHandler('lk.transcription', async (reader, sender) => {
    const id = reader.info.attributes?.['lk.segment_id'] || reader.info.id
    const from = sender.identity === room.localParticipant.identity ? 'user' : 'munim'
    let text = ''
    try {
      for await (const chunk of reader) {
        if (over) return
        text += chunk
        const transliterated = devanagariToHinglish(text)
        const caption = { id: `${from}-${id}`, from, text: transliterated }
        onChange((state) => {
          const known = state.captions.some((c) => c.id === caption.id)
          const captions = known
            ? state.captions.map((c) => (c.id === caption.id ? caption : c))
            : [...state.captions, caption].slice(-MAX_CAPTIONS)
          return { captions }
        })
      }
    } catch {
      // Ignored if call closed mid-stream
    }
  })

  // Register BolBahi RPC handlers
  const BOLBAHI_METHODS = [
    'bolbahi.start_bill',
    'bolbahi.set_customer',
    'bolbahi.add_items',
    'bolbahi.add_item',
    'bolbahi.add_item_by_amount',
    'bolbahi.remove_item',
    'bolbahi.set_quantity',
    'bolbahi.cancel_bill',
    'bolbahi.finalize_bill',
    'bolbahi.set_rate',
    'bolbahi.set_customer_phone',
    'bolbahi.send_bill',
    'bolbahi.record_payment',
    'bolbahi.add_stock',
    'bolbahi.check_balance',
    'bolbahi.list_pending',
    'bolbahi.check_stock',
    'bolbahi.low_stock',
    'bolbahi.daily_summary',
    'bolbahi.remind_customer',
    'bolbahi.undo_last',
    'bolbahi.end_session',
  ]

  for (const method of BOLBAHI_METHODS) {
    room.registerRpcMethod(method, async ({ callerIdentity, payload }) => {
      if (over) return JSON.stringify({ ok: false, error: 'Session closed' })
      let data = {}
      try {
        data = JSON.parse(payload)
      } catch {}

      if (method === 'bolbahi.end_session') {
        setTimeout(() => end(null, true), 100)
        return JSON.stringify({ ok: true, spoken_hint: 'Dukaan session band kar diya.' })
      }

      try {
        const res = await onBolBahiRpc(method, data)
        return typeof res === 'string' ? res : JSON.stringify(res)
      } catch (err) {
        console.error(`Error handling RPC ${method}:`, err)
        return JSON.stringify({ ok: false, error: err.message || 'Execution error' })
      }
    })
  }

  // Handle language updates, provider notices, and agent stop
  const onLanguageRpc = async ({ payload }) => {
    try {
      const data = JSON.parse(payload)
      if (typeof data.language === 'string') onLanguage(data.language)
    } catch {}
    return 'ok'
  }
  room.registerRpcMethod('bolbahi.language', onLanguageRpc)
  room.registerRpcMethod('drishti.language', onLanguageRpc)

  const onNoticeRpc = async ({ payload }) => {
    try {
      const data = JSON.parse(payload)
      end(data.message || ERRORS.service)
    } catch {}
    return 'ok'
  }
  room.registerRpcMethod('bolbahi.providerNotice', onNoticeRpc)
  room.registerRpcMethod('drishti.providerNotice', onNoticeRpc)

  const onStopRpc = async () => {
    end(null, true)
    return 'ok'
  }
  room.registerRpcMethod('bolbahi.stop', onStopRpc)
  room.registerRpcMethod('drishti.stop', onStopRpc)

  onChange({ ...INITIAL, status: 'connecting', isMuted })
  room.startAudio().catch(() => {})

  const connect = async () => {
    joinTimer = setTimeout(() => end(ERRORS.join), JOIN_TIMEOUT_MS)
    try {
      const { serverUrl, participantToken } = await fetchToken(language, wake, abort.signal)
      if (over) return
      await room.connect(serverUrl, participantToken)
      if (over) return room.disconnect()

      clearTimeout(joinTimer)
      isConnected = true
      reconnectAttempts = 0

      // If requested unmuted, enable mic; otherwise keep muted for warm standby
      if (!isMuted) {
        await room.localParticipant.setMicrophoneEnabled(true)
      } else {
        await room.localParticipant.setMicrophoneEnabled(false)
      }

      if (over) {
        stopMicrophone()
        return room.disconnect()
      }

      joinTimer = setTimeout(() => end(ERRORS.join), JOIN_TIMEOUT_MS)
      room.remoteParticipants.forEach(followAgent)

      onChange({
        status: isMuted ? 'muted' : 'listening',
        isMuted,
        error: null,
      })
    } catch (error) {
      if (over) return
      console.error('Voice session connection failed:', error)
      if (error.name === 'NotAllowedError') return end(ERRORS.mic)
      if (error.name === 'NotFoundError') return end(ERRORS.noMic)
      end(error instanceof SessionError ? error.message : ERRORS.token)
    }
  }

  connect()

  // Mute mic (plays tone, mutes track)
  const mute = async () => {
    if (over) return
    playMicOffTone()
    isMuted = true
    try {
      if (isConnected) {
        await room.localParticipant.setMicrophoneEnabled(false)
      }
    } catch (e) {
      console.warn('mute microphone error:', e)
    }
    onChange({ isMuted: true, status: 'muted' })
  }

  // Unmute mic (plays instant peep, unmutes track)
  const unmute = async () => {
    if (over) return
    playMicOnPeep()
    isMuted = false
    try {
      if (isConnected) {
        await room.localParticipant.setMicrophoneEnabled(true)
      }
    } catch (e) {
      console.warn('unmute microphone error:', e)
    }
    onChange({ isMuted: false, status: 'listening' })
  }

  // Toggle mic
  const toggleMic = async () => {
    if (isMuted) {
      await unmute()
    } else {
      await mute()
    }
  }

  // Push live catalog snapshot to agent
  const sendCatalogSnapshot = async (snapshot) => {
    if (over || !isConnected) return false
    const jsonStr = typeof snapshot === 'string' ? snapshot : JSON.stringify(snapshot)

    // Primary: LiveKit text stream topic 'bolbahi.snapshot'
    try {
      if (typeof room.localParticipant?.sendText === 'function') {
        await room.localParticipant.sendText(jsonStr, { topic: 'bolbahi.snapshot' })
        return true
      }
    } catch (e) {
      console.debug('sendText stream snapshot note:', e.message)
    }

    // Fallback: RPC 'bolbahi.set_snapshot'
    try {
      const agentId = getAgentIdentity()
      if (agentId && typeof room.localParticipant?.performRpc === 'function') {
        await room.localParticipant.performRpc({
          destinationIdentity: agentId,
          method: 'bolbahi.set_snapshot',
          payload: jsonStr,
        })
        return true
      }
    } catch (e) {
      console.debug('performRpc set_snapshot note:', e.message)
    }
    return false
  }

  // Typed turn RPC for debug testing without speaking (?debug=1)
  const sendTextTurn = async (text) => {
    if (over || !isConnected) return { ok: false, error: 'Session not active' }
    const trimmed = text?.trim()
    if (!trimmed) return { ok: false, error: 'Empty text' }

    try {
      const agentId = getAgentIdentity()
      if (typeof room.localParticipant?.performRpc === 'function') {
        const res = await room.localParticipant.performRpc({
          destinationIdentity: agentId || '',
          method: 'bolbahi.text_turn',
          payload: JSON.stringify({ text: trimmed }),
        })
        return { ok: true, result: res }
      }
      return { ok: false, error: 'RPC not available' }
    } catch (err) {
      console.error('sendTextTurn error:', err)
      return { ok: false, error: err.message || 'Text turn failed' }
    }
  }

  return {
    stop: () => end(null, true),
    enableAudio: () => room.startAudio().catch(() => {}),
    mute,
    unmute,
    toggleMic,
    isMuted: () => isMuted,
    sendCatalogSnapshot,
    sendTextTurn,
  }
}

