import { useSession } from '../voice/useSession.js'

const TEXT = {
  idle: 'Drishti is off',
  connecting: 'Connecting. Please wait.',
  listening: 'Listening',
  thinking: 'Thinking',
  speaking: 'Drishti is speaking',
  waiting: 'Your turn',
  error: 'Drishti stopped',
}

export default function StatusBanner() {
  const { status, error, demo, notice } = useSession()
  // While Drishti is on, only that is announced, so a screen reader does not talk over her. The
  // visible text follows every state.
  const on = ['listening', 'thinking', 'speaking', 'waiting'].includes(status)
  const announcement = on ? (demo ? 'Demo mode' : 'Drishti is on') : TEXT[status]
  return (
    <>
      <p aria-hidden="true" data-status className="rounded-lg border-2 border-text p-4 text-center text-3xl font-bold">
        {TEXT[status]}
      </p>
      <p role="status" className="sr-only">
        {announcement}
      </p>
      {demo && (
        <p className="mt-4 rounded-lg bg-accent p-4 font-bold text-bg">
          Demo mode: scripted, with recorded voice. No microphone, camera or internet is used.
          {notice && <span className="mt-2 block">Why: {notice}</span>}
        </p>
      )}
      <div role="alert">{error && <p className="mt-4 font-bold text-danger">Problem: {error}</p>}</div>
    </>
  )
}
