<script setup lang="ts">
import { computed, ref } from "vue"
import { Chart, type ChartConfiguration, type Plugin } from "chart.js"
import { DatabaseIcon } from "@lucide/vue"

import ChartCanvas from "@/components/chart-canvas.vue"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  MONTHS_SHORT,
  money,
  num,
  periodLabel,
} from "@/lib/format"
import { chartTheme, shadcnScales, shadcnTooltip } from "@/lib/chart-theme"
import { store, years } from "@/store"

const COLORS = {
  hvs: "#0ea5e9",
  gvs: "#f97316",
  elec: "#eab308",
  rent: "#ec4899",
  total: "#8b5cf6",
}

const latestYear = computed(() =>
  store.records.length
    ? String(store.records[store.records.length - 1].year)
    : String(new Date().getFullYear())
)

/** "all" / конкретный год — один год; "all" — вся история */
const selectedYear = ref<string>(latestYear.value)
const isAll = computed(() => selectedYear.value === "all")
const year = computed(() =>
  isAll.value ? "all" : selectedYear.value || latestYear.value
)

const yearRecords = computed(() =>
  isAll.value
    ? store.records
    : store.records.filter((r) => String(r.year) === year.value)
)

/** Подписи месяцев; в режиме «все годы» добавляем две цифры года */
const chartLabels = computed(() =>
  yearRecords.value.map((r) =>
    isAll.value
      ? `${MONTHS_SHORT[r.month - 1]} ${String(r.year).slice(2)}`
      : MONTHS_SHORT[r.month - 1]
  )
)

const last = computed(() => yearRecords.value[yearRecords.value.length - 1] ?? null)

/** Предыдущая запись по всей истории (может быть из прошлого года) */
const prev = computed(() => {
  if (!last.value) return null
  const idx = store.records.findIndex((r) => r.id === last.value!.id)
  return idx > 0 ? store.records[idx - 1] : null
})

const delta = computed(() =>
  last.value && prev.value ? last.value.total - prev.value.total : null
)
const deltaPct = computed(() => {
  if (!last.value || !prev.value || prev.value.total === 0) return null
  return (last.value.total / prev.value.total - 1) * 100
})

// --- Графики ---

/** Сумма «Итого» в центре кольцевой диаграммы */
const centerTextPlugin: Plugin = {
  id: "centerText",
  afterDraw(chart) {
    if ((chart.config as ChartConfiguration).type !== "doughnut") return
    const area = chart.chartArea
    if (!area) return
    const values = (chart.data.datasets[0].data ?? []) as number[]
    const total = values.reduce((sum, v) => sum + (Number(v) || 0), 0)
    const x = (area.left + area.right) / 2
    const y = (area.top + area.bottom) / 2
    const t = chartTheme()
    const ctx = chart.ctx
    const family = Chart.defaults.font.family || "sans-serif"
    ctx.save()
    ctx.textAlign = "center"
    ctx.textBaseline = "middle"
    ctx.fillStyle = t.tick
    ctx.font = `11px ${family}`
    ctx.fillText("Итого", x, y - 10)
    ctx.fillStyle = t.tooltipText
    ctx.font = `600 16px ${family}`
    ctx.fillText(money(total), x, y + 9)
    ctx.restore()
  },
}

