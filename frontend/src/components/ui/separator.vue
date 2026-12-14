<script setup lang="ts">
import { cn } from "@/lib/utils"

const props = withDefaults(
  defineProps<{
    class?: string
    /** Вертикальный разделитель вместо горизонтального */
    vertical?: boolean
  }>(),
  { vertical: false }
)
</script>

<template>
  <div
    role="separator"
    :class="
      cn(
        'shrink-0 bg-border',
        props.vertical ? 'h-full w-px' : 'h-px w-full',
        props.class
      )
    "
  />
</template>
