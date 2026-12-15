import { describe, expect, it, vi } from 'vitest'
import { ApiError, api, setUnauthorizedHandler, tokenStorage } from '@/api/client'
import { call, json, mockFetch } from './helpers'

describe('api client', () => {
  it('sends the bearer token and drops empty query params', async () => {
    tokenStorage.set('token-123')
    const fetchMock = mockFetch(() => json(200, []))

    await api.get('/projects/open', { state: 'CA', other: undefined })

    const req = call(fetchMock)
    expect(req.path).toBe('/api/v1/projects/open?state=CA')
    expect(req.headers.Authorization).toBe('Bearer token-123')
  })

  it('turns a 422 into per-field messages', async () => {
    mockFetch(() =>
      json(422, {
        detail: [
          {
            type: 'greater_than',
            loc: ['body', 'total_price'],
            msg: 'Input should be greater than 0',
          },
          {
            type: 'value_error',
            loc: ['body'],
            msg: 'Value error, company_name must not be provided for homeowners',
          },
        ],
      }),
    )

    const error = await api.post('/auth/register', {}).catch((e: unknown) => e)

    expect(error).toBeInstanceOf(ApiError)
    expect((error as ApiError).status).toBe(422)
    expect((error as ApiError).fieldErrors).toEqual({
      total_price: 'Input should be greater than 0',
      body: 'company_name must not be provided for homeowners',
    })
  })

  it('reports an expired session (401 while logged in)', async () => {
    tokenStorage.set('expired')
    const onUnauthorized = vi.fn()
    setUnauthorizedHandler(onUnauthorized)
    mockFetch(() => json(401, { detail: 'Not authenticated' }))

    await expect(api.get('/auth/me')).rejects.toThrow('Not authenticated')
    expect(onUnauthorized).toHaveBeenCalledOnce()
  })
})
