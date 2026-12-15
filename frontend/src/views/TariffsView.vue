<script setup lang="ts">
import { PencilIcon, PlusIcon, Trash2Icon } from "@lucide/vue"
import { computed, ref } from "vue"
import { toast } from "vue-sonner"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import ConfirmDialog from "@/components/ConfirmDialog.vue"
import TariffDialog from "@/components/TariffDialog.vue"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { num } from "@/lib/format"
import { deleteTariff, store } from "@/store"
import type { Tariff } from "@/types"

const dialogOpen = ref(false)
const editing = ref<Tariff | null>(null)
const toDelete = ref<Tariff | null>(null)

const sorted = computed(() =>
  [...store.tariffs].sort((a, b) =>
    a.effective_from.localeCompare(b.effective_from)
  )
)

/** Тариф, действующий для последней записи */
const currentTariffId = computed(
  () => store.records[store.records.length - 1]?.tariff?.id ?? null
)

function openCreate() {
  editing.value = null
  dialogOpen.value = true
}

function openEdit(tariff: Tariff) {
  editing.value = tariff
  dialogOpen.value = true
}

async function confirmDelete() {
  if (!toDelete.value) return
  try {
    await deleteTariff(toDelete.value.id)
    toast.success("Тариф удалён")
  } catch (e) {
    toast.error(e instanceof Error ? e.message : "Не удалось удалить")
  }
}
</script>

<template>
  <div class="grid gap-4">
    <div>
      <h1 class="text-xl font-semibold tracking-tight">Тарифы</h1>
      <p class="text-sm text-muted-foreground">
        Стоимость ресурсов по периодам действия
      </p>
    </div>

    <div class="flex flex-wrap items-center gap-2">
      <p class="text-sm text-muted-foreground">
        Тарифы применяются к записям с месяца, указанного в «Действует с», и далее — до следующего тарифа.
      </p>
      <div class="ml-auto">
        <Button variant="outline" @click="openCreate()">
          <PlusIcon /> Добавить тариф
        </Button>
      </div>
    </div>

    <!-- min-w-0: чтобы широкая таблица скроллилась внутри контейнера,
     а не раздувала grid-трек страницы -->
    <div class="min-w-0 rounded-xl border bg-card shadow-sm">
      <Table>
        <TableHeader>
          <TableRow class="hover:bg-transparent">
            <TableHead>Действует с</TableHead>
            <TableHead class="text-right">ХВС, ₽/м³</TableHead>
            <TableHead class="text-right">ГВС, ₽/м³</TableHead>
            <TableHead class="text-right">Элек, ₽/кВт·ч</TableHead>
            <TableHead class="w-[90px]"></TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          <TableRow v-for="t in sorted" :key="t.id">
            <TableCell class="font-medium whitespace-nowrap">
              {{ t.effective_from }}
              <Badge v-if="t.id === currentTariffId" class="ml-2">действует</Badge>
            </TableCell>
            <TableCell class="text-right tabular-nums">{{ num(t.hvs_price) }}</TableCell>
            <TableCell class="text-right tabular-nums">{{ num(t.gvs_price) }}</TableCell>
            <TableCell class="text-right tabular-nums">{{ num(t.elec_price) }}</TableCell>
            <TableCell>
              <div class="flex gap-1">
                <Button
                  variant="ghost"
                  size="icon"
                  class="h-8 w-8"
                  title="Редактировать"
                  @click="openEdit(t)"
                >
                  <PencilIcon />
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  class="h-8 w-8 text-destructive hover:text-destructive"
                  title="Удалить"
                  @click="toDelete = t"
                >
                  <Trash2Icon />
                </Button>
              </div>
            </TableCell>
          </TableRow>
          <TableRow v-if="sorted.length === 0" class="hover:bg-transparent">
            <TableCell colspan="5" class="py-10 text-center text-muted-foreground">
              Тарифов нет. Добавьте тариф или импортируйте Excel-файл.
            </TableCell>
          </TableRow>
        </TableBody>
      </Table>
    </div>

    <TariffDialog v-model:open="dialogOpen" :tariff="editing" @saved="toast.success($event)" />

    <ConfirmDialog
      :open="toDelete !== null"
      title="Удалить тариф?"
      :description="
        toDelete
          ? `Тариф с ${toDelete.effective_from} будет удалён. Суммы уже внесённых записей пересчитаны не будут, но для новых записей он применён не будет.`
          : ''
      "
      confirm-text="Удалить"
      danger
      @update:open="(v) => { if (!v) toDelete = null }"
      @confirm="confirmDelete"
    />
  </div>
</template>