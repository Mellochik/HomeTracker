import { reactive } from "vue"

export type ThemeMode = "system" | "light" | "dark"

const STORAGE_KEY = "hometracker-theme"

function loadMode(): ThemeMode {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved === "light" || saved === "dark" || saved === "system") return saved
  } catch {
    /* localStorage недоступен — используем системную тему */
  }
  return "system"
}

export const theme = reactive({ mode: loadMode() })

const media = window.matchMedia("(prefers-color-scheme: dark)")

function apply() {
  const dark =
    theme.mode === "dark" || (theme.mode === "system" && media.matches)
  document.documentElement.classList.toggle("dark", dark)
}

export function setThemeMode(mode: ThemeMode) {
  theme.mode = mode
  try {
    localStorage.setItem(STORAGE_KEY, mode)
  } catch {
    /* игнорируем */
  }
  apply()
}

// Режим "system": реагируем на смену темы в ОС на лету
media.addEventListener("change", () => {
  if (theme.mode === "system") apply()
})

// Применяем сразу при импорте модуля (до монтирования приложения)
apply()
