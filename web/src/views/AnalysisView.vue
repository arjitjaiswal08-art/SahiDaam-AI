<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, Edit3, Volume2, Square, ShieldAlert, Scale, Calculator, MessageCircle, Printer, Share2 } from 'lucide-vue-next'
import StatusBadge from '../components/StatusBadge.vue'
import BillVoiceChat from '../components/BillVoiceChat.vue'
import { api } from '../services/api'
import { store } from '../stores/appStore'
import { t, SUPPORTED_LANGUAGES } from '../i18n/messages'
import { formatINR, speakText, stopSpeaking } from '../utils/format'

const props = defineProps({ id: { type: String, required: true } })
const router = useRouter()

const loading = ref(true)
const bill = ref(null)
const analysis = ref(null)
const explaining = ref(false)
const currentExplanation = ref('')
const speaking = ref(false)
const explanationLang = ref(store.language)

const breakdownTotals = computed(() => analysis.value?.breakdown?.totals || {})
const warnings = computed(() => analysis.value?.breakdown?.warnings || [])
const comparisons = computed(() => analysis.value?.comparisons || [])

async function loadBill() {
  loading.value = true
  try {
    await store.ensureSession()
    const res = await api.getBill(props.id)
    bill.value = res.bill
    if (!res.bill.latest_analysis) {
      const an = await api.analyzeBill(props.id, store.language)
      analysis.value = an.analysis
      bill.value = an.bill
    } else {
      analysis.value = res.bill.latest_analysis
    }
    explanationLang.value = store.language
    await switchExplanationLang(store.language)
  } catch (err) {
    store.showToast(err.message)
    router.push('/history')
  } finally {
    loading.value = false
  }
}

async function switchExplanationLang(lang) {
  if (!analysis.value) return
  explanationLang.value = lang
  stopSpeaking()
  speaking.value = false
  const cached = analysis.value.explanations?.[lang]
  if (cached) {
    currentExplanation.value = cached
    return
  }
  explaining.value = true
  try {
    const res = await api.explainBill(props.id, lang)
    currentExplanation.value = res.explanation
    analysis.value.explanations = { ...(analysis.value.explanations || {}), [lang]: res.explanation }
  } catch (err) {
    currentExplanation.value = analysis.value.explanation
  } finally {
    explaining.value = false
  }
}

function toggleReadAloud() {
  if (speaking.value) {
    stopSpeaking()
    speaking.value = false
    return
  }
  speaking.value = true
  speakText(currentExplanation.value, explanationLang.value, () => {
    speaking.value = false
  })
}

function printReport() {
  window.print()
}

async function copySummary() {
  if (!bill.value || !analysis.value) return
  const shop = bill.value.shop_name || 'Jewellery Bill'
  const text = [
    `SahiDaam AI — ${shop}`,
    `Bill Total: ${formatINR(analysis.value.billed_amount)}`,
    analysis.value.expected_amount !== null ? `Calculated Sum: ${formatINR(analysis.value.expected_amount)}` : '',
    '',
    currentExplanation.value,
  ].filter(Boolean).join('\n')
  try {
    await navigator.clipboard.writeText(text)
    store.showToast(store.language === 'en' ? 'Report summary copied!' : 'रिपोर्ट कॉपी हो गई! अब WhatsApp पर शेयर कर सकते हैं।')
  } catch {
    store.showToast('Unable to copy automatically.')
  }
}

watch(() => store.language, (newLang) => {
  if (analysis.value) switchExplanationLang(newLang)
})

onMounted(loadBill)
</script>

