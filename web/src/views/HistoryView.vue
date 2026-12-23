<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { FileText, Trash2, Eye, Plus, Search, FilePlus2, Download, ExternalLink } from 'lucide-vue-next'
import StatusBadge from '../components/StatusBadge.vue'
import { api, getLocalInvoiceRecords, removeLocalInvoiceRecord } from '../services/api'
import { store } from '../stores/appStore'
import { formatINR } from '../utils/format'
import { t } from '../i18n/messages'

const router = useRouter()
const activeTab = ref('scanned') // scanned | generated
const loading = ref(true)
const search = ref('')
const statusFilter = ref('all')
const invoices = ref([])

const filteredBills = computed(() => {
  return store.bills.filter((b) => {
    const q = search.value.trim().toLowerCase()
    const matchText =
      !q ||
      (b.shop_name || '').toLowerCase().includes(q) ||
      (b.bill_number || '').toLowerCase().includes(q)
    const st = b.latest_analysis?.arithmetic_status || ''
    const pst = b.latest_analysis?.price_status || ''
    const matchStatus = statusFilter.value === 'all' || st === statusFilter.value || pst === statusFilter.value
    return matchText && matchStatus
  })
})

const filteredInvoices = computed(() => {
  const q = search.value.trim().toLowerCase()
  return invoices.value.filter(
    (inv) =>
      !q ||
      (inv.shop_name || '').toLowerCase().includes(q) ||
      (inv.customer_name || '').toLowerCase().includes(q) ||
      (inv.invoice_number || '').toLowerCase().includes(q)
  )
})

