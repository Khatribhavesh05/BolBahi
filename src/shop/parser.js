// Hinglish & Indian Kirana deterministic number, quantity, unit, and currency parser.

export const HINDI_NUMBERS = {
  shunya: 0, zero: 0, sifar: 0,
  ek: 1, do: 2, teen: 3, chaar: 4, char: 4, paanch: 5, panch: 5,
  chhe: 6, che: 6, saat: 7, aath: 8, ath: 8, nau: 9, das: 10,
  gyarah: 11, barah: 12, terah: 13, chaudah: 14, pandrah: 15,
  solah: 16, satrah: 17, atharah: 18, unnis: 19, bees: 20,
  ikkis: 21, baais: 22, teis: 23, chaubis: 24, pachchis: 25,
  chhabbis: 26, sattais: 27, atthais: 28, untees: 29, tees: 30,
  ikattis: 31, battis: 32, taintis: 33, chauntis: 34, paintis: 35,
  chhattis: 36, saintis: 37, adhtis: 38, untalis: 39, chaalis: 40,
  iktalis: 41, bayalis: 42, tentalis: 43, chavalis: 44, paentalis: 45,
  chhiyalis: 46, saintalis: 47, adhtalis: 48, unchaas: 49, pachaas: 50,
  pachas: 50,
  sau: 100, hazaar: 1000, hazar: 1000, lakh: 100000,

  // Devanagari number words
  शून्य: 0, सिफ़र: 0,
  एक: 1, दो: 2, तीन: 3, चार: 4, पांच: 5, पाँच: 5,
  छह: 6, सात: 7, आठ: 8, नौ: 9, दस: 10,
  ग्यारह: 11, बारह: 12, तेरह: 13, चौदह: 14, पंद्रह: 15,
  सोलह: 16, सत्रह: 17, अठारह: 18, उन्नीस: 19, बीस: 20,
  इक्कीस: 21, बाईस: 22, तेईस: 23, चौबीस: 24, पच्चीस: 25,
  छब्बीस: 26, सत्ताईस: 27, अट्ठाईस: 28, उनतीस: 29, तीस: 30,
  इकत्तीस: 31, बत्तीस: 32, तैंतीस: 33, चौंतीस: 34, पैंतीस: 35,
  छत्तीस: 36, सैंतीस: 37, अड़तीस: 38, उनतालीस: 39, चालीस: 40,
  पचास: 50, साठ: 60, सत्तर: 70, अस्सी: 80, नब्बे: 90,
  सौ: 100, हज़ार: 1000, हजार: 1000, लाख: 100000,
}

export const DEVANAGARI_DIGITS = {
  '०': 0, '१': 1, '२': 2, '३': 3, '४': 4,
  '५': 5, '६': 6, '७': 7, '८': 8, '९': 9,
}

// Special fractional quantity words in Hinglish/Hindi
export const FRACTION_WORDS = {
  aadha: 0.5,
  adha: 0.5,
  paav: 0.25,
  pao: 0.25,
  pav: 0.25,
  sawa: 1.25,
  dedh: 1.5,
  paune: 0.75,
  dhai: 2.5,
  dhaye: 2.5,

  // Devanagari fractions
  आधा: 0.5,
  अधा: 0.5,
  पाव: 0.25,
  डेढ़: 1.5,
  ढाई: 2.5,
  सवा: 1.25,
  पौने: 0.75,
  पौना: 0.75,
}

/**
 * Normalises Devanagari numerals in a string to standard digits 0-9.
 */
export function normaliseDevanagariDigits(text) {
  if (!text) return ''
  return text.replace(/[०-९]/g, (ch) => DEVANAGARI_DIGITS[ch] ?? ch)
}

/**
 * Parses numeric text (e.g. "dedh sau", "dhai", "paune teen", "saade char", "2.5", "50", "डेढ़", "ढाई", "२ किलो")
 * into a float number.
 */
