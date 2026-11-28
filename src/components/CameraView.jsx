import { useEffect, useRef, useState } from 'react'
import { useText } from '../i18n.js'
import { fromFile } from '../voice/readInput.js'
import { photoFrom, startStream, stopStream } from '../voice/camera.js'
import { useSession } from '../voice/useSession.js'
import { PRIMARY, SECONDARY } from './styles.js'

// The camera on this page: a live picture, one button to take the photo, and a way out. The
// photo goes to Drishti like any other document; the file chooser stays as the fallback.
export default function CameraView() {
  const { cameraOpen, cameraSnap, closeCamera, addDocument } = useSession()
  const text = useText()
  const t = text.camera
  const video = useRef(null)
  const stream = useRef(null)
  const [problem, setProblem] = useState(null)
  const [ready, setReady] = useState(false)

  useEffect(() => {
    if (!cameraOpen) return undefined
    let cancelled = false
    setProblem(null)
    setReady(false)
    startStream()
      .then(async (media) => {
        if (cancelled) return stopStream(media) // closed before the camera answered
        stream.current = media
        video.current.srcObject = media
        await video.current.play()
        setReady(true)
      })
      .catch((error) => {
        if (!cancelled) setProblem(error.name === 'NotAllowedError' ? t.denied : error.name === 'NotFoundError' ? t.missing : t.failed)
      })
    return () => {
      cancelled = true
      stopStream(stream.current)
      stream.current = null
    }
  }, [cameraOpen, t])

  // A "photo lo" said by voice while the camera is open takes the picture.
  useEffect(() => {
    if (cameraSnap && ready) take()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cameraSnap])

  async function take() {
    if (!stream.current || !video.current) return
    const blob = await photoFrom(video.current)
    closeCamera()
    addDocument(() => fromFile(blob))
  }

  if (!cameraOpen) return null
  return (
    <div role="dialog" aria-modal="true" aria-labelledby="camera-title" lang={text.tag} className="fixed inset-0 z-30 flex flex-col gap-4 bg-bg p-4">
      <h2 id="camera-title" className="text-title font-extrabold">
        {t.title}
      </h2>
      {problem ? (
        <p role="alert" className="rounded-control border-4 border-alert-ink bg-alert p-4 text-lg font-bold text-alert-ink">
          {problem}
        </p>
      ) : (
        <>
          <video ref={video} playsInline muted aria-label={t.preview} className="min-h-0 w-full flex-1 rounded-card bg-black object-contain" />
          <p role="status" className="text-center font-bold">
            {ready ? t.hint : t.starting}
          </p>
        </>
      )}
      <button type="button" autoFocus onClick={take} disabled={!ready} className={`${PRIMARY} min-h-24 text-title disabled:opacity-50`}>
        {t.take}
      </button>
      <button type="button" onClick={closeCamera} className={SECONDARY}>
        {t.cancel}
      </button>
    </div>
  )
}
