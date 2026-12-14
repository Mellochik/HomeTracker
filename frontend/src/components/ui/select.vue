<script setup lang="ts">
import { cn } from "@/lib/utils"

const props = defineProps<{ modelValue?: string | number; class?: string }>()

const emit = defineEmits<{ "update:modelValue": [value: string] }>()
</script>

<template>
  <select
    :value="props.modelValue"
    :class="
      cn(
        'flex h-9 w-full rounded-md border border-input bg-background px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50',
        props.class
      )
    "
    @change="emit('update:modelValue', ($event.target as HTMLSelectElement).value)"
  >
    <slot />
  </select>
</template>
