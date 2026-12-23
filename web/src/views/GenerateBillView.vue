<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import {
  FilePlus2, Plus, Trash2, Download, Share2, Copy, CheckCircle2,
  MessageCircle, Smartphone, ExternalLink, Store, User, Sparkles, RotateCcw
} from 'lucide-vue-next'
import { api, saveLocalInvoiceRecord } from '../services/api'
import { store } from '../stores/appStore'
import { formatINR } from '../utils/format'

const router = useRouter()
const mode = ref('merchant') // merchant | consumer
const isGstInvoice = ref(false)
const applyGst = ref(true)
const gstRatePct = ref(3)
const generating = ref(false)
const createdInvoice = ref(null)
const createdShare = ref(null)
const recipientPhone = ref('')
const shareMsgTab = ref('whatsapp')
const updatingPayment = ref(false)

function normalizeWhatsAppPhone(raw) {
  let digits = String(raw || '').replace(/[^\d]/g, '')
  if (digits.length === 11 && digits.startsWith('0')) digits = digits.slice(1)
  if (digits.length === 10) return `91${digits}`
  if (digits.length >= 11 && digits.length <= 15) return digits
  return ''
}

const liveVerifyUrl = computed(() => {
  if (!createdShare.value?.share_token) return ''
  const origin = typeof window !== 'undefined' ? window.location.origin : ''
  return `${origin}/#/invoices/verify/${createdShare.value.share_token}`
})

const liveWhatsappMessage = computed(() => {
  if (!createdInvoice.value || !createdShare.value) return ''
  const inv = createdInvoice.value
  const docType = inv.is_gst_invoice ? 'GST Tax Invoice' : 'Digital Bill'
  if (store.language === 'en') {
    return [
      `Hello ${inv.customer_name},`,
      `Your ${docType} from ${inv.shop_name} is ready.`,
      `Invoice #: ${inv.invoice_number}`,
      `Total Amount: ${formatINR(inv.grand_total)} (${inv.payment_status.toUpperCase()})`,
      `Verify & Download PDF: ${liveVerifyUrl.value}`,
    ].join('\n')
  }
  return [
    `नमस्ते ${inv.customer_name} जी,`,
    `${inv.shop_name} की ओर से आपका ${docType} तैयार है।`,
    `बिल नं: ${inv.invoice_number}`,
    `कुल राशि: ${formatINR(inv.grand_total)} (${inv.payment_status.toUpperCase()})`,
    `PDF व QR जांच लिंक: ${liveVerifyUrl.value}`,
  ].join('\n')
})

const liveSmsMessage = computed(() => {
  if (!createdInvoice.value || !createdShare.value) return ''
  const inv = createdInvoice.value
  const docType = inv.is_gst_invoice ? 'GST Tax Invoice' : 'Digital Bill'
  return `${inv.shop_name}: Your ${docType} #${inv.invoice_number} for ${formatINR(inv.grand_total)} is ready. View/Download PDF: ${liveVerifyUrl.value}`
})

const whatsappHref = computed(() => {
  if (!createdShare.value) return '#'
  const phone = normalizeWhatsAppPhone(recipientPhone.value)
  const text = encodeURIComponent(liveWhatsappMessage.value)
  return phone
    ? `https://api.whatsapp.com/send?phone=${phone}&text=${text}`
    : `https://api.whatsapp.com/send?text=${text}`
})

const smsHref = computed(() => {
  if (!createdShare.value) return '#'
  const phone = normalizeWhatsAppPhone(recipientPhone.value)
  const target = phone ? `+${phone}` : ''
  return `sms:${target}?body=${encodeURIComponent(liveSmsMessage.value)}`
})

async function setPaymentStatus(status) {
  if (!createdInvoice.value || updatingPayment.value) return
  updatingPayment.value = true
  try {
    const res = await api.updateInvoicePayment(createdInvoice.value.id, { status })
    createdInvoice.value = res.invoice
    if (res.share) createdShare.value = res.share
    saveLocalInvoiceRecord(createdInvoice.value, createdShare.value)
    store.showToast(`Payment status updated to ${status.toUpperCase()}`)
  } catch (err) {
    store.showToast(err.message)
  } finally {
    updatingPayment.value = false
  }
}

