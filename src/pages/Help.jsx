import { CARD, H2 } from '../components/styles.js'
import { langOf } from '../languages.js'

const EXAMPLES = [
  { task: 'Explain', hinglish: 'Isko samjhao', en: 'Explain this' },
  { task: 'Read aloud', hinglish: 'Padhkar sunao', en: 'Read it to me' },
  { task: 'Ask', hinglish: 'Last date kya hai?', en: 'How much do I have to pay?' },
  { task: 'Scam check', hinglish: 'Kya yeh dhokha hai?', en: 'Is this a scam?' },
  { task: 'Language', hinglish: 'Tamil mein bolo', en: 'Speak in Bengali' },
]

const COMMANDS = [
  { say: ['ruko', 'रुको'], does: 'Ends the call at once.' },
  { say: ['madad chahiye'], does: 'Opens the emergency numbers. The call goes on.' },
  { say: ['photo lo'], does: 'Opens the camera; say it again to take the photo.' },
  { say: ['dobara sunao'], does: 'Says the last thing again.' },
  { say: ['band karo', 'बंद करो'], does: 'Ends the call at once.' },
  { say: ['stop', 'bas', 'cancel'], does: 'Ends the call at once.' },
  { say: ['haan', 'yes'], does: 'Answers “Shall I explain it?” with yes.' },
  { say: ['nahi', 'no'], does: 'Answers it with no.' },
  { say: ['aage', 'next'], does: 'Reads the next sentence.' },
  { say: ['peeche', 'back'], does: 'Reads the sentence before.' },
  { say: ['dheere', 'slower'], does: 'Reads more slowly, down to 0.75×.' },
  { say: ['tez', 'faster'], does: 'Reads faster, up to 1.5×.' },
  { say: ['pause'], does: 'Pauses the reading.' },
  { say: ['chalu karo', 'play'], does: 'Carries on reading.' },
]

const KEYS = [
  { key: 'Space', does: 'Start or stop Drishti, when no button or field has focus' },
  { key: 'Escape', does: 'Stop Drishti' },
  { key: 'Tab and Shift + Tab', does: 'Move between buttons and links' },
  { key: 'Enter', does: 'Press the focused button' },
]

const FAQ = [
  { q: 'What can Drishti read?', a: 'A photo, a PDF up to 3 MB with real text in it, text you paste, or a public web page. A scanned PDF has no text: take a photo of the page instead.' },
  { q: 'The photo was not clear. What now?', a: 'Lay the paper flat in good light, hold the phone about two hands above it, and take the photo again.' },
  { q: 'Can she tell me a message is safe?', a: 'No. She says “looks risky” or “looks normal” with one reason, and can be wrong. Always confirm by calling the official number.' },
  { q: 'What does she read from a medicine?', a: 'Only the printed name, expiry and dosage. She gives no advice. Please confirm with a doctor.' },
  { q: 'Will it remember my place?', a: 'This device remembers the sentence and speed for a document. Give the same document again to carry on.' },
  { q: 'Where are saved documents kept?', a: 'Only in this browser on this phone. Saving does not upload anything. Use Remove to delete a saved copy.' },
  { q: 'What is sent online?', a: 'Your speech, your photo, file or text, and what Drishti reads aloud go to online services. This app does not keep them on its servers.' },
  { q: 'Stop did not work by voice. What now?', a: 'Say the stop word alone. “Band karo” and “stop” are heard better than a short “ruko”. The STOP button and the Escape key always work.' },
]

const CELL = 'border-2 border-line p-3 text-left align-top'

// A wide table scrolls inside its own box on a small or zoomed screen, reachable by keyboard.
function Table({ label, headings, rows }) {
  return (
    <div role="region" aria-label={`${label} table`} tabIndex={0} className="overflow-x-auto">
      <table className="w-full border-collapse bg-surface [overflow-wrap:normal]">
        <caption className="sr-only">{label}</caption>
        <thead>
          <tr>
            {headings.map((h) => (
              <th key={h} scope="col" className={`${CELL} bg-brand text-on-brand`}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
  )
}

export default function Help() {
  return (
    <div lang="en" className="mx-auto max-w-3xl space-y-8">
      <h1 className="text-display font-extrabold">
        <span lang="hi-Latn">Madad</span> / Help
      </h1>

      <section aria-labelledby="say-title">
        <h2 id="say-title" className={`${H2} mb-3`}>
          What you can say
        </h2>
        <ul className={`${CARD} space-y-3`}>
          {EXAMPLES.map(({ task, hinglish, en }) => (
            <li key={task}>
              <strong>{task}: </strong>
              <span lang="hi-Latn">“{hinglish}”</span> or “{en}”
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="commands-title">
        <h2 id="commands-title" className={`${H2} mb-3`}>
          Voice commands
        </h2>
        <p className="mb-3">Say a command on its own. Inside a longer sentence it is not a command.</p>
        <Table
          label="Voice commands"
          headings={['Say', 'What happens']}
          rows={COMMANDS.map(({ say, does }) => (
            <tr key={say[0]}>
              <th scope="row" className={CELL}>
                {say.map((word, i) => (
                  <span key={word}>
                    {i > 0 && ', '}
                    <span lang={langOf(word)}>{word}</span>
                  </span>
                ))}
              </th>
              <td className={CELL}>{does}</td>
            </tr>
          ))}
        />
      </section>

      <section aria-labelledby="keys-title">
        <h2 id="keys-title" className={`${H2} mb-3`}>
          Keyboard shortcuts
        </h2>
        <Table
          label="Keyboard shortcuts"
          headings={['Key', 'What it does']}
          rows={KEYS.map(({ key, does }) => (
            <tr key={key}>
              <th scope="row" className={CELL}>
                <kbd className="font-sans">{key}</kbd>
              </th>
              <td className={CELL}>{does}</td>
            </tr>
          ))}
        />
      </section>

      <section aria-labelledby="faq-title">
        <h2 id="faq-title" className={`${H2} mb-3`}>
          Questions
        </h2>
        <div className="space-y-3">
          {FAQ.map(({ q, a }) => (
            <details key={q} className="rounded-card border-2 border-line bg-surface">
              <summary className="min-h-16 cursor-pointer p-4 text-lg font-bold">{q}</summary>
              <p className="px-4 pb-4">{a}</p>
            </details>
          ))}
        </div>
      </section>
    </div>
  )
}
