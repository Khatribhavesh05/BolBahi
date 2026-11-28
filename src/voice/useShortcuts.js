import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useSession } from './useSession.js'

// Space on these already does something of its own.
const TAKES_SPACE = 'button, a, input, select, textarea, summary, [contenteditable="true"], [role="button"]'

// Space starts or stops Drishti. Escape always stops.
export default function useShortcuts() {
  const { active, start, stop, input } = useSession()
  const navigate = useNavigate()

  useEffect(() => {
    const onKeyDown = (event) => {
      if (event.defaultPrevented || event.repeat || event.ctrlKey || event.metaKey || event.altKey) return
      if (event.key === 'Escape') {
        if (active || input.busy) stop()
        return
      }
      if (event.code !== 'Space') return
      // The talk button does nothing during a call, so Space on it still stops.
      const idleTalk = event.target.closest?.('[data-talk][aria-disabled="true"]')
      if (!idleTalk && event.target.closest?.(TAKES_SPACE)) return
      event.preventDefault()
      if (active) return stop()
      start()
      navigate('/')
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [active, input.busy, start, stop, navigate])
}
