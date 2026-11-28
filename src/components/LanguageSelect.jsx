import { useText } from '../i18n.js'
import { LANGUAGES } from '../languages.js'
import { useSession } from '../voice/useSession.js'

export default function LanguageSelect() {
  const { language, setLanguage } = useSession()
  const t = useText()
  return (
    <label className="flex flex-wrap items-center justify-center gap-3 font-bold">
      {t.language}
      <select
        value={language}
        onChange={(e) => setLanguage(e.target.value)}
        className="min-h-16 rounded-control border-2 border-line bg-surface px-3 text-lg text-ink"
      >
        {LANGUAGES.map(({ value, label, tag }) => (
          <option key={value} value={value} lang={tag}>
            {label}
          </option>
        ))}
      </select>
    </label>
  )
}
