import { beforeEach, describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { useReferenceStore } from '@/stores/reference'
import { json, mockFetch } from '@/api/__tests__/helpers'

const STATES = [
  { code: 'AL', name: 'Alabama' },
  { code: 'CA', name: 'California' },
]

describe('reference store: US states', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('fetches the list from the backend once, however many pages ask', async () => {
    const fetchMock = mockFetch(() => json(200, STATES))
    const store = useReferenceStore()

    await Promise.all([store.loadUsStates(), store.loadUsStates()])
    await store.loadUsStates()

    expect(fetchMock).toHaveBeenCalledOnce()
    expect(store.usStates).toEqual(STATES)
  })

  it('reports a failure and fetches again on retry', async () => {
    mockFetch(
      () => json(500, { detail: 'Server error' }),
      () => json(200, STATES),
    )
    const store = useReferenceStore()

    await store.loadUsStates()
    expect(store.usStatesError).toBe('Server error')

    await store.loadUsStates()
    expect(store.usStatesError).toBeNull()
    expect(store.usStates).toEqual(STATES)
  })
})
