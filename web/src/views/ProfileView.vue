<script setup>
import { ref, watch } from 'vue'
import { User, Shield, Phone, Database, CheckCircle2, Save, RefreshCw, LogOut } from 'lucide-vue-next'
import { api } from '../services/api'
import { store } from '../stores/appStore'
import { SUPPORTED_LANGUAGES, t } from '../i18n/messages'

const phone = ref('')
const otp = ref('')
const otpToken = ref('')
const otpSent = ref(false)
const devOtpHint = ref('')
const fullName = ref('')
const busy = ref(false)
const savingProfile = ref(false)
const loadingAdmin = ref(false)
const adminData = ref(null)

const editName = ref('')
const editState = ref('')
const editDistrict = ref('')
const geminiKeyInput = ref(localStorage.getItem('sahidaam_gemini_key') || '')

function saveGeminiKey() {
  const val = geminiKeyInput.value.trim()
  if (val) {
    localStorage.setItem('sahidaam_gemini_key', val)
    store.showToast(store.language === 'en' ? 'Gemini Vision key saved for this browser!' : 'Gemini Vision कुंजी सहेजी गई!')
  } else {
    localStorage.removeItem('sahidaam_gemini_key')
    store.showToast(store.language === 'en' ? 'Gemini key cleared.' : 'कुंजी हटाई गई।')
  }
}

async function saveProfile() {
  if (!editName.value.trim()) return
  savingProfile.value = true
  try {
    const res = await api.updateMe({
      full_name: editName.value.trim(),
      state: editState.value.trim() || 'Uttar Pradesh',
      district: editDistrict.value.trim() || null,
      preferred_language: store.language,
    })
    store.user = res.user
    store.showToast(store.language === 'en' ? 'Profile updated!' : 'प्रोफाइल सहेजी गई!')
  } catch (err) {
    store.showToast(err.message)
  } finally {
    savingProfile.value = false
  }
}

async function requestOtp() {
  if (!phone.value.trim()) return
  busy.value = true
  try {
    const res = await api.sendOtp(phone.value)
    otpSent.value = true
    otpToken.value = res.otp_token || ''
    devOtpHint.value = res.dev_otp || ''
    store.showToast(store.language === 'en' ? 'OTP sent!' : 'OTP भेज दिया गया!')
  } catch (err) {
    store.showToast(err.message)
  } finally {
    busy.value = false
  }
}

async function verifyOtp() {
  busy.value = true
  try {
    const res = await api.verifyOtp({
      phone_number: phone.value,
      otp: otp.value,
      otp_token: otpToken.value || undefined,
      full_name: fullName.value || undefined,
      preferred_language: store.language,
    })
    await store.saveSession(res.access_token, res.refresh_token, res.user)
    otpSent.value = false
    otp.value = ''
    otpToken.value = ''
    devOtpHint.value = ''
    store.showToast(store.language === 'en' ? 'Logged in!' : 'लॉगिन सफल!')
    await store.loadBills()
  } catch (err) {
    store.showToast(err.message)
  } finally {
    busy.value = false
  }
}

function resetOtpForm() {
  otpSent.value = false
  otp.value = ''
  otpToken.value = ''
  devOtpHint.value = ''
}

async function switchToDemo() {
  busy.value = true
  try {
    store.logout()
    await store.ensureSession()
    await store.loadBills()
    store.showToast(store.language === 'en' ? 'Switched to Demo account' : 'डेमो खाते पर वापस आ गए')
  } catch (err) {
    store.showToast(err.message)
  } finally {
    busy.value = false
  }
}

async function loadAdmin() {
  if (store.user?.role !== 'admin') {
    adminData.value = null
    return
  }
  loadingAdmin.value = true
  try {
    adminData.value = await api.adminOverview()
  } catch {
    adminData.value = null
  } finally {
    loadingAdmin.value = false
  }
}

async function toggleSource(source) {
  try {
    const res = await api.toggleSource(source.id, !source.is_active)
    source.is_active = res.source.is_active
    store.showToast(store.language === 'en' ? 'Source status updated' : 'स्रोत स्थिति अपडेट की गई')
    await store.loadPublicData()
  } catch (err) {
    store.showToast(err.message)
  }
}

watch(
  () => store.user,
  (u) => {
    if (u) {
      editName.value = u.full_name || ''
      editState.value = u.state || 'Uttar Pradesh'
      editDistrict.value = u.district || ''
      loadAdmin()
    } else {
      adminData.value = null
    }
  },
  { immediate: true }
)
</script>

