// BolBahi Browser-Only IndexedDB Database & Pure Business Logic Engine
import { canonicalUnit, unitFactor, devanagariToHinglish } from './parser.js'

const DB_NAME = 'bolbahi_db'
const DB_VERSION = 2
const STORES = ['shop', 'products', 'customers', 'bills', 'ledger']

export function openDB() {
  return new Promise((resolve, reject) => {
    if (typeof indexedDB === 'undefined') {
      return resolve(null) // in-memory or SSR fallback
    }
    const req = indexedDB.open(DB_NAME, DB_VERSION)
    req.onupgradeneeded = (e) => {
      const db = e.target.result
      if (!db.objectStoreNames.contains('shop')) db.createObjectStore('shop', { keyPath: 'id' })
      if (!db.objectStoreNames.contains('products')) db.createObjectStore('products', { keyPath: 'id' })
      if (!db.objectStoreNames.contains('customers')) db.createObjectStore('customers', { keyPath: 'id' })
      if (!db.objectStoreNames.contains('bills')) db.createObjectStore('bills', { keyPath: 'id' })
      if (!db.objectStoreNames.contains('ledger')) db.createObjectStore('ledger', { keyPath: 'id' })
    }
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}

export async function openShopDB() {
  const db = await openDB()
  return {
    raw: db,
    get: async (store, key) => (await getStore(store)).get(key),
    getAll: async (store) => (await getStore(store)).getAll(),
    put: async (store, val) => (await getStore(store, 'readwrite')).put(val),
    delete: async (store, key) => (await getStore(store, 'readwrite')).delete(key),
    clear: async (store) => (await getStore(store, 'readwrite')).clear(),
  }
}

// In-Memory store fallback for Node.js unit tests or environments without IndexedDB
export const memoryStore = {
  shop: new Map(),
  products: new Map(),
  customers: new Map(),
  bills: new Map(),
  ledger: new Map(),
  // Backwards compat aliases for legacy tests
  rates: new Map(),
  stock: new Map(),
}

export async function getStore(storeName, mode = 'readonly') {
  const db = await openDB()
  if (!db) {
    return {
      get: async (key) => memoryStore[storeName]?.get(key),
      getAll: async () => Array.from(memoryStore[storeName]?.values() || []),
      put: async (val) => memoryStore[storeName]?.set(val.key || val.id, val),
      delete: async (key) => memoryStore[storeName]?.delete(key),
      clear: async () => memoryStore[storeName]?.clear(),
    }
  }

  const tx = db.transaction(storeName, mode)
  const store = tx.objectStore(storeName)

  return {
    get: (key) =>
      new Promise((resolve, reject) => {
        const req = store.get(key)
        req.onsuccess = () => resolve(req.result)
        req.onerror = () => reject(req.error)
      }),
    getAll: () =>
      new Promise((resolve, reject) => {
        const req = store.getAll()
        req.onsuccess = () => resolve(req.result)
        req.onerror = () => reject(req.error)
      }),
    put: (val) =>
      new Promise((resolve, reject) => {
        const req = store.put(val)
        req.onsuccess = () => resolve(req.result)
        req.onerror = () => reject(req.error)
      }),
    delete: (key) =>
      new Promise((resolve, reject) => {
        const req = store.delete(key)
        req.onsuccess = () => resolve(req.result)
        req.onerror = () => reject(req.error)
      }),
    clear: () =>
      new Promise((resolve, reject) => {
        const req = store.clear()
        req.onsuccess = () => resolve(req.result)
        req.onerror = () => reject(req.error)
      }),
  }
}

// ============================================================================
// PURE BUSINESS LOGIC & ARITHMETIC FUNCTIONS (100% Deterministic)
// ============================================================================

/**
 * Computes line-item prices, unit conversions, and bill total.
 * @param {Array} items - [{ item, qty, unit, rate? }]
 * @param {Array} catalog - catalog from products or rates store
 * @returns { items: computedItems, total, totalCount }
 */
export function computeBill(items, catalog = []) {
  if (!Array.isArray(items)) return { items: [], total: 0, totalCount: 0 }

  let total = 0
  const computedItems = items.map((raw) => {
    const qty = Number(raw.qty) || 0
    const unit = canonicalUnit(raw.unit || 'piece')

    // Find rate from catalog if not explicitly provided
    let itemRate = Number(raw.rate)
    let rateUnit = unit
    let canonicalItemName = raw.item

    const match = fuzzyProduct(raw.item, catalog).match
    if (match) {
      canonicalItemName = match.name || match.item
      rateUnit = canonicalUnit(match.unit)
      if (!itemRate || isNaN(itemRate)) {
        itemRate = Number(match.price) || 0
      }
    } else if (!itemRate || isNaN(itemRate)) {
      itemRate = 0
    }

    const factor = unitFactor(unit, rateUnit)
    const effectiveQty = qty * factor
    const amount = Math.round(effectiveQty * itemRate)
    total += amount

    return {
      item: canonicalItemName,
      qty,
      unit,
      rate: itemRate,
      rateUnit,
      amount,
    }
  })

  return {
    items: computedItems,
    total,
    totalCount: computedItems.length,
  }
}

/**
 * Deterministically calculates quantity from rupee amount and catalog.
 * E.g., ₹50 of Cheeni (Sugar) at ₹40/kg -> 1.25 kg.
 */
export function computeItemByAmount(rupeeAmount, itemName, catalog = []) {
  const amount = Number(rupeeAmount) || 0
  if (amount <= 0) return null

  const match = fuzzyProduct(itemName, catalog).match
  if (!match || !match.price || match.price <= 0) return null

  const pricePerUnit = Number(match.price)
  const calculatedQty = amount / pricePerUnit
  const roundedQty = Math.round(calculatedQty * 1000) / 1000

  return {
    item: match.name || match.item,
    qty: roundedQty,
    unit: match.unit,
    rate: pricePerUnit,
    amount,
  }
}

/**
 * Applies a finalized bill:
 * 1. Decrements stock for each item in products (or legacy stockList).
 * 2. If 'udhaar', increments customer balance.
 * 3. Records entry in ledger.
 */
export function applyBillState({ bill, products = [], stockList = [], customer = null }) {
  // Support both products and legacy stockList
  const useProducts = products && products.length > 0
  const updatedProducts = (useProducts ? products : stockList).map((p) => ({ ...p }))
  const billItems = bill.items || []

  // Deduct stock
  for (const item of billItems) {
    const pItem = updatedProducts.find((p) => {
      const pName = (p.name || p.item || '').toLowerCase()
      const iName = (item.item || '').toLowerCase()
      return pName === iName || (p.id && (p.id === item.item || p.id === item.id))
    })
    if (pItem) {
      const factor = unitFactor(item.unit, pItem.unit)
      const currentStock = Number(pItem.stock ?? pItem.qty ?? 0)
      const newStock = Math.max(0, Math.round((currentStock - item.qty * factor) * 1000) / 1000)
      if ('stock' in pItem) pItem.stock = newStock
      if ('qty' in pItem) pItem.qty = newStock
    }
  }

  // Update customer balance if udhaar
  let updatedCustomer = customer ? { ...customer } : null
  if (bill.payment === 'udhaar' && updatedCustomer) {
    updatedCustomer.balance = (Number(updatedCustomer.balance) || 0) + (Number(bill.total) || 0)
  }

  const ledgerEntry = {
    id: `led_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`,
    ts: Date.now(),
    type: bill.payment === 'udhaar' ? 'udhaar' : 'sale',
    refId: bill.id,
    customerId: customer ? customer.id : null,
    amount: bill.total,
    undone: false,
  }

  return {
    updatedProducts,
    updatedStock: updatedProducts,
    updatedCustomer,
    ledgerEntry,
  }
}

/**
 * Applies payment received from customer:
 * Decrements balance and creates ledger entry.
 */
export function applyPaymentState({ customer, amount }) {
  const amt = Number(amount) || 0
  const updatedCustomer = {
    ...customer,
    balance: Math.max(0, (Number(customer.balance) || 0) - amt),
  }

  const ledgerEntry = {
    id: `led_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`,
    ts: Date.now(),
    type: 'payment',
    refId: customer.id,
    customerId: customer.id,
    amount: amt,
    undone: false,
  }

  return {
    updatedCustomer,
    ledgerEntry,
  }
}

/**
 * Undoes the last active ledger action.
 */
export function undoLastState({ ledger = [], bills = [], customers = [], products = [], stock = [] }) {
  const activeEntries = ledger.filter((e) => !e.undone).sort((a, b) => b.ts - a.ts)
  if (!activeEntries.length) return null

  const target = activeEntries[0]
  target.undone = true

  let description = ''
  const updatedCustomers = customers.map((c) => ({ ...c }))
  const useProducts = products && products.length > 0
  const updatedProducts = (useProducts ? products : stock).map((p) => ({ ...p }))
  const updatedBills = bills.map((b) => ({ ...b }))

  if (target.type === 'sale' || target.type === 'udhaar') {
    const bill = updatedBills.find((b) => b.id === target.refId)
    if (bill) {
      bill.cancelled = true
      // Reverse stock
      for (const item of bill.items || []) {
        const p = updatedProducts.find((p) => {
          const pName = (p.name || p.item || '').toLowerCase()
          return pName === (item.item || '').toLowerCase()
        })
        if (p) {
          const factor = unitFactor(item.unit, p.unit)
          const currentStock = Number(p.stock ?? p.qty ?? 0)
          const newStock = Math.round((currentStock + item.qty * factor) * 1000) / 1000
          if ('stock' in p) p.stock = newStock
          if ('qty' in p) p.qty = newStock
        }
      }
      // Reverse customer balance if udhaar
      if (target.type === 'udhaar' && target.customerId) {
        const c = updatedCustomers.find((cust) => cust.id === target.customerId)
        if (c) c.balance = Math.max(0, (c.balance || 0) - target.amount)
      }
      description = `Bill ${bill.no || ''} (₹${target.amount}) undo ho gaya.`
    }
  } else if (target.type === 'payment') {
    if (target.customerId) {
      const c = updatedCustomers.find((cust) => cust.id === target.customerId)
      if (c) c.balance = (c.balance || 0) + target.amount
      description = `₹${target.amount} ki payment entry undo ho gayi.`
    }
  } else if (target.type === 'stock_in') {
    const p = updatedProducts.find((p) => p.id === target.refId)
    if (p && target.qty) {
      const currentStock = Number(p.stock ?? p.qty ?? 0)
      const newStock = Math.max(0, currentStock - target.qty)
      if ('stock' in p) p.stock = newStock
      if ('qty' in p) p.qty = newStock
      description = `${p.name || p.item} ka stock add undo ho gaya.`
    }
  }

  return {
    targetLedgerId: target.id,
    description,
    updatedCustomers,
    updatedProducts,
    updatedStock: updatedProducts,
    updatedBills,
    updatedLedger: ledger,
  }
}

/**
 * Daily summary aggregator
 */
export function calculateDailySummary({ bills = [], ledger = [], products = [], stock = [], day = new Date() }) {
  const startOfDay = new Date(day)
  startOfDay.setHours(0, 0, 0, 0)
  const startTime = startOfDay.getTime()

  let totalSales = 0
  let cashSales = 0
  let upiSales = 0
  let udhaarGiven = 0
  let paymentsReceived = 0

  for (const b of bills) {
    if (b.ts >= startTime && !b.cancelled) {
      totalSales += b.total || 0
      if (b.payment === 'cash') cashSales += b.total || 0
      else if (b.payment === 'upi') upiSales += b.total || 0
      else if (b.payment === 'udhaar') udhaarGiven += b.total || 0
    }
  }

  for (const l of ledger) {
    if (l.ts >= startTime && !l.undone && l.type === 'payment') {
      paymentsReceived += l.amount || 0
    }
  }

  const items = products.length > 0 ? products : stock
  const lowStockItems = items.filter((p) => {
    const qty = Number(p.stock ?? p.qty ?? 0)
    const reorder = Number(p.reorderAt ?? 5)
    return qty <= reorder
  })

  return {
    date: startOfDay.toISOString().split('T')[0],
    totalSales,
    cashSales,
    upiSales,
    udhaarGiven,
    paymentsReceived,
    lowStockCount: lowStockItems.length,
    lowStockItems,
  }
}

// ============================================================================
// FUZZY MATCHING (Customer & Unified Product Catalog)
// ============================================================================

const HONORIFICS = /\b(?:ji|bhai|bhaiya|uncle|aunty|sir|madam|bhabhi|seth|sethji|dost)\b|(?:जी|भाई|भैया|अंकल|आंटी|सर|मैडम|भाभी|सेठ|सेठजी|दोस्त)\b/gi

export function cleanName(name) {
  if (!name) return ''
  return String(name)
    .replace(HONORIFICS, '')
    .replace(/[^\p{L}\p{N}\s]/gu, '')
    .replace(/\s+/g, ' ')
    .trim()
    .toLowerCase()
}

/**
 * Fuzzy matches customer query against customer list.
 * Strips honorifics, handles partial matches, checks aliases.
 * If multiple match, returns candidates to trigger clarification.
 */
export function fuzzyCustomer(query, customerList = []) {
  if (!query || !customerList.length) return { match: null, candidates: [], unknown: true }

  const q = cleanName(query)
  if (!q) return { match: null, candidates: [], unknown: true }

  // 1. Exact cleaned match
  const exact = customerList.filter((c) => {
    const cName = cleanName(c.name)
    return cName === q || (c.aliases && c.aliases.some((a) => cleanName(a) === q))
  })
  if (exact.length === 1) return { match: exact[0], customer: exact[0], candidates: [] }
  if (exact.length > 1) return { match: null, candidates: exact, ambiguous: true }

  // 2. Starts with / word boundary match
  const wordMatches = customerList.filter((c) => {
    const cName = cleanName(c.name)
    const words = cName.split(/\s+/)
    return words.some((w) => w === q || w.startsWith(q) || q.startsWith(w))
  })
  if (wordMatches.length === 1) return { match: wordMatches[0], customer: wordMatches[0], candidates: [] }
  if (wordMatches.length > 1) return { match: null, candidates: wordMatches, ambiguous: true }

  // 3. Substring match
  const partial = customerList.filter((c) => cleanName(c.name).includes(q) || q.includes(cleanName(c.name)))
  if (partial.length === 1) return { match: partial[0], customer: partial[0], candidates: [] }
  if (partial.length > 1) return { match: null, candidates: partial, ambiguous: true }

  return { match: null, candidates: [], unknown: true }
}

/**
 * Multi-tier deterministic matcher for products:
 * Tier 1: Exact alias / display name match
 * Tier 2: Normalised Roman match (via cleanName and transliteration)
 * Tier 3: Word boundary / token containment
 * Tier 4: High-confidence token set / substring match
 *
 * If match confidence is low or ambiguous, returns candidates.
 */
export function fuzzyProduct(query, productList = []) {
  if (!query || !productList.length) return { match: null, candidates: [], unknown: true }

  const rawQuery = String(query).trim()
  const qClean = cleanName(rawQuery)
  if (!qClean) return { match: null, candidates: [], unknown: true }

  const qTranslit = cleanName(devanagariToHinglish(rawQuery))

  // Helper to extract clean names & transliterations for each product
  const catalog = productList.map((p) => {
    const name = p.name || p.item || ''
    const aliases = Array.isArray(p.aliases) ? p.aliases : []
    const terms = [name, ...aliases]
    const cleaned = terms.map(cleanName).filter(Boolean)
    const transliterated = terms.map((t) => cleanName(devanagariToHinglish(t))).filter(Boolean)
    return {
      product: p,
      name,
      cleaned: Array.from(new Set(cleaned)),
      allTranslit: Array.from(new Set([...cleaned, ...transliterated])),
    }
  })

  // Tier 1: Exact alias / name match
  const tier1 = catalog.filter((c) => c.cleaned.includes(qClean))
  if (tier1.length === 1) return { match: tier1[0].product, candidates: [] }
  if (tier1.length > 1) return { match: null, candidates: tier1.map((c) => c.product), ambiguous: true }

  // Tier 2: Normalised Roman match (against transliterated query)
  const tier2 = catalog.filter((c) => c.allTranslit.includes(qTranslit) || c.allTranslit.includes(qClean))
  if (tier2.length === 1) return { match: tier2[0].product, candidates: [] }
  if (tier2.length > 1) return { match: null, candidates: tier2.map((c) => c.product), ambiguous: true }

  // Tier 3: Word boundary / exact token containment
  const qTokens = (qTranslit || qClean).split(/\s+/).filter(Boolean)
  const tier3 = catalog.filter((c) => {
    return c.allTranslit.some((term) => {
      const termTokens = term.split(/\s+/).filter(Boolean)
      const allQInTerm = qTokens.every((qt) => termTokens.includes(qt))
      const allTermInQ = termTokens.every((tt) => qTokens.includes(tt))
      return allQInTerm || allTermInQ
    })
  })
  if (tier3.length === 1) return { match: tier3[0].product, candidates: [] }
  if (tier3.length > 1) return { match: null, candidates: tier3.map((c) => c.product), ambiguous: true }

  // Tier 4: Prefix / word-start match (e.g. "cheen" -> "cheeni")
  const tier4 = catalog.filter((c) => {
    return c.allTranslit.some((term) => {
      const termTokens = term.split(/\s+/).filter(Boolean)
      return qTokens.every((qt) => termTokens.some((tt) => tt.startsWith(qt) || qt.startsWith(tt)))
    })
  })
  if (tier4.length === 1) return { match: tier4[0].product, candidates: [] }
  if (tier4.length > 1) return { match: null, candidates: tier4.map((c) => c.product), ambiguous: true }

  return { match: null, candidates: [], unknown: true }
}

/**
 * Backward compatibility alias for fuzzyProduct.
 */
export function fuzzyItem(query, rateList = []) {
  const res = fuzzyProduct(query, rateList)
  if (res.match) {
    return {
      match: {
        ...res.match,
        item: res.match.name || res.match.item,
      },
      candidates: res.candidates.map((c) => ({ ...c, item: c.name || c.item })),
      ambiguous: res.ambiguous,
      unknown: res.unknown,
    }
  }
  return {
    match: null,
    candidates: res.candidates.map((c) => ({ ...c, item: c.name || c.item })),
    ambiguous: res.ambiguous,
    unknown: res.unknown,
  }
}

// ============================================================================
// DEMO SEED DATA ("Sharma Kirana")
// Unified products catalog (15 products with Roman display names and Devanagari aliases)
// ============================================================================

export const DEMO_PRODUCTS = [
  {
    id: 'p1',
    name: 'Aata',
    aliases: ['aata', 'atta', 'gehun ka aata', 'wheat flour', 'आटा', 'गेहूं का आटा', 'गेहू का आटा'],
    unit: 'kg',
    price: 40,
    stock: 85,
    reorderAt: 20,
  },
  {
    id: 'p2',
    name: 'Cheeni',
    aliases: ['cheeni', 'sugar', 'chini', 'shakkar', 'चीनी', 'शक्कर', 'शकर'],
    unit: 'kg',
    price: 42,
    stock: 40,
    reorderAt: 15,
  },
  {
    id: 'p3',
    name: 'Toor Dal',
    aliases: ['toor dal', 'arhar dal', 'arhar', 'tuvar dal', 'toor', 'तूर दाल', 'अरहर दाल', 'अरहर', 'तुवर दाल', 'तूर'],
    unit: 'kg',
    price: 160,
    stock: 25,
    reorderAt: 10,
  },
  {
    id: 'p4',
    name: 'Moong Dal',
    aliases: ['moong dal', 'mung dal', 'peeli dal', 'moong', 'मूंग दाल', 'पीली दाल', 'मूंग'],
    unit: 'kg',
    price: 120,
    stock: 18,
    reorderAt: 8,
  },
  {
    id: 'p5',
    name: 'Basmati Rice',
    aliases: ['basmati rice', 'chawal', 'rice', 'basmati chawal', 'चावल', 'बासमती चावल'],
    unit: 'kg',
    price: 80,
    stock: 50,
    reorderAt: 15,
  },
  {
    id: 'p6',
    name: 'Mustard Oil',
    aliases: ['mustard oil', 'sarson tel', 'sarson ka tel', 'oil', 'tel', 'सरसों तेल', 'सरसों का तेल', 'तेल'],
    unit: 'litre',
    price: 145,
    stock: 12,
    reorderAt: 5,
  },
  {
    id: 'p7',
    name: 'Sunflower Oil',
    aliases: ['sunflower oil', 'fortune oil', 'meetha tel', 'सनफ्लावर तेल', 'मीठा तेल'],
    unit: 'litre',
    price: 130,
    stock: 8,
    reorderAt: 5,
  },
  {
    id: 'p8',
    name: 'Tata Salt',
    aliases: ['tata salt', 'namak', 'salt', 'tata namak', 'नमक', 'टाटा नमक', 'टाटा साल्ट'],
    unit: 'packet',
    price: 28,
    stock: 35,
    reorderAt: 10,
  },
  {
    id: 'p9',
    name: 'Red Label Tea',
    aliases: ['red label tea', 'chai patti', 'chai', 'tea', 'चाय पत्ती', 'चाय', 'चायपत्ती', 'रेड लेबल'],
    unit: 'packet',
    price: 130,
    stock: 14,
    reorderAt: 5,
  },
  {
    id: 'p10',
    name: 'Maggi Noodles',
    aliases: ['maggi noodles', 'maggi', 'noodles', 'मैगी', 'नूडल्स'],
    unit: 'packet',
    price: 14,
    stock: 48,
    reorderAt: 12,
  },
  {
    id: 'p11',
    name: 'Parle-G',
    aliases: ['parle-g', 'parle g', 'parle g biscuit', 'biscuit', 'पारले जी', 'पारले जी बिस्कुट', 'बिस्कुट'],
    unit: 'packet',
    price: 10,
    stock: 60,
    reorderAt: 15,
  },
  {
    id: 'p12',
    name: 'Amul Butter 100g',
    aliases: ['amul butter 100g', 'amul butter', 'butter', 'makhan', 'मक्खन', 'अमूल बटर', 'बटर'],
    unit: 'piece',
    price: 58,
    stock: 4,
    reorderAt: 8,
  },
  {
    id: 'p13',
    name: 'Dettol Soap',
    aliases: ['dettol soap', 'dettol sabun', 'soap', 'sabun', 'साबुन', 'डेटॉल साबुन', 'डेटॉल'],
    unit: 'piece',
    price: 45,
    stock: 20,
    reorderAt: 6,
  },
  {
    id: 'p14',
    name: 'Surf Excel 1kg',
    aliases: ['surf excel 1kg', 'surf excel', 'surf', 'detergent', 'washing powder', 'सर्फ', 'डिटर्जेंट', 'सर्फ एक्सेल'],
    unit: 'kg',
    price: 140,
    stock: 3,
    reorderAt: 5,
  },
  {
    id: 'p15',
    name: 'Haldi Powder 100g',
    aliases: ['haldi powder 100g', 'haldi', 'turmeric', 'haldi powder', 'हल्दी', 'हल्दी पाउडर'],
    unit: 'packet',
    price: 35,
    stock: 15,
    reorderAt: 5,
  },
]

// Backward-compatible exports for legacy code
export const DEMO_RATES = DEMO_PRODUCTS.map((p) => ({
  id: p.id,
  item: p.name,
  aliases: p.aliases,
  unit: p.unit,
  price: p.price,
}))

export const DEMO_STOCK = DEMO_PRODUCTS.map((p) => ({
  id: p.id,
  item: p.name,
  qty: p.stock,
  unit: p.unit,
  reorderAt: p.reorderAt,
}))

export const DEMO_CUSTOMERS = [
  { id: 'c1', name: 'Ramesh Kumar', aliases: ['ramesh', 'ramesh ji', 'ramesh kumar', 'रमेश', 'रमेश कुमार', 'रमेश जी'], phone: '9876543210', balance: 640 },
  { id: 'c2', name: 'Suresh Sharma', aliases: ['suresh', 'sureshji', 'suresh sharma', 'sharma', 'सुरेश', 'सुरेश शर्मा', 'सुरेश जी'], phone: '9812345678', balance: 1250 },
  { id: 'c3', name: 'Anita Bhabhi', aliases: ['anita', 'anita ji', 'anita bhabhi', 'अनीता', 'अनीता भाभी', 'अनीता जी'], phone: '9988776655', balance: 420 },
  { id: 'c4', name: 'Manoj Gupta', aliases: ['manoj', 'gupta', 'guptaji', 'manoj gupta', 'मनोज', 'मनोज गुप्ता', 'गुप्ता जी'], phone: '', balance: 850 },
  { id: 'c5', name: 'Sharma ji (Teacher)', aliases: ['master ji', 'teacher', 'sharma teacher', 'sharma ji', 'sharma', 'शर्मा जी', 'मास्टर जी', 'शर्मा जी टीचर'], phone: '9822334455', balance: 2100 },
  { id: 'c6', name: 'Vikas Yadav', aliases: ['vikas', 'yadav', 'yadav ji', 'vikas yadav', 'विकास', 'विकास यादव', 'यादव जी'], phone: '9765432109', balance: 0 },
  { id: 'c7', name: 'Pooja Aunty', aliases: ['pooja', 'pooja ji', 'pooja aunty', 'पूजा', 'पूजा आंटी', 'पूजा जी'], phone: '', balance: 310 },
  { id: 'c8', name: 'Raju Chaiwala', aliases: ['raju', 'chaiwala', 'raju chaiwala', 'राजू', 'चायवाला', 'राजू चायवाला'], phone: '', balance: 150 },
]

// Warm palette pairs for customer avatars
export const WARM_AVATAR_PALETTES = [
  { bg: '#FCEBB6', text: '#8A5D00' }, // Haldi warm gold
  { bg: '#FADBD4', text: '#9E2A12' }, // Terracotta / Mirch soft
  { bg: '#FDE4C8', text: '#8C4800' }, // Saffron apricot
  { bg: '#E2E8D8', text: '#2D5A27' }, // Sage / paisa
  { bg: '#F5DEB3', text: '#684512' }, // Warm wheat / cinnamon
  { bg: '#EADBC8', text: '#5D4037' }, // Warm roasted earthenware
  { bg: '#EED9C4', text: '#6A2E12' }, // Rust ochre
  { bg: '#FFF0D4', text: '#945200' }, // Deep amber
]

export function getCustomerAvatarColor(name = '') {
  let hash = 0
  const str = String(name || 'G')
  for (let i = 0; i < str.length; i++) {
    hash = (hash << 5) - hash + str.charCodeAt(i)
    hash |= 0
  }
  const idx = Math.abs(hash) % WARM_AVATAR_PALETTES.length
  return WARM_AVATAR_PALETTES[idx]
}

/**
 * Migrates legacy rates and stock stores into products store on load.
 * Purges corrupted pure Devanagari records and fixes wrong units.
 */
export async function migrateCatalog(db) {
  if (!db) return []
  try {
    const productsStore = await getStore('products', 'readwrite')
    let currentProducts = await productsStore.getAll()

    // 1. Purge corrupted entries (e.g. pure Devanagari duplicate items like "आटा")
    let hasCorrupted = false
    for (const p of currentProducts) {
      if (/^[\u0900-\u097F\s]+$/.test(p.name)) {
        await productsStore.delete(p.id)
        hasCorrupted = true
      }
    }
    if (hasCorrupted) {
      currentProducts = await productsStore.getAll()
    }

    // 2. If products store has entries, return them
    if (currentProducts.length > 0) {
      return currentProducts
    }

    // 3. Migrate from legacy rates and stock if available
    const ratesStore = await getStore('rates', 'readonly').catch(() => null)
    const stockStore = await getStore('stock', 'readonly').catch(() => null)
    const legacyRates = ratesStore ? await ratesStore.getAll() : []
    const legacyStock = stockStore ? await stockStore.getAll() : []

    if (legacyRates.length > 0 || legacyStock.length > 0) {
      const mergedMap = new Map()

      for (const r of legacyRates) {
        if (/^[\u0900-\u097F\s]+$/.test(r.item)) continue
        const id = r.id ? (r.id.startsWith('p') ? r.id : `p_${r.id}`) : `p_${mergedMap.size + 1}`
        mergedMap.set(r.item.toLowerCase(), {
          id,
          name: r.item,
          aliases: r.aliases || [r.item],
          unit: canonicalUnit(r.unit || 'piece'),
          price: Number(r.price) || 0,
          stock: 0,
          reorderAt: 5,
        })
      }

      for (const s of legacyStock) {
        if (/^[\u0900-\u097F\s]+$/.test(s.item)) continue
        const key = s.item.toLowerCase()
        if (mergedMap.has(key)) {
          const p = mergedMap.get(key)
          p.stock = Number(s.qty) || 0
          if (s.reorderAt) p.reorderAt = Number(s.reorderAt)
        } else {
          mergedMap.set(key, {
            id: s.id ? (s.id.startsWith('p') ? s.id : `p_${s.id}`) : `p_${mergedMap.size + 1}`,
            name: s.item,
            aliases: [s.item],
            unit: canonicalUnit(s.unit || 'piece'),
            price: 0,
            stock: Number(s.qty) || 0,
            reorderAt: Number(s.reorderAt) || 5,
          })
        }
      }

      const migrated = Array.from(mergedMap.values())
      for (const p of migrated) {
        await productsStore.put(p)
      }
      return migrated
    }
  } catch (err) {
    console.warn('migrateCatalog error:', err)
  }
  return []
}

/**
 * Idempotent demo shop seed: restores / merges the ~15 products and 8 customers,
 * purging any corrupted voice duplicates.
 */
export async function seedDemoShop(force = true) {
  const shopStore = await getStore('shop', 'readwrite')
  const prodStore = await getStore('products', 'readwrite')
  const custStore = await getStore('customers', 'readwrite')
  const billsStore = await getStore('bills', 'readwrite')
  const ledgerStore = await getStore('ledger', 'readwrite')

  // Backwards compat stores
  const ratesStore = await getStore('rates', 'readwrite').catch(() => null)
  const stockStore = await getStore('stock', 'readwrite').catch(() => null)

  if (force) {
    await prodStore.clear()
    await custStore.clear()
    await billsStore.clear()
    await ledgerStore.clear()
    if (ratesStore) await ratesStore.clear()
    if (stockStore) await stockStore.clear()
  }

  await shopStore.put({ key: 'profile', name: 'Sharma Kirana', owner: 'Ramesh Sharma', language: 'hinglish' })

  // Seed / Merge products idempotently
  const existingProducts = await prodStore.getAll()
  const prodMap = new Map(existingProducts.map((p) => [cleanName(p.name), p]))

  for (const demoP of DEMO_PRODUCTS) {
    const key = cleanName(demoP.name)
    const existing = prodMap.get(key)
    const merged = existing
      ? {
          ...existing,
          aliases: Array.from(new Set([...(demoP.aliases || []), ...(existing.aliases || [])])),
          unit: demoP.unit, // ensure correct unit (Tata Salt = packet)
          price: existing.price > 0 ? existing.price : demoP.price,
          stock: existing.stock > 0 ? existing.stock : demoP.stock,
          reorderAt: demoP.reorderAt,
        }
      : { ...demoP }

    await prodStore.put(merged)
    if (ratesStore) await ratesStore.put({ id: merged.id, item: merged.name, unit: merged.unit, price: merged.price, aliases: merged.aliases })
    if (stockStore) await stockStore.put({ id: merged.id, item: merged.name, qty: merged.stock, unit: merged.unit, reorderAt: merged.reorderAt })
  }

  // Purge any corrupted Devanagari duplicate items in products
  for (const p of existingProducts) {
    if (/^[\u0900-\u097F\s]+$/.test(p.name)) {
      await prodStore.delete(p.id)
    }
  }

  // Seed / Merge customers idempotently
  const existingCusts = await custStore.getAll()
  const custMap = new Map(existingCusts.map((c) => [cleanName(c.name), c]))

  for (const demoC of DEMO_CUSTOMERS) {
    const key = cleanName(demoC.name)
    const existing = custMap.get(key)
    const merged = existing
      ? {
          ...existing,
          aliases: Array.from(new Set([...(demoC.aliases || []), ...(existing.aliases || [])])),
          phone: existing.phone || demoC.phone,
          balance: existing.balance !== undefined ? existing.balance : demoC.balance,
        }
      : { ...demoC }

    await custStore.put(merged)
  }

  // Seed sample past bills if bills store is empty
  const currentBills = await billsStore.getAll()
  if (currentBills.length === 0) {
    const now = Date.now()
    const sampleBills = [
      {
        id: 'b1',
        no: 'B-1001',
        ts: now - 3600000 * 3,
        customerId: 'c1',
        customerName: 'Ramesh Kumar',
        items: [
          { item: 'Aata', qty: 5, unit: 'kg', rate: 40, amount: 200 },
          { item: 'Cheeni', qty: 2, unit: 'kg', rate: 42, amount: 84 },
        ],
        total: 284,
        payment: 'cash',
      },
      {
        id: 'b2',
        no: 'B-1002',
        ts: now - 3600000 * 2,
        customerId: 'c2',
        customerName: 'Suresh Sharma',
        items: [
          { item: 'Mustard Oil', qty: 2, unit: 'litre', rate: 145, amount: 290 },
          { item: 'Toor Dal', qty: 1, unit: 'kg', rate: 160, amount: 160 },
        ],
        total: 450,
        payment: 'udhaar',
      },
      {
        id: 'b3',
        no: 'B-1003',
        ts: now - 3600000 * 1,
        customerId: null,
        customerName: 'Walk-in',
        items: [
          { item: 'Red Label Tea', qty: 1, unit: 'packet', rate: 130, amount: 130 },
          { item: 'Parle-G', qty: 2, unit: 'packet', rate: 10, amount: 20 },
        ],
        total: 150,
        payment: 'upi',
      },
    ]

    for (const b of sampleBills) {
      await billsStore.put(b)
      await ledgerStore.put({
        id: `led_${b.id}`,
        ts: b.ts,
        type: b.payment === 'udhaar' ? 'udhaar' : 'sale',
        refId: b.id,
        customerId: b.customerId,
        amount: b.total,
        undone: false,
      })
    }
  }

  return true
}

export async function resetAllData() {
  for (const storeName of STORES) {
    const s = await getStore(storeName, 'readwrite')
    await s.clear()
  }
}

