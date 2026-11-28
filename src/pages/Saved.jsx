import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { CARD, DANGER, H2, PRIMARY } from '../components/styles.js'
import { useText } from '../i18n.js'
import { langOf } from '../languages.js'
import { deleteDocument, listDocuments } from '../voice/store.js'
import { useSession } from '../voice/useSession.js'

// The documents the user chose to keep on this phone: hear one again, or remove it.
export default function Saved() {
  const text = useText()
  const t = text.saved
  const { openSaved } = useSession()
  const navigate = useNavigate()
  const [items, setItems] = useState(null)
  const [problem, setProblem] = useState(null)

  const refresh = () =>
    listDocuments()
      .then((list) => {
        setItems(list)
        setProblem(null)
      })
      .catch(() => {
        setItems([])
        setProblem(t.failed)
      })

  useEffect(() => {
    refresh()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const remove = async (docId) => {
    try {
      await deleteDocument(docId)
      refresh()
    } catch {
      setProblem(t.failed)
    }
  }

  const hear = (item) => {
    openSaved(item)
    navigate('/read')
  }

  return (
    <div lang={text.tag} className="space-y-6">
      <h1 className="text-display font-extrabold">{t.title}</h1>
      <p>{t.notice}</p>
      <div role="alert">{problem && <p className="rounded-control border-4 border-alert-ink bg-alert p-4 font-bold text-alert-ink">{problem}</p>}</div>
      {items?.length === 0 && <p className="text-lg font-bold">{t.empty}</p>}
      <ul className="space-y-4">
        {items?.map((item) => (
          <li key={item.docId} className={CARD}>
            <h2 className={H2}>{text.doc.types[item.docType] ?? text.doc.types.other}</h2>
            <p className="text-muted">{t.savedOn(new Date(item.savedAt).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' }))}</p>
            <p className="mt-2 line-clamp-2" lang={langOf(item.text)}>
              {item.text}
            </p>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              <button type="button" onClick={() => hear(item)} className={PRIMARY}>
                {t.open}
              </button>
              <button type="button" onClick={() => remove(item.docId)} className={DANGER}>
                {t.delete}
              </button>
            </div>
          </li>
        ))}
      </ul>
    </div>
  )
}
