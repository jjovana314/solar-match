import { api } from './client'
import type { HomeownerQuote, InstallerQuote, Quote, QuotePayload } from './types'

export const quotesApi = {
  // Installer
  mine: () => api.get<InstallerQuote[]>('/quotes/mine'),
  update: (id: number, payload: QuotePayload) => api.put<Quote>(`/quotes/${id}`, payload),
  withdraw: (id: number) => api.post<Quote>(`/quotes/${id}/withdraw`),

  // Homeowner — pass the updated_at you saw so a just-edited quote isn't accepted blind.
  accept: (id: number, expectedUpdatedAt: string) =>
    api.post<HomeownerQuote>(`/quotes/${id}/accept`, { expected_updated_at: expectedUpdatedAt }),
}
