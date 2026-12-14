<script setup lang="ts">
import { Chart, registerables, type ChartConfiguration } from "chart.js"
import { onBeforeUnmount, onMounted, ref, watch } from "vue"

Chart.register(...registerables)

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
