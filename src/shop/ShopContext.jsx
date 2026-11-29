import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import {
  applyBillState,
  applyPaymentState,
  calculateDailySummary,
  cleanName,
  computeBill,
  computeItemByAmount,
  DEMO_CUSTOMERS,
  DEMO_PRODUCTS,
  DEMO_RATES,
  DEMO_STOCK,
  fuzzyCustomer,
  fuzzyProduct,
  migrateCatalog,
  openShopDB,
  seedDemoShop,
  undoLastState,
} from './db.js'
import { playDingSound, sendBill, sendReminder } from './billDelivery.js'
import { canonicalUnit, devanagariToHinglish, formatRupees, parseQuantity, unitFactor } from './parser.js'
import { playFinalizeChime, playLowBuzz, playMicOffTone, playMicOnPeep, playSoftTick } from './sounds.js'

export const ShopContext = createContext(null)

export function useShop() {
  const ctx = useContext(ShopContext)
  if (!ctx) throw new Error('useShop must be used within ShopProvider')
  return ctx
}

export function ShopProvider({ children }) {
  const [db, setDb] = useState(null)
  const [shop, setShop] = useState({ name: 'Sharma Kirana Store', owner: 'Sharma ji', language: 'hinglish' })
  const [products, setProducts] = useState(DEMO_PRODUCTS)
  const [customers, setCustomers] = useState(DEMO_CUSTOMERS)
  const [bills, setBills] = useState([])
  const [ledger, setLedger] = useState([])
  const [activeBill, setActiveBill] = useState(null)

  const initialTab = () => {
    try {
      const params = new URLSearchParams(window.location.search)
      const tab = params.get('tab')
      if (tab && ['bill', 'khata', 'stock', 'rate'].includes(tab)) return tab
    } catch {}
    return 'bill'
  }
  const [activeTab, setActiveTab] = useState(initialTab)
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [onboardingOpen, setOnboardingOpen] = useState(false)
  const [whatsappModal, setWhatsappModal] = useState({ open: false, data: null })
  const [disambiguateModal, setDisambiguateModal] = useState({ open: false, title: '', candidates: [], onSelect: null })

  // Backwards-compatible derived views for Rate and Stock tabs
  const rates = useMemo(() => {
    return products.map((p) => ({
      id: p.id,
      item: p.name,
      price: p.price,
      unit: p.unit,
      aliases: p.aliases || [],
    }))
  }, [products])

  const stock = useMemo(() => {
    return products.map((p) => ({
      id: p.id,
      item: p.name,
      qty: p.stock,
      unit: p.unit,
      reorderAt: p.reorderAt,
    }))
  }, [products])

  // Initialize DB, migrate catalog on load, and load stored collections
  useEffect(() => {
    let isMounted = true
    openShopDB()
      .then(async (database) => {
        if (!isMounted) return
        setDb(database)

        // Load or check shop profile
        const storedShop = await database.get('shop', 'profile')
        if (storedShop) {
          setShop(storedShop)
        } else {
          const hasOnboarded =
            localStorage.getItem('bolbahi.onboarded') ||
            new URLSearchParams(window.location.search).has('skip_onboarding')
          if (!hasOnboarded) {
            setOnboardingOpen(true)
          }
        }

        // Migrate catalog or load unified products
        const loadedProducts = await migrateCatalog(database)
        if (loadedProducts && loadedProducts.length > 0) {
          setProducts(loadedProducts)
        } else {
          // Idempotent initial seed if empty
          await seedDemoShop(false)
          const seeded = await database.getAll('products')
          if (seeded.length > 0) setProducts(seeded)
        }

        const [loadedCustomers, loadedBills, loadedLedger] = await Promise.all([
          database.getAll('customers'),
          database.getAll('bills'),
          database.getAll('ledger'),
        ])

        if (loadedCustomers.length > 0) setCustomers(loadedCustomers)
        if (loadedBills.length > 0) setBills(loadedBills)
        if (loadedLedger.length > 0) setLedger(loadedLedger)
      })
      .catch((err) => {
        console.warn('DB initialization fallback to memory state:', err)
      })

    return () => {
      isMounted = false
    }
  }, [])

  // Derive daily summary
  const summary = useMemo(() => {
    return calculateDailySummary({ bills, ledger, products, day: new Date() })
  }, [bills, ledger, products])

  // Refresh state from DB
  const refreshFromDb = useCallback(async (database = db) => {
    if (!database) return
    const [p, c, b, l, sh] = await Promise.all([
      database.getAll('products'),
      database.getAll('customers'),
      database.getAll('bills'),
      database.getAll('ledger'),
      database.get('shop', 'profile'),
    ])
    if (p && p.length) setProducts(p)
    if (c) setCustomers(c)
    if (b) setBills(b)
    if (l) setLedger(l)
    if (sh) setShop(sh)
  }, [db])

  // Idempotent Load Demo Shop
  const loadDemo = useCallback(async () => {
    await seedDemoShop(true)
    if (db) await refreshFromDb(db)
    else {
      setProducts(DEMO_PRODUCTS)
      setCustomers(DEMO_CUSTOMERS)
      setBills([])
      setLedger([])
    }
    setActiveBill(null)
  }, [db, refreshFromDb])

  // Reset all data
  const resetAll = useCallback(async () => {
    if (!db) return
    await Promise.all([
      db.clear('products'),
      db.clear('customers'),
      db.clear('bills'),
      db.clear('ledger'),
      db.clear('shop'),
      db.clear('rates').catch(() => {}),
      db.clear('stock').catch(() => {}),
    ])
    setProducts([])
    setCustomers([])
    setBills([])
    setLedger([])
    setActiveBill(null)
    setShop({ name: 'Sharma Kirana Store', owner: 'Sharma ji', language: 'hinglish' })
  }, [db])

  // Update shop profile
  const updateShopProfile = useCallback(
    async (patch) => {
      const updated = { ...shop, ...patch }
      setShop(updated)
      if (db) {
        await db.put('shop', { id: 'profile', ...updated })
      }
    },
    [db, shop],
  )

  // Start new bill (voice or touch)
  const startNewBill = useCallback(
    (customerName = '') => {
      const billNo = `B-${(bills.length + 1).toString().padStart(4, '0')}`
      let cust = null
      if (customerName) {
        const match = fuzzyCustomer(customerName, customers)
        if (match.customer) cust = match.customer
      }

      const newBill = {
        id: `bill_${Date.now()}`,
        no: billNo,
        ts: Date.now(),
        customerId: cust ? cust.id : null,
        customerName: cust ? cust.name : customerName,
        phone: cust?.phone || '',
        items: [],
        total: 0,
        payment: null,
        finalized: false,
      }
      setActiveBill(newBill)
      setActiveTab('bill')
      return newBill
    },
    [bills, customers],
  )

  // Discard / cancel active bill
  const cancelActiveBill = useCallback(() => {
    setActiveBill(null)
  }, [])

  // Finalize active bill with payment method
  const finalizeActiveBill = useCallback(
    async (paymentMode = 'cash') => {
      if (!activeBill || !activeBill.items || activeBill.items.length === 0) return null

      let cust = null
      if (activeBill.customerId) {
        cust = customers.find((c) => c.id === activeBill.customerId)
      } else if (activeBill.customerName) {
        cust = fuzzyCustomer(activeBill.customerName, customers).customer
      }

      // Udhaar with no customer name is rejected
      if (paymentMode === 'udhaar' && !cust && !activeBill.customerName) {
        return { ok: false, needs_customer: true, speak: 'Udhaar ke liye customer ka naam bataiye.' }
      }

      let updatedCustomers = [...customers]
      if (paymentMode === 'udhaar' && !cust && activeBill.customerName) {
        cust = {
          id: `c_${Date.now()}`,
          name: activeBill.customerName,
          aliases: [activeBill.customerName.toLowerCase()],
          phone: activeBill.phone || '',
          balance: 0,
        }
        updatedCustomers.push(cust)
      }

      const stateResult = applyBillState({
        bill: { ...activeBill, payment: paymentMode },
        products,
        customer: cust,
      })

      const billNo = activeBill.no || `B-${(bills.length + 1).toString().padStart(4, '0')}`
      const savedBill = {
        ...activeBill,
        no: billNo,
        payment: paymentMode,
        finalized: true,
        customerId: cust ? cust.id : null,
        customerName: cust ? cust.name : (activeBill.customerName || 'Walk-in'),
      }

      if (db) {
        await db.put('bills', savedBill)
        for (const p of stateResult.updatedProducts) await db.put('products', p)
        if (stateResult.updatedCustomer) await db.put('customers', stateResult.updatedCustomer)
        await db.put('ledger', stateResult.ledgerEntry)
      }

      setProducts(stateResult.updatedProducts)
      if (stateResult.updatedCustomer) {
        setCustomers(
          updatedCustomers.map((c) => (c.id === stateResult.updatedCustomer.id ? stateResult.updatedCustomer : c)),
        )
      }
      setBills((prev) => [...prev, savedBill])
      setLedger((prev) => [...prev, stateResult.ledgerEntry])
      setActiveBill(savedBill)

      const lowStockWarnings = stateResult.updatedProducts
        .filter((p) => p.stock <= (p.reorderAt || 5))
        .map((p) => p.name)

      playFinalizeChime()

      const speak =
        paymentMode === 'udhaar' && stateResult.updatedCustomer
          ? `Ho gaya. ${stateResult.updatedCustomer.name} ka ab ${stateResult.updatedCustomer.balance} rupaye baaki hai.`
          : `Ho gaya. Kul ${savedBill.total} rupaye ${paymentMode} se jama hue.`

      return {
        ok: true,
        state_changed: true,
        billNo,
        total: savedBill.total,
        newBalance: stateResult.updatedCustomer?.balance ?? 0,
        lowStockWarnings,
        speak,
        bill: savedBill,
      }
    },
    [activeBill, customers, products, bills, db],
  )

  // Trigger WhatsApp bill sending modal
  const openWhatsAppBill = useCallback(
    (billToSend = activeBill) => {
      if (!billToSend) return
      let cust = null
      if (billToSend.customerId) {
        cust = customers.find((c) => c.id === billToSend.customerId)
      } else if (billToSend.customerName) {
        cust = fuzzyCustomer(billToSend.customerName, customers).customer
      }
      const data = sendBill(
        billToSend,
        cust || { name: billToSend.customerName, phone: billToSend.phone },
        shop.name,
      )
      setWhatsappModal({ open: true, data })
      playDingSound()
    },
    [activeBill, customers, shop],
  )

  // Trigger WhatsApp reminder modal
  const openWhatsAppReminder = useCallback(
    (customer) => {
      if (!customer) return
      const data = sendReminder(customer, shop.name)
      setWhatsappModal({ open: true, data })
      playDingSound()
    },
    [shop],
  )

  // Record a payment received from customer (voice or touch)
  const recordPayment = useCallback(
    async (customerName, amount) => {
      const match = fuzzyCustomer(customerName, customers)
      const targetCustomer = match.customer || { id: `c_${Date.now()}`, name: customerName, balance: 0 }
      const stateResult = applyPaymentState({
        customer: targetCustomer,
        amount,
      })

      if (db) {
        await Promise.all([
          db.put('customers', stateResult.updatedCustomer),
          db.put('ledger', stateResult.ledgerEntry),
        ])
      }

      setCustomers((prev) => {
        const exists = prev.some((c) => c.id === stateResult.updatedCustomer.id)
        return exists
          ? prev.map((c) => (c.id === stateResult.updatedCustomer.id ? stateResult.updatedCustomer : c))
          : [...prev, stateResult.updatedCustomer]
      })
      setLedger((prev) => [...prev, stateResult.ledgerEntry])
      return stateResult
    },
    [customers, db],
  )

  // Undo the last transaction
  const undoLast = useCallback(async () => {
    const stateResult = undoLastState({ ledger, bills, customers, products })
    if (!stateResult || !stateResult.targetLedgerId) return { ok: false, speak: 'Undo karne ke liye kuch nahi hai.' }

    if (db) {
      await Promise.all([
        ...stateResult.updatedLedger.map((l) => db.put('ledger', l)),
        ...stateResult.updatedBills.map((b) => db.put('bills', b)),
        ...stateResult.updatedCustomers.map((c) => db.put('customers', c)),
        ...stateResult.updatedProducts.map((p) => db.put('products', p)),
      ])
    }

    setLedger(stateResult.updatedLedger)
    setBills(stateResult.updatedBills)
    setCustomers(stateResult.updatedCustomers)
    setProducts(stateResult.updatedProducts)
    return { ok: true, state_changed: true, speak: stateResult.description }
  }, [ledger, bills, customers, products, db])

  // Update customer phone number
  const saveCustomerPhone = useCallback(
    async (customerId, phone) => {
      const cust = customers.find((c) => c.id === customerId)
      if (!cust) return
      const updated = { ...cust, phone: phone.trim() }
      if (db) await db.put('customers', updated)
      setCustomers((prev) => prev.map((c) => (c.id === customerId ? updated : c)))
      if (activeBill && activeBill.customerId === customerId) {
        setActiveBill((prev) => ({ ...prev, phone: phone.trim() }))
      }
    },
    [customers, db, activeBill],
  )

  // Update item rate: ONLY changes price of an EXISTING product
  const setRateItem = useCallback(
    async (name, price, unit = '') => {
      const match = fuzzyProduct(name, products).match
      if (!match) return null

      const oldPrice = match.price
      const updated = {
        ...match,
        price: Number(price),
        unit: unit ? canonicalUnit(unit) : match.unit,
      }

      if (db) await db.put('products', updated)
      setProducts((prev) => prev.map((p) => (p.id === match.id ? updated : p)))
      return { oldPrice, newPrice: price, product: updated }
    },
    [products, db],
  )

  // Manual stock add
  const addStockItem = useCallback(
    async (name, qty, unit = '') => {
      const match = fuzzyProduct(name, products).match
      const targetUnit = unit ? canonicalUnit(unit) : (match?.unit || 'kg')
      const addedQty = Number(qty) || 0
      let updatedProduct

      if (match) {
        const factor = unitFactor(targetUnit, match.unit)
        const newStock = Math.round((match.stock + addedQty * factor) * 1000) / 1000
        updatedProduct = { ...match, stock: newStock }
      } else {
        updatedProduct = {
          id: `p_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
          name,
          aliases: [name.toLowerCase()],
          unit: targetUnit,
          price: 0,
          stock: addedQty,
          reorderAt: 5,
        }
      }

      const ledgerEntry = {
        id: `led_${Date.now()}`,
        ts: Date.now(),
        type: 'stock_in',
        refId: updatedProduct.id,
        amount: addedQty,
        undone: false,
      }

      if (db) {
        await db.put('products', updatedProduct)
        await db.put('ledger', ledgerEntry)
      }

      setProducts((prev) => {
        const exists = prev.some((p) => p.id === updatedProduct.id)
        return exists
          ? prev.map((p) => (p.id === updatedProduct.id ? updatedProduct : p))
          : [...prev, updatedProduct]
      })
      setLedger((prev) => [...prev, ledgerEntry])
      return updatedProduct
    },
    [products, db],
  )

  // Compact snapshot generator for LiveKit text stream
  const getCatalogSnapshot = useCallback(() => {
    return {
      products: products.map((p) => ({
        name: p.name,
        unit: p.unit,
        price: p.price,
        stock: p.stock,
        aliases: p.aliases || [],
      })),
      customers: customers.map((c) => ({
        name: c.name,
        balance: c.balance,
        aliases: c.aliases || [],
      })),
      open_bill:
        activeBill && activeBill.items && activeBill.items.length > 0
          ? {
              customerName: activeBill.customerName,
              items: activeBill.items,
              total: activeBill.total,
            }
          : null,
    }
  }, [products, customers, activeBill])

  // ========================================================
  // Master BolBahi RPC Bridge (Called by Python Voice Agent)
  // ========================================================
  const executeBolBahiRpc = useCallback(
    async (method, data) => {
      try {
        switch (method) {
          case 'bolbahi.add_items': {
            const rawLines = (data.lines || '').split(';').map((l) => l.trim()).filter(Boolean)
            if (!rawLines.length) return { ok: false, speak: 'Saman ka naam bataiye.' }

            let currentBill = activeBill || startNewBill()
            let currentItems = [...(currentBill.items || [])]
            const needsRate = []
            let stateChanged = false
            const newProductsAdded = []

            for (const line of rawLines) {
              const parts = line.split('|').map((p) => p.trim())
              const name = parts[0] || ''
              if (!name) continue

              const parsedQty = parts[1] ? parseQuantity(parts[1]) : null
              const qty = parsedQty && parsedQty > 0 ? parsedQty : 1
              const isMissingQty = !parts[1]
              const unit = parts[2] ? canonicalUnit(parts[2]) : null
              const explicitPrice = parts[3] ? Number(parts[3]) : null

              const match = fuzzyProduct(name, products).match
              if (match) {
                const itemUnit = unit || match.unit
                const factor = unitFactor(itemUnit, match.unit)
                const rate = match.price
                const amount = Math.round(qty * factor * rate)

                const existingIdx = currentItems.findIndex(
                  (it) => it.item.toLowerCase() === match.name.toLowerCase(),
                )
                if (existingIdx >= 0) {
                  const ex = currentItems[existingIdx]
                  const newQty = Math.round((ex.qty + qty) * 1000) / 1000
                  const newAmount = Math.round(newQty * factor * rate)
                  currentItems[existingIdx] = {
                    ...ex,
                    qty: newQty,
                    amount: newAmount,
                    missingQty: isMissingQty,
                  }
                } else {
                  currentItems.push({
                    item: match.name,
                    qty,
                    unit: itemUnit,
                    rate,
                    rateUnit: match.unit,
                    amount,
                    missingQty: isMissingQty,
                  })
                }
                stateChanged = true
              } else {
                // Unknown product
                if (explicitPrice && explicitPrice > 0) {
                  const prodUnit = unit || 'piece'
                  const newProd = {
                    id: `p_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
                    name,
                    aliases: [name.toLowerCase()],
                    unit: prodUnit,
                    price: explicitPrice,
                    stock: 0,
                    reorderAt: 5,
                  }
                  newProductsAdded.push(newProd)
                  currentItems.push({
                    item: name,
                    qty,
                    unit: prodUnit,
                    rate: explicitPrice,
                    rateUnit: prodUnit,
                    amount: Math.round(qty * explicitPrice),
                    missingQty: isMissingQty,
                  })
                  stateChanged = true
                } else {
                  needsRate.push(name)
                }
              }
            }

            if (newProductsAdded.length > 0) {
              if (db) {
                for (const p of newProductsAdded) await db.put('products', p)
              }
              setProducts((prev) => [...prev, ...newProductsAdded])
            }

            let nextBill = currentBill
            if (stateChanged) {
              const computed = computeBill(currentItems, products)
              nextBill = {
                ...currentBill,
                items: computed.items,
                total: computed.total,
              }
              setActiveBill(nextBill)
              setActiveTab('bill')
              playSoftTick()
            }

            if (needsRate.length > 0) {
              const question =
                needsRate.length === 1
                  ? `${needsRate[0]} ka rate kya hai?`
                  : `${needsRate.join(' aur ')} ka rate kya hai?`
              return {
                ok: true,
                state_changed: stateChanged,
                needs_rate: needsRate,
                bill: nextBill,
                speak: question,
              }
            }

            return {
              ok: true,
              state_changed: stateChanged,
              bill: nextBill,
            }
          }

          case 'bolbahi.remove_item': {
            if (!activeBill || !activeBill.items || activeBill.items.length === 0) {
              return { ok: false, speak: 'Bill mein koi saman nahi hai.' }
            }
            const name = (data.name || '').trim().toLowerCase()
            const filtered = activeBill.items.filter((i) => !i.item.toLowerCase().includes(name))
            const computed = computeBill(filtered, products)
            const nextBill = {
              ...activeBill,
              items: computed.items,
              total: computed.total,
            }
            setActiveBill(nextBill)
            playSoftTick()
            return { ok: true, state_changed: true, bill: nextBill }
          }

          case 'bolbahi.set_quantity': {
            if (!activeBill || !activeBill.items || activeBill.items.length === 0) {
              return { ok: false, speak: 'Bill khula nahi hai.' }
            }
            const name = (data.name || '').trim().toLowerCase()
            const qty = Number(data.qty) || 1
            const unit = data.unit ? canonicalUnit(data.unit) : null

            const updatedItems = activeBill.items.map((i) => {
              if (i.item.toLowerCase().includes(name)) {
                return {
                  ...i,
                  qty,
                  unit: unit || i.unit,
                }
              }
              return i
            })

            const computed = computeBill(updatedItems, products)
            const nextBill = {
              ...activeBill,
              items: computed.items,
              total: computed.total,
            }
            setActiveBill(nextBill)
            playSoftTick()
            return { ok: true, state_changed: true, bill: nextBill }
          }

          case 'bolbahi.cancel_bill': {
            cancelActiveBill()
            return { ok: true, state_changed: true, speak: 'Bill cancel kar diya.' }
          }

          case 'bolbahi.set_customer': {
            const name = (data.name || '').trim()
            if (!name) return { ok: false, speak: 'Grahak ka naam bataiye.' }
            const match = fuzzyCustomer(name, customers)

            if (match.ambiguous) {
              return {
                ok: false,
                ambiguous: true,
                candidates: match.candidates,
                speak: `Kaun sa ${name}? ${match.candidates.map((c) => c.name).join(' ya ')}?`,
              }
            }

            const custName = match.customer ? match.customer.name : name
            const phone = match.customer?.phone || ''
            setActiveBill((prev) => {
              const base = prev || startNewBill()
              return {
                ...base,
                customerId: match.customer?.id || null,
                customerName: custName,
                phone,
              }
            })
            return { ok: true, state_changed: true }
          }

          case 'bolbahi.finalize_bill': {
            const payment = (data.payment || 'cash').toLowerCase()
            if (!activeBill || !activeBill.items || activeBill.items.length === 0) {
              return { ok: false, speak: 'Bill mein saman jodiye pehle.' }
            }
            const res = await finalizeActiveBill(payment)
            return res
          }

          case 'bolbahi.set_rate': {
            const name = (data.name || '').trim()
            const price = Number(data.price)
            const res = await setRateItem(name, price, data.unit)
            if (!res) {
              return { ok: false, speak: `${name} catalog mein nahi mila.` }
            }
            return {
              ok: true,
              state_changed: true,
              old_price: res.oldPrice,
              new_price: res.newPrice,
              speak: `${res.product.name} ka rate ${res.oldPrice} se badal kar ${res.newPrice} rupaye kar diya.`,
            }
          }

          case 'bolbahi.set_customer_phone': {
            const phone = (data.phone || '').trim()
            if (activeBill && activeBill.customerId) {
              await saveCustomerPhone(activeBill.customerId, phone)
            } else if (activeBill) {
              setActiveBill((prev) => ({ ...prev, phone }))
            }
            return {
              ok: true,
              state_changed: true,
              speak: `Phone number ${phone.split('').join(' ')} save kar liya.`,
            }
          }

          case 'bolbahi.send_bill': {
            if (activeBill && activeBill.finalized) {
              openWhatsAppBill(activeBill)
              return { ok: true, speak: 'Bill bhej diya.' }
            }
            return { ok: false, speak: 'Pehle bill finalize kijiye.' }
          }

          case 'bolbahi.record_payment': {
            const customerName = (data.customer || '').trim()
            const amount = Number(data.amount)
            if (!customerName || amount <= 0) {
              return { ok: false, speak: 'Customer aur sahi amount bataiye.' }
            }
            const match = fuzzyCustomer(customerName, customers)
            if (match.ambiguous) {
              return {
                ok: false,
                ambiguous: true,
                candidates: match.candidates,
                speak: `Kaun sa ${customerName}? ${match.candidates.map((c) => c.name).join(' ya ')}?`,
              }
            }
            const res = await recordPayment(match.customer?.name || customerName, amount)
            return {
              ok: true,
              state_changed: true,
              balance: res.updatedCustomer.balance,
              speak: `Ho gaya. Ab ${res.updatedCustomer.balance} rupaye baaki hai.`,
            }
          }

          case 'bolbahi.add_stock': {
            const name = (data.name || '').trim()
            const qty = Number(data.qty)
            const unit = data.unit || 'kg'
            const res = await addStockItem(name, qty, unit)
            return {
              ok: true,
              state_changed: true,
              new_stock: res.stock,
              speak: `${qty} ${unit} ${res.name} stock mein jod diya.`,
            }
          }

          case 'bolbahi.check_balance': {
            const name = (data.customer || '').trim()
            const match = fuzzyCustomer(name, customers)
            if (match.ambiguous) {
              return {
                ok: false,
                ambiguous: true,
                candidates: match.candidates,
                speak: `Kaun sa ${name}? ${match.candidates.map((c) => c.name).join(' ya ')}?`,
              }
            }
            if (match.customer) {
              return {
                ok: true,
                balance: match.customer.balance,
                speak: `${match.customer.name} ka baaki ${match.customer.balance} rupaye hai.`,
              }
            }
            return { ok: false, speak: `${name} ka khata nahi mila.` }
          }

          case 'bolbahi.list_pending': {
            const pending = [...customers]
              .filter((c) => c.balance > 0)
              .sort((a, b) => b.balance - a.balance)
            const top = pending.slice(0, data.limit || 3)
            const speak = top.length
              ? `Sabse zyada udhaar ${top[0].name} ka ${top[0].balance} rupaye hai.`
              : 'Kisi ka bhi udhaar baaki nahi hai.'
            return { ok: true, list: top, speak }
          }

          case 'bolbahi.check_stock': {
            const name = (data.name || '').trim()
            const match = fuzzyProduct(name, products).match
            if (match) {
              return {
                ok: true,
                stock: match.stock,
                unit: match.unit,
                speak: `${match.name} ka stock ${match.stock} ${match.unit} hai.`,
              }
            }
            return { ok: false, speak: `${name} ka stock record nahi mila.` }
          }

          case 'bolbahi.low_stock': {
            const low = products.filter((p) => p.stock <= (p.reorderAt || 5))
            const speak = low.length
              ? `${low.length} cheezein kam hain: ${low.map((l) => l.name).join(', ')}.`
              : 'Sabhi saman ka stock theek hai.'
            return { ok: true, items: low, speak }
          }

          case 'bolbahi.daily_summary': {
            const speak = `Aaj kul ${summary.totalSales} rupaye ki bikri hui. ${summary.udhaarGiven} udhaar diya aur ${summary.paymentsReceived} jama hue.`
            return { ok: true, summary, speak }
          }

          case 'bolbahi.undo_last': {
            const res = await undoLast()
            return res
          }

          default:
            return { ok: false, speak: 'Yeh action samajh nahi aaya.' }
        }
      } catch (err) {
        console.error(`Error in executeBolBahiRpc (${method}):`, err)
        playLowBuzz()
        return { ok: false, speak: 'Ek second, dobara bolein' }
      }
    },
    [
      products,
      customers,
      activeBill,
      summary,
      startNewBill,
      cancelActiveBill,
      finalizeActiveBill,
      setRateItem,
      addStockItem,
      recordPayment,
      undoLast,
      saveCustomerPhone,
      openWhatsAppBill,
    ],
  )

  const value = useMemo(
    () => ({
      shop,
      products,
      rates,
      stock,
      customers,
      bills,
      ledger,
      activeBill,
      summary,
      activeTab,
      settingsOpen,
      onboardingOpen,
      whatsappModal,
      disambiguateModal,
      setActiveTab,
      setSettingsOpen,
      setOnboardingOpen,
      setWhatsappModal,
      setDisambiguateModal,
      startNewBill,
      cancelActiveBill,
      finalizeActiveBill,
      setRateItem,
      addStockItem,
      recordPayment,
      undoLast,
      saveCustomerPhone,
      updateShopProfile,
      loadDemo,
      resetAll,
      openWhatsAppBill,
      openWhatsAppReminder,
      executeBolBahiRpc,
      getCatalogSnapshot,
    }),
    [
      shop,
      products,
      rates,
      stock,
      customers,
      bills,
      ledger,
      activeBill,
      summary,
      activeTab,
      settingsOpen,
      onboardingOpen,
      whatsappModal,
      disambiguateModal,
      startNewBill,
      cancelActiveBill,
      finalizeActiveBill,
      setRateItem,
      addStockItem,
      recordPayment,
      undoLast,
      saveCustomerPhone,
      updateShopProfile,
      loadDemo,
      resetAll,
      openWhatsAppBill,
      openWhatsAppReminder,
      executeBolBahiRpc,
      getCatalogSnapshot,
    ],
  )

  return <ShopContext.Provider value={value}>{children}</ShopContext.Provider>
}
