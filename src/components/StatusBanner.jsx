import { useSession } from '../voice/useSession.js'

const TEXT = {
  idle: 'Drishti is off',
  connecting: 'Connecting. Please wait.',
  listening: 'Listening',
  thinking: 'Thinking',
  speaking: 'Drishti is speaking',
  error: 'Drishti stopped',
}

export default function StatusBanner() {
  const { status, error } = useSession()
  // While Drishti is on, only that is announced, so a screen reader does not talk over her. The
  // visible text follows every state.
  const on = ['listening', 'thinking', 'speaking'].includes(status)
  const announcement = on ? 'Drishti is on' : TEXT[status]
  return (
    <>
      <p aria-hidden="true" data-status className="rounded-lg border-2 border-text p-4 text-center text-3xl font-bold">
        {TEXT[status]}
      </p>
      <p role="status" className="sr-only">
        {announcement}
      </p>
      <div role="alert">{error && <p className="mt-4 font-bold text-danger">Problem: {error}</p>}</div>
    </>
  )
}
