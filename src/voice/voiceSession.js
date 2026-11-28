// One voice call with Drishti, kept apart from React: token, room, microphone, her audio, captions.
import { ParticipantKind, Room, RoomEvent, Track } from 'livekit-client'
import { checkNote } from './noteCamera.js'

export const JOIN_TIMEOUT_MS = 25_000
const PIN_TIMEOUT_MS = 60_000
// The longest the agent may stay "thinking" before the call is treated as stuck.
export const SILENT_TIMEOUT_MS = 8_000
const MAX_CAPTIONS = 20

export const ERRORS = {
  mic: 'The microphone is blocked. Allow the microphone for this site, then press Start.',
  noMic: 'No microphone was found.',
  join: 'Drishti did not answer.',
  token: 'Could not start the voice session.',
  lost: 'The connection was lost.',
  silent: 'Drishti stopped answering.',
  service: 'A voice service is not working right now.',
}

export const INITIAL = { status: 'idle', error: null, captions: [], messages: null, payment: null, pin: null, camera: null, note: null, needsAudioTap: false, demo: false, choices: [], notice: null, offerDemo: false }

// What the page shows for the state the agent reports.
const AGENT_STATUS = { listening: 'listening', idle: 'listening', thinking: 'thinking', speaking: 'speaking' }

class SessionError extends Error {}

const isPayment = (data) => typeof data.payee === 'string' && Number.isInteger(data.amount)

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
 * Starts a live call. `onChange(patch | fn)` receives state updates. `onFallback(reason)` is called,
 * after the call has been closed, when the live assistant cannot be used. Returns {stop, enableAudio}.
 */
