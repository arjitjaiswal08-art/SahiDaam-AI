<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { Camera, Upload, FileText, RotateCw, Trash2, Sparkles, ArrowRight } from 'lucide-vue-next'
import { api } from '../services/api'
import { store } from '../stores/appStore'
import { formatINR } from '../utils/format'

const router = useRouter()
const fileInput = ref(null)
const cameraInput = ref(null)
const selectedFile = ref(null)
const previewUrl = ref(null)
const rotation = ref(0)
const uploading = ref(false)
const busySample = ref(null)
const dragActive = ref(false)

function handleSelectedFile(file) {
  if (!file) return
  selectedFile.value = file
  rotation.value = 0
  if (file.type.startsWith('image/')) {
    previewUrl.value = URL.createObjectURL(file)
  } else {
    previewUrl.value = null
  }
}

function onFilePicked(event) {
  handleSelectedFile(event.target.files?.[0])
}

function onDrop(event) {
  dragActive.value = false
  handleSelectedFile(event.dataTransfer?.files?.[0])
}

function formatSize(bytes) {
  if (!bytes) return ''
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

function clearFile() {
  selectedFile.value = null
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
  previewUrl.value = null
  rotation.value = 0
}

async function uploadAndExtract() {
  if (!selectedFile.value) return
  uploading.value = true
  try {
    await store.ensureSession()
    const res = await api.uploadBill(selectedFile.value)
    store.showToast(store.language === 'en' ? 'Bill uploaded! Please review details.' : 'बिल अपलोड हो गया! कृपया जानकारी जांचें।')
    router.push(`/bills/${res.bill.id}/review`)
  } catch (err) {
    store.showToast(err.message)
  } finally {
    uploading.value = false
  }
}

async function startManualEntry() {
  uploading.value = true
  try {
    await store.ensureSession()
    const res = await api.uploadBill(null)
    router.push(`/bills/${res.bill.id}/review`)
  } catch (err) {
    store.showToast(err.message)
  } finally {
    uploading.value = false
  }
}

async function openSample(sampleId) {
  busySample.value = sampleId
  try {
    await store.ensureSession()
    const res = await api.createSample(sampleId, false, store.language)
    router.push(`/bills/${res.bill.id}/review`)
  } catch (err) {
    store.showToast(err.message)
  } finally {
    busySample.value = null
  }
}
</script>

<template>
  <div class="stack">
    <div>
      <h1 class="page-title">{{ store.language === 'en' ? 'Scan or Upload Your Bill' : 'अपना बिल स्कैन या अपलोड करें' }}</h1>
      <p class="page-subtitle">
        {{ store.language === 'en'
          ? 'Take a clear photo of your jewellery bill, upload a PDF, or try an illustrative sample bill below.'
          : 'सोने-चांदी के बिल की साफ फोटो लें, PDF अपलोड करें, या नीचे दिए गए उदाहरण बिल से जांचें।' }}
      </p>
    </div>

    <!-- Upload & Camera Card -->
    <div
      class="card upload-card"
      :class="{ 'drag-active': dragActive }"
      @dragover.prevent="dragActive = true"
      @dragleave.prevent="dragActive = false"
      @drop.prevent="onDrop"
    >
      <div v-if="!selectedFile" class="upload-empty">
        <div class="upload-icon"><Camera :size="36" /></div>
        <h3>{{ store.language === 'en' ? 'Capture, drag & drop, or choose invoice file' : 'बिल की फोटो लें, खींचकर छोड़ें या फाइल चुनें' }}</h3>
        <p class="soft small">PNG, JPG, WEBP or PDF (Max 12 MB)</p>

        <div class="row" style="justify-content: center; margin-top: 0.75rem">
          <button class="btn btn-primary" @click="cameraInput.click()">
            <Camera :size="19" />
            {{ store.language === 'en' ? 'Take Photo' : 'कैमरे से फोटो लें' }}
          </button>
          <button class="btn btn-secondary" @click="fileInput.click()">
            <Upload :size="19" />
            {{ store.language === 'en' ? 'Gallery / PDF' : 'गैलरी / PDF चुनें' }}
          </button>
          <button class="btn btn-secondary" :disabled="uploading" @click="startManualEntry">
            <FileText :size="19" />
            {{ store.language === 'en' ? 'Enter Manually' : 'सीधे बिल लिखें' }}
          </button>
        </div>

        <input
          ref="cameraInput"
          type="file"
          accept="image/*"
          capture="environment"
          hidden
          @change="onFilePicked"
        />
        <input
          ref="fileInput"
          type="file"
          accept="image/*,.pdf"
          hidden
          @change="onFilePicked"
        />
      </div>

      <div v-else class="preview-area">
        <div v-if="previewUrl" class="img-frame">
          <img :src="previewUrl" alt="Bill preview" :style="{ transform: `rotate(${rotation}deg)` }" />
        </div>
        <div v-else class="pdf-badge">
          <FileText :size="36" />
          <strong>{{ selectedFile.name }}</strong>
          <span class="soft small">{{ formatSize(selectedFile.size) }}</span>
        </div>

        <div class="between soft small">
          <span>{{ selectedFile.name }}</span>
          <span>{{ formatSize(selectedFile.size) }}</span>
        </div>

        <div class="row" style="justify-content: center">
          <button v-if="previewUrl" class="btn btn-secondary btn-sm" @click="rotation = (rotation + 90) % 360">
            <RotateCw :size="16" /> {{ store.language === 'en' ? 'Rotate' : 'घुमाएं' }}
          </button>
          <button class="btn btn-danger btn-sm" @click="clearFile">
            <Trash2 :size="16" /> {{ store.language === 'en' ? 'Retake' : 'हटाएं' }}
          </button>
        </div>

        <button class="btn btn-primary btn-block" :disabled="uploading" @click="uploadAndExtract">
          <Sparkles :size="19" />
          {{ uploading
            ? (store.language === 'en' ? 'Processing bill...' : 'बिल प्रोसेस हो रहा है...')
            : (store.language === 'en' ? 'Continue to Review & Verify' : 'आगे बढ़ें — विवरण जांचें') }}
        </button>
      </div>
    </div>

    <!-- Honest OCR Mode Info -->
    <div class="banner banner-info">
      <div>
        <strong>{{ store.language === 'en' ? 'Transparent Extraction:' : 'ईमानदार जांच सूचना:' }}</strong>
        {{ store.language === 'en'
          ? 'If GEMINI_API_KEY is configured in the backend, SahiDaam AI extracts fields automatically. Without an API key, your photo stays saved beside an editable review form so you can verify every number accurately.'
          : 'बैकएंड में GEMINI_API_KEY होने पर बिल अपने आप पढ़ा जाएगा। बिना API कुंजी के भी आपकी फोटो सुरक्षित रहेगी और आप आसानी से बिल के नंबर भरकर 100% सटीक हिसाब जांच सकते हैं।' }}
      </div>
    </div>

    <!-- Sample Bills -->
    <section class="stack">
      <h2 class="section-title">
        <Sparkles :size="18" color="#b45309" />
        {{ store.language === 'en' ? 'Try Illustrative Sample Bills (Opens Review Form)' : 'उदाहरण बिल से तुरंत आज़माएं' }}
      </h2>
      <div class="grid-2">
        <button
          v-for="s in store.samples"
          :key="s.id"
          class="card sample-btn"
          :disabled="busySample !== null"
          @click="openSample(s.id)"
        >
          <div class="between" style="width: 100%">
            <strong>{{ store.language === 'en' ? s.title_en : s.title_hi }}</strong>
            <ArrowRight :size="17" color="#b45309" />
          </div>
          <div class="between soft small" style="width: 100%; margin-top: 0.4rem">
            <span>{{ s.shop_name }}</span>
            <span>{{ formatINR(s.grand_total) }}</span>
          </div>
        </button>
      </div>
    </section>
  </div>
</template>

<style scoped>
.upload-card {
  padding: 2rem 1.25rem;
  border-style: dashed;
  border-width: 2px;
  border-color: var(--border-strong);
  background: #fffdf9;
  transition: border-color 0.15s ease, background 0.15s ease;
}
.upload-card.drag-active {
  border-color: var(--gold-bright);
  background: #fef8ea;
}
.upload-empty {
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.4rem;
}
.upload-icon {
  width: 72px;
  height: 72px;
  border-radius: 20px;
  background: var(--gold-bg);
  color: var(--gold);
  display: grid;
  place-items: center;
  margin-bottom: 0.5rem;
}
.upload-empty h3 {
  margin: 0;
  font-size: 1.2rem;
}
.preview-area {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  max-width: 480px;
  margin: 0 auto;
}
.img-frame {
  border-radius: 14px;
  overflow: hidden;
  border: 1px solid var(--border);
  background: #f5efe4;
  max-height: 360px;
  display: grid;
  place-items: center;
}
.img-frame img {
  max-width: 100%;
  max-height: 350px;
  object-fit: contain;
  transition: transform 0.2s ease;
}
.pdf-badge {
  padding: 2rem;
  border-radius: 14px;
  background: var(--surface-warm);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
  color: var(--gold-deep);
}
.sample-btn {
  text-align: left;
  cursor: pointer;
  display: flex;
  flex-direction: column;
}
.sample-btn:hover:not(:disabled) {
  border-color: var(--gold-bright);
  background: #fffdf8;
}
</style>
