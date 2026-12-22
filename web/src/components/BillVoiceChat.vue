<script setup>
import { ref, onMounted, watch } from 'vue'
import { Mic, MicOff, Send, Volume2, Square } from 'lucide-vue-next'
import { api } from '../services/api'
import { store } from '../stores/appStore'
import { t } from '../i18n/messages'
import { isSpeechRecognitionSupported, speakText, startVoiceCapture, stopSpeaking } from '../utils/format'

const props = defineProps({
  billId: { type: String, default: null },
  compact: { type: Boolean, default: false },
})

const messages = ref([])
const input = ref('')
const loading = ref(false)
const listening = ref(false)
const speakingIdx = ref(null)
let recognition = null

const quickQuestionsBillHi = [
  'इस बिल में मेकिंग चार्ज कितना है?',
  'GST कितना लगाया गया है?',
  'क्या बाज़ार भाव से कीमत सही है?',
  'वज़न और शुद्धता क्या है?',
  'क्या बिल का जोड़ सही है?',
]

const quickQuestionsBillEn = [
  'How much is the making charge?',
  'How much GST was charged?',
  'How does the rate compare to market benchmark?',
  'What is the weight and purity?',
  'Is the bill calculation correct?',
]

const quickQuestionsGeneralHi = [
  'आज सोने 22K और 24K का क्या भाव है?',
  'चांदी 925 और 999 में क्या फर्क है?',
  'गहनों पर GST कितना लगता है?',
  'मेकिंग चार्ज और वेस्टेज क्या होता है?',
]

const quickQuestionsGeneralEn = [
  'What are today’s Gold 22K & 24K rates?',
  'What is the difference between 925 and 999 silver?',
  'How much GST applies on jewellery?',
  'How do making charges and wastage work?',
]

function activeQuickQuestions() {
  if (props.billId) {
    return store.language === 'en' ? quickQuestionsBillEn : quickQuestionsBillHi
  }
  return store.language === 'en' ? quickQuestionsGeneralEn : quickQuestionsGeneralHi
}

async function loadHistory() {
  try {
    await store.ensureSession()
    const res = await api.getConversations(props.billId)
    messages.value = res.messages || []
  } catch {
    messages.value = []
  }
}

async function sendMessage(textOverride) {
  const text = (textOverride ?? input.value).trim()
  if (!text || loading.value) return
  input.value = ''
  loading.value = true
  try {
    const res = await api.chat({
      bill_id: props.billId,
      message: text,
      language: store.language,
    })
    messages.value.push(res.user_message, res.assistant_message)
  } catch (err) {
    store.showToast(err.message)
  } finally {
    loading.value = false
  }
}

function toggleMic() {
  if (listening.value && recognition) {
    recognition.stop()
    listening.value = false
    return
  }
  if (!isSpeechRecognitionSupported()) {
    store.showToast(
      store.language === 'en'
        ? 'Voice input requires Chrome/Edge. Please type your question.'
        : 'बोलने की सुविधा के लिए Chrome/Edge उपयोग करें या लिखकर पूछें।'
    )
    return
  }
  listening.value = true
  recognition = startVoiceCapture(
    store.language,
    (transcript) => {
      input.value = transcript
      sendMessage(transcript)
    },
    () => {
      listening.value = false
      store.showToast(store.language === 'en' ? 'Could not hear clearly, try again.' : 'आवाज़ साफ नहीं आई, फिर से बोलें।')
    },
    () => {
      listening.value = false
    }
  )
}

function toggleSpeak(msg, idx) {
  if (speakingIdx.value === idx) {
    stopSpeaking()
    speakingIdx.value = null
    return
  }
  speakingIdx.value = idx
  speakText(msg.content, msg.language || store.language, () => {
    speakingIdx.value = null
  })
}

watch(() => props.billId, loadHistory)
onMounted(loadHistory)
</script>

