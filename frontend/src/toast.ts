import { reactive } from "vue"

export const toast = reactive({
  message: "",
  type: "success" as "success" | "error",
  visible: false,
})

let timer: ReturnType<typeof setTimeout> | undefined

export function showToast(
  message: string,
  type: "success" | "error" = "success"
) {
  toast.message = message
  toast.type = type
  toast.visible = true
  clearTimeout(timer)
  timer = setTimeout(() => {
    toast.visible = false
  }, 3500)
}
