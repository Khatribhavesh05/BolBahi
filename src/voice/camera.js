// One photo from the phone's back camera. The picture is made smaller by readInput.js before it is
// sent, and nothing is kept on the device after it is sent.
const CAMERA = { audio: false, video: { facingMode: { ideal: 'environment' }, width: { ideal: 2000 } } }

export const startStream = () => navigator.mediaDevices.getUserMedia(CAMERA)

export const stopStream = (stream) => stream?.getTracks().forEach((track) => track.stop())

// The current picture of a playing video, as a JPEG file-like blob.
export function photoFrom(video) {
  const canvas = document.createElement('canvas')
  canvas.width = video.videoWidth
  canvas.height = video.videoHeight
  canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height)
  return new Promise((resolve, reject) =>
    canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error('no picture'))), 'image/jpeg', 0.9),
  )
}
