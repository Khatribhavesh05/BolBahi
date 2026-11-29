// The languages BolBahi speaks. The screen itself is written in Hinglish, Hindi and English; for
// the others the buttons stay in English.
export const LANGUAGES = [
  { value: 'hinglish', label: 'Hinglish', tag: 'hi-Latn' },
  { value: 'hi', label: 'हिन्दी (Hindi)', tag: 'hi' },
  { value: 'en', label: 'English', tag: 'en' },
  { value: 'bn', label: 'বাংলা (Bengali)', tag: 'bn' },
  { value: 'ta', label: 'தமிழ் (Tamil)', tag: 'ta' },
  { value: 'te', label: 'తెలుగు (Telugu)', tag: 'te' },
  { value: 'mr', label: 'मराठी (Marathi)', tag: 'mr' },
  { value: 'gu', label: 'ગુજરાતી (Gujarati)', tag: 'gu' },
  { value: 'kn', label: 'ಕನ್ನಡ (Kannada)', tag: 'kn' },
  { value: 'ml', label: 'മലയാളം (Malayalam)', tag: 'ml' },
  { value: 'pa', label: 'ਪੰਜਾਬੀ (Punjabi)', tag: 'pa' },
  { value: 'od', label: 'ଓଡ଼ିଆ (Odia)', tag: 'or' },
]

const SCRIPTS = [
  ['hi', /[ऀ-ॿ]/],
  ['bn', /[ঀ-৿]/],
  ['pa', /[਀-੿]/],
  ['gu', /[઀-૿]/],
  ['or', /[଀-୿]/],
  ['ta', /[஀-௿]/],
  ['te', /[ఀ-౿]/],
  ['kn', /[ಀ-೿]/],
  ['ml', /[ഀ-ൿ]/],
]

// The lang attribute for text that came from a document or from speech.
export const langOf = (text) => SCRIPTS.find(([, script]) => script.test(text))?.[0] ?? 'en'
