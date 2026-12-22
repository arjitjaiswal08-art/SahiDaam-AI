<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, CheckCircle2, FileText, Info, Plus, Trash2 } from 'lucide-vue-next'
import { api } from '../services/api'
import { store } from '../stores/appStore'

const props = defineProps({ id: { type: String, required: true } })
const router = useRouter()

const loading = ref(true)
const saving = ref(false)
const bill = ref(null)
const filePreviewUrl = ref(null)

const form = ref({
  shop_name: '',
  bill_number: '',
  bill_date: '',
  tax_total: 0,
  discount_total: 0,
  grand_total: '',
  items: [],
})

function mapBillToForm(b) {
  form.value = {
    shop_name: b.shop_name || '',
    bill_number: b.bill_number || '',
    bill_date: b.bill_date || '',
    tax_total: b.tax_total ?? 0,
    discount_total: b.discount_total ?? 0,
    grand_total: b.grand_total ?? '',
    items: (b.items || []).map((it) => ({
      description: it.description || '',
      metal: it.metal || 'gold',
      purity: it.purity || '',
      gross_weight: it.gross_weight ?? '',
      net_weight: it.net_weight ?? '',
      unit: it.unit || 'g',
      billed_rate: it.billed_rate ?? '',
      billed_rate_unit: it.billed_rate_unit || (it.metal === 'gold' ? '10g' : 'g'),
      making_charge: it.making_charge ?? 0,
      wastage_charge: it.wastage_charge ?? 0,
      stone_charge: it.stone_charge ?? 0,
      other_charge: it.other_charge ?? 0,
      discount: it.discount ?? 0,
      tax_amount: it.tax_amount ?? 0,
      line_total: it.line_total ?? '',
      extraction_confidence: it.extraction_confidence,
    })),
  }
}

function addItem() {
  form.value.items.push({
    description: '',
    metal: 'gold',
    purity: '22K',
    gross_weight: '',
    net_weight: '',
    unit: 'g',
    billed_rate: '',
    billed_rate_unit: '10g',
    making_charge: 0,
    wastage_charge: 0,
    stone_charge: 0,
    other_charge: 0,
    discount: 0,
    tax_amount: 0,
    line_total: '',
  })
}

function removeItem(idx) {
  if (form.value.items.length > 1) form.value.items.splice(idx, 1)
}

async function saveAndAnalyze() {
  saving.value = true
  try {
    await api.updateBillItems(props.id, form.value)
    await api.analyzeBill(props.id, store.language)
    router.push(`/bills/${props.id}/analysis`)
  } catch (err) {
    store.showToast(err.message)
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  try {
    await store.ensureSession()
    const res = await api.getBill(props.id)
    bill.value = res.bill
    mapBillToForm(res.bill)
    if (res.bill.has_file && res.bill.mime_type?.startsWith('image/')) {
      filePreviewUrl.value = await api.billFileUrl(props.id)
    }
  } catch (err) {
    store.showToast(err.message)
    router.push('/scan')
  } finally {
    loading.value = false
  }
})

onUnmounted(() => {
  if (filePreviewUrl.value) URL.revokeObjectURL(filePreviewUrl.value)
})
</script>

