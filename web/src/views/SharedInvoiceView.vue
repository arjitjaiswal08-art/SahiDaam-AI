<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { CheckCircle2, Download, ShieldCheck, AlertTriangle, Printer, MessageCircle, ArrowLeft } from 'lucide-vue-next'
import { api } from '../services/api'
import { formatINR, formatIST } from '../utils/format'

const props = defineProps({ token: { type: String, required: true } })
const router = useRouter()
const loading = ref(true)
const error = ref('')
const invoice = ref(null)
const expiresAt = ref('')

const encodedToken = computed(() => encodeURIComponent(props.token))
const pdfHref = computed(() => `/api/v1/invoices/public/${encodedToken.value}/pdf`)
const qrSrc = computed(() => `/api/v1/invoices/public/${encodedToken.value}/qr`)

const whatsappShareHref = computed(() => {
  if (!invoice.value) return '#'
  const url = typeof window !== 'undefined' ? window.location.href : ''
  const msg = [
    `SahiDaam AI Verified Digital Bill`,
    `Shop: ${invoice.value.shop_name}`,
    `Invoice #: ${invoice.value.invoice_number}`,
    `Customer: ${invoice.value.customer_name}`,
    `Total: ${formatINR(invoice.value.grand_total)} (${(invoice.value.payment_status || 'paid').toUpperCase()})`,
    `Verify & PDF: ${url}`,
  ].join('\n')
  return `https://api.whatsapp.com/send?text=${encodeURIComponent(msg)}`
})

function printInvoice() {
  window.print()
}