const form = ref({
  shop_name: '',
  shop_phone: '',
  shop_address: '',
  seller_gstin: '',
  customer_name: '',
  customer_phone: '',
  invoice_date: new Date().toISOString().slice(0, 10),
  payment_status: 'paid',
  payment_method: 'upi',
  terms_and_conditions: '',
  items: [
    {
      category: 'gold',
      product_name: '22K Gold Ring',
      purity: '22K',
      hsn_code: '7113',
      weight_g: 5,
      rate_per_g: 11458,
      making_charge: 1500,
      other_charge: 0,
      discount: 0,
    },
  ],
})

const purityOptionsFor = (cat) => {
  if (cat === 'silver') return ['999', '925']
  if (cat === 'gold') return ['24K', '995', '22K', '18K', '14K']
  return ['Standard']
}

function fillMarketRate(item) {
  const match = store.rates.find((r) => r.product === item.category && r.purity === item.purity)
  if (match) {
    item.rate_per_g = Number(match.reference_price_per_g)
    store.showToast(`Applied IBJA ref rate: ${formatINR(match.reference_price_per_g)}/g`)
  }
}

function onCategoryChange(item) {
  if (item.category === 'silver') {
    item.purity = '925'
    item.hsn_code = '7113'
  } else if (item.category === 'gold') {
    item.purity = '22K'
    item.hsn_code = '7113'
  }
  fillMarketRate(item)
}

function addItem() {
  form.value.items.push({
    category: 'silver',
    product_name: 'Silver Anklet (Payal)',
    purity: '925',
    hsn_code: '7113',
    weight_g: 100,
    rate_per_g: 137.44,
    making_charge: 500,
    other_charge: 0,
    discount: 0,
  })
}

function removeItem(idx) {
  if (form.value.items.length > 1) form.value.items.splice(idx, 1)
}

const summary = computed(() => {
  let metal = 0
  let making = 0
  let other = 0
  let discount = 0
  for (const it of form.value.items) {
    metal += Number(it.weight_g || 0) * Number(it.rate_per_g || 0)
    making += Number(it.making_charge || 0)
    other += Number(it.other_charge || 0)
    discount += Number(it.discount || 0)
  }
  const taxable = Math.max(0, metal + making + other - discount)
  const pct = applyGst.value ? Number(gstRatePct.value || 0) : 0
  const tax = (taxable * pct) / 100
  const total = taxable + tax
  return { metal, making, other, discount, taxable, tax, total, pct }
})

async function generateInvoice() {
  if (!form.value.shop_name.trim() || !form.value.customer_name.trim()) {
    store.showToast(store.language === 'en' ? 'Enter shop name and customer name.' : 'दुकान और ग्राहक का नाम भरें।')
    return
  }
  if (isGstInvoice.value && !form.value.seller_gstin.trim()) {
    store.showToast(store.language === 'en' ? 'Seller GSTIN is required for a GST Tax Invoice.' : 'GST टैक्स इनवॉइस के लिए GSTIN आवश्यक है।')
    return
  }
  generating.value = true
  try {
    await store.ensureSession()
    const res = await api.createInvoice({
      ...form.value,
      mode: mode.value,
      is_gst_invoice: isGstInvoice.value,
      apply_gst: applyGst.value,
      gst_rate_pct: applyGst.value ? gstRatePct.value : 0,
    })
    createdInvoice.value = res.invoice
    createdShare.value = res.share
    recipientPhone.value = res.invoice.customer_phone || ''
    saveLocalInvoiceRecord(res.invoice, res.share)
    store.showToast(store.language === 'en' ? 'Digital invoice generated!' : 'डिजिटल बिल तैयार हो गया!')
  } catch (err) {
    store.showToast(err.message)
  } finally {
    generating.value = false
  }
}