export function parseQuantity(raw) {
  if (raw === undefined || raw === null || raw === '') return null
  if (typeof raw === 'number') return raw > 0 ? raw : null

  let str = normaliseDevanagariDigits(String(raw).trim().toLowerCase())
  str = str.replace(/[,]/g, '')

  // 1. Direct standard float/integer
  const directNum = parseFloat(str)
  if (!isNaN(directNum) && str === String(directNum)) {
    return directNum
  }

  // 2. Fractions like "1/2", "1/4", "3/4"
  if (/^\d+\/\d+$/.test(str)) {
    const [num, den] = str.split('/').map(Number)
    return den ? num / den : null
  }

  // 3. Compounds with "sau" / "सौ"
  if (str.includes('sau') || str.includes('सौ')) {
    if (str === 'dedh sau' || str === 'डेढ़ सौ') return 150
    if (str === 'dhai sau' || str === 'dhaye sau' || str === 'ढाई सौ') return 250
    if (str === 'paune do sau' || str === 'पौने दो सौ') return 175
    if (str === 'sawa sau' || str === 'सवा सौ') return 125
    if (str === 'aadha sau' || str === 'adha sau' || str === 'आधा सौ') return 50
    if (str === 'ek sau' || str === 'एक सौ' || str === 'sau' || str === 'सौ') return 100

    const sauMatch = str.match(/^(?:([a-z0-9\u0900-\u097F]+)\s+)?(?:sau|सौ)(?:\s+(.+))?$/)
    if (sauMatch) {
      const multStr = sauMatch[1]
      const mult = multStr ? parseQuantity(multStr) ?? 1 : 1
      const restStr = sauMatch[2]
      const rest = restStr ? parseQuantity(restStr) ?? 0 : 0
      return mult * 100 + rest
    }
  }

  // 4. Compounds with "hazaar" / "hazar" / "हज़ार" / "हजार"
  if (str.includes('hazaar') || str.includes('hazar') || str.includes('हज़ार') || str.includes('हजार')) {
    if (str === 'dedh hazaar' || str === 'dedh hazar' || str === 'डेढ़ हज़ार' || str === 'डेढ़ हजार') return 1500
    if (str === 'dhai hazaar' || str === 'dhai hazar' || str === 'ढाई हज़ार' || str === 'ढाई हजार') return 2500
    const hzMatch = str.match(/^(?:([a-z0-9\s\u0900-\u097F]+)\s+)?(?:haza+r|हज़ा+र|हजा+र)(?:\s+(.+))?$/)
    if (hzMatch) {
      const multStr = hzMatch[1]?.trim()
      const mult = multStr ? parseQuantity(multStr) ?? 1 : 1
      const restStr = hzMatch[2]?.trim()
      const rest = restStr ? parseQuantity(restStr) ?? 0 : 0
      return mult * 1000 + rest
    }
  }

  // 5. "saade" / "sade" / "साढ़े" / "साडे" prefix: saade teen (3.5), saade char (4.5), साढ़े तीन (3.5)
  if (/^(?:saade|sade|साढ़े|साडे)\s+(.+)$/.test(str)) {
    const match = str.match(/^(?:saade|sade|साढ़े|साडे)\s+(.+)$/)
    const base = parseQuantity(match[1])
    return base !== null ? base + 0.5 : null
  }

  // 6. "sawa" / "सवा" compound: sawa do (2.25), sawa teen (3.25), सवा दो (2.25)
  if (/^(?:sawa|सवा)\s+(.+)$/.test(str)) {
    const match = str.match(/^(?:sawa|सवा)\s+(.+)$/)
    const base = parseQuantity(match[1])
    return base !== null ? base + 0.25 : 1.25
  }

  // 7. "paune" / "पौने" compound: paune do (1.75), paune teen (2.75), पौने दो (1.75)
  if (/^(?:paune|पौने)\s+(.+)$/.test(str)) {
    const match = str.match(/^(?:paune|पौने)\s+(.+)$/)
    const base = parseQuantity(match[1])
    return base !== null ? base - 0.25 : 0.75
  }

  // 8. Single fraction word (Latin or Devanagari)
  if (FRACTION_WORDS[str] !== undefined) {
    return FRACTION_WORDS[str]
  }

  // 9. Single Hindi number word (Latin or Devanagari)
  if (HINDI_NUMBERS[str] !== undefined) {
    return HINDI_NUMBERS[str]
  }

  // 10. Fallback float attempt from entire string
  const m = str.match(/^(\d+(?:\.\d+)?)$/)
  if (m) {
    return parseFloat(m[1])
  }

  return null
}

