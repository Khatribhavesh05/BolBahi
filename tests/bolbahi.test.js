import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  applyBillState,
  applyPaymentState,
  calculateDailySummary,
  cleanName,
  computeBill,
  computeItemByAmount,
  DEMO_CUSTOMERS,
  DEMO_RATES,
  fuzzyCustomer,
  fuzzyItem,
  undoLastState,
} from '../src/shop/db.js'
import {
  canonicalUnit,
  cleanShopQuery,
  formatRupees,
  parseQuantity,
  unitFactor,
} from '../src/shop/parser.js'

test('parseQuantity handles fractions, Hindi compounds, and Devanagari digits', () => {
  assert.equal(parseQuantity('aadha'), 0.5)
  assert.equal(parseQuantity('adha'), 0.5)
  assert.equal(parseQuantity('paav'), 0.25)
  assert.equal(parseQuantity('dedh'), 1.5)
  assert.equal(parseQuantity('dhai'), 2.5)
  assert.equal(parseQuantity('sawa'), 1.25)
  assert.equal(parseQuantity('paune'), 0.75)
  assert.equal(parseQuantity('saade teen'), 3.5)
  assert.equal(parseQuantity('sade char'), 4.5)
  assert.equal(parseQuantity('paune do'), 1.75)
  assert.equal(parseQuantity('sawa teen'), 3.25)

  // Hindi numbers in words
  assert.equal(parseQuantity('ek'), 1)
  assert.equal(parseQuantity('do'), 2)
  assert.equal(parseQuantity('tees'), 30)
  assert.equal(parseQuantity('pachaas'), 50)
  assert.equal(parseQuantity('do sau pachaas'), 250)
  assert.equal(parseQuantity('dedh sau'), 150)
  assert.equal(parseQuantity('dhai sau'), 250)
  assert.equal(parseQuantity('ek hazaar do sau'), 1200)

  // Devanagari digits
  assert.equal(parseQuantity('५०'), 50)
  assert.equal(parseQuantity('२.५'), 2.5)
  assert.equal(parseQuantity('१२५'), 125)
})

test('canonicalUnit and unitFactor handle grams to kg and ml to litre conversion', () => {
  assert.equal(canonicalUnit('kilo'), 'kg')
  assert.equal(canonicalUnit('ग्राम'), 'g')
  assert.equal(canonicalUnit('लीटर'), 'litre')
  assert.equal(canonicalUnit('nag'), 'piece')

  assert.equal(unitFactor('g', 'kg'), 0.001)
  assert.equal(unitFactor('kg', 'kg'), 1)
  assert.equal(unitFactor('ml', 'litre'), 0.001)
  assert.equal(unitFactor('dozen', 'piece'), 12)
})

test('formatRupees formats numbers with Indian digit grouping', () => {
  assert.equal(formatRupees(0), '₹0')
  assert.equal(formatRupees(450), '₹450')
  assert.equal(formatRupees(1240), '₹1,240')
  assert.equal(formatRupees(4820), '₹4,820')
  assert.equal(formatRupees(123456), '₹1,23,456')
})

test('cleanShopQuery strips conversational addresses and honorifics', () => {
  assert.equal(cleanShopQuery('Munim ji, Ramesh ka bill banao'), 'Ramesh ka bill banao')
  assert.equal(cleanShopQuery('Hey Munim ji, 2 kg cheeni'), '2 kg cheeni')
  assert.equal(cleanName('Ramesh ji Sharma'), 'ramesh sharma')
  assert.equal(cleanName('Anita Bhabhi'), 'anita')
  assert.equal(cleanName('Sharma ji Seth'), 'sharma')
})

test('computeBill calculates line amounts and handles rate-per-unit conversion', () => {
  const items = [
    { item: 'Aata', qty: 2, unit: 'kg' }, // Rate 40/kg -> 80
    { item: 'Cheeni', qty: 500, unit: 'g' }, // Rate 42/kg -> 21
    { item: 'Tata Salt', qty: 1, unit: 'packet' }, // Rate 28/pkt -> 28
  ]
  const result = computeBill(items, DEMO_RATES)
  assert.equal(result.items[0].amount, 80)
  assert.equal(result.items[1].amount, 21) // 500g at ₹42/kg = ₹21
  assert.equal(result.items[2].amount, 28)
  assert.equal(result.total, 129)
  assert.equal(result.totalCount, 3)
})

test('computeItemByAmount deterministically computes weight from rupee amount', () => {
  // Sugar is ₹42/kg. ₹84 ki cheeni -> 2 kg
  const r1 = computeItemByAmount(84, 'cheeni', DEMO_RATES)
  assert.ok(r1)
  assert.equal(r1.qty, 2)
  assert.equal(r1.unit, 'kg')
  assert.equal(r1.amount, 84)

  // Aata is ₹40/kg. ₹50 ka aata -> 1.25 kg
  const r2 = computeItemByAmount(50, 'aata', DEMO_RATES)
  assert.ok(r2)
  assert.equal(r2.qty, 1.25)
  assert.equal(r2.unit, 'kg')
})

