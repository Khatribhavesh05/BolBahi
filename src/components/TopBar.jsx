import { BookOpen, Settings } from 'lucide-react'
import { useShop } from '../shop/ShopContext.js'
import { formatRupees } from '../shop/parser.js'
import { useText } from '../i18n.js'

export function TopBar() {
  const { shop, summary, setSettingsOpen } = useShop()
  const t = useText()

  return (
    <header className="no-print sticky top-0 z-30 flex h-14 items-center justify-between border-b-2 border-[var(--rule)] bg-[var(--surface)] px-4 shadow-xs">
      {/* Left: Shop Name + BolBahi Badge */}
      <button
        type="button"
        onClick={() => setSettingsOpen(true)}
        className="flex items-center gap-2 text-left transition-opacity hover:opacity-85 active:scale-95"
        title={t.settings.title}
        aria-label={t.settings.title}
      >
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[var(--haldi)] text-[var(--ink)] shadow-xs">
          <BookOpen className="h-5 w-5 stroke-[2] text-[var(--ink)]" />
        </div>
        <div className="flex flex-col">
          <div className="flex items-center gap-1.5">
            <span className="font-heading text-lg leading-tight font-bold text-[var(--ink)]">
              {shop.name || 'Sharma Kirana'}
            </span>
            <span className="rounded-full bg-[var(--haldi-soft)] px-1.5 py-0.2 font-heading text-[10px] font-bold text-[var(--ink)]">
              BolBahi
            </span>
          </div>
          <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[var(--muted)]">
            <Settings className="h-3 w-3 stroke-[2] text-[var(--muted)]" />
            {t.settings.title}
          </span>
        </div>
      </button>

      {/* Right: Today's Sales Pill */}
      <div className="flex items-center gap-1.5 rounded-full border border-[var(--rule)] bg-[var(--paper)] px-3 py-1 shadow-2xs">
        <span className="text-xs font-semibold text-[var(--muted)]">Aaj</span>
        <span className="tabular-nums font-heading text-sm font-bold text-[var(--paisa)]">
          {formatRupees(summary.totalSales)}
        </span>
      </div>
    </header>
  )
}
