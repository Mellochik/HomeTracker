<script setup lang="ts">
import { CameraIcon, XIcon } from "@lucide/vue"
import { computed, reactive, ref, watch } from "vue"

import { api } from "@/api"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Field, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { MONTHS } from "@/lib/format"
import { saveRecord, store } from "@/store"
import type { RecordOut } from "@/types"

const props = defineProps<{ open: boolean; record?: RecordOut | null }>()
const emit = defineEmits<{
  "update:open": [value: boolean]
  saved: [message: string]
}>()

const form = reactive({
  year: String(new Date().getFullYear()),
  month: String(new Date().getMonth() + 1),
  hvs: "",
  gvs: "",
  elec: "",
})
const error = ref("")
const saving = ref(false)

const yearOptions = computed(() => {
  const set = new Set(store.records.map((r) => String(r.year)))
  set.add(form.year)
  set.add(String(new Date().getFullYear()))
  return [...set].sort((a, b) => Number(a) - Number(b))
})

// При открытии диалога заполняем форму: для новой записи — следующее
// после последней месяц и текущие показания как подсказка-база
watch(
  () => props.open,
  (open) => {
    if (!open) {
      // Диалог закрыт — освобождаем object URL локальных превью фото
      pendingPhotos.value.forEach((p) => URL.revokeObjectURL(p.url))
      pendingPhotos.value = []
      return
    }
    error.value = ""
    const last = store.records[store.records.length - 1]
    if (props.record) {
      form.year = String(props.record.year)
      form.month = String(props.record.month)
      form.hvs = String(props.record.hvs)
      form.gvs = String(props.record.gvs)
      form.elec = String(props.record.elec)
    } else if (last) {
      form.year = String(last.year)
      form.month = String(last.month === 12 ? 1 : last.month + 1)
      if (last.month === 12) form.year = String(last.year + 1)
      form.hvs = String(last.hvs)
      form.gvs = String(last.gvs)
      form.elec = String(last.elec)
    } else {
      form.hvs = ""
      form.gvs = ""
      form.elec = ""
    }
  }
)

// --- Фото показаний ---
// У существующей записи фото грузятся сразу (id уже есть).
// У новой записи id ещё нет, поэтому файлы ставятся в очередь
// с локальным превью и грузятся после создания записи (см. submit()).
const photoInput = ref<HTMLInputElement | null>(null)
const uploadingPhoto = ref(false)
const pendingPhotos = ref<{ file: File; url: string }[]>([])
/** Бэкенд принимает файлы до 10 МБ (JPEG/PNG/WebP) */
const MAX_PHOTO_SIZE = 10 * 1024 * 1024
const PHOTO_TYPES = ["image/jpeg", "image/png", "image/webp"]

function pickPhoto() {
  photoInput.value?.click()
}

function clearPendingPhotos() {
  pendingPhotos.value.forEach((p) => URL.revokeObjectURL(p.url))
  pendingPhotos.value = []
}

async function onPhotoChange(event: Event) {
  const input = event.target as HTMLInputElement
  const files = Array.from(input.files ?? [])
  input.value = "" // сброс, чтобы повторный выбор того же файла дал change
  const record = props.record
  uploadingPhoto.value = true
  let attached = 0
  for (const file of files) {
    if (!PHOTO_TYPES.includes(file.type)) {
      error.value = `Файл «${file.name}» не подходит: нужен JPEG, PNG или WebP`
      continue
    }
    if (file.size > MAX_PHOTO_SIZE) {
      error.value = `Файл «${file.name}» слишком большой: максимум 10 МБ`
      continue
    }
    if (record) {
      try {
        const attachment = await api.uploadAttachment(record.id, file)
        // Мутируем запись в сторе напрямую — диалог и таблица обновятся сразу
        record.attachments.push(attachment)
        attached++
      } catch (e) {
        error.value = e instanceof Error ? e.message : "Не удалось прикрепить фото"
      }
    } else {
      // Новая запись: превью локальное (object URL), upload — после сохранения
      pendingPhotos.value.push({ file, url: URL.createObjectURL(file) })
      error.value = ""
    }
  }
  if (attached) {
    emit("saved", attached === 1 ? "Фото прикреплено" : `Прикреплено фото: ${attached}`)
  }
  uploadingPhoto.value = false
}

function removePendingPhoto(index: number) {
  const item = pendingPhotos.value[index]
  if (!item) return
  URL.revokeObjectURL(item.url)
  pendingPhotos.value.splice(index, 1)
}

async function removePhoto(id: number) {
  const record = props.record
  if (!record) return
  error.value = ""
  try {
    await api.deleteAttachment(id)
    const idx = record.attachments.findIndex((a) => a.id === id)
    if (idx >= 0) record.attachments.splice(idx, 1)
    emit("saved", "Фото удалено")
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Не удалось удалить фото"
  }
}

