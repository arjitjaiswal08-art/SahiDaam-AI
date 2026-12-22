<script setup>
import { onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { Home, Camera, TrendingUp, MessageCircle, FileText, User } from 'lucide-vue-next'
import { store } from './stores/appStore'
import { SUPPORTED_LANGUAGES, t } from './i18n/messages'

const router = useRouter()
const labels = computed(() => t(store.language))

onMounted(() => {
  store.init()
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
