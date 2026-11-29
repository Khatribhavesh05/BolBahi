import React, { useEffect } from 'react'
import { useShop } from './shop/ShopContext.jsx'
import { useSession } from './voice/useSession.js'
import { TopBar } from './components/TopBar.jsx'
import { BottomNav } from './components/BottomNav.jsx'
import { EmptyBill } from './components/EmptyBill.jsx'
import { BillSlip } from './components/BillSlip.jsx'
import { KhataTab } from './components/KhataTab.jsx'
import { StockTab } from './components/StockTab.jsx'
import { RateTab } from './components/RateTab.jsx'
import { WhatsAppSheet } from './components/WhatsAppSheet.jsx'
import { SettingsSheet } from './components/SettingsSheet.jsx'
import { OnboardingModal } from './components/OnboardingModal.jsx'
import { DisambiguateSheet } from './components/DisambiguateSheet.jsx'
import { DebugPanel } from './components/DebugPanel.jsx'

export default function App() {
  const {
    activeTab,
    activeBill,
    setSettingsOpen,
    setWhatsappModal,
    setDisambiguateModal,
  } = useShop()
  const { active, start, stop } = useSession()

  // Space/Escape shortcuts for quick store operation
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (
        e.target.tagName === 'INPUT' ||
        e.target.tagName === 'TEXTAREA' ||
        e.target.tagName === 'SELECT'
      ) {
        return
      }
      if (e.code === 'Space') {
        e.preventDefault()
        if (!active) {
          start({ wake: true })
        }
      } else if (e.code === 'Escape') {
        setSettingsOpen(false)
        setWhatsappModal({ open: false, data: null })
        setDisambiguateModal({ open: false, title: '', candidates: [], onSelect: null })
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [active, start, stop, setSettingsOpen, setWhatsappModal, setDisambiguateModal])

  return (
    <div className="relative mx-auto flex min-h-screen w-full max-w-[440px] flex-col bg-[var(--paper)] shadow-2xl">
      <TopBar />

      <main className="flex-1 overflow-x-hidden">
        {activeTab === 'bill' && (activeBill ? <BillSlip /> : <EmptyBill />)}
        {activeTab === 'khata' && <KhataTab />}
        {activeTab === 'stock' && <StockTab />}
        {activeTab === 'rate' && <RateTab />}
      </main>


      <BottomNav />

      {/* Overlays / Modals */}
      <WhatsAppSheet />
      <SettingsSheet />
      <OnboardingModal />
      <DisambiguateSheet />
      <DebugPanel />
    </div>
  )
}
