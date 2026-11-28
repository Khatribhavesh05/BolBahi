import { useSession } from '../voice/useSession.js'

const STATUS = {
  waiting: 'Waiting for your yes or no',
  pin: 'Enter the demo PIN',
  success: 'Demo payment successful',
  cancelled: 'Cancelled. Nothing was paid.',
}

// The practice payment Drishti is talking about. She says all of it aloud.
export default function PaymentPanel() {
  const { payment } = useSession()
  if (!payment) return null
  return (
    <section aria-labelledby="payment-title" className="mt-6 rounded-lg border-2 border-text p-4">
      <h2 id="payment-title" className="text-3xl font-bold">
        Practice payment
      </h2>
      <p>No bank or UPI app is connected. No money moves.</p>
      <p className="mt-3 text-[2.5rem] font-bold">₹{payment.amount}</p>
      <p>To {payment.payee}</p>
      <p className="mt-3 font-bold">{STATUS[payment.status]}</p>
    </section>
  )
}
