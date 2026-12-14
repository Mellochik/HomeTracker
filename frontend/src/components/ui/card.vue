<script setup lang="ts">
import { cn } from "@/lib/utils"

const props = defineProps<{
  title?: string
  description?: string
  class?: string
  contentClass?: string
}>()
</script>

<template>
  <div
    :class="
      cn(
        'rounded-xl border bg-card text-card-foreground shadow-sm',
        props.class
      )
    "
  >
    <div v-if="title || description" class="flex flex-col space-y-1.5 p-6 pb-3">
      <h3 v-if="title" class="font-semibold leading-none tracking-tight">
        {{ title }}
      </h3>
      <p v-if="description" class="text-sm text-muted-foreground">
        {{ description }}
      </p>
    </div>
    <div :class="cn('p-6 pt-3', props.contentClass)"><slot /></div>
    <div v-if="$slots.footer" class="flex items-center p-6 pt-0">
      <slot name="footer" />
    </div>
  </div>
</template>
