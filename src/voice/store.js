// Documents the user chose to keep. They are kept only in this browser (IndexedDB), are never
// sent anywhere by this app, and the user can remove any one of them.
const DB = 'drishti'
const STORE = 'documents'

function open() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DB, 1)
    request.onupgradeneeded = () => request.result.createObjectStore(STORE, { keyPath: 'docId' })
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
}

// One transaction on the store; resolves with what the request returned.
async function run(mode, action) {
  const db = await open()
  try {
    return await new Promise((resolve, reject) => {
      const transaction = db.transaction(STORE, mode)
      const request = action(transaction.objectStore(STORE))
      transaction.oncomplete = () => resolve(request.result)
      transaction.onerror = () => reject(transaction.error)
      transaction.onabort = () => reject(transaction.error)
    })
  } finally {
    db.close()
  }
}

export async function saveDocument({ docId, text, docType, truncated }) {
  // Asks the browser not to clear this data under pressure; it may refuse, and that is fine.
  navigator.storage?.persist?.().catch(() => {})
  await run('readwrite', (store) => store.put({ docId, text, docType, truncated: Boolean(truncated), savedAt: Date.now() }))
}

export const isSaved = async (docId) => (await run('readonly', (store) => store.getKey(docId))) !== undefined

export async function deleteDocument(docId) {
  await run('readwrite', (store) => store.delete(docId))
}

// Newest first.
export async function listDocuments() {
  const all = await run('readonly', (store) => store.getAll())
  return all.sort((a, b) => b.savedAt - a.savedAt)
}
