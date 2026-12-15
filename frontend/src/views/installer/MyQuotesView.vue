<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { quotesApi } from '@/api/quotes'
import type { InstallerQuote, QuoteStatus } from '@/api/types'
import BaseDialog from '@/components/BaseDialog.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import {
  QUOTE_STATUS_LABEL,
  errorMessage,
  formatDate,
  formatKw,
  formatMoneyWhole,
  formatPricePerWatt,
  roofLabel,
} from '@/utils/format'

const quotes = ref<InstallerQuote[]>([])
const loading = ref(true)
const error = ref<string | null>(null)

type Filter = QuoteStatus | 'all'
const FILTERS: Filter[] = ['all', 'pending', 'accepted', 'declined', 'withdrawn']
const filter = ref<Filter>('all')

async function load() {
  try {
    quotes.value = await quotesApi.mine()
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
}
onMounted(load)

const counts = computed(() => {
  const c: Record<string, number> = { all: quotes.value.length }
  for (const q of quotes.value) c[q.status] = (c[q.status] ?? 0) + 1
  return c
})
const visible = computed(() =>
  filter.value === 'all' ? quotes.value : quotes.value.filter((q) => q.status === filter.value),
)

const canChange = (q: InstallerQuote) => q.status === 'pending' && q.project.status === 'open'

// --- Withdraw dialog ---------------------------------------------------------

const toWithdraw = ref<InstallerQuote | null>(null)
const withdrawing = ref(false)
const withdrawError = ref<string | null>(null)

function askWithdraw(q: InstallerQuote) {
  withdrawError.value = null
  toWithdraw.value = q
}

function closeWithdraw() {
  if (!withdrawing.value) toWithdraw.value = null
}

async function confirmWithdraw() {
  if (!toWithdraw.value) return
  withdrawing.value = true
  withdrawError.value = null
  try {
    await quotesApi.withdraw(toWithdraw.value.id)
    toWithdraw.value = null
  } catch (e) {
    // Most likely the homeowner just accepted a quote; the reload shows the new state.
    withdrawError.value = errorMessage(e)
  } finally {
    withdrawing.value = false
    await load()
  }
}
</script>

<template>
  <main class="container">
    <div class="page-header">
      <div>
        <h1>My quotes</h1>
        <p>Follow every quote you have sent and see whether you are still in the running.</p>
      </div>
      <RouterLink to="/browse" class="btn">Find projects</RouterLink>
    </div>

    <div class="toolbar" role="group" aria-label="Filter quotes by status">
      <button
        v-for="f in FILTERS"
        :key="f"
        type="button"
        class="btn btn-sm"
        :class="{ 'is-active': filter === f }"
        :aria-pressed="filter === f"
        @click="filter = f"
      >
        {{ f === 'all' ? 'All' : QUOTE_STATUS_LABEL[f] }}
        <span class="count">{{ counts[f] ?? 0 }}</span>
      </button>
    </div>

    <div v-if="error" class="alert alert-error">{{ error }}</div>
    <p v-if="loading" class="muted">Loading…</p>
    <div v-else-if="quotes.length === 0" class="card empty">
      <p>You have not sent any quotes yet.</p>
      <RouterLink to="/browse" class="btn btn-primary">Browse open projects</RouterLink>
    </div>

    <div v-else class="card list-panel my-quotes">
      <div class="list-head" aria-hidden="true">
        <span>Project</span>
        <span>Total</span>
        <span>Price/W</span>
        <span>System</span>
        <span>Warranty</span>
        <span>Status</span>
        <span></span>
      </div>

      <ul v-if="visible.length">
        <li v-for="q in visible" :key="q.id" :class="`is-${q.status}`">
          <div class="list-row">
            <span class="list-primary">
              <RouterLink
                :to="{ name: 'browse-project', params: { id: q.project_id } }"
                class="project-link"
              >
                {{ q.project.state }} {{ q.project.zip_code }}
              </RouterLink>
              <span class="muted small">
                {{ roofLabel(q.project.roof_type) }} roof · sent {{ formatDate(q.created_at) }}
              </span>
            </span>
            <span class="total list-num">{{ formatMoneyWhole(q.total_price) }}</span>
            <span class="ppw list-num muted">{{ formatPricePerWatt(q.price_per_watt) }}</span>
            <span class="system">
              {{ formatKw(q.system_size_kw) }}
              <span class="muted small">· {{ q.panel_count }} × {{ q.panel_manufacturer }}</span>
            </span>
            <span class="warranty">
              <span class="cell-label">Warranty</span>{{ q.warranty_years }} yrs
            </span>
            <span class="status"><StatusBadge :status="q.status" /></span>
            <span class="actions-cell">
              <template v-if="canChange(q)">
                <RouterLink :to="{ name: 'quote-edit', params: { id: q.id } }" class="btn btn-sm">
                  Edit
                </RouterLink>
                <button type="button" class="btn btn-sm btn-danger" @click="askWithdraw(q)">
                  Withdraw
                </button>
              </template>
            </span>
          </div>

          <div v-if="q.status === 'accepted'" class="won">
            <strong>You won this job.</strong>
            Contact {{ q.project.homeowner_name }} at
            <a :href="`mailto:${q.project.homeowner_email}`">{{ q.project.homeowner_email }}</a>
            · {{ q.project.street_address }}, {{ q.project.state }} {{ q.project.zip_code }}
          </div>
        </li>
      </ul>
      <p v-else class="empty">
        No {{ QUOTE_STATUS_LABEL[filter as QuoteStatus].toLowerCase() }} quotes.
      </p>
    </div>

    <BaseDialog
      :open="toWithdraw !== null"
      title="Withdraw this quote?"
      :busy="withdrawing"
      @close="closeWithdraw"
    >
      <template v-if="toWithdraw">
        <div v-if="withdrawError" class="alert alert-error dialog-alert" role="alert">
          {{ withdrawError }}
        </div>
        <p class="dialog-text">
          Your <strong>{{ formatMoneyWhole(toWithdraw.total_price) }}</strong> quote ({{
            formatKw(toWithdraw.system_size_kw)
          }}) for the project in
          <strong>{{ toWithdraw.project.state }} {{ toWithdraw.project.zip_code }}</strong> will be
          removed from the homeowner's comparison.
        </p>
        <p class="muted small dialog-text">
          This can't be undone, but you can send a new quote while the project is open.
        </p>
      </template>
      <template #footer>
        <button type="button" class="btn" :disabled="withdrawing" autofocus @click="closeWithdraw">
          {{ withdrawError ? 'Close' : 'Keep quote' }}
        </button>
        <button
          v-if="!withdrawError"
          type="button"
          class="btn btn-danger"
          :disabled="withdrawing"
          @click="confirmWithdraw"
        >
          {{ withdrawing ? 'Withdrawing…' : 'Withdraw quote' }}
        </button>
      </template>
    </BaseDialog>
  </main>
</template>

<style scoped>
.my-quotes {
  --cols: minmax(0, 1.5fr) 0.8fr 0.7fr minmax(0, 1.6fr) 0.6fr 0.8fr 150px;
}
.project-link {
  color: var(--text);
  text-decoration: none;
}
.project-link:hover {
  color: var(--accent-strong);
  text-decoration: underline;
}
.total {
  font-weight: 600;
}
.actions-cell {
  display: flex;
  justify-content: flex-end;
  gap: 0.35rem;
}
li.is-declined .list-row,
li.is-withdrawn .list-row {
  opacity: 0.65;
}
.won {
  margin: 0 1.25rem 0.85rem;
  padding: 0.6rem 0.85rem;
  border-radius: 8px;
  background: var(--success-soft);
  color: var(--success);
  font-size: 0.9rem;
}
.won a {
  color: inherit;
}
.dialog-alert {
  margin-bottom: 1rem;
}
.dialog-text {
  margin: 0 0 0.75rem;
}
.dialog-text:last-child {
  margin-bottom: 0;
}

/* Phones: project + status, price line, system, then warranty + actions. */
@media (max-width: 720px) {
  .my-quotes {
    --cols: minmax(0, 1fr) auto;
  }
  .status {
    grid-row: 1;
    grid-column: 2;
    justify-self: end;
  }
  .total {
    grid-row: 2;
    grid-column: 1;
  }
  .ppw {
    grid-row: 2;
    grid-column: 2;
    justify-self: end;
  }
  .system {
    grid-row: 3;
    grid-column: 1 / -1;
    font-size: 0.9rem;
  }
  .warranty {
    grid-row: 4;
    grid-column: 1;
    font-size: 0.9rem;
  }
  .actions-cell {
    grid-row: 4;
    grid-column: 2;
  }
  .won {
    margin: 0 1rem 0.85rem;
  }
}
</style>
