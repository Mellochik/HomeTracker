<script setup lang="ts">
import { computed, ref } from "vue"
import type { ChartConfiguration } from "chart.js"

import ChartCanvas from "@/components/ui/chart-canvas.vue"
import Select from "@/components/ui/select.vue"
import { MONTHS_SHORT, money, moneyCompact, num } from "@/lib/format"
import { store, years } from "@/store"

const COLORS = {
  hvs: "#0ea5e9",
  gvs: "#f97316",
  elec: "#eab308",
  rent: "#94a3b8",
  total: "#8b5cf6",
}

const latestYear = computed(() =>
  store.records.length
    ? String(store.records[store.records.length - 1].year)
    : String(new Date().getFullYear())
)

/** "" / конкретный год — один год; "all" — вся история */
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

const lineConfig = computed<ChartConfiguration>(() => ({
  type: "line",
  data: {
    labels: chartLabels.value,
    datasets: [
      {
        label: "Итого, ₽",
        data: yearRecords.value.map((r) => r.total),
        borderColor: COLORS.total,
        backgroundColor: "rgba(139, 92, 246, 0.10)",
        fill: true,
        tension: 0.3,
        pointRadius: 3,
        pointBackgroundColor: COLORS.total,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: false },
      tooltip: {
        callbacks: {
          label: (ctx: any) => ` Итого: ${money(ctx.parsed.y)}`,
        },
      },
    },
    scales: {
      y: {
        ticks: {
          callback: (v: unknown) => moneyCompact(Number(v)),
        },
      },
      x: { grid: { display: false } },
    },
  },
}))

const barConfig = computed<ChartConfiguration>(() => ({
  type: "bar",
  data: {
    labels: chartLabels.value,
    datasets: [
      {
        label: "ХВС",
        data: yearRecords.value.map((r) => r.hvs_cost),
        backgroundColor: COLORS.hvs,
        stack: "s",
      },
      {
        label: "ГВС",
        data: yearRecords.value.map((r) => r.gvs_cost),
        backgroundColor: COLORS.gvs,
        stack: "s",
      },
      {
        label: "Электроэнергия",
        data: yearRecords.value.map((r) => r.elec_cost),
        backgroundColor: COLORS.elec,
        stack: "s",
      },
      {
        label: "Аренда",
        data: yearRecords.value.map((r) => r.rent),
        backgroundColor: COLORS.rent,
        stack: "s",
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: "bottom",
        labels: { boxWidth: 12, boxHeight: 12, usePointStyle: true },
      },
      tooltip: {
        callbacks: {
          label: (ctx: any) => ` ${ctx.dataset.label}: ${money(ctx.parsed.y)}`,
        },
      },
    },
    scales: {
      x: { stacked: true, grid: { display: false } },
      y: {
        stacked: true,
        ticks: { callback: (v: unknown) => moneyCompact(Number(v)) },
      },
    },
  },
}))

const doughnutConfig = computed<ChartConfiguration>(() => ({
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
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    cutout: "62%",
    plugins: {
      legend: { position: "bottom", labels: { boxWidth: 12, boxHeight: 12 } },
      tooltip: {
        callbacks: {
          label: (ctx: any) => ` ${ctx.label}: ${money(ctx.parsed)}`,
        },
      },
    },
  },
}))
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
      <Select v-model="selectedYear" class="w-40">
        <option value="all">Все годы</option>
        <option v-for="y in years" :key="y" :value="String(y)">{{ y }}</option>
      </Select>
    </div>

    <div v-if="!store.records.length" class="rounded-xl border p-10 text-center text-muted-foreground">
      Данных пока нет. Добавьте записи на вкладке «Записи» или импортируйте Excel-файл.
    </div>

    <template v-else>
      <!-- Статистика -->
      <div class="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div class="rounded-xl border bg-card p-5 shadow-sm">
          <p class="text-sm text-muted-foreground">
            Расход за последний месяц
          </p>
          <p class="mt-1 text-2xl font-semibold tabular-nums">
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
        </div>

        <div class="rounded-xl border bg-card p-5 shadow-sm">
          <p class="flex items-center gap-2 text-sm text-muted-foreground">
            <span class="inline-block h-2.5 w-2.5 rounded-full" :style="{ background: COLORS.hvs }" />
            Холодное водоснабжение
          </p>
          <p class="mt-1 text-2xl font-semibold tabular-nums">
            {{ last ? money(last.hvs_cost) : "—" }}
          </p>
          <p class="mt-1 text-sm text-muted-foreground tabular-nums">
            расход: {{ last ? num(last.hvs_consumption) + " м³" : "—" }}
          </p>
        </div>

        <div class="rounded-xl border bg-card p-5 shadow-sm">
          <p class="flex items-center gap-2 text-sm text-muted-foreground">
            <span class="inline-block h-2.5 w-2.5 rounded-full" :style="{ background: COLORS.gvs }" />
            Горячее водоснабжение
          </p>
          <p class="mt-1 text-2xl font-semibold tabular-nums">
            {{ last ? money(last.gvs_cost) : "—" }}
          </p>
          <p class="mt-1 text-sm text-muted-foreground tabular-nums">
            расход: {{ last ? num(last.gvs_consumption) + " м³" : "—" }}
          </p>
        </div>

        <div class="rounded-xl border bg-card p-5 shadow-sm">
          <p class="flex items-center gap-2 text-sm text-muted-foreground">
            <span class="inline-block h-2.5 w-2.5 rounded-full" :style="{ background: COLORS.elec }" />
            Электроэнергия
          </p>
          <p class="mt-1 text-2xl font-semibold tabular-nums">
            {{ last ? money(last.elec_cost) : "—" }}
          </p>
          <p class="mt-1 text-sm text-muted-foreground tabular-nums">
            расход: {{ last ? num(last.elec_consumption) + " кВт·ч" : "—" }}
          </p>
        </div>
      </div>

      <!-- Линейный график + структура -->
      <div class="grid gap-4 lg:grid-cols-3">
        <div class="rounded-xl border bg-card shadow-sm lg:col-span-2">
          <div class="p-6 pb-2">
            <h3 class="font-semibold leading-none tracking-tight">
              Динамика итоговых расходов, ₽
            </h3>
          </div>
          <div class="p-6 pt-2">
            <ChartCanvas :config="lineConfig" class="h-72" />
          </div>
        </div>
        <div class="rounded-xl border bg-card shadow-sm">
          <div class="p-6 pb-2">
            <h3 class="font-semibold leading-none tracking-tight">
              Структура последнего месяца
            </h3>
          </div>
          <div class="p-6 pt-2">
            <ChartCanvas :config="doughnutConfig" class="h-72" />
          </div>
        </div>
      </div>

      <!-- Стопочная диаграмма -->
      <div class="rounded-xl border bg-card shadow-sm">
        <div class="p-6 pb-2">
          <h3 class="font-semibold leading-none tracking-tight">
            Расходы по видам, ₽ ({{ isAll ? "все годы" : year }})
          </h3>
        </div>
        <div class="p-6 pt-2">
          <ChartCanvas :config="barConfig" class="h-80" />
        </div>
      </div>
    </template>
  </div>
</template>
