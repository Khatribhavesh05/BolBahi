import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { LANGUAGES } from '../languages.js'
import { SessionContext } from './useSession.js'
import { INITIAL, startCall } from './voiceSession.js'

const LANGUAGE_KEY = 'bolbahi.language'
const known = (code) => LANGUAGES.some((l) => l.value === code)

function savedLanguage() {
  try {
    const saved = localStorage.getItem(LANGUAGE_KEY)
    return known(saved) ? saved : 'hinglish'
  } catch {
    return 'hinglish'
  }
}

export function SessionProvider({
  children,
  onBolBahiRpc = async () => ({ ok: false }),
  getCatalogSnapshot = null,
  shopState = null,
}) {
  const [state, setState] = useState(INITIAL)
  const [language, setLanguageState] = useState(savedLanguage)
  const [started, setStarted] = useState(false)
  const call = useRef(null)
  const startedRef = useRef(false)
  const active = !['idle', 'error'].includes(state.status)
  const rpcRef = useRef(onBolBahiRpc)
  rpcRef.current = onBolBahiRpc
  const snapshotRef = useRef(getCatalogSnapshot)
  snapshotRef.current = getCatalogSnapshot

  const rememberLanguage = useCallback((value) => {
    if (!known(value)) return
    setLanguageState(value)
    try {
      localStorage.setItem(LANGUAGE_KEY, value)
    } catch {}
  }, [])

  const setLanguage = useCallback(
    (value) => {
      rememberLanguage(value)
    },
    [rememberLanguage],
  )

  const stop = useCallback(() => {
    startedRef.current = false
    setStarted(false)
    call.current?.stop()
  }, [])

  const start = useCallback(
    ({ wake = false, muted = false } = {}) => {
      call.current?.stop()
      startedRef.current = true
      setStarted(true)
      let mine = null
      const onChange = (patch) => {
        if (mine && call.current !== mine) return
        setState((s) => ({ ...s, ...(typeof patch === 'function' ? patch(s) : patch) }))
      }

      mine = startCall(language, onChange, {
        wake,
        muted,
        onLanguage: rememberLanguage,
        onBolBahiRpc: (method, data) => rpcRef.current(method, data),
        onSessionEnd: () => {
          if (call.current === mine) {
            call.current = null
          }
        },
      })
      call.current = mine
    },
    [language, rememberLanguage],
  )

  // Warm-connect silently with mic muted
  const warmConnect = useCallback(() => {
    if (call.current || startedRef.current) return
    start({ wake: true, muted: true })
  }, [start])

  // Preconnect warm on first user touch/click/key gesture anywhere on screen
  useEffect(() => {
    const handleFirstGesture = () => {
      if (!call.current && !startedRef.current) {
        warmConnect()
      }
      cleanup()
    }

    const cleanup = () => {
      window.removeEventListener('pointerdown', handleFirstGesture)
      window.removeEventListener('keydown', handleFirstGesture)
    }

    window.addEventListener('pointerdown', handleFirstGesture, { once: true, passive: true })
    window.addEventListener('keydown', handleFirstGesture, { once: true, passive: true })

    return cleanup
  }, [warmConnect])

  const toggleMic = useCallback(() => {
    if (call.current) {
      call.current.toggleMic()
    } else {
      // Direct cold start from mic tap: immediately unmute with peep
      start({ wake: true, muted: false })
    }
  }, [start])

  const mute = useCallback(() => {
    call.current?.mute()
  }, [])

  const unmute = useCallback(() => {
    if (call.current) {
      call.current.unmute()
    } else {
      start({ wake: true, muted: false })
    }
  }, [start])

  const sendSnapshot = useCallback(
    (customSnapshot) => {
      if (!call.current) return Promise.resolve(false)
      const snap = customSnapshot || (snapshotRef.current ? snapshotRef.current() : null)
      if (!snap) return Promise.resolve(false)
      return call.current.sendCatalogSnapshot(snap)
    },
    [],
  )

  const sendTextTurn = useCallback((text) => {
    if (!call.current) return Promise.resolve({ ok: false, error: 'Session not started' })
    return call.current.sendTextTurn(text)
  }, [])

  // Push updated snapshot to Python voice agent whenever shopState changes or connection becomes ready
  useEffect(() => {
    if (active && call.current && snapshotRef.current) {
      const snap = snapshotRef.current()
      if (snap) {
        call.current.sendCatalogSnapshot(snap)
      }
    }
  }, [active, shopState])

  const enableAudio = useCallback(() => call.current?.enableAudio(), [])

  useEffect(() => () => call.current?.stop(), [])

  const value = useMemo(
    () => ({
      ...state,
      active,
      started,
      isMuted: state.isMuted ?? true,
      language,
      setLanguage,
      start,
      stop,
      toggleMic,
      mute,
      unmute,
      sendSnapshot,
      sendTextTurn,
      enableAudio,
    }),
    [
      state,
      active,
      started,
      language,
      setLanguage,
      start,
      stop,
      toggleMic,
      mute,
      unmute,
      sendSnapshot,
      sendTextTurn,
      enableAudio,
    ],
  )

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>
}
