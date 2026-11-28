import { useEffect, useRef, useState } from 'react'
import { useText } from '../i18n.js'
import { langOf } from '../languages.js'
import { useSession } from '../voice/useSession.js'
import { CARD, H2 } from './styles.js'

export default function Captions() {
  const { captions } = useSession()
  const t = useText()
  // Off unless asked for: the captions repeat what is already being spoken.
  const [readAloud, setReadAloud] = useState(false)
  const box = useRef(null)

  useEffect(() => {
    if (box.current) box.current.scrollTop = box.current.scrollHeight
  }, [captions])

  return (
    <section aria-labelledby="captions-title" className={CARD}>
      <h2 id="captions-title" className={H2}>
        {t.captionsTitle}
      </h2>
      <label className="flex min-h-12 cursor-pointer items-center gap-3 py-2">
        <input
          type="checkbox"
          checked={readAloud}
          onChange={(e) => setReadAloud(e.target.checked)}
          className="size-7 shrink-0 accent-brand"
        />
        {t.captionsRead}
      </label>
      <div
        ref={box}
        tabIndex={0}
        role="log"
        aria-live={readAloud ? 'polite' : 'off'}
        aria-labelledby="captions-title"
        className="max-h-[28rem] min-h-40 overflow-y-auto rounded-control border-2 border-line bg-bg p-3 text-caption"
      >
        {captions.length === 0 && <p className="text-muted">{t.captionsEmpty}</p>}
        {captions.map((c) => {
          const mine = c.from === 'user'
          return (
            // Told apart by the name, the side and the border style, not by colour alone.
            <p
              key={c.id}
              className={`mb-3 rounded-control border-2 border-line bg-surface p-3 ${mine ? 'ml-6 border-dashed' : 'mr-6 border-l-8'}`}
            >
              <strong className="font-extrabold">{mine ? t.you : t.drishti}: </strong>
              <span lang={langOf(c.text)}>{c.text}</span>
            </p>
          )
        })}
      </div>
    </section>
  )
}