test('fuzzyCustomer resolves unique customer or returns disambiguation candidates', () => {
  // Unique match with honorific
  const res1 = fuzzyCustomer('Ramesh ji', DEMO_CUSTOMERS)
  assert.ok(res1.match)
  assert.equal(res1.match.name, 'Ramesh Kumar')

  // Ambiguous customer when multiple match "Sharma" (Suresh Sharma & Sharma ji)
  const res2 = fuzzyCustomer('Sharma', DEMO_CUSTOMERS)
  assert.equal(res2.match, null)
  assert.ok(res2.ambiguous)
  assert.equal(res2.candidates.length, 2)

  // Unknown customer
  const res3 = fuzzyCustomer('Donald Trump', DEMO_CUSTOMERS)
  assert.equal(res3.match, null)
  assert.ok(res3.unknown)
})

test('fuzzyItem resolves catalog item or returns candidates for ambiguous terms', () => {
  // Unique match
  const res1 = fuzzyItem('cheeni', DEMO_RATES)
  assert.ok(res1.match)
  assert.equal(res1.match.item, 'Cheeni')

  // Ambiguous term: "dal" matches Toor Dal and Moong Dal
  const res2 = fuzzyItem('dal', DEMO_RATES)
  assert.equal(res2.match, null)
  assert.ok(res2.ambiguous)
  assert.equal(res2.candidates.length, 2)
  assert.ok(res2.candidates.some((c) => c.item === 'Toor Dal'))
  assert.ok(res2.candidates.some((c) => c.item === 'Moong Dal'))
})

test('applyBillState decrements stock and updates customer balance on udhaar', () => {
  const customer = { id: 'c1', name: 'Ramesh', balance: 100 }
  const stock = [
    { item: 'Aata', qty: 10, unit: 'kg' },
    { item: 'Cheeni', qty: 5, unit: 'kg' },
  ]
  const bill = {
    id: 'b99',
    total: 200,
    payment: 'udhaar',
    items: [{ item: 'Aata', qty: 2, unit: 'kg' }],
  }

  const result = applyBillState({ bill, stockList: stock, customer })
  assert.equal(result.updatedCustomer.balance, 300) // 100 + 200
  assert.equal(result.updatedStock[0].qty, 8) // 10 - 2
  assert.equal(result.ledgerEntry.type, 'udhaar')
  assert.equal(result.ledgerEntry.amount, 200)
})

test('applyPaymentState decrements balance and records ledger payment', () => {
  const customer = { id: 'c1', name: 'Ramesh', balance: 500 }
  const result = applyPaymentState({ customer, amount: 200 })
  assert.equal(result.updatedCustomer.balance, 300)
  assert.equal(result.ledgerEntry.type, 'payment')
  assert.equal(result.ledgerEntry.amount, 200)
})

test('undoLastState rolls back the last transaction', () => {
  const customers = [{ id: 'c1', name: 'Ramesh', balance: 300 }]
  const stock = [{ item: 'Aata', qty: 8, unit: 'kg' }]
  const bills = [{ id: 'b99', no: 'B-101', total: 200, payment: 'udhaar', items: [{ item: 'Aata', qty: 2, unit: 'kg' }] }]
  const ledger = [{ id: 'led1', ts: Date.now(), type: 'udhaar', refId: 'b99', customerId: 'c1', amount: 200, undone: false }]

  const result = undoLastState({ ledger, bills, customers, stock })
  assert.ok(result)
  assert.equal(result.updatedCustomers[0].balance, 100) // 300 - 200
  assert.equal(result.updatedStock[0].qty, 10) // 8 + 2
  assert.equal(result.updatedBills[0].cancelled, true)
  assert.ok(result.description.includes('undo'))
})

test('calculateDailySummary aggregates sales, udhaar, and low-stock count', () => {
  const now = Date.now()
  const bills = [
    { ts: now, total: 300, payment: 'cash', cancelled: false },
    { ts: now, total: 200, payment: 'upi', cancelled: false },
    { ts: now, total: 500, payment: 'udhaar', cancelled: false },
  ]
  const ledger = [
    { ts: now, type: 'payment', amount: 150, undone: false },
  ]
  const stock = [
    { item: 'Aata', qty: 5, reorderAt: 10 }, // low stock
    { item: 'Cheeni', qty: 20, reorderAt: 10 },
  ]

  const summary = calculateDailySummary({ bills, ledger, stock, day: new Date() })
  assert.equal(summary.totalSales, 1000)
  assert.equal(summary.cashSales, 300)
  assert.equal(summary.upiSales, 200)
  assert.equal(summary.udhaarGiven, 500)
  assert.equal(summary.paymentsReceived, 150)
  assert.equal(summary.lowStockCount, 1)
})