/**
 * Standard unit canonicalisation
 * 'kg', 'g', 'litre', 'ml', 'piece', 'packet', 'dozen'
 */
export function canonicalUnit(unitStr) {
  if (!unitStr) return 'piece'
  const u = String(unitStr).trim().toLowerCase()
  if (['kg', 'kilo', 'kilogram', 'किलो', 'किग्रा', 'केजी'].includes(u)) return 'kg'
  if (['g', 'gm', 'gram', 'grams', 'ग्राम', 'ग्रा', 'जीएम'].includes(u)) return 'g'
  if (['l', 'ltr', 'litre', 'liter', 'litres', 'लीटर', 'ली'].includes(u)) return 'litre'
  if (['ml', 'milli', 'millilitre', 'मिली', 'मिलीलीटर', 'एमएल'].includes(u)) return 'ml'
  if (['piece', 'pc', 'pcs', 'nag', 'पीस', 'नग'].includes(u)) return 'piece'
  if (['packet', 'pkt', 'pkts', 'packets', 'पैकेट', 'पैकेट्स'].includes(u)) return 'packet'
  if (['dozen', 'darjan', 'दर्जन'].includes(u)) return 'dozen'
  if (['dabba', 'box', 'dibba', 'डिब्बा'].includes(u)) return 'box'
  if (['bottle', 'botal', 'बोतल'].includes(u)) return 'bottle'
  return u
}

/**
 * Normalises a quantity/unit pair against the catalog rate unit.
 * E.g., if item is priced per 'kg', and user requests 250 'g',
 * the factor for price calculation is 0.25.
 */
export function unitFactor(itemUnit, rateUnit) {
  const uItem = canonicalUnit(itemUnit)
  const uRate = canonicalUnit(rateUnit)

  if (uItem === uRate) return 1

  // Grams to Kg
  if (uItem === 'g' && uRate === 'kg') return 0.001
  if (uItem === 'kg' && uRate === 'g') return 1000

  // ML to Litre
  if (uItem === 'ml' && uRate === 'litre') return 0.001
  if (uItem === 'litre' && uRate === 'ml') return 1000

  // Dozen to Piece
  if (uItem === 'dozen' && uRate === 'piece') return 12
  if (uItem === 'piece' && uRate === 'dozen') return 1 / 12

  // Default: assume 1:1 if units don't directly convert
  return 1
}

/**
 * Format currency with Indian digit grouping (e.g. ₹1,23,456 or ₹450)
 */
export function formatRupees(amount) {
  const num = Math.round(Number(amount) || 0)
  const isNeg = num < 0
  const abs = Math.abs(num).toString()

  if (abs.length <= 3) {
    return `${isNeg ? '-' : ''}₹${abs}`
  }

  const lastThree = abs.slice(-3)
  const remaining = abs.slice(0, -3)
  const formattedRemaining = remaining.replace(/\B(?=(\d{2})+(?!\d))/g, ',')
  return `${isNeg ? '-' : ''}₹${formattedRemaining},${lastThree}`
}

/**
 * Cleans user voice input to strip respectful honorifics like "ji", "bhai", "bhaiya"
 * and conversational address "Munim ji" so names and items match cleanly.
 */
