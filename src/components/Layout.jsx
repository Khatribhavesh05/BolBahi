import { useEffect, useRef } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import useShortcuts from '../voice/useShortcuts.js'
import PinDialog from './PinDialog.jsx'
import StopButton from './StopButton.jsx'

const LINKS = [
  { to: '/', label: 'Home' },
  { to: '/assistant', label: 'Assistant' },
  { to: '/help', label: 'Help' },
]

const TITLES = { '/assistant': 'Assistant', '/help': 'Help' }

export default function Layout() {
  const { pathname } = useLocation()
  const main = useRef(null)
  const firstPath = useRef(pathname)
  useShortcuts()

  // After moving to another page, name it and move focus to it, so a screen reader announces it.
  useEffect(() => {
    document.title = TITLES[pathname] ? `${TITLES[pathname]} - DrishtiPath` : 'DrishtiPath'
    if (firstPath.current === pathname) return
    firstPath.current = null
    main.current?.focus()
  }, [pathname])

  return (
    <div className="mx-auto flex min-h-screen max-w-xl flex-col px-5">
      <a href="#main" className="sr-only focus:not-sr-only focus:py-3">
        Skip to content
      </a>
      <header>
        <nav aria-label="Main" className="flex gap-2 py-4">
          {LINKS.map(({ to, label }) => (
            <NavLink
              key={to}
              to={to}
              end
              className={({ isActive }) =>
                `flex min-h-16 flex-1 items-center justify-center rounded-lg border-2 ${
                  isActive ? 'border-accent bg-accent font-bold text-bg' : 'border-text'
                }`
              }
            >
              {label}
            </NavLink>
          ))}
        </nav>
      </header>
      <main id="main" ref={main} tabIndex={-1} className="flex-1 py-6">
        <Outlet />
      </main>
      <StopButton />
      <PinDialog />
    </div>
  )
}
