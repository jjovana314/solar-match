<script setup lang="ts">
import type { InstallerProject, Project } from '@/api/types'
import { formatMoney, roofLabel } from '@/utils/format'

defineProps<{ project: Project | InstallerProject }>()
</script>

<template>
  <dl class="facts">
    <template v-if="project.street_address">
      <dt>Address</dt>
      <dd>{{ project.street_address }}, {{ project.state }} {{ project.zip_code }}</dd>
    </template>
    <template v-else>
      <dt>Location</dt>
      <dd>{{ project.state }} {{ project.zip_code }}</dd>
    </template>
    <dt>Monthly bill</dt>
    <dd>{{ formatMoney(project.monthly_bill) }}</dd>
    <dt>Roof</dt>
    <dd>{{ roofLabel(project.roof_type) }}</dd>
    <template v-if="project.note">
      <dt>Note</dt>
      <dd class="note">{{ project.note }}</dd>
    </template>
  </dl>
</template>

<style scoped>
.note {
  white-space: pre-line;
  font-weight: 400;
}
</style>