async function submit() {
  const hvs = Number(form.hvs)
  const gvs = Number(form.gvs)
  const elec = Number(form.elec)
  if (
    form.hvs === "" ||
    form.gvs === "" ||
    form.elec === "" ||
    !isFinite(hvs) ||
    !isFinite(gvs) ||
    !isFinite(elec)
  ) {
    error.value = "Заполните все три показания числа"
    return
  }
  saving.value = true
  error.value = ""
  try {
    await saveRecord(
      { year: Number(form.year), month: Number(form.month), hvs, gvs, elec },
      props.record?.id
    )
    let message = props.record ? "Показания обновлены" : "Запись добавлена"
    // Новая запись с очередью фото: saveRecord() уже перезагрузил данные —
    // находим созданную запись по году/месяцу и грузим отложенные файлы
    if (!props.record && pendingPhotos.value.length) {
      const created = store.records.find(
        (r) => r.year === Number(form.year) && r.month === Number(form.month)
      )
      const failed: string[] = []
      for (const p of pendingPhotos.value) {
        if (!created) {
          failed.push(p.file.name)
          continue
        }
        try {
          await api.uploadAttachment(created.id, p.file)
        } catch {
          failed.push(p.file.name)
        }
      }
      const uploaded = pendingPhotos.value.length - failed.length
      if (failed.length) {
        // Запись уже создана — сообщаем, какие фото не долетели
        message = `Запись добавлена, но фото не загрузились: ${failed.join(", ")}`
      } else if (uploaded) {
        message =
          uploaded === 1 ? "Запись добавлена с фото" : `Запись добавлена с фото: ${uploaded}`
      }
      clearPendingPhotos() // освобождаем локальные превью
    }
    emit("saved", message)
    emit("update:open", false)
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Не удалось сохранить запись"
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <Dialog :open="props.open" @update:open="emit('update:open', $event)">
    <DialogContent>
      <DialogHeader>
        <DialogTitle>
          {{ props.record ? "Редактировать показания" : "Новая запись" }}
        </DialogTitle>
        <DialogDescription>
          Накопительные показания счётчиков на конец месяца
        </DialogDescription>
      </DialogHeader>
      <div class="grid gap-4">
        <div class="grid grid-cols-2 gap-4">
          <Field>
            <FieldLabel>Год</FieldLabel>
            <Select v-model="form.year">
              <SelectTrigger>
                <SelectValue placeholder="Год" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem v-for="y in yearOptions" :key="y" :value="y">
                  {{ y }}
                </SelectItem>
              </SelectContent>
            </Select>
          </Field>
          <Field>
            <FieldLabel>Месяц</FieldLabel>
            <Select v-model="form.month">
              <SelectTrigger>
                <SelectValue placeholder="Месяц" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem v-for="m in 12" :key="m" :value="String(m)">
                  {{ MONTHS[m - 1] }}
                </SelectItem>
              </SelectContent>
            </Select>
          </Field>
        </div>
        <div class="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <Field>
            <FieldLabel>ХВС, м³</FieldLabel>
            <Input v-model="form.hvs" type="number" step="0.001" min="0" placeholder="0.000" />
          </Field>
          <Field>
            <FieldLabel>ГВС, м³</FieldLabel>
            <Input v-model="form.gvs" type="number" step="0.001" min="0" placeholder="0.000" />
          </Field>
          <Field>
            <FieldLabel>Элек, кВт·ч</FieldLabel>
            <Input v-model="form.elec" type="number" step="0.1" min="0" placeholder="0.0" />
          </Field>
        </div>

        <!-- Фото показаний: у новой записи фото сначала выбираются (локальное
         превью), а грузятся на сервер уже после сохранения; у существующей —
         сразу -->
        <Field>
          <FieldLabel>Вложения</FieldLabel>
          <input
            ref="photoInput"
            type="file"
            multiple
            accept="image/jpeg,image/png,image/webp"
            class="hidden"
            @change="onPhotoChange"
          />
          <div class="flex flex-wrap items-center gap-3">
            <div
              v-for="a in props.record?.attachments ?? []"
              :key="a.id"
              class="group relative h-20 w-28 shrink-0 overflow-hidden rounded-md border bg-muted"
              :title="a.filename"
            >
              <img
                :src="api.attachmentUrl(a.id)"
                :alt="a.filename"
                class="h-full w-full object-cover"
              />
              <Button
                variant="secondary"
                size="icon"
                class="absolute right-1 top-1 h-6 w-6 opacity-0 transition-opacity group-hover:opacity-100"
                title="Удалить фото"
                @click="removePhoto(a.id)"
              >
                <XIcon />
              </Button>
            </div>
            <div
              v-for="(p, i) in pendingPhotos"
              :key="p.url"
              class="group relative h-20 w-28 shrink-0 overflow-hidden rounded-md border bg-muted"
              :title="p.file.name"
            >
              <img :src="p.url" :alt="p.file.name" class="h-full w-full object-cover" />
              <Button
                variant="secondary"
                size="icon"
                class="absolute right-1 top-1 h-6 w-6 opacity-0 transition-opacity group-hover:opacity-100"
                title="Убрать из списка"
                @click="removePendingPhoto(i)"
              >
                <XIcon />
              </Button>
            </div>
            <Button
              variant="outline"
              size="sm"
              :disabled="uploadingPhoto"
              @click="pickPhoto"
            >
              <CameraIcon />
              {{ uploadingPhoto ? "Загрузка…" : "Добавить фото" }}
            </Button>
          </div>
          <p v-if="!props.record" class="text-xs text-muted-foreground">
            Фото будут загружены после сохранения записи
          </p>
        </Field>

        <p v-if="error" class="text-sm font-medium text-destructive">{{ error }}</p>
      </div>
      <DialogFooter>
        <Button variant="outline" @click="emit('update:open', false)">Отмена</Button>
        <Button :disabled="saving" @click="submit">
          {{ saving ? "Сохранение…" : "Сохранить" }}
        </Button>
      </DialogFooter>
    </DialogContent>
  </Dialog>
</template>