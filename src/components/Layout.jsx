import { useEffect, useRef } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useText } from '../i18n.js'
import { useSession } from '../voice/useSession.js'
import useShortcuts from '../voice/useShortcuts.js'
import CameraView from './CameraView.jsx'
import ContrastToggle from './ContrastToggle.jsx'
import Icon from './Icon.jsx'
import { StateAnnouncer } from './StatusBanner.jsx'
import StopButton from './StopButton.jsx'

const LINKS = [
  { to: '/', key: 'home', icon: 'home' },
  { to: '/read', key: 'read', icon: 'file' },
  { to: '/help', key: 'help', icon: 'help' },
]

const TITLES = { '/help': 'Help' }

export default function Layout() {
  const { pathname } = useLocation()
  const t = useText()
  const main = useRef(null)
  const firstPath = useRef(pathname)
  const navigate = useNavigate()
  const { emergencyRequest } = useSession()
  useShortcuts()

  // "Madad chahiye" said by voice: go to the emergency numbers.
  useEffect(() => {
    if (emergencyRequest) navigate('/emergency')
  }, [emergencyRequest, navigate])

  // After moving to another page, name it and move focus to it, so a screen reader announces it.
  // The page's language follows the language Drishti speaks, so screen readers pronounce it right.
  useEffect(() => {
    document.documentElement.lang = t.tag
  }, [t.tag])

  useEffect(() => {
    document.title = TITLES[pathname] ? `${TITLES[pathname]} - DrishtiPath` : 'DrishtiPath: Padhe, Samjhaye, Sunaye'
    if (firstPath.current === pathname) return
    firstPath.current = null
    window.scrollTo(0, 0)
    main.current?.focus({ preventScroll: true })
  }, [pathname])

  return (
    <div className="flex min-h-dvh flex-col">
      <a
        href="#main"
        lang={t.tag}
        className="sr-only z-20 rounded-control bg-primary font-bold text-on-primary focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:p-4"
      >
        {t.skip}
      </a>
      <header lang={t.tag} className="on-brand bg-brand text-on-brand">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 pt-3">
          <p lang="en" className="text-title font-extrabold">
            DrishtiPath
          </p>
          <ContrastToggle />
        </div>
        <nav aria-label="Main" className="mx-auto flex max-w-5xl flex-wrap gap-2 px-4 py-3">
          {LINKS.map(({ to, key, icon }) => (
            <NavLink
              key={to}
              to={to}
              end
              className={({ isActive }) =>
                `flex min-h-16 flex-1 flex-col items-center justify-center gap-1 whitespace-nowrap rounded-control border-2 px-2 py-2 sm:flex-row sm:flex-none sm:gap-2 sm:px-6 ${
                  isActive ? 'border-primary-line bg-primary font-extrabold text-on-primary underline underline-offset-4' : 'border-on-brand font-semibold'
                }`
              }
            >
              <Icon name={icon} className="size-6" />
              <span>{t.nav[key]}</span>
            </NavLink>
          ))}
        </nav>
        <p className="border-b-2 border-line bg-notice px-4 py-2 text-center font-semibold text-ink">{t.banner}</p>
      </header>
      <main id="main" ref={main} tabIndex={-1} className="mx-auto w-full max-w-5xl flex-1 px-4 py-6">
        <Outlet />
      </main>
      <footer lang={t.tag} className="mx-auto w-full max-w-5xl border-t-2 border-line px-4 py-5 text-muted">
        <p>{t.footer}</p>
      </footer>
      <StateAnnouncer />
      <StopButton />
      <CameraView />
    </div>
  )
}
