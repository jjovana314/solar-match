<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { projectsApi } from '@/api/projects'
import type { InstallerProject } from '@/api/types'
import { US_STATES, errorMessage, formatDate, formatMoney, roofLabel } from '@/utils/format'

const route = useRoute()
const router = useRouter()

// Keep the filter in the URL so it survives reloads and back-navigation.
const state = ref(typeof route.query.state === 'string' ? route.query.state : '')
const projects = ref<InstallerProject[]>([])
const loading = ref(true)
const error = ref<string | null>(null)

async function load() {
  loading.value = true
  error.value = null
  try {
    projects.value = await projectsApi.open(state.value || undefined)
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(state, (s) => {
  router.replace({ query: s ? { state: s } : {} })
  load()
})
</script>

<template>
  <main class="container">
    <div class="page-header">
      <div>
        <h1>Open projects</h1>
        <p>
          Homeowners looking for solar installers. Addresses are shared once a quote is accepted.
        </p>
      </div>
    </div>

    <div class="toolbar">
      <label for="state-filter" class="muted small">State</label>
      <select id="state-filter" v-model="state" class="state-select">
        <option value="">All states</option>
        <option v-for="s in US_STATES" :key="s.code" :value="s.code">{{ s.name }}</option>
      </select>
      <span v-if="!loading && !error" class="muted small result-count">
        {{ projects.length }} open {{ projects.length === 1 ? 'project' : 'projects' }}
      </span>
    </div>

    <div v-if="error" class="alert alert-error">{{ error }}</div>
    <p v-else-if="loading" class="muted">Loading…</p>
    <div v-else-if="projects.length === 0" class="card empty">
      <p>No open projects{{ state ? ` in ${state}` : '' }} right now.</p>
    </div>

    <div v-else class="card list-panel open-projects">
      <div class="list-head" aria-hidden="true">
        <span>Location</span>
        <span>Monthly bill</span>
        <span>Roof</span>
        <span>Posted</span>
        <span>Your quotes</span>
      </div>
      <ul>
        <li v-for="p in projects" :key="p.id">
          <RouterLink :to="{ name: 'browse-project', params: { id: p.id } }" class="list-row">
            <span class="list-primary">
              <span>{{ p.state }} {{ p.zip_code }}</span>
              <span v-if="p.note" class="muted small note">{{ p.note }}</span>
            </span>
            <span class="bill list-num">
              <span class="cell-label">Bill</span>{{ formatMoney(p.monthly_bill) }}/mo
            </span>
            <span class="roof"
              ><span class="cell-label">Roof</span>{{ roofLabel(p.roof_type) }}</span
            >
            <span class="posted muted small">{{ formatDate(p.created_at) }}</span>
            <span class="mine">
              <span v-if="p.my_quote_count" class="badge badge-pending">
                {{ p.my_quote_count }} sent
              </span>
              <span v-else class="muted small">None yet</span>
            </span>
          </RouterLink>
        </li>
      </ul>
    </div>
  </main>
</template>

<style scoped>
.state-select {
  width: auto;
  min-width: 180px;
  padding-block: 0.3rem;
}
.result-count {
  margin-left: auto;
}
.open-projects {
  --cols: minmax(0, 2.2fr) 1fr 1fr 0.9fr 0.9fr;
}
.note {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* Phones: location + your quotes, then bill + roof. */
@media (max-width: 720px) {
  .open-projects {
    --cols: minmax(0, 1fr) auto;
  }
  .mine {
    grid-row: 1;
    grid-column: 2;
    justify-self: end;
  }
  .bill,
  .roof {
    grid-row: 2;
    font-size: 0.85rem;
  }
  .roof {
    justify-self: end;
  }
  .posted {
    display: none;
  }
}
</style>
