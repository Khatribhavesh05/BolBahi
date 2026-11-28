import { useEffect, useRef } from 'react'
import { useSession } from '../voice/useSession.js'

// The user's turns in demo mode: nothing is heard, so each thing they would say is a button.
export default function DemoChoices() {
  const { demo, active, choices, choose } = useSession()
  const box = useRef(null)

  // Once Drishti has finished, bring the keyboard and screen reader here, to the group and not to a
  // button, so that nothing (a yes in particular) can be pressed by accident.
  useEffect(() => {
    if (!choices.length) return
    const at = document.activeElement
    if (at === document.body || at?.id === 'main' || at?.dataset.stop !== undefined || box.current?.contains(at)) {
      box.current?.focus()
    }
  }, [choices])

  if (!demo || !active) return null
  return (
    <div ref={box} tabIndex={-1} role="group" aria-labelledby="turn-title" className="mt-6">
      <h2 id="turn-title" className="text-3xl font-bold">
        {choices.length ? 'Your turn. Choose a button.' : 'Drishti is speaking.'}
      </h2>
      {choices.map(({ id, label }) => (
        <button
          key={id}
          type="button"
          onClick={() => choose(id)}
          className="mt-3 min-h-20 w-full cursor-pointer rounded-lg border-4 border-accent px-3 font-bold"
        >
          {label}
        </button>
      ))}
    </div>
  )
}
