<script setup>
import { ref, onMounted } from 'vue'
import { User, Shield, Phone, Database, CheckCircle2 } from 'lucide-vue-next'
import { api } from '../services/api'
import { store } from '../stores/appStore'
import { SUPPORTED_LANGUAGES } from '../i18n/messages'

const phone = ref('')
const otp = ref('')
const otpSent = ref(false)
const devOtpHint = ref('')
const fullName = ref('')
const busy = ref(false)
const adminData = ref(null)

async function requestOtp() {
  if (!phone.value.trim()) return
  busy.value = true
  try {
    const res = await api.sendOtp(phone.value)
    otpSent.value = true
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
      full_name: fullName.value || undefined,
      preferred_language: store.language,
    })
    await store.saveSession(res.access_token, res.refresh_token, res.user)
    otpSent.value = false
    otp.value = ''
    devOtpHint.value = ''
    store.showToast(store.language === 'en' ? 'Logged in!' : 'लॉगिन सफल!')
    loadAdmin()
  } catch (err) {
    store.showToast(err.message)
  } finally {
    busy.value = false
  }
}

async function loadAdmin() {
  if (store.user?.role !== 'admin') return
  try {
    adminData.value = await api.adminOverview()
  } catch {
    adminData.value = null
  }
}

async function toggleSource(source) {
  try {
    const res = await api.toggleSource(source.id, !source.is_active)
    source.is_active = res.source.is_active
    store.showToast('Source status updated')
    await store.loadPublicData()
  } catch (err) {
    store.showToast(err.message)
  }
}

onMounted(loadAdmin)
</script>

<template>
  <div class="stack">
    <h1 class="page-title">{{ store.language === 'en' ? 'Profile, Language & Privacy' : 'प्रोफाइल, भाषा और गोपनीयता' }}</h1>

    <div class="grid-2">
      <!-- User Info -->
      <div class="card stack">
        <h2 class="section-title" style="margin: 0"><User :size="18" color="#b45309" /> {{ store.language === 'en' ? 'Account' : 'मेरा खाता' }}</h2>
        <div v-if="store.user" class="stack" style="gap: 0.35rem">
          <div><strong>{{ store.user.full_name }}</strong></div>
          <div class="small muted">{{ store.user.phone_number }} · {{ store.user.state }}</div>
          <div class="row" style="margin-top: 0.4rem">
            <span class="pill pill-verified"><CheckCircle2 :size="13" /> Active</span>
            <span v-if="store.user.is_demo" class="pill pill-snapshot">Demo Session</span>
          </div>
        </div>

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
        <h2 class="section-title" style="margin: 0"><Phone :size="18" color="#065f46" /> {{ store.language === 'en' ? 'Switch / Verify Mobile OTP' : 'मोबाइल OTP से लॉगिन करें' }}</h2>
        <div class="field">
          <label>{{ store.language === 'en' ? '10-Digit Mobile Number' : '10 अंकों का मोबाइल नंबर' }}</label>
          <input v-model="phone" class="input" placeholder="9876543210" maxlength="13" />
        </div>
        <div v-if="!otpSent">
          <button class="btn btn-primary btn-block" :disabled="busy" @click="requestOtp">
            {{ store.language === 'en' ? 'Send OTP' : 'OTP भेजें' }}
          </button>
        </div>
        <template v-else>
          <div v-if="devOtpHint" class="banner banner-info small">
            Dev Mode OTP: <strong>{{ devOtpHint }}</strong> (SMS provider not yet connected)
          </div>
          <div class="field">
            <label>OTP</label>
            <input v-model="otp" class="input" placeholder="6-digit OTP" maxlength="6" />
          </div>
          <div class="field">
            <label>{{ store.language === 'en' ? 'Your Name (Optional)' : 'आपका नाम (वैकल्पिक)' }}</label>
            <input v-model="fullName" class="input" placeholder="e.g. Sunita Devi" />
          </div>
          <button class="btn btn-emerald btn-block" :disabled="busy" @click="verifyOtp">
            {{ store.language === 'en' ? 'Verify & Sign In' : 'सत्यापित करें और लॉगिन करें' }}
          </button>
        </template>
      </div>
    </div>

    <!-- Privacy Notice -->
    <div class="card stack">
      <h2 class="section-title" style="margin: 0"><Shield :size="18" color="#334155" /> {{ store.language === 'en' ? 'Privacy & Trust' : 'गोपनीयता और विश्वास' }}</h2>
      <p class="small muted" style="margin: 0">
        {{ store.language === 'en'
          ? 'Your bills are strictly private to your account and can be permanently deleted from My Bills at any time. SahiDaam AI is an independent consumer utility and does not accept commissions to influence price comparisons.'
          : 'आपके बिल पूरी तरह निजी हैं और आप उन्हें "मेरे बिल" से कभी भी स्थायी रूप से हटा सकते हैं। SahiDaam AI एक स्वतंत्र ग्राहक सहायता ऐप है।' }}
      </p>
    </div>

    <!-- Admin Source Monitor (Visible for Demo/Admin Role) -->
    <div v-if="adminData" class="card stack">
      <h2 class="section-title" style="margin: 0">
        <Database :size="18" color="#b45309" />
        Admin Market Data Monitor (Demo Admin)
      </h2>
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
