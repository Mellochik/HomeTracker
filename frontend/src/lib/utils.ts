import type { ClassValue } from "clsx"
import { clsx } from "clsx"
import { twMerge } from "tailwind-merge"

/** shadcn/vite: объединение классов с разрешением конфликтов tailwind */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}