<template>
  <div class="stack">
    <h1 class="page-title">{{ t(store.language).pages.profileTitle }}</h1>

    <div class="grid-2">
      <!-- User Info & Edit -->
      <div class="card stack">
        <div class="between">
          <h2 class="section-title" style="margin: 0">
            <User :size="18" color="#b45309" />
            {{ store.language === 'en' ? 'My Account' : 'मेरा खाता' }}
          </h2>
          <div v-if="store.user" class="row" style="gap: 0.4rem">
            <span class="pill pill-verified"><CheckCircle2 :size="13" /> Active</span>
            <span v-if="store.user.is_demo" class="pill pill-snapshot">Demo</span>
          </div>
        </div>

        <form v-if="store.user" class="stack" style="gap: 0.75rem" @submit.prevent="saveProfile">
          <div class="small muted">{{ store.user.phone_number }}</div>
          <div class="field">
            <label>{{ store.language === 'en' ? 'Full Name' : 'पूरा नाम' }}</label>
            <input v-model="editName" class="input" maxlength="120" required />
          </div>
          <div class="grid-2">
            <div class="field">
              <label>{{ store.language === 'en' ? 'State' : 'राज्य' }}</label>
              <input v-model="editState" class="input" placeholder="Uttar Pradesh" />
            </div>
            <div class="field">
              <label>{{ store.language === 'en' ? 'District' : 'ज़िला' }}</label>
              <input v-model="editDistrict" class="input" placeholder="Varanasi" />
            </div>
          </div>

          <div class="row">
            <button type="submit" class="btn btn-primary btn-sm" :disabled="savingProfile">
              <Save :size="15" />
              {{ savingProfile
                ? (store.language === 'en' ? 'Saving...' : 'सहेजा जा रहा है...')
                : (store.language === 'en' ? 'Save Profile' : 'प्रोफाइल सहेजें') }}
            </button>
            <button
              v-if="!store.user.is_demo"
              type="button"
              class="btn btn-secondary btn-sm"
              :disabled="busy"
              @click="switchToDemo"
            >
              <LogOut :size="15" />
              {{ store.language === 'en' ? 'Switch to Demo' : 'डेमो पर जाएं' }}
            </button>
          </div>
        </form>

        <hr style="border: 0; border-top: 1px solid var(--border)" />

        <div class="field">
          <label>{{ store.language === 'en' ? 'Preferred Language' : 'पसंदीदा भाषा' }}</label>
          <select class="select" :value="store.language" @change="store.setLanguage($event.target.value)">
            <option v-for="l in SUPPORTED_LANGUAGES" :key="l.code" :value="l.code">{{ l.label }}</option>
          </select>
        </div>

        <button class="btn btn-secondary" @click="store.toggleLargeText()">
          {{ store.largeText
            ? (store.language === 'en' ? 'Large Text: ON' : 'बड़ा टेक्स्ट: चालू')
            : (store.language === 'en' ? 'Large Text: OFF (Tap for seniors)' : 'बड़ा टेक्स्ट: बंद (बुज़ुर्गों हेतु चालू करें)') }}
        </button>
      </div>

      <!-- Mobile OTP Login -->
      <div class="card stack">
        <h2 class="section-title" style="margin: 0">
          <Phone :size="18" color="#065f46" />
          {{ store.language === 'en' ? 'Switch / Verify Mobile OTP' : 'मोबाइल OTP से लॉगिन करें' }}
        </h2>
        <p class="small muted" style="margin: 0">
          {{ store.language === 'en'
            ? 'Sign in with your own 10-digit Indian mobile number to keep your bill history separate.'
            : 'अपना अलग बिल इतिहास रखने के लिए अपने 10 अंकों के मोबाइल नंबर से लॉगिन करें।' }}
        </p>

        <div class="field">
          <label>{{ store.language === 'en' ? '10-Digit Mobile Number' : '10 अंकों का मोबाइल नंबर' }}</label>
          <input v-model="phone" class="input" placeholder="9876543210" maxlength="13" :disabled="otpSent" />
        </div>

        <div v-if="!otpSent">
          <button class="btn btn-primary btn-block" :disabled="busy || !phone.trim()" @click="requestOtp">
            {{ busy
              ? (store.language === 'en' ? 'Sending...' : 'भेजा जा रहा है...')
              : (store.language === 'en' ? 'Send OTP' : 'OTP भेजें') }}
          </button>
        </div>
        <template v-else>
          <div v-if="devOtpHint" class="banner banner-info small">
            Dev Mode OTP: <strong>{{ devOtpHint }}</strong> (SMS gateway not connected)
          </div>
          <div class="field">
            <label>OTP</label>
            <input v-model="otp" class="input" placeholder="6-digit OTP" maxlength="6" />
          </div>
          <div class="field">
            <label>{{ store.language === 'en' ? 'Your Name (Optional)' : 'आपका नाम (वैकल्पिक)' }}</label>
            <input v-model="fullName" class="input" placeholder="e.g. Sunita Devi" />
          </div>
          <div class="row">
            <button class="btn btn-emerald" style="flex: 1" :disabled="busy || !otp.trim()" @click="verifyOtp">
              {{ store.language === 'en' ? 'Verify & Sign In' : 'सत्यापित करें और लॉगिन करें' }}
            </button>
            <button class="btn btn-secondary" type="button" :disabled="busy" @click="resetOtpForm">
              {{ store.language === 'en' ? 'Change' : 'बदलें' }}
            </button>
          </div>
        </template>
      </div>
    </div>

    <!-- Privacy Notice -->
    <div class="card stack">
      <h2 class="section-title" style="margin: 0">
        <Shield :size="18" color="#334155" />
        {{ store.language === 'en' ? 'Privacy & Trust' : 'गोपनीयता और विश्वास' }}
      </h2>
      <p class="small muted" style="margin: 0">
        {{ store.language === 'en'
          ? 'Your bills are strictly private to your account and can be permanently deleted from My Bills at any time. SahiDaam AI is an independent consumer utility and does not accept commissions to influence price comparisons.'
          : 'आपके बिल पूरी तरह निजी हैं और आप उन्हें "मेरे बिल" से कभी भी स्थायी रूप से हटा सकते हैं। SahiDaam AI एक स्वतंत्र ग्राहक सहायता ऐप है।' }}
      </p>
    </div>

    <!-- Admin Source Monitor (Visible for Demo/Admin Role) -->
    <div v-if="adminData" class="card stack">
      <div class="between">
        <h2 class="section-title" style="margin: 0">
          <Database :size="18" color="#b45309" />
          Admin Market Data Monitor (Demo Admin)
        </h2>
        <div class="row">
          <span class="pill" :class="adminData.stats.gemini_configured ? 'pill-verified' : 'pill-snapshot'">
            Gemini Vision: {{ adminData.stats.gemini_configured ? 'Connected' : 'Fallback Mode' }}
          </span>
          <button class="btn btn-secondary btn-sm" :disabled="loadingAdmin" @click="loadAdmin">
            <RefreshCw :size="14" /> {{ store.language === 'en' ? 'Refresh' : 'रीफ्रेश' }}
          </button>
        </div>
      </div>

      <div class="grid-4">
        <div class="card card-warm">
          <div class="soft small">Users</div>
          <strong style="font-size: 1.35rem">{{ adminData.stats.total_users }}</strong>
        </div>
        <div class="card card-warm">
          <div class="soft small">Bills</div>
          <strong style="font-size: 1.35rem">{{ adminData.stats.total_bills }}</strong>
        </div>
        <div class="card card-warm">
          <div class="soft small">Analyses</div>
          <strong style="font-size: 1.35rem">{{ adminData.stats.total_analyses }}</strong>
        </div>
        <div class="card card-warm">
          <div class="soft small">Price Records</div>
          <strong style="font-size: 1.35rem">{{ adminData.stats.total_price_records }}</strong>
        </div>
      </div>

      <div class="between" style="flex-wrap: wrap; gap: 0.75rem">
        <div class="field" style="flex: 1; min-width: 240px">
          <label>AI Vision Key (Gemini API Key — Browser Session)</label>
          <input
            v-model="geminiKeyInput"
            type="password"
            class="input"
            placeholder="Paste Gemini API key to enable live Vision OCR & LLM"
          />
        </div>
        <button class="btn btn-primary btn-sm" style="margin-top: 1.35rem" @click="saveGeminiKey">
          <Save :size="14" /> {{ store.language === 'en' ? 'Save AI Key' : 'कुंजी सहेजें' }}
        </button>
      </div>

      <div class="table-wrap">
        <table class="table">
          <thead>
            <tr>
              <th>Source</th>
              <th>Type</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="s in adminData.sources" :key="s.id">
              <td><strong>{{ s.name }}</strong></td>
              <td>{{ s.is_live ? 'Live API' : 'Seeded Snapshot' }}</td>
              <td>
                <span class="pill" :class="s.is_active ? 'pill-verified' : 'pill-insufficient_data'">
                  {{ s.is_active ? 'Active' : 'Disabled' }}
                </span>
              </td>
              <td>
                <button class="btn btn-secondary btn-sm" @click="toggleSource(s)">
                  {{ s.is_active ? 'Disable' : 'Activate' }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
