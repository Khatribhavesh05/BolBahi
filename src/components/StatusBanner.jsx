import { useText } from '../i18n.js'
import { useSession } from '../voice/useSession.js'
import useTalkState from '../voice/useTalkState.js'

// Says every change of state to a screen reader, on whichever page is open.
export function StateAnnouncer() {
  const state = useTalkState()
  const t = useText()
  return (
    <p role="status" aria-live="polite" lang={t.tag} className="sr-only">
      {t.state[state]}
    </p>
  )
}

export default function StatusBanner() {
  const { error, active } = useSession()
  const state = useTalkState()
  const t = useText()
  return (
    <div className="w-full text-center">
      <p aria-hidden="true" data-status={state} className="text-display font-extrabold">
        {t.state[state]}
      </p>
      <p className="text-muted">{active ? t.talkHint.on : t.talkHint.off}</p>
      <div role="alert">
        {error && (
          <p className="mt-3 rounded-control border-2 border-alert-ink bg-alert p-4 font-bold text-alert-ink">
            {/* The error text comes from the call code, in English. */}
            {t.problem}: <span lang="en">{error}</span>
          </p>
        )}
      </div>
    </div>
  )
}
