<script setup lang="ts">
import { onBeforeUnmount, watch } from "vue"

import { cn } from "@/lib/utils"

const props = withDefaults(
  defineProps<{
    open?: boolean
    title?: string
    description?: string
    class?: string
  }>(),
  { open: false }
)

const emit = defineEmits<{ "update:open": [value: boolean] }>()

function close() {
  emit("update:open", false)
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === "Escape") close()
}

watch(
  () => props.open,
  (open) => {
    if (open) {
      document.addEventListener("keydown", onKeydown)
      document.body.style.overflow = "hidden"
    } else {
      document.removeEventListener("keydown", onKeydown)
      document.body.style.overflow = ""
    }
  }
)

onBeforeUnmount(() => {
  document.removeEventListener("keydown", onKeydown)
  document.body.style.overflow = ""
})
</script>

<template>
  <Teleport to="body">
    <div
      v-if="props.open"
      class="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto p-4 sm:items-center"
    >
      <!-- затемнение -->
      <div class="fixed inset-0 bg-black/60" @click="close"></div>
      <!-- окно -->
      <div
        role="dialog"
        aria-modal="true"
        :class="
          cn(
            'relative z-50 my-4 grid w-full max-w-lg gap-4 border bg-background p-4 shadow-lg sm:my-8 sm:rounded-lg sm:p-6',
            props.class
          )
        "
      >
        <div class="flex flex-col space-y-1.5 text-center sm:text-left">
          <h2
            v-if="props.title"
            class="text-lg font-semibold leading-none tracking-tight"
          >
            {{ props.title }}
          </h2>
          <p v-if="props.description" class="text-sm text-muted-foreground">
            {{ props.description }}
          </p>
        </div>
        <slot />
        <slot name="footer" />
      </div>
    </div>
  </Teleport>
</template>
