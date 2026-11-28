import { useEffect, useRef } from 'react'
import { useSession } from '../voice/useSession.js'

// Always in the same place: a bar at the bottom of every page while a call is on.
export default function StopButton() {
  const { active, demo, stop } = useSession()
  const button = useRef(null)

  // The Start button has just disappeared from under the keyboard: put focus here.
  useEffect(() => {
    if (active && !demo && document.activeElement === document.body) button.current?.focus()
  }, [active, demo])

  if (!active) return null
  return (
    <div className="sticky bottom-0 bg-bg py-4">
      <button
        ref={button}
        data-stop
        type="button"
        onClick={stop}
        className="min-h-20 w-full cursor-pointer rounded-lg bg-danger text-3xl font-bold text-bg"
      >
        Stop
      </button>
    </div>
  )
}
