import Icon from './Icon.jsx'

const ON = ['connecting', 'listening', 'thinking', 'speaking']
const BARS = [0.5, 0.8, 1, 0.7, 0.45]

function Picture({ state }) {
  if (state === 'speaking') {
    return (
      <span aria-hidden="true" className="flex h-12 items-center gap-1.5">
        {BARS.map((height, i) => (
          <span
            key={i}
            className="wave-bar w-2.5 rounded-full bg-current"
            style={{ height: `${height * 100}%`, animationDelay: `${i * 0.12}s` }}
          />
        ))}
      </span>
    )
  }
  if (state === 'thinking' || state === 'connecting') {
    return <span aria-hidden="true" className="spinner size-12 rounded-full border-6 border-dashed border-current" />
  }
  return <Icon name={state === 'stopped' ? 'micOff' : 'mic'} className="size-12" />
}

// The one big button. While a call is on it shows the state and pressing it changes nothing, so a
// stray tap cannot hang up: STOP does that.
export default function TalkButton({ state, label, onStart, ref }) {
  const on = ON.includes(state)
  return (
    <span className="relative flex size-[min(13rem,calc(100vw-2rem))] items-center justify-center">
      {state === 'listening' && (
        <span aria-hidden="true" className="ring-pulse absolute inset-2 rounded-full border-4 border-ink" />
      )}
      <button
        ref={ref}
        type="button"
        data-talk
        data-state={state}
        aria-disabled={on}
        aria-busy={state === 'connecting' || state === 'thinking'}
        aria-keyshortcuts="Space"
        onClick={() => !on && onStart()}
        // Firefox clicks on key up even when Space was already used to stop the call.
        onKeyUp={(e) => e.key === ' ' && on && e.preventDefault()}
        className={`relative flex size-[calc(100%-1rem)] flex-col items-center justify-center gap-2 rounded-full border-4 p-3 text-center text-lg leading-snug font-extrabold ${
          on
            ? 'cursor-default border-ink bg-surface text-ink'
            : 'cursor-pointer border-primary-line bg-primary text-on-primary shadow-raised active:translate-y-1 active:shadow-none'
        }`}
      >
        <Picture state={state} />
        <span>{label}</span>
      </button>
    </span>
  )
}
