<script setup lang="ts">
import { ref, type Component } from "vue"
import { Download, Monitor, Moon, Sun, Upload } from "lucide-vue-next"

import Button from "@/components/ui/button.vue"
import ConfirmDialog from "@/components/ConfirmDialog.vue"
import Input from "@/components/ui/input.vue"
import Label from "@/components/ui/label.vue"
import { money } from "@/lib/format"
import { loadAll, saveRent, store } from "@/store"
import { showToast } from "@/toast"
import { api } from "@/api"
import { setThemeMode, theme, type ThemeMode } from "@/theme"

const themeOptions: { value: ThemeMode; label: string; icon: Component }[] = [
  { value: "system", label: "Системная", icon: Monitor },
  { value: "light", label: "Светлая", icon: Sun },
  { value: "dark", label: "Тёмная", icon: Moon },
]

const rentInput = ref(String(store.rent))
const savingRent = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)
const confirmImport = ref(false)
const importing = ref(false)

async function saveRentForm() {
  const value = Number(rentInput.value)
  if (!isFinite(value) || value < 0) {
    showToast("Аренда должна быть неотрицательным числом", "error")
    return
  }
  savingRent.value = true
  try {
    await saveRent(value)
    rentInput.value = String(store.rent)
    showToast("Настройки сохранены")
  } catch (e) {
    showToast(e instanceof Error ? e.message : "Не удалось сохранить", "error")
  } finally {
    savingRent.value = false
  }
}

function pickFile() {
  fileInput.value?.click()
}

async function onImportConfirmed() {
  const file = pendingFile.value
  pendingFile.value = null
  if (!file) return
  importing.value = true
  try {
    const summary = await api.importExcel(file)
    await loadAll()
    showToast(
      `Импортировано: ${summary.records} записей, ${summary.tariffs} тарифов, аренда ${money(summary.rent ?? 0)}`
    )
  } catch (e) {
    showToast(e instanceof Error ? e.message : "Ошибка импорта", "error")
  } finally {
    importing.value = false
  }
}

const pendingFile = ref<File | null>(null)

function onFile(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ""
  if (!file) return
  pendingFile.value = file
  confirmImport.value = true
}

async function doExport() {
  try {
    await api.exportExcel()
    showToast("Файл hometracker.xlsx выгружен")
  } catch {
    showToast("Не удалось выгрузить файл", "error")
  }
}
</script>

<template>
  <div class="grid gap-4">
    <div>
      <h1 class="text-xl font-semibold tracking-tight">Настройки</h1>
      <p class="text-sm text-muted-foreground">Общие параметры учёта</p>
    </div>

    <div class="rounded-xl border bg-card p-4 shadow-sm sm:p-6">
      <h3 class="font-semibold leading-none tracking-tight">Оформление</h3>
      <p class="mt-1 text-sm text-muted-foreground">
        Тема интерфейса. «Системная» автоматически следует настройкам вашей ОС.
      </p>
      <div class="mt-4 flex flex-wrap gap-2">
        <Button
          v-for="opt in themeOptions"
          :key="opt.value"
          :variant="theme.mode === opt.value ? 'default' : 'outline'"
          @click="setThemeMode(opt.value)"
        >
          <component :is="opt.icon" />
          {{ opt.label }}
        </Button>
      </div>
    </div>

    <div class="rounded-xl border bg-card p-4 shadow-sm sm:p-6">
      <h3 class="font-semibold leading-none tracking-tight">Аренда</h3>
      <p class="mt-1 text-sm text-muted-foreground">
        Фиксированный ежемесячный платёж, который включается в итог каждого месяца.
      </p>
      <div class="mt-4 flex items-end gap-2">
        <div class="grid w-40 gap-1.5">
          <Label>Аренда, ₽/мес</Label>
          <Input v-model="rentInput" type="number" step="1" min="0" />
        </div>
        <Button :disabled="savingRent" @click="saveRentForm">
          {{ savingRent ? "Сохранение…" : "Сохранить" }}
        </Button>
      </div>
      <p class="mt-2 text-sm text-muted-foreground">Сейчас: {{ money(store.rent) }}</p>
    </div>

    <div class="rounded-xl border bg-card p-4 shadow-sm sm:p-6">
      <h3 class="font-semibold leading-none tracking-tight">Excel</h3>
      <p class="mt-1 text-sm text-muted-foreground">
        Импорт полностью заменяет данные в базе содержимым файла в формате
        «Счетчики.xlsx» (год/месяцы, показания в столбцах B–D, аренда в L,
        тарифы в M–P). Колонка «Пометки» не используется.
      </p>
      <div class="mt-4 flex flex-wrap gap-2">
        <Button variant="outline" :disabled="importing" @click="pickFile">
          <Upload /> {{ importing ? "Импорт…" : "Импортировать Excel" }}
        </Button>
        <Button variant="outline" @click="doExport">
          <Download /> Выгрузить Excel
        </Button>
      </div>
      <input ref="fileInput" type="file" accept=".xlsx" class="hidden" @change="onFile" />
    </div>

    <div class="rounded-xl border bg-card p-4 shadow-sm sm:p-6">
      <h3 class="font-semibold leading-none tracking-tight">Как считается</h3>
      <ul class="mt-2 list-disc space-y-1 pl-5 text-sm text-muted-foreground">
        <li>Расход за месяц = текущие показания − показания предыдущего месяца.</li>
        <li>Сумма = расход × тариф. Тариф выбирается по месяцу записи (последний с датой начала не позже этого месяца).</li>
        <li>Итого = ХВС + ГВС + электроэнергия + аренда.</li>
        <li>У первой записи в базе расхода нет — только сумма аренды.</li>
      </ul>
    </div>

    <div class="rounded-xl border bg-card p-4 shadow-sm sm:p-6">
      <h3 class="font-semibold leading-none tracking-tight">О приложении</h3>
      <p class="mt-2 text-sm text-muted-foreground">
        HomeTracker — замена Excel-таблицы «Счетчики.xlsx» для учёта
        коммунальных расходов. Стек: FastAPI + SQLAlchemy + SQLite (backend),
        Vue 3 + Tailwind CSS + shadcn-style UI + Chart.js (frontend).
        Данные хранятся в файле <code class="rounded bg-muted px-1 py-0.5">data/hometracker.db</code>.
      </p>
    </div>

    <ConfirmDialog
      v-model:open="confirmImport"
      title="Импортировать Excel?"
      description="Все текущие данные в базе будут полностью заменены содержимым файла. Действие необратимо."
      confirm-text="Импортировать"
      danger
      @confirm="onImportConfirmed"
    />
  </div>
</template>
