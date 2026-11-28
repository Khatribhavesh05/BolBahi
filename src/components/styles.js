// Shared looks, so every button and card is built the same way.
const BUTTON =
  'flex min-h-16 w-full cursor-pointer items-center justify-center gap-3 rounded-control border-2 px-5 py-3 text-center text-lg font-bold active:translate-y-0.5'

export const PRIMARY = `${BUTTON} border-primary-line bg-primary text-on-primary`
export const SECONDARY = `${BUTTON} border-line bg-surface text-ink`
export const DANGER = `${BUTTON} border-danger-line bg-danger text-on-danger`
export const CARD = 'rounded-card border-2 border-line bg-surface p-5 shadow-card'
export const H2 = 'text-title font-extrabold'
