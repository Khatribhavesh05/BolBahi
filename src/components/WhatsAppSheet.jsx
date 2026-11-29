import React, { useEffect, useState } from 'react'
import { ArrowLeft, Check, CheckCheck, X } from 'lucide-react'
import { useShop } from '../shop/ShopContext.js'

export function WhatsAppSheet() {
  const { whatsappModal, setWhatsappModal } = useShop()
  const [tickStage, setTickStage] = useState('single') // 'single' | 'double-grey' | 'double-blue'

  const data = whatsappModal.data
  const isOpen = whatsappModal.open && Boolean(data)

  useEffect(() => {
    if (!isOpen) {
      setTickStage('single')
      return
    }

    setTickStage('single')
    const timer1 = setTimeout(() => {
      setTickStage('double-grey')
    }, 800)

    const timer2 = setTimeout(() => {
      setTickStage('double-blue')
    }, 2000)

    return () => {
      clearTimeout(timer1)
      clearTimeout(timer2)
    }
  }, [isOpen])

  if (!isOpen) return null

  const handleClose = () => {
    setWhatsappModal({ open: false, data: null })
  }

  const timeStr = new Date().toLocaleTimeString('en-IN', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  })

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/60 backdrop-blur-xs transition-opacity animate-fadeIn">
      {/* Phone container */}
      <div className="relative flex h-[580px] w-full max-w-[390px] flex-col overflow-hidden rounded-t-[32px] border-t-2 border-[#128C7E] bg-[#ECE5DD] shadow-2xl">
        {/* WhatsApp Header (#075E54) */}
        <div className="flex h-14 items-center justify-between bg-[#075E54] px-3 text-white shadow-md">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleClose}
              className="flex h-8 w-8 items-center justify-center rounded-full text-lg hover:bg-white/10 active:scale-95"
              aria-label="Back"
            >
              <ArrowLeft className="h-5 w-5 stroke-[2]" />
            </button>
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-[#128C7E] font-heading text-sm font-bold text-white shadow-xs">
              {data.customerName ? data.customerName.charAt(0).toUpperCase() : 'G'}
            </div>
            <div className="flex flex-col">
              <span className="font-heading text-sm font-bold leading-tight">
                {data.customerName}
              </span>
              <span className="text-[10px] text-emerald-200">
                online • {data.maskedPhone || '98xxxxxx21'}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span className="rounded-full bg-white/20 px-2 py-0.5 text-[10px] font-bold text-emerald-100 uppercase tracking-wide">
              Simulated
            </span>
            <button
              type="button"
              onClick={handleClose}
              className="flex h-7 w-7 items-center justify-center rounded-full hover:bg-white/10"
              aria-label="Close"
            >
              <X className="h-4 w-4 stroke-[2]" />
            </button>
          </div>
        </div>

        {/* WhatsApp Chat Area with Doodle Wallpaper */}
        <div
          className="flex flex-1 flex-col justify-end p-4 overflow-y-auto"
          style={{
            backgroundImage: "url('/assets/whatsapp_doodle.webp')",
            backgroundRepeat: 'repeat',
            backgroundSize: '240px 240px',
          }}
        >
          {/* Message Bubble (Outgoing: #DCF8C6) */}
          <div className="ml-auto max-w-[88%] rounded-2xl rounded-tr-none bg-[#DCF8C6] p-3.5 shadow-sm text-[#303030]">
            <pre className="font-sans text-xs whitespace-pre-wrap leading-relaxed font-medium">
              {data.text}
            </pre>

            {/* Bubble Footer: Timestamp & Ticks */}
            <div className="mt-1 flex items-center justify-end gap-1 text-[10px] text-gray-500">
              <span>{timeStr}</span>

              {/* Animated WhatsApp Delivery Ticks */}
              {tickStage === 'single' && (
                <Check className="h-3.5 w-3.5 stroke-[2.5] text-gray-400" />
              )}
              {tickStage === 'double-grey' && (
                <CheckCheck className="h-3.5 w-3.5 stroke-[2.5] text-gray-400" />
              )}
              {tickStage === 'double-blue' && (
                <CheckCheck className="h-3.5 w-3.5 stroke-[2.5] text-[#34B7F1]" />
              )}
            </div>
          </div>
        </div>

        {/* Bottom Bar: Done button */}
        <div className="flex items-center justify-between border-t border-gray-200 bg-[#F0F2F5] px-4 py-2.5">
          <span className="text-[11px] font-semibold text-gray-500">
            {tickStage === 'double-blue' ? 'Grahak ne padh liya' : 'Bheja ja raha hai…'}
          </span>
          <button
            type="button"
            onClick={handleClose}
            className="inline-flex items-center gap-1 rounded-full bg-[#075E54] px-5 py-1.5 font-heading text-xs font-bold text-white shadow-xs active:scale-95"
          >
            <span>Theek Hai</span>
            <Check className="h-3.5 w-3.5 stroke-[2.5]" />
          </button>
        </div>
      </div>
    </div>
  )
}

