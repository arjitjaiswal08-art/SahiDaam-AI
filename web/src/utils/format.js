export function formatINR(amount) {
  if (amount === null || amount === undefined || Number.isNaN(Number(amount))) return '—'
  const num = Number(amount)
  const formatted = new Intl.NumberFormat('en-IN', {
    minimumFractionDigits: Math.abs(num % 1) > 0.004 ? 2 : 0,
    maximumFractionDigits: 2,
  }).format(Math.abs(num))
  return num < 0 ? `-₹${formatted}` : `₹${formatted}`
}

export function formatIST(isoStr) {
  if (!isoStr) return '—'
  const dt = new Date(isoStr)
  return dt.toLocaleString('en-IN', {
    timeZone: 'Asia/Kolkata',
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  }) + ' IST'
}

export function speechLocaleFor(lang) {
  const map = {
    hi: 'hi-IN',
    en: 'en-IN',
    bho: 'hi-IN',
    mr: 'mr-IN',
    ta: 'ta-IN',
    te: 'te-IN',
    bn: 'bn-IN',
    gu: 'gu-IN',
    kn: 'kn-IN',
    ml: 'ml-IN',
    pa: 'pa-IN',
    or: 'or-IN',
  }
  return map[lang] || 'hi-IN'
}

export function speakText(text, lang = 'hi', onEnd) {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
    if (onEnd) onEnd()
    return false
  }
  window.speechSynthesis.cancel()
  const utter = new SpeechSynthesisUtterance(text)
  utter.lang = speechLocaleFor(lang)
  utter.rate = 0.94
  utter.onend = () => onEnd && onEnd()
  utter.onerror = () => onEnd && onEnd()
  window.speechSynthesis.speak(utter)
  return true
}

export function stopSpeaking() {
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel()
  }
}

export function isSpeechRecognitionSupported() {
  return typeof window !== 'undefined' && Boolean(window.SpeechRecognition || window.webkitSpeechRecognition)
}

export function startVoiceCapture(lang, onResult, onError, onEnd) {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SR) {
    onError && onError('Voice input is not supported in this browser.')
    return null
  }
  const recognition = new SR()
  recognition.lang = speechLocaleFor(lang)
  recognition.interimResults = false
  recognition.maxAlternatives = 1
  recognition.onresult = (event) => {
    const transcript = event.results?.[0]?.[0]?.transcript || ''
    onResult && onResult(transcript)
  }
  recognition.onerror = (err) => onError && onError(err.error || 'Voice error')
  recognition.onend = () => onEnd && onEnd()
  recognition.start()
  return recognition
}