onMounted(async () => {
  try {
    const res = await api.publicVerifyInvoice(props.token)
    invoice.value = res.invoice
    expiresAt.value = res.expires_at
  } catch (err) {
    error.value = err.message || 'Verification link invalid or expired.'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="stack" style="max-width: 820px; margin: 0 auto">
    <div v-if="loading" class="card muted">Verifying cryptographic invoice record...</div>

    <div v-else-if="error" class="card stack" style="text-align: center; padding: 2.5rem 1.25rem; align-items: center">
      <AlertTriangle :size="40" color="#991b1b" />
      <h2 style="margin: 0">Link Invalid or Expired</h2>
      <p class="muted" style="max-width: 480px; margin: 0">{{ error }}</p>
      <button class="btn btn-primary btn-sm" @click="router.push('/generate')">
        <ArrowLeft :size="15" /> Generate a New Digital Bill
      </button>
    </div>

    <div v-else-if="invoice" class="stack">
      <div class="card between no-print" style="background: var(--emerald-bg); border-color: var(--emerald-border)">
        <div class="row" style="gap: 0.7rem">
          <CheckCircle2 :size="28" color="#065f46" />
          <div>
            <strong style="color: var(--emerald); font-size: 1.08rem">Cryptographically Verified Digital Invoice</strong>
            <div class="small muted">
              {{ invoice.invoice_number }} · Issued {{ invoice.invoice_date }}
              <span v-if="expiresAt"> · Valid till {{ formatIST(expiresAt) }}</span>
            </div>
          </div>
        </div>
        <div class="row">
          <a
            :href="whatsappShareHref"
            target="_blank"
            rel="noopener noreferrer"
            class="btn btn-emerald btn-sm"
          >
            <MessageCircle :size="15" /> WhatsApp
          </a>
          <button type="button" class="btn btn-secondary btn-sm" @click="printInvoice">
            <Printer :size="15" /> Print
          </button>
          <a :href="pdfHref" class="btn btn-primary btn-sm">
            <Download :size="15" /> Download PDF
          </a>
        </div>
      </div>

      <div class="card stack">
        <div class="between" style="border-bottom: 1px solid var(--border); padding-bottom: 0.85rem">
          <div>
            <div style="font-size: 1.25rem; font-weight: 800">{{ invoice.shop_name }}</div>
            <div v-if="invoice.shop_phone" class="small muted">Phone: {{ invoice.shop_phone }}</div>
            <div v-if="invoice.shop_address" class="small muted">{{ invoice.shop_address }}</div>
            <div v-if="invoice.seller_gstin" class="small"><strong>GSTIN:</strong> {{ invoice.seller_gstin }}</div>
          </div>
          <div style="text-align: right">
            <span class="pill" :class="invoice.is_gst_invoice ? 'pill-verified' : 'pill-snapshot'">
              {{ invoice.is_gst_invoice ? 'TAX INVOICE (GST)' : 'DIGITAL RETAIL BILL' }}
            </span>
            <div class="small muted" style="margin-top: 0.3rem">
              <strong>#{{ invoice.invoice_number }}</strong><br />
              Date: {{ invoice.invoice_date }}
            </div>
          </div>
        </div>

        <div class="between">
          <div>
            <div class="soft small">Billed To (Customer)</div>
            <strong style="font-size: 1.05rem">{{ invoice.customer_name }}</strong>
            <div v-if="invoice.customer_phone" class="small muted">{{ invoice.customer_phone }}</div>
          </div>
          <div style="text-align: right">
            <div class="soft small">Payment Status</div>
            <span class="pill" :class="invoice.payment_status === 'paid' ? 'pill-verified' : 'pill-needs_review'">
              {{ (invoice.payment_status || 'paid').toUpperCase() }}
              <span v-if="invoice.payment_method"> · {{ invoice.payment_method.toUpperCase() }}</span>
            </span>
          </div>
        </div>

        <div class="table-wrap">
          <table class="table">
            <thead>
              <tr>
                <th>Product</th>
                <th>Purity</th>
                <th class="num">Weight (g)</th>
                <th class="num">Rate/g</th>
                <th class="num">Metal Value</th>
                <th class="num">Making</th>
                <th class="num">Other</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(it, idx) in invoice.items" :key="it.id || idx">
                <td>
                  <strong>{{ it.product_name }}</strong>
                  <span v-if="invoice.is_gst_invoice && it.hsn_code" class="small soft"> (HSN {{ it.hsn_code }})</span>
                </td>
                <td>{{ it.purity || '-' }}</td>
                <td class="num">{{ it.weight_g }}</td>
                <td class="num">{{ formatINR(it.rate_per_g) }}</td>
                <td class="num">{{ formatINR(it.metal_value) }}</td>
                <td class="num">{{ formatINR(it.making_charge) }}</td>
                <td class="num">{{ formatINR(it.other_charge || 0) }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="verify-bottom">
          <div class="qr-box">
            <img :src="qrSrc" alt="Verification QR" class="qr-img" />
            <div class="small muted">
              <strong>Verified by SahiDaam AI</strong><br />
              Deterministic Python Decimal math · Tamper-signed record.
            </div>
          </div>

          <div class="card card-warm stack" style="gap: 0.4rem; min-width: 260px">
            <div class="between small">
              <span class="muted">Metal Value</span>
              <strong>{{ formatINR(invoice.metal_value_total) }}</strong>
            </div>
            <div class="between small">
              <span class="muted">Making Charges</span>
              <strong>{{ formatINR(invoice.making_total) }}</strong>
            </div>
            <div v-if="Number(invoice.other_total) > 0" class="between small">
              <span class="muted">Other Charges</span>
              <strong>{{ formatINR(invoice.other_total) }}</strong>
            </div>
            <div v-if="Number(invoice.discount_total) > 0" class="between small">
              <span class="muted">Discount</span>
              <strong style="color: var(--emerald)">-{{ formatINR(invoice.discount_total) }}</strong>
            </div>
            <div class="between small">
              <span class="muted">Tax / GST ({{ invoice.gst_rate_pct }}%)</span>
              <strong>{{ formatINR(invoice.tax_total) }}</strong>
            </div>
            <div class="between" style="border-top: 1px solid var(--border-strong); padding-top: 0.45rem; margin-top: 0.15rem">
              <strong>Total Amount</strong>
              <strong style="font-size: 1.4rem; color: var(--gold-deep)">{{ formatINR(invoice.grand_total) }}</strong>
            </div>
          </div>
        </div>

        <div class="row small muted" style="border-top: 1px solid var(--border); padding-top: 0.75rem">
          <ShieldCheck :size="16" color="#065f46" />
          <span>
            {{ invoice.is_gst_invoice
              ? 'GST Tax Invoice including seller GSTIN as supplied by merchant.'
              : 'Digital Retail Bill / Purchase Record (not a statutory GST Tax Invoice). Always verify physical metal purity via BIS Hallmark / HUID.' }}
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.verify-bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}
.qr-box {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}
.qr-img {
  width: 92px;
  height: 92px;
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 4px;
  background: #fff;
}
</style>
