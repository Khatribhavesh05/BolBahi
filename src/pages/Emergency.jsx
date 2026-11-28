import { Link } from 'react-router-dom'
import Icon from '../components/Icon.jsx'
import { CARD, PRIMARY, SECONDARY } from '../components/styles.js'
import { useText } from '../i18n.js'
import { listContacts, telHref } from '../voice/contacts.js'
import { useSession } from '../voice/useSession.js'

// Big buttons that call. Calling takes the microphone, so a running call is ended first.
export default function Emergency() {
  const text = useText()
  const t = text.emergency
  const { stop, active } = useSession()
  const contacts = listContacts()
  const call = (number) => {
    if (active) stop()
    return number
  }
  return (
    <div lang={text.tag} className="space-y-6">
      <h1 className="text-display font-extrabold">{t.title}</h1>
      <p className="text-lg font-bold">{t.hint}</p>

      <a href={telHref('112')} onClick={() => call('112')} className={`${PRIMARY} min-h-32 flex-col text-display no-underline`}>
        <Icon name="alert" className="size-10" />
        <span>{t.emergency112}</span>
      </a>

      <section aria-labelledby="family-title" className="space-y-4">
        <h2 id="family-title" className="text-title font-extrabold">
          {t.family}
        </h2>
        {contacts.length === 0 && <p>{t.none}</p>}
        <ul className="grid gap-4 sm:grid-cols-2">
          {contacts.map((c) => (
            <li key={c.id}>
              <a href={telHref(c.number)} onClick={() => call(c.number)} className={`${CARD} flex min-h-32 flex-col justify-center gap-1 no-underline`}>
                <span className="text-title font-extrabold">{c.name}</span>
                <span className="text-caption">{t.callLabel}</span>
              </a>
            </li>
          ))}
        </ul>
        <Link to="/setup" className={SECONDARY}>
          {t.edit}
        </Link>
      </section>
    </div>
  )
}
