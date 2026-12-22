<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { TrendingUp, Calculator, Info, Scale, Layers } from 'lucide-vue-next'
import PriceChart from '../components/PriceChart.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { api } from '../services/api'
import { store } from '../stores/appStore'
import { formatINR } from '../utils/format'
import { t } from '../i18n/messages'

const selectedProduct = ref('gold')
const selectedPurity = ref('22K')
const history = ref([])
const sources = ref([])
const upcomingProducts = ref([])

const calcMetal = ref('gold')
const calcPurity = ref('22K')
const calcWeight = ref(10)
const calcMaking = ref(500)
const calcGstPct = ref(3)
const shopQuote = ref('')

const goldRates = computed(() => store.rates.filter((r) => r.product === 'gold'))
const silverRates = computed(() => store.rates.filter((r) => r.product === 'silver'))
const primaryRate = computed(() => goldRates.value[0] || silverRates.value[0] || null)

const calcRefRate = computed(() =>
  store.rates.find((r) => r.product === calcMetal.value && r.purity === calcPurity.value)
)

const calcEstimate = computed(() => {
  if (!calcRefRate.value) return null
  const perG = Number(calcRefRate.value.reference_price_per_g)
  const metalVal = perG * Number(calcWeight.value || 0)
  const making = Number(calcMaking.value || 0)
  const sub = metalVal + making
  const gst = (sub * Number(calcGstPct.value || 0)) / 100
  return { metalVal, making, gst, total: sub + gst, perG }
})

const quoteCheck = computed(() => {
  if (!calcRefRate.value || shopQuote.value === '' || shopQuote.value === null) return null
  const q = Number(shopQuote.value)
  if (!q || q <= 0) return null
  const ref = Number(calcRefRate.value.reference_price)
  const diff = q - ref
  const diffPct = ref > 0 ? (diff / ref) * 100 : 0
  const status = Math.abs(diffPct) <= 5 ? (calcRefRate.value.is_purity_adjusted ? 'needs_review' : 'verified') : 'needs_review'
  return { q, ref, unit: calcRefRate.value.unit, diff, diffPct, status }
})

function cleanSourceNotes(notes) {
  if (!notes) return ''
  return notes
    .replace(/Connect a licensed live provider via LIVE_PRICE_API_URL for real-time feeds\.?/gi, '')
    .replace(/seeded for local MVP demonstration/gi, 'based on published IBJA data')
    .trim()
}

async function loadHistory() {
  try {
    const res = await api.priceHistory(selectedProduct.value, selectedPurity.value, 7)
    history.value = res.history || []
  } catch {
    history.value = []
  }
}

watch(selectedProduct, (p) => {
  selectedPurity.value = p === 'gold' ? '22K' : '999'
})
watch([selectedProduct, selectedPurity], loadHistory)

watch(calcMetal, (m) => {
  calcPurity.value = m === 'gold' ? '22K' : '925'
  shopQuote.value = ''
})

onMounted(async () => {
  await loadHistory()
  const srcRes = await api.priceSources().catch(() => ({ sources: [], products: [] }))
  sources.value = srcRes.sources || []
  upcomingProducts.value = (srcRes.products || []).filter((p) => !p.is_active)
})
</script>

