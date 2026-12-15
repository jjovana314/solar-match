<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { ApiError } from '@/api/client'
import { quotesApi } from '@/api/quotes'
import type { InstallerQuote, QuotePayload } from '@/api/types'
import ProjectFacts from '@/components/ProjectFacts.vue'
import QuoteForm from '@/components/QuoteForm.vue'
import { errorMessage } from '@/utils/format'

const props = defineProps<{ id: number }>()
const router = useRouter()

const quote = ref<InstallerQuote | null>(null)
const loading = ref(true)
const error = ref<string | null>(null)
const saving = ref(false)
const fieldErrors = ref<Record<string, string>>({})

onMounted(async () => {
  try {
    // There is no single-quote endpoint for installers; their list is small and already scoped.
    quote.value = (await quotesApi.mine()).find((q) => q.id === props.id) ?? null
    if (!quote.value) error.value = 'Quote not found.'
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
})

async function save(payload: QuotePayload) {
  saving.value = true
  error.value = null
  fieldErrors.value = {}
  try {
    await quotesApi.update(props.id, payload)
    await router.push({ name: 'my-quotes' })
  } catch (e) {
    error.value = errorMessage(e)
    if (e instanceof ApiError) fieldErrors.value = e.fieldErrors
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <main class="container narrow-wide">
    <RouterLink to="/my-quotes" class="back-link">← My quotes</RouterLink>
    <h1>Edit quote</h1>
    <p v-if="loading" class="muted">Loading…</p>
    <div v-if="error" class="alert alert-error spaced">{{ error }}</div>

    <template v-if="quote">
      <div
        v-if="quote.status !== 'pending' || quote.project.status !== 'open'"
        class="alert alert-info"
      >
        This quote is no longer pending and can't be edited.
      </div>
      <template v-else>
        <section class="card spaced">
          <ProjectFacts :project="quote.project" />
        </section>
        <section class="card spaced">
          <QuoteForm
            :initial="quote"
            submit-label="Save changes"
            :busy="saving"
            :errors="fieldErrors"
            @submit="save"
            @cancel="router.push({ name: 'my-quotes' })"
          />
        </section>
      </template>
    </template>
  </main>
</template>

<style scoped>
.narrow-wide {
  max-width: 760px;
}
.spaced {
  margin: 1rem 0;
}
</style>
