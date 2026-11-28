import { Link } from 'react-router-dom'
import Captions from '../components/Captions.jsx'
import LanguageSelect from '../components/LanguageSelect.jsx'
import StatusBanner from '../components/StatusBanner.jsx'
import Icon from '../components/Icon.jsx'
import { CARD } from '../components/styles.js'
import TalkButton from '../components/TalkButton.jsx'
import { useText } from '../i18n.js'
import { useSession } from '../voice/useSession.js'
import useTalkState from '../voice/useTalkState.js'

// The front page: one big button to talk, and a tile for each feature that works today.
// Tiles for features still being built are not shown (see ROADMAP.md).
export default function Home() {
  const { active, start } = useSession()
  const t = useText()
  const state = useTalkState()
  const idleLabel = state === 'stopped' ? t.talkAgain : t.talk

  return (
    <div lang={t.tag} className="space-y-8">
      <h1 className="text-center text-display font-extrabold">{t.home.hello}</h1>

      <div className="flex flex-col items-center gap-3">
        <StatusBanner />
        <TalkButton state={state} label={active ? t.state[state] : idleLabel} onStart={() => start()} />
        <LanguageSelect />
      </div>

      <Captions />

      <nav aria-label={t.nav.home} className="grid gap-4 sm:grid-cols-2">
        <Link to="/emergency" className={`${CARD} flex min-h-32 flex-col items-start gap-2 no-underline`}>
          <span className="flex items-center gap-3 text-title font-extrabold">
            <Icon name="alert" className="size-9" />
            {t.home.emergencyTile}
          </span>
          <span className="text-caption">{t.home.emergencyHint}</span>
        </Link>
        <Link to="/read" className={`${CARD} flex min-h-32 flex-col items-start gap-2 no-underline`}>
          <span className="flex items-center gap-3 text-title font-extrabold">
            <Icon name="file" className="size-9" />
            {t.home.readTile}
          </span>
          <span className="text-caption">{t.home.readHint}</span>
        </Link>
        <Link to="/saved" className={`${CARD} flex min-h-32 flex-col items-start gap-2 no-underline`}>
          <span className="flex items-center gap-3 text-title font-extrabold">
            <Icon name="file" className="size-9" />
            {t.home.savedTile}
          </span>
          <span className="text-caption">{t.home.savedHint}</span>
        </Link>
        <Link to="/help" className={`${CARD} flex min-h-32 flex-col items-start gap-2 no-underline`}>
          <span className="flex items-center gap-3 text-title font-extrabold">
            <Icon name="help" className="size-9" />
            {t.home.helpTile}
          </span>
          <span className="text-caption">{t.home.helpHint}</span>
        </Link>
      </nav>
    </div>
  )
}
