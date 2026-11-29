import React, { useState } from 'react'
import { Check, Settings, Sparkles, Trash2, X } from 'lucide-react'
import { useShop } from '../shop/ShopContext.js'
import { useSession } from '../voice/useSession.js'
import { useText } from '../i18n.js'
import { LANGUAGES } from '../languages.js'

export function SettingsSheet() {
  const {
    shop,
    settingsOpen,
    setSettingsOpen,
    updateShopProfile,
    loadDemo,
    resetAll,
  } = useShop()
  const { language, setLanguage } = useSession()
  const t = useText()
  const [shopNameInput, setShopNameInput] = useState(shop.name || 'Sharma Kirana Store')
  const [isHighContrast, setIsHighContrast] = useState(() => {
    return document.documentElement.getAttribute('data-contrast') === 'high'
  })
  const [demoNotice, setDemoNotice] = useState(false)

  if (!settingsOpen) return null

  const handleSaveShopName = async () => {
    await updateShopProfile({ name: shopNameInput.trim() })
  }

  const toggleContrast = () => {
    const next = !isHighContrast
    setIsHighContrast(next)
    if (next) {
      document.documentElement.setAttribute('data-contrast', 'high')
      localStorage.setItem('contrast', 'high')
    } else {
      document.documentElement.removeAttribute('data-contrast')
      localStorage.removeItem('contrast')
    }
  }

  const handleLoadDemo = async () => {
    await loadDemo()
    setDemoNotice(true)
    setTimeout(() => {
      setDemoNotice(false)
      setSettingsOpen(false)
    }, 1200)
  }

  const handleReset = async () => {
    if (window.confirm(t.settings.resetConfirm)) {
      await resetAll()
      setSettingsOpen(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/50 backdrop-blur-xs animate-fadeIn">
      <div className="w-full max-w-[420px] rounded-t-3xl border-t-2 border-[var(--rule)] bg-[var(--surface)] p-5 shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-[var(--rule)] pb-3">
          <div className="flex items-center gap-2">
            <Settings className="h-5 w-5 stroke-[2] text-[var(--ink)]" />
            <span className="font-heading text-lg font-bold text-[var(--ink)]">
              {t.settings.title}
            </span>
          </div>
          <button
            type="button"
            onClick={() => setSettingsOpen(false)}
            className="flex h-8 w-8 items-center justify-center rounded-full bg-[var(--paper)] text-sm font-bold text-[var(--ink)] hover:bg-[var(--mirch-soft)]"
            aria-label="Close"
          >
            <X className="h-4 w-4 stroke-[2]" />
          </button>
        </div>

        {demoNotice && (
          <div className="my-2 inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-[var(--paisa-soft)] p-2.5 text-center text-xs font-bold text-[var(--paisa)]">
            <Check className="h-3.5 w-3.5 stroke-[2.5]" />
            <span>{t.settings.demoLoaded}</span>
          </div>
        )}

        <div className="flex flex-col gap-4 py-4">
          {/* Shop Name Input */}
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-bold text-[var(--muted)]">
              {t.settings.shopName}
            </label>
            <div className="flex gap-2">
              <input
                type="text"
                value={shopNameInput}
                onChange={(e) => setShopNameInput(e.target.value)}
                className="flex-1 rounded-xl border border-[var(--rule)] bg-[var(--paper)] px-3 py-2 text-xs font-bold text-[var(--ink)]"
              />
              <button
                type="button"
                onClick={handleSaveShopName}
                className="rounded-xl border border-[var(--rule)] bg-[var(--haldi-soft)] px-3 py-2 text-xs font-bold text-[var(--ink)]"
              >
                Save
              </button>
            </div>
          </div>

          {/* Language Selector */}
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-bold text-[var(--muted)]">
              {t.settings.language}
            </label>
            <div className="grid grid-cols-3 gap-2">
              {LANGUAGES.map((lang) => (
                <button
                  key={lang.value}
                  type="button"
                  onClick={() => setLanguage(lang.value)}
                  className={`rounded-xl border py-2 text-xs font-bold transition-all ${
                    language === lang.value
                      ? 'border-[var(--haldi)] bg-[var(--haldi-soft)] text-[var(--ink)] shadow-2xs'
                      : 'border-[var(--rule)] bg-[var(--paper)] text-[var(--muted)]'
                  }`}
                >
                  {lang.label}
                </button>
              ))}
            </div>
          </div>

          {/* High Contrast Toggle */}
          <div className="flex items-center justify-between rounded-xl bg-[var(--paper)] p-3">
            <div className="flex flex-col">
              <span className="font-heading text-xs font-bold text-[var(--ink)]">
                {t.settings.highContrast}
              </span>
              <span className="text-[10px] text-[var(--muted)]">
                Tez dhoop aur raat ke liye high contrast
              </span>
            </div>
            <button
              type="button"
              onClick={toggleContrast}
              className={`flex h-6 w-11 items-center rounded-full transition-colors p-0.5 ${
                isHighContrast ? 'bg-[var(--haldi)] justify-end' : 'bg-gray-300 justify-start'
              }`}
            >
              <span className="h-5 w-5 rounded-full bg-white shadow-xs" />
            </button>
          </div>

          {/* Load Sharma Kirana Demo Button */}
          <button
            type="button"
            onClick={handleLoadDemo}
            className="flex items-center justify-center gap-2 rounded-xl border-2 border-[var(--haldi)] bg-[var(--surface)] py-2.5 font-heading text-xs font-bold text-[var(--ink)] shadow-2xs hover:bg-[var(--haldi-soft)] active:scale-98"
          >
            <Sparkles className="h-4 w-4 stroke-[2] text-[var(--ink)]" />
            <span>{t.settings.demoData}</span>
          </button>

          {/* Reset All Data Button */}
          <button
            type="button"
            onClick={handleReset}
            className="flex items-center justify-center gap-1.5 rounded-xl border border-[var(--mirch)] bg-[var(--mirch-soft)] py-2.5 font-heading text-xs font-bold text-[var(--mirch)] active:scale-98"
          >
            <Trash2 className="h-4 w-4 stroke-[2] text-[var(--mirch)]" />
            <span>{t.settings.resetData}</span>
          </button>
        </div>
      </div>
    </div>
  )
}
