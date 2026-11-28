// Demo mode: the same screens and rules as a live call, scripted, in the browser, with recorded
// audio. No network, microphone or camera. The user's turns are buttons ("choices"), offered only
// when Drishti has finished speaking, so a yes can never come before the whole read-back.
const ANSWER_TIMEOUT_MS = 30_000
const PIN_TIMEOUT_MS = 60_000

const MENU = ['read_beti', 'read_bank', 'pay', 'note']
const ANSWERS = ['yes', 'no', 'unclear']

const EMPTY = { choices: [], messages: null, payment: null, pin: null, note: null, notice: null }

const realTimers = { set: (fn, ms) => setTimeout(fn, ms), clear: (id) => clearTimeout(id) }

/**
 * `voice.play(url)` resolves when the line has finished; `voice.stop()` silences it.
 * Returns {stop, choose, enableAudio} like a live call, plus choose().
 */
export function startDemo({ script, language, onChange, voice, notice = null, wake = false, timers = realTimers }) {
  const { lines, labels, replyText } = script.languages[language] || script.languages.hinglish
  const code = script.languages[language] ? language : 'hinglish'
  let over = false
  let turn = 0 // a newer line makes the end of an older one count for nothing
  let timer = null
  let offered = []
  let unclear = 0
  let pending = null // 'reply' or 'payment' while a yes or no is awaited

  const wait = (fn, ms) => {
    timers.clear(timer)
    timer = timers.set(fn, ms)
  }

  const offer = (ids) => {
    offered = ids
    onChange({ choices: ids.map((id) => ({ id, label: labels[id] })) })
  }

  const say = (key, then = () => offer(MENU)) => {
    const mine = ++turn
    timers.clear(timer)
    offer([])
    onChange((state) => ({
      status: 'speaking',
      captions: [...(state.captions || []), { id: `demo-${mine}`, from: 'drishti', text: lines[key] }].slice(-20),
    }))
    voice.play(`/demo/audio/${code}/${key}.mp3`).then(() => {
      if (over || mine !== turn) return
      onChange({ status: 'waiting' })
      then()
    })
  }

  const showMessages = (contact, extra = {}) => {
    const thread = [...script.threads[contact]]
    if (extra.status === 'sent') thread.push({ from: 'you', text: replyText })
    onChange({ messages: { contact, thread, draft: '', status: '', ...extra }, payment: null, note: null })
  }

  const showPayment = (status) =>
    onChange({ payment: { payee: script.payee, amount: script.amount, status }, messages: null, note: null })

  const cancel = () => {
    if (pending === 'payment') showPayment('cancelled')
    else showMessages('Beti', { status: 'cancelled' })
    pending = null
    say('cancelled')
  }

  const askAnswer = (key) =>
    say(key, () => {
      offer(ANSWERS)
      wait(cancel, ANSWER_TIMEOUT_MS)
    })

  const openPin = () => {
    const finish = (result) => {
      if (over) return
      timers.clear(timer)
      onChange({ pin: null })
      const paid = result === 'submitted'
      showPayment(paid ? 'success' : 'cancelled')
      say(paid ? 'payment_ok' : 'cancelled')
    }
    onChange({ pin: { payee: script.payee, amount: script.amount, finish } })
    wait(() => finish('cancelled'), PIN_TIMEOUT_MS)
  }

  const actions = {
    read_beti: () => {
      showMessages('Beti')
      say('message_beti', () => offer(['reply', ...MENU]))
    },
    read_bank: () => {
      showMessages('Bank Alert')
      say('message_bank')
    },
    reply: () => {
      showMessages('Beti')
      say('ask_reply', () => {
        offer(['dictate'])
        pending = 'reply'
        wait(cancel, ANSWER_TIMEOUT_MS)
      })
    },
    dictate: () => {
      pending = 'reply'
      unclear = 0
      showMessages('Beti', { draft: replyText, status: 'waiting' })
      askAnswer('confirm_reply')
    },
    pay: () => {
      pending = 'payment'
      unclear = 0
      showPayment('waiting')
      askAnswer('confirm_payment')
    },
    yes: () => {
      if (pending === 'payment') {
        pending = null
        showPayment('pin')
        say('pin_prompt', openPin)
      } else {
        pending = null
        showMessages('Beti', { status: 'sent' })
        say('reply_sent')
      }
    },
    no: cancel,
    unclear: () => {
      unclear += 1
      if (unclear > 1) return cancel()
      askAnswer(pending === 'payment' ? 'again_payment' : 'again_reply')
    },
    note: () => {
      onChange({ messages: null, payment: null, note: null })
      say('camera', () => {
        onChange({ note: { status: 'identified', denomination: script.note, sample: true } })
        say('note')
      })
    },
  }

  onChange({ ...EMPTY, status: 'speaking', error: null, offerDemo: false, demo: true, captions: [], notice })
  say(wake ? 'wake' : notice ? 'intro_fallback' : 'intro')

  return {
    stop() {
      if (over) return
      over = true
      timers.clear(timer)
      voice.stop()
      onChange({ ...EMPTY, status: 'idle', demo: false })
    },
    choose(id) {
      if (over || !offered.includes(id)) return
      timers.clear(timer)
      onChange((state) => ({
        captions: [...(state.captions || []), { id: `you-${turn}-${id}`, from: 'user', text: labels[id] }].slice(-20),
      }))
      actions[id]()
    },
    enableAudio: () => {},
  }
}
