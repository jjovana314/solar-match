<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { ApiError } from '@/api/client'
import { projectsApi } from '@/api/projects'
import { quotesApi } from '@/api/quotes'
import type { InstallerProject, InstallerQuote, QuotePayload } from '@/api/types'
import ProjectFacts from '@/components/ProjectFacts.vue'
import QuoteForm from '@/components/QuoteForm.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import {
  errorMessage,
  formatDate,
  formatKw,
  formatMoneyWhole,
  formatPricePerWatt,
} from '@/utils/format'

const props = defineProps<{ id: number }>()
const router = useRouter()

const project = ref<InstallerProject | null>(null)
const myQuotes = ref<InstallerQuote[]>([])
const loading = ref(true)
const error = ref<string | null>(null)
const notice = ref<string | null>(null)

const showForm = ref(false)
const formKey = ref(0) // remount to reset the form after a submit
const submitting = ref(false)
const formError = ref<string | null>(null)
const fieldErrors = ref<Record<string, string>>({})

async function load() {
  loading.value = true
  error.value = null
  try {
    const [p, mine] = await Promise.all([projectsApi.getForInstaller(props.id), quotesApi.mine()])
    project.value = p
    myQuotes.value = mine.filter((q) => q.project_id === props.id)
    showForm.value = p.status === 'open' && myQuotes.value.length === 0
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
}
onMounted(load)

const isOpen = computed(() => project.value?.status === 'open')

async function submit(payload: QuotePayload) {
  submitting.value = true
  formError.value = null
  fieldErrors.value = {}
  try {
    await projectsApi.submitQuote(props.id, payload)
    notice.value = 'Quote sent. You can follow its status under My quotes.'
    showForm.value = false
    formKey.value++
    await load()
    showForm.value = false
  } catch (e) {
    formError.value = errorMessage(e)
    if (e instanceof ApiError) {
      fieldErrors.value = e.fieldErrors
      if (e.status === 409) await load()
    }
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <main class="container narrow-wide">
    <RouterLink to="/browse" class="back-link">← Open projects</RouterLink>
    <div v-if="error" class="alert alert-error">{{ error }}</div>
    <p v-if="loading && !project" class="muted">Loading…</p>

    <template v-if="project">
      <div class="page-header">
        <div>
          <h1>Project in {{ project.state }} {{ project.zip_code }}</h1>
          <p>Posted {{ formatDate(project.created_at) }}</p>
        </div>
        <StatusBadge :status="project.status" />
      </div>

      <section class="card">
        <ProjectFacts :project="project" />
        <p v-if="!project.street_address" class="muted small privacy">
          The street address is shared with the installer whose quote is accepted.
        </p>
      </section>

      <div v-if="notice" class="alert alert-success spaced" role="status">{{ notice }}</div>

      <section v-if="myQuotes.length" class="spaced">
        <h2>Your quotes on this project</h2>
        <div class="stack">
          <div v-for="q in myQuotes" :key="q.id" class="card mini-quote">
            <div>
              <strong>{{ formatMoneyWhole(q.total_price) }}</strong>
              <span class="muted">
                · {{ formatKw(q.system_size_kw) }} · {{ formatPricePerWatt(q.price_per_watt) }} ·
                {{ q.warranty_years }}-yr warranty</span
              >
            </div>
            <div class="actions">
              <StatusBadge :status="q.status" />
              <RouterLink
                v-if="q.status === 'pending' && isOpen"
                :to="{ name: 'quote-edit', params: { id: q.id } }"
                class="btn btn-sm"
                >Edit</RouterLink
              >
            </div>
          </div>
        </div>
      </section>

      <section v-if="isOpen" class="spaced">
        <div v-if="showForm" class="card">
          <h2>{{ myQuotes.length ? 'Submit an alternative quote' : 'Submit a quote' }}</h2>
          <div v-if="formError" class="alert alert-error form-error">{{ formError }}</div>
          <QuoteForm
            :key="formKey"
            submit-label="Send quote"
            :busy="submitting"
            :errors="fieldErrors"
            @submit="submit"
            @cancel="myQuotes.length ? (showForm = false) : router.push('/browse')"
          />
        </div>
        <button v-else class="btn btn-primary" @click="showForm = true">
          + Add an alternative quote
        </button>
      </section>
      <div v-else class="alert alert-info spaced">This project is closed to new quotes.</div>
    </template>
  </main>
</template>

<style scoped>
.narrow-wide {
  max-width: 760px;
}
.privacy {
  margin: 0.75rem 0 0;
}
.spaced {
  margin-top: 1.5rem;
}
.mini-quote {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
  padding: 0.85rem 1rem;
}
.form-error {
  margin-bottom: 1rem;
}
</style>
