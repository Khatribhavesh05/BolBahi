import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { LANGUAGES } from '../languages.js'
import { fingerprint } from './places.js'
import { InputError, readOnServer } from './readInput.js'
import { SessionContext } from './useSession.js'
import { INITIAL, startCall } from './voiceSession.js'

const LANGUAGE_KEY = 'drishti.language'
const known = (code) => LANGUAGES.some((l) => l.value === code)

function savedLanguage() {
  try {
    const saved = localStorage.getItem(LANGUAGE_KEY)
    return known(saved) ? saved : 'hinglish'
  } catch {
    return 'hinglish'
  }
}

// Holds the call and the current document above the pages, so moving between them loses neither.
export function SessionProvider({ children }) {
  const [state, setState] = useState(INITIAL)
  const [language, setLanguageState] = useState(savedLanguage)
  // true once a call has been started, so "off" can be told from "stopped"
  const [started, setStarted] = useState(false)
  const [doc, setDoc] = useState(null) // {text, docType, truncated, docId}
  const [input, setInput] = useState({ busy: false, problem: null })
  const [cameraOpen, setCameraOpen] = useState(false)
  const [cameraSnap, setCameraSnap] = useState(0) // counts photos asked for by voice
  const cameraOpenRef = useRef(false)
  const [emergencyRequest, setEmergencyRequest] = useState(0) // counts "madad chahiye" said by voice
  const onEmergency = useCallback(() => setEmergencyRequest((n) => n + 1), [])
  const call = useRef(null)
  const reading = useRef(null)
  const active = !['idle', 'error'].includes(state.status)
  // read inside callbacks that must not change identity with every render
  const now = useRef({})
  now.current = { active, language, doc }

  const rememberLanguage = useCallback((value) => {
    if (!known(value)) return
    setLanguageState(value)
    now.current.language = value
    try {
      localStorage.setItem(LANGUAGE_KEY, value)
    } catch {
      // private browsing: the choice lasts until the page is closed
    }
  }, [])

  const setLanguage = useCallback(
    (value) => {
      rememberLanguage(value)
      if (now.current.active) call.current?.control('language', { language: value })
    },
    [rememberLanguage],
  )

  const stop = useCallback(() => {
    reading.current?.abort()
    call.current?.stop()
  }, [])

  const setCamera = useCallback((open) => {
    cameraOpenRef.current = open
    setCameraOpen(open)
  }, [])
  const openCamera = useCallback(() => setCamera(true), [setCamera])
  const closeCamera = useCallback(() => setCamera(false), [setCamera])
  // "Photo lo" from Drishti: open the camera, or take the picture if it is already open.
  const photoByVoice = useCallback(
    (action) => {
      if (action === 'capture' && cameraOpenRef.current) setCameraSnap((n) => n + 1)
      else setCamera(true)
    },
    [setCamera],
  )

  // `wake`: started with the simulated "Hey Drishti". A loaded document goes with the call.
  const start = useCallback(
    ({ wake = false, document = now.current.doc, action = '' } = {}) => {
      call.current?.stop()
      setStarted(true)
      // A stopped call must not change the state of the one that replaced it.
      let mine = null
      const onChange = (patch) => {
        if (mine && call.current !== mine) return
        setState((s) => ({ ...s, ...(typeof patch === 'function' ? patch(s) : patch) }))
      }
      mine = startCall(now.current.language, onChange, { wake, document, action, onLanguage: rememberLanguage, onCamera: photoByVoice, onEmergency })
      call.current = mine
    },
    [rememberLanguage, photoByVoice, onEmergency],
  )

  // A document, read or saved: shown, and handed to Drishti.
  const present = useCallback(
    (result) => {
      const next = { text: result.text, docType: result.docType, truncated: Boolean(result.truncated), docId: fingerprint(result.text) }
      setDoc(next)
      now.current.doc = next
      if (now.current.active) call.current.sendDocument(next)
      else start({ document: next })
    },
    [start],
  )

  // A saved document, opened again: the same as one just read, without reading it again.
  const openSaved = useCallback(
    (record) => {
      reading.current?.abort()
      setInput({ busy: false, problem: null })
      present(record)
    },
    [present],
  )

  // `prepare()` gives {kind, data}. The result is shown and handed to Drishti.
  const addDocument = useCallback(
    async (prepare) => {
      reading.current?.abort()
      const mine = new AbortController()
      reading.current = mine
      setInput({ busy: true, problem: null })
      try {
        const result = await readOnServer(await prepare(), mine.signal)
        if (mine.signal.aborted) return
        if (result.unclear) {
          setInput({ busy: false, problem: result.message })
          if (now.current.active) call.current?.control('unclear')
          return
        }
        setInput({ busy: false, problem: null })
        present(result)
      } catch (error) {
        if (mine.signal.aborted) return
        if (!(error instanceof InputError)) console.error('Reading failed:', error)
        setInput({ busy: false, problem: error instanceof InputError ? error.message : 'The document could not be read.' })
      } finally {
        // Stop pressed while reading: nothing is shown and nothing starts.
        if (mine.signal.aborted && reading.current === mine) setInput({ busy: false, problem: null })
      }
    },
    [start, present],
  )

  // A button about the document. With Drishti off, it starts her and asks.
  const control = useCallback(
    (action) => {
      if (now.current.active) return call.current?.control(action)
      if (now.current.doc) start({ action: action === 'play' ? 'read' : action })
    },
    [start],
  )

  const enableAudio = useCallback(() => call.current?.enableAudio(), [])

  useEffect(() => () => call.current?.stop(), [])

  // The camera closes with the call: a call that ends must not leave it on.
  useEffect(() => {
    if (!active) setCamera(false)
  }, [active, setCamera])

  const value = useMemo(
    () => ({
      ...state,
      active,
      started,
      language,
      doc,
      input,
      setLanguage,
      start,
      stop,
      enableAudio,
      addDocument,
      openSaved,
      control,
      cameraOpen,
      cameraSnap,
      emergencyRequest,
      openCamera,
      closeCamera,
    }),
    [state, active, started, language, doc, input, setLanguage, start, stop, enableAudio, addDocument, openSaved, control, cameraOpen, cameraSnap, openCamera, closeCamera, emergencyRequest],
  )
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>
}
