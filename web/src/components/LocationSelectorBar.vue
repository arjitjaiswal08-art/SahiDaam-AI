<script setup>
import { computed } from 'vue'
import { MapPin } from 'lucide-vue-next'
import { store } from '../stores/appStore'

defineProps({
  showPopular: { type: Boolean, default: true },
})

const statesList = computed(() => store.locations?.states || [])
const popularCities = computed(() => store.locations?.popular_cities || [])

const citiesForSelectedState = computed(() => {
  const found = statesList.value.find((s) => s.state === store.selectedState)
  return found ? found.cities : []
})

function onStateChange(newState) {
  const found = statesList.value.find((s) => s.state === newState)
  const firstCity = found?.cities?.[0]?.city || ''
  store.setLocation(newState, firstCity)
}

function onCityChange(newCity) {
  store.setLocation(store.selectedState, newCity)
}

function pickPopular(p) {
  store.setLocation(p.state, p.city)
}
</script>

<template>
  <div v-if="statesList.length" class="loc-bar">
    <div class="loc-controls">
      <div class="loc-label">
        <MapPin :size="16" color="#b45309" />
        <span>{{ store.language === 'en' ? 'Your Location:' : 'आपका राज्य / शहर:' }}</span>
      </div>

      <select
        class="lang-select loc-select"
        :value="store.selectedState"
        aria-label="Select State"
        @change="onStateChange($event.target.value)"
      >
        <option v-for="st in statesList" :key="st.state" :value="st.state">
          {{ store.language === 'en' ? st.state : `${st.state_hi} (${st.state})` }}
        </option>
      </select>

      <select
        v-if="citiesForSelectedState.length > 1"
        class="lang-select loc-select"
        :value="store.selectedCity"
        aria-label="Select City"
        @change="onCityChange($event.target.value)"
      >
        <option v-for="c in citiesForSelectedState" :key="c.city" :value="c.city">
          {{ store.language === 'en' ? c.city : `${c.city_hi} (${c.city})` }}
        </option>
      </select>
    </div>

    <div v-if="showPopular && popularCities.length" class="popular-row">
      <button
        v-for="p in popularCities"
        :key="`${p.state}-${p.city}`"
        type="button"
        class="city-chip"
        :class="{ active: store.selectedState === p.state && store.selectedCity === p.city }"
        @click="pickPopular(p)"
      >
        {{ p.city === 'National Benchmark (IBJA)' ? (store.language === 'en' ? 'All India (IBJA)' : 'अखिल भारतीय') : p.city }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.loc-bar {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 0.75rem 0.95rem;
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  box-shadow: var(--shadow-sm);
}
.loc-controls {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  flex-wrap: wrap;
}
.loc-label {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-weight: 700;
  font-size: 0.86rem;
  color: var(--text);
  margin-right: 0.2rem;
}
.loc-select {
  max-width: 240px;
  min-width: 155px;
}
.popular-row {
  display: flex;
  align-items: center;
  gap: 0.38rem;
  flex-wrap: wrap;
}
.city-chip {
  border: 1px solid var(--border);
  background: var(--surface-warm);
  color: var(--text-muted);
  border-radius: 999px;
  padding: 0.22rem 0.62rem;
  font-size: 0.76rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.14s ease;
}
.city-chip:hover {
  border-color: var(--gold-bright);
  color: var(--gold-deep);
}
.city-chip.active {
  background: var(--gold-deep);
  border-color: var(--gold-deep);
  color: #fff;
}
</style>