export function cleanShopQuery(text) {
  if (!text) return ''
  let cleaned = String(text).trim()

  // Remove leading voice assistant addresses: "munim ji", "hey munim ji", "oye munim ji", "sun munim ji", "मुनीम जी"
  cleaned = cleaned.replace(/^(?:hey\s+|oye\s+|sun\s+|are\s+)?munim\s*ji\s*[,:]?\s*/i, '')
  cleaned = cleaned.replace(/^(?:munimji|मुनीम\s*जी|सुनो\s*मुनीम\s*जी|अरे\s*मुनीम\s*जी)\s*[,:]?\s*/i, '')

  return cleaned.trim()
}

// ============================================================================
// DEVANAGARI TO ROMAN HINGLISH TRANSLITERATION
// ============================================================================

const DEVANAGARI_WORD_MAP = {
  आटा: 'Aata',
  चीनी: 'Cheeni',
  शक्कर: 'Shakkar',
  दाल: 'Dal',
  'तूर दाल': 'Toor Dal',
  'अरहर दाल': 'Arhar Dal',
  अरहर: 'Arhar',
  'मूंग दाल': 'Moong Dal',
  चावल: 'Chawal',
  'बासमती चावल': 'Basmati Chawal',
  तेल: 'Tel',
  'सरसों तेल': 'Sarson Tel',
  'सरसों का तेल': 'Sarson Ka Tel',
  नमक: 'Namak',
  'चाय पत्ती': 'Chai Patti',
  चाय: 'Chai',
  दूध: 'Doodh',
  मक्खन: 'Makhan',
  बिस्कुट: 'Biscuit',
  सर्फ: 'Surf',
  साबुन: 'Sabun',
  हल्दी: 'Haldi',
  मिर्च: 'Mirch',
  धनिया: 'Dhaniya',
  किलो: 'kg',
  किग्रा: 'kg',
  ग्राम: 'g',
  लीटर: 'litre',
  पैकेट: 'packet',
  दर्जन: 'dozen',
  रुपये: 'rupaye',
  रुपया: 'rupaye',
  बिल: 'bill',
  खाता: 'khata',
  उधार: 'udhaar',
  जमा: 'jama',
  रमेश: 'Ramesh',
  सुरेश: 'Suresh',
  अनीता: 'Anita',
  मनोज: 'Manoj',
  शर्मा: 'Sharma',
  विकास: 'Vikas',
  पूजा: 'Pooja',
  राजू: 'Raju',
  मुनीम: 'Munim',
  जी: 'ji',
  हाँ: 'haan',
  नहीं: 'nahi',
  रुको: 'ruko',
  'दोबारा बोलो': 'dobara bolo',
  कैश: 'cash',
  यूपीआई: 'UPI',
}

const DEVA_VOWELS = {
  अ: 'a', आ: 'aa', इ: 'i', ई: 'ee', उ: 'u', ऊ: 'oo', ऋ: 'ri',
  ए: 'e', ऐ: 'ai', ओ: 'o', औ: 'au', अं: 'an', 'अः': 'ah',
}

const DEVA_MATRAS = {
  'ा': 'a', 'ि': 'i', 'ी': 'ee', 'ु': 'u', 'ू': 'oo', 'ृ': 'ri',
  'े': 'e', 'ै': 'ai', 'ो': 'o', 'ौ': 'au', 'ं': 'n', 'ँ': 'n', 'ः': 'h', '्': '',
}

const DEVA_CONSONANTS = {
  क: 'k', ख: 'kh', ग: 'g', घ: 'gh', ङ: 'ng',
  च: 'ch', छ: 'chh', ज: 'j', झ: 'jh', ञ: 'ny',
  ट: 't', ठ: 'th', ड: 'd', ढ: 'dh', ण: 'n',
  त: 't', थ: 'th', द: 'd', ध: 'dh', न: 'n',
  प: 'p', फ: 'ph', ब: 'b', भ: 'bh', म: 'm',
  य: 'y', र: 'r', ल: 'l', व: 'v', श: 'sh', ष: 'sh', स: 's', ह: 'h',
  ड़: 'd', ढ़: 'dh', फ़: 'f', ज़: 'z', क़: 'q', ख़: 'kh', ग़: 'gh',
}

