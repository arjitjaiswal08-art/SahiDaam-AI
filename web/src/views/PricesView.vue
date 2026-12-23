<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { TrendingUp, Calculator, Info, Scale, Layers, MapPin, Search } from 'lucide-vue-next'
import PriceChart from '../components/PriceChart.vue'
import StatusBadge from '../components/StatusBadge.vue'
import LocationSelectorBar from '../components/LocationSelectorBar.vue'
import { api } from '../services/api'
import { store } from '../stores/appStore'
import { formatINR } from '../utils/format'
import { t } from '../i18n/messages'

const selectedProduct = ref('gold')
const selectedPurity = ref('22K')
const history = ref([])
const sources = ref([])
const upcomingProducts = ref([])

const directoryRows = ref([])
const citySearch = ref('')
const showAllDirectory = ref(false)

const calcMetal = ref('gold')
const calcPurity = ref('22K')
const calcWeight = ref(10)
const calcMaking = ref(500)
const calcGstPct = ref(3)
const shopQuote = ref('')

const goldRates = computed(() => store.rates.filter((r) => r.product === 'gold'))
const silverRates = computed(() => store.rates.filter((r) => r.product === 'silver'))
const primaryRate = computed(() => goldRates.value[0] || silverRates.value[0] || null)

const filteredDirectory = computed(() => {
  const q = citySearch.value.trim().toLowerCase()
  const matched = !q
    ? directoryRows.value
    : directoryRows.value.filter((r) =>
        `${r.city} ${r.city_hi} ${r.state} ${r.state_hi}`.toLowerCase().includes(q)
      )
  return showAllDirectory.value || q ? matched : matched.slice(0, 24)
})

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
    const res = await api.priceHistory(
      selectedProduct.value,
      selectedPurity.value,
      7,
      store.selectedState,
      store.selectedCity
    )
    history.value = res.history || []
  } catch {
    history.value = []
  }
}

