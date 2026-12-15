<script setup lang="ts">
import { computed } from 'vue'
import type { ProjectStatus, QuoteStatus } from '@/api/types'
import { QUOTE_STATUS_LABEL } from '@/utils/format'

const props = defineProps<{ status: QuoteStatus | ProjectStatus }>()

const label = computed(() => {
  if (props.status === 'open') return 'Open'
  if (props.status === 'closed') return 'Closed'
  return QUOTE_STATUS_LABEL[props.status]
})
</script>

<template>
  <span class="badge" :class="`badge-${status}`">{{ label }}</span>
</template>