/**
 * Transliterates Devanagari text into Roman Hinglish for uniform UI caption display.
 */
export function devanagariToHinglish(text) {
  if (!text) return ''
  let str = normaliseDevanagariDigits(String(text).trim())

  // Check known words first (longest first so compounds match before single words)
  const entries = Object.entries(DEVANAGARI_WORD_MAP).sort((a, b) => b[0].length - a[0].length)
  for (const [hindi, eng] of entries) {
    str = str.split(hindi).join(eng)
  }

  // Phonetic transliteration for remaining Devanagari characters
  let out = ''
  for (let i = 0; i < str.length; i++) {
    const ch = str[i]
    const next = str[i + 1]

    if (DEVA_VOWELS[ch]) {
      out += DEVA_VOWELS[ch]
    } else if (DEVA_CONSONANTS[ch]) {
      const c = DEVA_CONSONANTS[ch]
      if (next === '्') {
        out += c
        i++ // skip virama
      } else if (DEVA_MATRAS[next] !== undefined) {
        out += c + DEVA_MATRAS[next]
        i++
      } else if (next && DEVA_CONSONANTS[next]) {
        out += c + 'a'
      } else {
        out += c
      }
    } else if (DEVA_MATRAS[ch] !== undefined) {
      out += DEVA_MATRAS[ch]
    } else {
      out += ch
    }
  }

  return out.replace(/\s+/g, ' ').trim()
}

/**
 * Parses spoken item phrase into quantity, unit, and item name.
 * Handles both "2 kg aata" and "2 किलो आटा", "आधा किलो चीनी", etc.
 */
export function parseSpokenItem(text) {
  if (!text) return null
  const cleaned = cleanShopQuery(text)

  const tokens = cleaned.split(/\s+/).filter(Boolean)
  if (tokens.length === 0) return null

  let qty = null
  let unit = 'piece'
  let itemTokens = []

  // Check two-token quantities (e.g. "dedh sau", "साढ़े तीन", "सवा दो")
  if (tokens.length >= 2) {
    const twoWordQty = parseQuantity(`${tokens[0]} ${tokens[1]}`)
    if (twoWordQty !== null) {
      qty = twoWordQty
      if (tokens.length >= 3) {
        const u = canonicalUnit(tokens[2])
        if (['kg', 'g', 'litre', 'ml', 'piece', 'packet', 'dozen', 'box', 'bottle'].includes(u)) {
          unit = u
          itemTokens = tokens.slice(3)
        } else {
          itemTokens = tokens.slice(2)
        }
      } else {
        itemTokens = tokens.slice(2)
      }
    }
  }

  // Single-token quantity (e.g. "2", "aadha", "आधा")
  if (qty === null) {
    const singleQty = parseQuantity(tokens[0])
    if (singleQty !== null) {
      qty = singleQty
      if (tokens.length >= 2) {
        const u = canonicalUnit(tokens[1])
        if (['kg', 'g', 'litre', 'ml', 'piece', 'packet', 'dozen', 'box', 'bottle'].includes(u)) {
          unit = u
          itemTokens = tokens.slice(2)
        } else {
          itemTokens = tokens.slice(1)
        }
      } else {
        itemTokens = tokens.slice(1)
      }
    } else {
      itemTokens = tokens
    }
  }

  const rawItem = itemTokens.join(' ').trim()
  if (!rawItem && qty === null) return null

  return {
    qty: qty !== null ? qty : 1,
    unit,
    item: rawItem || cleaned,
  }
}


