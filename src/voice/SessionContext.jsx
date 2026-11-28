import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { startDemo } from '../demo/demoEngine.js'
import script from '../demo/script.json'
import { preload, unlock, voice } from '../demo/voice.js'
import { SessionContext } from './useSession.js'
import { INITIAL, startCall } from './voiceSession.js'

const LANGUAGE_KEY = 'drishti.language'
const DEMO_KEY = 'drishti.demo'
const LANGUAGES = ['hinglish', 'hi', 'en']

const read = (key) => {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}

const write = (key, value) => {
  try {
    localStorage.setItem(key, value)
  } catch {
    // private browsing: the choice lasts until the page is closed
  }
}

// Holds the call, live or demo, above the pages, so moving between them does not drop it.
export function SessionProvider({ children }) {
  const [state, setState] = useState(INITIAL)
  const [language, setLanguageState] = useState(() => (LANGUAGES.includes(read(LANGUAGE_KEY)) ? read(LANGUAGE_KEY) : 'hinglish'))
  const [demoMode, setDemoModeState] = useState(() => read(DEMO_KEY) === 'on')
  const call = useRef(null)
  const active = !['idle', 'error'].includes(state.status)

  const setLanguage = useCallback((value) => {
    setLanguageState(value)
    write(LANGUAGE_KEY, value)
  }, [])

  const setDemoMode = useCallback((on) => {
    setDemoModeState(on)
    write(DEMO_KEY, on ? 'on' : 'off')
  }, [])

  const stop = useCallback(() => {
    call.current?.stop()
  }, [])

  // `options`: wake (the simulated "Hey Drishti"), demo (use demo mode this once).
  const start = useCallback(
    ({ wake = false, demo = false } = {}) => {
      unlock() // inside the user's press, so that sound is allowed later
      call.current?.stop()

      const launch = (create) => {
        // A call that has been replaced must not change the state of its successor.
        let mine = null
        const onChange = (patch) => {
          if (mine && call.current !== mine) return
          setState((s) => ({ ...s, ...(typeof patch === 'function' ? patch(s) : patch) }))
        }
        mine = create(onChange)
        call.current = mine
        return mine
      }

      const runDemo = (notice, greetWake = false) =>
        launch((onChange) => startDemo({ script, language, onChange, voice, notice, wake: greetWake }))

      if (demo || demoMode) return void runDemo(null, wake)
      if (!navigator.onLine) return void runDemo('No internet connection.', wake)

      const live = launch((onChange) =>
        startCall(language, onChange, {
          wake,
          onFallback: (reason) => {
            if (call.current === live) runDemo(reason)
          },
        }),
      )
    },
    [language, demoMode],
  )

  const choose = useCallback((id) => call.current?.choose?.(id), [])
  const enableAudio = useCallback(() => call.current?.enableAudio(), [])

  useEffect(() => {
    preload(script) // while the network is there
    return () => call.current?.stop()
  }, [])

  const value = useMemo(
    () => ({ ...state, active, language, setLanguage, demoMode, setDemoMode, start, stop, choose, enableAudio }),
    [state, active, language, setLanguage, demoMode, setDemoMode, start, stop, choose, enableAudio],
  )
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>
}
