<script setup lang="ts">
import { computed, reactive, ref, watch } from "vue"

import Button from "@/components/ui/button.vue"
import Dialog from "@/components/ui/dialog.vue"
import Input from "@/components/ui/input.vue"
import Label from "@/components/ui/label.vue"
import Select from "@/components/ui/select.vue"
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
    if (!open) return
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
    emit("saved", props.record ? "Показания обновлены" : "Запись добавлена")
    emit("update:open", false)
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Не удалось сохранить запись"
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <Dialog
    :open="props.open"
    :title="props.record ? 'Редактировать показания' : 'Новая запись'"
    description="Накопительные показания счётчиков на конец месяца"
    @update:open="emit('update:open', $event)"
  >
    <div class="grid gap-4">
      <div class="grid grid-cols-2 gap-4">
        <div class="grid gap-1.5">
          <Label>Год</Label>
          <Select v-model="form.year">
            <option v-for="y in yearOptions" :key="y" :value="y">{{ y }}</option>
          </Select>
        </div>
        <div class="grid gap-1.5">
          <Label>Месяц</Label>
          <Select v-model="form.month">
            <option v-for="m in 12" :key="m" :value="String(m)">
              {{ MONTHS[m - 1] }}
            </option>
          </Select>
        </div>
      </div>
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div class="grid gap-1.5">
          <Label>ХВС, м³</Label>
          <Input v-model="form.hvs" type="number" step="0.001" min="0" placeholder="0.000" />
        </div>
        <div class="grid gap-1.5">
          <Label>ГВС, м³</Label>
          <Input v-model="form.gvs" type="number" step="0.001" min="0" placeholder="0.000" />
        </div>
        <div class="grid gap-1.5">
          <Label>Элек, кВт·ч</Label>
          <Input v-model="form.elec" type="number" step="0.1" min="0" placeholder="0.0" />
        </div>
      </div>
      <p v-if="error" class="text-sm font-medium text-destructive">{{ error }}</p>
    </div>
    <template #footer>
      <div class="flex justify-end gap-2">
        <Button variant="outline" @click="emit('update:open', false)">Отмена</Button>
        <Button :disabled="saving" @click="submit">
          {{ saving ? "Сохранение…" : "Сохранить" }}
        </Button>
      </div>
    </template>
  </Dialog>
</template>
