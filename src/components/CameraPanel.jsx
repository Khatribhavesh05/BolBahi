import { useEffect, useRef } from 'react'
import { useSession } from '../voice/useSession.js'

const RESULT = {
  uncertain: 'Not clear. Please try again.',
  error: 'The note could not be checked.',
  denied: 'The camera is not allowed.',
  cancelled: 'Camera cancelled.',
}

const BUTTON = 'mt-3 min-h-20 w-full cursor-pointer rounded-lg font-bold text-bg'

function LiveCamera({ phase, stream, captureNow, cancel }) {
  const video = useRef(null)
  const capture = useRef(null)

  useEffect(() => {
    if (video.current) video.current.srcObject = stream ?? null
    capture.current?.focus()
  }, [stream])

  return (
    <>
      {phase === 'opening' && <p className="mt-2">Opening the camera.</p>}
      {phase === 'ready' && (
        <>
          <p className="mt-2 font-bold text-accent">
            The camera is on. The picture is taken in a few seconds.
          </p>
          <video ref={video} autoPlay muted playsInline aria-label="Camera view" className="mt-3 w-full rounded-lg" />
          <button ref={capture} type="button" onClick={captureNow} className={`${BUTTON} bg-accent`}>
            Take picture now
          </button>
        </>
      )}
      {phase === 'checking' && <p className="mt-2">The camera is off. Checking the picture.</p>}
      <button type="button" onClick={cancel} className={`${BUTTON} bg-danger`}>
        Cancel camera
      </button>
    </>
  )
}

export default function CameraPanel() {
  const { camera, note } = useSession()
  const on = camera?.phase === 'ready'
  return (
    <>
      <p role="status" className="sr-only">
        {on ? 'Camera on' : camera || note ? 'Camera off' : ''}
      </p>
      {(camera || note) && (
        <section aria-labelledby="note-title" className="mt-6 rounded-lg border-2 border-text p-4">
          <h2 id="note-title" className="text-3xl font-bold">
            Banknote check
          </h2>
          {camera ? (
            <LiveCamera {...camera} />
          ) : (
            <>
              {note.sample && (
                <img
                  src="/demo/sample-note.svg"
                  alt="Drawn sample of a 500 rupee note, not real money"
                  className="mt-3 w-full rounded-lg"
                />
              )}
              {note.sample ? (
                <p className="mt-3 font-bold">Demo sample: ₹{note.denomination}. This is not your note.</p>
              ) : note.status === 'identified' ? (
                <p className="mt-3 text-[2.5rem] font-bold">Looks like ₹{note.denomination}</p>
              ) : (
                <p className="mt-3 font-bold">{RESULT[note.status]}</p>
              )}
              <p className="mt-3">This does not check whether a note is genuine.</p>
            </>
          )}
        </section>
      )}
    </>
  )
}
