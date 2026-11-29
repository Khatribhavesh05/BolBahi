// BolBahi Mock WhatsApp Delivery Service
// Simulates WhatsApp message delivery with Web Audio sound effects and tick progression.
// Note: To integrate with real WhatsApp Cloud API, replace sendBill/sendReminder payload dispatch with:
// https://developers.facebook.com/docs/whatsapp/cloud-api/messages

import { formatRupees } from './parser.js'

/**
 * Generates a clean, pleasant notification "ding" chime using Web Audio API.
 * No external audio files needed.
 */
export function playDingSound() {
  try {
    const AudioContext = window.AudioContext || window.webkitAudioContext
    if (!AudioContext) return
    const ctx = new AudioContext()

    // First tone (E6)
    const osc1 = ctx.createOscillator()
    const gain1 = ctx.createGain()
    osc1.type = 'sine'
    osc1.frequency.setValueAtTime(1318.51, ctx.currentTime) // E6
    gain1.gain.setValueAtTime(0.001, ctx.currentTime)
    gain1.gain.exponentialRampToValueAtTime(0.25, ctx.currentTime + 0.03)
    gain1.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.35)
    osc1.connect(gain1)
    gain1.connect(ctx.destination)
    osc1.start(ctx.currentTime)
    osc1.stop(ctx.currentTime + 0.35)

    // Harmonizing second tone (B6)
    const osc2 = ctx.createOscillator()
    const gain2 = ctx.createGain()
    osc2.type = 'sine'
    osc2.frequency.setValueAtTime(1975.53, ctx.currentTime + 0.08) // B6
    gain2.gain.setValueAtTime(0.001, ctx.currentTime + 0.08)
    gain2.gain.exponentialRampToValueAtTime(0.3, ctx.currentTime + 0.12)
    gain2.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.6)
    osc2.connect(gain2)
    gain2.connect(ctx.destination)
    osc2.start(ctx.currentTime + 0.08)
    osc2.stop(ctx.currentTime + 0.6)
  } catch (err) {
    console.warn('Web Audio playback failed or blocked:', err)
  }
}

/**
 * Masks a 10-digit phone number: 9876543221 -> 98xxxxxx21
 */
export function maskPhone(phone) {
  if (!phone) return ''
  const digits = String(phone).replace(/\D/g, '')
  if (digits.length < 10) return phone
  return `${digits.slice(0, 2)}xxxxxx${digits.slice(-2)}`
}

/**
 * Formats standard BolBahi bill text for WhatsApp.
 */
export function formatBillMessage(bill, customer, shopName = 'Sharma Kirana') {
  const custName = customer?.name || bill?.customerName || 'Grahak'
  const dateStr = bill?.ts
    ? new Date(bill.ts).toLocaleDateString('en-IN', {
        day: 'numeric',
        month: 'short',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      })
    : new Date().toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })

  const lines = [
    `🧾 *${shopName}* (via BolBahi)`,
    `${custName}, ${dateStr}`,
    '--------------------------------',
  ]

  if (Array.isArray(bill?.items)) {
    for (const item of bill.items) {
      lines.push(`${item.item} ${item.qty} ${item.unit}   ${formatRupees(item.amount)}`)
    }
  }

  lines.push('--------------------------------')
  lines.push(`*Total ${formatRupees(bill?.total || 0)}*`)

  const balance = customer?.balance || 0
  if (balance > 0) {
    lines.push(`Udhaar baaki: ${formatRupees(balance)}`)
  }

  lines.push('Dhanyavaad! 🙏')
  return lines.join('\n')
}

/**
 * Formats polite Hindi udhaar reminder message.
 */
export function formatReminderMessage(customer, shopName = 'Sharma Kirana') {
  const custName = customer?.name || 'Grahak ji'
  const balance = formatRupees(customer?.balance || 0)

  return [
    `🙏 Namaste *${custName}*,`,
    `*${shopName}* (via BolBahi) se namaskar.`,
    '',
    `Aapka pichhla hisaab ${balance} baaki hai.`,
    'Kripya suvidhanusar bhuqtaan kar dein.',
    '',
    'Dhanyavaad! 🙏',
  ].join('\n')
}

/**
 * Initiates simulated bill sending.
 * Returns delivery simulation state object.
 */
export function sendBill(bill, customer, shopName = 'Sharma Kirana') {
  const text = formatBillMessage(bill, customer, shopName)
  const phone = customer?.phone || bill?.phone || '9876543221'
  return {
    id: `msg_${Date.now()}`,
    type: 'bill',
    billId: bill?.id,
    customerName: customer?.name || bill?.customerName || 'Grahak',
    phone,
    maskedPhone: maskPhone(phone),
    text,
    status: 'sent', // moves to delivered -> read
    sentAt: Date.now(),
  }
}

/**
 * Initiates simulated payment reminder sending.
 */
export function sendReminder(customer, shopName = 'Sharma Kirana') {
  const text = formatReminderMessage(customer, shopName)
  const phone = customer?.phone || '9876543221'
  return {
    id: `msg_remind_${Date.now()}`,
    type: 'reminder',
    customerName: customer.name,
    phone,
    maskedPhone: maskPhone(phone),
    text,
    status: 'sent',
    sentAt: Date.now(),
  }
}
