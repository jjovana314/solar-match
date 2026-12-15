<script setup lang="ts">
import { computed } from 'vue'
import type { HomeownerQuote } from '@/api/types'
import BaseDialog from '@/components/BaseDialog.vue'
import { formatKw, formatMoneyWhole, formatNumber, formatPricePerWatt } from '@/utils/format'

const props = defineProps<{
  quote: HomeownerQuote | null
  /** Other pending quotes on the project, which accepting will decline. */
  othersToDecline: number
  busy: boolean
  error: string | null
}>()
const emit = defineEmits<{ confirm: []; close: [] }>()

const canAccept = computed(() => props.quote?.status === 'pending')
const declinedText = computed(() => {
  const n = props.othersToDecline
  if (n === 0) return 'There are no other pending quotes to decline.'
  return `The other ${n} pending ${n === 1 ? 'quote' : 'quotes'} will be declined.`
})
</script>

<template>
  <BaseDialog :open="quote !== null" title="Accept this quote?" :busy="busy" @close="emit('close')">
    <template v-if="quote">
      <div v-if="error" class="alert alert-error dialog-alert" role="alert">{{ error }}</div>

      <section class="summary" aria-label="Quote summary">
        <div class="summary-head">
          <div>
            <div class="muted small">Installer</div>
            <div class="company">{{ quote.installer_company }}</div>
          </div>
          <div class="total">
            <div class="muted small">Total price</div>
            <div class="price">{{ formatMoneyWhole(quote.total_price) }}</div>
          </div>
        </div>
        <dl class="specs">
          <div>
            <dt>Price per watt</dt>
            <dd>{{ formatPricePerWatt(quote.price_per_watt) }}</dd>
          </div>
          <div>
            <dt>System size</dt>
            <dd>{{ formatKw(quote.system_size_kw) }}</dd>
          </div>
          <div>
            <dt>Warranty</dt>
            <dd>{{ quote.warranty_years }} years</dd>
          </div>
          <div>
            <dt>Est. production</dt>
            <dd>{{ formatNumber(quote.annual_production_kwh) }} kWh/yr</dd>
          </div>
          <div class="wide">
            <dt>Panels</dt>
            <dd>{{ quote.panel_count }} × {{ quote.panel_manufacturer }}</dd>
          </div>
        </dl>
      </section>

      <template v-if="canAccept">
        <h3 class="next-title">What happens next</h3>
        <ul class="next">
          <li>
            <span class="icon ok" aria-hidden="true">✓</span>
            <span>
              <strong>{{ quote.installer_company }}</strong> wins the job and your project closes to
              new quotes.
            </span>
          </li>
          <li>
            <span class="icon" aria-hidden="true">✕</span>
            <span>{{ declinedText }}</span>
          </li>
          <li>
            <span class="icon" aria-hidden="true">✉</span>
            <span>
              Only this installer receives your street address, name and email so they can contact
              you.
            </span>
          </li>
        </ul>
        <p class="warning">This can't be undone.</p>
      </template>
    </template>

    <template #footer>
      <!-- Focus starts on Cancel: accepting is irreversible, so Enter must not confirm by accident. -->
      <button type="button" class="btn" :disabled="busy" autofocus @click="emit('close')">
        {{ canAccept ? 'Cancel' : 'Close' }}
      </button>
      <button
        v-if="canAccept && quote"
        type="button"
        class="btn btn-primary"
        :disabled="busy"
        @click="emit('confirm')"
      >
        <span v-if="busy" class="spinner" aria-hidden="true"></span>
        {{ busy ? 'Accepting…' : `Accept for ${formatMoneyWhole(quote.total_price)}` }}
      </button>
    </template>
  </BaseDialog>
</template>

<style scoped>
.dialog-alert {
  margin-bottom: 1rem;
}
.summary {
  border: 1px solid var(--border);
  border-radius: 10px;
  overflow: hidden;
}
.summary-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 1rem;
  padding: 0.9rem 1rem;
  background: var(--accent-soft);
}
.company {
  font-weight: 650;
  font-size: 1.05rem;
}
.total {
  text-align: right;
}
.price {
  font-size: 1.6rem;
  font-weight: 700;
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
}
.specs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem 1rem;
  margin: 0;
  padding: 0.9rem 1rem;
}
.specs .wide {
  grid-column: 1 / -1;
}
.specs dt {
  font-size: 0.78rem;
  color: var(--text-muted);
}
.specs dd {
  margin: 0;
  font-weight: 600;
}
.next-title {
  margin: 1.25rem 0 0.6rem;
  font-size: 0.95rem;
}
.next {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 0.6rem;
}
.next li {
  display: flex;
  gap: 0.65rem;
  font-size: 0.92rem;
}
.icon {
  flex: none;
  display: grid;
  place-items: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--neutral-soft);
  color: var(--text-muted);
  font-size: 0.72rem;
  font-weight: 700;
}
.icon.ok {
  background: var(--success-soft);
  color: var(--success);
}
.warning {
  margin: 1rem 0 0;
  font-size: 0.85rem;
  color: var(--text-muted);
}
.spinner {
  width: 14px;
  height: 14px;
  border: 2px solid currentColor;
  border-right-color: transparent;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
@media (max-width: 420px) {
  .summary-head {
    flex-direction: column;
    align-items: flex-start;
  }
  .total {
    text-align: left;
  }
}
</style>
