<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { TrendingUp, Calculator, Info } from 'lucide-vue-next'
import PriceChart from '../components/PriceChart.vue'
import { api } from '../services/api'
import { store } from '../stores/appStore'
import { formatINR } from '../utils/format'

const selectedProduct = ref('gold')
const selectedPurity = ref('22K')
const history = ref([])
const sources = ref([])

const calcMetal = ref('gold')
const calcPurity = ref('22K')
const calcWeight = ref(10)
const calcMaking = ref(500)
const calcGstPct = ref(3)

const goldRates = computed(() => store.rates.filter((r) => r.product === 'gold'))
const silverRates = computed(() => store.rates.filter((r) => r.product === 'silver'))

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
})

onMounted(async () => {
  await loadHistory()
  const srcRes = await api.priceSources().catch(() => ({ sources: [] }))
  sources.value = srcRes.sources || []
})
</script>

<template>
  <div class="stack">
    <div class="between">
      <div>
        <h1 class="page-title">{{ store.language === 'en' ? 'Market Reference Prices' : 'बाजार रेफरेंस भाव' }}</h1>
        <p class="page-subtitle">
          {{ store.language === 'en'
            ? 'Gold & Silver benchmark rates with purity, unit, source, and IST timestamp.'
            : 'सोना और चांदी के शुद्धता-वार रेफरेंस भाव, स्रोत और समय सहित।' }}
        </p>
      </div>
      <span class="pill pill-snapshot">
        {{ store.language === 'en' ? 'Benchmark Snapshot · Excl. GST & Making' : 'रेफरेंस स्नैपशॉट · GST व मेकिंग छोड़कर' }}
      </span>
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

    <!-- Quick Deterministic Calculator -->
    <div class="card stack">
      <h2 class="section-title" style="margin: 0">
        <Calculator :size="19" color="#065f46" />
        {{ store.language === 'en' ? 'Quick Price Estimate Calculator' : 'खरीद से पहले अनुमानित कीमत निकालें' }}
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
    </div>

    <!-- Source Transparency -->
    <div v-for="s in sources" :key="s.id" class="banner banner-info">
      <Info :size="18" style="flex-shrink: 0; margin-top: 2px" />
      <div>
        <strong>{{ s.name }}</strong><br />
        <span class="small">{{ s.notes }}</span>
      </div>
    </div>
  </div>
</template>
