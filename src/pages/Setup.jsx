import { useState } from 'react'
import { CARD, DANGER, PRIMARY } from '../components/styles.js'
import { useText } from '../i18n.js'
import { addContact, listContacts, removeContact, validNumber } from '../voice/contacts.js'

// Family sets up the numbers once: name and number. Stored only on this phone.
export default function Setup() {
  const text = useText()
  const t = text.setup
  const [contacts, setContacts] = useState(listContacts)
  const [name, setName] = useState('')
  const [number, setNumber] = useState('')
  const [problem, setProblem] = useState(null)

  const add = (event) => {
    event.preventDefault()
    if (!name.trim()) return setProblem(t.needName)
    if (!validNumber(number)) return setProblem(t.badNumber)
    try {
      setContacts(addContact(name, number))
      setName('')
      setNumber('')
      setProblem(null)
    } catch {
      setProblem(t.full)
    }
  }

  const remove = (id) => setContacts(removeContact(id))

  const field = 'mt-2 block w-full rounded-control border-2 border-line bg-bg p-3 text-lg'
  return (
    <div lang={text.tag} className="space-y-8">
      <h1 className="text-display font-extrabold">{t.title}</h1>
      <p>{t.notice}</p>

      <form onSubmit={add} className={`${CARD} space-y-4`} noValidate>
        <div>
          <label htmlFor="contact-name" className="font-bold">
            {t.name}
          </label>
          <input id="contact-name" className={field} value={name} onChange={(e) => setName(e.target.value)} autoComplete="off" />
        </div>
        <div>
          <label htmlFor="contact-number" className="font-bold">
            {t.number}
          </label>
          <input id="contact-number" type="tel" inputMode="tel" className={field} value={number} onChange={(e) => setNumber(e.target.value)} />
        </div>
        <div role="alert">{problem && <p className="rounded-control border-4 border-alert-ink bg-alert p-3 font-bold text-alert-ink">{problem}</p>}</div>
        <button type="submit" className={PRIMARY}>
          {t.add}
        </button>
      </form>

      <section aria-labelledby="saved-title" className="space-y-4">
        <h2 id="saved-title" className="text-title font-extrabold">
          {t.listTitle}
        </h2>
        {contacts.length === 0 && <p>{t.empty}</p>}
        <ul className="space-y-4">
          {contacts.map((c) => (
            <li key={c.id} className={`${CARD} flex flex-wrap items-center justify-between gap-3`}>
              <span>
                <span className="block text-title font-extrabold">{c.name}</span>
                <span className="text-lg">{c.number}</span>
              </span>
              <button type="button" onClick={() => remove(c.id)} className={`${DANGER} w-auto`}>
                {t.delete}
              </button>
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}