const lineConfig = computed<ChartConfiguration>(() => {
  const t = chartTheme()
  return {
    type: "line",
    data: {
      labels: chartLabels.value,
      datasets: [
        {
          label: "Итого, ₽",
          data: yearRecords.value.map((r) => r.total),
          borderColor: COLORS.total,
          backgroundColor: (ctx: any) => {
            const area = ctx.chart.chartArea
            if (!area) return "rgba(139, 92, 246, 0.10)"
            const g = ctx.chart.ctx.createLinearGradient(
              0,
              area.top,
              0,
              area.bottom
            )
            g.addColorStop(0, "rgba(139, 92, 246, 0.35)")
            g.addColorStop(1, "rgba(139, 92, 246, 0.02)")
            return g
          },
          fill: true,
          tension: 0.45,
          borderWidth: 2,
          pointRadius: 0,
          pointHitRadius: 16,
          pointHoverRadius: 4,
          pointHoverBackgroundColor: COLORS.total,
          pointHoverBorderColor: t.surface,
          pointHoverBorderWidth: 2,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { display: false },
        tooltip: {
          ...shadcnTooltip(t),
          callbacks: {
            label: (ctx: any) => ` Итого: ${money(ctx.parsed.y)}`,
          },
        },
      },
      // Линейный график — автомасштаб: динамика видна даже при
      // почти постоянных суммах
      scales: shadcnScales(t, { beginAtZero: false }),
    },
  }
})

const barConfig = computed<ChartConfiguration>(() => {
  const t = chartTheme()
  const series = [
    { label: "ХВС", color: COLORS.hvs, data: yearRecords.value.map((r) => r.hvs_cost) },
    { label: "ГВС", color: COLORS.gvs, data: yearRecords.value.map((r) => r.gvs_cost) },
    { label: "Электроэнергия", color: COLORS.elec, data: yearRecords.value.map((r) => r.elec_cost) },
    { label: "Аренда", color: COLORS.rent, data: yearRecords.value.map((r) => r.rent) },
  ]
  // Скругляем только верхний непустой сегмент стопки — как в shadcn
  const topIdx = series[0].data.map((_, i) => {
    for (let j = series.length - 1; j >= 0; j--) {
      if ((series[j].data[i] ?? 0) > 0) return j
    }
    return -1
  })
  return {
    type: "bar",
    data: {
      labels: chartLabels.value,
      datasets: series.map((s) => ({
        label: s.label,
        data: s.data,
        backgroundColor: s.color,
        stack: "s",
        maxBarThickness: 36,
        borderRadius: (ctx: any) =>
          topIdx[ctx.dataIndex] === ctx.datasetIndex
            ? { topLeft: 5, topRight: 5 }
            : 0,
      })),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: shadcnLegend(t),
        tooltip: {
          ...shadcnTooltip(t),
          callbacks: {
            label: (ctx: any) => ` ${ctx.dataset.label}: ${money(ctx.parsed.y)}`,
          },
        },
      },
      scales: shadcnScales(t, { stacked: true }),
    },
  }
})

const doughnutConfig = computed<ChartConfiguration>(() => {
  const t = chartTheme()
  return {
    type: "doughnut",
    data: {
      labels: ["ХВС", "ГВС", "Электроэнергия", "Аренда"],
      datasets: [
        {
          data: last.value
            ? [
                last.value.hvs_cost,
                last.value.gvs_cost,
                last.value.elec_cost,
                last.value.rent,
              ]
            : [0, 0, 0, 0],
          backgroundColor: [COLORS.hvs, COLORS.gvs, COLORS.elec, COLORS.rent],
          borderWidth: 0,
          hoverOffset: 6,
        },
      ],
    },
    plugins: [centerTextPlugin],
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "72%",
      spacing: 2,
      plugins: {
        legend: shadcnLegend(t),
        tooltip: {
          ...shadcnTooltip(t),
          callbacks: {
            label: (ctx: any) => ` ${ctx.label}: ${money(ctx.parsed)}`,
          },
        },
      },
    },
  }
})

function shadcnLegend(t: ReturnType<typeof chartTheme>) {
  return {
    position: "bottom" as const,
    labels: {
      usePointStyle: true,
      pointStyle: "circle" as const,
      boxWidth: 8,
      boxHeight: 8,
      padding: 16,
      color: t.tick,
      font: { size: 12 },
    },
  }
}
</script>

