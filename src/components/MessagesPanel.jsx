import { useSession } from '../voice/useSession.js'

const STATUS = {
  waiting: 'Waiting for your yes or no',
  sent: 'Demo reply sent',
  cancelled: 'Cancelled. Nothing was sent.',
}

const lang = (text) => (/[ऀ-ॿ]/.test(text) ? 'hi' : 'en')

// What Drishti is reading or about to send. She says all of it aloud, so none of it is announced.
export default function MessagesPanel() {
  const { messages } = useSession()
  if (!messages) return null
  const { contact, thread, draft, status } = messages
  return (
    <section aria-labelledby="messages-title" className="mt-6 rounded-lg border-2 border-text p-4">
      <h2 id="messages-title" className="text-3xl font-bold">
        Messages: {contact}
      </h2>
      <p>Sample messages. Nothing is really sent.</p>
      <ul className="mt-2">
        {thread.map((m, i) => (
          <li key={i} className="mt-3 [overflow-wrap:anywhere]">
            <strong>{m.from === 'you' ? 'You' : contact}: </strong>
            <span lang={lang(m.text)}>{m.text}</span>
          </li>
        ))}
      </ul>
      {status === 'waiting' && (
        <p className="mt-3 [overflow-wrap:anywhere] text-accent">
          <strong>Draft: </strong>
          <span lang={lang(draft)}>{draft}</span>
        </p>
      )}
      {STATUS[status] && <p className="mt-3 font-bold">{STATUS[status]}</p>}
    </section>
  )
}
