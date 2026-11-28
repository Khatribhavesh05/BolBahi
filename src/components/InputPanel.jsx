import { useRef, useState } from 'react'
import { useText } from '../i18n.js'
import { fromFile } from '../voice/readInput.js'
import { useSession } from '../voice/useSession.js'
import Icon from './Icon.jsx'
import { H2, PRIMARY, SECONDARY } from './styles.js'

// A button that opens the phone's own camera or file chooser, which screen readers already know.
function Chooser({ icon, label, className, onFile, ...input }) {
  const field = useRef(null)
  return (
    <>
      <button type="button" onClick={() => field.current.click()} className={className}>
        <Icon name={icon} className="size-10" />
        <span>{label}</span>
      </button>
      <input
        ref={field}
        type="file"
        {...input}
        className="sr-only"
        tabIndex={-1}
        aria-hidden="true"
        onChange={(e) => {
          const file = e.target.files[0]
          e.target.value = '' // so the same file can be chosen again
          if (file) onFile(file)
        }}
      />
    </>
  )
}

function TypedInput({ kind, onSend }) {
  const t = useText().input
  const [value, setValue] = useState('')
  const field = {
    id: `input-${kind}`,
    required: true,
    autoFocus: true,
    value,
    onChange: (e) => setValue(e.target.value),
    className: 'mt-2 block w-full rounded-control border-2 border-line bg-bg p-3 text-lg',
  }
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault()
        if (value.trim()) onSend({ kind, data: value })
      }}
    >
      <label htmlFor={field.id} className="font-bold">
        {kind === 'text' ? t.textLabel : t.linkLabel}
      </label>
      {kind === 'text' ? (
        <textarea {...field} rows={6} />
      ) : (
        <input {...field} type="text" inputMode="url" autoCapitalize="off" autoCorrect="off" />
      )}
      <button type="submit" className={`${PRIMARY} mt-3`}>
        {t.send}
      </button>
    </form>
  )
}

export default function InputPanel() {
  const { addDocument, input, openCamera } = useSession()
  const t = useText().input
  const [typing, setTyping] = useState(null) // 'text' | 'url'

  const send = (request) => {
    setTyping(null)
    addDocument(async () => request)
  }
  const file = (chosen) => {
    setTyping(null)
    addDocument(() => fromFile(chosen))
  }
  const toggle = (kind, icon, label) => (
    <button
      type="button"
      aria-expanded={typing === kind}
      onClick={() => setTyping(typing === kind ? null : kind)}
      className={SECONDARY}
    >
      <Icon name={icon} />
      <span>{label}</span>
    </button>
  )

  return (
    <section aria-labelledby="input-title" aria-busy={input.busy} className="space-y-3">
      <h2 id="input-title" className={`${H2} sr-only`}>
        {t.title}
      </h2>
      <button type="button" onClick={openCamera} className={`${PRIMARY} min-h-32 flex-col text-display shadow-raised`}>
        <Icon name="camera" className="size-10" />
        <span>{t.camera}</span>
      </button>
      <Chooser icon="file" label={t.upload} accept="image/*,application/pdf" onFile={file} className={SECONDARY} />
      <div className="grid gap-3 sm:grid-cols-2">
        {toggle('text', 'text', t.paste)}
        {toggle('url', 'link', t.link)}
      </div>
      {typing && <TypedInput key={typing} kind={typing} onSend={send} />}
      <p role="status" className="text-center text-lg font-bold empty:hidden">
        {input.busy ? t.busy : ''}
      </p>
      <div role="alert">
        {input.problem && (
          // The message comes from the reading service, in English.
          <p lang="en" className="rounded-control border-4 border-alert-ink bg-alert p-4 text-lg font-bold text-alert-ink">
            {input.problem}
          </p>
        )}
      </div>
    </section>
  )
}
