import { api } from './client'
import type { UsState } from './types'

export const referenceApi = {
  usStates: () => api.get<UsState[]>('/reference/us-states'),
}
