// Family and friends' numbers for the emergency screen. Kept only in this browser; the user adds
// and removes them on the Setup page.
const KEY = 'drishti.contacts'
const LIMIT = 20

function read() {
  try {
    const list = JSON.parse(localStorage.getItem(KEY))
    return Array.isArray(list) ? list.filter((c) => c && typeof c.name === 'string' && typeof c.number === 'string') : []
  } catch {
    return []
  }
}

function write(list) {
  localStorage.setItem(KEY, JSON.stringify(list))
}

export const listContacts = () => read()

// A phone number: digits, with an optional leading + and spaces, dashes or brackets.
export const validNumber = (value) => /^\+?[\d\s()-]+$/.test(value) && value.replace(/\D/g, '').length >= 6

export function addContact(name, number) {
  const list = read()
  if (list.length >= LIMIT) throw new Error('limit')
  const next = [...list, { id: crypto.randomUUID(), name: name.trim(), number: number.trim() }]
  write(next)
  return next
}

export function removeContact(id) {
  const next = read().filter((c) => c.id !== id)
  write(next)
  return next
}

// The number as a phone link: digits and a leading +.
export const telHref = (number) => `tel:${number.replace(/[^\d+]/g, '')}`
