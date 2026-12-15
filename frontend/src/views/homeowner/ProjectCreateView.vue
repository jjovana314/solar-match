<script setup lang="ts">
import { reactive, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { ApiError } from '@/api/client'
import { projectsApi } from '@/api/projects'
import type { RoofType } from '@/api/types'
import { ROOF_TYPES, US_STATES, errorMessage } from '@/utils/format'

const router = useRouter()

const form = reactive({
  street_address: '',
  zip_code: '',
  state: '',
  monthly_bill: null as number | null,
  roof_type: '' as RoofType | '',
  note: '',
})
const busy = ref(false)
const error = ref<string | null>(null)
const fieldErrors = ref<Record<string, string>>({})

async function submit() {
  busy.value = true
  error.value = null
  fieldErrors.value = {}
  try {
    const project = await projectsApi.create({
      street_address: form.street_address,
      zip_code: form.zip_code.trim(),
      state: form.state,
      monthly_bill: String(form.monthly_bill ?? ''), // sent as an exact decimal string
      roof_type: form.roof_type as RoofType,
      note: form.note.trim() || null,
    })
    await router.push({ name: 'project-quotes', params: { id: project.id } })
  } catch (e) {
    error.value = errorMessage(e)
    if (e instanceof ApiError) fieldErrors.value = e.fieldErrors
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <main class="container narrow">
    <RouterLink to="/projects" class="back-link">← My projects</RouterLink>
    <div class="page-header">
      <div>
        <h1>New project</h1>
        <p>Your street address stays private until you accept a quote.</p>
      </div>
    </div>
    <form class="card form" @submit.prevent="submit">
      <div v-if="error" class="alert alert-error" role="alert">{{ error }}</div>

      <div class="field" :class="{ 'has-error': fieldErrors.street_address }">
        <label for="street">Street address</label>
        <input id="street" v-model="form.street_address" autocomplete="street-address" required />
        <span v-if="fieldErrors.street_address" class="error">{{
          fieldErrors.street_address
        }}</span>
      </div>
      <div class="form-row">
        <div class="field" :class="{ 'has-error': fieldErrors.zip_code }">
          <label for="zip">ZIP code</label>
          <input
            id="zip"
            v-model="form.zip_code"
            autocomplete="postal-code"
            inputmode="numeric"
            pattern="\d{5}(-\d{4})?"
            title="5-digit ZIP code, optionally ZIP+4"
            required
          />
          <span v-if="fieldErrors.zip_code" class="error">Enter a 5-digit ZIP code.</span>
        </div>
        <div class="field" :class="{ 'has-error': fieldErrors.state }">
          <label for="state">State</label>
          <select id="state" v-model="form.state" required>
            <option value="" disabled>Select a state</option>
            <option v-for="s in US_STATES" :key="s.code" :value="s.code">{{ s.name }}</option>
          </select>
          <span v-if="fieldErrors.state" class="error">{{ fieldErrors.state }}</span>
        </div>
      </div>
      <div class="form-row">
        <div class="field" :class="{ 'has-error': fieldErrors.monthly_bill }">
          <label for="bill">Average monthly electric bill (USD)</label>
          <input
            id="bill"
            v-model="form.monthly_bill"
            type="number"
            min="0.01"
            step="0.01"
            required
          />
          <span v-if="fieldErrors.monthly_bill" class="error">{{ fieldErrors.monthly_bill }}</span>
        </div>
        <div class="field" :class="{ 'has-error': fieldErrors.roof_type }">
          <label for="roof">Roof type</label>
          <select id="roof" v-model="form.roof_type" required>
            <option value="" disabled>Select roof type</option>
            <option v-for="r in ROOF_TYPES" :key="r.value" :value="r.value">{{ r.label }}</option>
          </select>
        </div>
      </div>
      <div class="field">
        <label for="note">Note <span class="muted">(optional)</span></label>
        <textarea
          id="note"
          v-model="form.note"
          maxlength="2000"
          rows="3"
          placeholder="Roof orientation, shading, timing, anything installers should know"
        ></textarea>
      </div>
      <div class="actions">
        <button class="btn btn-primary" :disabled="busy">
          {{ busy ? 'Creating…' : 'Create project' }}
        </button>
        <RouterLink to="/projects" class="btn">Cancel</RouterLink>
      </div>
    </form>
  </main>
</template>
