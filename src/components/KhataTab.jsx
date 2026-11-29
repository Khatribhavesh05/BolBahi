import React, { useMemo, useState } from 'react'
import { Banknote, MessageSquare, X } from 'lucide-react'
import { useShop } from '../shop/ShopContext.js'
import { formatRupees } from '../shop/parser.js'
import { getCustomerAvatarColor } from '../shop/db.js'
import { useText } from '../i18n.js'

export function KhataTab() {
  const { customers, ledger, bills, openWhatsAppReminder, recordPayment, saveCustomerPhone } = useShop()
  const t = useText()
  const [search, setSearch] = useState('')
  const [selectedCustomer, setSelectedCustomer] = useState(null)
  const [phoneEdit, setPhoneEdit] = useState('')
  const [paymentAmount, setPaymentAmount] = useState('')
  const [showPaymentForm, setShowPaymentForm] = useState(false)

  // Total outstanding balance across all customers
  const totalPending = useMemo(() => {
    return customers.reduce((sum, c) => sum + (c.balance > 0 ? c.balance : 0), 0)
  }, [customers])

  // Filter and sort customers (highest balance first)
  const filteredCustomers = useMemo(() => {
    return [...customers]
      .filter((c) => c.name.toLowerCase().includes(search.toLowerCase()))
      .sort((a, b) => b.balance - a.balance)
  }, [customers, search])

  const openCustomerSheet = (cust) => {
    setSelectedCustomer(cust)
    setPhoneEdit(cust.phone || '')
    setShowPaymentForm(false)
    setPaymentAmount('')
  }

  const handleSavePhone = async () => {
    if (!selectedCustomer) return
    await saveCustomerPhone(selectedCustomer.id, phoneEdit)
    setSelectedCustomer((prev) => ({ ...prev, phone: phoneEdit }))
  }

  const handleRecordPayment = async (e) => {
    e.preventDefault()
    const amt = Number(paymentAmount)
    if (!selectedCustomer || amt <= 0) return
    const res = await recordPayment(selectedCustomer.name, amt)
    setSelectedCustomer((prev) => ({ ...prev, balance: res.newBalance }))
    setShowPaymentForm(false)
    setPaymentAmount('')
  }

  // Customer transaction ledger
  const customerLedger = useMemo(() => {
    if (!selectedCustomer) return []
    return ledger
      .filter((l) => l.customerId === selectedCustomer.id && !l.undone)
      .slice(-10)
      .reverse()
  }, [ledger, selectedCustomer])

  // Sent bills for customer
  const sentBills = useMemo(() => {
    if (!selectedCustomer) return []
    return bills.filter((b) => b.customerId === selectedCustomer.id && b.sentAt)
  }, [bills, selectedCustomer])

  return (
    <div className="flex flex-col px-4 pt-3 pb-36">
      {/* Top Baaki Banner */}
      <div className="mb-4 rounded-2xl border-2 border-[var(--mirch)] bg-[var(--mirch-soft)] p-4 shadow-xs">
        <span className="text-xs font-bold text-[var(--muted)]">{t.khata.totalPending}</span>
        <div className="tabular-nums font-heading text-3xl font-extrabold text-[var(--mirch)]">
          {formatRupees(totalPending)}
        </div>
      </div>

      {/* Search Bar */}
      <div className="mb-3">
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder={t.khata.search}
          className="w-full rounded-xl border-2 border-[var(--rule)] bg-[var(--surface)] px-3.5 py-2.5 text-sm font-semibold text-[var(--ink)] placeholder-[var(--muted)] focus:border-[var(--haldi)] focus:outline-none"
        />
      </div>

      {/* Customer List */}
      <div className="flex flex-col gap-2">
        {filteredCustomers.length === 0 ? (
          <div className="py-8 text-center text-xs text-[var(--muted)]">
            {t.khata.noCustomers}
          </div>
        ) : (
          filteredCustomers.map((cust) => {
            const hasBalance = cust.balance > 0
            const initial = cust.name ? cust.name.charAt(0).toUpperCase() : 'G'
            const avatarColor = getCustomerAvatarColor(cust.name)
            return (
              <button
                key={cust.id}
                type="button"
                onClick={() => openCustomerSheet(cust)}
                className="flex items-center justify-between rounded-xl border border-[var(--rule)] bg-[var(--surface)] p-3 shadow-2xs transition-all hover:bg-[var(--haldi-soft)]/40 active:scale-98"
              >
                <div className="flex items-center gap-2.5 text-left">
                  <div
                    className="flex h-10 w-10 items-center justify-center rounded-full font-heading text-base font-bold shadow-2xs"
                    style={{ backgroundColor: avatarColor.bg, color: avatarColor.text }}
                  >
                    {initial}
                  </div>
                  <div className="flex flex-col">
                    <span className="font-heading text-sm font-bold text-[var(--ink)]">
                      {cust.name}
                    </span>
                    <span className="text-[11px] text-[var(--muted)]">
                      {cust.phone ? cust.phone : 'Phone nahi hai'}
                    </span>
                  </div>
                </div>

                <div className="flex flex-col items-end">
                  <span
                    className={`tabular-nums font-heading text-base font-bold ${
                      hasBalance ? 'text-[var(--mirch)]' : 'text-[var(--paisa)]'
                    }`}
                  >
                    {hasBalance ? formatRupees(cust.balance) : t.khata.allClear}
                  </span>
                  {hasBalance && (
                    <span className="text-[10px] font-bold text-[var(--muted)]">baaki</span>
                  )}
                </div>
              </button>
            )
          })
        )}
      </div>

      {/* Customer Detail Bottom Sheet Modal */}
      {selectedCustomer && (
        <div className="fixed inset-0 z-40 flex items-end justify-center bg-black/40 backdrop-blur-2xs">
          <div className="w-full max-w-[420px] rounded-t-3xl border-t-2 border-[var(--rule)] bg-[var(--surface)] p-5 shadow-2xl">
            {/* Sheet Header */}
            <div className="flex items-start justify-between border-b border-[var(--rule)] pb-3">
              <div className="flex items-center gap-3">
                <div
                  className="flex h-12 w-12 items-center justify-center rounded-full font-heading text-xl font-bold shadow-2xs"
                  style={{
                    backgroundColor: getCustomerAvatarColor(selectedCustomer.name).bg,
                    color: getCustomerAvatarColor(selectedCustomer.name).text,
                  }}
                >
                  {selectedCustomer.name.charAt(0)}
                </div>
                <div className="flex flex-col">
                  <span className="font-heading text-lg font-bold text-[var(--ink)]">
                    {selectedCustomer.name}
                  </span>
                  <span className="text-xs text-[var(--muted)]">Khata Details</span>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setSelectedCustomer(null)}
                className="flex h-8 w-8 items-center justify-center rounded-full bg-[var(--paper)] text-sm font-bold text-[var(--ink)] hover:bg-[var(--mirch-soft)]"
                aria-label="Close"
              >
                <X className="h-4 w-4 stroke-[2]" />
              </button>
            </div>

            {/* Current Balance Row */}
            <div className="my-3 flex items-center justify-between rounded-xl bg-[var(--paper)] p-3">
              <span className="text-xs font-bold text-[var(--muted)]">Kul Baaki:</span>
              <span className="tabular-nums font-heading text-2xl font-extrabold text-[var(--mirch)]">
                {formatRupees(selectedCustomer.balance)}
              </span>
            </div>

            {/* Phone Number row */}
            <div className="mb-3 flex items-center gap-2">
              <input
                type="tel"
                value={phoneEdit}
                onChange={(e) => setPhoneEdit(e.target.value)}
                placeholder="Phone (10 digits)"
                className="flex-1 rounded-xl border border-[var(--rule)] bg-[var(--paper)] px-3 py-2 text-xs font-semibold text-[var(--ink)]"
              />
              <button
                type="button"
                onClick={handleSavePhone}
                className="rounded-xl border border-[var(--rule)] bg-[var(--surface)] px-3 py-2 text-xs font-bold text-[var(--ink)] shadow-2xs"
              >
                Save
              </button>
            </div>

            {/* Action Buttons */}
            <div className="grid grid-cols-2 gap-2 mb-3">
              <button
                type="button"
                onClick={() => openWhatsAppReminder(selectedCustomer)}
                disabled={selectedCustomer.balance <= 0}
                className="flex items-center justify-center gap-1.5 rounded-xl bg-[#25D366] py-2.5 font-heading text-xs font-bold text-white shadow-xs disabled:opacity-40"
              >
                <MessageSquare className="h-4 w-4 stroke-[2]" />
                <span>{t.khata.remind}</span>
              </button>
              <button
                type="button"
                onClick={() => setShowPaymentForm(!showPaymentForm)}
                className="flex items-center justify-center gap-1.5 rounded-xl border border-[var(--rule)] bg-[var(--haldi)] py-2.5 font-heading text-xs font-bold text-[var(--ink)] shadow-xs"
              >
                <Banknote className="h-4 w-4 stroke-[2]" />
                <span>Payment Jama</span>
              </button>
            </div>

            {/* Payment Input Form */}
            {showPaymentForm && (
              <form onSubmit={handleRecordPayment} className="mb-3 flex gap-2 rounded-xl bg-[var(--haldi-soft)] p-2.5">
                <input
                  type="number"
                  value={paymentAmount}
                  onChange={(e) => setPaymentAmount(e.target.value)}
                  placeholder="Rupaye (e.g. 200)"
                  className="w-full rounded-lg bg-[var(--surface)] px-3 py-1.5 text-xs font-bold text-[var(--ink)]"
                  autoFocus
                />
                <button
                  type="submit"
                  className="rounded-lg bg-[var(--paisa)] px-4 py-1.5 font-heading text-xs font-bold text-white shadow-xs"
                >
                  Jama
                </button>
              </form>
            )}

            {/* Mini Ledger History */}
            <div className="mt-2 flex flex-col">
              <span className="mb-1 text-[11px] font-bold text-[var(--muted)]">
                {t.khata.history}:
              </span>
              <div className="max-h-36 overflow-y-auto rounded-xl border border-[var(--rule)] bg-[var(--paper)] p-2">
                {customerLedger.length === 0 ? (
                  <span className="text-[11px] text-[var(--muted)]">Koi len-den nahi mila</span>
                ) : (
                  customerLedger.map((entry) => (
                    <div key={entry.id} className="flex justify-between py-1 text-xs border-b border-[var(--rule)] last:border-0">
                      <span className="text-[11px] text-[var(--muted)]">
                        {entry.type === 'udhaar' ? 'Udhaar diya' : 'Payment mili'}
                      </span>
                      <span className={`font-heading font-bold ${entry.type === 'udhaar' ? 'text-[var(--mirch)]' : 'text-[var(--paisa)]'}`}>
                        {entry.type === 'udhaar' ? '+' : '-'}{formatRupees(entry.amount)}
                      </span>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
