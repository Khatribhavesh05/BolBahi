import React from 'react'
import { ChevronRight, MessageSquare, Plus, TrendingUp } from 'lucide-react'
import { useShop } from '../shop/ShopContext.js'
import { formatRupees } from '../shop/parser.js'
import { useText } from '../i18n.js'
import { useSession } from '../voice/useSession.js'

export function EmptyBill() {
  const { summary, startNewBill, executeBolBahiRpc } = useShop()
  const { start, active } = useSession()
  const t = useText()

  const handleHintClick = (hintText) => {
    if (!active) {
      start({ wake: true })
    }
    // Simulate what the voice parser would do for tap convenience
    if (hintText.includes('Ramesh ka bill')) {
      executeBolBahiRpc('bolbahi.start_bill', { customer: 'Ramesh' }).then(() => {
        executeBolBahiRpc('bolbahi.add_item', { item: 'Aata', qty: 2, unit: 'kg' })
      })
    } else if (hintText.includes('200 diye')) {
      executeBolBahiRpc('bolbahi.record_payment', { customer: 'Ramesh', amount: 200 })
    } else if (hintText.includes('hisaab')) {
      executeBolBahiRpc('bolbahi.daily_summary', {})
    }
  }

  return (
    <div className="flex flex-col items-center px-4 pt-5 pb-36 text-center">
      {/* Hand-drawn Kirana Line Art Illustration */}
      <div className="relative mb-3 flex h-44 w-44 items-center justify-center overflow-hidden rounded-2xl border-2 border-[var(--rule)] bg-[var(--surface)] shadow-xs">
        <img
          src="/assets/kirana_art.webp"
          alt="Kirana Store Illustration"
          className="h-full w-full object-cover"
        />
      </div>

      <h2 className="font-heading text-xl font-bold text-[var(--ink)]">
        {t.bill.emptyTitle}
      </h2>
      <p className="mt-1 max-w-[280px] text-xs text-[var(--muted)]">
        {t.bill.emptySubtitle}
      </p>

      {/* 3 Quick Voice Hint Chips */}
      <div className="mt-4 flex w-full max-w-[340px] flex-col gap-2">
        <span className="text-[11px] font-bold tracking-wider text-[var(--muted)] uppercase">
          Aise bolein (ya tap karein):
        </span>
        {t.bill.hints.slice(0, 3).map((hint, idx) => (
          <button
            key={idx}
            type="button"
            onClick={() => handleHintClick(hint)}
            className="flex items-center gap-2 rounded-xl border border-[var(--rule)] bg-[var(--surface)] px-3 py-2 text-left text-xs font-semibold text-[var(--ink)] shadow-2xs transition-all hover:bg-[var(--haldi-soft)] active:scale-98"
          >
            <MessageSquare className="h-4 w-4 stroke-[2] text-[var(--ink)] shrink-0" />
            <span className="flex-1 truncate">"{hint}"</span>
            <ChevronRight className="h-4 w-4 text-[var(--muted)] shrink-0" />
          </button>
        ))}
      </div>

      {/* Manual Start Bill Button */}
      <div className="mt-4">
        <button
          type="button"
          onClick={() => startNewBill()}
          className="flex items-center gap-2 rounded-full border-2 border-[var(--haldi)] bg-[var(--surface)] px-5 py-2 font-heading text-sm font-bold text-[var(--ink)] shadow-xs hover:bg-[var(--haldi-soft)] active:scale-95"
        >
          <Plus className="h-4 w-4 stroke-[2.5] text-[var(--ink)]" />
          <span>{t.bill.newBill}</span>
        </button>
      </div>

      {/* Compact "Aaj Ka Hisaab" Card */}
      <div className="mt-6 w-full max-w-[340px] rounded-2xl border-2 border-[var(--rule)] bg-[var(--surface)] p-3.5 text-left shadow-xs">
        <div className="mb-2 flex items-center justify-between border-b border-[var(--rule)] pb-1.5">
          <span className="inline-flex items-center gap-1.5 font-heading text-xs font-bold text-[var(--ink)]">
            <TrendingUp className="h-3.5 w-3.5 stroke-[2] text-[var(--ink)]" />
            {t.summary.title}
          </span>
          <span className="text-[11px] font-semibold text-[var(--muted)]">
            {new Date().toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })}
          </span>
        </div>

        <div className="grid grid-cols-2 gap-2 text-xs">
          <div className="rounded-xl bg-[var(--paper)] p-2">
            <span className="text-[11px] text-[var(--muted)]">{t.summary.sales}</span>
            <div className="tabular-nums font-heading text-base font-bold text-[var(--paisa)]">
              {formatRupees(summary.totalSales)}
            </div>
          </div>
          <div className="rounded-xl bg-[var(--paper)] p-2">
            <span className="text-[11px] text-[var(--muted)]">{t.summary.udhaar}</span>
            <div className="tabular-nums font-heading text-base font-bold text-[var(--mirch)]">
              {formatRupees(summary.udhaarGiven)}
            </div>
          </div>
          <div className="rounded-xl bg-[var(--paper)] p-2">
            <span className="text-[11px] text-[var(--muted)]">{t.summary.payments}</span>
            <div className="tabular-nums font-heading text-base font-bold text-[var(--ink)]">
              {formatRupees(summary.paymentsReceived)}
            </div>
          </div>
          <div className="rounded-xl bg-[var(--paper)] p-2">
            <span className="text-[11px] text-[var(--muted)]">{t.summary.lowStock}</span>
            <div
              className={`tabular-nums font-heading text-base font-bold ${
                summary.lowStockCount > 0 ? 'text-[var(--mirch)]' : 'text-[var(--paisa)]'
              }`}
            >
              {summary.lowStockCount} saman
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}


