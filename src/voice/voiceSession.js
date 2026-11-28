// One voice call with Drishti, kept apart from React: token, room, microphone, her audio, captions.
import { ParticipantKind, Room, RoomEvent, Track } from 'livekit-client'
import { savePlace, savedPlace } from './places.js'

export const JOIN_TIMEOUT_MS = 25_000
const MAX_CAPTIONS = 20

export const ERRORS = {
  mic: 'The microphone is blocked. Allow the microphone for this site, then press Start.',
  noMic: 'No microphone was found.',
  join: 'Drishti did not answer. Please press Start to try again.',
  token: 'Could not start the voice session. Check your connection and try again.',
  lost: 'The connection was lost. Press Start to try again.',
  service: 'A voice service is not working right now.',
  send: 'The document could not be sent to Drishti. Please try again.',
}

export const INITIAL = { status: 'idle', error: null, captions: [], reader: null, scam: null, answer: null, needsAudioTap: false }

// What the page shows for the state the agent reports.
const AGENT_STATUS = { listening: 'listening', idle: 'listening', thinking: 'thinking', speaking: 'speaking' }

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

/**
 * Starts a call. `onChange(patch | fn)` receives state updates; `onLanguage(code)` hears that
 * Drishti changed language, and `onCamera(action)` that she asked for the camera. `document` is given to her as soon as she is ready, with the `action`
 * its button asked for. Returns {stop, enableAudio, sendDocument, control}.
 */
