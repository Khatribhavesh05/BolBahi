// Where each document was left and how fast it was read, kept on this device only. The words of a
// document are not stored here; it is known by a short fingerprint of them. Saved documents are kept
// separately, in store.js, only when the user presses Save.
const KEY = 'drishti.places'
const KEPT = 30

function all() {
  try {
    return JSON.parse(localStorage.getItem(KEY)) || {}
  } catch {
    return {}
  }
}

export function savedPlace(docId) {
  const found = all()[docId]
  return { position: Number.isInteger(found?.position) ? found.position : 0, rate: found?.rate || 1 }
}

export function savePlace(docId, position, rate) {
  const places = all()
  delete places[docId] // re-added at the end, so the oldest are dropped first
  places[docId] = { position, rate }
  try {
    localStorage.setItem(KEY, JSON.stringify(Object.fromEntries(Object.entries(places).slice(-KEPT))))
  } catch {
    // private browsing: the place lasts until the page is closed
  }
}

export function fingerprint(text) {
  let hash = 0x811c9dc5
  for (let i = 0; i < text.length; i++) hash = Math.imul(hash ^ text.charCodeAt(i), 0x01000193)
  return `${(hash >>> 0).toString(16)}-${text.length}`
}
