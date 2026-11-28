import { useNavigate } from 'react-router-dom'
import StartButton from '../components/StartButton.jsx'
import { useSession } from '../voice/useSession.js'

const LANGUAGES = [
  { value: 'hinglish', label: 'Hinglish' },
  { value: 'hi', label: 'हिन्दी (Hindi)' },
  { value: 'en', label: 'English' },
]

export default function Home() {
  const { active, language, setLanguage, demoMode, setDemoMode, start } = useSession()
  const navigate = useNavigate()

  const begin = (options) => {
    if (!active) start(options)
    navigate('/assistant')
  }

  return (
    <>
      <h1 className="text-4xl font-bold">DrishtiPath</h1>
      <p className="mt-4">Your voice. Your phone. Your independence.</p>
      <div className="mt-8">
        <StartButton onClick={() => begin()}>{active ? 'Go to Drishti' : 'Start Drishti'}</StartButton>
      </div>
      {!active && (
        <button
          type="button"
          onClick={() => begin({ wake: true })}
          className="mt-6 min-h-20 w-full cursor-pointer rounded-lg border-2 border-text px-3 font-bold"
        >
          Say &quot;Hey Drishti&quot; (simulated)
        </button>
      )}
      <p className="mt-2">This button stands in for the wake phrase. The app does not listen until you start it.</p>
      <label className="mt-6 flex min-h-16 items-center gap-3 font-bold">
        <input
          type="checkbox"
          checked={demoMode}
          disabled={active}
          onChange={(e) => setDemoMode(e.target.checked)}
          className="size-7 accent-accent"
        />
        Demo mode (scripted, works offline)
      </label>
      <fieldset className="mt-8" disabled={active}>
        <legend className="font-bold">Language</legend>
        {LANGUAGES.map(({ value, label }) => (
          <label key={value} className="flex min-h-16 items-center gap-3">
            <input
              type="radio"
              name="language"
              value={value}
              checked={language === value}
              onChange={() => setLanguage(value)}
              className="size-7 accent-accent"
            />
            {label}
          </label>
        ))}
      </fieldset>
      <p className="mt-6">Press Space to start or stop. Press Escape to stop.</p>
      <p className="mt-4">Your speech is sent to online services to understand and answer you.</p>
    </>
  )
}
