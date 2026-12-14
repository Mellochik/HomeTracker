<script setup lang="ts">
import { reactive, ref, watch } from "vue"

import Button from "@/components/ui/button.vue"
import Dialog from "@/components/ui/dialog.vue"
import Input from "@/components/ui/input.vue"
import Label from "@/components/ui/label.vue"
import { saveTariff } from "@/store"
import type { Tariff } from "@/types"

const props = defineProps<{ open: boolean; tariff?: Tariff | null }>()
const emit = defineEmits<{
  "update:open": [value: boolean]
  saved: [message: string]
}>()

const form = reactive({
  effective_from: "",
  hvs_price: "",
  gvs_price: "",
  elec_price: "",
})
const error = ref("")
const saving = ref(false)

watch(
  () => props.open,
  (open) => {
    if (!open) return
    error.value = ""
    if (props.tariff) {
      form.effective_from = props.tariff.effective_from
      form.hvs_price = String(props.tariff.hvs_price)
      form.gvs_price = String(props.tariff.gvs_price)
      form.elec_price = String(props.tariff.elec_price)
    } else {
      // по умолчанию — следующий месяц после последнего тарифа
      const now = new Date()
      const d = new Date(now.getFullYear(), now.getMonth() + 1, 1)
      form.effective_from = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`
      form.hvs_price = ""
      form.gvs_price = ""
      form.elec_price = ""
    }
  }
)

async function submit() {
  if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(form.effective_from)) {
    error.value = "Укажите период начала действия (ГГГГ-ММ)"
    return
  }
  const hvs = Number(form.hvs_price)
  const gvs = Number(form.gvs_price)
  const elec = Number(form.elec_price)
  if (
    form.hvs_price === "" ||
    form.gvs_price === "" ||
    form.elec_price === "" ||
    !isFinite(hvs) ||
    !isFinite(gvs) ||
    !isFinite(elec) ||
    hvs < 0 ||
    gvs < 0 ||
    elec < 0
  ) {
    error.value = "Все тарифы должны быть неотрицательными числами"
    return
  }
  saving.value = true
  error.value = ""
  try {
    await saveTariff(
      {
        effective_from: form.effective_from,
        hvs_price: hvs,
        gvs_price: gvs,
        elec_price: elec,
      },
      props.tariff?.id
    )
    emit("saved", props.tariff ? "Тариф обновлён" : "Тариф добавлен")
    emit("update:open", false)
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Не удалось сохранить тариф"
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <Dialog
    :open="props.open"
    :title="props.tariff ? 'Редактировать тариф' : 'Новый тариф'"
    description="Период действия — с указанного месяца включительно"
    @update:open="emit('update:open', $event)"
  >
    <div class="grid gap-4">
      <div class="grid gap-1.5">
        <Label>Действует с</Label>
        <Input v-model="form.effective_from" type="month" />
      </div>
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div class="grid gap-1.5">
          <Label>ХВС, ₽/м³</Label>
          <Input v-model="form.hvs_price" type="number" step="0.01" min="0" placeholder="0.00" />
        </div>
        <div class="grid gap-1.5">
          <Label>ГВС, ₽/м³</Label>
          <Input v-model="form.gvs_price" type="number" step="0.01" min="0" placeholder="0.00" />
        </div>
        <div class="grid gap-1.5">
          <Label>Элек, ₽/кВт·ч</Label>
          <Input v-model="form.elec_price" type="number" step="0.01" min="0" placeholder="0.00" />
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
