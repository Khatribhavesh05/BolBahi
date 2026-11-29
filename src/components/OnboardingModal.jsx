import React, { useState } from 'react'
import { ArrowRight, BookOpen, Check, Mic } from 'lucide-react'
import { useShop } from '../shop/ShopContext.js'
import { useSession } from '../voice/useSession.js'
import { useText } from '../i18n.js'

export function OnboardingModal() {
  const { onboardingOpen, setOnboardingOpen, updateShopProfile } = useShop()
  const { start } = useSession()
  const t = useText()
  const [step, setStep] = useState(1)
  const [shopNameInput, setShopNameInput] = useState('Sharma Kirana Store')

  if (!onboardingOpen) return null

  const handleStep1Next = (e) => {
    e.preventDefault()
    if (!shopNameInput.trim()) return
    updateShopProfile({ name: shopNameInput.trim() })
    setStep(2)
  }

  const handleFinishOnboarding = () => {
    try {
      localStorage.setItem('bolbahi.onboarded', 'true')
    } catch {}
    setOnboardingOpen(false)
    // Start Munim ji voice session
    start({ wake: true })
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-xs animate-fadeIn">
      <div className="w-full max-w-[360px] rounded-3xl border-2 border-[var(--rule)] bg-[var(--surface)] p-6 shadow-2xl text-center">
        {/* Step Indicator */}
        <div className="mb-4 flex justify-center gap-1.5">
          <span
            className={`h-1.5 w-8 rounded-full ${
              step === 1 ? 'bg-[var(--haldi)]' : 'bg-[var(--rule)]'
            }`}
          />
          <span
            className={`h-1.5 w-8 rounded-full ${
              step === 2 ? 'bg-[var(--haldi)]' : 'bg-[var(--rule)]'
            }`}
          />
        </div>

        {step === 1 ? (
          <form onSubmit={handleStep1Next} className="flex flex-col items-center">
            <div className="mb-3 flex h-16 w-16 items-center justify-center rounded-2xl bg-[var(--haldi)] text-[var(--ink)] shadow-sm">
              <BookOpen className="h-8 w-8 stroke-[2] text-[var(--ink)]" />
            </div>
            <h2 className="font-heading text-xl font-extrabold text-[var(--ink)]">
              {t.onboarding.welcome}
            </h2>
            <p className="mt-1 text-xs text-[var(--muted)]">
              {t.onboarding.subtitle}
            </p>

            <div className="mt-5 w-full text-left">
              <label className="text-xs font-bold text-[var(--muted)]">
                {t.onboarding.step1Title}
              </label>
              <input
                type="text"
                value={shopNameInput}
                onChange={(e) => setShopNameInput(e.target.value)}
                placeholder={t.onboarding.step1Placeholder}
                className="mt-1 w-full rounded-xl border-2 border-[var(--rule)] bg-[var(--paper)] px-3 py-2.5 text-sm font-bold text-[var(--ink)] focus:border-[var(--haldi)] focus:outline-none"
                required
                autoFocus
              />
            </div>

            <button
              type="submit"
              className="mt-6 inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-[var(--haldi)] py-3 font-heading text-sm font-bold text-[var(--ink)] shadow-xs hover:bg-[var(--haldi-hover)] active:scale-98"
            >
              <span>{t.onboarding.next}</span>
              <ArrowRight className="h-4 w-4 stroke-[2]" />
            </button>
          </form>
        ) : (
          <div className="flex flex-col items-center">
            <div className="mb-3 flex h-16 w-16 items-center justify-center rounded-2xl bg-[var(--paisa-soft)] shadow-sm text-[var(--paisa)]">
              <Mic className="h-8 w-8 stroke-[2] text-[var(--paisa)]" />
            </div>
            <h2 className="font-heading text-xl font-extrabold text-[var(--ink)]">
              {t.onboarding.step2Title}
            </h2>
            <p className="mt-2 text-xs leading-relaxed text-[var(--muted)]">
              {t.onboarding.step2Desc}
            </p>

            <button
              type="button"
              onClick={handleFinishOnboarding}
              className="mt-6 inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-[var(--haldi)] py-3.5 font-heading text-sm font-bold text-[var(--ink)] shadow-xs hover:bg-[var(--haldi-hover)] active:scale-98"
            >
              <span>{t.onboarding.allowMic}</span>
              <Check className="h-4 w-4 stroke-[2.5]" />
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