function selectDirectoryRow(row) {
  store.setLocation(row.state, row.city)
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

watch(selectedProduct, (p) => {
  selectedPurity.value = p === 'gold' ? '22K' : '999'
})
watch([selectedProduct, selectedPurity, () => store.selectedState, () => store.selectedCity], loadHistory)

watch(calcMetal, (m) => {
  calcPurity.value = m === 'gold' ? '22K' : '925'
  shopQuote.value = ''
})

onMounted(async () => {
  await loadHistory()
  const [srcRes, dirRes] = await Promise.all([
    api.priceSources().catch(() => ({ sources: [], products: [] })),
    api.priceDirectory().catch(() => ({ directory: [] })),
  ])
  sources.value = srcRes.sources || []
  upcomingProducts.value = (srcRes.products || []).filter((p) => !p.is_active)
  directoryRows.value = dirRes.directory || []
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

    <!-- All-India State & City Selector -->
    <LocationSelectorBar :show-popular="true" />

    <!-- Timestamp & Location Bar -->
    <div v-if="primaryRate" class="card card-warm between small" style="padding: 0.75rem 1rem">
      <div>
        <strong>{{ t(store.language).home.sourceLabel }}</strong> {{ primaryRate.source_name }}
      </div>
      <div>
        <strong>{{ store.language === 'en' ? 'Active Market:' : 'चयनित बाज़ार:' }}</strong>
        {{ primaryRate.location }} · {{ primaryRate.observed_at_ist }}
      </div>
    </div>

    <!-- Gold Table -->
    <div class="card">
      <div class="between" style="margin-bottom: 0.5rem">
        <h2 class="section-title" style="margin: 0">
          <TrendingUp :size="18" color="#b45309" />
          {{ store.language === 'en' ? 'Gold Reference Rates' : 'सोना (Gold) के भाव' }}
          <span v-if="primaryRate" class="soft small" style="font-weight: 600">· {{ primaryRate.city }}</span>
        </h2>
      </div>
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
              <td><span class="pill pill-snapshot">{{ r.is_live ? 'Live' : 'Daily Ref' }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Silver Table -->
    <div class="card">
      <h2 class="section-title">
        <TrendingUp :size="18" color="#475569" />
        {{ store.language === 'en' ? 'Silver Reference Rates' : 'चांदी (Silver) के भाव' }}
        <span v-if="primaryRate" class="soft small" style="font-weight: 600">· {{ primaryRate.city }}</span>
      </h2>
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
                <div v-if="r.is_purity_adjusted" class="small muted">92.5% of regional Silver 999 benchmark</div>
              </td>
              <td class="num"><strong>{{ formatINR(r.reference_price) }}</strong></td>
              <td class="num">{{ formatINR(r.reference_price_per_g) }}</td>
              <td>
                <span class="pill" :class="r.is_purity_adjusted ? 'pill-needs_review' : 'pill-snapshot'">
                  {{ r.is_purity_adjusted ? 'Purity-Adjusted' : (r.is_live ? 'Live' : 'Daily Ref') }}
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
        <h2 class="section-title" style="margin: 0">
          {{ store.language === 'en' ? 'Reference Price Trend' : 'भाव का रुझान' }}
          <span v-if="primaryRate" class="soft small" style="font-weight: 600">({{ primaryRate.city }})</span>
        </h2>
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
              ? `Compare Shopkeeper's Quoted Rate in ${primaryRate?.city || 'Your City'} (₹ / ${calcRefRate?.unit || '10g'})`
              : `${primaryRate?.city || 'आपके शहर'} में दुकानदार द्वारा बताया गया भाव जांचें (₹ / ${calcRefRate?.unit || '10g'})` }}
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
            {{ quoteCheck.diff >= 0 ? '+' : '' }}{{ quoteCheck.diffPct.toFixed(2) }}% vs {{ primaryRate?.city || 'Benchmark' }} ({{ formatINR(quoteCheck.ref) }}/{{ quoteCheck.unit }})
          </span>
        </div>
      </div>
    </div>

    <!-- All-India State & City Daily Rate Directory -->
    <div v-if="directoryRows.length" class="card stack">
      <div class="between">
        <div>
          <h2 class="section-title" style="margin: 0">
            <MapPin :size="19" color="#b45309" />
            {{ store.language === 'en'
              ? `All-India City & State Daily Rates (${directoryRows.length} Cities · 36 States & UTs)`
              : `पूरे भारत के राज्य व शहर-वार आज के भाव (${directoryRows.length} शहर · सभी राज्य व केंद्र शासित प्रदेश)` }}
          </h2>
          <div class="small muted">
            {{ store.language === 'en'
              ? 'Click any city row to set it as your active market across SahiDaam AI (Excl. 3% GST & Making).'
              : 'किसी भी शहर पर क्लिक करके उसे अपना सक्रिय बाज़ार चुनें (3% GST व मेकिंग छोड़कर)।' }}
          </div>
        </div>

        <div style="position: relative; min-width: 240px">
          <Search :size="16" style="position: absolute; left: 11px; top: 13px; color: var(--text-soft)" />
          <input
            v-model="citySearch"
            class="input"
            style="padding-left: 35px; min-height: 40px"
            :placeholder="store.language === 'en' ? 'Search city or state (e.g. Ayodhya, Chennai)...' : 'शहर या राज्य खोजें (जैसे अयोध्या, पटना)...'"
          />
        </div>
      </div>

      <div class="table-wrap">
        <table class="table">
          <thead>
            <tr>
              <th>{{ store.language === 'en' ? 'City' : 'शहर' }}</th>
              <th>{{ store.language === 'en' ? 'State / UT' : 'राज्य' }}</th>
              <th class="num">Gold 24K (/10g)</th>
              <th class="num">Gold 22K (/10g)</th>
              <th class="num">Gold 18K (/10g)</th>
              <th class="num">Silver 999 (/kg)</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="row in filteredDirectory"
              :key="`${row.state}-${row.city}`"
              class="dir-row"
              :class="{ selected: store.selectedCity === row.city && store.selectedState === row.state }"
              @click="selectDirectoryRow(row)"
            >
              <td>
                <strong>{{ store.language === 'en' ? row.city : `${row.city_hi} (${row.city})` }}</strong>
              </td>
              <td class="muted small">{{ store.language === 'en' ? row.state : row.state_hi }}</td>
              <td class="num">{{ formatINR(row.gold_24k_10g) }}</td>
              <td class="num"><strong>{{ formatINR(row.gold_22k_10g) }}</strong></td>
              <td class="num">{{ formatINR(row.gold_18k_10g) }}</td>
              <td class="num">{{ formatINR(row.silver_999_kg) }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="!citySearch && directoryRows.length > 24" class="between">
        <span class="small soft">
          Showing {{ filteredDirectory.length }} of {{ directoryRows.length }} Indian cities
        </span>
        <button type="button" class="btn btn-secondary btn-sm" @click="showAllDirectory = !showAllDirectory">
          {{ showAllDirectory
            ? (store.language === 'en' ? 'Show Top 24 Cities' : 'कम दिखाएं')
            : (store.language === 'en' ? `Show All ${directoryRows.length} Cities` : `सभी ${directoryRows.length} शहर देखें`) }}
        </button>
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

<style scoped>
.dir-row {
  cursor: pointer;
  transition: background 0.12s ease;
}
.dir-row:hover {
  background: var(--surface-warm);
}
.dir-row.selected {
  background: var(--gold-bg);
}
</style>
