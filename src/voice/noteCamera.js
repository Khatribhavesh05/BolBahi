// One banknote check: open the rear camera, take one picture, close the camera, ask the server.
const CAPTURE_AFTER_MS = 4_000 // time to bring the note in front of the camera
const CHECK_TIMEOUT_MS = 12_000
const TOTAL_TIMEOUT_MS = 28_000 // the agent stops waiting at 30 s
const MAX_WIDTH = 1280

const CAMERA = { audio: false, video: { facingMode: { ideal: 'environment' }, width: { ideal: MAX_WIDTH } } }

function takePicture(video) {
  const scale = Math.min(1, MAX_WIDTH / video.videoWidth)
  const canvas = document.createElement('canvas')
  canvas.width = Math.round(video.videoWidth * scale)
  canvas.height = Math.round(video.videoHeight * scale)
  canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height)
  return canvas.toDataURL('image/jpeg', 0.8).split(',')[1]
}

async function askServer(image, signal) {
  const response = await fetch('/api/identify-note', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ image }),
    signal: AbortSignal.any([signal, AbortSignal.timeout(CHECK_TIMEOUT_MS)]),
  })
  const data = await response.json()
  if (!response.ok) return { status: 'error' }
  if (data.status === 'identified') return { status: 'identified', denomination: data.denomination }
  return { status: data.status === 'uncertain' ? 'uncertain' : 'error' }
}

/**
 * `show(view)` receives what to put on screen: {phase: 'opening' | 'ready' | 'checking', ...}.
 * Returns {result, cancel}. `result` resolves once, with {status, denomination?}, and by then the
 * camera is off.
 */
export function checkNote(show) {
  const abort = new AbortController()
  let stream = null
  let timer = null
  let done = false
  let resolve
  const result = new Promise((r) => (resolve = r))

  const closeCamera = () => {
    clearTimeout(timer)
    stream?.getTracks().forEach((track) => track.stop())
  }

  const finish = (answer) => {
    if (done) return
    done = true
    clearTimeout(limit)
    closeCamera()
    abort.abort()
    resolve(answer)
  }
  const limit = setTimeout(() => finish({ status: 'error' }), TOTAL_TIMEOUT_MS)
  const cancel = () => finish({ status: 'cancelled' })

  const run = async () => {
    show({ phase: 'opening', cancel })
    try {
      stream = await navigator.mediaDevices.getUserMedia(CAMERA)
    } catch (error) {
      console.error('Camera failed:', error.name)
      return finish({ status: error.name === 'NotAllowedError' ? 'denied' : 'error' })
    }
    // Permission can arrive after the check was cancelled: switch the camera straight off.
    if (done) return closeCamera()

    const video = document.createElement('video')
    video.muted = true
    video.playsInline = true
    video.srcObject = stream
    await video.play()

    await new Promise((captureNow) => {
      timer = setTimeout(captureNow, CAPTURE_AFTER_MS)
      if (!done) show({ phase: 'ready', stream, captureNow, cancel })
    })
    if (done) return
    const image = takePicture(video)
    closeCamera() // off before anything is sent
    show({ phase: 'checking', cancel })
    finish(await askServer(image, abort.signal))
  }

  run().catch((error) => {
    if (!done) console.error('Banknote check failed:', error.name)
    finish({ status: 'error' })
  })

  return { result, cancel }
}
