import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useSession } from './useSession.js'

// Space on these already does something of its own.
const TAKES_SPACE = 'button, a, input, select, textarea, summary, [contenteditable="true"], [role="button"]'

// Space starts or stops Drishti. Escape always stops.
export default function useShortcuts() {
  const { active, start, stop } = useSession()
  const navigate = useNavigate()

  useEffect(() => {
    const onKeyDown = (event) => {
      if (event.defaultPrevented || event.repeat || event.ctrlKey || event.metaKey || event.altKey) return
      if (event.key === 'Escape') {
        if (active) stop()
        return
      }
      if (event.code !== 'Space' || event.target.closest?.(TAKES_SPACE)) return
      event.preventDefault()
      if (active) return stop()
      start()
      navigate('/assistant')
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [active, start, stop, navigate])
}
