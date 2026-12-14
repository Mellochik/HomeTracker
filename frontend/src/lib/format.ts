export const MONTHS = [
  "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
  "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
]

export const MONTHS_SHORT = [
  "Янв", "Фев", "Мар", "Апр", "Май", "Июн",
  "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек",
]

const moneyFmt = new Intl.NumberFormat("ru-RU", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

const compactFmt = new Intl.NumberFormat("ru-RU", {
  notation: "compact",
  maximumFractionDigits: 1,
})

/** 26623.7 -> "26 623,70 ₽" */
export function money(v: number | null | undefined): string {
  if (v === null || v === undefined) return "—"
  return `${moneyFmt.format(v)} ₽`
}

/** Короткая сумма для осей графиков: 26623.7 -> "26,6 тыс." */
export function moneyCompact(v: number): string {
  return compactFmt.format(v)
}

/** Число с фиксированным числом знаков; null/undefined -> "—" */
export function num(v: number | null | undefined, digits = 2): string {
  if (v === null || v === undefined) return "—"
  return new Intl.NumberFormat("ru-RU", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(v)
}

export function periodLabel(year: number, month: number, short = false): string {
  return `${(short ? MONTHS_SHORT : MONTHS)[month - 1]} ${year}`
}
