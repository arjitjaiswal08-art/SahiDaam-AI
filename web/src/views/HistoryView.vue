<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { FileText, Trash2, Eye, Plus, Search } from 'lucide-vue-next'
import StatusBadge from '../components/StatusBadge.vue'
import { api } from '../services/api'
import { store } from '../stores/appStore'
import { formatINR } from '../utils/format'

const router = useRouter()
const loading = ref(true)
const search = ref('')
const statusFilter = ref('all')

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
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="stack">
    <div class="between">
      <div>
        <h1 class="page-title">{{ store.language === 'en' ? 'My Saved Bills' : 'मेरे सहेजे गए बिल' }}</h1>
        <p class="page-subtitle">
          {{ store.language === 'en'
            ? 'Revisit past purchase explanations, compare totals, or delete your documents anytime.'
            : 'पुराने बिलों का हिसाब दोबारा देखें या अपनी फाइलें कभी भी हटाएं।' }}
        </p>
      </div>
      <button class="btn btn-primary" @click="router.push('/scan')">
        <Plus :size="18" /> {{ store.language === 'en' ? 'New Scan' : 'नया बिल स्कैन' }}
      </button>
    </div>

    <div class="row">
      <div style="position: relative; flex: 1; min-width: 200px">
        <Search :size="17" style="position: absolute; left: 12px; top: 13px; color: var(--text-soft)" />
        <input
          v-model="search"
          class="input"
          style="padding-left: 38px"
          :placeholder="store.language === 'en' ? 'Search shop name or bill #...' : 'दुकान का नाम या बिल नंबर खोजें...'"
        />
      </div>
      <select v-model="statusFilter" class="select" style="width: auto; min-width: 180px">
        <option value="all">{{ store.language === 'en' ? 'All Statuses' : 'सभी स्थितियां' }}</option>
        <option value="verified">{{ store.language === 'en' ? 'Verified' : 'सही' }}</option>
        <option value="needs_review">{{ store.language === 'en' ? 'Needs Review' : 'जांच ज़रूरी' }}</option>
        <option value="calculation_error">{{ store.language === 'en' ? 'Calculation Error' : 'जोड़ में अंतर' }}</option>
        <option value="insufficient_data">{{ store.language === 'en' ? 'Insufficient Data' : 'जानकारी अधूरी' }}</option>
      </select>
    </div>

    <div v-if="loading" class="card muted">{{ store.language === 'en' ? 'Loading bills...' : 'बिल लोड हो रहे हैं...' }}</div>

    <div v-else-if="!filteredBills.length" class="card" style="text-align: center; padding: 2.5rem 1rem">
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
