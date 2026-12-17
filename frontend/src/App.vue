<script setup lang="ts">
import { onMounted, ref, type Component } from "vue"
import {
  LayoutDashboardIcon,
  ReceiptTextIcon,
  SettingsIcon,
  Table2Icon,
} from "@lucide/vue"

import DashboardView from "@/views/DashboardView.vue"
import RecordsView from "@/views/RecordsView.vue"
import SettingsView from "@/views/SettingsView.vue"
import TariffsView from "@/views/TariffsView.vue"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Toaster } from "@/components/ui/sonner"
import { cn } from "@/lib/utils"
import { loadAll, store } from "@/store"
import { theme } from "@/theme"

type Tab = "dashboard" | "records" | "tariffs" | "settings"

const tab = ref<Tab>("dashboard")

const tabs: { id: Tab; label: string; icon: Component }[] = [
  { id: "dashboard", label: "Обзор", icon: LayoutDashboardIcon },
  { id: "records", label: "Записи", icon: Table2Icon },
  { id: "tariffs", label: "Тарифы", icon: ReceiptTextIcon },
  { id: "settings", label: "Настройки", icon: SettingsIcon },
]

onMounted(loadAll)
</script>

<template>
  <div class="min-h-screen bg-background">
    <header class="sticky top-0 z-40 border-b bg-background/95 backdrop-blur">
      <div class="mx-auto flex max-w-7xl flex-wrap items-center gap-2 px-3 py-2.5 sm:gap-3 sm:px-6 sm:py-3">
        <div class="flex items-center gap-2">
          <span
            class="inline-flex size-7 items-center justify-center rounded-md bg-primary text-primary-foreground"
          >
            <svg viewBox="0 0 32 32" class="size-5" fill="currentColor" aria-hidden="true">
              <polygon points="16,5.5 4,17.5 28,17.5" />
              <rect x="7.5" y="17.5" width="17" height="9" />
            </svg>
          </span>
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
            <component :is="t.icon" class="size-4" />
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
      <Alert v-else-if="store.error" variant="destructive">
        <AlertDescription>{{ store.error }}</AlertDescription>
      </Alert>
      <DashboardView v-else-if="tab === 'dashboard'" />
      <RecordsView v-else-if="tab === 'records'" />
      <TariffsView v-else-if="tab === 'tariffs'" />
      <SettingsView v-else-if="tab === 'settings'" />
    </main>

    <Toaster :theme="theme.mode" />
  </div>
</template>
