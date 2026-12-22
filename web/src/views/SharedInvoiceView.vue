<script setup>
import { ref, onMounted } from 'vue'
import { CheckCircle2, Download, ShieldCheck, AlertTriangle } from 'lucide-vue-next'
import { api } from '../services/api'
import { formatINR } from '../utils/format'

const props = defineProps({ token: { type: String, required: true } })
const loading = ref(true)
const error = ref('')
const invoice = ref(null)
const expiresAt = ref('')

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
  <div class="stack" style="max-width: 760px; margin: 0 auto">
    <div v-if="loading" class="card muted">Verifying invoice record...</div>

    <div v-else-if="error" class="card" style="text-align: center; padding: 2.5rem 1rem">
      <AlertTriangle :size="38" color="#991b1b" />
      <h2>Link Invalid or Expired</h2>
      <p class="muted">{{ error }}</p>
    </div>

    <div v-else-if="invoice" class="stack">
      <div class="card between" style="background: var(--emerald-bg); border-color: var(--emerald-border)">
        <div class="row" style="gap: 0.65rem">
          <CheckCircle2 :size="26" color="#065f46" />
          <div>
            <strong style="color: var(--emerald); font-size: 1.05rem">Verified Digital Invoice Record</strong>
            <div class="small muted">{{ invoice.invoice_number }} · Issued {{ invoice.invoice_date }}</div>
          </div>
        </div>
        <a :href="`/api/v1/invoices/public/${token}/pdf`" class="btn btn-primary btn-sm">
          <Download :size="15" /> Download PDF
        </a>
      </div>

      <div class="card stack">
        <div class="grid-2">
          <div>
            <div class="soft small">Seller / Shop</div>
            <strong>{{ invoice.shop_name }}</strong>
            <div v-if="invoice.shop_phone" class="small muted">{{ invoice.shop_phone }}</div>
            <div v-if="invoice.shop_address" class="small muted">{{ invoice.shop_address }}</div>
            <div v-if="invoice.seller_gstin" class="small"><strong>GSTIN:</strong> {{ invoice.seller_gstin }}</div>
          </div>
          <div>
            <div class="soft small">Customer</div>
            <strong>{{ invoice.customer_name }}</strong>
            <div v-if="invoice.customer_phone" class="small muted">{{ invoice.customer_phone }}</div>
            <div class="small"><strong>Payment:</strong> {{ invoice.payment_status.toUpperCase() }} ({{ invoice.payment_method?.toUpperCase() }})</div>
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
              </tr>
            </thead>
            <tbody>
              <tr v-for="it in invoice.items" :key="it.id">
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
            Metal: {{ formatINR(invoice.metal_value_total) }} ·
            Making: {{ formatINR(invoice.making_total) }} ·
            Tax ({{ invoice.gst_rate_pct }}%): {{ formatINR(invoice.tax_total) }}
          </div>
          <div style="font-size: 1.4rem; font-weight: 800; color: var(--gold-deep)">
            {{ formatINR(invoice.grand_total) }}
          </div>
        </div>

        <div class="row small muted">
          <ShieldCheck :size="16" color="#065f46" />
          <span>{{ invoice.is_gst_invoice ? 'GST Tax Invoice' : 'Digital Retail Bill / Purchase Record (not a GST Tax Invoice)' }}.</span>
        </div>
      </div>
    </div>
  </div>
</template>
