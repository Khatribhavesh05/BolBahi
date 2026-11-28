import { useEffect, useState } from 'react'
import { useText } from '../i18n.js'
import Icon from './Icon.jsx'

const KEY = 'drishti.contrast'

function saved() {
  try {
    return localStorage.getItem(KEY) === 'high'
  } catch {
    return false
  }
}

export default function ContrastToggle() {
  const t = useText()
  const [high, setHigh] = useState(saved)

  useEffect(() => {
    if (high) document.documentElement.dataset.contrast = 'high'
    else delete document.documentElement.dataset.contrast
    try {
      localStorage.setItem(KEY, high ? 'high' : '')
    } catch {
      // private browsing: the choice lasts until the page is closed
    }
  }, [high])

  return (
    <button
      type="button"
      aria-pressed={high}
      onClick={() => setHigh((value) => !value)}
      className={`flex min-h-12 cursor-pointer items-center gap-2 rounded-control border-2 border-on-brand px-3 font-bold ${
        high ? 'bg-on-brand text-brand' : ''
      }`}
    >
      <Icon name="contrast" className="size-6" />
      <span>{t.contrast}</span>
      {/* the pressed state is not left to colour alone */}
      <span aria-hidden="true">{high ? '✓' : ''}</span>
    </button>
  )
}
