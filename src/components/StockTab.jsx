import React, { useMemo, useState } from 'react'
import { AlertTriangle, Check, Plus } from 'lucide-react'
import { useShop } from '../shop/ShopContext.js'
import { useText } from '../i18n.js'

export function StockTab() {
  const { stock, addStockItem } = useShop()
  const t = useText()
  const [showAddForm, setShowAddForm] = useState(false)
  const [newItem, setNewItem] = useState('')
  const [newQty, setNewQty] = useState('')
  const [newUnit, setNewUnit] = useState('kg')

  // Low stock count & sorted list (low stock sorts first)
  const lowStockItems = useMemo(() => {
    return stock.filter((s) => s.qty <= (s.reorderAt || 5))
  }, [stock])

  const sortedStock = useMemo(() => {
    return [...stock].sort((a, b) => {
      const aLow = a.qty <= (a.reorderAt || 5)
      const bLow = b.qty <= (b.reorderAt || 5)
      if (aLow && !bLow) return -1
      if (!aLow && bLow) return 1
      return a.qty - b.qty
    })
  }, [stock])

  const handleAddStock = async (e) => {
    e.preventDefault()
    if (!newItem || !newQty) return
    await addStockItem(newItem, Number(newQty), newUnit)
    setNewItem('')
    setNewQty('')
    setShowAddForm(false)
  }

  return (
    <div className="flex flex-col px-4 pt-3 pb-36">
      {/* Header Banner */}
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h2 className="font-heading text-lg font-bold text-[var(--ink)]">
            {t.stock.title}
          </h2>
          <span className="text-xs text-[var(--muted)]">
            Voice: "50 kg aata aaya" bolkar stock jodein
          </span>
        </div>

        <button
          type="button"
          onClick={() => setShowAddForm(!showAddForm)}
          className="inline-flex items-center gap-1 rounded-full border border-[var(--haldi)] bg-[var(--haldi-soft)] px-3 py-1 font-heading text-xs font-bold text-[var(--ink)] shadow-2xs active:scale-95"
        >
          <Plus className="h-3 w-3 stroke-[2.5]" />
          <span>{t.stock.addStock}</span>
        </button>
      </div>

      {/* Low stock alert badge */}
      {lowStockItems.length > 0 ? (
        <div className="mb-3 flex items-center gap-2 rounded-xl border border-[var(--haldi)] bg-[var(--haldi-soft)]/50 p-2.5 text-xs font-bold text-[var(--ink)]">
          <AlertTriangle className="h-4 w-4 stroke-[2] text-[var(--ink)]" />
          <span>{t.stock.lowStockBadge(lowStockItems.length)}</span>
        </div>
      ) : (
        <div className="mb-3 flex items-center gap-2 rounded-xl border border-[var(--paisa)] bg-[var(--paisa-soft)] p-2.5 text-xs font-bold text-[var(--paisa)]">
          <Check className="h-4 w-4 stroke-[2.5] text-[var(--paisa)]" />
          <span>{t.stock.allGood}</span>
        </div>
      )}

      {/* Add Stock Manual Form */}
      {showAddForm && (
        <form onSubmit={handleAddStock} className="mb-4 flex flex-col gap-2 rounded-2xl border-2 border-[var(--rule)] bg-[var(--surface)] p-3.5 shadow-xs">
          <span className="font-heading text-xs font-bold text-[var(--ink)]">
            Naya Stock Jodiye
          </span>
          <div className="grid grid-cols-3 gap-2">
            <input
              type="text"
              value={newItem}
              onChange={(e) => setNewItem(e.target.value)}
              placeholder="Saman (e.g. Aata)"
              className="col-span-2 rounded-lg border border-[var(--rule)] bg-[var(--paper)] px-2.5 py-1.5 text-xs font-semibold text-[var(--ink)]"
              required
            />
            <select
              value={newUnit}
              onChange={(e) => setNewUnit(e.target.value)}
              className="rounded-lg border border-[var(--rule)] bg-[var(--paper)] px-2 py-1.5 text-xs font-semibold text-[var(--ink)]"
            >
              <option value="kg">kg</option>
              <option value="g">gram</option>
              <option value="litre">litre</option>
              <option value="piece">piece</option>
              <option value="packet">packet</option>
            </select>
          </div>
          <div className="flex gap-2">
            <input
              type="number"
              step="any"
              value={newQty}
              onChange={(e) => setNewQty(e.target.value)}
              placeholder="Quantity (e.g. 25)"
              className="flex-1 rounded-lg border border-[var(--rule)] bg-[var(--paper)] px-2.5 py-1.5 text-xs font-semibold text-[var(--ink)]"
              required
            />
            <button
              type="submit"
              className="rounded-lg bg-[var(--haldi)] px-4 py-1.5 font-heading text-xs font-bold text-[var(--ink)] shadow-2xs"
            >
              Jodiye
            </button>
          </div>
        </form>
      )}

      {/* Inventory Items List */}
      <div className="flex flex-col gap-2.5">
        {sortedStock.map((s, idx) => {
          const isLow = s.qty <= (s.reorderAt || 5)
          const target = Math.max((s.reorderAt || 5) * 3, 20)
          const percent = Math.min(Math.round((s.qty / target) * 100), 100)

          return (
            <div
              key={`${s.item}-${idx}`}
              className="flex flex-col rounded-xl border border-[var(--rule)] bg-[var(--surface)] p-3 shadow-2xs"
            >
              <div className="flex items-center justify-between mb-1.5">
                <div className="flex items-center gap-2">
                  <span className="font-heading text-sm font-bold text-[var(--ink)]">
                    {s.item}
                  </span>
                  {isLow && (
                    <span className="rounded-full bg-[var(--mirch-soft)] px-2 py-0.5 text-[10px] font-bold text-[var(--mirch)]">
                      Kam hai
                    </span>
                  )}
                </div>

                <div className="tabular-nums font-heading text-sm font-extrabold text-[var(--ink)]">
                  {s.qty} {s.unit}
                </div>
              </div>

              {/* Stock Level Progress Bar */}
              <div className="h-2 w-full overflow-hidden rounded-full bg-[var(--paper)]">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${
                    isLow ? 'bg-[var(--mirch)]' : 'bg-[var(--paisa)]'
                  }`}
                  style={{ width: `${percent}%` }}
                />
              </div>

              <div className="mt-1.5 flex items-center justify-between text-xs font-semibold text-[var(--muted)]">
                <span>{s.qty} bacha · kam se kam {s.reorderAt || 5}</span>
                <span className="tabular-nums">{s.unit}</span>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
