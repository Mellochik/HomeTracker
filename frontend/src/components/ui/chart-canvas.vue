<script setup lang="ts">
import { Chart, registerables, type ChartConfiguration } from "chart.js"
import { onBeforeUnmount, onMounted, ref, watch } from "vue"

Chart.register(...registerables)

/** Подписи осей, легенды и сетка под текущую тему */
function applyChartTheme() {
  const dark = document.documentElement.classList.contains("dark")
  Chart.defaults.color = dark ? "#a3a3a3" : "#525252"
  Chart.defaults.borderColor = dark
    ? "rgba(255, 255, 255, 0.08)"
    : "rgba(0, 0, 0, 0.08)"
}

const props = defineProps<{
  config: ChartConfiguration
  /** Класс контейнера; высота должна быть задана (напр. h-72) */
  class?: string
}>()

const canvasRef = ref<HTMLCanvasElement | null>(null)
let chart: Chart | null = null

function render() {
  chart?.destroy()
  chart = null
  if (!canvasRef.value) return
  applyChartTheme()
  chart = new Chart(canvasRef.value, props.config)
}

onMounted(render)
watch(() => props.config, render, { deep: true })
onBeforeUnmount(() => chart?.destroy())
</script>

<template>
  <div :class="props.class" class="relative">
    <canvas ref="canvasRef"></canvas>
  </div>
</template>
