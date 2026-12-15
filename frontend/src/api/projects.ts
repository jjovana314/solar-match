import { api } from './client'
import type {
  HomeownerQuote,
  InstallerProject,
  Project,
  ProjectPayload,
  Quote,
  QuotePayload,
  QuoteSort,
} from './types'

export const projectsApi = {
  // Homeowner
  create: (payload: ProjectPayload) => api.post<Project>('/projects', payload),
  mine: () => api.get<Project[]>('/projects/mine'),
  get: (id: number) => api.get<Project>(`/projects/${id}`),
  quotes: (id: number, sort: QuoteSort) =>
    api.get<HomeownerQuote[]>(`/projects/${id}/quotes`, { sort }),

  // Installer
  open: (state?: string) => api.get<InstallerProject[]>('/projects/open', { state }),
  getForInstaller: (id: number) => api.get<InstallerProject>(`/projects/${id}`),
  submitQuote: (id: number, payload: QuotePayload) =>
    api.post<Quote>(`/projects/${id}/quotes`, payload),
}
