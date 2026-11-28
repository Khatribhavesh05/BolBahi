import { useEffect, useRef, useState } from 'react'
import { useSession } from '../voice/useSession.js'

const NAMES = { user: 'You', drishti: 'Drishti' }

export default function Captions() {
  const { captions } = useSession()
  // Off unless asked for: the captions repeat what is already being spoken.
  const [readAloud, setReadAloud] = useState(false)
  const box = useRef(null)

  useEffect(() => {
    if (box.current) box.current.scrollTop = box.current.scrollHeight
  }, [captions])

  return (
    <section aria-labelledby="captions-title" className="mt-6">
      <h2 id="captions-title" className="text-3xl font-bold">
        Captions
      </h2>
      <label className="flex min-h-16 items-center gap-3">
        <input
          type="checkbox"
          checked={readAloud}
          onChange={(e) => setReadAloud(e.target.checked)}
          className="size-7 accent-accent"
        />
        Screen reader reads captions
      </label>
      <div
        ref={box}
        tabIndex={0}
        aria-live={readAloud ? 'polite' : 'off'}
        aria-label="Conversation captions"
        className="max-h-96 overflow-y-auto"
      >
        {captions.length === 0 && <p>Nothing said yet.</p>}
        {captions.map((c) => (
          <p key={c.id} className="mt-3">
            <strong className={c.from === 'user' ? 'text-accent' : ''}>{NAMES[c.from]}: </strong>
            <span lang={/[ऀ-ॿ]/.test(c.text) ? 'hi' : 'en'}>{c.text}</span>
          </p>
        ))}
      </div>
    </section>
  )
}
