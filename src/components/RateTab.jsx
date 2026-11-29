import React, { useMemo, useState } from 'react'
import { Pencil, Plus, X } from 'lucide-react'
import { useShop } from '../shop/ShopContext.js'
import { formatRupees } from '../shop/parser.js'
import { useText } from '../i18n.js'

export function RateTab() {
  const { rates, setRateItem } = useShop()
  const t = useText()
  const [search, setSearch] = useState('')
  const [editingItem, setEditingItem] = useState(null)
  const [editPrice, setEditPrice] = useState('')
  const [editUnit, setEditUnit] = useState('kg')
  const [showAddForm, setShowAddForm] = useState(false)
  const [newItemName, setNewItemName] = useState('')
  const [newPrice, setNewPrice] = useState('')
  const [newUnit, setNewUnit] = useState('kg')

  const filteredRates = useMemo(() => {
    return rates.filter((r) => r.item.toLowerCase().includes(search.toLowerCase()))
  }, [rates, search])

  const openEdit = (r) => {
    setEditingItem(r)
    setEditPrice(r.price.toString())
    setEditUnit(r.unit || 'kg')
  }

  const handleSaveEdit = async (e) => {
    e.preventDefault()
    if (!editingItem || !editPrice) return
    await setRateItem(editingItem.item, Number(editPrice), editUnit)
    setEditingItem(null)
  }

  const handleAddRate = async (e) => {
    e.preventDefault()
    if (!newItemName || !newPrice) return
    await setRateItem(newItemName, Number(newPrice), newUnit)
    setNewItemName('')
    setNewPrice('')
    setShowAddForm(false)
  }

  return (
    <div className="flex flex-col px-4 pt-3 pb-36">
      {/* Header */}
      <div className="mb-3 flex items-center justify-between">
        <div>
          <h2 className="font-heading text-lg font-bold text-[var(--ink)]">
            {t.rate.title}
          </h2>
          <span className="text-xs text-[var(--muted)]">
            Bhaav tap karke ya bolkar badlein
          </span>
        </div>

        <button
          type="button"
          onClick={() => setShowAddForm(!showAddForm)}
          className="inline-flex items-center gap-1 rounded-full border border-[var(--haldi)] bg-[var(--haldi-soft)] px-3 py-1 font-heading text-xs font-bold text-[var(--ink)] shadow-2xs active:scale-95"
        >
          <Plus className="h-3 w-3 stroke-[2.5]" />
          <span>Jodiye</span>
        </button>
      </div>

      {/* Search Input */}
      <div className="mb-3">
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder={t.rate.search}
          className="w-full rounded-xl border-2 border-[var(--rule)] bg-[var(--surface)] px-3.5 py-2.5 text-sm font-semibold text-[var(--ink)] placeholder-[var(--muted)] focus:border-[var(--haldi)] focus:outline-none"
        />
      </div>

      {/* Add New Rate Form */}
      {showAddForm && (
        <form onSubmit={handleAddRate} className="mb-4 flex flex-col gap-2 rounded-2xl border-2 border-[var(--rule)] bg-[var(--surface)] p-3.5 shadow-xs">
          <span className="font-heading text-xs font-bold text-[var(--ink)]">
            Naya Saman Jodiye
          </span>
          <input
            type="text"
            value={newItemName}
            onChange={(e) => setNewItemName(e.target.value)}
            placeholder="Saman Ka Naam (e.g. Basmati Chawal)"
            className="rounded-lg border border-[var(--rule)] bg-[var(--paper)] px-3 py-1.5 text-xs font-semibold text-[var(--ink)]"
            required
          />
          <div className="grid grid-cols-2 gap-2">
            <input
              type="number"
              step="any"
              value={newPrice}
              onChange={(e) => setNewPrice(e.target.value)}
              placeholder="Bhaav / Rate (₹)"
              className="rounded-lg border border-[var(--rule)] bg-[var(--paper)] px-3 py-1.5 text-xs font-semibold text-[var(--ink)]"
              required
            />
            <select
              value={newUnit}
              onChange={(e) => setNewUnit(e.target.value)}
              className="rounded-lg border border-[var(--rule)] bg-[var(--paper)] px-2 py-1.5 text-xs font-semibold text-[var(--ink)]"
            >
              <option value="kg">per kg</option>
              <option value="g">per gram</option>
              <option value="litre">per litre</option>
              <option value="piece">per piece</option>
              <option value="packet">per packet</option>
              <option value="dozen">per dozen</option>
            </select>
          </div>
          <button
            type="submit"
            className="rounded-lg bg-[var(--haldi)] py-2 font-heading text-xs font-bold text-[var(--ink)] shadow-2xs"
          >
            Save Rate
          </button>
        </form>
      )}

      {/* Rate Table List */}
      <div className="flex flex-col gap-2">
        {filteredRates.map((r, idx) => (
          <button
            key={`${r.item}-${idx}`}
            type="button"
            onClick={() => openEdit(r)}
            className="flex items-center justify-between rounded-xl border border-[var(--rule)] bg-[var(--surface)] p-3 text-left shadow-2xs hover:bg-[var(--haldi-soft)]/40 active:scale-98"
          >
            <div className="flex flex-col">
              <span className="font-heading text-sm font-bold text-[var(--ink)]">
                {r.item}
              </span>
              <span className="text-[11px] text-[var(--muted)]">
                Unit: {r.unit || 'kg'}
              </span>
            </div>

            <div className="flex items-center gap-2">
              <span className="tabular-nums font-heading text-base font-extrabold text-[var(--paisa)]">
                {formatRupees(r.price)}
              </span>
              <span className="text-xs text-[var(--muted)]">/{r.unit || 'kg'}</span>
              <Pencil className="h-3.5 w-3.5 stroke-[2] text-[var(--muted)]" />
            </div>
          </button>
        ))}
      </div>

      {/* Edit Rate Bottom Sheet */}
      {editingItem && (
        <div className="fixed inset-0 z-40 flex items-end justify-center bg-black/40 backdrop-blur-2xs">
          <form
            onSubmit={handleSaveEdit}
            className="w-full max-w-[420px] rounded-t-3xl border-t-2 border-[var(--rule)] bg-[var(--surface)] p-5 shadow-2xl"
          >
            <div className="flex items-center justify-between border-b border-[var(--rule)] pb-2 mb-3">
              <span className="font-heading text-base font-bold text-[var(--ink)]">
                {editingItem.item} Ka Bhaav Badlein
              </span>
              <button
                type="button"
                onClick={() => setEditingItem(null)}
                className="flex h-7 w-7 items-center justify-center rounded-full bg-[var(--paper)] text-xs font-bold hover:bg-[var(--mirch-soft)]"
                aria-label="Close"
              >
                <X className="h-3.5 w-3.5 stroke-[2]" />
              </button>
            </div>

            <div className="flex flex-col gap-3">
              <div>
                <label className="text-[11px] font-bold text-[var(--muted)]">Naya Rate (₹)</label>
                <input
                  type="number"
                  step="any"
                  value={editPrice}
                  onChange={(e) => setEditPrice(e.target.value)}
                  className="w-full rounded-xl border border-[var(--rule)] bg-[var(--paper)] px-3 py-2 text-sm font-bold text-[var(--ink)]"
                  autoFocus
                  required
                />
              </div>

              <div>
                <label className="text-[11px] font-bold text-[var(--muted)]">Unit</label>
                <select
                  value={editUnit}
                  onChange={(e) => setEditUnit(e.target.value)}
                  className="w-full rounded-xl border border-[var(--rule)] bg-[var(--paper)] px-3 py-2 text-xs font-semibold text-[var(--ink)]"
                >
                  <option value="kg">kg</option>
                  <option value="g">gram</option>
                  <option value="litre">litre</option>
                  <option value="piece">piece</option>
                  <option value="packet">packet</option>
                  <option value="dozen">dozen</option>
                </select>
              </div>

              <button
                type="submit"
                className="rounded-xl bg-[var(--haldi)] py-3 font-heading text-sm font-bold text-[var(--ink)] shadow-xs"
              >
                Rate Save Karein
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}