<template>
  <div v-if="loading" class="card muted">
    {{ store.language === 'en' ? 'Loading bill details...' : 'बिल विवरण लोड हो रहा है...' }}
  </div>

  <div v-else-if="bill" class="stack">
    <div class="between">
      <div>
        <button class="btn btn-secondary btn-sm" style="margin-bottom: 0.5rem" @click="router.push('/scan')">
          <ArrowLeft :size="15" /> {{ store.language === 'en' ? 'Back' : 'वापस' }}
        </button>
        <h1 class="page-title">{{ store.language === 'en' ? 'Review Extracted Bill Fields' : 'बिल के विवरण की जांच व सुधार करें' }}</h1>
        <p class="page-subtitle">
          {{ store.language === 'en'
            ? 'Correct any field before running our deterministic calculation & market benchmark check.'
            : 'हिसाब और बाजार भाव की जांच से पहले हर संख्या मिला लें।' }}
        </p>
      </div>
      <span class="pill pill-snapshot">Mode: {{ bill.extraction_mode }}</span>
    </div>

    <div v-if="bill.extraction_notes" class="banner banner-info">
      <Info :size="18" style="flex-shrink: 0; margin-top: 2px" />
      <div>{{ bill.extraction_notes }}</div>
    </div>

    <div :class="filePreviewUrl ? 'review-grid' : 'stack'">
      <div v-if="filePreviewUrl" class="card preview-sticky">
        <div class="section-title"><FileText :size="17" /> {{ store.language === 'en' ? 'Original Bill Photo' : 'असली बिल की फोटो' }}</div>
        <img :src="filePreviewUrl" alt="Uploaded invoice" class="review-img" />
      </div>

      <form class="stack" @submit.prevent="saveAndAnalyze">
        <!-- Bill Header -->
        <div class="card stack">
          <h2 class="section-title" style="margin: 0">
            {{ store.language === 'en' ? 'Invoice Header' : 'बिल की मुख्य जानकारी' }}
          </h2>
          <div class="grid-2">
            <div class="field">
              <label>{{ store.language === 'en' ? 'Shop Name' : 'दुकान का नाम' }}</label>
              <input v-model="form.shop_name" class="input" placeholder="e.g. श्री गणेश ज्वैलर्स" />
            </div>
            <div class="field">
              <label>{{ store.language === 'en' ? 'Bill Number' : 'बिल नंबर' }}</label>
              <input v-model="form.bill_number" class="input" placeholder="e.g. INV-2026-01" />
            </div>
            <div class="field">
              <label>{{ store.language === 'en' ? 'Bill Date' : 'बिल की तारीख' }}</label>
              <input v-model="form.bill_date" class="input" type="date" />
            </div>
            <div class="field">
              <label>{{ store.language === 'en' ? 'Printed Grand Total (₹)' : 'बिल पर लिखा कुल अमाउंट (₹)' }}</label>
              <input v-model="form.grand_total" class="input" type="number" step="0.01" placeholder="e.g. 35123" />
            </div>
          </div>
        </div>

        <!-- Line Items -->
        <div v-for="(item, idx) in form.items" :key="idx" class="card stack">
          <div class="between">
            <h2 class="section-title" style="margin: 0">
              {{ store.language === 'en' ? `Item #${idx + 1}` : `आइटम #${idx + 1}` }}
              <span v-if="item.extraction_confidence" class="pill pill-verified" style="margin-left: 0.4rem">
                OCR {{ Math.round(item.extraction_confidence * 100) }}%
              </span>
            </h2>
            <button v-if="form.items.length > 1" type="button" class="btn btn-danger btn-sm" @click="removeItem(idx)">
              <Trash2 :size="14" />
            </button>
          </div>

          <div class="grid-3">
            <div class="field" style="grid-column: span 2">
              <label>{{ store.language === 'en' ? 'Item Description' : 'सामान का नाम' }}</label>
              <input v-model="item.description" class="input" placeholder="e.g. 22K Gold Ring / चांदी की पायल" />
            </div>
            <div class="field">
              <label>{{ store.language === 'en' ? 'Metal' : 'धातु' }}</label>
              <select v-model="item.metal" class="select">
                <option value="gold">Gold (सोना)</option>
                <option value="silver">Silver (चांदी)</option>
                <option value="other">Other (अन्य)</option>
              </select>
            </div>
            <div class="field">
              <label>{{ store.language === 'en' ? 'Purity (22K / 925)' : 'शुद्धता (Purity)' }}</label>
              <select v-model="item.purity" class="select">
                <option value="">Unspecified (अस्पष्ट)</option>
                <option value="24K">24K (999 Gold)</option>
                <option value="995">24K (995 Gold)</option>
                <option value="22K">22K (916 Gold)</option>
                <option value="18K">18K (750 Gold)</option>
                <option value="14K">14K (585 Gold)</option>
                <option value="999">999 Fine Silver</option>
                <option value="925">925 Sterling Silver</option>
              </select>
            </div>
            <div class="field">
              <label>{{ store.language === 'en' ? 'Gross Weight (g)' : 'कुल वज़न / Gross (ग्राम)' }}</label>
              <input v-model="item.gross_weight" class="input" type="number" step="0.001" placeholder="e.g. 250" />
            </div>
            <div class="field">
              <label>{{ store.language === 'en' ? 'Net Metal Weight (g)' : 'शुद्ध धातु वज़न / Net (ग्राम)' }}</label>
              <input v-model="item.net_weight" class="input" type="number" step="0.001" placeholder="e.g. 240" />
            </div>
            <div class="field">
              <label>{{ store.language === 'en' ? 'Billed Rate (₹)' : 'लगाया गया भाव (₹)' }}</label>
              <input v-model="item.billed_rate" class="input" type="number" step="0.01" placeholder="e.g. 114500" />
            </div>
            <div class="field">
              <label>{{ store.language === 'en' ? 'Rate Unit' : 'भाव की इकाई' }}</label>
              <select v-model="item.billed_rate_unit" class="select">
                <option value="g">Per 1 gram (/g)</option>
                <option value="10g">Per 10 grams (/10g)</option>
                <option value="kg">Per 1 kg (/kg)</option>
              </select>
            </div>
            <div class="field">
              <label>{{ store.language === 'en' ? 'Making Charge (₹)' : 'मेकिंग चार्ज / मजदूरी (₹)' }}</label>
              <input v-model="item.making_charge" class="input" type="number" step="0.01" />
            </div>
            <div class="field">
              <label>{{ store.language === 'en' ? 'Wastage Charge (₹)' : 'वेस्टेज चार्ज (₹)' }}</label>
              <input v-model="item.wastage_charge" class="input" type="number" step="0.01" />
            </div>
            <div class="field">
              <label>{{ store.language === 'en' ? 'Stone / Other Charge (₹)' : 'नग / स्टोन चार्ज (₹)' }}</label>
              <input v-model="item.stone_charge" class="input" type="number" step="0.01" />
            </div>
            <div class="field">
              <label>{{ store.language === 'en' ? 'Discount (₹)' : 'छूट / डिस्काउंट (₹)' }}</label>
              <input v-model="item.discount" class="input" type="number" step="0.01" />
            </div>
            <div class="field">
              <label>{{ store.language === 'en' ? 'GST / Tax (₹)' : 'GST / टैक्स (₹)' }}</label>
              <input v-model="item.tax_amount" class="input" type="number" step="0.01" />
            </div>
          </div>
        </div>

        <div class="between">
          <button type="button" class="btn btn-secondary" @click="addItem">
            <Plus :size="17" /> {{ store.language === 'en' ? 'Add Another Item' : 'एक और आइटम जोड़ें' }}
          </button>
          <button type="submit" class="btn btn-primary" :disabled="saving">
            <CheckCircle2 :size="19" />
            {{ saving
              ? (store.language === 'en' ? 'Verifying...' : 'जांच हो रही है...')
              : (store.language === 'en' ? 'Verify Calculations & Explain' : 'हिसाब जांचें और समझाएं') }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<style scoped>
.review-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 1.15rem;
}
@media (min-width: 960px) {
  .review-grid {
    grid-template-columns: 360px 1fr;
    align-items: start;
  }
  .preview-sticky {
    position: sticky;
    top: 84px;
  }
}
.review-img {
  width: 100%;
  border-radius: 10px;
  border: 1px solid var(--border);
  object-fit: contain;
  max-height: 520px;
}
</style>
