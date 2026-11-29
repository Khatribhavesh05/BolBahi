import React, { useEffect, useState } from 'react'
import { Send, Bug, RefreshCw, X, ChevronDown, ChevronUp } from 'lucide-react'
import { useSession } from '../voice/useSession.js'
import { useShop } from '../shop/ShopContext.js'
import { devanagariToHinglish } from '../shop/parser.js'

export function DebugPanel() {
  const [enabled, setEnabled] = useState(false)
  const [collapsed, setCollapsed] = useState(false)
  const [typedInput, setTypedInput] = useState('')
  const [sending, setSending] = useState(false)
  const [logs, setLogs] = useState([])

  const { status, active, isMuted, captions, sendTextTurn, sendSnapshot } = useSession()
  const { products, activeBill, resetDemoData } = useShop()

  useEffect(() => {
    if (typeof window !== 'undefined') {
      const params = new URLSearchParams(window.location.search)
      if (params.get('debug') === '1') {
        setEnabled(true)
      }
    }
  }, [])

  if (!enabled) return null

  const handleSend = async (e) => {
    e?.preventDefault()
    const text = typedInput.trim()
    if (!text || sending) return
    setSending(true)

    const startTime = Date.now()
    const transliterated = devanagariToHinglish(text)

    addLog({
      type: 'user_turn',
      raw: text,
      transliterated,
      ts: new Date().toLocaleTimeString(),
    })

    try {
      const res = await sendTextTurn(text)
      const latency = Date.now() - startTime
      addLog({
        type: 'response',
        result: res,
        latencyMs: latency,
        ts: new Date().toLocaleTimeString(),
      })
      setTypedInput('')
    } catch (err) {
      addLog({
        type: 'error',
        error: err.message,
        ts: new Date().toLocaleTimeString(),
      })
    } finally {
      setSending(false)
    }
  }

  const addLog = (entry) => {
    setLogs((prev) => [entry, ...prev].slice(0, 30))
  }

  const handlePushSnapshot = async () => {
    try {
      const ok = await sendSnapshot()
      addLog({
        type: 'snapshot_pushed',
        ok,
        itemsCount: products.length,
        ts: new Date().toLocaleTimeString(),
      })
    } catch (err) {
      addLog({ type: 'error', error: err.message })
    }
  }

  const lastCaption = captions && captions.length > 0 ? captions[captions.length - 1] : null

  return (
    <div className="no-print fixed top-2 left-1/2 -translate-x-1/2 z-50 w-full max-w-[420px] px-2 text-xs">
      <div className="rounded-xl border-2 border-neutral-800 bg-neutral-900/95 text-neutral-100 shadow-2xl backdrop-blur-md">
        {/* Panel Header */}
        <div className="flex items-center justify-between border-b border-neutral-800 px-3 py-1.5">
          <div className="flex items-center gap-1.5 font-mono font-bold text-amber-400">
            <Bug className="h-3.5 w-3.5" />
            <span>BOLBAHI DEBUG CONSOLE</span>
          </div>
          <div className="flex items-center gap-2">
            <span
              className={`rounded px-1.5 py-0.5 font-mono text-[10px] font-bold ${
                active ? 'bg-emerald-900 text-emerald-300' : 'bg-neutral-800 text-neutral-400'
              }`}
            >
              {status} {isMuted ? '(muted)' : '(mic on)'}
            </span>
            <button
              type="button"
              onClick={() => setCollapsed(!collapsed)}
              className="text-neutral-400 hover:text-white"
            >
              {collapsed ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronUp className="h-3.5 w-3.5" />}
            </button>
            <button
              type="button"
              onClick={() => setEnabled(false)}
              className="text-neutral-400 hover:text-white"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        {!collapsed && (
          <div className="p-2.5">
            {/* Live Transcript / Caption */}
            <div className="mb-2 rounded bg-neutral-950 p-2 font-mono text-[11px]">
              <div className="flex justify-between text-neutral-400">
                <span>STT TRANSCRIPTION</span>
                <span>{lastCaption ? lastCaption.from : 'none'}</span>
              </div>
              <div className="mt-1 text-emerald-400">
                {lastCaption ? `"${lastCaption.text}"` : '<waiting for speech or text turn>'}
              </div>
            </div>

            {/* Typed Text Input Turn */}
            <form onSubmit={handleSend} className="mb-2 flex gap-1.5">
              <input
                type="text"
                value={typedInput}
                onChange={(e) => setTypedInput(e.target.value)}
                placeholder="e.g. Ramesh ji ka bill, 2 kg cheeni"
                className="flex-1 rounded border border-neutral-700 bg-neutral-950 px-2 py-1 font-mono text-xs text-white placeholder-neutral-500 focus:border-amber-400 focus:outline-none"
              />
              <button
                type="submit"
                disabled={sending || !typedInput.trim()}
                className="inline-flex items-center gap-1 rounded bg-amber-500 px-2.5 py-1 font-semibold text-neutral-950 hover:bg-amber-400 disabled:opacity-50"
              >
                <Send className="h-3 w-3" />
                <span>{sending ? '...' : 'Send'}</span>
              </button>
            </form>

            {/* Quick Actions */}
            <div className="mb-2 flex items-center gap-2">
              <button
                type="button"
                onClick={handlePushSnapshot}
                className="inline-flex items-center gap-1 rounded border border-neutral-700 bg-neutral-800 px-2 py-0.5 text-[10px] text-neutral-200 hover:bg-neutral-700"
              >
                <RefreshCw className="h-2.5 w-2.5" /> Push Snapshot ({products.length} prods)
              </button>
              <button
                type="button"
                onClick={resetDemoData}
                className="rounded border border-neutral-700 bg-neutral-800 px-2 py-0.5 text-[10px] text-neutral-200 hover:bg-neutral-700"
              >
                Reset Demo DB
              </button>
              <button
                type="button"
                onClick={() => setLogs([])}
                className="ml-auto text-[10px] text-neutral-400 hover:text-white"
              >
                Clear Log
              </button>
            </div>

            {/* Active Bill Preview */}
            <div className="mb-2 rounded bg-neutral-950/80 p-1.5 font-mono text-[10px] text-neutral-300">
              <div className="text-amber-400">
                ACTIVE BILL: {activeBill ? `${activeBill.customerName || 'Walk-in'} (₹${activeBill.total})` : 'None'}
              </div>
              {activeBill && activeBill.items?.length > 0 && (
                <div className="mt-0.5 max-h-16 overflow-y-auto">
                  {activeBill.items.map((it, i) => (
                    <div key={i} className="flex justify-between text-neutral-400">
                      <span>• {it.item} ({it.qty} {it.unit})</span>
                      <span>₹{it.amount}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Logs List */}
            <div className="max-h-36 overflow-y-auto rounded bg-black/60 p-1 font-mono text-[10px]">
              {logs.length === 0 ? (
                <div className="py-2 text-center text-neutral-500">Log empty</div>
              ) : (
                logs.map((log, i) => (
                  <div key={i} className="border-b border-neutral-900 py-0.5">
                    <span className="text-neutral-500">[{log.ts}] </span>
                    {log.type === 'user_turn' && (
                      <span className="text-sky-300">User: "{log.raw}"</span>
                    )}
                    {log.type === 'response' && (
                      <span className="text-emerald-400">
                        Munim ji: {JSON.stringify(log.result)} ({log.latencyMs}ms)
                      </span>
                    )}
                    {log.type === 'snapshot_pushed' && (
                      <span className="text-amber-300">Snapshot pushed (ok={String(log.ok)})</span>
                    )}
                    {log.type === 'error' && (
                      <span className="text-red-400">Error: {log.error}</span>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
