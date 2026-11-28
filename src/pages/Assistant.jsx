import { useEffect, useRef } from 'react'
import Captions from '../components/Captions.jsx'
import DocumentPanel from '../components/DocumentPanel.jsx'
import InputPanel from '../components/InputPanel.jsx'
import LanguageSelect from '../components/LanguageSelect.jsx'
import StatusBanner from '../components/StatusBanner.jsx'
import { SECONDARY } from '../components/styles.js'
import TalkButton from '../components/TalkButton.jsx'
import { useText } from '../i18n.js'
import { useSession } from '../voice/useSession.js'
import useTalkState from '../voice/useTalkState.js'

export default function Assistant() {
  const { active, needsAudioTap, doc, start, enableAudio } = useSession()
  const t = useText()
  const state = useTalkState()
  const talkButton = useRef(null)
  const documentArea = useRef(null)
  const wasActive = useRef(active)

  // When a call ends and the focused control is gone, put focus on the talk button.
  useEffect(() => {
    if (wasActive.current && !active && document.activeElement === document.body) talkButton.current?.focus()
    wasActive.current = active
  }, [active])

  // A new document: bring it into view.
  useEffect(() => {
    if (doc) documentArea.current?.scrollIntoView({ block: 'start' })
  }, [doc])

  const idleLabel = state === 'stopped' ? t.talkAgain : t.talk

  return (
    <div lang={t.tag}>
      <h1 className="mb-4 text-center text-display font-extrabold">{t.title}</h1>
      {/* One column on a phone; the camera comes first. */}
      <div className="grid items-start gap-6 sm:grid-cols-2">
        <div className="space-y-6">
          <InputPanel />
          <div ref={documentArea} className="empty:hidden">
            <DocumentPanel />
          </div>
        </div>
        <div className="space-y-6">
          <div className="flex flex-col items-center gap-3">
            <StatusBanner />
            <TalkButton ref={talkButton} state={state} label={active ? t.state[state] : idleLabel} onStart={() => start()} />
            {needsAudioTap && (
              <button type="button" onClick={enableAudio} className={SECONDARY}>
                {t.audioTap}
              </button>
            )}
            {!active && (
              <button type="button" onClick={() => start({ wake: true })} className={SECONDARY}>
                {t.wake}
              </button>
            )}
            <LanguageSelect />
          </div>
          <Captions />
        </div>
      </div>
    </div>
  )
}