test('billDelivery formats bill messages, masks phone numbers, and builds polite reminders', async () => {
  const { maskPhone, formatBillMessage, formatReminderMessage, sendBill } = await import('../src/shop/billDelivery.js')

  assert.equal(maskPhone('9876543221'), '98xxxxxx21')
  assert.equal(maskPhone('+919876543221'), '91xxxxxx21')

  const bill = {
    id: 'bill_1',
    customerName: 'Ramesh ji',
    ts: Date.now(),
    items: [
      { item: 'Aata', qty: 2, unit: 'kg', amount: 80 },
      { item: 'Cheeni', qty: 1, unit: 'kg', amount: 45 },
    ],
    total: 125,
  }
  const customer = { name: 'Ramesh ji', phone: '9876543221', balance: 350 }

  const text = formatBillMessage(bill, customer, 'Sharma Kirana')
  assert.ok(text.includes('Sharma Kirana'))
  assert.ok(text.includes('Aata 2 kg   ₹80'))
  assert.ok(text.includes('Total ₹125'))
  assert.ok(text.includes('Udhaar baaki: ₹350'))

  const reminder = formatReminderMessage(customer, 'Sharma Kirana')
  assert.ok(reminder.includes('Ramesh ji'))
  assert.ok(reminder.includes('₹350'))

  const sent = sendBill(bill, customer, 'Sharma Kirana')
  assert.equal(sent.maskedPhone, '98xxxxxx21')
  assert.equal(sent.type, 'bill')
})

test('script-agnostic: "2 किलो आटा" and "2 kg aata" produce the same bill line', async () => {
  const { parseSpokenItem, devanagariToHinglish } = await import('../src/shop/parser.js')

  // 1. Spoken item phrase parsing
  const parsedDevanagari = parseSpokenItem('2 किलो आटा')
  const parsedHinglish = parseSpokenItem('2 kg aata')

  assert.equal(parsedDevanagari.qty, 2)
  assert.equal(parsedDevanagari.unit, 'kg')
  assert.equal(parsedHinglish.qty, 2)
  assert.equal(parsedHinglish.unit, 'kg')

  // 2. Both produce the identical computed bill line
  const lineDevanagari = computeBill([{ item: parsedDevanagari.item, qty: parsedDevanagari.qty, unit: parsedDevanagari.unit }], DEMO_RATES).items[0]
  const lineHinglish = computeBill([{ item: parsedHinglish.item, qty: parsedHinglish.qty, unit: parsedHinglish.unit }], DEMO_RATES).items[0]

  assert.deepEqual(lineDevanagari, lineHinglish)
  assert.equal(lineDevanagari.item, 'Aata')
  assert.equal(lineDevanagari.qty, 2)
  assert.equal(lineDevanagari.unit, 'kg')
  assert.equal(lineDevanagari.rate, 40)
  assert.equal(lineDevanagari.amount, 80)

  // 3. Transliteration of Devanagari voice captions to Roman Hinglish
  const caption = devanagariToHinglish('रमेश का बिल 2 किलो आटा')
  assert.ok(caption.includes('Ramesh'))
  assert.ok(caption.includes('aata') || caption.includes('Aata'))
})

test('unified catalog DEMO_PRODUCTS preserves correct units and has no pure-Devanagari names', async () => {
  const { DEMO_PRODUCTS, fuzzyProduct } = await import('../src/shop/db.js')

  // Exactly 15 demo products
  assert.equal(DEMO_PRODUCTS.length, 15)

  // Tata Salt unit MUST be packet (never corrupted to kg)
  const salt = DEMO_PRODUCTS.find((p) => p.name === 'Tata Salt')
  assert.ok(salt)
  assert.equal(salt.unit, 'packet')
  assert.equal(salt.price, 28)

  // All product names must be Roman English (no pure Devanagari display names)
  for (const p of DEMO_PRODUCTS) {
    const isPureDevanagari = /^[\u0900-\u097F\s]+$/.test(p.name)
    assert.equal(isPureDevanagari, false, `Product name ${p.name} should be Roman display name`)
  }

  // Devanagari queries resolve cleanly to Roman products
  const aataMatch = fuzzyProduct('आटा', DEMO_PRODUCTS)
  assert.ok(aataMatch.match)
  assert.equal(aataMatch.match.name, 'Aata')

  const saltMatch = fuzzyProduct('टाटा नमक', DEMO_PRODUCTS)
  assert.ok(saltMatch.match)
  assert.equal(saltMatch.match.name, 'Tata Salt')
  assert.equal(saltMatch.match.unit, 'packet')

  const cheeniMatch = fuzzyProduct('चीनी', DEMO_PRODUCTS)
  assert.ok(cheeniMatch.match)
  assert.equal(cheeniMatch.match.name, 'Cheeni')
})


