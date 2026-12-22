<script setup>
import { onMounted, computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Home, Camera, TrendingUp, FilePlus2, MessageCircle, FileText, User, ShieldCheck } from 'lucide-vue-next'
import { store } from './stores/appStore'
import { api } from './services/api'
import { SUPPORTED_LANGUAGES, t } from './i18n/messages'

const router = useRouter()
const labels = computed(() => t(store.language))
const healthInfo = ref(null)

onMounted(async () => {
  await store.init()
  healthInfo.value = await api.health().catch(() => null)
})
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <div class="topbar-inner">
        <div class="brand" @click="router.push('/')">
          <div class="brand-mark">₹</div>
          <div>
            <div class="brand-name">SahiDaam AI</div>
            <div class="brand-tag">{{ labels.tagline }}</div>
          </div>
        </div>

        <nav class="desktop-nav">
          <router-link to="/"><Home :size="16" /> {{ labels.nav.home }}</router-link>
          <router-link to="/scan"><Camera :size="16" /> {{ labels.nav.scan }}</router-link>
          <router-link to="/prices"><TrendingUp :size="16" /> {{ labels.nav.prices }}</router-link>
          <router-link to="/generate"><FilePlus2 :size="16" /> {{ labels.nav.generate || 'Create Bill' }}</router-link>
          <router-link to="/ask"><MessageCircle :size="16" /> {{ labels.nav.ai }}</router-link>
          <router-link to="/history"><FileText :size="16" /> {{ labels.nav.history }}</router-link>
          <router-link to="/profile"><User :size="16" /> {{ labels.nav.profile }}</router-link>
        </nav>

        <div class="topbar-controls">
          <button
            type="button"
            class="icon-pill"
            :class="{ active: store.largeText }"
            title="Large accessible font"
            @click="store.toggleLargeText()"
          >
            A+
          </button>
          <select
            class="lang-select"
            :value="store.language"
            aria-label="Language"
            @change="store.setLanguage($event.target.value)"
          >
            <option v-for="l in SUPPORTED_LANGUAGES" :key="l.code" :value="l.code">
              {{ l.label }}
            </option>
          </select>
        </div>
      </div>
    </header>

    <main class="main-content">
      <router-view />
    </main>

    <footer class="app-footer">
      <div class="app-footer-inner">
        <div class="row" style="gap: 0.4rem">
          <ShieldCheck :size="15" color="#065f46" />
          <strong>SahiDaam AI</strong>
          <span>· {{ labels.tagline }}</span>
        </div>
        <div v-if="healthInfo?.providers" class="row" style="gap: 0.45rem">
          <span class="pill pill-snapshot">
            OCR: {{ healthInfo.providers.ocr_mode === 'gemini_vision' ? 'Gemini Vision' : 'Editable Review' }}
          </span>
          <span class="pill pill-verified">
            Math: Python Decimal
          </span>
        </div>
      </div>
    </footer>

    <nav class="bottom-nav">
      <router-link to="/"><Home :size="20" /><span>{{ labels.nav.home }}</span></router-link>
      <router-link to="/scan"><Camera :size="20" /><span>{{ labels.nav.scan }}</span></router-link>
      <router-link to="/prices"><TrendingUp :size="20" /><span>{{ labels.nav.prices }}</span></router-link>
      <router-link to="/ask"><MessageCircle :size="20" /><span>{{ labels.nav.ai }}</span></router-link>
      <router-link to="/history"><FileText :size="20" /><span>{{ labels.nav.history }}</span></router-link>
    </nav>

    <div v-if="store.toast" class="toast">{{ store.toast }}</div>
  </div>
</template>
