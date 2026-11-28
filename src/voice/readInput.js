// Turns what the user gave (photo, file, text, address) into a request to /api/read-document.
export const MAX_FILE_BYTES = 3_000_000
const MAX_SIDE = 2000

export class InputError extends Error {}

const toBase64 = (blob) =>
  new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(reader.result.split(',')[1])
    reader.onerror = () => reject(new InputError('The file could not be opened.'))
    reader.readAsDataURL(blob)
  })

// A phone photo is far bigger than needed: it is made smaller before it is sent.
async function shrink(file) {
  let picture
  try {
    picture = await createImageBitmap(file, { imageOrientation: 'from-image' })
  } catch {
    throw new InputError('This picture format cannot be opened. Please use a JPEG or PNG.')
  }
  const scale = Math.min(1, MAX_SIDE / Math.max(picture.width, picture.height))
  const canvas = document.createElement('canvas')
  canvas.width = Math.round(picture.width * scale)
  canvas.height = Math.round(picture.height * scale)
  canvas.getContext('2d').drawImage(picture, 0, 0, canvas.width, canvas.height)
  picture.close()
  return canvas.toDataURL('image/jpeg', 0.85).split(',')[1]
}

export async function fromFile(file) {
  if (file.type === 'application/pdf' || /\.pdf$/i.test(file.name)) {
    if (file.size > MAX_FILE_BYTES) throw new InputError('The PDF is too large. The limit is 3 MB.')
    return { kind: 'pdf', data: await toBase64(file) }
  }
  if (!file.type.startsWith('image/')) throw new InputError('Please choose a photo or a PDF.')
  return { kind: 'image', data: await shrink(file) }
}

/** Resolves with {text, docType, truncated} or {unclear: true, message}. */
export async function readOnServer({ kind, data }, signal) {
  let response
  try {
    response = await fetch('/api/read-document', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ kind, data }),
      signal: AbortSignal.any([signal, AbortSignal.timeout(60_000)]),
    })
  } catch {
    throw new InputError('Could not reach the reading service. Check your connection.')
  }
  const result = await response.json().catch(() => ({}))
  if (!response.ok || typeof result.text !== 'string') {
    throw new InputError(result.error || 'The document could not be read. Please try again.')
  }
  return result
}
