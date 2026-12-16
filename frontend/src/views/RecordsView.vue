<script setup lang="ts">
import { PaperclipIcon, PencilIcon, PlusIcon, Trash2Icon } from "@lucide/vue"
import { computed, ref } from "vue"
import { toast } from "vue-sonner"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import AttachmentsDialog from "@/components/AttachmentsDialog.vue"
import ConfirmDialog from "@/components/ConfirmDialog.vue"
import RecordDialog from "@/components/RecordDialog.vue"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  Table,
  TableBody,
  TableCell,
  TableFooter,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { money, num, periodLabel } from "@/lib/format"
import { deleteRecord, store, years } from "@/store"
import type { RecordOut } from "@/types"

const yearFilter = ref<string>("all") // "all" = все годы
const dialogOpen = ref(false)
const editing = ref<RecordOut | null>(null)
const toDelete = ref<RecordOut | null>(null)

const filtered = computed(() =>
  yearFilter.value !== "all"
    ? store.records.filter((r) => r.year === Number(yearFilter.value))
    : store.records
)

const periodTotal = computed(() =>
  filtered.value.reduce((sum, r) => sum + r.total, 0)
)

/** Расход меньше нуля: показание уменьшилось — запись стоит проверить */
const NEGATIVE_HINT =
  "Показание меньше предыдущего — проверьте запись: счётчик заменили или данные введены ошибочно"

function negativeClass(v: number | null): string {
  return v !== null && v < 0 ? "font-semibold text-destructive" : ""
}

function negativeTitle(v: number | null): string | undefined {
  return v !== null && v < 0 ? NEGATIVE_HINT : undefined
}

function openCreate() {
  editing.value = null
  dialogOpen.value = true
}

function openEdit(record: RecordOut) {
  editing.value = record
  dialogOpen.value = true
}

/** Просмотр всех фото, прикреплённых к записи */
const attachmentsRecord = ref<RecordOut | null>(null)
const attachmentsOpen = ref(false)
function openAttachments(record: RecordOut) {
  attachmentsRecord.value = record
  attachmentsOpen.value = true
}

async function confirmDelete() {
  if (!toDelete.value) return
  try {
    await deleteRecord(toDelete.value.id)
    toast.success("Запись удалена")
  } catch (e) {
    toast.error(e instanceof Error ? e.message : "Не удалось удалить")
  }
}
</script>

