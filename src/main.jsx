import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'
import './index.css'
import { ShopProvider, useShop } from './shop/ShopContext.jsx'
import { SessionProvider } from './voice/SessionContext.jsx'

function ShopSessionBridge({ children }) {
  const { executeBolBahiRpc, getCatalogSnapshot, products, customers, activeBill } = useShop()
  return (
    <SessionProvider
      onBolBahiRpc={executeBolBahiRpc}
      getCatalogSnapshot={getCatalogSnapshot}
      shopState={{ products, customers, activeBill }}
    >
      {children}
    </SessionProvider>
  )
}

// Service worker registration for PWA offline shell
if ('serviceWorker' in navigator && import.meta.env.PROD) {
  navigator.serviceWorker.register('/sw.js')
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <ShopProvider>
      <ShopSessionBridge>
        <App />
      </ShopSessionBridge>
    </ShopProvider>
  </StrictMode>,
)