export function startCall(language, onChange, { wake = false, onFallback }) {
  const room = new Room({ audioCaptureDefaults: { echoCancellation: true, noiseSuppression: true } })
  const abort = new AbortController()
  const audio = new Set()
  let over = false
  let joinTimer = null
  let silentTimer = null
  let finishPin = null // set while the PIN screen is open
  let noteCheck = null // set while the camera check runs

  const stopMicrophone = () => {
    for (const publication of room.localParticipant.trackPublications.values()) publication.track?.stop()
  }

  // Ends the call once. The microphone is released whatever step the call had reached.
  const end = (error = null) => {
    if (over) return
    over = true
    clearTimeout(joinTimer)
    clearTimeout(silentTimer)
    window.removeEventListener('offline', goOffline)
    abort.abort()
    for (const element of audio) {
      element.muted = true
      element.remove()
    }
    audio.clear()
    finishPin?.('cancelled')
    noteCheck?.cancel()
    stopMicrophone()
    room.disconnect()
    // Message and payment details do not stay on the screen after the call.
    onChange({
      status: error ? 'error' : 'idle',
      error,
      offerDemo: Boolean(error),
      messages: null,
      payment: null,
      pin: null,
      camera: null,
      note: null,
      needsAudioTap: false,
    })
  }

  // The live assistant cannot be used: drop everything pending and hand over to demo mode.
  const fallBack = (reason) => {
    if (over) return
    end()
    onFallback(reason)
  }
  const goOffline = () => fallBack('No internet connection.')
  window.addEventListener('offline', goOffline)

  const isAgent = (participant) => participant?.kind === ParticipantKind.AGENT

  const followAgent = (participant) => {
    if (over || !isAgent(participant)) return
    const status = AGENT_STATUS[participant.attributes['lk.agent.state']]
    if (!status) return
    clearTimeout(joinTimer)
    clearTimeout(silentTimer)
    if (status === 'thinking' && !finishPin && !noteCheck) {
      silentTimer = setTimeout(() => fallBack(ERRORS.silent), SILENT_TIMEOUT_MS)
    }
    onChange({ status })
  }

  room
    .on(RoomEvent.ParticipantConnected, followAgent)
    .on(RoomEvent.ParticipantAttributesChanged, (_, participant) => followAgent(participant))
    // The agent ends a quiet or over-long call by leaving: close the microphone too.
    .on(RoomEvent.ParticipantDisconnected, (participant) => {
      if (isAgent(participant)) end()
    })
    .on(RoomEvent.Disconnected, () => fallBack(ERRORS.lost))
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
  onAgentRpc('drishti.providerNotice', (data) => setTimeout(() => fallBack(data.message || ERRORS.service), 0))
  onAgentRpc('drishti.showMessages', (data) => {
    if (typeof data.contact === 'string' && Array.isArray(data.thread)) onChange({ messages: data, payment: null, note: null })
  })
  onAgentRpc('drishti.showPayment', (data) => {
    if (isPayment(data)) onChange({ payment: data, messages: null, note: null })
  })

  // The banknote check: the camera is on only while this runs. The picture goes to our server,
  // not into the call; the agent gets only the result.
  room.registerRpcMethod('drishti.captureNote', async ({ callerIdentity }) => {
    if (over || !isAgent(room.remoteParticipants.get(callerIdentity))) return 'ignored'
    if (noteCheck) return JSON.stringify({ status: 'cancelled' })
    onChange({ messages: null, payment: null, note: null })
    noteCheck = checkNote((camera) => {
      if (!over) onChange({ camera })
    })
    const note = await noteCheck.result
    noteCheck = null
    if (!over) onChange({ camera: null, note })
    return JSON.stringify(note)
  })

  // The demo PIN. The microphone is released first and comes back only when the screen has closed.
  // The answer is "submitted" or "cancelled" and nothing else.
  room.registerRpcMethod('drishti.openPin', async ({ callerIdentity, payload }) => {
    if (over || !isAgent(room.remoteParticipants.get(callerIdentity))) return 'ignored'
    if (finishPin) return 'cancelled'
    let details
    try {
      details = JSON.parse(payload)
    } catch {
      return 'cancelled'
    }
    if (!isPayment(details)) return 'cancelled'
    let timer = null
    const answer = new Promise((resolve) => {
      finishPin = (result) => {
        clearTimeout(timer)
        finishPin = null
        onChange({ pin: null })
        resolve(result === 'submitted' ? 'submitted' : 'cancelled')
      }
    })
    try {
      for (const { track } of [...room.localParticipant.trackPublications.values()]) {
        if (track) await room.localParticipant.unpublishTrack(track, true)
      }
    } catch (error) {
      console.error('Could not turn the microphone off:', error)
      finishPin?.('cancelled')
    }
    if (over) return 'cancelled'
    if (finishPin) {
      timer = setTimeout(() => finishPin?.('cancelled'), PIN_TIMEOUT_MS)
      onChange({ pin: { payee: details.payee, amount: details.amount, finish: finishPin } })
    }
    const result = await answer
    if (over) return 'cancelled'
    try {
      await room.localParticipant.setMicrophoneEnabled(true)
      if (over) stopMicrophone()
    } catch (error) {
      console.error('Could not turn the microphone on again:', error)
      setTimeout(() => end(ERRORS.mic), 0)
    }
    return result
  })

  onChange({ ...INITIAL, status: 'connecting' })
  // Called inside the click or key press, which is what lets the browser play sound.
  room.startAudio().catch(() => {})

  const connect = async () => {
    joinTimer = setTimeout(() => fallBack(ERRORS.join), JOIN_TIMEOUT_MS)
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
    joinTimer = setTimeout(() => fallBack(ERRORS.join), JOIN_TIMEOUT_MS)
    room.remoteParticipants.forEach(followAgent)
  }

  connect().catch((error) => {
    if (over) return
    console.error('Voice session failed:', error)
    if (error.name === 'NotAllowedError') return end(ERRORS.mic)
    if (error.name === 'NotFoundError') return end(ERRORS.noMic)
    fallBack(error instanceof SessionError ? error.message : ERRORS.token)
  })

  return {
    stop: () => end(),
    enableAudio: () => room.startAudio().catch(() => {}),
  }
}
