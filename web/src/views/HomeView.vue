<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Camera, TrendingUp, MessageCircle, FileText, Globe, ShieldCheck, ArrowRight, Sparkles } from 'lucide-vue-next'
import { store } from '../stores/appStore'
import { api } from '../services/api'
import { t } from '../i18n/messages'
import { formatINR } from '../utils/format'

const router = useRouter()
const labels = computed(() => t(store.language))
const busySample = ref(null)

const findRate = (product, purity) =>
  store.rates.find((r) => r.product === product && r.purity === purity)

const gold24 = computed(() => findRate('gold', '24K'))
const gold22 = computed(() => findRate('gold', '22K'))
const silver999 = computed(() => findRate('silver', '999'))
const silver925 = computed(() => findRate('silver', '925'))

async function trySample(sampleId) {
  busySample.value = sampleId
  try {
    await store.ensureSession()
    const res = await api.createSample(sampleId, true, store.language)
    router.push(`/bills/${res.bill.id}/analysis`)
  } catch (err) {
    store.showToast(err.message)
  } finally {
    busySample.value = null
  }
}

function badgeClassFor(id) {
  if (id === 'silver_anklet_verified') return 'pill-verified'
  if (id === 'gold_22k_necklace') return 'pill-needs_review'
  if (id === 'gold_18k_calc_error') return 'pill-calculation_error'
  return 'pill-insufficient_data'
}
</script>

<template>
  <div class="stack">
    <!-- Hero Card -->
    <section class="hero">
      <div class="hero-content">
        <div class="hero-badge">
          <ShieldCheck :size="15" />
          {{ store.language === 'en' ? 'Independent Consumer Utility · Gold & Silver MVP' : 'स्वतंत्र ग्राहक सहायता · सोना व चांदी MVP' }}
        </div>
        <h1>{{ labels.home.greeting }}</h1>
        <p>{{ labels.home.heroDesc }}</p>
        <div class="row" style="margin-top: 1.1rem">
          <button class="btn btn-primary" @click="router.push('/scan')">
            <Camera :size="20" />
            {{ labels.home.scanCta }}
          </button>
          <button
            class="btn btn-secondary"
            :disabled="busySample !== null"
            @click="trySample('silver_anklet_verified')"
          >
            <Sparkles :size="18" />
            {{ labels.home.sampleCta }}
          </button>
        </div>
      </div>
    </section>

    <!-- Live / Snapshot Market Rates -->
    <section class="stack">
      <div class="between">
        <h2 class="section-title" style="margin: 0">
          <TrendingUp :size="19" color="#b45309" />
          {{ labels.home.ratesTitle }}
        </h2>
        <span v-if="gold22" class="pill pill-snapshot">
          {{ gold22.is_live ? labels.home.liveBadge : labels.home.snapshotBadge }}
        </span>
      </div>

      <div class="grid-4">
        <div class="card rate-card" @click="router.push('/prices')">
          <div class="rate-label">{{ labels.home.gold24 }}</div>
          <div class="rate-val">{{ formatINR(gold24?.reference_price) }}</div>
          <div class="soft small">{{ labels.home.per10g }}</div>
        </div>
        <div class="card rate-card highlight" @click="router.push('/prices')">
          <div class="rate-label">{{ labels.home.gold22 }}</div>
          <div class="rate-val">{{ formatINR(gold22?.reference_price) }}</div>
          <div class="soft small">{{ labels.home.per10g }}</div>
        </div>
        <div class="card rate-card" @click="router.push('/prices')">
          <div class="rate-label">{{ labels.home.silver999 }}</div>
          <div class="rate-val">{{ formatINR(silver999?.reference_price) }}</div>
          <div class="soft small">{{ labels.home.perKg }}</div>
        </div>
        <div class="card rate-card" @click="router.push('/prices')">
          <div class="rate-label">{{ labels.home.silver925 }}</div>
          <div class="rate-val">{{ formatINR(silver925?.reference_price) }}</div>
          <div class="soft small">{{ labels.home.perKg }}</div>
        </div>
      </div>

      <div v-if="gold22" class="soft small">
        {{ store.language === 'en' ? 'Source:' : 'स्रोत:' }}
        <strong>{{ gold22.source_name }}</strong> · {{ gold22.observed_at_ist }}
      </div>
    </section>

    <!-- How It Works -->
    <section class="stack">
      <h2 class="section-title" style="margin: 0">{{ labels.home.howTitle }}</h2>
      <div class="grid-3">
        <div class="card how-card">
          <div class="how-icon amber"><Camera :size="20" /></div>
          <div class="how-title">{{ labels.home.step1Title }}</div>
          <div class="small muted">{{ labels.home.step1Desc }}</div>
        </div>
        <div class="card how-card">
          <div class="how-icon emerald"><ShieldCheck :size="20" /></div>
          <div class="how-title">{{ labels.home.step2Title }}</div>
          <div class="small muted">{{ labels.home.step2Desc }}</div>
        </div>
        <div class="card how-card">
          <div class="how-icon gold"><MessageCircle :size="20" /></div>
          <div class="how-title">{{ labels.home.step3Title }}</div>
          <div class="small muted">{{ labels.home.step3Desc }}</div>
        </div>
      </div>
    </section>

    <!-- Quick Action Tiles -->
    <section>
      <h2 class="section-title">{{ labels.home.quickActions }}</h2>
      <div class="grid-4">
        <button class="action-tile" @click="router.push('/prices')">
          <div class="tile-icon amber"><TrendingUp :size="22" /></div>
          <span>{{ labels.nav.prices }}</span>
        </button>
        <button class="action-tile" @click="router.push('/ask')">
          <div class="tile-icon emerald"><MessageCircle :size="22" /></div>
          <span>{{ labels.nav.ai }}</span>
        </button>
        <button class="action-tile" @click="router.push('/history')">
          <div class="tile-icon slate"><FileText :size="22" /></div>
          <span>{{ labels.nav.history }}</span>
        </button>
        <button class="action-tile" @click="router.push('/profile')">
          <div class="tile-icon gold"><Globe :size="22" /></div>
          <span>{{ store.language === 'en' ? 'Language & Settings' : 'भाषा व सेटिंग' }}</span>
        </button>
      </div>
    </section>

    <!-- Instant Sample Bills -->
    <section class="stack">
      <div class="between">
        <h2 class="section-title" style="margin: 0">{{ labels.home.samplesTitle }}</h2>
        <button class="btn btn-secondary btn-sm" @click="router.push('/scan')">
          {{ store.language === 'en' ? 'All options' : 'सभी विकल्प' }} <ArrowRight :size="15" />
        </button>
      </div>
      <div class="grid-2">
        <button
          v-for="s in store.samples"
          :key="s.id"
          class="card sample-card"
          :disabled="busySample !== null"
          @click="trySample(s.id)"
        >
          <div class="between" style="width: 100%">
            <span class="sample-title">{{ store.language === 'en' ? s.title_en : s.title_hi }}</span>
            <span class="pill" :class="badgeClassFor(s.id)">
              {{ store.language === 'en' ? s.badge_en : s.badge_hi }}
            </span>
          </div>
          <div class="between soft small" style="width: 100%; margin-top: 0.45rem">
            <span>{{ s.shop_name }}</span>
            <strong>{{ formatINR(s.grand_total) }}</strong>
          </div>
        </button>
      </div>
    </section>
  </div>
