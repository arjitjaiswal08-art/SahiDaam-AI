const API_BASE = '/api/v1'

function getToken() {
  return localStorage.getItem('sahidaam_access_token')
}

function getGeminiKey() {
  return localStorage.getItem('sahidaam_gemini_key') || ''
}

async function request(path, options = {}, _retried = false) {
  const headers = { ...(options.headers || {}) }
  const token = getToken()
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }
  const geminiKey = getGeminiKey()
  if (geminiKey) {
    headers['X-Gemini-Key'] = geminiKey
  }
  if (!(options.body instanceof FormData) && options.body && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json'
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  })

  // Handle serverless cold-start / expired session seamlessly for demo users
  if (res.status === 401 && !_retried && !path.startsWith('/auth/')) {
    try {
      const demoRes = await fetch(`${API_BASE}/auth/demo`, { method: 'POST' })
      if (demoRes.ok) {
        const demoData = await demoRes.json()
        if (demoData.access_token) {
          localStorage.setItem('sahidaam_access_token', demoData.access_token)
          if (demoData.refresh_token) localStorage.setItem('sahidaam_refresh_token', demoData.refresh_token)
          return request(path, options, true)
        }
      }
    } catch {
      // fall through to normal error handling
    }
  }

  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const msg = data?.error?.message || `Request failed (${res.status})`
    const err = new Error(msg)
    err.status = res.status
    err.code = data?.error?.code
    throw err
  }
  return data
}

export const api = {
  health: () => request('/health'),

  // Auth
  sendOtp: (phone_number) => request('/auth/send-otp', { method: 'POST', body: JSON.stringify({ phone_number }) }),
  verifyOtp: (payload) => request('/auth/verify-otp', { method: 'POST', body: JSON.stringify(payload) }),
  demoLogin: () => request('/auth/demo', { method: 'POST' }),
  me: () => request('/users/me'),
  updateMe: (payload) => request('/users/me', { method: 'PATCH', body: JSON.stringify(payload) }),

  // Prices
  latestPrices: (params = {}) => {
    const clean = Object.fromEntries(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== ''))
    const qs = new URLSearchParams(clean).toString()
    return request(`/prices/latest${qs ? '?' + qs : ''}`)
  },
  priceHistory: (product, purity, days = 7, state = '', city = '') => {
    const qs = new URLSearchParams({
      product,
      purity,
      days: String(days),
      ...(state ? { state } : {}),
      ...(city ? { city } : {}),
    }).toString()
    return request(`/prices/history?${qs}`)
  },
  priceLocations: () => request('/prices/locations'),
  priceDirectory: (q = '') => request(`/prices/directory${q ? '?q=' + encodeURIComponent(q) : ''}`),
  priceSources: () => request('/prices/sources'),
  comparePrice: (params) => request(`/prices/compare?${new URLSearchParams(params).toString()}`),

  // Bills
  listSamples: () => request('/bills/samples'),
  createSample: (sample_id, auto_analyze = false, language = 'hi') =>
    request('/bills/sample', { method: 'POST', body: JSON.stringify({ sample_id, auto_analyze, language }) }),
  uploadBill: (file) => {
    const form = new FormData()
    if (file) form.append('file', file)
    return request('/bills/upload', { method: 'POST', body: form })
  },
  listBills: () => request('/bills'),
  getBill: (id) => request(`/bills/${id}`),
  updateBillItems: (id, payload) => request(`/bills/${id}/items`, { method: 'PATCH', body: JSON.stringify(payload) }),
  analyzeBill: (id, language = 'hi') => request(`/bills/${id}/analyze`, { method: 'POST', body: JSON.stringify({ language }) }),
  deleteBill: (id) => request(`/bills/${id}`, { method: 'DELETE' }),
  billFileUrl: async (id) => {
    const token = getToken()
    const res = await fetch(`${API_BASE}/bills/${id}/file`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
    if (!res.ok) return null
    const blob = await res.blob()
    return URL.createObjectURL(blob)
  },

  // AI
  explainBill: (bill_id, language) => request('/ai/explain', { method: 'POST', body: JSON.stringify({ bill_id, language }) }),
  chat: (payload) => request('/ai/chat', { method: 'POST', body: JSON.stringify(payload) }),
  getConversations: (bill_id) => request(`/ai/conversations${bill_id ? '?bill_id=' + bill_id : ''}`),

  // Admin
  adminOverview: () => request('/admin/overview'),
  toggleSource: (id, is_active) => request(`/admin/sources/${id}`, { method: 'PATCH', body: JSON.stringify({ is_active }) }),

  // Generate Bill / Invoices
  getMerchant: () => request('/invoices/merchant'),
  createInvoice: (payload) => request('/invoices', { method: 'POST', body: JSON.stringify(payload) }),
  listInvoices: () => request('/invoices'),
  getInvoice: (id) => request(`/invoices/${id}`),
  shareInvoice: (id, payload) => request(`/invoices/${id}/share`, { method: 'POST', body: JSON.stringify(payload) }),
  updateInvoicePayment: (id, payload) => request(`/invoices/${id}/payment`, { method: 'PATCH', body: JSON.stringify(payload) }),
  deleteInvoice: (id) => request(`/invoices/${id}`, { method: 'DELETE' }),
  publicVerifyInvoice: (token) => request(`/invoices/public/${token}`),
  fetchInvoicePdfBlob: async (id, shareToken = null) => {
    if (shareToken) {
      const pubRes = await fetch(`${API_BASE}/invoices/public/${encodeURIComponent(shareToken)}/pdf`)
      if (pubRes.ok) return pubRes.blob()
    }
    const token = getToken()
    const res = await fetch(`${API_BASE}/invoices/${id}/pdf`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
    if (!res.ok) throw new Error('Unable to download PDF')
    return res.blob()
  },
}

const LOCAL_INVOICES_KEY = 'sahidaam_saved_invoices_v1'

export function saveLocalInvoiceRecord(invoice, share) {
  if (!invoice || !invoice.id) return
  try {
    const existing = getLocalInvoiceRecords()
    const record = {
      ...invoice,
      latest_share: share || invoice.latest_share || null,
    }
    const filtered = existing.filter((i) => i.id !== invoice.id)
    filtered.unshift(record)
    localStorage.setItem(LOCAL_INVOICES_KEY, JSON.stringify(filtered.slice(0, 50)))
  } catch {
    // ignore storage quota errors
  }
}

export function getLocalInvoiceRecords() {
  try {
    const raw = localStorage.getItem(LOCAL_INVOICES_KEY)
    return raw ? JSON.parse(raw) : []
  } catch {
    return []
  }
}

export function removeLocalInvoiceRecord(id) {
  try {
    const filtered = getLocalInvoiceRecords().filter((i) => i.id !== id)
    localStorage.setItem(LOCAL_INVOICES_KEY, JSON.stringify(filtered))
  } catch {
    // ignore
  }
}
