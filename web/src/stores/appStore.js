import { reactive } from 'vue'
import { api } from '../services/api'

export const store = reactive({
  user: null,
  language: localStorage.getItem('sahidaam_lang') || 'hi',
  largeText: localStorage.getItem('sahidaam_large_text') === '1',
  rates: [],
  samples: [],
  bills: [],
  toast: null,
  authReady: false,

  showToast(msg, ms = 2800) {
    this.toast = msg
    clearTimeout(this._toastTimer)
    this._toastTimer = setTimeout(() => {
      this.toast = null
    }, ms)
  },

  setLanguage(lang) {
    this.language = lang
    localStorage.setItem('sahidaam_lang', lang)
    if (this.user) {
      api.updateMe({ preferred_language: lang }).catch(() => {})
    }
  },

  toggleLargeText() {
    this.largeText = !this.largeText
    localStorage.setItem('sahidaam_large_text', this.largeText ? '1' : '0')
    document.documentElement.classList.toggle('large-text', this.largeText)
  },

  async saveSession(access_token, refresh_token, user) {
    localStorage.setItem('sahidaam_access_token', access_token)
    if (refresh_token) localStorage.setItem('sahidaam_refresh_token', refresh_token)
    this.user = user
    if (user?.preferred_language && !localStorage.getItem('sahidaam_lang')) {
      this.language = user.preferred_language
    }
  },

  logout() {
    localStorage.removeItem('sahidaam_access_token')
    localStorage.removeItem('sahidaam_refresh_token')
    this.user = null
    this.bills = []
  },

  async ensureSession() {
    const token = localStorage.getItem('sahidaam_access_token')
    if (token) {
      try {
        const res = await api.me()
        this.user = res.user
        return true
      } catch {
        this.logout()
      }
    }
    // Seamless demo session so first-time users can immediately scan/test sample bills
    const res = await api.demoLogin()
    await this.saveSession(res.access_token, res.refresh_token, res.user)
    return true
  },

  async loadPublicData() {
    try {
      const [ratesRes, samplesRes] = await Promise.all([api.latestPrices(), api.listSamples()])
      this.rates = ratesRes.rates || []
      this.samples = samplesRes.samples || []
      localStorage.setItem('sahidaam_cached_rates', JSON.stringify(this.rates))
    } catch {
      const cached = localStorage.getItem('sahidaam_cached_rates')
      if (cached) this.rates = JSON.parse(cached)
    }
  },

  async loadBills() {
    await this.ensureSession()
    const res = await api.listBills()
    this.bills = res.bills || []
  },

  async init() {
    document.documentElement.classList.toggle('large-text', this.largeText)
    await this.loadPublicData()
    await this.ensureSession().catch(() => {})
    this.authReady = true
  },
})