<template>
  <div v-if="loading" class="card muted">
    {{ store.language === 'en' ? 'Analyzing bill...' : 'बिल का हिसाब व भाव जांचा जा रहा है...' }}
  </div>

  <div v-else-if="bill && analysis" class="stack">
    <!-- Top Header -->
    <div class="between">
      <div>
        <button class="btn btn-secondary btn-sm" style="margin-bottom: 0.5rem" @click="router.push('/history')">
          <ArrowLeft :size="15" /> {{ t(store.language).common.back }}
        </button>
        <h1 class="page-title">{{ bill.shop_name || (store.language === 'en' ? 'Jewellery Bill Report' : 'बिल जांच रिपोर्ट') }}</h1>
        <p class="page-subtitle">
          <span v-if="bill.bill_number">#{{ bill.bill_number }} · </span>
          <span v-if="bill.bill_date">{{ bill.bill_date }} · </span>
          <span v-if="bill.is_sample" class="pill pill-snapshot">Illustrative Sample</span>
        </p>
      </div>
      <div class="row no-print">
        <button class="btn btn-secondary btn-sm" @click="copySummary">
          <Share2 :size="15" />
          {{ store.language === 'en' ? 'Copy Summary' : 'कॉपी करें' }}
        </button>
        <button class="btn btn-secondary btn-sm" @click="printReport">
          <Printer :size="15" />
          {{ store.language === 'en' ? 'Print / PDF' : 'प्रिंट / PDF' }}
        </button>
        <button class="btn btn-secondary btn-sm" @click="router.push(`/bills/${bill.id}/review`)">
          <Edit3 :size="15" />
          {{ store.language === 'en' ? 'Edit Fields' : 'बिल सुधारें' }}
        </button>
      </div>
    </div>

    <!-- Separate Arithmetic vs Price Status Cards (PRD Section 5.4) -->
    <div class="grid-2">
      <div class="card status-card">
        <div class="between">
          <span class="soft small" style="font-weight: 700">
            <Calculator :size="15" style="vertical-align: -2px" />
            {{ store.language === 'en' ? 'Arithmetic Verification' : 'बिल के जोड़ की जांच' }}
          </span>
          <StatusBadge :status="analysis.arithmetic_status" />
        </div>
        <div class="big-num">{{ formatINR(analysis.billed_amount) }}</div>
        <div class="small muted">
          <template v-if="analysis.expected_amount !== null">
            {{ store.language === 'en' ? 'Calculated Sum:' : 'सही जोड़:' }}
            <strong>{{ formatINR(analysis.expected_amount) }}</strong>
            <span v-if="analysis.difference && Math.abs(analysis.difference) > 1">
              · {{ store.language === 'en' ? 'Difference:' : 'अंतर:' }}
              <strong style="color: var(--crimson)">{{ formatINR(analysis.difference) }}</strong>
            </span>
          </template>
          <template v-else>
            {{ store.language === 'en' ? 'Missing key numeric values to compute sum.' : 'सही जोड़ निकालने के लिए वज़न या दर की जानकारी अधूरी है।' }}
          </template>
        </div>
      </div>

      <div class="card status-card">
        <div class="between">
          <span class="soft small" style="font-weight: 700">
            <Scale :size="15" style="vertical-align: -2px" />
            {{ store.language === 'en' ? 'Market Benchmark Comparison' : 'बाज़ार भाव से तुलना' }}
          </span>
          <StatusBadge :status="analysis.price_status" />
        </div>
        <template v-if="comparisons.length && comparisons[0].reference_rate_per_g">
          <div class="big-num">
            {{ comparisons[0].difference_pct > 0 ? '+' : '' }}{{ comparisons[0].difference_pct }}%
          </div>
          <div class="small muted">
            {{ store.language === 'en' ? 'Billed' : 'बिल दर' }}:
            <strong>{{ formatINR(comparisons[0].billed_rate_per_g) }}/g</strong> vs
            {{ store.language === 'en' ? 'Ref' : 'रेफरेंस' }}:
            <strong>{{ formatINR(comparisons[0].reference_rate_per_g) }}/g</strong>
          </div>
        </template>
        <template v-else>
          <div class="big-num" style="color: var(--text-soft)">—</div>
          <div class="small muted">{{ comparisons[0]?.reason || 'No matching purity benchmark.' }}</div>
        </template>
      </div>
    </div>

    <!-- Simple AI Explanation Card with Audio Playback -->
    <div class="card explanation-card">
      <div class="between">
        <h2 class="section-title" style="margin: 0">
          {{ store.language === 'en' ? 'Simple Explanation' : 'आसान भाषा में पूरा हिसाब' }}
        </h2>
        <div class="row">
          <select class="lang-select" :value="explanationLang" @change="switchExplanationLang($event.target.value)">
            <option v-for="l in SUPPORTED_LANGUAGES" :key="l.code" :value="l.code">{{ l.label }}</option>
          </select>
          <button class="btn btn-primary btn-sm" @click="toggleReadAloud">
            <Square v-if="speaking" :size="15" />
            <Volume2 v-else :size="15" />
            {{ speaking ? t(store.language).common.stop : t(store.language).common.listen }}
          </button>
        </div>
      </div>

      <div class="explanation-text">
        {{ explaining ? t(store.language).common.loading : currentExplanation }}
      </div>
      <div class="soft small">
        Engine: <strong>{{ analysis.model_version }}</strong>
      </div>
    </div>

    <!-- Itemized Breakdown Table -->
    <div v-if="breakdownTotals.metal_value !== undefined" class="card">
      <h2 class="section-title">{{ store.language === 'en' ? 'Deterministic Calculation Breakdown' : 'पाई-पाई का हिसाब (Python Decimal)' }}</h2>
      <div class="table-wrap">
        <table class="table">
          <thead>
            <tr>
              <th>{{ store.language === 'en' ? 'Charge Component' : 'मद' }}</th>
              <th class="num">{{ store.language === 'en' ? 'Amount (₹)' : 'राशि (₹)' }}</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>{{ store.language === 'en' ? 'Metal Value (Net Weight × Rate)' : 'धातु की कीमत (नेट वज़न × भाव)' }}</td>
              <td class="num"><strong>{{ formatINR(breakdownTotals.metal_value) }}</strong></td>
            </tr>
            <tr v-if="breakdownTotals.making_charge > 0">
              <td>{{ store.language === 'en' ? 'Making Charges' : 'बनाने की मजदूरी (मेकिंग चार्ज)' }}</td>
              <td class="num">{{ formatINR(breakdownTotals.making_charge) }}</td>
            </tr>
            <tr v-if="breakdownTotals.wastage_charge > 0">
              <td>{{ store.language === 'en' ? 'Wastage Charges' : 'वेस्टेज चार्ज' }}</td>
              <td class="num">{{ formatINR(breakdownTotals.wastage_charge) }}</td>
            </tr>
            <tr v-if="breakdownTotals.stone_charge > 0">
              <td>{{ store.language === 'en' ? 'Stone / Other Charges' : 'नग / स्टोन व अन्य चार्ज' }}</td>
              <td class="num">{{ formatINR(breakdownTotals.stone_charge) }}</td>
            </tr>
            <tr v-if="breakdownTotals.discount > 0">
              <td>{{ store.language === 'en' ? 'Discount' : 'छूट (डिस्काउंट)' }}</td>
              <td class="num" style="color: var(--emerald)">-{{ formatINR(breakdownTotals.discount) }}</td>
            </tr>
            <tr>
              <td>{{ store.language === 'en' ? 'Taxable Subtotal' : 'कर-योग्य कुल (टैक्स से पहले)' }}</td>
              <td class="num">{{ formatINR(breakdownTotals.subtotal_before_tax) }}</td>
            </tr>
            <tr>
              <td>{{ store.language === 'en' ? 'Tax / GST' : 'टैक्स / GST' }}</td>
              <td class="num">{{ formatINR(breakdownTotals.tax_amount) }}</td>
            </tr>
            <tr style="background: var(--surface-warm)">
              <td><strong>{{ store.language === 'en' ? 'Expected Total (Calculated)' : 'सही कुल जोड़ (गणना से)' }}</strong></td>
              <td class="num"><strong>{{ formatINR(breakdownTotals.expected_amount) }}</strong></td>
            </tr>
            <tr>
              <td><strong>{{ store.language === 'en' ? 'Printed Bill Total' : 'बिल पर लिखा कुल अमाउंट' }}</strong></td>
              <td class="num"><strong>{{ formatINR(breakdownTotals.billed_amount) }}</strong></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Reference Source Disclosure -->
    <div v-for="(c, idx) in comparisons" :key="idx" class="card card-warm">
      <div class="between">
        <strong>{{ c.description }} ({{ c.purity || '—' }})</strong>
        <span class="pill pill-snapshot">
          {{ c.is_live ? 'Live Feed' : 'Cached Snapshot (Excl. GST & Making)' }}
        </span>
      </div>
      <div v-if="c.reference_rate_per_g" class="stack small" style="margin-top: 0.6rem; gap: 0.3rem">
        <div>
          <strong>{{ store.language === 'en' ? 'Source:' : 'स्रोत:' }}</strong> {{ c.source_name }} ·
          <strong>{{ store.language === 'en' ? 'Location:' : 'स्थान:' }}</strong> {{ c.location }}
        </div>
        <div>
          <strong>{{ store.language === 'en' ? 'Observed At:' : 'भाव समय:' }}</strong> {{ c.observed_at_ist }}
        </div>
        <div v-if="c.is_purity_adjusted" class="amber-note">
          {{ store.language === 'en'
            ? 'Purity Note: 925 Sterling Silver is compared against a 92.5% purity-adjusted estimate of Silver 999.'
            : 'शुद्धता नोट: 925 चांदी की तुलना 999 चांदी के 92.5% अनुमानित भाव से की गई है।' }}
        </div>
      </div>
      <div v-else class="small muted" style="margin-top: 0.4rem">{{ c.reason }}</div>
    </div>

    <!-- Warnings if any -->
    <div v-if="warnings.length" class="banner">
      <ShieldAlert :size="18" style="flex-shrink: 0; margin-top: 2px" />
      <ul style="margin: 0; padding-left: 1.1rem">
        <li v-for="(w, i) in warnings" :key="i">{{ w }}</li>
      </ul>
    </div>

    <!-- Ask AI Drawer Embedded -->
    <div class="card no-print">
      <h2 class="section-title">
        <MessageCircle :size="19" color="#b45309" />
        {{ store.language === 'en' ? 'Ask SahiDaam AI About This Bill' : 'इस बिल पर AI से सवाल पूछें (बोलकर या लिखकर)' }}
      </h2>
      <BillVoiceChat :bill-id="bill.id" compact />
    </div>

    <!-- Honest Disclaimer -->
    <div class="banner banner-info">
      <ShieldAlert :size="18" style="flex-shrink: 0; margin-top: 2px" />
      <div>
        {{ store.language === 'en'
          ? 'Transparency Notice: SahiDaam AI separates arithmetic verification from market-rate comparison. A price difference can reflect local margins, design work, or regional supply — it does not automatically mean dishonesty. Physical metal purity can only be confirmed via BIS Hallmark / HUID verification.'
          : 'महत्वपूर्ण सूचना: हम बिल के जोड़ की जांच को बाज़ार भाव की तुलना से अलग रखते हैं। भाव में अंतर स्थानीय बाजार या डिज़ाइन के कारण हो सकता है — इसे सीधे धोखा न मानें। असली शुद्धता की पुष्टि केवल BIS हॉलमार्क (HUID) से होती है।' }}
      </div>
    </div>
  </div>
</template>

<style scoped>
.status-card {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}
.big-num {
  font-size: 1.9rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
}
.explanation-card {
  background: linear-gradient(180deg, #fffdf8 0%, #fff8eb 100%);
  border-color: #e6c486;
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}
.explanation-text {
  white-space: pre-line;
  font-size: 1.03rem;
  line-height: 1.72;
  color: #291c0e;
  font-weight: 500;
}
.amber-note {
  color: #92400e;
  font-weight: 600;
}
</style>
