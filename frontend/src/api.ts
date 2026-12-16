import type {
  Attachment,
  ImportSummary,
  RecordDraft,
  RecordOut,
  Settings,
  Tariff,
  TariffDraft,
} from "./types"

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init)
  if (!res.ok) {
    let detail = `Ошибка сервера (${res.status})`
    try {
      const body = await res.json()
      if (body?.detail) {
        detail =
          typeof body.detail === "string"
            ? body.detail
            : JSON.stringify(body.detail)
      }
    } catch {
      // тело ответа не JSON — оставляем дефолтное сообщение
    }
    throw new Error(detail)
  }
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

const jsonInit = (method: string, body: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
})

async function downloadFile(url: string, filename: string) {
  const res = await fetch(url)
  if (!res.ok) throw new Error("Не удалось скачать файл")
  const blob = await res.blob()
  const objectUrl = URL.createObjectURL(blob)
  const a = document.createElement("a")
  a.href = objectUrl
  a.download = filename
  a.click()
  URL.revokeObjectURL(objectUrl)
}

export const api = {
  // Записи
  records: (year?: number) =>
    request<RecordOut[]>(`/api/records${year ? `?year=${year}` : ""}`),

  createRecord: (draft: RecordDraft) =>
    request<RecordOut>("/api/records", jsonInit("POST", draft)),

  updateRecord: (id: number, draft: RecordDraft) =>
    request<RecordOut>(`/api/records/${id}`, jsonInit("PUT", draft)),

  deleteRecord: (id: number) =>
    request<void>(`/api/records/${id}`, { method: "DELETE" }),

  // Фото к записям
  uploadAttachment: (recordId: number, file: File) => {
    const fd = new FormData()
    fd.append("file", file)
    return request<Attachment>(
      `/api/records/${recordId}/attachments`,
      { method: "POST", body: fd }
    )
  },

  deleteAttachment: (id: number) =>
    request<void>(`/api/attachments/${id}`, { method: "DELETE" }),

  /** URL файла фото для <img src> (отдаётся бэкендом как есть) */
  attachmentUrl: (id: number) => `/api/attachments/${id}`,

  /** Скачать вложение под исходным именем файла */
  downloadAttachment: (id: number, filename: string) =>
    downloadFile(`/api/attachments/${id}`, filename),

  // Тарифы
  tariffs: () => request<Tariff[]>("/api/tariffs"),

  createTariff: (draft: TariffDraft) =>
    request<Tariff>("/api/tariffs", jsonInit("POST", draft)),

  updateTariff: (id: number, draft: TariffDraft) =>
    request<Tariff>(`/api/tariffs/${id}`, jsonInit("PUT", draft)),

  deleteTariff: (id: number) =>
    request<void>(`/api/tariffs/${id}`, { method: "DELETE" }),

  // Настройки
  settings: () => request<Settings>("/api/settings"),

  updateSettings: (rent: number) =>
    request<Settings>("/api/settings", jsonInit("PUT", { rent })),

  // Excel
  importExcel: (file: File) => {
    const fd = new FormData()
    fd.append("file", file)
    return request<ImportSummary>("/api/import", { method: "POST", body: fd })
  },

  downloadImportTemplate: () =>
    downloadFile("/api/import-template", "hometracker-template.xlsx"),

  exportExcel: () => downloadFile("/api/export", "hometracker.xlsx"),
}
