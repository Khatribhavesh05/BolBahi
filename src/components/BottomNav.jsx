import React, { useEffect, useRef, useState } from 'react'
import { BookOpen, Mic, Package, Receipt, Tag, X } from 'lucide-react'
import { useShop } from '../shop/ShopContext.js'
import { useSession } from '../voice/useSession.js'
import { useText } from '../i18n.js'
import { devanagariToHinglish } from '../shop/parser.js'

export function BottomNav() {
  const { activeTab, setActiveTab, summary } = useShop()
  const { status, active, isMuted, captions, toggleMic, stop, error } = useSession()
  const t = useText()

  const [liveCaption, setLiveCaption] = useState(null)
  const clearTimerRef = useRef(null)

  // Clear stale caption on tab change
  useEffect(() => {
    setLiveCaption(null)
    if (clearTimerRef.current) clearTimeout(clearTimerRef.current)
  }, [activeTab])

  // Clear caption when disconnected / idle
  useEffect(() => {
    if (!active) {
      setLiveCaption(null)
      if (clearTimerRef.current) clearTimeout(clearTimerRef.current)
    }
  }, [active])

  // During active turns, show single live caption line and clear ~3s after turn ends
  useEffect(() => {
    if (!active || status === 'idle') {
      setLiveCaption(null)
      return
    }

    if (captions && captions.length > 0) {
      const last = captions[captions.length - 1]
      if (last?.text) {
        const transliterated = devanagariToHinglish(last.text)
        setLiveCaption({ ...last, text: transliterated })

        if (clearTimerRef.current) clearTimeout(clearTimerRef.current)
        clearTimerRef.current = setTimeout(() => {
          setLiveCaption(null)
        }, 3000)
      }
    }
  }, [captions, active, status])

  const handleMicClick = () => {
    toggleMic()
  }

  // Exact requested status text:
  // Idle/disconnected/muted: "Mic dabakar dukaan shuru karein"
  // Connected+listening: "Sun raha hoon"
  // Thinking: "Soch raha hoon"
  // Speaking: "Munim ji bol rahe hain"
  let statusText = 'Mic dabakar dukaan shuru karein'
  if (status === 'error' || error) {
    statusText = error || 'Sampark toot gaya'
  } else if (active && !isMuted) {
    if (status === 'listening') statusText = 'Sun raha hoon'
    else if (status === 'thinking') statusText = 'Soch raha hoon'
    else if (status === 'speaking') statusText = 'Munim ji bol rahe hain'
    else if (status === 'connecting') statusText = 'Munim ji jud rahe hain…'
  } else if (active && isMuted) {
    if (status === 'speaking') statusText = 'Munim ji bol rahe hain'
    else if (status === 'thinking') statusText = 'Soch raha hoon'
    else statusText = 'Mic dabakar dukaan shuru karein'
  }

  const leftTabs = [
    { id: 'bill', label: t.nav.bill, Icon: Receipt },
    { id: 'khata', label: t.nav.khata, Icon: BookOpen },
  ]

  const rightTabs = [
    {
      id: 'stock',
      label: t.nav.stock,
      Icon: Package,
      badge: summary.lowStockCount > 0 ? summary.lowStockCount : null,
    },
    { id: 'rate', label: t.nav.rate, Icon: Tag },
  ]

  const renderTab = (tab) => {
    const isActive = activeTab === tab.id
    const IconComponent = tab.Icon
    return (
      <button
        key={tab.id}
        type="button"
        onClick={() => setActiveTab(tab.id)}
        className={`relative flex min-h-[54px] min-w-[56px] flex-col items-center justify-center transition-all ${
          isActive
            ? 'text-[var(--ink)] font-bold'
            : 'text-[var(--muted)] font-medium hover:text-[var(--ink)]'
        }`}
        aria-current={isActive ? 'page' : undefined}
      >
        <div className="relative">
          <IconComponent
            className={`h-6 w-6 stroke-[2] transition-colors ${
              isActive ? 'text-[var(--ink)]' : 'text-[var(--muted)]'
            }`}
          />
          {tab.badge && (
            <span className="absolute -top-1 -right-2 flex h-4 w-4 items-center justify-center rounded-full bg-[var(--mirch)] text-[10px] font-bold text-white shadow-xs">
              {tab.badge}
            </span>
          )}
        </div>
        <span className="mt-0.5 text-[11px] leading-tight">{tab.label}</span>
        {isActive && (
          <span className="absolute -bottom-1 h-1 w-7 rounded-full bg-[var(--haldi)]" />
        )}
      </button>
    )
  }

  return (
    <div className="no-print fixed bottom-0 left-1/2 -translate-x-1/2 z-30 flex w-full max-w-[440px] flex-col items-center pointer-events-none px-3 pb-2">
      {/* 1. Live Caption Line: only during active turn, clears ~3s after turn ends */}
      {liveCaption && (
        <div className="pointer-events-auto mb-1 max-w-[340px] truncate rounded-full border border-[var(--rule)] bg-[var(--surface)]/95 px-3.5 py-1 text-center shadow-xs backdrop-blur-xs animate-fadeIn">
          <span className="text-[11px] font-bold text-[var(--muted)]">
            {liveCaption.from === 'munim' ? 'Munim ji: ' : 'Aap: '}
          </span>
          <span className="text-xs font-semibold text-[var(--ink)]">
            "{liveCaption.text}"
          </span>
        </div>
      )}

      {/* 2. Single short status line directly above the nav (clearing 72px raised notch) */}
      <div className="pointer-events-auto mb-8 flex items-center justify-center gap-1.5 text-center">
        {active && (
          <span
            className={`h-2 w-2 rounded-full ${
              status === 'speaking'
                ? 'bg-[var(--haldi)] animate-pulse'
                : status === 'thinking'
                ? 'bg-[var(--mirch)] animate-ping'
                : !isMuted && status === 'listening'
                ? 'bg-[var(--paisa)] animate-pulse'
                : 'bg-[var(--muted)]'
            }`}
          />
        )}
        <span className={`text-xs font-semibold px-2 max-w-[340px] truncate ${status === 'error' || error ? 'text-[var(--mirch)]' : 'text-[var(--muted)]'}`}>
          {statusText}
        </span>
        {active && (
          <button
            type="button"
            onClick={stop}
            className="ml-2 inline-flex items-center gap-0.5 rounded-full border border-[var(--rule)] bg-[var(--surface)] px-2 py-0.5 text-[10px] font-bold text-[var(--mirch)] shadow-2xs hover:bg-[var(--mirch-soft)] active:scale-95"
            title={t.status.endCall}
          >
            <X className="h-3 w-3 stroke-[2.5]" /> Band
          </button>
        )}
      </div>

      {/* 3. Bottom Nav Bar with 72px Mic Notch in the middle */}
      <div className="pointer-events-auto relative flex h-16 w-full items-center justify-between rounded-2xl border-t-2 border-[var(--rule)] bg-[var(--surface)] px-2 shadow-lg">
        {/* Left Tabs (Bill, Khata) */}
        <div className="flex flex-1 justify-around pr-8">
          {leftTabs.map(renderTab)}
        </div>

        {/* Center Notch & Raised 72px Haldi Mic Button */}
        <div className="absolute left-1/2 -top-6 -translate-x-1/2 flex flex-col items-center">
          {/* Notch Backing Arch */}
          <div className="absolute -top-1.5 h-[84px] w-[84px] rounded-full border-t-2 border-[var(--rule)] bg-[var(--surface)] shadow-xs pointer-events-none" />

          {/* 72px Raised Haldi Mic Button */}
          <button
            type="button"
            onClick={handleMicClick}
            aria-label={active ? statusText : 'Mic dabakar dukaan shuru karein'}
            className={`relative z-10 flex h-[72px] w-[72px] items-center justify-center rounded-full bg-[var(--haldi)] text-[var(--ink)] shadow-[var(--shadow-raised)] transition-all active:scale-95 ${
              active && !isMuted && status === 'listening'
                ? 'ring-4 ring-[var(--haldi-soft)] shadow-[var(--shadow-mic)] animate-pulse'
                : 'hover:bg-[var(--haldi-hover)]'
            }`}
          >
            {status === 'thinking' ? (
              <div className="flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-[var(--ink)] animate-bounce" />
                <span className="h-2 w-2 rounded-full bg-[var(--ink)] animate-bounce [animation-delay:0.15s]" />
                <span className="h-2 w-2 rounded-full bg-[var(--ink)] animate-bounce [animation-delay:0.3s]" />
              </div>
            ) : status === 'speaking' ? (
              <div className="flex items-end gap-1">
                <span className="h-4 w-1 rounded-full bg-[var(--ink)] animate-wave-1" />
                <span className="h-5 w-1 rounded-full bg-[var(--ink)] animate-wave-2" />
                <span className="h-6 w-1 rounded-full bg-[var(--ink)] animate-wave-3" />
                <span className="h-4 w-1 rounded-full bg-[var(--ink)] animate-wave-4" />
              </div>
            ) : (
              <Mic className="h-8 w-8 text-[var(--ink)] stroke-[2.2]" />
            )}
          </button>
        </div>

        {/* Right Tabs (Stock, Rate) */}
        <div className="flex flex-1 justify-around pl-8">
          {rightTabs.map(renderTab)}
        </div>
      </div>
    </div>
  )
}
