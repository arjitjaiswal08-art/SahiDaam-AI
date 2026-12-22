<script setup>
import { ref, onMounted } from 'vue'
import { MessageCircle, Sparkles } from 'lucide-vue-next'
import BillVoiceChat from '../components/BillVoiceChat.vue'
import { api } from '../services/api'
import { store } from '../stores/appStore'
import { formatINR } from '../utils/format'

const selectedBillId = ref(null)
const loadingSample = ref(false)

async function loadSampleForChat() {
  loadingSample.value = true
  try {
    await store.ensureSession()
    const res = await api.createSample('silver_anklet_verified', true, store.language)
    await store.loadBills()
    selectedBillId.value = res.bill.id
    store.showToast(store.language === 'en' ? 'Sample bill loaded! Ask anything below.' : 'उदाहरण बिल जुड़ गया! अब नीचे कोई भी सवाल पूछें।')
  } catch (err) {
    store.showToast(err.message)
  } finally {
    loadingSample.value = false
  }
}

onMounted(async () => {
  await store.loadBills().catch(() => {})
  if (store.bills.length && !selectedBillId.value) {
    selectedBillId.value = store.bills[0].id
  }
})
</script>

<template>
  <div class="stack">
    <div>
      <h1 class="page-title">
        <MessageCircle :size="24" color="#b45309" style="vertical-align: -4px" />
        {{ store.language === 'en' ? 'Ask SahiDaam AI (Voice & Text)' : 'SahiDaam AI से बोलकर या लिखकर पूछें' }}
      </h1>
      <p class="page-subtitle">
        {{ store.language === 'en'
          ? 'Every answer is grounded strictly in your verified bill calculation and benchmark reference rates.'
          : 'हर जवाब आपके बिल की सही गणना और रेफरेंस बाजार भाव पर ही आधारित होता है।' }}
      </p>
    </div>

    <div class="card stack">
      <div class="between">
        <div class="field" style="flex: 1; min-width: 220px">
          <label>{{ store.language === 'en' ? 'Select Bill Context' : 'किस बिल के बारे में पूछना है?' }}</label>
          <select v-model="selectedBillId" class="select">
            <option :value="null">{{ store.language === 'en' ? 'General (no bill selected)' : 'सामान्य सवाल (कोई बिल नहीं चुना)' }}</option>
            <option v-for="b in store.bills" :key="b.id" :value="b.id">
              {{ b.shop_name || 'Bill' }} — {{ formatINR(b.grand_total) }} ({{ b.bill_date || '—' }})
            </option>
          </select>
        </div>
        <button
          v-if="!store.bills.length"
          type="button"
          class="btn btn-secondary btn-sm"
          style="margin-top: 1.35rem"
          :disabled="loadingSample"
          @click="loadSampleForChat"
        >
          <Sparkles :size="15" />
          {{ store.language === 'en' ? 'Load Sample Bill' : 'उदाहरण बिल लोड करें' }}
        </button>
      </div>

      <BillVoiceChat :bill-id="selectedBillId" />
    </div>
  </div>
</template>
