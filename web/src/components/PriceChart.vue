<script setup>
import { computed } from 'vue'
import { formatINR } from '../utils/format'

const props = defineProps({
  points: { type: Array, default: () => [] },
  unit: { type: String, default: '10g' },
  color: { type: String, default: '#b45309' },
})

const width = 620
const height = 205
const padX = 48
const padY = 34

const chart = computed(() => {
  if (!props.points.length) return null
  const vals = props.points.map((p) => Number(p.reference_price))
  const min = Math.min(...vals)
  const max = Math.max(...vals)
  const span = Math.max(max - min, 1)
  const stepX = props.points.length > 1 ? (width - padX * 2) / (props.points.length - 1) : 0

  const coords = props.points.map((p, i) => {
    const x = padX + i * stepX
    const y = padY + (height - padY * 2) * (1 - (Number(p.reference_price) - min) / span)
    return { ...p, x, y }
  })

  const linePath = coords.map((c, i) => `${i === 0 ? 'M' : 'L'} ${c.x} ${c.y}`).join(' ')
  const areaPath =
    `${linePath} L ${coords[coords.length - 1].x} ${height - padY} L ${coords[0].x} ${height - padY} Z`

  const first = coords[0]
  const last = coords[coords.length - 1]
  const delta = Number(last.reference_price) - Number(first.reference_price)
  const deltaPct = Number(first.reference_price) > 0
    ? ((delta / Number(first.reference_price)) * 100).toFixed(2)
    : '0.00'

  return { coords, linePath, areaPath, min, max, first, last, delta, deltaPct }
})
</script>

<template>
  <div v-if="chart" class="chart-wrap">
    <div class="chart-meta">
      <div>
        <span class="soft small">Latest: </span>
        <strong style="font-size: 1.08rem">{{ formatINR(chart.last.reference_price) }}</strong>
        <span class="soft small"> / {{ unit }}</span>
      </div>
      <div class="pill" :class="chart.delta >= 0 ? 'pill-needs_review' : 'pill-verified'">
        7d: {{ chart.delta >= 0 ? '+' : '' }}{{ formatINR(chart.delta) }} ({{ chart.delta >= 0 ? '+' : '' }}{{ chart.deltaPct }}%)
      </div>
    </div>

    <svg :viewBox="`0 0 ${width} ${height}`" class="chart-svg" role="img" aria-label="Reference price trend">
      <defs>
        <linearGradient id="sahidaamArea" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" :stop-color="color" stop-opacity="0.24" />
          <stop offset="100%" :stop-color="color" stop-opacity="0.02" />
        </linearGradient>
      </defs>

      <line :x1="padX" :y1="padY" :x2="width - padX" :y2="padY" stroke="#e6dccb" stroke-dasharray="4 4" />
      <line :x1="padX" :y1="height / 2" :x2="width - padX" :y2="height / 2" stroke="#f0e7d8" stroke-dasharray="3 4" />
      <line :x1="padX" :y1="height - padY" :x2="width - padX" :y2="height - padY" stroke="#e6dccb" />

      <path :d="chart.areaPath" fill="url(#sahidaamArea)" />
      <path :d="chart.linePath" fill="none" :stroke="color" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />

      <g v-for="(c, idx) in chart.coords" :key="idx">
        <circle
          :cx="c.x"
          :cy="c.y"
          :r="idx === chart.coords.length - 1 ? 5.5 : 4"
          :fill="idx === chart.coords.length - 1 ? color : '#fff'"
          :stroke="color"
          stroke-width="2.5"
        >
          <title>{{ c.date }}: {{ formatINR(c.reference_price) }} / {{ unit }}</title>
        </circle>
        <text :x="c.x" :y="height - 10" text-anchor="middle" font-size="11.5" fill="#78716c">{{ c.date }}</text>
      </g>

      <text :x="padX" :y="padY - 10" font-size="11.5" font-weight="600" fill="#57534e">High: {{ formatINR(chart.max) }}</text>
      <text :x="width - padX" :y="padY - 10" text-anchor="end" font-size="11.5" font-weight="600" fill="#57534e">Low: {{ formatINR(chart.min) }}</text>
    </svg>
  </div>
  <div v-else class="muted small">No historical trend points available.</div>
</template>

<style scoped>
.chart-wrap {
  width: 100%;
  overflow-x: auto;
}
.chart-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
  margin-bottom: 0.5rem;
}
.chart-svg {
  width: 100%;
  height: auto;
  display: block;
}
</style>
