<script setup>
import { computed } from 'vue'
import { formatINR } from '../utils/format'

const props = defineProps({
  points: { type: Array, default: () => [] },
  unit: { type: String, default: '10g' },
  color: { type: String, default: '#b45309' },
})

const width = 560
const height = 190
const padX = 44
const padY = 24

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

  return { coords, linePath, areaPath, min, max }
})
</script>

<template>
  <div v-if="chart" class="chart-wrap">
    <svg :viewBox="`0 0 ${width} ${height}`" class="chart-svg" role="img" aria-label="Reference price trend">
      <defs>
        <linearGradient id="sahidaamArea" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" :stop-color="color" stop-opacity="0.24" />
          <stop offset="100%" :stop-color="color" stop-opacity="0.02" />
        </linearGradient>
      </defs>

      <!-- Subtle grid lines -->
      <line :x1="padX" :y1="padY" :x2="width - padX" :y2="padY" stroke="#e6dccb" stroke-dasharray="4 4" />
      <line :x1="padX" :y1="height - padY" :x2="width - padX" :y2="height - padY" stroke="#e6dccb" />

      <path :d="chart.areaPath" fill="url(#sahidaamArea)" />
      <path :d="chart.linePath" fill="none" :stroke="color" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />

      <g v-for="(c, idx) in chart.coords" :key="idx">
        <circle :cx="c.x" :cy="c.y" r="4.5" fill="#fff" :stroke="color" stroke-width="2.5">
          <title>{{ c.date }}: {{ formatINR(c.reference_price) }} / {{ unit }}</title>
        </circle>
        <text :x="c.x" :y="height - 6" text-anchor="middle" font-size="11" fill="#78716c">{{ c.date }}</text>
      </g>

      <text :x="padX" :y="padY - 7" font-size="11" font-weight="600" fill="#57534e">High: {{ formatINR(chart.max) }}</text>
      <text :x="width - padX" :y="padY - 7" text-anchor="end" font-size="11" font-weight="600" fill="#57534e">Low: {{ formatINR(chart.min) }}</text>
    </svg>
  </div>
  <div v-else class="muted small">No historical trend points available.</div>
</template>

<style scoped>
.chart-wrap {
  width: 100%;
  overflow-x: auto;
}
.chart-svg {
  width: 100%;
  height: auto;
  display: block;
}
</style>
