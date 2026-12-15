import { vi } from 'vitest'

export const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

/** Replace fetch with a mock that answers each call with the next response in the list. */
export function mockFetch(...responses: (() => Response)[]) {
  const fetchMock = vi.fn<typeof fetch>()
  for (const r of responses) fetchMock.mockImplementationOnce(async () => r())
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

/** URL path + query, and parsed JSON body, of the n-th fetch call. */
export function call(fetchMock: ReturnType<typeof mockFetch>, n = 0) {
  const [input, init] = fetchMock.mock.calls[n]!
  const url = new URL(String(input))
  return {
    path: url.pathname + url.search,
    method: init?.method,
    headers: (init?.headers ?? {}) as Record<string, string>,
    body: init?.body ? JSON.parse(String(init.body)) : undefined,
  }
}
