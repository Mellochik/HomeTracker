<script setup lang="ts">
import { DownloadIcon } from "@lucide/vue"
import { api } from "@/api"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogScrollContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { periodLabel } from "@/lib/format"
import type { RecordOut } from "@/types"

const props = defineProps<{ open: boolean; record?: RecordOut | null }>()
const emit = defineEmits<{
  "update:open": [value: boolean]
}>()

/** Размер файла в человекочитаемом виде: 1536 -> "1,5 КБ" */
function humanSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} Б`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} КБ`
  return `${(bytes / (1024 * 1024)).toFixed(1)} МБ`
}
</script>

<template>
  <Dialog :open="props.open" @update:open="emit('update:open', $event)">
    <!-- Scroll-вариант контента: галерея может быть длинной -->
    <DialogScrollContent class="max-w-2xl">
      <DialogHeader>
        <DialogTitle>Вложения</DialogTitle>
        <DialogDescription v-if="props.record">
          Запись за {{ periodLabel(props.record.year, props.record.month) }}
        </DialogDescription>
      </DialogHeader>

      <div
        v-if="props.record?.attachments.length"
        class="grid gap-4 sm:grid-cols-2"
      >
        <figure
          v-for="a in props.record.attachments"
          :key="a.id"
          class="overflow-hidden rounded-lg border bg-muted/40"
        >
          <img
            :src="api.attachmentUrl(a.id)"
            :alt="a.filename"
            class="aspect-video w-full object-cover"
            loading="lazy"
          />
          <figcaption
            class="flex items-center justify-between gap-2 border-t px-3 py-2 text-xs text-muted-foreground"
          >
            <span class="min-w-0 truncate">
              <span class="font-medium text-foreground">{{ a.filename }}</span>
              · {{ humanSize(a.size) }}
            </span>
            <Button
              variant="outline"
              size="sm"
              class="shrink-0 gap-1"
              @click="api.downloadAttachment(a.id, a.filename)"
            >
              <DownloadIcon class="h-3.5 w-3.5" /> Скачать
            </Button>
          </figcaption>
        </figure>
      </div>
      <p v-else class="text-sm text-muted-foreground">
        К этой записи фото не прикреплены.
      </p>
    </DialogScrollContent>
  </Dialog>
</template>