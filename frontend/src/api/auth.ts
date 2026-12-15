import { api } from './client'
import type { RegisterPayload, TokenResponse, User } from './types'

export const authApi = {
  register: (payload: RegisterPayload) => api.post<TokenResponse>('/auth/register', payload),
  login: (email: string, password: string) =>
    api.post<TokenResponse>('/auth/login', { email, password }),
  me: () => api.get<User>('/auth/me'),
}