export function startCall(language, onChange, { wake = false, document: first = null, action = '', onLanguage = () => {}, onCamera = () => {}, onEmergency = () => {} } = {}) {
  const room = new Room({ audioCaptureDefaults: { echoCancellation: true, noiseSuppression: true } })
  const abort = new AbortController()
  const audio = new Set()
  let over = false
  let joinTimer = null
  let agent = null // Drishti's identity, once she is ready
  let waiting = first ? { document: first, action } : null // a document to give her then

  const stopMicrophone = () => {
    for (const publication of room.localParticipant.trackPublications.values()) publication.track?.stop()
  }

  // Ends the call once. The microphone is released whatever step the call had reached.
  const end = (error = null) => {
    if (over) return
    over = true
    clearTimeout(joinTimer)
    abort.abort()
    for (const element of audio) {
      element.muted = true
      element.remove()
    }
    audio.clear()
    stopMicrophone()
    room.disconnect()
    // What was said about the document does not stay on the screen after the call.
    onChange({
      status: error ? 'error' : 'idle',
      error,
      reader: null,
      scam: null,
      answer: null,
      needsAudioTap: false,
    })
  }

  // The words go as a data stream to Drishti only (an RPC message is too small for a document).
  const deliver = async ({ document: doc, action: wanted }) => {
    const place = savedPlace(doc.docId)
    try {
      await room.localParticipant.sendText(doc.text, {
        topic: 'drishti.document',
        destinationIdentities: [agent],
        attributes: {
          docType: doc.docType,
          docId: doc.docId,
          truncated: String(Boolean(doc.truncated)),
          position: String(place.position),
          rate: String(place.rate),
          action: wanted || '',
        },
      })
    } catch (error) {
      console.error('Could not send the document:', error)
      if (!over) onChange({ error: ERRORS.send })
    }
  }

  const sendDocument = (doc, wanted = '') => {
    if (over) return
    onChange({ reader: null, scam: null, answer: null, error: null })
    waiting = { document: doc, action: wanted }
    if (!agent) return
    deliver(waiting)
    waiting = null
  }

  // A button on the page. Resolves false when Drishti could not be asked.
  const control = async (name, details = {}) => {
    if (over || !agent) return false
    try {
      const reply = await room.localParticipant.performRpc({
        destinationIdentity: agent,
        method: 'drishti.control',
        payload: JSON.stringify({ action: name, ...details }),
      })
      return reply === 'ok'
    } catch (error) {
      console.error('Could not reach Drishti:', error)
      return false
    }
  }

  const isAgent = (participant) => participant?.kind === ParticipantKind.AGENT

  const followAgent = (participant) => {
    if (over || !isAgent(participant)) return
    const status = AGENT_STATUS[participant.attributes['lk.agent.state']]
    if (!status) return
    clearTimeout(joinTimer)
    onChange({ status })
    agent = participant.identity
    if (waiting) {
      deliver(waiting)
      waiting = null
    }
  }

  room
    .on(RoomEvent.ParticipantConnected, followAgent)
    .on(RoomEvent.ParticipantAttributesChanged, (_, participant) => followAgent(participant))
    // The agent ends a quiet or over-long call by leaving: close the microphone too.
    .on(RoomEvent.ParticipantDisconnected, (participant) => {
      if (isAgent(participant)) end()
    })
    .on(RoomEvent.Disconnected, () => end(ERRORS.lost))
    .on(RoomEvent.TrackSubscribed, (track) => {
      if (over || track.kind !== Track.Kind.Audio) return
      const element = track.attach()
      audio.add(element)
      document.body.append(element)
    })
    .on(RoomEvent.AudioPlaybackStatusChanged, () => {
      if (!over) onChange({ needsAudioTap: !room.canPlaybackAudio })
    })

  room.registerTextStreamHandler('lk.transcription', async (reader, sender) => {
    const id = reader.info.attributes?.['lk.segment_id'] || reader.info.id
    const from = sender.identity === room.localParticipant.identity ? 'user' : 'drishti'
    let text = ''
    try {
      for await (const chunk of reader) {
        if (over) return
        text += chunk
        const caption = { id: `${from}-${id}`, from, text }
        onChange((state) => {
          const known = state.captions.some((c) => c.id === caption.id)
          const captions = known
            ? state.captions.map((c) => (c.id === caption.id ? caption : c))
            : [...state.captions, caption].slice(-MAX_CAPTIONS)
          return { captions }
        })
      }
    } catch {
      // The call closed while a caption was still arriving.
    }
  })

  // Messages from the agent. Anyone else in the room is ignored.
  const onAgentRpc = (method, handle) =>
    room.registerRpcMethod(method, async ({ callerIdentity, payload }) => {
      if (over || !isAgent(room.remoteParticipants.get(callerIdentity))) return 'ignored'
      let data = {}
      try {
        data = JSON.parse(payload)
      } catch {
        // an empty or broken payload carries nothing
      }
      handle(data)
      return 'ok'
    })

  // The user said stop. Answer first: ending the call here at once would drop the reply.
  onAgentRpc('drishti.stop', () => setTimeout(() => end(), 0))
  onAgentRpc('drishti.providerNotice', (data) => setTimeout(() => end(data.message || ERRORS.service), 0))
  // Where the reading is: shown on the page and remembered on this device.
  onAgentRpc('drishti.reader', (data) => {
    if (typeof data.docId !== 'string' || !Number.isInteger(data.index)) return
    savePlace(data.docId, data.index, data.rate)
    onChange({ reader: data })
  })
  onAgentRpc('drishti.scam', (data) => {
    if (['risky', 'normal', 'unknown'].includes(data.verdict)) onChange({ scam: data })
  })
  onAgentRpc('drishti.answer', (data) => {
    if (typeof data.text === 'string') onChange({ answer: data.text })
  })
  // "Photo lo": open the camera on the page, or take the picture if it is open.
  onAgentRpc('drishti.camera', (data) => onCamera(data.action))
  // "Madad chahiye": the page shows the emergency numbers.
  onAgentRpc('drishti.emergency', () => onEmergency())
  onAgentRpc('drishti.language', (data) => {
    if (typeof data.language === 'string') onLanguage(data.language)
  })

  onChange({ ...INITIAL, status: 'connecting' })
  // Called inside the click or key press, which is what lets the browser play sound.
  room.startAudio().catch(() => {})

  const connect = async () => {
    joinTimer = setTimeout(() => end(ERRORS.join), JOIN_TIMEOUT_MS)
    const { serverUrl, participantToken } = await fetchToken(language, wake, abort.signal)
    if (over) return
    await room.connect(serverUrl, participantToken)
    if (over) return room.disconnect()
    // Waiting for the person to answer the permission question is not the agent being slow.
    clearTimeout(joinTimer)
    await room.localParticipant.setMicrophoneEnabled(true)
    if (over) {
      for (const publication of room.localParticipant.trackPublications.values()) publication.track?.stop()
      return room.disconnect()
    }
    joinTimer = setTimeout(() => end(ERRORS.join), JOIN_TIMEOUT_MS)
    room.remoteParticipants.forEach(followAgent)
  }

  connect().catch((error) => {
    if (over) return
    console.error('Voice session failed:', error)
    if (error.name === 'NotAllowedError') return end(ERRORS.mic)
    if (error.name === 'NotFoundError') return end(ERRORS.noMic)
    end(error instanceof SessionError ? error.message : ERRORS.token)
  })

  return {
    stop: () => end(),
    enableAudio: () => room.startAudio().catch(() => {}),
    sendDocument,
    control,
  }
}
