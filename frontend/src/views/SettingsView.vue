<script setup lang="ts">
import { computed, ref, type Component } from "vue"
import { toast } from "vue-sonner"
import { DownloadIcon, FileSpreadsheetIcon, MonitorIcon, MoonIcon, SunIcon, UploadIcon } from "@lucide/vue"

import { Button } from "@/components/ui/button"
import ConfirmDialog from "@/components/ConfirmDialog.vue"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Field, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { money } from "@/lib/format"
import { loadAll, saveRent, store } from "@/store"
import { api } from "@/api"
import { setThemeMode, theme, type ThemeMode } from "@/theme"

const themeOptions: { value: ThemeMode; label: string; icon: Component }[] = [
  { value: "system", label: "Системная", icon: MonitorIcon },
  { value: "light", label: "Светлая", icon: SunIcon },
  { value: "dark", label: "Тёмная", icon: MoonIcon },
]

const themeMode = computed<string>({
  get: () => theme.mode,
  set: (v) => setThemeMode(v as ThemeMode),
})

const rentInput = ref(String(store.rent))
const savingRent = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)
const confirmImport = ref(false)
const importing = ref(false)

async function saveRentForm() {
  const value = Number(rentInput.value)
  if (!isFinite(value) || value < 0) {
    toast.error("Аренда должна быть неотрицательным числом")
    return
  }
  savingRent.value = true
  try {
    await saveRent(value)
    rentInput.value = String(store.rent)
    toast.success("Настройки сохранены")
  } catch (e) {
    toast.error(e instanceof Error ? e.message : "Не удалось сохранить")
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
    toast.success(
      `Импортировано: ${summary.records} записей, ${summary.tariffs} тарифов, аренда ${money(summary.rent ?? 0)}`
    )
  } catch (e) {
    toast.error(e instanceof Error ? e.message : "Ошибка импорта")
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
    toast.success("Файл hometracker.xlsx выгружен")
  } catch {
    toast.error("Не удалось выгрузить файл")
  }
}

async function downloadTemplate() {
  try {
    await api.downloadImportTemplate()
    toast.success("Шаблон hometracker-template.xlsx скачан")
  } catch {
    toast.error("Не удалось скачать шаблон")
  }
}
</script>

<template>
  <div class="grid gap-4">
    <div>
      <h1 class="text-xl font-semibold tracking-tight">Настройки</h1>
      <p class="text-sm text-muted-foreground">Общие параметры учёта</p>
    </div>

    <Card size="sm">
      <CardHeader>
        <CardTitle>Оформление</CardTitle>
        <CardDescription>
          Тема интерфейса. «Системная» автоматически следует настройкам вашей ОС.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <ToggleGroup type="single" v-model="themeMode">
          <ToggleGroupItem v-for="opt in themeOptions" :key="opt.value" :value="opt.value">
            <component :is="opt.icon" />
            {{ opt.label }}
          </ToggleGroupItem>
        </ToggleGroup>
      </CardContent>
    </Card>

    <Card size="sm">
      <CardHeader>
        <CardTitle>Аренда</CardTitle>
        <CardDescription>
          Фиксированный ежемесячный платёж, который включается в итог каждого месяца.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div class="flex items-end gap-2">
          <Field class="w-40">
            <FieldLabel>Аренда, ₽/мес</FieldLabel>
            <Input v-model="rentInput" type="number" step="1" min="0" />
          </Field>
          <Button :disabled="savingRent" @click="saveRentForm">
            {{ savingRent ? "Сохранение…" : "Сохранить" }}
          </Button>
        </div>
        <p class="text-sm text-muted-foreground">Сейчас: {{ money(store.rent) }}</p>
      </CardContent>
    </Card>

    <Card size="sm">
      <CardHeader>
        <CardTitle>Excel</CardTitle>
        <CardDescription>
          Импорт полностью заменяет данные в базе содержимым файла. Формат:
          год/месяцы в столбце A, показания в B–D, аренда в L, тарифы в M–P.
          Скачайте шаблон, заполните своими данными и импортируйте.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div class="flex flex-wrap gap-2">
          <Button variant="outline" @click="downloadTemplate">
            <FileSpreadsheetIcon /> Скачать шаблон
          </Button>
          <Button variant="outline" :disabled="importing" @click="pickFile">
            <UploadIcon /> {{ importing ? "Импорт…" : "Импортировать Excel" }}
          </Button>
          <Button variant="outline" @click="doExport">
            <DownloadIcon /> Выгрузить Excel
          </Button>
        </div>
        <input ref="fileInput" type="file" accept=".xlsx" class="hidden" @change="onFile" />
      </CardContent>
    </Card>

    <Card size="sm">
      <CardHeader>
        <CardTitle>Как считается</CardTitle>
      </CardHeader>
      <CardContent>
        <ul class="list-disc space-y-1 pl-5 text-sm text-muted-foreground">
          <li>Расход за месяц = текущие показания − показания предыдущего месяца.</li>
          <li>Сумма = расход × тариф. Тариф выбирается по месяцу записи (последний с датой начала не позже этого месяца).</li>
          <li>Итого = ХВС + ГВС + электроэнергия + аренда.</li>
          <li>У первой записи в базе расхода нет — только сумма аренды.</li>
        </ul>
      </CardContent>
    </Card>

    <Card size="sm">
      <CardHeader>
        <CardTitle>О приложении</CardTitle>
      </CardHeader>
      <CardContent>
        <p class="text-sm text-muted-foreground">
          HomeTracker — замена Excel-таблицы «Счетчики.xlsx» для учёта
          коммунальных расходов. Стек: FastAPI + SQLAlchemy + SQLite (backend),
          Vue 3 + Tailwind CSS + shadcn-vue + Chart.js (frontend).
          Данные хранятся в файле <code class="rounded bg-muted px-1 py-0.5">data/hometracker.db</code>.
        </p>
      </CardContent>
    </Card>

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