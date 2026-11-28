// One audio element for the whole app, so that a line can play after an automatic fallback: the
// browser allows it because the element was started by the user's own Start press (unlock).
const SILENCE = 'data:audio/wav;base64,UklGRiYAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YQIAAAAAAA=='
const LINE_LIMIT_MS = 30_000

const element = typeof Audio === 'undefined' ? null : new Audio()
const cache = new Map() // url -> object URL, so a line plays even with the network gone
let release = null

export function unlock() {
  if (!element || release) return
  element.src = SILENCE
  element.play().catch(() => {})
}

async function load(url) {
  if (!cache.has(url)) {
    const response = await fetch(url)
    if (!response.ok) throw new Error(`audio ${response.status}`)
    cache.set(url, URL.createObjectURL(await response.blob()))
  }
  return cache.get(url)
}

/** Fetch every demo line while the network is there. */
export function preload(script) {
  for (const [language, { lines }] of Object.entries(script.languages)) {
    for (const key of Object.keys(lines)) load(`/demo/audio/${language}/${key}.mp3`).catch(() => {})
  }
}

export const voice = {
  // Resolves when the line ends. If it cannot be played, it resolves after time to read it.
  play(url) {
    this.stop()
    return new Promise((resolve) => {
      let timer = null
      const done = () => {
        if (release === done) release = null
        clearTimeout(timer)
        resolve()
      }
      release = done
      const unplayable = (error) => {
        console.warn('Demo audio could not be played:', error?.name || error)
        if (release === done) timer = setTimeout(done, 4_000)
      }
      timer = setTimeout(done, LINE_LIMIT_MS)
      load(url)
        .then((source) => {
          if (release !== done) return
          element.src = source
          element.onended = done
          element.onerror = () => {
            clearTimeout(timer)
            unplayable('media error')
          }
          return element.play()
        })
        .catch((error) => {
          clearTimeout(timer)
          unplayable(error)
        })
    })
  },
  stop() {
    const pending = release
    release = null
    element?.pause()
    if (element) element.onended = element.onerror = null
    // The engine ignores the end of a line it no longer waits for.
    pending?.()
  },
}
