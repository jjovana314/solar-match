<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { ApiError } from '@/api/client'
import { projectsApi } from '@/api/projects'
import { quotesApi } from '@/api/quotes'
import type { HomeownerQuote, Project, QuoteSort } from '@/api/types'
import AcceptQuoteDialog from '@/components/AcceptQuoteDialog.vue'
import ProjectFacts from '@/components/ProjectFacts.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import {
  errorMessage,
  formatDate,
  formatKw,
  formatMoneyWhole,
  formatNumber,
  formatPricePerWatt,
} from '@/utils/format'

const props = defineProps<{ id: number }>()

const SORTS: { value: QuoteSort; label: string }[] = [
  { value: 'total_price', label: 'Total price' },
  { value: 'price_per_watt', label: 'Price per watt' },
  { value: 'warranty', label: 'Warranty' },
]

const project = ref<Project | null>(null)
const quotes = ref<HomeownerQuote[]>([])
const sort = ref<QuoteSort>('total_price')
const loading = ref(true)
const error = ref<string | null>(null)
const notice = ref<string | null>(null)

async function loadQuotes() {
  quotes.value = await projectsApi.quotes(props.id, sort.value)
}

async function load() {
  loading.value = true
  error.value = null
  try {
    const [p] = await Promise.all([projectsApi.get(props.id), loadQuotes()])
    project.value = p
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(sort, () => loadQuotes().catch((e) => (error.value = errorMessage(e))))

const isOpen = computed(() => project.value?.status === 'open')

type Metric =
  'total_price' | 'price_per_watt' | 'warranty_years' | 'annual_production_kwh' | 'system_size_kw'

// Which direction is "better" for each highlighted row.
const METRICS: Record<Metric, 'min' | 'max'> = {
  total_price: 'min',
  price_per_watt: 'min',
  warranty_years: 'max',
  annual_production_kwh: 'max',
  system_size_kw: 'max',
}

/** Best value per metric among quotes still in play; only shown with 2+ of them. */
const best = computed(() => {
  const live = quotes.value.filter((q) => q.status === 'pending' || q.status === 'accepted')
  if (live.length < 2) return null
  const result = {} as Record<Metric, number>
  for (const [metric, dir] of Object.entries(METRICS) as [Metric, 'min' | 'max'][]) {
    const values = live.map((q) => Number(q[metric]))
    result[metric] = dir === 'min' ? Math.min(...values) : Math.max(...values)
  }
  return result
})

const isBest = (q: HomeownerQuote, metric: Metric) =>
  best.value !== null && q.status !== 'declined' && Number(q[metric]) === best.value[metric]

// --- Accept dialog -----------------------------------------------------------

const selected = ref<HomeownerQuote | null>(null)
const accepting = ref(false)
const dialogError = ref<string | null>(null)

const othersToDecline = computed(
  () => quotes.value.filter((q) => q.status === 'pending' && q.id !== selected.value?.id).length,
)

function openAccept(q: HomeownerQuote) {
  dialogError.value = null
  selected.value = q
}

function closeAccept() {
  if (!accepting.value) selected.value = null
}

async function confirmAccept() {
  const q = selected.value
  if (!q) return
  accepting.value = true
  dialogError.value = null
  try {
    await quotesApi.accept(q.id, q.updated_at)
    selected.value = null
    notice.value = `You accepted ${q.installer_company}'s quote. They now have your address and will be in touch.`
    await load()
  } catch (e) {
    dialogError.value = errorMessage(e)
    // The quote was edited or withdrawn meanwhile: show the fresh version in the dialog,
    // so the homeowner reviews what they would actually accept.
    if (e instanceof ApiError && e.status === 409) {
      await load()
      selected.value = quotes.value.find((x) => x.id === q.id) ?? null
      if (selected.value === null) error.value = dialogError.value
    }
  } finally {
    accepting.value = false
  }
}
</script>

<template>
  <main class="container">
    <RouterLink to="/projects" class="back-link">← My projects</RouterLink>

    <div v-if="error" class="alert alert-error" role="alert">{{ error }}</div>
    <div v-if="notice" class="alert alert-success" role="status">{{ notice }}</div>
    <p v-if="loading && !project" class="muted">Loading…</p>

    <template v-if="project">
      <div class="page-header">
        <div>
          <h1>{{ project.street_address }}</h1>
          <p>Created {{ formatDate(project.created_at) }}</p>
        </div>
        <StatusBadge :status="project.status" />
      </div>

      <section class="card">
        <ProjectFacts :project="project" />
      </section>

      <section class="quotes-section">
        <div class="quotes-header">
          <h2>
            Quotes <span class="muted">({{ quotes.length }})</span>
          </h2>
          <div v-if="quotes.length > 1" class="sort" role="group" aria-label="Sort quotes by">
            <span class="muted small">Sort by</span>
            <button
              v-for="s in SORTS"
              :key="s.value"
              class="btn btn-sm"
              :class="{ 'is-active': sort === s.value }"
              :aria-pressed="sort === s.value"
              @click="sort = s.value"
            >
              {{ s.label }}
            </button>
          </div>
        </div>

        <div v-if="quotes.length === 0" class="card empty">
          <p>
            No quotes yet. Installers in {{ project.state }} can see your project and will send
            quotes here.
          </p>
        </div>

        <div v-else class="table-wrap card">
          <table class="compare">
            <thead>
              <tr>
                <th scope="col" class="label-col"><span class="sr-only">Metric</span></th>
                <th
                  v-for="q in quotes"
                  :key="q.id"
                  scope="col"
                  :class="{ accepted: q.status === 'accepted', dimmed: q.status === 'declined' }"
                >
                  <div class="company">{{ q.installer_company }}</div>
                  <StatusBadge v-if="!isOpen" :status="q.status" />
                </th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <th scope="row">Total price</th>
                <td v-for="q in quotes" :key="q.id" :class="{ best: isBest(q, 'total_price') }">
                  <strong class="price">{{ formatMoneyWhole(q.total_price) }}</strong>
                </td>
              </tr>
              <tr>
                <th scope="row">Price per watt</th>
                <td v-for="q in quotes" :key="q.id" :class="{ best: isBest(q, 'price_per_watt') }">
                  {{ formatPricePerWatt(q.price_per_watt) }}
                </td>
              </tr>
              <tr>
                <th scope="row">Warranty</th>
                <td v-for="q in quotes" :key="q.id" :class="{ best: isBest(q, 'warranty_years') }">
                  {{ q.warranty_years }} years
                </td>
              </tr>
              <tr>
                <th scope="row">System size</th>
                <td v-for="q in quotes" :key="q.id" :class="{ best: isBest(q, 'system_size_kw') }">
                  {{ formatKw(q.system_size_kw) }}
                </td>
              </tr>
              <tr>
                <th scope="row">Est. annual production</th>
                <td
                  v-for="q in quotes"
                  :key="q.id"
                  :class="{ best: isBest(q, 'annual_production_kwh') }"
                >
                  {{ formatNumber(q.annual_production_kwh) }} kWh
                </td>
              </tr>
              <tr>
                <th scope="row">Panels</th>
                <td v-for="q in quotes" :key="q.id">
                  {{ q.panel_count }} × {{ q.panel_manufacturer }}
                </td>
              </tr>
              <tr>
                <th scope="row">Message</th>
                <td v-for="q in quotes" :key="q.id" class="message">
                  <span v-if="q.message">{{ q.message }}</span>
                  <span v-else class="muted">—</span>
                </td>
              </tr>
              <tr v-if="isOpen">
                <th scope="row"><span class="sr-only">Action</span></th>
                <td v-for="q in quotes" :key="q.id">
                  <button class="btn btn-primary btn-sm" @click="openAccept(q)">
                    Accept quote
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-if="best && isOpen" class="muted small legend">
          <span class="swatch"></span> Best value in each row
        </p>
      </section>
    </template>

    <AcceptQuoteDialog
      :quote="selected"
      :others-to-decline="othersToDecline"
      :busy="accepting"
      :error="dialogError"
      @confirm="confirmAccept"
      @close="closeAccept"
    />
  </main>
</template>

<style scoped>
.quotes-section {
  margin-top: 1.75rem;
}
.quotes-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 0.75rem;
}
.quotes-header h2 {
  margin: 0;
}
.sort {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.35rem;
}
.table-wrap {
  padding: 0;
  overflow-x: auto;
}
.compare {
  border-collapse: collapse;
  width: 100%;
  min-width: max-content;
}
.compare th,
.compare td {
  padding: 0.7rem 1rem;
  text-align: left;
  vertical-align: top;
  border-bottom: 1px solid var(--border);
  min-width: 170px;
  max-width: 260px;
}
.compare tr:last-child > * {
  border-bottom: 0;
}
.compare tbody th {
  font-weight: 500;
  color: var(--text-muted);
  white-space: nowrap;
  min-width: 0;
  position: sticky;
  left: 0;
  background: var(--surface);
}
.compare thead th {
  background: var(--surface-muted);
}
.compare thead .label-col {
  position: sticky;
  left: 0;
}
.company {
  font-weight: 650;
  margin-bottom: 0.2rem;
}
.price {
  font-size: 1.1rem;
}
.best {
  background: var(--success-soft);
}
.best::after {
  content: ' ★';
  color: var(--success);
  font-size: 0.8rem;
}
.message {
  white-space: pre-line;
  font-size: 0.9rem;
}
thead .accepted {
  background: var(--success-soft) !important;
}
.dimmed {
  opacity: 0.6;
}
.legend {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  margin-top: 0.5rem;
}
.swatch {
  display: inline-block;
  width: 12px;
  height: 12px;
  border-radius: 3px;
  background: var(--success-soft);
  border: 1px solid var(--success);
}
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
}
</style>
