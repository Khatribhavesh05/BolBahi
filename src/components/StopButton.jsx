import { useEffect, useRef } from 'react'
import { useLocation } from 'react-router-dom'
import { useText } from '../i18n.js'
import { useSession } from '../voice/useSession.js'
import Icon from './Icon.jsx'
import { DANGER } from './styles.js'

// Always in the same place: fixed to the bottom of the reading page, and of every other page
// while a call is on or a document is being read.
export default function StopButton() {
  const { active, stop, input } = useSession()
  const running = active || input.busy
  const { pathname } = useLocation()
  const t = useText()
  const button = useRef(null)

  // If the control that had focus has just disappeared, put focus here.
  useEffect(() => {
    if (active && document.activeElement === document.body) button.current?.focus()
  }, [active])

  if (!running && !['/', '/read'].includes(pathname)) return null
  return (
    <>
      {/* room under the page so the bar never covers the last of it */}
      <div aria-hidden="true" className="h-60 sm:h-32" />
      <div lang={t.tag} className="fixed inset-x-0 bottom-0 z-10 border-t-2 border-line bg-bg px-4 py-3">
        <button
          ref={button}
          type="button"
          onClick={() => running && stop()}
          aria-disabled={!running}
          aria-keyshortcuts="Escape"
          className={`${DANGER} mx-auto min-h-20 max-w-xl`}
        >
          <Icon name="stop" className="size-8 shrink-0 fill-current" />
          <span className="text-display whitespace-nowrap">{t.stop}</span>
          <span className="font-semibold">{running ? t.stopSub : t.stopOff}</span>
        </button>
      </div>
    </>
  )
}
