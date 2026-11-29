import React, { useState } from 'react'
import {
  Banknote,
  BookOpen,
  Check,
  MessageSquare,
  Plus,
  Printer,
  Smartphone,
  X,
} from 'lucide-react'
import { useShop } from '../shop/ShopContext.js'
import { formatRupees } from '../shop/parser.js'
import { getCustomerAvatarColor } from '../shop/db.js'
import { useText } from '../i18n.js'

export function BillSlip() {
  const {
    shop,
    activeBill,
    startNewBill,
    cancelActiveBill,
    finalizeActiveBill,
    openWhatsAppBill,
    executeBolBahiRpc,
  } = useShop()
  const t = useText()
  const [removingItem, setRemovingItem] = useState(null)

  if (!activeBill) return null

  const handleRemove = (itemName) => {
    setRemovingItem(itemName)
    setTimeout(() => {
      executeBolBahiRpc('bolbahi.remove_item', { item: itemName })
      setRemovingItem(null)
    }, 250)
  }

  const handlePayment = async (mode) => {
    await finalizeActiveBill(mode)
  }

  const handlePrint = () => {
    window.print()
  }

  const dateStr = new Date(activeBill.ts || Date.now()).toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })

  const custInitial = activeBill.customerName ? activeBill.customerName.charAt(0).toUpperCase() : 'G'
  const avatarColor = getCustomerAvatarColor(activeBill.customerName || 'Grahak')

  return (
    <div className="flex flex-col items-center px-4 pt-2 pb-36">
      {/* Top action row */}
      <div className="no-print mb-2 flex w-full max-w-[360px] items-center justify-between px-1">
        <span className="font-heading text-xs font-bold text-[var(--muted)]">
          {activeBill.finalized ? 'FINALIZED BILL' : 'LIVE BILL DRAFT'}
        </span>
        <div className="flex items-center gap-2">
          {!activeBill.finalized && (
            <button
              type="button"
              onClick={cancelActiveBill}
              className="text-xs font-bold text-[var(--mirch)] hover:underline"
            >
              Cancel
            </button>
          )}
          <button
            type="button"
            onClick={() => startNewBill()}
            className="inline-flex items-center gap-1 rounded-full bg-[var(--surface)] px-2.5 py-1 text-xs font-bold text-[var(--ink)] shadow-2xs border border-[var(--rule)]"
          >
            <Plus className="h-3 w-3 stroke-[2.5]" />
            {t.bill.newBill}
          </button>
        </div>
      </div>

      {/* The Thermal Receipt Slip */}
      <div className="print-receipt relative w-full max-w-[360px] rounded-t-2xl border-2 border-[var(--rule)] bg-[var(--surface)] p-5 shadow-[var(--shadow-warm)]">
        {/* Receipt Header */}
        <div className="flex flex-col items-center border-b-2 border-dashed border-[var(--rule)] pb-3 text-center">
          <span className="font-heading text-lg font-bold text-[var(--ink)]">
            {shop.name}
          </span>
          <span className="text-[11px] font-semibold text-[var(--muted)]">
            BolBahi Voice Parcha • {dateStr}
          </span>
          <div className="mt-1 flex items-center gap-1.5 rounded-full bg-[var(--paper)] px-2.5 py-0.5 text-[11px] font-bold text-[var(--ink)]">
            <span>{t.bill.billNo}</span>
            <span className="tabular-nums font-heading">#{activeBill.no}</span>
          </div>
        </div>

        {/* Customer Header */}
        <div className="flex items-center justify-between border-b border-[var(--rule)] py-2.5">
          <div className="flex items-center gap-2">
            <div
              className="flex h-8 w-8 items-center justify-center rounded-full font-heading text-sm font-bold shadow-2xs"
              style={{ backgroundColor: avatarColor.bg, color: avatarColor.text }}
            >
              {custInitial}
            </div>
            <div className="flex flex-col">
              <span className="text-xs font-bold text-[var(--ink)]">
                {activeBill.customerName ? `${activeBill.customerName} ji` : t.bill.walkIn}
              </span>
              {activeBill.phone && (
                <span className="text-[10px] text-[var(--muted)]">{activeBill.phone}</span>
              )}
            </div>
          </div>
          <span className="text-[11px] font-semibold text-[var(--muted)]">
            {t.bill.itemsCount(activeBill.items.length)}
          </span>
        </div>

        {/* Line Items List */}
        <div className="py-2">
          {activeBill.items.length === 0 ? (
            <div className="py-6 text-center text-xs text-[var(--muted)]">
              Munim ji sun rahe hain... Saman boliye
            </div>
          ) : (
            <div className="flex flex-col gap-1.5">
              {activeBill.items.map((item, idx) => {
                const isBeingRemoved = removingItem === item.item
                return (
                  <div
                    key={`${item.item}-${idx}`}
                    className={`flex items-center justify-between py-1 transition-all ${
                      isBeingRemoved ? 'line-through opacity-30 scale-95' : 'animate-slide-in'
                    }`}
                  >
                    <div className="flex flex-col">
                      <div className="flex items-center gap-1.5">
                        <span className="text-sm font-semibold text-[var(--ink)]">
                          {item.item}
                        </span>
                        {(item.missingRate || item.rate === 0 || !item.rate) && (
                          <span className="rounded bg-[var(--mirch-soft)] px-1.5 py-0.2 text-[9px] font-bold text-[var(--mirch)]">
                            rate missing
                          </span>
                        )}
                        {item.missingQty && (
                          <span className="rounded bg-[var(--haldi-soft)] px-1.5 py-0.2 text-[9px] font-bold text-[var(--ink)]">
                            qty missing
                          </span>
                        )}
                      </div>
                      <span className="text-[11px] text-[var(--muted)]">
                        {item.qty} {item.unit} × ₹{item.rate || 0}
                      </span>
                    </div>

                    <div className="flex items-center gap-2">
                      <span className="tabular-nums font-heading text-sm font-bold text-[var(--ink)]">
                        {formatRupees(item.amount)}
                      </span>
                      {!activeBill.finalized && (
                        <button
                          type="button"
                          onClick={() => handleRemove(item.item)}
                          className="no-print flex h-5 w-5 items-center justify-center rounded-full text-xs text-[var(--muted)] hover:text-[var(--mirch)] hover:bg-[var(--mirch-soft)]"
                          title="Hatao"
                          aria-label={`Remove ${item.item}`}
                        >
                          <X className="h-3.5 w-3.5 stroke-[2]" />
                        </button>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>

        {/* Dashed Separator */}
        <div className="border-b-2 border-dashed border-[var(--rule)] my-2" />

        {/* Total Row */}
        <div className="flex items-baseline justify-between pt-1">
          <span className="font-heading text-base font-bold text-[var(--ink)]">
            {t.bill.total}
          </span>
          <span className="tabular-nums font-heading text-2xl font-extrabold text-[var(--ink)]">
            {formatRupees(activeBill.total)}
          </span>
        </div>

        {/* Finalized Status or Payment Buttons */}
        {activeBill.finalized ? (
          <div className="mt-3 flex flex-col items-center gap-1 rounded-xl bg-[var(--paisa-soft)] p-2.5 text-center">
            <div className="flex items-center gap-1.5 font-heading text-sm font-bold text-[var(--paisa)]">
              <Check className="h-4 w-4 stroke-[2.5] text-[var(--paisa)]" />
              <span>{t.bill.finalizedNotice}</span>
            </div>
            <span className="text-xs font-semibold text-[var(--ink)]">
              Payment: <strong className="uppercase">{activeBill.payment || 'Cash'}</strong>
            </span>
          </div>
        ) : (
          <div className="no-print mt-4 flex flex-col gap-2">
            <span className="text-center text-xs font-bold text-[var(--muted)]">
              {t.bill.paymentPrompt}
            </span>
            <div className="grid grid-cols-3 gap-2">
              <button
                type="button"
                onClick={() => handlePayment('cash')}
                className="flex flex-col items-center justify-center gap-1 rounded-xl border border-[var(--rule)] bg-[var(--paper)] py-2.5 font-heading text-xs font-bold text-[var(--ink)] shadow-2xs hover:bg-[var(--paisa-soft)] active:scale-95"
              >
                <Banknote className="h-4 w-4 stroke-[2]" />
                <span>{t.bill.cash}</span>
              </button>
              <button
                type="button"
                onClick={() => handlePayment('upi')}
                className="flex flex-col items-center justify-center gap-1 rounded-xl border border-[var(--rule)] bg-[var(--paper)] py-2.5 font-heading text-xs font-bold text-[var(--ink)] shadow-2xs hover:bg-[var(--haldi-soft)] active:scale-95"
              >
                <Smartphone className="h-4 w-4 stroke-[2]" />
                <span>{t.bill.upi}</span>
              </button>
              <button
                type="button"
                onClick={() => handlePayment('udhaar')}
                className="flex flex-col items-center justify-center gap-1 rounded-xl border border-[var(--rule)] bg-[var(--paper)] py-2.5 font-heading text-xs font-bold text-[var(--mirch)] shadow-2xs hover:bg-[var(--mirch-soft)] active:scale-95"
              >
                <BookOpen className="h-4 w-4 stroke-[2]" />
                <span>{t.bill.udhaar}</span>
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Sawtooth Torn Edge */}
      <div className="sawtooth-edge w-full max-w-[360px]" />

      {/* Post-Finalize Actions */}
      {activeBill.finalized && (
        <div className="no-print mt-4 flex w-full max-w-[360px] flex-col gap-2">
          <button
            type="button"
            onClick={() => openWhatsAppBill(activeBill)}
            className="flex items-center justify-center gap-2 rounded-xl bg-[#25D366] py-3 font-heading text-sm font-bold text-white shadow-xs hover:bg-[#1EBE5B] active:scale-98"
          >
            <MessageSquare className="h-4 w-4 stroke-[2]" />
            <span>{t.bill.whatsapp}</span>
          </button>

          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={handlePrint}
              className="flex items-center justify-center gap-1.5 rounded-xl border-2 border-[var(--rule)] bg-[var(--surface)] py-2.5 font-heading text-xs font-bold text-[var(--ink)] shadow-2xs active:scale-98"
            >
              <Printer className="h-4 w-4 stroke-[2]" />
              <span>{t.bill.print}</span>
            </button>
            <button
              type="button"
              onClick={() => startNewBill()}
              className="flex items-center justify-center gap-1.5 rounded-xl border-2 border-[var(--haldi)] bg-[var(--haldi-soft)] py-2.5 font-heading text-xs font-bold text-[var(--ink)] shadow-2xs active:scale-98"
            >
              <Plus className="h-4 w-4 stroke-[2.5]" />
              <span>{t.bill.newBill}</span>
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
