import { useText } from '../i18n.js'
import { langOf } from '../languages.js'
import { savedPlace } from '../voice/places.js'
import { useSession } from '../voice/useSession.js'
import Icon from './Icon.jsx'
import { CARD, H2, PRIMARY, SECONDARY } from './styles.js'

// One neutral style for "normal": green would suggest that something is safe.
function Verdict({ scam }) {
  const t = useText().scam
  const risky = scam.verdict !== 'normal'
  return (
    <div className={`mt-4 rounded-control border-4 p-4 ${risky ? 'border-alert-ink bg-alert text-alert-ink' : 'border-ink'}`}>
      <p className="flex items-center gap-3 text-title font-extrabold">
        {risky && <Icon name="alert" className="size-9" />}
        {t[scam.verdict]}
      </p>
      {t.flags[scam.flag] && <p className="font-bold">{t.flags[scam.flag]}</p>}
      <p className="mt-2 font-bold">{t.call}</p>
    </div>
  )
}

function ReaderControls() {
  const { doc, reader, active, control } = useSession()
  const t = useText().reader
  const current = reader?.docId === doc.docId ? reader : null
  const place = current ? { position: current.index, rate: current.rate } : savedPlace(doc.docId)
  const playing = Boolean(current?.playing)
  const button = (action, label) => (
    // Without a call there is nothing to move: only Play starts one.
    <button type="button" aria-disabled={!active} onClick={() => active && control(action)} className={`${SECONDARY} ${active ? '' : 'border-dashed'}`}>
      {label}
    </button>
  )
  return (
    <div role="group" aria-labelledby="reader-title" className="mt-5 border-t-2 border-line pt-4">
      <h3 id="reader-title" className="text-lg font-extrabold">
        {t.title}
      </h3>
      <p>
        {current ? `${t.place(current.index + 1, current.total)} · ` : ''}
        {t.speed(place.rate)}
      </p>
      <button type="button" onClick={() => control(playing ? 'pause' : 'play')} className={`${PRIMARY} mt-3 min-h-24 text-title`}>
        <Icon name={playing ? 'pause' : 'play'} className="size-9 fill-current" />
        {playing ? t.pause : t.play}
      </button>
      <div className="mt-3 grid grid-cols-2 gap-3">
        {button('back', t.back)}
        {button('next', t.next)}
        {button('slower', t.slower)}
        {button('faster', t.faster)}
      </div>
      <p className="mt-2 text-muted">{t.voice}</p>
    </div>
  )
}

export default function DocumentPanel() {
  const { doc, scam, answer, control } = useSession()
  const t = useText().doc
  const medicine = doc?.docType === 'medicine'
  const type = doc && (t.types[doc.docType] ?? t.types.other)
  return (
    <>
      <p role="status" className="sr-only">
        {doc ? t.ready(type) : ''}
      </p>
      <div role="alert" className="sr-only">
        {scam && <ScamWords scam={scam} />}
      </div>
      {doc && (
        <section aria-labelledby="doc-title" className={CARD}>
          <h2 id="doc-title" className={H2}>
            {t.title}: {type}
          </h2>
          {doc.truncated && <p className="font-bold">{t.truncated}</p>}
          {medicine && <p className="mt-2 rounded-control bg-notice p-3 font-bold">{t.doctor}</p>}
          <div className="mt-3 grid gap-3">
            <button type="button" onClick={() => control('explain')} className={`${PRIMARY} min-h-24 text-title`}>
              {medicine ? t.medicine : t.explain}
            </button>
            {!medicine && (
              <button type="button" onClick={() => control('read')} className={SECONDARY}>
                {t.read}
              </button>
            )}
            <button type="button" onClick={() => control('scam')} className={SECONDARY}>
              {t.scam}
            </button>
          </div>
          {scam && <Verdict scam={scam} />}
          {answer && (
            <div className="mt-4 rounded-control border-2 border-line bg-bg p-4 text-caption">
              <h3 className="font-extrabold">{t.answer}</h3>
              <p lang={langOf(answer)}>{answer}</p>
            </div>
          )}
          {/* A medicine is never read out in full, so it gets no reading controls. */}
          {!medicine && <ReaderControls />}
          <details className="mt-4 rounded-control border-2 border-line">
            <summary className="min-h-16 cursor-pointer p-4 font-bold">{t.show}</summary>
            <div tabIndex={0} role="region" aria-label={t.show} className="max-h-96 overflow-y-auto px-4 pb-4 whitespace-pre-wrap">
              <p lang={langOf(doc.text)}>{doc.text}</p>
            </div>
          </details>
        </section>
      )}
    </>
  )
}

// What is announced at once when a scam result arrives.
function ScamWords({ scam }) {
  const t = useText().scam
  return `${t[scam.verdict]}. ${t.flags[scam.flag] ?? ''} ${t.call}`
}