<template>
  <div class="grid gap-4">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-xl font-semibold tracking-tight">Дашборд</h1>
        <p class="text-sm text-muted-foreground">
          {{
            isAll
              ? "Расходы по месяцам за всю историю"
              : `Расходы по месяцам за ${year} год`
          }}
        </p>
      </div>
      <Select v-model="selectedYear">
        <SelectTrigger class="w-40">
          <SelectValue placeholder="Год" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">Все годы</SelectItem>
          <SelectItem v-for="y in years" :key="y" :value="String(y)">
            {{ y }}
          </SelectItem>
        </SelectContent>
      </Select>
    </div>

    <Empty v-if="!store.records.length">
      <EmptyHeader>
        <EmptyMedia variant="icon"><DatabaseIcon /></EmptyMedia>
        <EmptyTitle>Данных пока нет</EmptyTitle>
        <EmptyDescription>
          Добавьте записи на вкладке «Записи» или импортируйте Excel-файл.
        </EmptyDescription>
      </EmptyHeader>
    </Empty>

    <template v-else>
      <!-- Статистика -->
      <div class="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card size="sm">
          <CardHeader>
            <CardTitle class="text-sm font-medium text-muted-foreground">
              Расход за последний месяц
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p class="text-2xl font-semibold tabular-nums">
              {{ last ? money(last.total) : "—" }}
            </p>
            <p v-if="delta !== null" class="mt-1 text-sm">
              <span
                :class="delta >= 0 ? 'text-red-600 dark:text-red-400' : 'text-emerald-600 dark:text-emerald-400'"
                class="font-medium"
              >
                {{ delta >= 0 ? "+" : "" }}{{ money(delta) }}
              </span>
              <span v-if="deltaPct !== null" class="text-muted-foreground">
                ({{ delta >= 0 ? "+" : "" }}{{ num(deltaPct, 1) }}%)
              </span>
              <span class="text-muted-foreground"> к прошлому месяцу</span>
            </p>
          </CardContent>
        </Card>

        <Card size="sm">
          <CardHeader>
            <CardTitle class="flex items-center gap-2 text-sm font-medium text-muted-foreground">
              <span class="inline-block h-2.5 w-2.5 rounded-full" :style="{ background: COLORS.hvs }" />
              Холодное водоснабжение
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p class="text-2xl font-semibold tabular-nums">
              {{ last ? money(last.hvs_cost) : "—" }}
            </p>
            <p class="text-sm text-muted-foreground tabular-nums">
              расход: {{ last ? num(last.hvs_consumption) + " м³" : "—" }}
            </p>
          </CardContent>
        </Card>

        <Card size="sm">
          <CardHeader>
            <CardTitle class="flex items-center gap-2 text-sm font-medium text-muted-foreground">
              <span class="inline-block h-2.5 w-2.5 rounded-full" :style="{ background: COLORS.gvs }" />
              Горячее водоснабжение
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p class="text-2xl font-semibold tabular-nums">
              {{ last ? money(last.gvs_cost) : "—" }}
            </p>
            <p class="text-sm text-muted-foreground tabular-nums">
              расход: {{ last ? num(last.gvs_consumption) + " м³" : "—" }}
            </p>
          </CardContent>
        </Card>

        <Card size="sm">
          <CardHeader>
            <CardTitle class="flex items-center gap-2 text-sm font-medium text-muted-foreground">
              <span class="inline-block h-2.5 w-2.5 rounded-full" :style="{ background: COLORS.elec }" />
              Электроэнергия
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p class="text-2xl font-semibold tabular-nums">
              {{ last ? money(last.elec_cost) : "—" }}
            </p>
            <p class="text-sm text-muted-foreground tabular-nums">
              расход: {{ last ? num(last.elec_consumption) + " кВт·ч" : "—" }}
            </p>
          </CardContent>
        </Card>
      </div>

      <!-- Линейный график + структура -->
      <div class="grid gap-4 lg:grid-cols-3">
        <Card class="lg:col-span-2">
          <CardHeader>
            <CardTitle>Динамика итоговых расходов, ₽</CardTitle>
            <CardDescription>Сумма всех платежей по месяцам</CardDescription>
          </CardHeader>
          <CardContent>
            <ChartCanvas :config="lineConfig" class="h-60 sm:h-72" />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Структура последнего месяца</CardTitle>
            <CardDescription>{{ last ? periodLabel(last.year, last.month) : "—" }}</CardDescription>
          </CardHeader>
          <CardContent>
            <ChartCanvas :config="doughnutConfig" class="h-60 sm:h-72" />
          </CardContent>
        </Card>
      </div>

      <!-- Стопочная диаграмма -->
      <Card>
        <CardHeader>
          <CardTitle>Расходы по видам, ₽ ({{ isAll ? "все годы" : year }})</CardTitle>
          <CardDescription>Вклад каждого вида платежа в итоговую сумму</CardDescription>
        </CardHeader>
        <CardContent>
          <ChartCanvas :config="barConfig" class="h-64 sm:h-80" />
        </CardContent>
      </Card>
    </template>
  </div>
</template>