<template>
  <div class="chat-box">
    <div class="quick-chips">
      <button
        v-for="q in activeQuickQuestions()"
        :key="q"
        class="chip"
        type="button"
        @click="sendMessage(q)"
      >
        {{ q }}
      </button>
    </div>

    <div class="chat-list" :class="{ compact }">
      <div v-if="!messages.length" class="empty-chat">
        {{ store.language === 'en'
          ? 'Ask any question about this bill using voice or text.'
          : 'इस बिल के बारे में कोई भी सवाल बोलकर या लिखकर पूछें।' }}
      </div>
      <div
        v-for="(m, idx) in messages"
        :key="m.id || idx"
        class="bubble"
        :class="m.role === 'user' ? 'bubble-user' : 'bubble-bot'"
      >
        <div class="bubble-text">{{ m.content }}</div>
        <button
          v-if="m.role === 'assistant'"
          type="button"
          class="speak-btn"
          @click="toggleSpeak(m, idx)"
        >
          <Square v-if="speakingIdx === idx" :size="13" />
          <Volume2 v-else :size="13" />
          {{ speakingIdx === idx ? t(store.language).common.stop : t(store.language).common.listen }}
        </button>
      </div>
      <div v-if="loading" class="bubble bubble-bot muted small">
        {{ t(store.language).common.loading }}
      </div>
    </div>

    <form class="chat-input-row" @submit.prevent="sendMessage()">
      <button
        type="button"
        class="btn btn-secondary mic-btn"
        :class="{ active: listening }"
        :title="t(store.language).common.speak"
        @click="toggleMic"
      >
        <MicOff v-if="listening" :size="19" />
        <Mic v-else :size="19" />
      </button>
      <input
        v-model="input"
        class="input"
        :placeholder="store.language === 'en' ? 'Ask e.g. How much making charge?' : 'जैसे: क्या दुकानदार ने सही भाव लिया?'"
      />
      <button type="submit" class="btn btn-primary" :disabled="loading || !input.trim()">
        <Send :size="18" />
        <span class="hide-sm">{{ t(store.language).common.send }}</span>
      </button>
    </form>
  </div>
</template>

<style scoped>
.chat-box {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}
.quick-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
}
.chip {
  border: 1px solid var(--border-strong);
  background: var(--surface-warm);
  color: var(--gold-deep);
  border-radius: 999px;
  padding: 0.35rem 0.75rem;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
}
.chip:hover {
  background: var(--gold-bg);
}
.chat-list {
  min-height: 180px;
  max-height: 360px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  padding: 0.75rem;
  background: #fbf9f5;
  border: 1px solid var(--border);
  border-radius: 12px;
}
.chat-list.compact {
  min-height: 120px;
  max-height: 240px;
}
.empty-chat {
  text-align: center;
  color: var(--text-soft);
  padding: 1.5rem 0.5rem;
  font-size: 0.9rem;
}
.bubble {
  max-width: 88%;
  padding: 0.65rem 0.85rem;
  border-radius: 14px;
  font-size: 0.92rem;
  white-space: pre-line;
}
.bubble-user {
  align-self: flex-end;
  background: var(--gold-deep);
  color: #fff;
  border-bottom-right-radius: 4px;
}
.bubble-bot {
  align-self: flex-start;
  background: #fff;
  color: var(--text);
  border: 1px solid var(--border);
  border-bottom-left-radius: 4px;
}
.speak-btn {
  margin-top: 0.45rem;
  border: 1px solid var(--border-strong);
  background: var(--surface-warm);
  color: var(--gold-deep);
  border-radius: 999px;
  padding: 0.2rem 0.6rem;
  font-size: 0.76rem;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  cursor: pointer;
}
.chat-input-row {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}
.mic-btn {
  min-width: 46px;
  padding: 0;
}
.mic-btn.active {
  background: var(--crimson);
  color: #fff;
  border-color: var(--crimson);
}
@media (max-width: 560px) {
  .hide-sm {
    display: none;
  }
}
</style>