async function downloadInvPdf(inv) {
  try {
    const blob = await api.fetchInvoicePdfBlob(inv.id, inv.latest_share?.share_token)
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${inv.invoice_number}.pdf`
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 4000)
  } catch (err) {
    store.showToast(err.message)
  }
}

async function deleteInv(id) {
  if (!window.confirm('Delete this generated invoice permanently?')) return
  try {
    await api.deleteInvoice(id).catch(() => {})
    removeLocalInvoiceRecord(id)
    invoices.value = invoices.value.filter((i) => i.id !== id)
    store.showToast('Invoice deleted.')
  } catch (err) {
    store.showToast(err.message)
  }
}

async function deleteBill(id) {
  const ok = window.confirm(
    store.language === 'en'
      ? 'Permanently delete this bill and its uploaded document?'
      : 'क्या आप इस बिल और इसकी फोटो को स्थायी रूप से हटाना चाहते हैं?'
  )
  if (!ok) return
  try {
    await api.deleteBill(id)
    store.bills = store.bills.filter((b) => b.id !== id)
    store.showToast(store.language === 'en' ? 'Bill deleted permanently.' : 'बिल हटाया गया।')
  } catch (err) {
    store.showToast(err.message)
  }
}

onMounted(async () => {
  try {
    await store.loadBills()
    const invRes = await api.listInvoices().catch(() => ({ invoices: [] }))
    const serverList = invRes.invoices || []
    const localList = getLocalInvoiceRecords()
    const seen = new Set(serverList.map((i) => i.id))
    invoices.value = [...serverList, ...localList.filter((i) => !seen.has(i.id))]
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="stack">
    <div class="between">
      <div>
        <h1 class="page-title">{{ t(store.language).pages.historyTitle }}</h1>
        <p class="page-subtitle">{{ t(store.language).pages.historySub }}</p>
      </div>
      <div class="row">
        <button class="btn btn-secondary btn-sm" @click="router.push('/generate')">
          <FilePlus2 :size="16" /> Create Bill
        </button>
        <button class="btn btn-primary btn-sm" @click="router.push('/scan')">
          <Plus :size="16" /> {{ store.language === 'en' ? 'New Scan' : 'नया बिल स्कैन' }}
        </button>
      </div>
    </div>

    <div class="row">
      <button
        type="button"
        class="btn btn-sm"
        :class="activeTab === 'scanned' ? 'btn-primary' : 'btn-secondary'"
        @click="activeTab = 'scanned'"
      >
        Scanned Bills ({{ store.bills.length }})
      </button>
      <button
        type="button"
        class="btn btn-sm"
        :class="activeTab === 'generated' ? 'btn-primary' : 'btn-secondary'"
        @click="activeTab = 'generated'"
      >
        Generated Invoices ({{ invoices.length }})
      </button>
    </div>

    <div class="row">
      <div style="position: relative; flex: 1; min-width: 200px">
        <Search :size="17" style="position: absolute; left: 12px; top: 13px; color: var(--text-soft)" />
        <input
          v-model="search"
          class="input"
          style="padding-left: 38px"
          :placeholder="activeTab === 'scanned' ? 'Search shop name or bill #...' : 'Search customer, shop or invoice #...'"
        />
      </div>
      <select v-if="activeTab === 'scanned'" v-model="statusFilter" class="select" style="width: auto; min-width: 180px">
        <option value="all">{{ store.language === 'en' ? 'All Statuses' : 'सभी स्थितियां' }}</option>
        <option value="verified">{{ store.language === 'en' ? 'Verified' : 'सही' }}</option>
        <option value="needs_review">{{ store.language === 'en' ? 'Needs Review' : 'जांच ज़रूरी' }}</option>
        <option value="calculation_error">{{ store.language === 'en' ? 'Calculation Error' : 'जोड़ में अंतर' }}</option>
        <option value="insufficient_data">{{ store.language === 'en' ? 'Insufficient Data' : 'जानकारी अधूरी' }}</option>
      </select>
    </div>

    <div v-if="loading" class="card muted">{{ store.language === 'en' ? 'Loading bills...' : 'बिल लोड हो रहे हैं...' }}</div>

    <!-- Scanned Bills Tab -->
    <template v-else-if="activeTab === 'scanned'">
      <div v-if="!filteredBills.length" class="card" style="text-align: center; padding: 2.5rem 1rem">
        <FileText :size="38" color="#b45309" style="margin-bottom: 0.5rem" />
        <h3 style="margin: 0 0 0.4rem">{{ store.language === 'en' ? 'No bills saved yet' : 'अभी कोई बिल नहीं है' }}</h3>
        <p class="muted small">{{ store.language === 'en' ? 'Scan a bill or open a sample invoice to start.' : 'शुरू करने के लिए कोई बिल स्कैन करें या उदाहरण बिल चुनें।' }}</p>
        <button class="btn btn-primary" style="margin-top: 0.5rem" @click="router.push('/scan')">
          {{ store.language === 'en' ? 'Scan First Bill' : 'पहला बिल स्कैन करें' }}
        </button>
      </div>

      <div v-else class="stack">
        <div v-for="b in filteredBills" :key="b.id" class="card bill-row">
          <div style="flex: 1; min-width: 200px">
            <div class="row" style="gap: 0.5rem">
              <strong style="font-size: 1.03rem">{{ b.shop_name || 'Untitled Bill' }}</strong>
              <span v-if="b.is_sample" class="pill pill-snapshot">Sample</span>
            </div>
            <div class="small soft" style="margin-top: 0.2rem">
              <span v-if="b.bill_number">#{{ b.bill_number }} · </span>
              <span v-if="b.bill_date">{{ b.bill_date }} · </span>
              <span>{{ b.item_count }} item(s)</span>
            </div>
            <div class="row" style="margin-top: 0.55rem">
              <StatusBadge v-if="b.latest_analysis" :status="b.latest_analysis.arithmetic_status" :prefix="store.language === 'en' ? 'Math' : 'जोड़'" />
              <StatusBadge v-if="b.latest_analysis" :status="b.latest_analysis.price_status" :prefix="store.language === 'en' ? 'Rate' : 'भाव'" />
              <span v-else class="pill pill-insufficient_data">Not Analyzed</span>
            </div>
          </div>

          <div class="bill-actions">
            <div class="bill-total">{{ formatINR(b.grand_total) }}</div>
            <div class="row">
              <button
                class="btn btn-primary btn-sm"
                @click="router.push(b.latest_analysis ? `/bills/${b.id}/analysis` : `/bills/${b.id}/review`)"
              >
                <Eye :size="15" /> {{ b.latest_analysis ? (store.language === 'en' ? 'View Report' : 'रिपोर्ट देखें') : (store.language === 'en' ? 'Review' : 'जांचें') }}
              </button>
              <button class="btn btn-danger btn-sm" @click="deleteBill(b.id)">
                <Trash2 :size="15" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </template>

    <!-- Generated Invoices Tab -->
    <template v-else>
      <div v-if="!filteredInvoices.length" class="card" style="text-align: center; padding: 2.5rem 1rem">
        <FilePlus2 :size="38" color="#b45309" style="margin-bottom: 0.5rem" />
        <h3 style="margin: 0 0 0.4rem">No generated invoices yet</h3>
        <p class="muted small">Create a digital Gold or Silver bill with QR verification and PDF sharing.</p>
        <button class="btn btn-primary" style="margin-top: 0.5rem" @click="router.push('/generate')">
          Create First Bill
        </button>
      </div>

      <div v-else class="stack">
        <div v-for="inv in filteredInvoices" :key="inv.id" class="card bill-row">
          <div style="flex: 1; min-width: 200px">
            <div class="row" style="gap: 0.5rem">
              <strong style="font-size: 1.03rem">{{ inv.customer_name }}</strong>
              <span class="pill" :class="inv.is_gst_invoice ? 'pill-verified' : 'pill-snapshot'">
                {{ inv.is_gst_invoice ? 'GST Tax Invoice' : 'Retail Receipt' }}
              </span>
              <span class="pill pill-insufficient_data">{{ inv.payment_status.toUpperCase() }}</span>
            </div>
            <div class="small soft" style="margin-top: 0.2rem">
              {{ inv.invoice_number }} · {{ inv.shop_name }} · {{ inv.invoice_date }}
            </div>
          </div>

          <div class="bill-actions">
            <div class="bill-total">{{ formatINR(inv.grand_total) }}</div>
            <div class="row">
              <button
                v-if="inv.latest_share"
                class="btn btn-secondary btn-sm"
                @click="router.push(`/invoices/verify/${inv.latest_share.share_token}`)"
              >
                <ExternalLink :size="14" /> Verify
              </button>
              <button class="btn btn-primary btn-sm" @click="downloadInvPdf(inv)">
                <Download :size="14" /> PDF
              </button>
              <button class="btn btn-danger btn-sm" @click="deleteInv(inv.id)">
                <Trash2 :size="14" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.bill-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
}
.bill-actions {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.5rem;
}
.bill-total {
  font-size: 1.25rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
}
</style>