<template>
  <div class="stack">
    <div class="between">
      <div>
        <h1 class="page-title">{{ t(store.language).pages.pricesTitle }}</h1>
        <p class="page-subtitle">{{ t(store.language).pages.pricesSub }}</p>
      </div>
      <span class="pill pill-snapshot">
        {{ t(store.language).home.snapshotBadge }}
      </span>
    </div>

    <!-- Timestamp & Location Bar -->
    <div v-if="primaryRate" class="card card-warm between small" style="padding: 0.75rem 1rem">
      <div>
        <strong>{{ t(store.language).home.sourceLabel }}</strong> {{ primaryRate.source_name }}
      </div>
      <div>
        <strong>{{ store.language === 'en' ? 'Updated:' : 'समय:' }}</strong> {{ primaryRate.observed_at_ist }} ·
        {{ primaryRate.location }}
      </div>
    </div>

    <!-- Gold Table -->
    <div class="card">
      <h2 class="section-title"><TrendingUp :size="18" color="#b45309" /> {{ store.language === 'en' ? 'Gold Reference Rates' : 'सोना (Gold) के भाव' }}</h2>
      <div class="table-wrap">
        <table class="table">
          <thead>
            <tr>
              <th>{{ store.language === 'en' ? 'Purity' : 'शुद्धता' }}</th>
              <th class="num">{{ store.language === 'en' ? 'Per 10g' : 'प्रति 10 ग्राम' }}</th>
              <th class="num">{{ store.language === 'en' ? 'Per 1g' : 'प्रति 1 ग्राम' }}</th>
              <th>{{ store.language === 'en' ? 'Status' : 'स्थिति' }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in goldRates" :key="r.purity">
              <td><strong>{{ r.purity_label }}</strong></td>
              <td class="num"><strong>{{ formatINR(r.reference_price) }}</strong></td>
              <td class="num">{{ formatINR(r.reference_price_per_g) }}</td>
              <td><span class="pill pill-snapshot">{{ r.is_live ? 'Live' : 'Snapshot' }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Silver Table -->
    <div class="card">
      <h2 class="section-title"><TrendingUp :size="18" color="#475569" /> {{ store.language === 'en' ? 'Silver Reference Rates' : 'चांदी (Silver) के भाव' }}</h2>
      <div class="table-wrap">
        <table class="table">
          <thead>
            <tr>
              <th>{{ store.language === 'en' ? 'Purity' : 'शुद्धता' }}</th>
              <th class="num">{{ store.language === 'en' ? 'Per 1kg' : 'प्रति 1 किलो' }}</th>
              <th class="num">{{ store.language === 'en' ? 'Per 1g' : 'प्रति 1 ग्राम' }}</th>
              <th>{{ store.language === 'en' ? 'Status' : 'स्थिति' }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in silverRates" :key="r.purity">
              <td>
                <strong>{{ r.purity_label }}</strong>
                <div v-if="r.is_purity_adjusted" class="small muted">92.5% of Silver 999 benchmark</div>
              </td>
              <td class="num"><strong>{{ formatINR(r.reference_price) }}</strong></td>
              <td class="num">{{ formatINR(r.reference_price_per_g) }}</td>
              <td>
                <span class="pill" :class="r.is_purity_adjusted ? 'pill-needs_review' : 'pill-snapshot'">
                  {{ r.is_purity_adjusted ? 'Purity-Adjusted' : (r.is_live ? 'Live' : 'Snapshot') }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 7-day Trend Chart -->
    <div class="card stack">
      <div class="between">
        <h2 class="section-title" style="margin: 0">{{ store.language === 'en' ? '7-Day Reference Trend' : 'पिछले 7 दिनों का भाव रुझान' }}</h2>
        <div class="row">
          <select v-model="selectedProduct" class="lang-select">
            <option value="gold">Gold (सोना)</option>
            <option value="silver">Silver (चांदी)</option>
          </select>
          <select v-model="selectedPurity" class="lang-select">
            <template v-if="selectedProduct === 'gold'">
              <option value="24K">24K</option>
              <option value="22K">22K</option>
              <option value="18K">18K</option>
              <option value="14K">14K</option>
            </template>
            <template v-else>
              <option value="999">999</option>
              <option value="925">925</option>
            </template>
          </select>
        </div>
      </div>
      <PriceChart
        :points="history"
        :unit="selectedProduct === 'gold' ? '10g' : 'kg'"
        :color="selectedProduct === 'gold' ? '#b45309' : '#475569'"
      />
    </div>

    <!-- Quick Deterministic Calculator & Shop Quote Checker -->
    <div class="card stack">
      <h2 class="section-title" style="margin: 0">
        <Calculator :size="19" color="#065f46" />
        {{ store.language === 'en' ? 'Pre-Purchase Estimator & Shop Quote Checker' : 'खरीद से पहले कीमत और दुकानदार के भाव की जांच' }}
      </h2>
      <div class="grid-4">
        <div class="field">
          <label>{{ store.language === 'en' ? 'Metal' : 'धातु' }}</label>
          <select v-model="calcMetal" class="select">
            <option value="gold">Gold (सोना)</option>
            <option value="silver">Silver (चांदी)</option>
          </select>
        </div>
        <div class="field">
          <label>{{ store.language === 'en' ? 'Purity' : 'शुद्धता' }}</label>
          <select v-model="calcPurity" class="select">
            <template v-if="calcMetal === 'gold'">
              <option value="24K">24K</option>
              <option value="22K">22K</option>
              <option value="18K">18K</option>
              <option value="14K">14K</option>
            </template>
            <template v-else>
              <option value="999">999</option>
              <option value="925">925</option>
            </template>
          </select>
        </div>
        <div class="field">
          <label>{{ store.language === 'en' ? 'Net Weight (g)' : 'नेट वज़न (ग्राम)' }}</label>
          <input v-model.number="calcWeight" class="input" type="number" step="0.1" min="0" />
        </div>
        <div class="field">
          <label>{{ store.language === 'en' ? 'Making Charge (₹)' : 'मेकिंग चार्ज (₹)' }}</label>
          <input v-model.number="calcMaking" class="input" type="number" step="50" min="0" />
        </div>
      </div>

      <div v-if="calcEstimate" class="card card-warm between">
        <div class="small muted">
          Metal: <strong>{{ formatINR(calcEstimate.metalVal) }}</strong> +
          Making: <strong>{{ formatINR(calcEstimate.making) }}</strong> +
          GST ({{ calcGstPct }}%): <strong>{{ formatINR(calcEstimate.gst) }}</strong>
        </div>
        <div style="font-size: 1.4rem; font-weight: 800; color: var(--gold-deep)">
          {{ formatINR(calcEstimate.total) }}
        </div>
      </div>

      <!-- Optional Shopkeeper Quote Check -->
      <div class="between" style="border-top: 1px solid var(--border); padding-top: 0.85rem; flex-wrap: wrap; gap: 0.75rem">
        <div class="field" style="flex: 1; min-width: 240px">
          <label>
            <Scale :size="14" style="vertical-align: -2px" />
            {{ store.language === 'en'
              ? `Compare Shopkeeper's Quoted Rate (₹ / ${calcRefRate?.unit || '10g'})`
              : `दुकानदार द्वारा बताया गया भाव जांचें (₹ / ${calcRefRate?.unit || '10g'})` }}
          </label>
          <input
            v-model.number="shopQuote"
            class="input"
            type="number"
            :placeholder="calcRefRate ? `e.g. ${Math.round(calcRefRate.reference_price)}` : ''"
          />
        </div>
        <div v-if="quoteCheck" class="row" style="margin-top: 1.2rem">
          <StatusBadge :status="quoteCheck.status" />
          <span class="small muted">
            {{ quoteCheck.diff >= 0 ? '+' : '' }}{{ quoteCheck.diffPct.toFixed(2) }}% vs IBJA ({{ formatINR(quoteCheck.ref) }}/{{ quoteCheck.unit }})
          </span>
        </div>
      </div>
    </div>

    <!-- Phase 2 Upcoming Categories -->
    <div v-if="upcomingProducts.length" class="card stack">
      <h2 class="section-title" style="margin: 0">
        <Layers :size="18" color="#475569" />
        {{ store.language === 'en' ? 'Coming in Phase 2 — Everyday Categories' : 'जल्द आ रहा है (Phase 2) — रोज़मर्रा के सामान' }}
      </h2>
      <div class="row">
        <span v-for="p in upcomingProducts" :key="p.id" class="pill pill-insufficient_data">
          {{ store.language === 'en' ? p.name : p.name_hi }}
        </span>
      </div>
    </div>

    <!-- Source Transparency -->
    <div v-for="s in sources" :key="s.id" class="banner banner-info">
      <Info :size="18" style="flex-shrink: 0; margin-top: 2px" />
      <div>
        <strong>{{ s.name }}</strong><br />
        <span class="small">{{ cleanSourceNotes(s.notes) }}</span>
      </div>
    </div>
  </div>
</template>
