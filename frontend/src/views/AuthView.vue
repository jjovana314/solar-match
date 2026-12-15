<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ApiError } from '@/api/client'
import type { RegisterPayload, UserRole } from '@/api/types'
import { homeFor } from '@/router'
import { useAuthStore } from '@/stores/auth'
import { errorMessage } from '@/utils/format'

const props = defineProps<{ mode: 'login' | 'register' }>()

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const form = reactive({
  email: '',
  password: '',
  full_name: '',
  role: 'homeowner' as UserRole,
  company_name: '',
})
const busy = ref(false)
const error = ref<string | null>(null)
const fieldErrors = ref<Record<string, string>>({})

const isRegister = computed(() => props.mode === 'register')

// Switching tabs clears messages but keeps what was typed (email, password).
watch(
  () => props.mode,
  () => {
    error.value = null
    fieldErrors.value = {}
  },
)

function switchMode(mode: 'login' | 'register') {
  router.replace({ name: mode, query: route.query })
}

function registerPayload(): RegisterPayload {
  const base = { email: form.email, password: form.password, full_name: form.full_name }
  return form.role === 'installer'
    ? { ...base, role: 'installer', company_name: form.company_name }
    : { ...base, role: 'homeowner' }
}

async function submit() {
  busy.value = true
  error.value = null
  fieldErrors.value = {}
  try {
    if (isRegister.value) await auth.register(registerPayload())
    else await auth.login(form.email, form.password)

    const redirect = route.query.redirect
    await router.replace(
      typeof redirect === 'string' && redirect.startsWith('/') ? redirect : homeFor(auth.role!),
    )
  } catch (e) {
    if (e instanceof ApiError && Object.keys(e.fieldErrors).length) {
      fieldErrors.value = e.fieldErrors
      // Errors that aren't about one field (loc "body") are shown at the top.
      error.value = e.fieldErrors.body ?? e.message
    } else {
      error.value = errorMessage(e)
    }
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <main class="container narrow">
    <div class="card auth-card">
      <div class="tabs" role="tablist" aria-label="Account">
        <button
          type="button"
          role="tab"
          :aria-selected="!isRegister"
          :class="{ active: !isRegister }"
          @click="switchMode('login')"
        >
          Log in
        </button>
        <button
          type="button"
          role="tab"
          :aria-selected="isRegister"
          :class="{ active: isRegister }"
          @click="switchMode('register')"
        >
          Create account
        </button>
      </div>

      <p class="muted intro">
        {{
          isRegister
            ? 'Join SolarMatch to get competing solar quotes, or to win new installation jobs.'
            : 'Welcome back to SolarMatch.'
        }}
      </p>

      <form class="form" novalidate @submit.prevent="submit">
        <div v-if="error" class="alert alert-error" role="alert">{{ error }}</div>
        <p class="form-note"><span class="req" aria-hidden="true">*</span> Required field</p>

        <fieldset v-if="isRegister" class="field">
          <legend>I am a…</legend>
          <div class="segmented">
            <label>
              <input v-model="form.role" type="radio" value="homeowner" />
              <strong>Homeowner</strong>
              <span>Get and compare solar quotes</span>
            </label>
            <label>
              <input v-model="form.role" type="radio" value="installer" />
              <strong>Installer</strong>
              <span>Find projects and send quotes</span>
            </label>
          </div>
        </fieldset>

        <div v-if="isRegister" class="field" :class="{ 'has-error': fieldErrors.full_name }">
          <label for="name">Full name</label>
          <input id="name" v-model="form.full_name" autocomplete="name" required />
          <span v-if="fieldErrors.full_name" class="error">{{ fieldErrors.full_name }}</span>
        </div>

        <div
          v-if="isRegister && form.role === 'installer'"
          class="field"
          :class="{ 'has-error': fieldErrors.company_name }"
        >
          <label for="company">Company name</label>
          <input id="company" v-model="form.company_name" autocomplete="organization" required />
          <span class="hint">Homeowners see this on your quotes.</span>
          <span v-if="fieldErrors.company_name" class="error">{{ fieldErrors.company_name }}</span>
        </div>

        <div class="field" :class="{ 'has-error': fieldErrors.email }">
          <label for="email">Email</label>
          <input id="email" v-model="form.email" type="email" autocomplete="email" required />
          <span v-if="fieldErrors.email" class="error">{{ fieldErrors.email }}</span>
        </div>

        <div class="field" :class="{ 'has-error': fieldErrors.password }">
          <label for="password">Password</label>
          <input
            id="password"
            v-model="form.password"
            type="password"
            :autocomplete="isRegister ? 'new-password' : 'current-password'"
            required
          />
          <span v-if="isRegister" class="hint">At least 8 characters.</span>
          <span v-if="fieldErrors.password" class="error">{{ fieldErrors.password }}</span>
        </div>

        <button class="btn btn-primary btn-block" :disabled="busy">
          <template v-if="isRegister">{{ busy ? 'Creating account…' : 'Create account' }}</template>
          <template v-else>{{ busy ? 'Logging in…' : 'Log in' }}</template>
        </button>
      </form>
    </div>
  </main>
</template>

<style scoped>
.auth-card {
  margin-top: 2rem;
  padding: 0 1.75rem 1.75rem;
}
.tabs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  margin: 0 -1.75rem 1.25rem;
  border-bottom: 1px solid var(--border);
}
.tabs button {
  font: inherit;
  font-weight: 600;
  padding: 0.95rem;
  background: none;
  border: 0;
  border-bottom: 2px solid transparent;
  color: var(--text-muted);
  cursor: pointer;
}
.tabs button.active {
  color: var(--text);
  border-bottom-color: var(--accent);
}
.intro {
  margin: 0 0 1.25rem;
}
fieldset {
  border: 0;
  padding: 0;
  margin: 0;
}
legend {
  font-weight: 550;
  font-size: 0.9rem;
  margin-bottom: 0.3rem;
}
@media (max-width: 480px) {
  .auth-card {
    padding: 0 1rem 1.25rem;
  }
  .tabs {
    margin: 0 -1rem 1rem;
  }
}
</style>
