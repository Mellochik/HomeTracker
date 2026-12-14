/**
 * Цвета Chart.js под текущую тему — в стиле shadcn charts:
 * нейтральные подписи, деликатная сетка, тултип-карточка.
 */
import { moneyCompact } from "@/lib/format"
export interface ChartTheme {
  dark: boolean
  /** Подписи осей и легенды */
  tick: string
  /** Линии сетки */
  grid: string
  /** Поверхность карточки (фон тултипа, обводка активных точек) */
  surface: string
  /** Основной текст тултипа */
  tooltipText: string
  /** Рамка тултипа */
  border: string
}

export function chartTheme(): ChartTheme {
  const dark = document.documentElement.classList.contains("dark")
  return {
    dark,
    tick: dark ? "#a3a3a3" : "#737373",
    grid: dark ? "rgba(255, 255, 255, 0.09)" : "rgba(0, 0, 0, 0.07)",
    surface: dark ? "#262626" : "#ffffff",
    tooltipText: dark ? "#fafafa" : "#171717",
    border: dark ? "rgba(255, 255, 255, 0.12)" : "rgba(0, 0, 0, 0.12)",
  }
}

/**
 * Оси в стиле shadcn: без рамок, деликатная горизонтальная сетка.
 * Стакан (stacked) стартует от нуля; линейный график — автомасштаб
 * с «воздухом» (grace), чтобы динамика была видна.
 */
export function shadcnScales(
  t: ChartTheme,
  opts: { stacked?: boolean; beginAtZero?: boolean } = {}
) {
  const stacked = opts.stacked ?? false
  const beginAtZero = stacked || (opts.beginAtZero ?? false)
  return {
    x: {
      stacked,
      grid: { display: false },
      border: { display: false },
      ticks: { maxRotation: 0, autoSkipPadding: 16 },
    },
    y: {
      stacked,
      ...(beginAtZero ? { beginAtZero: true } : { grace: "25%" }),
      border: { display: false },
      grid: { drawTicks: false, color: t.grid },
      ticks: {
        padding: 8,
        maxTicksLimit: 6,
        callback: (v: unknown) => moneyCompact(Number(v)),
      },
    },
  }
}

/** Общие стили тултипа как у shadcn: карточка со скруглением и рамкой */
export function shadcnTooltip(t: ChartTheme) {
  return {
    backgroundColor: t.surface,
    titleColor: t.tooltipText,
    bodyColor: t.tooltipText,
    borderColor: t.border,
    borderWidth: 1,
    cornerRadius: 8,
    padding: 10,
    boxPadding: 4,
    usePointStyle: true,
    titleFont: { weight: 600 as const },
  }
}