async function downloadPdf() {
  if (!createdInvoice.value) return
  try {
    const blob = await api.fetchInvoicePdfBlob(createdInvoice.value.id, createdShare.value?.share_token)
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${createdInvoice.value.invoice_number}.pdf`
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 4000)
  } catch (err) {
    store.showToast(err.message)
  }
}

async function nativeSharePdf() {
  if (!createdInvoice.value) return
  try {
    const blob = await api.fetchInvoicePdfBlob(createdInvoice.value.id, createdShare.value?.share_token)
    const file = new File([blob], `${createdInvoice.value.invoice_number}.pdf`, { type: 'application/pdf' })
    if (navigator.canShare && navigator.canShare({ files: [file] })) {
      await navigator.share({
        title: createdInvoice.value.invoice_number,
        text: liveSmsMessage.value,
        files: [file],
      })
    } else if (navigator.share) {
      await navigator.share({
        title: createdInvoice.value.invoice_number,
        text: liveWhatsappMessage.value,
        url: liveVerifyUrl.value,
      })
    } else {
      await copyText(liveWhatsappMessage.value, 'WhatsApp message copied!')
    }
  } catch (err) {
    if (err.name !== 'AbortError') store.showToast(err.message)
  }
}

async function copyText(text, label) {
  try {
    await navigator.clipboard.writeText(text)
    store.showToast(label)
  } catch {
    store.showToast('Unable to copy automatically.')
  }
}

function startAnother() {
  createdInvoice.value = null
  createdShare.value = null
}

onMounted(async () => {
  try {
    await store.ensureSession()
    const mRes = await api.getMerchant().catch(() => ({ merchant: null }))
    if (mRes.merchant) {
      form.value.shop_name = mRes.merchant.shop_name || ''
      form.value.shop_phone = mRes.merchant.phone || ''
      form.value.shop_address = mRes.merchant.address || ''
      form.value.seller_gstin = mRes.merchant.gstin || ''
    }
  } catch {
    // ignore
  }
})
</script>

<template>
  <div class="stack">
    <div class="between">
      <div>
        <h1 class="page-title">
          <FilePlus2 :size="24" color="#b45309" style="vertical-align: -4px" />
          {{ store.language === 'en' ? 'Generate Digital Bill' : 'नया डिजिटल बिल बनाएं' }}
        </h1>
        <p class="page-subtitle">
          {{ store.language === 'en'
            ? 'Create itemized Gold/Silver invoices with deterministic calculations, QR verification PDF, and WhatsApp/SMS sharing.'
            : 'सोना-चांदी के लिए सही गणना, QR कोड PDF और WhatsApp/SMS शेयर वाला डिजिटल बिल बनाएं।' }}
        </p>
      </div>

      <div class="mode-switch">
        <button type="button" :class="{ active: mode === 'merchant' }" @click="mode = 'merchant'">
          <Store :size="15" /> {{ store.language === 'en' ? 'Merchant Mode' : 'दुकानदार' }}
        </button>
        <button type="button" :class="{ active: mode === 'consumer' }" @click="mode = 'consumer'">
          <User :size="15" /> {{ store.language === 'en' ? 'Consumer Record' : 'ग्राहक रिकॉर्ड' }}
        </button>
      </div>
    </div>

    <!-- Post-Generation Sharing Screen -->
    <div v-if="createdInvoice && createdShare" class="stack">
      <div class="card success-card stack">
        <div class="between">
          <div class="row" style="gap: 0.75rem">
            <div class="ok-icon"><CheckCircle2 :size="28" /></div>
            <div>
              <h2 style="margin: 0; font-size: 1.25rem">
                {{ store.language === 'en' ? 'Invoice Generated Successfully' : 'बिल सफलतापूर्वक बन गया' }}
              </h2>
              <div class="small muted">
                <strong>{{ createdInvoice.invoice_number }}.pdf</strong> ·
                {{ createdInvoice.is_gst_invoice ? 'GST Tax Invoice' : 'Digital Retail Bill' }} ·
                Total: <strong>{{ formatINR(createdInvoice.grand_total) }}</strong>
              </div>
            </div>
          </div>
          <div class="row">
            <select
              class="lang-select"
              :value="createdInvoice.payment_status"
              :disabled="updatingPayment"
              @change="setPaymentStatus($event.target.value)"
            >
              <option value="paid">Payment: PAID</option>
              <option value="pending">Payment: PENDING</option>
              <option value="partial">Payment: PARTIAL</option>
            </select>
            <span class="pill pill-verified">Ready</span>
          </div>
        </div>

        <div class="recipient-bar">
          <div class="field" style="flex: 1; min-width: 220px">
            <label>
              {{ store.language === 'en'
                ? 'Customer WhatsApp / Mobile Number (optional — leave blank to pick any contact)'
                : 'ग्राहक का WhatsApp / मोबाइल नंबर (खाली छोड़ने पर WhatsApp में कॉन्टैक्ट चुन सकते हैं)' }}
            </label>
            <input
              v-model="recipientPhone"
              class="input"
              placeholder="e.g. 9876543210 or +919876543210"
            />
          </div>
          <div v-if="normalizeWhatsAppPhone(recipientPhone)" class="pill pill-verified" style="margin-top: 1.35rem">
            +{{ normalizeWhatsAppPhone(recipientPhone) }}
          </div>
        </div>

        <div class="grid-3">
          <button type="button" class="btn btn-primary" @click="downloadPdf">
            <Download :size="18" /> Download PDF
          </button>
          <a
            :href="whatsappHref"
            target="_blank"
            rel="noopener noreferrer"
            class="btn btn-emerald"
          >
            <MessageCircle :size="18" /> Share on WhatsApp
          </a>
          <a
            :href="smsHref"
            class="btn btn-secondary"
          >
            <Smartphone :size="18" /> Share via SMS
          </a>
        </div>

        <div class="row">
          <button type="button" class="btn btn-secondary btn-sm" @click="nativeSharePdf">
            <Share2 :size="15" /> Native Share (PDF/App)
          </button>
          <button type="button" class="btn btn-secondary btn-sm" @click="copyText(liveWhatsappMessage, 'WhatsApp message copied!')">
            <Copy :size="15" /> Copy WhatsApp message
          </button>
          <button type="button" class="btn btn-secondary btn-sm" @click="copyText(liveSmsMessage, 'SMS message copied!')">
            <Copy :size="15" /> Copy SMS message
          </button>
          <button type="button" class="btn btn-secondary btn-sm" @click="router.push(`/invoices/verify/${createdShare.share_token}`)">
            <ExternalLink :size="15" /> Open QR Verify Page
          </button>
        </div>
      </div>

      <!-- Two-Column Live Invoice Preview + QR Verification -->
      <div class="preview-split">
        <div class="card stack">
          <div class="between" style="border-bottom: 1px solid var(--border); padding-bottom: 0.65rem">
            <div>
              <div style="font-size: 1.08rem; font-weight: 800">{{ createdInvoice.shop_name }}</div>
              <div class="small muted">
                <span v-if="createdInvoice.shop_phone">{{ createdInvoice.shop_phone }} · </span>
                <span v-if="createdInvoice.shop_address">{{ createdInvoice.shop_address }}</span>
              </div>
              <div v-if="createdInvoice.seller_gstin" class="small"><strong>GSTIN:</strong> {{ createdInvoice.seller_gstin }}</div>
            </div>
            <div style="text-align: right">
              <span class="pill" :class="createdInvoice.is_gst_invoice ? 'pill-verified' : 'pill-snapshot'">
                {{ createdInvoice.is_gst_invoice ? 'TAX INVOICE (GST)' : 'DIGITAL RETAIL BILL' }}
              </span>
              <div class="small muted" style="margin-top: 0.25rem">{{ createdInvoice.invoice_date }}</div>
            </div>
          </div>

          <div class="between small">
            <div>
              <span class="soft">Customer:</span> <strong>{{ createdInvoice.customer_name }}</strong>
              <span v-if="createdInvoice.customer_phone" class="muted"> · {{ createdInvoice.customer_phone }}</span>
            </div>
            <div>
              <span class="soft">Payment:</span>
              <strong style="margin-left: 0.25rem">{{ createdInvoice.payment_status.toUpperCase() }}</strong>
              ({{ createdInvoice.payment_method?.toUpperCase() }})
            </div>
          </div>

          <div class="table-wrap">
            <table class="table">
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Purity</th>
                  <th class="num">Wt (g)</th>
                  <th class="num">Rate/g</th>
                  <th class="num">Metal</th>
                  <th class="num">Making</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="it in createdInvoice.items" :key="it.id">
                  <td><strong>{{ it.product_name }}</strong></td>
                  <td>{{ it.purity || '-' }}</td>
                  <td class="num">{{ it.weight_g }}</td>
                  <td class="num">{{ formatINR(it.rate_per_g) }}</td>
                  <td class="num">{{ formatINR(it.metal_value) }}</td>
                  <td class="num">{{ formatINR(it.making_charge) }}</td>
                </tr>
              </tbody>
            </table>
          </div>

          <div class="card card-warm between">
            <div class="small muted">
              Metal: <strong>{{ formatINR(createdInvoice.metal_value_total) }}</strong> ·
              Making: <strong>{{ formatINR(createdInvoice.making_total) }}</strong> ·
              Tax ({{ createdInvoice.gst_rate_pct }}%): <strong>{{ formatINR(createdInvoice.tax_total) }}</strong>
            </div>
            <div style="font-size: 1.35rem; font-weight: 800; color: var(--gold-deep)">
              {{ formatINR(createdInvoice.grand_total) }}
            </div>
          </div>
        </div>

        <div class="card stack" style="align-items: center; text-align: center">
          <strong style="font-size: 0.96rem">Scan QR to Verify Invoice</strong>
          <img
            :src="`/api/v1/invoices/public/${encodeURIComponent(createdShare.share_token)}/qr`"
            alt="Invoice Verification QR Code"
            class="qr-preview"
          />
          <div class="small muted">
            Valid 30 days · Works across devices
          </div>
          <button
            type="button"
            class="btn btn-secondary btn-sm btn-block"
            @click="copyText(liveVerifyUrl, 'Verification link copied!')"
          >
            <Copy :size="14" /> Copy Verification Link
          </button>

          <div class="msg-preview">
            <div class="row" style="gap: 0.35rem; margin-bottom: 0.45rem">
              <button
                type="button"
                class="chip-sm"
                :class="{ active: shareMsgTab === 'whatsapp' }"
                @click="shareMsgTab = 'whatsapp'"
              >WhatsApp</button>
              <button
                type="button"
                class="chip-sm"
                :class="{ active: shareMsgTab === 'sms' }"
                @click="shareMsgTab = 'sms'"
              >SMS</button>
            </div>
            <pre class="msg-text">{{ shareMsgTab === 'whatsapp' ? liveWhatsappMessage : liveSmsMessage }}</pre>
          </div>
        </div>
      </div>

      <div class="between">
        <button class="btn btn-secondary btn-sm" @click="router.push('/history')">
          {{ store.language === 'en' ? 'View in My Bills' : 'मेरे बिल में देखें' }}
        </button>
        <button class="btn btn-primary btn-sm" @click="startAnother">
          <RotateCcw :size="15" /> {{ store.language === 'en' ? 'Create Another Bill' : 'एक और बिल बनाएं' }}
        </button>
      </div>
    </div>

    <!-- Bill Creation Form -->
    <form v-else class="stack" @submit.prevent="generateInvoice">
      <!-- Shop & Customer Details -->
      <div class="grid-2">
        <div class="card stack">
          <h2 class="section-title" style="margin: 0">
            <Store :size="18" color="#b45309" />
            {{ mode === 'merchant' ? 'Shop / Seller Details' : 'Shop Purchased From' }}
          </h2>
          <div class="field">
            <label>Shop Name *</label>
            <input v-model="form.shop_name" class="input" placeholder="e.g. Shree Ganesh Jewellers" required />
          </div>
          <div class="grid-2">
            <div class="field">
              <label>Shop Phone Number</label>
              <input v-model="form.shop_phone" class="input" placeholder="9876543210" />
            </div>
            <div class="field">
              <label>Invoice Date</label>
              <input v-model="form.invoice_date" class="input" type="date" />
            </div>
          </div>
          <div class="field">
            <label>Shop Address</label>
            <input v-model="form.shop_address" class="input" placeholder="Market Road, Varanasi, UP" />
          </div>
          <label class="row small" style="cursor: pointer">
            <input v-model="isGstInvoice" type="checkbox" />
            <strong>Issue as GST Tax Invoice</strong> (requires Seller GSTIN)
          </label>
          <div v-if="isGstInvoice" class="field">
            <label>Seller GSTIN *</label>
            <input v-model="form.seller_gstin" class="input" placeholder="e.g. 09ABCDE1234F1Z5" maxlength="15" required />
          </div>
        </div>

        <div class="card stack">
          <h2 class="section-title" style="margin: 0">
            <User :size="18" color="#065f46" />
            Customer Details
          </h2>
          <div class="field">
            <label>Customer Name *</label>
            <input v-model="form.customer_name" class="input" placeholder="e.g. Sunita Devi" required />
          </div>
          <div class="field">
            <label>Customer Mobile Number (for WhatsApp / SMS)</label>
            <input v-model="form.customer_phone" class="input" placeholder="9123456789" />
          </div>
          <div class="grid-2">
            <div class="field">
              <label>Payment Status</label>
              <select v-model="form.payment_status" class="select">
                <option value="paid">Paid</option>
                <option value="pending">Pending</option>
                <option value="partial">Partial</option>
              </select>
            </div>
            <div class="field">
              <label>Payment Method</label>
              <select v-model="form.payment_method" class="select">
                <option value="upi">UPI</option>
                <option value="cash">Cash</option>
                <option value="card">Card</option>
                <option value="bank_transfer">Bank Transfer</option>
              </select>
            </div>
          </div>
          <div class="banner banner-info small">
            {{ isGstInvoice
              ? 'Invoice will be labeled TAX INVOICE (GST) with CGST/SGST split and your seller GSTIN.'
              : 'Invoice will be labeled Digital Retail Bill / Purchase Record (not a statutory GST Tax Invoice).' }}
          </div>
        </div>
      </div>

      <!-- Product Line Items -->
      <div v-for="(item, idx) in form.items" :key="idx" class="card stack">
        <div class="between">
          <h2 class="section-title" style="margin: 0">Product #{{ idx + 1 }}</h2>
          <div class="row">
            <button type="button" class="btn btn-secondary btn-sm" @click="fillMarketRate(item)">
              <Sparkles :size="14" /> Use IBJA Rate
            </button>
            <button v-if="form.items.length > 1" type="button" class="btn btn-danger btn-sm" @click="removeItem(idx)">
              <Trash2 :size="14" />
            </button>
          </div>
        </div>

        <div class="grid-4">
          <div class="field">
            <label>Category</label>
            <select v-model="item.category" class="select" @change="onCategoryChange(item)">
              <option value="gold">Gold (सोना)</option>
              <option value="silver">Silver (चांदी)</option>
              <option value="other">Other</option>
            </select>
          </div>
          <div class="field" style="grid-column: span 2">
            <label>Product Name</label>
            <input v-model="item.product_name" class="input" placeholder="e.g. 22K Gold Ring" required />
          </div>
          <div class="field">
            <label>Purity</label>
            <select v-model="item.purity" class="select" @change="fillMarketRate(item)">
              <option v-for="p in purityOptionsFor(item.category)" :key="p" :value="p">{{ p }}</option>
            </select>
          </div>
          <div class="field">
            <label>Weight (grams)</label>
            <input v-model.number="item.weight_g" class="input" type="number" step="0.001" min="0.001" required />
          </div>
          <div class="field">
            <label>Rate per gram (₹)</label>
            <input v-model.number="item.rate_per_g" class="input" type="number" step="0.01" min="0.01" required />
          </div>
          <div class="field">
            <label>Making Charges (₹)</label>
            <input v-model.number="item.making_charge" class="input" type="number" step="0.01" min="0" />
          </div>
          <div class="field">
            <label>Other Charges (₹)</label>
            <input v-model.number="item.other_charge" class="input" type="number" step="0.01" min="0" />
          </div>
        </div>
      </div>

      <button type="button" class="btn btn-secondary" style="align-self: flex-start" @click="addItem">
        <Plus :size="17" /> Add Another Product
      </button>

      <!-- Live Invoice Summary -->
      <div class="card card-warm stack">
        <div class="between">
          <h2 class="section-title" style="margin: 0">Invoice Summary (Deterministic Math)</h2>
          <label class="row small" style="cursor: pointer">
            <input v-model="applyGst" type="checkbox" />
            Include GST
            <input v-if="applyGst" v-model.number="gstRatePct" type="number" step="0.5" min="0" max="28" class="input" style="width: 68px; min-height: 32px; padding: 0.2rem 0.45rem" />
            <span v-if="applyGst">%</span>
          </label>
        </div>

        <div class="summary-grid">
          <div><span class="soft small">Metal Value</span><div class="sum-val">{{ formatINR(summary.metal) }}</div></div>
          <div><span class="soft small">Making Charges</span><div class="sum-val">{{ formatINR(summary.making) }}</div></div>
          <div><span class="soft small">Other Charges</span><div class="sum-val">{{ formatINR(summary.other) }}</div></div>
          <div><span class="soft small">Tax ({{ summary.pct }}%)</span><div class="sum-val">{{ formatINR(summary.tax) }}</div></div>
          <div><span class="soft small">Total Amount</span><div class="sum-val total">{{ formatINR(summary.total) }}</div></div>
        </div>

        <button type="submit" class="btn btn-primary btn-block" :disabled="generating">
          <FilePlus2 :size="19" />
          {{ generating ? 'Generating PDF Invoice...' : 'Generate Professional PDF Invoice' }}
        </button>
      </div>
    </form>
  </div>
</template>

<style scoped>
.mode-switch {
  display: inline-flex;
  background: var(--surface-warm);
  border: 1px solid var(--border-strong);
  border-radius: 12px;
  padding: 0.2rem;
  gap: 0.2rem;
  flex-shrink: 0;
}
.preview-split {
  display: grid;
  grid-template-columns: 1fr;
  gap: 1rem;
}
@media (min-width: 900px) {
  .preview-split {
    grid-template-columns: minmax(0, 1fr) 310px;
    align-items: start;
  }
}
.qr-preview {
  width: 164px;
  height: 164px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: #fff;
  padding: 6px;
}
.msg-preview {
  width: 100%;
  min-width: 0;
  text-align: left;
  border-top: 1px solid var(--border);
  padding-top: 0.65rem;
}
.chip-sm {
  border: 1px solid var(--border-strong);
  background: #fff;
  border-radius: 999px;
  padding: 0.2rem 0.65rem;
  font-size: 0.76rem;
  font-weight: 700;
  cursor: pointer;
}
.chip-sm.active {
  background: var(--gold-deep);
  color: #fff;
  border-color: var(--gold-deep);
}
.msg-text {
  margin: 0;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  word-break: break-word;
  max-width: 100%;
  overflow-x: hidden;
  font-family: inherit;
  font-size: 0.78rem;
  line-height: 1.45;
  color: var(--text-muted);
  background: #fbf9f5;
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 0.6rem;
}
.mode-switch button {
  border: 0;
  background: transparent;
  padding: 0.45rem 0.85rem;
  border-radius: 9px;
  font-weight: 700;
  font-size: 0.85rem;
  color: var(--text-muted);
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  cursor: pointer;
}
.mode-switch button.active {
  background: #fff;
  color: var(--gold-deep);
  box-shadow: var(--shadow-sm);
}
.success-card {
  background: linear-gradient(180deg, #ecfdf5 0%, #ffffff 50%);
  border-color: var(--emerald-border);
}
.recipient-bar {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
  background: rgba(255, 255, 255, 0.85);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 0.65rem 0.85rem;
}
.ok-icon {
  width: 48px;
  height: 48px;
  border-radius: 14px;
  background: var(--emerald);
  color: #fff;
  display: grid;
  place-items: center;
}
.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0.85rem;
}
@media (min-width: 720px) {
  .summary-grid {
    grid-template-columns: repeat(5, 1fr);
  }
}
.sum-val {
  font-size: 1.15rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
}
.sum-val.total {
  font-size: 1.35rem;
  color: var(--gold-deep);
}
</style>
