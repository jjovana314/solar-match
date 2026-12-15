import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { authApi } from '@/api/auth'
import { setUnauthorizedHandler, tokenStorage } from '@/api/client'
import type { RegisterPayload, TokenResponse, User } from '@/api/types'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  let initPromise: Promise<void> | null = null

  const isAuthenticated = computed(() => user.value !== null)
  const role = computed(() => user.value?.role ?? null)

  function applyToken(res: TokenResponse) {
    tokenStorage.set(res.access_token)
    user.value = res.user
  }

  /** Restore the session from a stored token. Safe to call repeatedly. */
  function init(): Promise<void> {
    initPromise ??= (async () => {
      if (!tokenStorage.get()) return
      try {
        user.value = await authApi.me()
      } catch {
        logout()
      }
    })()
    return initPromise
  }

  async function login(email: string, password: string) {
    applyToken(await authApi.login(email, password))
  }

  async function register(payload: RegisterPayload) {
    applyToken(await authApi.register(payload))
  }

  function logout() {
    tokenStorage.set(null)
    user.value = null
  }

  setUnauthorizedHandler(() => {
    logout()
    window.location.assign('/login')
  })

  return { user, role, isAuthenticated, init, login, register, logout }
})
