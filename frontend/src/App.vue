<script setup lang="ts">
import { onMounted, ref, type Component } from "vue"
import {
  CheckCircle2,
  LayoutDashboard,
  ReceiptText,
  Settings,
  Table2,
  XCircle,
} from "lucide-vue-next"

import DashboardView from "@/views/DashboardView.vue"
import RecordsView from "@/views/RecordsView.vue"
import SettingsView from "@/views/SettingsView.vue"
import TariffsView from "@/views/TariffsView.vue"
import { cn } from "@/lib/utils"
import { loadAll, store } from "@/store"
import { toast } from "@/toast"

type Tab = "dashboard" | "records" | "tariffs" | "settings"

const tab = ref<Tab>("dashboard")

const tabs: { id: Tab; label: string; icon: Component }[] = [
  { id: "dashboard", label: "Дашборд", icon: LayoutDashboard },
  { id: "records", label: "Записи", icon: Table2 },
  { id: "tariffs", label: "Тарифы", icon: ReceiptText },
  { id: "settings", label: "Настройки", icon: Settings },
]

onMounted(loadAll)
</script>

<template>
  <div class="min-h-screen bg-background">
    <header class="sticky top-0 z-40 border-b bg-background/95 backdrop-blur">
      <div class="mx-auto flex max-w-7xl flex-wrap items-center gap-2 px-3 py-2.5 sm:gap-3 sm:px-6 sm:py-3">
        <div class="flex items-center gap-2">
          <span class="text-xl">🏠</span>
          <span class="text-lg font-semibold tracking-tight">HomeTracker</span>
        </div>
        <nav class="ml-auto flex flex-wrap gap-1">
          <button
            v-for="t in tabs"
            :key="t.id"
            type="button"
            :class="
              cn(
                'inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-sm font-medium transition-colors sm:px-3',
                tab === t.id
                  ? 'bg-primary text-primary-foreground shadow'
                  : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground'
              )
            "
            :title="t.label"
            @click="tab = t.id"
          >
            <component :is="t.icon" class="h-4 w-4" />
            <span class="hidden sm:inline">{{ t.label }}</span>
          </button>
        </nav>
      </div>
    </header>

    <main class="mx-auto max-w-7xl px-3 py-4 sm:px-6 sm:py-6">
      <div
        v-if="store.loading && !store.records.length"
        class="py-20 text-center text-muted-foreground"
      >
        Загрузка данных…
      </div>
      <div
        v-else-if="store.error"
        class="rounded-xl border border-destructive/30 bg-destructive/5 p-6 text-sm text-destructive"
      >
        {{ store.error }}
      </div>
      <DashboardView v-else-if="tab === 'dashboard'" />
      <RecordsView v-else-if="tab === 'records'" />
      <TariffsView v-else-if="tab === 'tariffs'" />
      <SettingsView v-else-if="tab === 'settings'" />
    </main>

    <!-- Тост -->
    <Teleport to="body">
      <div
        :class="
          cn(
            'fixed bottom-4 right-3 z-[60] flex max-w-[calc(100vw-1.5rem)] items-center gap-2 rounded-lg border px-4 py-3 text-sm shadow-lg transition-all sm:right-4',
            toast.visible
              ? 'translate-y-0 opacity-100'
              : 'pointer-events-none translate-y-2 opacity-0',
            toast.type === 'error'
              ? 'border-destructive/30 bg-destructive text-destructive-foreground'
              : 'border-border bg-background text-foreground'
          )
        "
      >
        <CheckCircle2 v-if="toast.type === 'success'" class="h-4 w-4 text-emerald-500" />
        <XCircle v-else class="h-4 w-4" />
        {{ toast.message }}
      </div>
    </Teleport>
  </div>
</template>
