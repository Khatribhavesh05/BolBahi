import { useEffect, useRef, useState } from 'react'
import { useSession } from '../voice/useSession.js'

const VALID = /^\d{4,6}$/

// The demo PIN. The digits stay inside this one input: they are not put in React state, sent,
// stored, logged or announced, and the input is emptied before the dialog closes. The only thing
// that leaves is "submitted" or "cancelled".
function Dialog({ payee, amount, finish }) {
  const dialog = useRef(null)
  const input = useRef(null)
  const [problem, setProblem] = useState('')

  useEffect(() => {
    const box = dialog.current
    const field = input.current
    if (!box.open) box.showModal()
    field.focus()
    return () => {
      field.value = ''
    }
  }, [])

  const close = (result) => {
    input.current.value = ''
    finish(result)
  }

  const submit = () => {
    if (!VALID.test(input.current.value)) {
      setProblem('Type 4 to 6 digits.')
      input.current.focus()
      return
    }
    close('submitted')
  }

  return (
    <dialog
      ref={dialog}
      aria-labelledby="pin-title"
      aria-describedby="pin-warning"
      onCancel={(e) => {
        e.preventDefault()
        close('cancelled')
      }}
      onKeyDown={(e) => {
        // Escape here cancels the payment, not the whole call.
        if (e.key !== 'Escape') return
        e.preventDefault()
        e.stopPropagation()
        close('cancelled')
      }}
      className="m-auto w-[calc(100%-2rem)] max-w-md rounded-lg border-4 border-accent bg-bg p-5 text-text backdrop:bg-black/90"
    >
      <h2 id="pin-title" className="text-3xl font-bold">
        Demo PIN
      </h2>
      <p className="mt-2">
        Pay ₹{amount} to {payee}
      </p>
      <p id="pin-warning" className="mt-3 font-bold text-accent">
        The mic is off. Use headphones. Type any made-up digits, never your real UPI PIN.
      </p>
      <label className="mt-4 block">
        PIN, 4 to 6 digits
        <input
          ref={input}
          type="password"
          inputMode="numeric"
          autoComplete="off"
          data-1p-ignore
          data-lpignore="true"
          maxLength={6}
          onInput={(e) => {
            e.target.value = e.target.value.replace(/\D/g, '')
            setProblem('')
          }}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault()
              submit()
            }
          }}
          className="mt-2 block min-h-16 w-full rounded-lg border-2 border-text bg-bg px-4 text-center text-4xl tracking-[0.5em]"
        />
      </label>
      <div role="alert">{problem && <p className="mt-2 font-bold text-danger">{problem}</p>}</div>
      <button
        type="button"
        onClick={submit}
        className="mt-4 min-h-20 w-full cursor-pointer rounded-lg bg-accent font-bold text-bg"
      >
        Submit demo PIN
      </button>
      <button
        type="button"
        onClick={() => close('cancelled')}
        className="mt-3 min-h-20 w-full cursor-pointer rounded-lg bg-danger font-bold text-bg"
      >
        Cancel payment
      </button>
    </dialog>
  )
}

export default function PinDialog() {
  const { pin } = useSession()
  return pin ? <Dialog {...pin} /> : null
}
