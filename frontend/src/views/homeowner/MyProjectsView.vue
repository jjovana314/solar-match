<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { projectsApi } from '@/api/projects'
import type { Project, ProjectStatus } from '@/api/types'
import StatusBadge from '@/components/StatusBadge.vue'
import { errorMessage, formatDate, formatMoney, roofLabel } from '@/utils/format'

const projects = ref<Project[]>([])
const loading = ref(true)
const error = ref<string | null>(null)

type Filter = 'all' | ProjectStatus
const FILTERS: { value: Filter; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'open', label: 'Open' },
  { value: 'closed', label: 'Closed' },
]
const filter = ref<Filter>('all')

const counts = computed(() => ({
  all: projects.value.length,
  open: projects.value.filter((p) => p.status === 'open').length,
  closed: projects.value.filter((p) => p.status === 'closed').length,
}))

const visible = computed(() =>
  filter.value === 'all' ? projects.value : projects.value.filter((p) => p.status === filter.value),
)

function quotesLabel(p: Project): string {
  if (p.accepted_quote_id) return 'Quote accepted'
  if (p.quote_count === 0) return 'No quotes yet'
  return `${p.quote_count} ${p.quote_count === 1 ? 'quote' : 'quotes'}`
}

onMounted(async () => {
  try {
    projects.value = await projectsApi.mine()
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <main class="container">
    <div class="page-header">
      <div>
        <h1>My projects</h1>
        <p>Describe your home once and let installers compete for the job.</p>
      </div>
      <RouterLink to="/projects/new" class="btn btn-primary">New project</RouterLink>
    </div>

    <div v-if="error" class="alert alert-error">{{ error }}</div>
    <p v-else-if="loading" class="muted">Loading…</p>
    <div v-else-if="projects.length === 0" class="card empty">
      <p>You have no projects yet.</p>
      <RouterLink to="/projects/new" class="btn btn-primary">Create your first project</RouterLink>
    </div>

    <template v-else>
      <div class="toolbar" role="group" aria-label="Filter projects by status">
        <button
          v-for="f in FILTERS"
          :key="f.value"
          type="button"
          class="btn btn-sm"
          :class="{ 'is-active': filter === f.value }"
          :aria-pressed="filter === f.value"
          @click="filter = f.value"
        >
          {{ f.label }} <span class="count">{{ counts[f.value] }}</span>
        </button>
      </div>

      <div class="card list-panel projects">
        <div class="list-head" aria-hidden="true">
          <span>Project</span>
          <span>Monthly bill</span>
          <span>Quotes</span>
          <span>Status</span>
          <span>Created</span>
          <span></span>
        </div>

        <ul v-if="visible.length">
          <li v-for="p in visible" :key="p.id">
            <RouterLink :to="{ name: 'project-quotes', params: { id: p.id } }" class="list-row">
              <span class="list-primary">
                <span>{{ p.street_address }}</span>
                <span class="muted small">
                  {{ p.state }} {{ p.zip_code }} · {{ roofLabel(p.roof_type) }} roof
                </span>
              </span>
              <span class="bill list-num">
                <span class="cell-label">Bill</span>{{ formatMoney(p.monthly_bill) }}/mo
              </span>
              <span class="quotes" :class="{ highlight: p.status === 'open' && p.quote_count > 0 }">
                {{ quotesLabel(p) }}
              </span>
              <span class="status"><StatusBadge :status="p.status" /></span>
              <span class="created muted small">{{ formatDate(p.created_at) }}</span>
              <span class="list-chevron" aria-hidden="true">›</span>
            </RouterLink>
          </li>
        </ul>
        <p v-else class="empty">No {{ filter }} projects.</p>
      </div>
    </template>
  </main>
</template>

<style scoped>
.projects {
  --cols: minmax(0, 2.4fr) 1fr 1.1fr 0.8fr 0.9fr 16px;
}
.quotes {
  color: var(--text-muted);
}
.quotes.highlight {
  color: var(--accent-strong);
  font-weight: 600;
}

/* Phones: address + status, then bill + quotes. */
@media (max-width: 720px) {
  .projects {
    --cols: minmax(0, 1fr) auto;
  }
  .status {
    grid-row: 1;
    grid-column: 2;
    justify-self: end;
  }
  .bill,
  .quotes {
    grid-row: 2;
    font-size: 0.85rem;
  }
  .quotes {
    justify-self: end;
  }
  .created {
    display: none;
  }
}
</style>