</template>

<style scoped>
.hero {
  background: linear-gradient(135deg, #fff8eb 0%, #fef3c7 52%, #f5efe4 100%);
  border: 1px solid #ecd9b5;
  border-radius: 22px;
  padding: 1.75rem 1.5rem;
  box-shadow: var(--shadow-sm);
}
.hero-content {
  max-width: 680px;
}
.hero-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  background: rgba(255, 255, 255, 0.85);
  border: 1px solid #e6d0a8;
  color: var(--gold-deep);
  font-weight: 700;
  font-size: 0.78rem;
  padding: 0.25rem 0.7rem;
  border-radius: 999px;
  margin-bottom: 0.75rem;
}
.hero h1 {
  margin: 0 0 0.45rem;
  font-size: 1.85rem;
  line-height: 1.22;
  font-weight: 800;
  color: #291c0e;
}
.hero p {
  margin: 0;
  color: #523d28;
  font-size: 1rem;
}
.rate-card {
  cursor: pointer;
  padding: 1rem;
  transition: transform 0.12s ease, border-color 0.15s ease;
}
.rate-card:hover {
  transform: translateY(-2px);
  border-color: var(--gold-bright);
}
.rate-card.highlight {
  background: linear-gradient(180deg, #fffdf7 0%, #fef6e4 100%);
  border-color: #e6c486;
}
.rate-label {
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--text-muted);
}
.rate-val {
  font-size: 1.32rem;
  font-weight: 800;
  color: var(--text);
  margin: 0.25rem 0 0.1rem;
  font-variant-numeric: tabular-nums;
}
.action-tile {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.55rem;
  cursor: pointer;
  font-weight: 700;
  font-size: 0.9rem;
  color: var(--text);
  box-shadow: var(--shadow-sm);
}
.action-tile:hover {
  border-color: var(--gold-bright);
  background: #fffdf8;
}
.tile-icon {
  width: 46px;
  height: 46px;
  border-radius: 14px;
  display: grid;
  place-items: center;
}
.tile-icon.amber { background: #fef3c7; color: #b45309; }
.tile-icon.emerald { background: #ecfdf5; color: #065f46; }
.tile-icon.slate { background: #f1f5f9; color: #334155; }
.tile-icon.gold { background: #ffedd5; color: #9a3412; }

.sample-card {
  text-align: left;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  width: 100%;
  transition: transform 0.12s ease, border-color 0.15s ease;
}
.sample-card:hover:not(:disabled) {
  transform: translateY(-2px);
  border-color: var(--gold-bright);
}
.sample-title {
  font-weight: 700;
  font-size: 0.98rem;
  color: var(--text);
}
.how-card {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}
.how-icon {
  width: 38px;
  height: 38px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  margin-bottom: 0.25rem;
}
.how-icon.amber { background: #fef3c7; color: #b45309; }
.how-icon.emerald { background: #ecfdf5; color: #065f46; }
.how-icon.gold { background: #ffedd5; color: #9a3412; }
.how-title {
  font-weight: 700;
  font-size: 0.98rem;
}
</style>
