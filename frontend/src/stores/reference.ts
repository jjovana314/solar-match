import { ref } from 'vue'
import { defineStore } from 'pinia'
import { referenceApi } from '@/api/reference'
import type { UsState } from '@/api/types'
import { errorMessage } from '@/utils/format'

/** Reference data owned by the backend, fetched once per session and shared by all pages. */
export const useReferenceStore = defineStore('reference', () => {
  const usStates = ref<UsState[]>([])
  const usStatesLoading = ref(false)
  const usStatesError = ref<string | null>(null)
  let inFlight: Promise<void> | null = null

  /** Safe to call from every page: loads once, and again only after a failure. */
  function loadUsStates(): Promise<void> {
    if (usStates.value.length) return Promise.resolve()
    inFlight ??= (async () => {
      usStatesLoading.value = true
      usStatesError.value = null
      try {
        usStates.value = await referenceApi.usStates()
      } catch (e) {
        usStatesError.value = errorMessage(e)
      } finally {
        usStatesLoading.value = false
        inFlight = null
      }
    })()
    return inFlight
  }

  return { usStates, usStatesLoading, usStatesError, loadUsStates }
})
