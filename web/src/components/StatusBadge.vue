<script setup>
import { computed } from 'vue'
import { CheckCircle2, AlertTriangle, XCircle, HelpCircle } from 'lucide-vue-next'
import { t } from '../i18n/messages'
import { store } from '../stores/appStore'

const props = defineProps({
  status: { type: String, required: true },
  prefix: { type: String, default: '' },
})

const label = computed(() => {
  const dict = t(store.language)
  return dict.status[props.status] || props.status
})

const iconComp = computed(() => {
  if (props.status === 'verified') return CheckCircle2
  if (props.status === 'needs_review') return AlertTriangle
  if (props.status === 'calculation_error') return XCircle
  return HelpCircle
})
</script>

<template>
  <span class="pill" :class="`pill-${status}`">
    <component :is="iconComp" :size="14" />
    <span v-if="prefix">{{ prefix }}: </span>{{ label }}
  </span>
</template>
