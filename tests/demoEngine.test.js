// The offline demo follows the same rules as the live agent: yes, no, unclear, silence and stop.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { startDemo } from '../src/demo/demoEngine.js'

const script = JSON.parse(readFileSync(new URL('../src/demo/script.json', import.meta.url)))

function demo(options = {}) {
  const state = { patches: 0 }
  const played = []
  const timers = new Map()
  let nextTimer = 1
  let finish = null
  const call = startDemo({
    script,
    language: 'hinglish',
    onChange: (patch) => Object.assign(state, typeof patch === 'function' ? patch(state) : patch),
    voice: {
      play: (src) => new Promise((resolve) => {
        played.push(src.split('/').pop().replace('.mp3', ''))
        finish = resolve
      }),
      stop: () => {},
    },
    timers: {
      set: (fn, ms) => (timers.set(nextTimer, { fn, ms }), nextTimer++),
      clear: (id) => timers.delete(id),
    },
    ...options,
  })
  const settle = () => new Promise((r) => setImmediate(r))
  return {
    state,
    played,
    call,
    ids: () => (state.choices || []).map((c) => c.id),
    // finish the line that is playing
    async hear() {
      finish?.()
      await settle()
    },
    async choose(id) {
      call.choose(id)
      await settle()
    },
    async elapse(ms) {
      for (const [id, t] of [...timers]) {
        if (t.ms <= ms) {
          timers.delete(id)
          t.fn()
        }
      }
      await settle()
    },
  }
}

async function ready(options) {
  const d = demo(options)
  await d.hear()
  return d
}

const MENU = ['read_beti', 'read_bank', 'pay', 'note']

test('it announces demo mode and offers choices only after the line has played', async () => {
  const d = demo()
  assert.equal(d.state.demo, true)
  assert.deepEqual(d.played, ['intro'])
  assert.deepEqual(d.ids(), [])
  await d.choose('pay')
  assert.deepEqual(d.played, ['intro'])
  await d.hear()
  assert.deepEqual(d.ids(), MENU)
  assert.equal(d.state.status, 'waiting')
})

test('a fallback says why', async () => {
  const d = demo({ notice: 'Drishti did not answer.' })
  assert.deepEqual(d.played, ['intro_fallback'])
  assert.equal(d.state.notice, 'Drishti did not answer.')
})

test('the wake button gets the wake line first', async () => {
  const d = demo({ wake: true })
  assert.deepEqual(d.played, ['wake'])
})

test('read, reply and send', async () => {
  const d = await ready()
  await d.choose('read_beti')
  assert.equal(d.state.messages.contact, 'Beti')
  await d.hear()
  await d.choose('reply')
  await d.hear()
  assert.deepEqual(d.ids(), ['dictate'])
  await d.choose('dictate')
  assert.equal(d.state.messages.status, 'waiting')
  assert.deepEqual(d.ids(), [], 'no yes before the read-back has finished')
  await d.hear()
  await d.choose('yes')
  assert.equal(d.state.messages.status, 'sent')
  assert.equal(d.state.messages.thread.at(-1).from, 'you')
  assert.equal(d.played.at(-1), 'reply_sent')
})

test('the bank message is warned about', async () => {
  const d = await ready()
  await d.choose('read_bank')
  assert.equal(d.played.at(-1), 'message_bank')
  assert.match(script.languages.hinglish.lines.message_bank, /^Savdhaan/)
  assert.doesNotMatch(script.languages.hinglish.lines.message_bank, /http/)
})

async function atPayment() {
  const d = await ready()
  await d.choose('pay')
  await d.hear()
  return d
}

test('no cancels a payment', async () => {
  const d = await atPayment()
  await d.choose('no')
  assert.equal(d.state.payment.status, 'cancelled')
  assert.equal(d.state.pin ?? null, null)
})

test('an unclear answer is asked once more, then cancelled', async () => {
  const d = await atPayment()
  await d.choose('unclear')
  assert.equal(d.played.at(-1), 'again_payment')
  assert.equal(d.state.payment.status, 'waiting')
  await d.hear()
  await d.choose('unclear')
  assert.equal(d.state.payment.status, 'cancelled')
})

test('silence cancels', async () => {
  const d = await atPayment()
  await d.elapse(30_000)
  assert.equal(d.state.payment.status, 'cancelled')
  await d.choose('yes')
  assert.equal(d.state.pin ?? null, null)
})

for (const [answer, status] of [['submitted', 'success'], ['cancelled', 'cancelled'], ['4821', 'cancelled']]) {
  test(`the PIN screen answering "${answer}" ends as ${status}`, async () => {
    const d = await atPayment()
    await d.choose('yes')
    assert.equal(d.state.pin ?? null, null, 'the warning plays before the screen opens')
    await d.hear()
    assert.equal(d.state.pin.amount, 240)
    assert.deepEqual(d.ids(), [])
    d.state.pin.finish(answer)
    assert.equal(d.state.pin, null)
    assert.equal(d.state.payment.status, status)
  })
}

test('the PIN screen closes itself', async () => {
  const d = await atPayment()
  await d.choose('yes')
  await d.hear()
  await d.elapse(60_000)
  assert.equal(d.state.pin, null)
  assert.equal(d.state.payment.status, 'cancelled')
})

test('the banknote is announced as a sample', async () => {
  const d = await ready()
  await d.choose('note')
  assert.equal(d.played.at(-1), 'camera')
  await d.hear()
  assert.deepEqual(d.state.note, { status: 'identified', denomination: 500, sample: true })
  assert.equal(d.played.at(-1), 'note')
  assert.match(script.languages.en.lines.note, /not your note/)
})

for (const stage of ['intro', 'confirming', 'pin']) {
  test(`stop ends from ${stage} and nothing happens afterwards`, async () => {
    const d = stage === 'intro' ? demo() : await atPayment()
    if (stage === 'pin') {
      await d.choose('yes')
      await d.hear()
    }
    d.call.stop()
    assert.equal(d.state.status, 'idle')
    assert.equal(d.state.pin, null)
    assert.equal(d.state.payment, null)
    assert.deepEqual(d.state.choices, [])
    const before = d.played.length
    await d.hear()
    await d.choose('yes')
    await d.elapse(60_000)
    assert.equal(d.played.length, before)
  })
}

test('every line of every language has a recording', () => {
  for (const [language, { lines }] of Object.entries(script.languages)) {
    for (const key of Object.keys(lines)) {
      readFileSync(new URL(`../public/demo/audio/${language}/${key}.mp3`, import.meta.url))
    }
  }
})
