import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { SessionContext } from './useSession.js'
import { INITIAL, startCall } from './voiceSession.js'

const LANGUAGE_KEY = 'drishti.language'
const LANGUAGES = ['hinglish', 'hi', 'en']

function savedLanguage() {
  try {
    const saved = localStorage.getItem(LANGUAGE_KEY)
    return LANGUAGES.includes(saved) ? saved : 'hinglish'
  } catch {
    return 'hinglish'
  }
}

// Holds the call above the pages, so moving between them does not drop it.
export function SessionProvider({ children }) {
  const [state, setState] = useState(INITIAL)
  const [language, setLanguageState] = useState(savedLanguage)
  const call = useRef(null)
  const active = !['idle', 'error'].includes(state.status)

  const setLanguage = useCallback((value) => {
    setLanguageState(value)
    try {
      localStorage.setItem(LANGUAGE_KEY, value)
    } catch {
      // private browsing: the choice lasts until the page is closed
    }
  }, [])

  const stop = useCallback(() => {
    call.current?.stop()
  }, [])

  // `wake`: started with the simulated "Hey Drishti".
  const start = useCallback(
    ({ wake = false } = {}) => {
      call.current?.stop()
      // A stopped call must not change the state of the one that replaced it.
      let mine = null
      const onChange = (patch) => {
        if (mine && call.current !== mine) return
        setState((s) => ({ ...s, ...(typeof patch === 'function' ? patch(s) : patch) }))
      }
      mine = startCall(language, onChange, { wake })
      call.current = mine
    },
    [language],
  )

  const enableAudio = useCallback(() => call.current?.enableAudio(), [])

  useEffect(() => () => call.current?.stop(), [])

  const value = useMemo(
    () => ({ ...state, active, language, setLanguage, start, stop, enableAudio }),
    [state, active, language, setLanguage, start, stop, enableAudio],
  )
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>
}