<template>
  <div class="grid gap-4">
    <div>
      <h1 class="text-xl font-semibold tracking-tight">Записи</h1>
      <p class="text-sm text-muted-foreground">
        Показания счётчиков и расходы по месяцам
      </p>
    </div>

    <!-- Панель инструментов -->
    <div class="flex flex-wrap items-center gap-2">
      <Select v-model="yearFilter">
        <SelectTrigger class="w-36 sm:w-40">
          <SelectValue placeholder="Год" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">Все годы</SelectItem>
          <SelectItem v-for="y in years" :key="y" :value="String(y)">
            {{ y }}
          </SelectItem>
        </SelectContent>
      </Select>
      <div class="ml-auto flex gap-2">
        <Button variant="outline" @click="openCreate()">
          <PlusIcon /> Добавить запись
        </Button>
      </div>
    </div>

    <!-- Таблица. min-w-0 обязателен: без него широкий стол table
     раздувает grid-трек и контейнер не скроллится, а страница
     переполняется; с ним прокрутка идёт внутри контейнера -->
    <div class="min-w-0 rounded-xl border bg-card shadow-sm">
      <Table class="min-w-[960px]">
        <TableHeader>
          <TableRow class="hover:bg-transparent">
            <TableHead rowspan="2" class="w-[130px]">Период</TableHead>
            <TableHead colspan="3" class="border-b text-center">Показания</TableHead>
            <TableHead colspan="3" class="border-b text-center">Расход за месяц</TableHead>
            <TableHead colspan="4" class="border-b text-center">Сумма, ₽</TableHead>
            <TableHead rowspan="2" class="text-right">Итого</TableHead>
            <TableHead rowspan="2">Тариф</TableHead>
            <TableHead rowspan="2" class="text-center">Вложение</TableHead>
            <TableHead rowspan="2" class="w-[90px]"></TableHead>
          </TableRow>
          <TableRow class="hover:bg-transparent">
            <TableHead class="text-right">ХВС м³</TableHead>
            <TableHead class="text-right">ГВС м³</TableHead>
            <TableHead class="text-right">Элек</TableHead>
            <TableHead class="text-right">ХВС м³</TableHead>
            <TableHead class="text-right">ГВС м³</TableHead>
            <TableHead class="text-right">Элек</TableHead>
            <TableHead class="text-right">ХВС</TableHead>
            <TableHead class="text-right">ГВС</TableHead>
            <TableHead class="text-right">Элек</TableHead>
            <TableHead class="text-right">Аренда</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          <TableRow v-for="r in filtered" :key="r.id">
            <TableCell class="font-medium whitespace-nowrap">
              {{ periodLabel(r.year, r.month) }}
            </TableCell>
            <TableCell class="text-right tabular-nums">{{ num(r.hvs, 3) }}</TableCell>
            <TableCell class="text-right tabular-nums">{{ num(r.gvs, 3) }}</TableCell>
            <TableCell class="text-right tabular-nums">{{ num(r.elec, 1) }}</TableCell>
            <TableCell
              class="text-right tabular-nums"
              :class="negativeClass(r.hvs_consumption)"
              :title="negativeTitle(r.hvs_consumption)"
            >
              {{ r.hvs_consumption === null ? "—" : num(r.hvs_consumption) }}
            </TableCell>
            <TableCell
              class="text-right tabular-nums"
              :class="negativeClass(r.gvs_consumption)"
              :title="negativeTitle(r.gvs_consumption)"
            >
              {{ r.gvs_consumption === null ? "—" : num(r.gvs_consumption) }}
            </TableCell>
            <TableCell
              class="text-right tabular-nums"
              :class="negativeClass(r.elec_consumption)"
              :title="negativeTitle(r.elec_consumption)"
            >
              {{ r.elec_consumption === null ? "—" : num(r.elec_consumption, 1) }}
            </TableCell>
            <TableCell class="text-right tabular-nums">{{ num(r.hvs_cost) }}</TableCell>
            <TableCell class="text-right tabular-nums">{{ num(r.gvs_cost) }}</TableCell>
            <TableCell class="text-right tabular-nums">{{ num(r.elec_cost) }}</TableCell>
            <TableCell class="text-right tabular-nums text-muted-foreground">{{ num(r.rent) }}</TableCell>
            <TableCell class="text-right font-semibold tabular-nums">{{ money(r.total) }}</TableCell>
            <TableCell>
              <Badge v-if="r.tariff" variant="secondary" class="whitespace-nowrap">
                с {{ r.tariff.effective_from }}
              </Badge>
              <span v-else class="text-muted-foreground">—</span>
            </TableCell>
            <TableCell class="text-center">
              <!-- Есть фото: кнопка открывает просмотрщик всех вложений -->
              <Button
                v-if="r.attachments.length"
                variant="ghost"
                size="icon"
                class="h-8 w-8"
                :title="`Просмотр фото (${r.attachments.length})`"
                @click="openAttachments(r)"
              >
                <PaperclipIcon />
              </Button>
              <span v-else class="text-muted-foreground">—</span>
            </TableCell>
            <TableCell>
              <div class="flex gap-1">
                <Button
                  variant="ghost"
                  size="icon"
                  class="h-8 w-8"
                  title="Редактировать"
                  @click="openEdit(r)"
                >
                  <PencilIcon />
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  class="h-8 w-8 text-destructive hover:text-destructive"
                  title="Удалить"
                  @click="toDelete = r"
                >
                  <Trash2Icon />
                </Button>
              </div>
            </TableCell>
          </TableRow>
          <TableRow v-if="filtered.length === 0" class="hover:bg-transparent">
            <TableCell colspan="15" class="py-10 text-center text-muted-foreground">
              Нет записей. Нажмите «Добавить запись» или импортируйте Excel-файл.
            </TableCell>
          </TableRow>
        </TableBody>
        <TableFooter v-if="filtered.length > 0">
          <TableRow class="hover:bg-transparent">
            <TableCell colspan="11">Итого за период</TableCell>
            <TableCell class="text-right font-semibold tabular-nums">
              {{ money(periodTotal) }}
            </TableCell>
            <TableCell colspan="3"></TableCell>
          </TableRow>
        </TableFooter>
      </Table>
    </div>

    <RecordDialog
      v-model:open="dialogOpen"
      :record="editing"
      @saved="toast.success($event)"
    />

    <AttachmentsDialog v-model:open="attachmentsOpen" :record="attachmentsRecord" />

    <ConfirmDialog
      :open="toDelete !== null"
      title="Удалить запись?"
      :description="
        toDelete
          ? `Запись за ${periodLabel(toDelete.year, toDelete.month)} будет удалена безвозвратно. Расход последующих месяцев будет пересчитан от предыдущих показаний.`
          : ''
      "
      confirm-text="Удалить"
      danger
      @update:open="(v) => { if (!v) toDelete = null }"
      @confirm="confirmDelete"
    />
  </div>
</template>