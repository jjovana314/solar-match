import { beforeEach, describe, expect, it } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'
import AuthView from '@/views/AuthView.vue'
import { call, json, mockFetch } from '@/api/__tests__/helpers'

const Empty = { render: () => null }

function makeRouter(): Router {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/login', name: 'login', component: Empty },
      { path: '/register', name: 'register', component: Empty },
      { path: '/projects', name: 'my-projects', component: Empty },
      { path: '/browse', name: 'browse', component: Empty },
    ],
  })
}

async function mountAuth(mode: 'login' | 'register') {
  const pinia = createPinia()
  setActivePinia(pinia)
  const router = makeRouter()
  await router.push(`/${mode}`)
  const wrapper = mount(AuthView, { props: { mode }, global: { plugins: [pinia, router] } })
  return { wrapper, router }
}

const tokenFor =
  (role: 'homeowner' | 'installer', company_name: string | null = null) =>
  () =>
    json(201, {
      access_token: 'token',
      token_type: 'bearer',
      user: { id: 1, email: 'a@example.com', full_name: 'Ann', role, company_name },
    })

describe('AuthView', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('registers a homeowner without a company name and opens their projects', async () => {
    const fetchMock = mockFetch(tokenFor('homeowner'))
    const { wrapper, router } = await mountAuth('register')

    expect(wrapper.find('#company').exists()).toBe(false)
    await wrapper.find('#name').setValue('Ann')
    await wrapper.find('#email').setValue('a@example.com')
    await wrapper.find('#password').setValue('secret123')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    const req = call(fetchMock)
    expect(req.path).toBe('/api/v1/auth/register')
    expect(req.body).toEqual({
      email: 'a@example.com',
      password: 'secret123',
      full_name: 'Ann',
      role: 'homeowner',
    })
    expect(router.currentRoute.value.name).toBe('my-projects')
  })

  it('asks installers for a company name and sends it', async () => {
    const fetchMock = mockFetch(tokenFor('installer', 'Sunny Co'))
    const { wrapper, router } = await mountAuth('register')

    await wrapper.find('input[value="installer"]').setValue()
    await wrapper.find('#name').setValue('Ivan')
    await wrapper.find('#company').setValue('Sunny Co')
    await wrapper.find('#email').setValue('i@example.com')
    await wrapper.find('#password').setValue('secret123')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(call(fetchMock).body).toMatchObject({ role: 'installer', company_name: 'Sunny Co' })
    expect(router.currentRoute.value.name).toBe('browse')
  })

  it('shows the error when login fails and stays on the page', async () => {
    mockFetch(() => json(401, { detail: 'Incorrect email or password' }))
    const { wrapper, router } = await mountAuth('login')

    await wrapper.find('#email').setValue('a@example.com')
    await wrapper.find('#password').setValue('wrong-pass')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(wrapper.find('[role="alert"]').text()).toBe('Incorrect email or password')
    expect(router.currentRoute.value.name).toBe('login')
  })
})
