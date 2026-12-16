export interface Tariff {
  id: number
  /** Период начала действия тарифа, формат "YYYY-MM" */
  effective_from: string
  hvs_price: number
  gvs_price: number
  elec_price: number
}

export interface Attachment {
  id: number
  record_id: number
  /** Исходное имя файла */
  filename: string
  /** MIME-тип: image/jpeg | image/png | image/webp */
  content_type: string
  /** Размер в байтах */
  size: number
}

export interface RecordOut {
  id: number
  year: number
  month: number
  /** "YYYY-MM" */
  period: string
  /** Накопительные показания счётчиков */
  hvs: number
  gvs: number
  elec: number
  /** Расход за месяц (показания минус предыдущие); для первой записи null */
  hvs_consumption: number | null
  gvs_consumption: number | null
  elec_consumption: number | null
  /** Суммы к оплате, ₽ */
  hvs_cost: number
  gvs_cost: number
  elec_cost: number
  rent: number
  total: number
  /** Тариф, действовавший в этом месяце */
  tariff: Tariff | null
  /** Прикреплённые фото показаний */
  attachments: Attachment[]
}

export interface RecordDraft {
  year: number
  month: number
  hvs: number
  gvs: number
  elec: number
}

export type TariffDraft = Omit<Tariff, "id">

export interface Settings {
  rent: number
}

export interface ImportSummary {
  records: number
  tariffs: number
  rent: number | null
}
