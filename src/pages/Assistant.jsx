import { useEffect, useRef } from 'react'
import CameraPanel from '../components/CameraPanel.jsx'
import Captions from '../components/Captions.jsx'
import DemoChoices from '../components/DemoChoices.jsx'
import MessagesPanel from '../components/MessagesPanel.jsx'
import PaymentPanel from '../components/PaymentPanel.jsx'
import StartButton from '../components/StartButton.jsx'
import StatusBanner from '../components/StatusBanner.jsx'
import { useSession } from '../voice/useSession.js'

const WIDE = 'mt-4 min-h-20 w-full cursor-pointer rounded-lg font-bold'

export default function Assistant() {
  const { active, needsAudioTap, offerDemo, start, enableAudio } = useSession()
  const startButton = useRef(null)
  const wasActive = useRef(active)

  // When a call ends, the button that had focus is gone: put focus on Start.
  useEffect(() => {
    if (wasActive.current && !active && document.activeElement === document.body) startButton.current?.focus()
    wasActive.current = active
  }, [active])

  return (
    <>
      <h1 className="mb-6 text-4xl font-bold">Assistant</h1>
      <StatusBanner />
      {!active && (
        <div className="mt-6">
          <StartButton ref={startButton} onClick={() => start()} />
        </div>
      )}
      {!active && offerDemo && (
        <button type="button" onClick={() => start({ demo: true })} className={`${WIDE} border-4 border-accent`}>
          Try demo mode
        </button>
      )}
      {needsAudioTap && (
        <button type="button" onClick={enableAudio} className={`${WIDE} bg-accent text-bg`}>
          Turn on Drishti&apos;s voice
        </button>
      )}
      <DemoChoices />
      <MessagesPanel />
      <PaymentPanel />
      <CameraPanel />
      <Captions />
    </>
  )
}
