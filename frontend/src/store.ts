import { computed, reactive } from "vue"

import { api } from "./api"
import type { RecordDraft, RecordOut, Tariff, TariffDraft } from "./types"

export const store = reactive({
  records: [] as RecordOut[],
  tariffs: [] as Tariff[],
  rent: 0,
  loading: false,
  error: "",
})

/** Годы, присутствующие в данных, по убыванию */
export const years = computed(() =>
  [...new Set(store.records.map((r) => r.year))].sort((a, b) => b - a)
)

export const lastRecord = computed<RecordOut | null>(
  () => store.records[store.records.length - 1] ?? null
)

export async function loadAll() {
  store.loading = true
  store.error = ""
  try {
    const [records, tariffs, settings] = await Promise.all([
      api.records(),
      api.tariffs(),
      api.settings(),
    ])
    store.records = records
    store.tariffs = tariffs
    store.rent = settings.rent
  } catch (e) {
    store.error = e instanceof Error ? e.message : "Не удалось загрузить данные"
  } finally {
    store.loading = false
  }
}

export async function saveRecord(draft: RecordDraft, id?: number) {
  if (id) await api.updateRecord(id, draft)
  else await api.createRecord(draft)
  await loadAll()
}

export async function deleteRecord(id: number) {
  await api.deleteRecord(id)
  await loadAll()
}

export async function saveTariff(draft: TariffDraft, id?: number) {
  if (id) await api.updateTariff(id, draft)
  else await api.createTariff(draft)
  await loadAll()
}

export async function deleteTariff(id: number) {
  await api.deleteTariff(id)
  await loadAll()
}

export async function saveRent(rent: number) {
  await api.updateSettings(rent)
  await loadAll()
}
