<script setup lang="ts">
import Button from "@/components/ui/button.vue"
import Dialog from "@/components/ui/dialog.vue"

withDefaults(
  defineProps<{
    open: boolean
    title?: string
    description?: string
    confirmText?: string
    danger?: boolean
  }>(),
  { confirmText: "Подтвердить", danger: false }
)

const emit = defineEmits<{
  "update:open": [value: boolean]
  confirm: []
}>()
</script>

<template>
  <Dialog :open="open" :title="title" @update:open="emit('update:open', $event)">
    <p v-if="description" class="text-sm text-muted-foreground">{{ description }}</p>
    <template #footer>
      <div class="flex justify-end gap-2">
        <Button variant="outline" @click="emit('update:open', false)">Отмена</Button>
        <Button
          :variant="danger ? 'destructive' : 'default'"
          @click="emit('confirm'); emit('update:open', false)"
        >
          {{ confirmText }}
        </Button>
      </div>
    </template>
  </Dialog>
</template>
