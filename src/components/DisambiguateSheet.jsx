import React from 'react'
import { ChevronRight, HelpCircle, X } from 'lucide-react'
import { useShop } from '../shop/ShopContext.js'

export function DisambiguateSheet() {
  const { disambiguateModal, setDisambiguateModal } = useShop()

  if (!disambiguateModal.open || disambiguateModal.candidates.length === 0) {
    return null
  }

  const handleSelect = (candidate) => {
    if (disambiguateModal.onSelect) {
      disambiguateModal.onSelect(candidate)
    }
  }

  const handleClose = () => {
    setDisambiguateModal({ open: false, title: '', candidates: [], onSelect: null })
  }

  return (
    <div className="fixed inset-0 z-45 flex items-end justify-center bg-black/40 backdrop-blur-2xs animate-fadeIn">
      <div className="w-full max-w-[390px] rounded-t-3xl border-t-2 border-[var(--rule)] bg-[var(--surface)] p-5 shadow-2xl">
        <div className="flex items-center justify-between border-b border-[var(--rule)] pb-2 mb-3">
          <div className="flex items-center gap-2">
            <HelpCircle className="h-5 w-5 stroke-[2] text-[var(--ink)]" />
            <span className="font-heading text-sm font-bold text-[var(--ink)]">
              {disambiguateModal.title || 'Chuniye:'}
            </span>
          </div>
          <button
            type="button"
            onClick={handleClose}
            className="flex h-7 w-7 items-center justify-center rounded-full bg-[var(--paper)] text-xs font-bold hover:bg-[var(--mirch-soft)]"
            aria-label="Close"
          >
            <X className="h-3.5 w-3.5 stroke-[2]" />
          </button>
        </div>

        <p className="mb-3 text-xs text-[var(--muted)]">
          Munim ji pooch rahe hain. Sahi option par tap kijiye ya bolkar bataiye:
        </p>

        <div className="flex flex-col gap-2">
          {disambiguateModal.candidates.map((cand, idx) => (
            <button
              key={`${cand}-${idx}`}
              type="button"
              onClick={() => handleSelect(cand)}
              className="flex items-center justify-between rounded-xl border-2 border-[var(--haldi)] bg-[var(--paper)] p-3 text-left font-heading text-sm font-bold text-[var(--ink)] shadow-2xs hover:bg-[var(--haldi-soft)] active:scale-98"
            >
              <span>{cand}</span>
              <span className="inline-flex items-center gap-0.5 text-xs text-[var(--muted)]">
                <span>Chunein</span>
                <ChevronRight className="h-3.5 w-3.5 stroke-[2]" />
              </span>
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}

