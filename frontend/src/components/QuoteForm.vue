<script setup lang="ts">
import { reactive } from 'vue'
import type { QuotePayload } from '@/api/types'

const props = defineProps<{
  initial?: QuotePayload
  submitLabel: string
  busy?: boolean
  errors?: Record<string, string>
}>()
const emit = defineEmits<{ submit: [payload: QuotePayload]; cancel: [] }>()

// Empty numeric inputs are null until the user types.
const form = reactive({
  system_size_kw: props.initial?.system_size_kw ?? null,
  total_price: props.initial?.total_price ?? null,
  panel_manufacturer: props.initial?.panel_manufacturer ?? '',
  panel_count: props.initial?.panel_count ?? null,
  warranty_years: props.initial?.warranty_years ?? null,
  annual_production_kwh: props.initial?.annual_production_kwh ?? null,
  message: props.initial?.message ?? '',
} as Record<keyof QuotePayload, number | string | null>)

function onSubmit() {
  emit('submit', {
    // Money and size go out as exact decimal strings; price per watt is computed by the backend.
    system_size_kw: String(form.system_size_kw ?? ''),
    total_price: String(form.total_price ?? ''),
    panel_manufacturer: String(form.panel_manufacturer ?? '').trim(),
    panel_count: Number(form.panel_count),
    warranty_years: Number(form.warranty_years),
    annual_production_kwh: Number(form.annual_production_kwh),
    message: String(form.message ?? '').trim() || null,
  })
}

const err = (field: string) => props.errors?.[field]
</script>

<template>
  <form class="form" @submit.prevent="onSubmit">
    <p class="form-note"><span class="req" aria-hidden="true">*</span> Required field</p>
    <div class="form-row">
      <div class="field" :class="{ 'has-error': err('system_size_kw') }">
        <label for="q-size">System size (kW)</label>
        <input
          id="q-size"
          v-model="form.system_size_kw"
          type="number"
          min="0.01"
          step="0.01"
          required
        />
        <span v-if="err('system_size_kw')" class="error">{{ err('system_size_kw') }}</span>
      </div>
      <div class="field" :class="{ 'has-error': err('total_price') }">
        <label for="q-price">Total price (USD)</label>
        <input id="q-price" v-model="form.total_price" type="number" min="1" step="0.01" required />
        <span v-if="err('total_price')" class="error">{{ err('total_price') }}</span>
      </div>
    </div>
    <div class="form-row">
      <div class="field" :class="{ 'has-error': err('panel_manufacturer') }">
        <label for="q-mfr">Panel manufacturer</label>
        <input id="q-mfr" v-model="form.panel_manufacturer" maxlength="120" required />
        <span v-if="err('panel_manufacturer')" class="error">{{ err('panel_manufacturer') }}</span>
      </div>
      <div class="field" :class="{ 'has-error': err('panel_count') }">
        <label for="q-count">Number of panels</label>
        <input id="q-count" v-model="form.panel_count" type="number" min="1" step="1" required />
        <span v-if="err('panel_count')" class="error">{{ err('panel_count') }}</span>
      </div>
    </div>
    <div class="form-row">
      <div class="field" :class="{ 'has-error': err('warranty_years') }">
        <label for="q-warranty">Warranty (years)</label>
        <input
          id="q-warranty"
          v-model="form.warranty_years"
          type="number"
          min="0"
          max="50"
          step="1"
          required
        />
        <span v-if="err('warranty_years')" class="error">{{ err('warranty_years') }}</span>
      </div>
      <div class="field" :class="{ 'has-error': err('annual_production_kwh') }">
        <label for="q-prod">Est. annual production (kWh)</label>
        <input
          id="q-prod"
          v-model="form.annual_production_kwh"
          type="number"
          min="1"
          step="1"
          required
        />
        <span v-if="err('annual_production_kwh')" class="error">{{
          err('annual_production_kwh')
        }}</span>
      </div>
    </div>
    <div class="field" :class="{ 'has-error': err('message') }">
      <label for="q-msg">Message <span class="muted">(optional)</span></label>
      <textarea id="q-msg" v-model="form.message" maxlength="2000" rows="3"></textarea>
      <span v-if="err('message')" class="error">{{ err('message') }}</span>
    </div>
    <div class="actions">
      <button type="submit" class="btn btn-primary" :disabled="busy">{{ submitLabel }}</button>
      <button type="button" class="btn" @click="emit('cancel')">Cancel</button>
    </div>
  </form>
</template>
